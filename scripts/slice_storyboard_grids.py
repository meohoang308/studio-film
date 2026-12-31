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


def find_split_axis(
    img_gray: np.ndarray,
    axis: int,
    target_frac: float,
    search_tol: float = 0.045,
    max_divider_std: float = 28.0,
) -> Tuple[int, bool, float]:
    """
    Finds the exact pixel index of a horizontal (`axis=0`, row index) or vertical (`axis=1`, col index)
    divider line around `target_frac` by locating the minimum row/col variance (uniform black/white divider line).
    Returns `(pixel_index, divider_found, min_std)` so callers can hard-reject broken AI layouts!
    """
    length = img_gray.shape[0] if axis == 0 else img_gray.shape[1]
    center = int(round(length * target_frac))
    delta = max(8, int(round(length * search_tol)))
    lo, hi = max(0, center - delta), min(length - 1, center + delta)

    band = img_gray[lo : hi + 1, :] if axis == 0 else img_gray[:, lo : hi + 1]
    # A solid divider line (black or white) has minimal standard deviation across the perpendicular axis
    stds = band.std(axis=1 if axis == 0 else 0)
    best_offset = int(np.argmin(stds))
    min_std = float(stds[best_offset])
    if min_std < max_divider_std:
        return lo + best_offset, True, min_std
    return center, False, min_std


