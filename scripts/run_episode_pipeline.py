"""
One-Command High-Throughput Parallel Episode Production Runner (`run_episode_pipeline.py`).
Executes all 7 closed-loop stages for a series/episode, running independent stages in parallel
(e.g., Stage 1b Multi-Threaded TTS + Stage 5A Season Sound Kit simultaneously) and printing
a detailed benchmark table.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.table import Table

from scripts.media_utils import WORKSPACE_ROOT, load_studio_config

console = Console()


def run_step(label: str, cmd: List[str]) -> Tuple[str, float]:
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = time.perf_counter() - t0
    if res.returncode != 0:
        console.print(f"[bold red]✘ Step Failed: {label}[/bold red]\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
        raise RuntimeError(f"Step '{label}' exited with code {res.returncode}")
    if res.stdout.strip():
        console.print(res.stdout.strip())
    return label, dt


def main() -> None:
    parser = argparse.ArgumentParser(description="Run full 7-stage parallel episode production pipeline")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--provider", default=None, choices=["google-flow-cdp", "gemini-api", "animatic-3d"])
    parser.add_argument("--tts-provider", default=None, choices=["gemini-tts", "elevenlabs", "edge-tts"])
    parser.add_argument("--upscale-4k", action="store_true")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    py = sys.executable

    timings: List[Tuple[str, float]] = []
    t_total_start = time.perf_counter()

    # Stage 1: Story & Clue Ledger Gate
    timings.append(
        run_step(
            "1. Gate 1 Story & Clue Audit",
            [py, "scripts/audit_story_gate.py", "--series", series_slug, "--episode", args.episode],
        )
    )

    # Parallel Fan-out: Stage 1b Voice Animatic + Stage 5A Season Sound Kit
    tts_cmd = [py, "scripts/build_voice_animatic.py", "--series", series_slug, "--episode", args.episode]
    if args.tts_provider:
        tts_cmd.extend(["--tts-provider", args.tts_provider])
    sk_cmd = [py, "scripts/generate_sound_kit.py", "--series", series_slug]

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_tts = pool.submit(run_step, "2A. Multi-Threaded TTS Animatic", tts_cmd)
        f_sk = pool.submit(run_step, "2B. Parallel Season Sound Kit", sk_cmd)
        timings.append(f_tts.result())
        timings.append(f_sk.result())

    # Stage 2: Multi-Tab Headless Three.js 3D Blockout
    timings.append(
        run_step(
            "3. Multi-Tab Three.js 3D Blockout",
            ["node", "scripts/render_3d_layout.mjs", "--series", series_slug, "--episode", args.episode],
        )
    )

    # Stage 3 & Gate 2: Clay Cinematography Prompts
    timings.append(
        run_step(
            "4. Gate 2 Clay Director & Prompt Audit",
            [py, "scripts/compile_and_audit_prompts.py", "--series", series_slug, "--episode", args.episode],
        )
    )

    # Stage 4A: Keyframes
    kf_cmd = [py, "scripts/flow_driver.py", "--series", series_slug, "--episode", args.episode, "--stage", "keyframes"]
    if args.provider:
        kf_cmd.extend(["--provider", args.provider])
    timings.append(run_step("5A. Parallel Keyframe Generation", kf_cmd))

    # Stage 4B: Gate 3A Keyframe Vision QC
    timings.append(
        run_step(
            "5B. Gate 3A Keyframe Vision QC",
            [py, "scripts/verify_continuity_gate.py", "--series", series_slug, "--episode", args.episode, "--mode", "keyframe"],
        )
    )

    # Stage 4C: Veo / Motion Clips
    veo_cmd = [py, "scripts/flow_driver.py", "--series", series_slug, "--episode", args.episode, "--stage", "veo"]
    if args.provider:
        veo_cmd.extend(["--provider", args.provider])
    timings.append(run_step("5C. Parallel Motion Clip Generation", veo_cmd))

    # Stage 4D: Gate 3B LAB Histogram Match & Temporal Check
    timings.append(
        run_step(
            "5D. Gate 3B LAB Color Match & Temporal QC",
            [py, "scripts/verify_continuity_gate.py", "--series", series_slug, "--episode", args.episode, "--mode", "video"],
        )
    )

    # Stage 5B: Acoustic Comedy Scoring
    timings.append(
        run_step(
            "6. Stop-Motion Acoustic Scoring",
            [py, "scripts/score_episode_audio.py", "--series", series_slug, "--episode", args.episode],
        )
    )

    # Stage 6A: Multi-Core Remotion NLE (16:9 + 9:16 Shorts + 3x Thumbnails in parallel)
    timings.append(
        run_step(
            "7A. Parallel Remotion NLE Render",
            ["node", "scripts/render_episode_nle.mjs", "--series", series_slug, "--episode", args.episode],
        )
    )

    # Stage 6B: EBU R128 -14 LUFS Master & YouTube Release Pack
    master_cmd = [py, "scripts/master_and_package_yt.py", "--series", series_slug, "--episode", args.episode]
    if args.upscale_4k:
        master_cmd.append("--upscale-4k")
    timings.append(run_step("7B. -14 LUFS Master & YouTube Pack", master_cmd))

    total_dt = time.perf_counter() - t_total_start
    table = Table(title=f"⚡ Parallel Pipeline Benchmark — {series_slug} / {args.episode}")
    table.add_column("Pipeline Stage", style="cyan")
    table.add_column("Wall Time (s)", justify="right", style="green")
    for name, dt in timings:
        table.add_row(name, f"{dt:.2f}s")
    table.add_row("[bold]TOTAL END-TO-END WALL TIME[/bold]", f"[bold yellow]{total_dt:.2f}s[/bold yellow]")
    console.print(table)


if __name__ == "__main__":
    main()
