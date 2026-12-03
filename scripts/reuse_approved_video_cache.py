"""
Selective 0-Credit Archive Cache Reuse (`04c-omni-credit-optimizer`).

Copies verified `*_start.png` and `*_raw.mp4` (plus `*_trimmed.mp4` if present) from an archived episode
directory (e.g. `_archive_ep01a_v13`) into an active episode directory and tags those shots as
`video_render_tier = "REUSE_CACHED_VIDEO_0CREDIT"` in `compiled_storyboard.json` so neither Phase 1
nor Phase 2 spends a single Google Flow / Omni credit regenerating already-approved shots!

Usage:
  uv run python scripts/reuse_approved_video_cache.py \
      --from-archive _archive_ep01a_v13 \
      --to-episode ep01a_khach_que_bam_chuong_802 \
      --shots ep01_sc01_sh02,ep01_sc02_sh06,ep01_sc02_sh07,ep01_sc02_sh09,ep01_sc02_sh13,ep01_sc03_sh16,ep01_sc03_sh18,ep01_sc04_sh20,ep01_sc04_sh21
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.export_flow_dom_macros import export_macros
from scripts.media_utils import get_episode_dir, load_studio_config

console = Console()


def main() -> None:
    parser = argparse.ArgumentParser(description="Reuse approved keyframes & raw Veo/Omni videos from archive (0 credits)")
    parser.add_argument("--series", default=None)
    parser.add_argument("--from-archive", required=True, help="Archive folder name inside series/<slug>/episodes/")
    parser.add_argument("--to-episode", required=True, help="Target episode folder name")
    parser.add_argument("--shots", required=True, help="Comma-separated list of shot_ids to reuse at 0 credits")
    parser.add_argument("--images-only", action="store_true", help="Copy only *_start.png (still allow Phase 2 Omni video)")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    src_ep = get_episode_dir(series_slug, args.from_archive)
    dst_ep = get_episode_dir(series_slug, args.to_episode)
    sb_path = dst_ep / "compiled_storyboard.json"
    if not sb_path.exists():
        console.print(f"[bold red]✘ Storyboard not found: {sb_path}[/bold red]")
        raise SystemExit(1)

    target_ids = {s.strip() for s in args.shots.split(",") if s.strip()}
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    (dst_ep / "renders").mkdir(parents=True, exist_ok=True)

    reused_img = 0
    reused_vid = 0
    for shot in sb["shots"]:
        sid = shot["shot_id"]
        if sid not in target_ids:
            continue
        src_img = src_ep / "renders" / f"{sid}_start.png"
        if src_img.exists():
            shutil.copy2(src_img, dst_ep / "renders" / src_img.name)
            shot.setdefault("artifacts", {})["keyframe_start_png"] = f"renders/{src_img.name}"
            reused_img += 1
        if not args.images_only:
            src_raw = src_ep / "renders" / f"{sid}_raw.mp4"
            if src_raw.exists():
                shutil.copy2(src_raw, dst_ep / "renders" / src_raw.name)
                shot.setdefault("artifacts", {})["raw_video_mp4"] = f"renders/{src_raw.name}"
                shot["video_render_tier"] = "REUSE_CACHED_VIDEO_0CREDIT"
                reused_vid += 1
            else:
                console.print(f"[yellow]⚠ {sid}: archived {src_raw.name} not found; leaving video tier editable.[/yellow]")

    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
    mp = export_macros(series_slug, args.to_episode)
    mdata = json.loads(mp.read_text(encoding="utf-8"))
    rep = mdata["credit_budget_report"]
    console.print(
        f"[bold green]✔ Reused {reused_img} archived keyframes & {reused_vid} approved videos (0 Flow credits!)[/bold green]\n"
        f"  • Updated manifest -> {mp}\n"
        f"  • Remaining Flow Video Calls: {rep['flow_video_calls_needed']}/{rep['total_shots']} "
        f"(Saved {rep['zero_credit_video_shots_saved']} shots / ~{rep['weighted_credit_savings_pct']}% credit burn)"
    )


if __name__ == "__main__":
    main()