def trim_uniform_border(panel: np.ndarray, max_trim_frac: float = 0.06) -> np.ndarray:
    """Strips any residual solid/anti-aliased black/white divider lines or dark pillarboxes along all 4 edges."""
    h, w = panel.shape[:2]
    gray = cv2.cvtColor(panel, cv2.COLOR_BGR2GRAY)
    max_y = max(4, int(round(h * max_trim_frac)))
    max_x = max(4, int(round(w * max_trim_frac)))
    max_pillar_x = max(max_x, int(round(w * 0.15)))

    def is_border_line(arr_1d: np.ndarray) -> bool:
        mean_v = float(arr_1d.mean())
        std_v = float(arr_1d.std())
        return std_v < 24.0 and (mean_v < 42.0 or mean_v > 212.0)

    def is_dark_pillarbox(arr_1d: np.ndarray) -> bool:
        return float(arr_1d.mean()) < 18.0 and float(arr_1d.std()) < 12.0

    top = 0
    while top < max_y and is_border_line(gray[top, :]):
        top += 1
    bottom = h
    while (h - bottom) < max_y and bottom > top + 20 and is_border_line(gray[bottom - 1, :]):
        bottom -= 1
    left = 0
    while left < max_pillar_x and ((left < max_x and is_border_line(gray[:, left])) or is_dark_pillarbox(gray[:, left])):
        left += 1
    right = w
    while (
        (w - right) < max_pillar_x
        and right > left + 20
        and (((w - right) < max_x and is_border_line(gray[:, right - 1])) or is_dark_pillarbox(gray[:, right - 1]))
    ):
        right -= 1

    # Add a 2.0% clean inner safety inset so anti-aliased gutter shadows never survive
    inset_y = max(4, int(round((bottom - top) * 0.020)))
    inset_x = max(4, int(round((right - left) * 0.020)))
    y0, y1 = top + inset_y, bottom - inset_y
    x0, x1 = left + inset_x, right - inset_x
    if y1 <= y0 + 20 or x1 <= x0 + 20:
        return panel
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
    high_res_size: Tuple[int, int] = (1080, 1920),
    skip_existing: bool = False,
    require_divider: bool = True,
    aspect_ratio: str = "9:16",
) -> List[Path]:
    img = cv2.imread(str(grid_img_path))
    if img is None:
        raise FileNotFoundError(f"Cannot read grid image: {grid_img_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    missing_dividers: List[str] = []
    if layout == "2x2":
        assert len(shot_ids) == 4, f"2x2 grid expects 4 shot_ids, got {len(shot_ids)}"
        y_mid, y_ok, y_std = find_split_axis(gray, axis=0, target_frac=0.5)
        x_mid, x_ok, x_std = find_split_axis(gray, axis=1, target_frac=0.5)
        if not y_ok:
            missing_dividers.append(f"horizontal@50% (min_std={y_std:.1f})")
        if not x_ok:
            missing_dividers.append(f"vertical@50% (min_std={x_std:.1f})")
        y_splits = [0, y_mid, h]
        x_splits = [0, x_mid, w]
        rows, cols = 2, 2
    elif layout == "3x3":
        assert len(shot_ids) == 9, f"3x3 grid expects 9 shot_ids, got {len(shot_ids)}"
        y1, y1_ok, y1_std = find_split_axis(gray, axis=0, target_frac=1.0 / 3.0)
        y2, y2_ok, y2_std = find_split_axis(gray, axis=0, target_frac=2.0 / 3.0)
        x1, x1_ok, x1_std = find_split_axis(gray, axis=1, target_frac=1.0 / 3.0)
        x2, x2_ok, x2_std = find_split_axis(gray, axis=1, target_frac=2.0 / 3.0)
        for lbl, ok, st in (
            ("horizontal@33%", y1_ok, y1_std),
            ("horizontal@66%", y2_ok, y2_std),
            ("vertical@33%", x1_ok, x1_std),
            ("vertical@66%", x2_ok, x2_std),
        ):
            if not ok:
                missing_dividers.append(f"{lbl} (min_std={st:.1f})")
        y_splits = [0, y1, y2, h]
        x_splits = [0, x1, x2, w]
        rows, cols = 3, 3
    else:
        raise ValueError(f"Unsupported layout: {layout}")

    if require_divider and missing_dividers:
        raise RuntimeError(
            f"Grid layout validation failed for {grid_img_path.name} ({layout}): "
            f"missing clean divider line(s) {', '.join(missing_dividers)} — trigger retry instead of slicing misaligned panels!"
        )

    renders_dir.mkdir(parents=True, exist_ok=True)
    saved: List[Path] = []
    skipped: List[str] = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            sid = shot_ids[idx]
            out_path = renders_dir / f"{sid}_start.png"
            idx += 1
            if skip_existing and out_path.exists() and out_path.stat().st_size > 25_000:
                skipped.append(out_path.name)
                saved.append(out_path)
                continue
            raw_cell = img[y_splits[r] : y_splits[r + 1], x_splits[c] : x_splits[c + 1]]
            clean_cell = trim_uniform_border(raw_cell)
            cell_h, cell_w = clean_cell.shape[:2]
            if cell_h < 120 or cell_w < 80:
                raise RuntimeError(
                    f"Grid {grid_img_path.name} panel {sid} collapsed to invalid size ({cell_w}x{cell_h})"
                )
            cell_aspect = cell_w / float(cell_h)
            if aspect_ratio == "16:9":
                if not (1.38 <= cell_aspect <= 2.15):
                    raise RuntimeError(
                        f"Grid {grid_img_path.name} panel {sid} has skewed aspect ratio ({cell_aspect:.3f}, expected ~1.778 for 16:9)"
                    )
            else:
                if not (0.42 <= cell_aspect <= 0.72):
                    raise RuntimeError(
                        f"Grid {grid_img_path.name} panel {sid} has skewed aspect ratio ({cell_aspect:.3f}, expected ~0.5625 for 9:16)"
                    )
            cell_std = float(cv2.cvtColor(clean_cell, cv2.COLOR_BGR2GRAY).std())
            if cell_std < 5.0:
                raise RuntimeError(
                    f"Grid {grid_img_path.name} panel {sid} appears blank/solid (gray std={cell_std:.2f})"
                )
            # Auto-preserve higher resolution (up to 1080x1920) if a 4K grid was supplied!
            eff_w, eff_h = high_res_size if cell_w >= high_res_size[0] else out_size
            final_png = center_crop_aspect_and_upscale(clean_cell, out_w=eff_w, out_h=eff_h)
            cv2.imwrite(str(out_path), final_png)
            if not out_path.exists() or out_path.stat().st_size < 20_000:
                raise RuntimeError(f"Sliced panel {out_path.name} is unexpectedly small/corrupt")
            saved.append(out_path)

    skip_note = f" (preserved existing: {', '.join(skipped)})" if skipped else ""
    console.print(
        f"[bold green]✂ Sliced {layout} Master Grid {grid_img_path.name} ({w}x{h}) -> {', '.join(p.name for p in saved)}{skip_note}[/bold green]"
    )
    return saved


def main() -> None:
    parser = argparse.ArgumentParser(description="Slice 2x2 or 3x3 Master Storyboard Grids into 9:16 or 16:9 Start-Frames")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--grid-id", default=None, help="Slice a specific grid_id or all grids present in renders/grids/")
    parser.add_argument("--aspect", choices=["9:16", "16:9"], default=None, help="Override aspect ratio (defaults to manifest aspect_ratio or 9:16)")
    parser.add_argument("--out-width", type=int, default=None, help="Override panel output width (default from studio.config.json)")
    parser.add_argument("--out-height", type=int, default=None, help="Override panel output height (default from studio.config.json)")
    parser.add_argument("--skip-existing", action="store_true", help="Do not overwrite already-existing *_start.png panels")
    parser.add_argument("--allow-fallback-center", action="store_true", help="Allow slicing at exact 50% center even if no divider line is detected")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    rules = cfg.get("director_and_grid_defaults", {}).get("hybrid_grid_rules", {})
    cfg_out = rules.get("sliced_panel_output_size", [756, 1344])
    cfg_hi = rules.get("high_res_panel_output_size", [1080, 1920])
    require_div = bool(rules.get("require_strict_grid_dividers", True)) and not args.allow_fallback_center

    ep_dir = get_episode_dir(cfg["active_series"], args.episode)
    manifest_path = ep_dir / "flow_batches" / "master_grids_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    aspect_ratio = str(args.aspect or manifest.get("aspect_ratio") or (cfg.get("series_meta") or {}).get("aspect_ratio") or "9:16")
    if aspect_ratio == "16:9":
        out_size = (int(args.out_width or 1280), int(args.out_height or 720))
        high_res_size = (1920, 1080)
    else:
        out_size = (
            int(args.out_width or cfg_out[0]),
            int(args.out_height or cfg_out[1]),
        )
        high_res_size = (int(cfg_hi[0]), int(cfg_hi[1]))
    grids_dir = ep_dir / "renders" / "grids"
    renders_dir = ep_dir / "renders"

    sliced_grids = 0
    for g in manifest["grids"]:
        gid = g["grid_id"]
        if args.grid_id and gid != args.grid_id:
            continue
        candidates = list(grids_dir.glob(f"{gid}.*"))
        if not candidates:
            if args.grid_id:
                raise FileNotFoundError(f"Requested grid image {gid}.* not found in {grids_dir}")
            console.print(f"[yellow]Skipping {gid} (no image in {grids_dir})[/yellow]")
            continue
        slice_grid_image(
            candidates[0],
            g["shot_ids"],
            renders_dir,
            layout=g["layout"],
            out_size=out_size,
            high_res_size=high_res_size,
            skip_existing=args.skip_existing,
            require_divider=require_div,
            aspect_ratio=aspect_ratio,
        )
        sliced_grids += 1
    if args.grid_id and sliced_grids == 0:
        raise RuntimeError(f"Grid ID '{args.grid_id}' not found in {manifest_path}")


if __name__ == "__main__":
    main()
