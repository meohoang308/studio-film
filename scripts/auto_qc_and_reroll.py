"""
04d Automated Self-Healing Flow Render -> QC -> Targeted Auto-Reroll Loop
(`scripts/auto_qc_and_reroll.py`).

Enforces the Zero-Waste Pro-Draft -> Clean Ultra-Final Credit Protection Workflow:
  - `--stage images`      : Runs Phase 1 Keyframes on Pro accounts (`acc2,acc3`), runs `04d` keyframe QC,
                            and automatically re-rolls failed shots up to `--max-retries` times before approving `IMAGES_APPROVED.flag`.
  - `--stage pro-draft`   : Runs Phase 2A Draft Videos on Pro accounts (`acc2,acc3` -> `renders_draft/`),
                            runs `04d` video-draft QC (ignoring Pro `✦` logo), auto-rerolls any drifted/stretched/bad-scale shot,
                            and stamps `.harness/PRO_DRAFT_APPROVED.flag` once 0 errors remain.
  - `--stage ultra-final` : Requires `.harness/PRO_DRAFT_APPROVED.flag`, runs 1 clean pass on Ultra (`acc1` -> `renders/`),
                            and enforces `0` `✦` logo + `0` drift in `--mode video-final`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, load_studio_config

console = Console()
ROOT_DIR = Path(__file__).resolve().parent.parent


def _run(cmd: List[str], check_fail: bool = True) -> int:
    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    res = subprocess.run(cmd, cwd=ROOT_DIR)
    if check_fail and res.returncode != 0:
        raise RuntimeError(f"Command failed (exit={res.returncode}): {' '.join(cmd)}")
    return res.returncode


def main() -> None:
    parser = argparse.ArgumentParser(description="04d Self-Healing Flow Render + QC + Auto-Reroll Orchestrator")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--stage", choices=["images", "pro-draft", "pro-final", "ultra-final"], required=True)
    parser.add_argument("--grid-mode", choices=["auto", "hybrid", "solo"], default="solo", help="Phase 1 image batching mode (default 'solo' -> 100% standalone 2K per shot, no 2x2 grids)")
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--workers", type=int, default=None, help="Override worker count (1..8; default: auto Pro pool count up to 8 for pro-*, 1 for ultra-final)")
    parser.add_argument("--projects", type=int, default=None, help="Optional parallel Flow projects per account (1..3, opens separate Chrome windows)")
    parser.add_argument("--only-accounts", default=None, help="Optional comma-separated account IDs or emails (e.g. acc_qt or acc2,acc3,acc4)")
    parser.add_argument("--video-mode", choices=["frames", "auto", "ingredients"], default=None, help="Override Phase 2 Flow video mode (default from studio.config.json: frames)")
    parser.add_argument("--only", default=None, help="Optional comma-separated shot IDs")
    parser.add_argument("--skip-render", action="store_true", help="Only run QC + targeted rerolls on existing outputs")
    parser.add_argument("--skip-pro-draft-gate", action="store_true", help="Pass --skip-pro-draft-gate through on ultra-final")
    parser.add_argument("--no-stream-postproc", action="store_true", help="Disable async local GPU streaming QC/RVC sidecar during Flow video rendering")
    parser.add_argument("--no-batch-upload", action="store_true", help="Disable shard-aware batch multi-file pre-upload before wave start")
    parser.add_argument("--dry-check", action="store_true", help="Validate Flow manifest & credit shield without rendering or mutating state")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    ep_dir = get_episode_dir(series_slug, args.episode)
    report_path = ep_dir / "dist" / "qc_04d_report.json"

    flow_pool = cfg.get("providers", {}).get("video_image", {}).get("options", {}).get("google-flow-cdp", {}).get("flow_account_pool", [])
    pro_pool_count = sum(
        1
        for a in flow_pool
        if a.get("enabled", True) is not False and not a.get("manual_only") and str(a.get("tier", "")).lower() == "pro"
    )
    default_pro_workers = max(2, min(8, pro_pool_count or 2))

    if args.stage == "images":
        phase = "images"
        qc_mode = "keyframe"
        req_accts = {
            x.strip().lower()
            for x in (args.only_accounts or "").split(",")
            if x.strip()
        }
        has_req_ultra = bool(req_accts) and any(
            str(a.get("tier", "")).lower() == "ultra"
            and (
                str(a.get("id", "")).lower() in req_accts
                or any(tok in str(a.get("label", "")).lower() for tok in req_accts)
            )
            for a in flow_pool
        )
        if has_req_ultra:
            tier = "ultra-only"
            workers = max(1, min(8, args.workers or 1))
        else:
            tier = "pro-only"
            workers = max(1, min(8, args.workers or default_pro_workers))
    elif args.stage == "pro-draft":
        phase = "videos"
        tier = "pro-draft"
        qc_mode = "video-draft"
        workers = max(1, min(8, args.workers or default_pro_workers))
    elif args.stage == "pro-final":
        phase = "videos"
        tier = "pro-only"
        qc_mode = "video-final"
        workers = max(1, min(8, args.workers or default_pro_workers))
    else:
        phase = "videos"
        tier = "ultra-final"
        qc_mode = "video-final"
        workers = max(1, min(8, args.workers or 1))

    flow_base = [
        "node",
        "scripts/flow_browser_zero_token.mjs",
        "--series",
        series_slug,
        "--episode",
        args.episode,
        "--phase",
        phase,
        "--account-tier",
        tier,
        "--workers",
        str(workers),
    ]
    if args.projects is not None:
        flow_base.extend(["--projects", str(max(1, min(3, args.projects)))])
    if args.only_accounts:
        flow_base.extend(["--only-accounts", args.only_accounts])
    if phase == "videos" and args.video_mode:
        flow_base.extend(["--video-mode", args.video_mode])
    if args.no_batch_upload:
        flow_base.append("--no-batch-upload")
    if phase == "images":
        flow_base.extend(["--grid-mode", args.grid_mode])
    if args.stage == "ultra-final" and args.skip_pro_draft_gate:
        flow_base.append("--skip-pro-draft-gate")
    if phase == "videos" and args.no_stream_postproc:
        flow_base.append("--no-stream-postproc")

    # Gate 0 Mandatory Pre-Flight Live Skill-Catalog Scan & Cross-Episode Quality Sync
    _run(
        [
            sys.executable,
            "scripts/sync_and_audit_skills.py",
            "--series",
            series_slug,
            "--episode",
            args.episode,
            "--check-only" if args.dry_check else "--auto-refresh",
        ]
    )

    if args.dry_check:
        cmd = list(flow_base) + ["--dry-check"]
        if args.only:
            cmd.extend(["--only", args.only])
        _run(cmd)
        return

    if not args.skip_render:
        cmd = list(flow_base)
        if args.only:
            cmd.extend(["--only", args.only])
        _run(cmd)

    qc_cmd = [
        "uv",
        "run",
        "python",
        "scripts/verify_perceptual_and_master_qc.py",
        "--series",
        series_slug,
        "--episode",
        args.episode,
        "--mode",
        qc_mode,
    ]
    rc = _run(qc_cmd, check_fail=False)

    attempt = 0
    while rc != 0 and attempt < max(0, args.max_retries):
        attempt += 1
        failed_shots: List[str] = []
        if report_path.exists():
            rep = json.loads(report_path.read_text(encoding="utf-8"))
            failed_shots = rep.get("failed_shots", [])
        if not failed_shots:
            console.print("[bold red]✘ QC failed without shot-level list — manual inspection required![/bold red]")
            sys.exit(1)

        csv = ",".join(failed_shots)
        console.print(
            f"[yellow]↻ Auto-Reroll Attempt {attempt}/{args.max_retries} on [{tier}] for {len(failed_shots)} failed shot(s): {csv}[/yellow]"
        )
        reroll_cmd = list(flow_base) + ["--only", csv, "--force"]
        if phase == "images":
            # Surgical solo reroll: never overwrite 3 good grid panels when fixing 1 failed shot!
            reroll_cmd.extend(["--grid-mode", "solo"])
        _run(reroll_cmd)
        rc = _run(qc_cmd, check_fail=False)

    if rc != 0:
        console.print(
            f"[bold red]✘ Stage '{args.stage}' still has QC failures after {attempt} auto-reroll(s). "
            f"Inspect {report_path} before spending further credits.[/bold red]"
        )
        sys.exit(1)

    if args.stage == "images":
        flag = ep_dir / ".harness" / "IMAGES_APPROVED.flag"
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("APPROVED_BY_04D_KEYFRAME_QC\n", encoding="utf-8")
        console.print(f"[bold green]✔ Stage 'images' complete & stamped {flag.name}![/bold green]")
    elif args.stage == "pro-draft":
        _run(
            [
                "uv",
                "run",
                "python",
                "scripts/verify_perceptual_and_master_qc.py",
                "--series",
                series_slug,
                "--episode",
                args.episode,
                "--mode",
                "approve-draft",
            ]
        )
    elif args.stage == "pro-final":
        console.print(
            "[bold green]✔ Stage 'pro-final' complete on Pro pool with 04f watermark auto-clean & 0 continuity defects![/bold green]"
        )
    else:
        console.print(f"[bold green]✔ Stage 'ultra-final' complete with 0 watermarks & 0 continuity defects![/bold green]")


if __name__ == "__main__":
    main()
