"""
One-Command Zero-LLM-Token Deterministic Episode Production Runner (`scripts/run_episode_pipeline.py`).

Replaces multi-subagent LLM orchestration (`workflows/produce_episode.py` legacy `agent()` loops) with
direct, deterministic Python/Node subprocess execution (`0` LLM coordination tokens):
  1. `story`         : Gate 1 Story & 3-Touch Clue Audit (`audit_story_gate.py`)
  2. `previs`        : Parallel Stage 1b Voice Animatic + Stage 5A Season Sound Kit
  3. `blockout`      : Multi-Tab Headless Three.js 3D Blockout (`render_3d_layout.mjs`)
  4. `prompts`       : Gate 2 Clay Cinematography Prompts & 4-Layer Voice Lock (`compile_and_audit_prompts.py`)
  5. `director-grid` : AI-Director Causal Continuity + Smart Hybrid 2x2 Grid Planner + Zero-Token Flow Manifest
  6. `keyframes`     : Phase 1 Hybrid 2x2 Grids + Solo 2K Exceptions + 04d Keyframe QC & Surgical Solo Auto-Reroll
  7. `video-draft`   : Phase 2A Pro-Draft Videos + 04d Draft QC + Auto-Reroll -> `PRO_DRAFT_APPROVED.flag` (when enabled)
  8. `video-final`   : Phase 2B Clean Ultra-Final Videos (or Local Wan 2.2 / Hybrid / Animatic) + QC
  9. `audio`         : Stage 5B Stop-Motion Acoustic Scoring, Voice Trim & Word-Timing Sync (`score_episode_audio.py`)
  10. `nle`          : Stage 6A Parallel Remotion NLE Render (`render_episode_nle.mjs`)
  11. `master`       : Stage 6B -14 LUFS Master & YouTube Pack (`master_and_package_yt.py`) + Gate 4 Master QC

Supports `--from-stage` / `--to-stage` resume, `--grid-mode auto|hybrid|solo`, `--skip-pro-draft`, and `--dry-run`.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.table import Table

from scripts.media_utils import WORKSPACE_ROOT, load_studio_config

console = Console()

PIPELINE_STAGES: Tuple[str, ...] = (
    "skills-sync",
    "story",
    "previs",
    "blockout",
    "prompts",
    "director-grid",
    "keyframes",
    "video-draft",
    "video-final",
    "audio",
    "nle",
    "master",
)


def resolve_stage_slice(from_stage: Optional[str], to_stage: Optional[str]) -> List[str]:
    start_idx = PIPELINE_STAGES.index(from_stage) if from_stage else 0
    end_idx = PIPELINE_STAGES.index(to_stage) if to_stage else len(PIPELINE_STAGES) - 1
    if start_idx > end_idx:
        raise ValueError(f"--from-stage '{from_stage}' comes after --to-stage '{to_stage}'")
    return list(PIPELINE_STAGES[start_idx : end_idx + 1])


def run_step(label: str, cmd: List[str]) -> Tuple[str, float]:
    t0 = time.perf_counter()
    console.print(f"[bold cyan]▶ {label}[/bold cyan] [dim]$ {' '.join(cmd)}[/dim]")
    res = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.perf_counter() - t0
    if res.returncode != 0:
        console.print(f"[bold red]✘ Step Failed: {label}[/bold red]\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
        raise RuntimeError(f"Step '{label}' exited with code {res.returncode}")
    if res.stdout.strip():
        console.print(res.stdout.strip())
    return label, dt


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run full Zero-LLM-Token deterministic episode production pipeline (resumable stage-by-stage)"
    )
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument(
        "--provider",
        default=None,
        choices=["google-flow-cdp", "local-comfy-wan22", "hybrid-local-omni", "gemini-api", "animatic-3d"],
        help="Override video/image provider (default from config/studio.config.json)",
    )
    parser.add_argument(
        "--flow-orchestrator",
        default="auto-reroll-04d",
        choices=["auto-reroll-04d", "legacy-driver"],
        help="When provider is google-flow-cdp: use 04d self-healing auto_qc_and_reroll.py (default) or flow_driver.py",
    )
    parser.add_argument(
        "--grid-mode",
        default="solo",
        choices=["auto", "hybrid", "solo"],
        help="Phase 1 image batching mode (default 'solo' -> 100% standalone 2K image per shot, no 2x2 grids)",
    )
    parser.add_argument("--tts-provider", default=None, choices=["gemini-tts", "elevenlabs", "edge-tts"])
    parser.add_argument("--workers", type=int, default=None, help="Override Flow Pro worker count (1..8; default auto Pro pool count for Pro, 1 for Ultra)")
    parser.add_argument("--projects", type=int, default=None, help="Optional parallel Flow projects per account (1..3, separate Chrome windows)")
    parser.add_argument("--only-accounts", default=None, help="Optional comma-separated Flow account IDs or emails")
    parser.add_argument("--video-mode", choices=["frames", "auto", "ingredients"], default=None, help="Override Phase 2 Flow video mode (default from studio.config.json: frames)")
    parser.add_argument("--max-retries", type=int, default=2, help="Max automated 04d QC reroll rounds per stage")
    parser.add_argument("--skip-pro-draft", action="store_true", help="Skip Pro-Draft video stage and pass --skip-pro-draft-gate on Ultra Final")
    parser.add_argument("--no-stream-postproc", action="store_true", help="Disable async local GPU streaming QC/RVC sidecar during Flow video rendering")
    parser.add_argument("--no-batch-upload", action="store_true", help="Disable shard-aware batch multi-file pre-upload before wave start")
    parser.add_argument("--skip-master-qc", action="store_true", help="Skip Gate 4 master sharpness/bt709 QC check")
    parser.add_argument("--from-stage", choices=PIPELINE_STAGES, default=None, help="Resume pipeline starting at this stage")
    parser.add_argument("--to-stage", choices=PIPELINE_STAGES, default=None, help="Stop pipeline after completing this stage")
    parser.add_argument("--upscale-4k", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Print resolved 0-LLM-token execution plan & run read-only Flow dry-checks without spending credits")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    resolved_provider = args.provider or cfg["providers"]["video_image"]["default"]
    use_04d_flow = resolved_provider == "google-flow-cdp" and args.flow_orchestrator == "auto-reroll-04d"
    pro_draft_enabled = (
        use_04d_flow
        and not args.skip_pro_draft
        and bool(cfg.get("omni_credit_optimizer", {}).get("pro_draft_before_ultra_master", True))
    )
    selected_stages = resolve_stage_slice(args.from_stage, args.to_stage)
    py = sys.executable

    console.print(
        f"[bold green]⚡ Zero-LLM-Token Pipeline[/bold green] | series=[cyan]{series_slug}[/cyan] | episode=[cyan]{args.episode}[/cyan] | "
        f"provider=[magenta]{resolved_provider}[/magenta] | grid_mode=[yellow]{args.grid_mode}[/yellow] | "
        f"stages={selected_stages[0]}..{selected_stages[-1]} ({len(selected_stages)}) | dry_run={args.dry_run}"
    )

    timings: List[Tuple[str, float]] = []
    t_total_start = time.perf_counter()

    def build_auto_reroll_cmd(stage_name: str) -> List[str]:
        cmd = [
            py,
            "scripts/auto_qc_and_reroll.py",
            "--series",
            series_slug,
            "--episode",
            args.episode,
            "--stage",
            stage_name,
            "--max-retries",
            str(args.max_retries),
        ]
        if stage_name == "images":
            cmd.extend(["--grid-mode", args.grid_mode])
        if args.workers is not None and stage_name in ("images", "pro-draft"):
            cmd.extend(["--workers", str(args.workers)])
        if args.projects is not None:
            cmd.extend(["--projects", str(args.projects)])
        if args.only_accounts:
            cmd.extend(["--only-accounts", args.only_accounts])
        if stage_name in ("pro-draft", "ultra-final") and args.video_mode:
            cmd.extend(["--video-mode", args.video_mode])
        if args.no_batch_upload:
            cmd.append("--no-batch-upload")
        if stage_name == "ultra-final" and args.skip_pro_draft:
            cmd.append("--skip-pro-draft-gate")
        if stage_name in ("pro-draft", "ultra-final") and args.no_stream_postproc:
            cmd.append("--no-stream-postproc")
        if args.dry_run:
            cmd.append("--dry-check")
        return cmd

    for stage in selected_stages:
        if stage == "skills-sync":
            cmd = [
                py,
                "scripts/sync_and_audit_skills.py",
                "--series",
                series_slug,
                "--episode",
                args.episode,
                "--check-only" if args.dry_run else "--auto-refresh",
            ]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 0. skills-sync -> {' '.join(cmd)}[/dim]")
                timings.append(("0. Gate 0 Live Series Skill-Catalog Sync (dry-run)", 0.0))
            else:
                timings.append(run_step("0. Gate 0 Live Series Skill-Catalog Sync", cmd))

        elif stage == "story":
            cmd = [py, "scripts/audit_story_gate.py", "--series", series_slug, "--episode", args.episode]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 1. story -> {' '.join(cmd)}[/dim]")
                timings.append(("1. Gate 1 Story & Clue Audit (dry-run)", 0.0))
            else:
                timings.append(run_step("1. Gate 1 Story & Clue Audit", cmd))

        elif stage == "previs":
            tts_cmd = [py, "scripts/build_voice_animatic.py", "--series", series_slug, "--episode", args.episode]
            if args.tts_provider:
                tts_cmd.extend(["--tts-provider", args.tts_provider])
            sk_cmd = [py, "scripts/generate_sound_kit.py", "--series", series_slug]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 2. previs (2-thread parallel) -> build_voice_animatic + generate_sound_kit[/dim]")
                timings.append(("2. Parallel Pre-Vis (dry-run)", 0.0))
            else:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    f_tts = pool.submit(run_step, "2A. Multi-Threaded TTS Animatic", tts_cmd)
                    f_sk = pool.submit(run_step, "2B. Parallel Season Sound Kit", sk_cmd)
                    timings.append(f_tts.result())
                    timings.append(f_sk.result())

        elif stage == "blockout":
            cmd = [
                "node",
                "scripts/render_3d_layout.mjs",
                "--series",
                series_slug,
                "--episode",
                args.episode,
                "--mode",
                "standee",
                "--preview-sheet",
            ]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 3. blockout -> {' '.join(cmd)}[/dim]")
                timings.append(("3. Three.js 3D Blockout (dry-run)", 0.0))
            else:
                timings.append(run_step("3. Multi-Tab Three.js 3D Blockout", cmd))

        elif stage == "prompts":
            cmd = [py, "scripts/compile_and_audit_prompts.py", "--series", series_slug, "--episode", args.episode]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 4. prompts -> {' '.join(cmd)}[/dim]")
                timings.append(("4. Gate 2 Clay Director & Prompt Audit (dry-run)", 0.0))
            else:
                timings.append(run_step("4. Gate 2 Clay Director & Prompt Audit", cmd))

        elif stage == "director-grid":
            ai_cmd = [py, "scripts/ai_director_continuity_engine.py", "--series", series_slug, "--episode", args.episode]
            exp_cmd = [py, "scripts/export_flow_dom_macros.py", "--series", series_slug, "--episode", args.episode]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 5. director-grid -> ai_director_continuity_engine + export_flow_dom_macros[/dim]")
                timings.append(("5. AI-Director Hybrid 2x2 Grid & Macro Export (dry-run)", 0.0))
            else:
                timings.append(run_step("5A. AI-Director Causal Audit & Hybrid 2x2 Grid Plan", ai_cmd))
                timings.append(run_step("5B. Zero-Token Flow Manifest & 4-Tier Credit Routing", exp_cmd))

        elif stage == "keyframes":
            if use_04d_flow:
                timings.append(
                    run_step(
                        "6A. Phase 1 Hybrid 2x2 Keyframes & 04d Auto-Reroll" + (" (dry-check)" if args.dry_run else ""),
                        build_auto_reroll_cmd("images"),
                    )
                )
                if not args.dry_run:
                    timings.append(
                        run_step(
                            "6B. Gate 3A Keyframe Continuity Sync",
                            [py, "scripts/verify_continuity_gate.py", "--series", series_slug, "--episode", args.episode, "--mode", "keyframe"],
                        )
                    )
            else:
                kf_cmd = [
                    py,
                    "scripts/flow_driver.py",
                    "--series",
                    series_slug,
                    "--episode",
                    args.episode,
                    "--stage",
                    "keyframes",
                    "--provider",
                    resolved_provider,
                    "--grid-mode",
                    args.grid_mode,
                ]
                if args.dry_run:
                    kf_cmd.append("--dry-run")
                timings.append(run_step(f"6A. Keyframe Generation ({resolved_provider})", kf_cmd))
                if not args.dry_run:
                    timings.append(
                        run_step(
                            "6B. Gate 3A Keyframe Vision QC",
                            [py, "scripts/verify_continuity_gate.py", "--series", series_slug, "--episode", args.episode, "--mode", "keyframe"],
                        )
                    )

        elif stage == "video-draft":
            if pro_draft_enabled:
                timings.append(
                    run_step(
                        "7. Phase 2A Pro-Draft Videos & 04d Auto-Reroll" + (" (dry-check)" if args.dry_run else ""),
                        build_auto_reroll_cmd("pro-draft"),
                    )
                )
            else:
                reason = "--skip-pro-draft" if args.skip_pro_draft else f"provider={resolved_provider}"
                console.print(f"[dim]⏭ Skipping stage 'video-draft' ({reason})[/dim]")

        elif stage == "video-final":
            if use_04d_flow:
                timings.append(
                    run_step(
                        "8. Phase 2B Clean Ultra-Final Videos & 04d QC" + (" (dry-check)" if args.dry_run else ""),
                        build_auto_reroll_cmd("ultra-final"),
                    )
                )
                if not args.dry_run:
                    timings.append(
                        run_step(
                            "8B. Gate 3B Video Continuity Sync",
                            [py, "scripts/verify_continuity_gate.py", "--series", series_slug, "--episode", args.episode, "--mode", "video"],
                        )
                    )
            else:
                veo_cmd = [
                    py,
                    "scripts/flow_driver.py",
                    "--series",
                    series_slug,
                    "--episode",
                    args.episode,
                    "--stage",
                    "veo",
                    "--provider",
                    resolved_provider,
                ]
                if args.dry_run:
                    veo_cmd.append("--dry-run")
                timings.append(run_step(f"8A. Motion Clip Generation ({resolved_provider})", veo_cmd))
                if not args.dry_run:
                    timings.append(
                        run_step(
                            "8B. Gate 3B Video Continuity & Temporal QC",
                            [py, "scripts/verify_continuity_gate.py", "--series", series_slug, "--episode", args.episode, "--mode", "video"],
                        )
                    )

        elif stage == "audio":
            cmd = [py, "scripts/score_episode_audio.py", "--series", series_slug, "--episode", args.episode]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 9. audio -> {' '.join(cmd)}[/dim]")
                timings.append(("9. Stop-Motion Acoustic Scoring (dry-run)", 0.0))
            else:
                timings.append(run_step("9. Stop-Motion Acoustic Scoring", cmd))

        elif stage == "nle":
            cmd = ["node", "scripts/render_episode_nle.mjs", "--series", series_slug, "--episode", args.episode]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 10. nle -> {' '.join(cmd)}[/dim]")
                timings.append(("10. Parallel Remotion NLE Render (dry-run)", 0.0))
            else:
                timings.append(run_step("10. Parallel Remotion NLE Render", cmd))

        elif stage == "master":
            master_cmd = [py, "scripts/master_and_package_yt.py", "--series", series_slug, "--episode", args.episode]
            if args.upscale_4k:
                master_cmd.append("--upscale-4k")
            qc_master_cmd = [
                py,
                "scripts/verify_perceptual_and_master_qc.py",
                "--series",
                series_slug,
                "--episode",
                args.episode,
                "--mode",
                "master",
            ]
            if args.dry_run:
                console.print(f"  [dim]🧪 [DRY-RUN] 11. master -> master_and_package_yt + Gate 4 Master QC[/dim]")
                timings.append(("11. -14 LUFS Master & Gate 4 QC (dry-run)", 0.0))
            else:
                timings.append(run_step("11A. -14 LUFS Master & YouTube Pack", master_cmd))
                if not args.skip_master_qc:
                    timings.append(run_step("11B. Gate 4 Master Sharpness & bt709 QC", qc_master_cmd))

    total_dt = time.perf_counter() - t_total_start
    table = Table(title=f"⚡ Zero-LLM-Token Pipeline Benchmark — {series_slug} / {args.episode}")
    table.add_column("Pipeline Stage", style="cyan")
    table.add_column("Wall Time (s)", justify="right", style="green")
    for name, dt in timings:
        table.add_row(name, f"{dt:.2f}s")
    table.add_row("[bold]TOTAL END-TO-END WALL TIME (0 LLM TOKENS)[/bold]", f"[bold yellow]{total_dt:.2f}s[/bold yellow]")
    console.print(table)


if __name__ == "__main__":
    main()
