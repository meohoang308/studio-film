"""
Ingests sequentially downloaded Google Flow keyframe images from Chrome Downloads
into `series/<slug>/episodes/<episode>/renders/<shot_id>_start.png` and updates `compiled_storyboard.json`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import cv2
import numpy as np

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--series", default="dai-chien-chung-cu")
    parser.add_argument("--episode", default="ep01a_khach_que_bam_chuong_802")
    parser.add_argument("--start-idx", type=int, default=None, help="1-based start shot index")
    parser.add_argument("--end-idx", type=int, default=None, help="1-based inclusive end shot index")
    parser.add_argument("--shot-ids", default=None, help="Comma-separated explicit shot IDs in download order")
    parser.add_argument("--max-age-sec", type=float, default=900.0)
    args = parser.parse_args()

    ep_dir = WORKSPACE_ROOT / "series" / args.series / "episodes" / args.episode
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    if args.shot_ids:
        wanted = [x.strip() for x in args.shot_ids.split(",") if x.strip()]
        shot_map = {s["shot_id"]: s for s in sb["shots"]}
        target_shots = [shot_map[sid] for sid in wanted]
    else:
        target_shots = sb["shots"][(args.start_idx or 1) - 1 : (args.end_idx or len(sb["shots"]))]
    need = len(target_shots)

    dl_dir = Path.home() / "Downloads"
    cutoff = time.time() - args.max_age_sec
    candidates = sorted(
        [
            f
            for f in dl_dir.iterdir()
            if f.is_file()
            and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            and f.stat().st_size > 15_000
            and f.stat().st_mtime >= cutoff
        ],
        key=lambda p: p.stat().st_mtime,
    )

    if len(candidates) < need:
        raise RuntimeError(f"Expected at least {need} recent image downloads in {dl_dir}, found {len(candidates)}")

    selected = candidates[-need:]
    renders_dir = ep_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    for shot, src in zip(target_shots, selected):
        sid = shot["shot_id"]
        dst = renders_dir / f"{sid}_start.png"
        im = cv2.imdecode(np.frombuffer(src.read_bytes(), dtype=np.uint8), cv2.IMREAD_COLOR)
        if im is not None:
            cv2.imwrite(str(dst), im)
        else:
            shutil.copy2(src, dst)
        shot.setdefault("artifacts", {})["keyframe_start_png"] = f"renders/{sid}_start.png"
        h, w = im.shape[:2] if im is not None else (0, 0)
        print(f"✔ {sid} <- {src.name} ({w}x{h})")

    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
