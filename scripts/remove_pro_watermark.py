"""
Thin Studio Adapter bridging standalone `shared-packages/flow-watermark-cleaner` (`v2.4.0`)
into `studio-film` (`scripts/remove_pro_watermark.py`).

Re-exports 100% of the watermark detection & removal API from `flow_watermark_cleaner`
(`https://github.com/meohoang308/shared-packages`) while preserving the `--series` / `--episode`
studio batch CLI for backward compatibility.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict

_WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
if str(_WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(_WORKSPACE_ROOT))

_SHARED_ROOT = Path(os.environ.get("SHARED_PACKAGES_DIR", str(_WORKSPACE_ROOT.parent / "shared-packages")))
_WM_PKG_DIR = _SHARED_ROOT / "flow-watermark-cleaner"
if _WM_PKG_DIR.exists() and str(_WM_PKG_DIR) not in sys.path:
    sys.path.insert(0, str(_WM_PKG_DIR))

from flow_watermark_cleaner import (  # noqa: E402
    _detect_corner_star_fallback,
    _get_star_candidate_boxes,
    _get_tpl40,
    _get_z1_box,
    _get_z2_box,
    _shading_match_ref,
    clean_image_bgr_array,
    detect_pro_star_in_frame,
    ensure_image_watermark_cleaned,
    ensure_watermark_cleaned,
    get_ffmpeg_bin,
    match_star_template_on_emp_alpha,
    video_has_pro_watermark,
)
from scripts.media_utils import get_episode_dir, load_studio_config  # noqa: E402

__all__ = [
    "clean_image_bgr_array",
    "detect_pro_star_in_frame",
    "ensure_image_watermark_cleaned",
    "ensure_watermark_cleaned",
    "get_ffmpeg_bin",
    "match_star_template_on_emp_alpha",
    "video_has_pro_watermark",
    "_detect_corner_star_fallback",
    "_get_star_candidate_boxes",
    "_get_tpl40",
    "_get_z1_box",
    "_get_z2_box",
    "_shading_match_ref",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Conditional Google Flow Pro / Veo Watermark Remover v2.4 (studio-film adapter)")
    parser.add_argument("--video", default=None, help="Single MP4 file to inspect & clean if watermarked")
    parser.add_argument("--image", default=None, help="Single PNG/JPG/WEBP file to inspect & clean if watermarked")
    parser.add_argument("--start-png", default=None, help="Optional matching clean *_start.png plate for corner texture restoration")
    parser.add_argument("--end-png", default=None, help="Optional matching clean *_end.png / next-shot keyframe for 03i bridge glides")
    parser.add_argument("--force-ref-polish", action="store_true", help="Opt-in CLI only: force multi-keyframe corner polish")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None, help="Clean all *_raw.mp4 and *.png in episode renders/ & renders_draft/")
    parser.add_argument("--quiet", action="store_true", help="Emit compact JSON only")
    args = parser.parse_args()

    if args.image:
        res = ensure_image_watermark_cleaned(Path(args.image), quiet=args.quiet)
        if args.quiet:
            print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if not res.get("error") else 1)

    if args.video:
        sp = Path(args.start_png) if args.start_png else None
        ep_p = Path(args.end_png) if args.end_png else None
        res = ensure_watermark_cleaned(
            Path(args.video),
            start_png_path=sp,
            end_png_path=ep_p,
            quiet=args.quiet,
            force_ref_polish=bool(args.force_ref_polish),
        )
        if args.quiet:
            print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if not res.get("error") else 1)

    if args.episode:
        cfg = load_studio_config(args.series)
        ep_dir = get_episode_dir(cfg["active_series"], args.episode)
        cleaned_cnt = scanned = png_cleaned = png_scanned = 0
        renders_dir = ep_dir / "renders"
        if renders_dir.exists():
            for png in sorted(renders_dir.glob("*.png")):
                png_scanned += 1
                res_i = ensure_image_watermark_cleaned(png, quiet=args.quiet)
                if res_i.get("cleaned"):
                    png_cleaned += 1
        prev_sid_map: Dict[str, str] = {}
        sb_p = ep_dir / "compiled_storyboard.json"
        if sb_p.exists():
            try:
                sb_shots = json.loads(sb_p.read_text(encoding="utf-8")).get("shots", [])
                for idx_s in range(1, len(sb_shots)):
                    prev_sid_map[sb_shots[idx_s]["shot_id"]] = sb_shots[idx_s - 1]["shot_id"]
            except Exception:
                pass
        for sub in ("renders", "renders_draft"):
            vdir = ep_dir / sub
            if not vdir.exists():
                continue
            for mp4 in sorted(vdir.glob("*_raw.mp4")):
                scanned += 1
                is_bridge = mp4.name.endswith("_bridge_raw.mp4")
                sid = mp4.name.replace("_bridge_raw.mp4", "").replace("_raw.mp4", "")
                kf_sid = prev_sid_map.get(sid, sid) if is_bridge else sid
                kf = ep_dir / "renders" / f"{kf_sid}_start.png"
                kf_end = (ep_dir / "renders" / f"{sid}_start.png") if is_bridge else None
                res = ensure_watermark_cleaned(
                    mp4,
                    start_png_path=kf if kf.exists() else None,
                    end_png_path=kf_end if (kf_end is not None and kf_end.exists()) else None,
                    quiet=args.quiet,
                )
                if res.get("cleaned"):
                    cleaned_cnt += 1
        print(
            f"Scanned {png_scanned} PNG(s) & {scanned} raw MP4(s) in {args.episode}: "
            f"auto-cleaned {png_cleaned} PNG(s) & {cleaned_cnt} MP4(s)."
        )
        return

    parser.error("Provide --video <path>, --image <path>, or --episode <ep_id>")


if __name__ == "__main__":
    main()
