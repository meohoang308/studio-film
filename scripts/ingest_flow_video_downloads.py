"""
Ingests sequentially downloaded Google Flow Veo 3.1 `.mp4` clips from Chrome Downloads
into `series/<slug>/episodes/<episode>/renders/<shot_id>_raw.mp4`, verifies audio stream presence,
and updates `compiled_storyboard.json`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.media_utils import WORKSPACE_ROOT, get_ffmpeg_bin


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--series", default="dai-chien-chung-cu")
    parser.add_argument("--episode", default="ep01a_khach_que_bam_chuong_802")
    parser.add_argument("--start-idx", type=int, required=True, help="1-based start shot index")
    parser.add_argument("--end-idx", type=int, required=True, help="1-based inclusive end shot index")
    parser.add_argument("--max-age-sec", type=float, default=1800.0)
    args = parser.parse_args()

    ep_dir = WORKSPACE_ROOT / "series" / args.series / "episodes" / args.episode
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    target_shots = sb["shots"][args.start_idx - 1 : args.end_idx]
    need = len(target_shots)

    dl_dir = Path.home() / "Downloads"
    cutoff = time.time() - args.max_age_sec
    candidates = sorted(
        [
            f
            for f in dl_dir.iterdir()
            if f.is_file()
            and f.suffix.lower() == ".mp4"
            and f.stat().st_size > 25_000
            and f.stat().st_mtime >= cutoff
        ],
        key=lambda p: p.stat().st_mtime,
    )

    if len(candidates) < need:
        raise RuntimeError(f"Expected at least {need} recent .mp4 downloads in {dl_dir}, found {len(candidates)}")

    selected = candidates[-need:]
    renders_dir = ep_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg_bin()

    for shot, src in zip(target_shots, selected):
        sid = shot["shot_id"]
        dst = renders_dir / f"{sid}_raw.mp4"
        shutil.copy2(src, dst)
        proc = subprocess.run([ffmpeg, "-hide_banner", "-i", str(dst)], capture_output=True, check=False)
        err = proc.stderr.decode("utf-8", errors="ignore")
        has_audio = "Audio:" in err
        shot.setdefault("artifacts", {})["raw_video_mp4"] = f"renders/{sid}_raw.mp4"
        print(f"✔ {sid} <- {src.name} (size={dst.stat().st_size // 1024}KB, audio={has_audio})")

    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
