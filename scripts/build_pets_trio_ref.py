"""
Deterministic 1-Chip Trio Pet Reference Builder (`scripts/build_pets_trio_ref.py`).

Composites the front-facing canonical matte-clay figures of:
  - LEFT   : @MuopCam    (`REF_MUOP_CAM.png`, relative height 0.86x of Cau Vang)
  - CENTER : @CauVang    (`REF_CAU_VANG.png`, relative height 1.00x)
  - RIGHT  : @XamDaiCa   (`REF_XAM_DAI_CA.png`, relative height 0.84x of Cau Vang)

onto a clean 1920x1080 pure-white studio canvas standing on a shared floor baseline
with ZERO text labels (so Nano Banana never leaks text into generated keyframes).
Saves to `series/<slug>/flow_upload_refs/REF_PETS_TRIO.png`.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image


def extract_front_figure(img_path: Path, crop_right_ratio: float = 0.36, white_thresh: int = 244) -> Image.Image:
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    left_panel = im.crop((0, 0, int(w * crop_right_ratio), h))
    arr = np.asarray(left_panel)
    # Non-white pixels (any channel clearly below near-white studio background)
    non_white = (arr[:, :, 0] < white_thresh) | (arr[:, :, 1] < white_thresh) | (arr[:, :, 2] < white_thresh)
    ys, xs = np.where(non_white)
    if len(xs) == 0 or len(ys) == 0:
        raise RuntimeError(f"Could not find figure foreground in {img_path}")
    pad = 12
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(left_panel.width, int(xs.max()) + pad + 1)
    y1 = min(left_panel.height, int(ys.max()) + pad + 1)
    return left_panel.crop((x0, y0, x1, y1))


def resize_to_height(im: Image.Image, target_h: int) -> Image.Image:
    scale = target_h / max(1, im.height)
    target_w = max(1, int(round(im.width * scale)))
    return im.resize((target_w, target_h), Image.Resampling.LANCZOS)


def build_pets_trio(series_dir: Path) -> Path:
    refs_dir = series_dir / "flow_upload_refs"
    muop_p = refs_dir / "REF_MUOP_CAM.png"
    cau_p = refs_dir / "REF_CAU_VANG.png"
    xam_p = refs_dir / "REF_XAM_DAI_CA.png"
    for p in (muop_p, cau_p, xam_p):
        if not p.exists():
            raise FileNotFoundError(f"Missing pet reference sheet: {p}")

    # Extract clean front figures with canonical relative heights:
    # Muop Cam (0.86) : Cau Vang (1.00) : Xam Dai Ca (0.84)
    cau_h = 840
    muop_img = resize_to_height(extract_front_figure(muop_p, crop_right_ratio=0.35), int(round(cau_h * 0.86)))
    cau_img = resize_to_height(extract_front_figure(cau_p, crop_right_ratio=0.36), cau_h)
    xam_img = resize_to_height(extract_front_figure(xam_p, crop_right_ratio=0.36), int(round(cau_h * 0.84)))

    canvas_w, canvas_h = 1920, 1080
    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    baseline_y = 975  # Shared floor baseline

    figs: Tuple[Image.Image, ...] = (muop_img, cau_img, xam_img)
    total_w = sum(im.width for im in figs)
    gap = max(60, (canvas_w - total_w - 220) // 2)
    start_x = (canvas_w - (total_w + gap * 2)) // 2

    cur_x = start_x
    for im in figs:
        y = baseline_y - im.height
        canvas.paste(im, (cur_x, y))
        cur_x += im.width + gap

    out_path = refs_dir / "REF_PETS_TRIO.png"
    canvas.save(out_path, format="PNG", optimize=True)
    print(
        f"✔ Built {out_path} ({canvas_w}x{canvas_h}) | "
        f"Muop={muop_img.size}, CauVang={cau_img.size}, Xam={xam_img.size}"
    )
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 1-chip canonical REF_PETS_TRIO.png reference sheet")
    parser.add_argument("--series", default="dai-chien-chung-cu")
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parent.parent
    build_pets_trio(workspace / "series" / args.series)


if __name__ == "__main__":
    main()
