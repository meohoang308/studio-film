"""
OpenCV Automatic Divider-Line Detector & High-Resolution 2x2 / 3x3 Storyboard Grid Slicer
(`scripts/slice_storyboard_grids.py`).

Slices a single-canvas Nano Banana Pro `2x2` (4-panel) or `3x3` (9-panel) vertical `9:16` Master Grid
into borderless, razor-sharp `756x1344` (`9:16`) Start-Frame PNGs in `renders/<shot_id>_start.png`:
- Automatically locates exact horizontal and vertical divider/gutter lines near 1/2 (or 1/3, 2/3) via gradient/luminance profiling.
- Trims 100% of divider lines + outer edge borders so zero black/white bars ever leak into Veo / Omni 1.2!
- Applies exact `9:16` aspect-locked center-crop + Lanczos4 interpolation + gentle tactile clay unsharp mask.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, load_studio_config

console = Console()


def find_split_axis(img_gray: np.ndarray, axis: int, target_frac: float, search_tol: float = 0.045) -> int:
    """
    Finds the exact pixel index of a horizontal (`axis=0`, row index) or vertical (`axis=1`, col index)
    divider line around `target_frac` by locating the minimum row/col variance (uniform black/white divider line).
    """
    length = img_gray.shape[0] if axis == 0 else img_gray.shape[1]
    center = int(round(length * target_frac))
    delta = max(8, int(round(length * search_tol)))
    lo, hi = max(0, center - delta), min(length - 1, center + delta)

    band = img_gray[lo : hi + 1, :] if axis == 0 else img_gray[:, lo : hi + 1]
    # A solid divider line (black or white) has minimal standard deviation across the perpendicular axis
    stds = band.std(axis=1 if axis == 0 else 0)
    best_offset = int(np.argmin(stds))
    if float(stds[best_offset]) < 28.0:
        return lo + best_offset
    return center


def trim_uniform_border(panel: np.ndarray, max_trim_frac: float = 0.035) -> np.ndarray:
    """Strips any residual solid black/white divider pixels along all 4 edges of a sliced panel."""
    h, w = panel.shape[:2]
    gray = cv2.cvtColor(panel, cv2.COLOR_BGR2GRAY)
    max_y = max(4, int(round(h * max_trim_frac)))
    max_x = max(4, int(round(w * max_trim_frac)))

    def is_border_line(arr_1d: np.ndarray) -> bool:
        mean_v = float(arr_1d.mean())
        std_v = float(arr_1d.std())
        return std_v < 18.0 and (mean_v < 38.0 or mean_v > 225.0)

    top = 0
    while top < max_y and is_border_line(gray[top, :]):
        top += 1
    bottom = h
    while (h - bottom) < max_y and bottom > top + 20 and is_border_line(gray[bottom - 1, :]):
        bottom -= 1
    left = 0
    while left < max_x and is_border_line(gray[:, left]):
        left += 1
    right = w
    while (w - right) < max_x and right > left + 20 and is_border_line(gray[:, right - 1]):
        right -= 1

    # Add a 1.2% clean inner safety inset so anti-aliased gutter shadows never survive
    inset_y = max(3, int(round((bottom - top) * 0.012)))
    inset_x = max(3, int(round((right - left) * 0.012)))
    y0, y1 = top + inset_y, bottom - inset_y
    x0, x1 = left + inset_x, right - inset_x
    return panel[y0:y1, x0:x1]


def center_crop_aspect_and_upscale(
    panel: np.ndarray,
    out_w: int = 756,
    out_h: int = 1344,
) -> np.ndarray:
    """Locks exact 9:16 aspect ratio with zero stretching and upscales cleanly with subtle clay crispness."""
    h, w = panel.shape[:2]
    target_ratio = out_w / float(out_h)
    cur_ratio = w / float(h)

    if cur_ratio > target_ratio:
        new_w = int(round(h * target_ratio))
        x0 = max(0, (w - new_w) // 2)
        cropped = panel[:, x0 : x0 + new_w]
    else:
        new_h = int(round(w / target_ratio))
        y0 = max(0, (h - new_h) // 2)
        cropped = panel[y0 : y0 + new_h, :]

    resized = cv2.resize(cropped, (out_w, out_h), interpolation=cv2.INTER_LANCZOS4)
    # Gentle unsharp mask (`amount=0.28`) so sliced 2x2/3x3 panels match standalone 1K sharpness
    blurred = cv2.GaussianBlur(resized, (0, 0), sigmaX=1.05)
    sharpened = cv2.addWeighted(resized, 1.28, blurred, -0.28, 0)
    return sharpened


def slice_grid_image(
    grid_img_path: Path,
    shot_ids: List[str],
    renders_dir: Path,
    layout: str = "2x2",
    out_size: Tuple[int, int] = (756, 1344),
) -> List[Path]:
    img = cv2.imread(str(grid_img_path))
    if img is None:
        raise FileNotFoundError(f"Cannot read grid image: {grid_img_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    if layout == "2x2":
        assert len(shot_ids) == 4, f"2x2 grid expects 4 shot_ids, got {len(shot_ids)}"
        y_splits = [0, find_split_axis(gray, axis=0, target_frac=0.5), h]
        x_splits = [0, find_split_axis(gray, axis=1, target_frac=0.5), w]
        rows, cols = 2, 2
    elif layout == "3x3":
        assert len(shot_ids) == 9, f"3x3 grid expects 9 shot_ids, got {len(shot_ids)}"
        y_splits = [
            0,
            find_split_axis(gray, axis=0, target_frac=1.0 / 3.0),
            find_split_axis(gray, axis=0, target_frac=2.0 / 3.0),
            h,
        ]
        x_splits = [
            0,
            find_split_axis(gray, axis=1, target_frac=1.0 / 3.0),
            find_split_axis(gray, axis=1, target_frac=2.0 / 3.0),
            w,
        ]
        rows, cols = 3, 3
    else:
        raise ValueError(f"Unsupported layout: {layout}")

    renders_dir.mkdir(parents=True, exist_ok=True)
    saved: List[Path] = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            raw_cell = img[y_splits[r] : y_splits[r + 1], x_splits[c] : x_splits[c + 1]]
            clean_cell = trim_uniform_border(raw_cell)
            final_png = center_crop_aspect_and_upscale(clean_cell, out_w=out_size[0], out_h=out_size[1])
            out_path = renders_dir / f"{shot_ids[idx]}_start.png"
            cv2.imwrite(str(out_path), final_png)
            saved.append(out_path)
            idx += 1

    console.print(
        f"[bold green]✂ Sliced {layout} Master Grid {grid_img_path.name} ({w}x{h}) -> {', '.join(p.name for p in saved)}[/bold green]"
    )
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description="Slice 2x2 or 3x3 Master Storyboard Grids into 9:16 Start-Frames")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--grid-id", default=None, help="Slice a specific grid_id or all grids present in renders/grids/")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    ep_dir = get_episode_dir(cfg["active_series"], args.episode)
    manifest_path = ep_dir / "flow_batches" / "master_grids_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    grids_dir = ep_dir / "renders" / "grids"
    renders_dir = ep_dir / "renders"

    for g in manifest["grids"]:
        gid = g["grid_id"]
        if args.grid_id and gid != args.grid_id:
            continue
        candidates = list(grids_dir.glob(f"{gid}.*"))
        if not candidates:
            console.print(f"[yellow]Skipping {gid} (no image in {grids_dir})[/yellow]")
            continue
        slice_grid_image(candidates[0], g["shot_ids"], renders_dir, layout=g["layout"])


if __name__ == "__main__":
    main()
