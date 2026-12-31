"""
Local ComfyUI Wan 2.2 Atmospheric B-Roll Batch Runner (`scripts/run_survival_wan_local.py`).

Consumes `series/<slug>/episodes/<ep>/flow_batches/wan_local_queue.json` and runs each job through
the centralized `e:\\CK\\shared-packages\\comfy-motion-studio` package (Wan 2.2 I2V-A14B MoE GGUF Q4_K_M
+ LightX2V 4-Step LoRA on local 8GB VRAM RTX A4000, $0 API cost, 0 Google Flow credits).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from comfy_motion_studio.models import MotionConfig
from comfy_motion_studio.studio import ComfyMotionStudio
from scripts.media_utils import get_episode_dir

console = Console()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local ComfyUI Wan 2.2 B-roll queue for Zero Hour Survival")
    parser.add_argument("--series", default="zero-hour-survival")
    parser.add_argument("--episode", required=True)
    parser.add_argument("--frames", type=int, default=65, help="Wan 2.2 frames (4k+1; default 65 ~= 4.1s@16fps)")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    ep_dir = get_episode_dir(args.series, args.episode)
    queue_path = ep_dir / "flow_batches" / "wan_local_queue.json"
    if not queue_path.exists():
        raise FileNotFoundError(f"Missing {queue_path}")

    queue = json.loads(queue_path.read_text(encoding="utf-8"))
    jobs = queue.get("jobs") or []
    console.print(f"[bold cyan]🎬 ComfyUI Wan 2.2 Local Queue ({len(jobs)} jobs, $0 API, {args.frames} frames)[/bold cyan]")

    cfg = MotionConfig(
        server_url="http://127.0.0.1:8188",
        auto_start_server=True,
    )
    motion = ComfyMotionStudio(config=cfg)

    ok_count = 0
    for idx, jb in enumerate(jobs, start=1):
        bid = jb["beat_id"]
        src_img = ep_dir / jb.get("keyframe_path", f"renders/{bid}_start.png")
        out_mp4 = ep_dir / jb.get("output_file", f"renders/{bid}_wan.mp4")
        if not args.force and out_mp4.exists() and out_mp4.stat().st_size > 200_000:
            console.print(f"  ⏭ [{idx}/{len(jobs)}] {bid} already exists ({out_mp4.stat().st_size // 1024} KB) — skipping.")
            ok_count += 1
            continue
        if not src_img.exists():
            console.print(f"  [bold red]✘ [{idx}/{len(jobs)}] Missing keyframe {src_img}[/bold red]")
            continue

        t0 = time.monotonic()
        console.print(f"  ▶ [{idx}/{len(jobs)}] Generating {bid}_wan.mp4 from {src_img.name}...")
        res = motion.animate(
            image_path=src_img,
            prompt=jb["motion_prompt"],
            out_mp4=out_mp4,
            domain="raw",
            duration_sec=float(jb.get("duration_sec", args.duration)),
            num_frames=args.frames,
        )
        dt = time.monotonic() - t0
        console.print(
            f"  [bold green]✔ [{idx}/{len(jobs)}] {bid}_wan.mp4 ({res.width}x{res.height}, "
            f"{res.duration_seconds:.2f}s, {out_mp4.stat().st_size // 1024} KB) in {dt:.1f}s[/bold green]"
        )
        ok_count += 1

    console.print(f"[bold green]🏁 Wan 2.2 Local Queue Complete: {ok_count}/{len(jobs)} clips ready ($0 API).[/bold green]")
    if ok_count < len(jobs):
        sys.exit(1)


if __name__ == "__main__":
    main()
