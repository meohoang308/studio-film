"""
Build metric-calibrated transparent RGBA character standee cutouts (`front`, `side`, `back`)
from each character's white-background turnaround sheet (`assets/characters/sheets/<CODE>.png`).

Pure OpenCV + NumPy ($0 AI credit, < 2s for entire cast).
Uses border-connected white background removal so internal white highlights (eyes, snaggletooth,
stripes, apron trims) stay 100% opaque while outer edges get white-fringe decontamination.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from scripts.media_utils import get_series_dir, load_studio_config


def find_horizontal_view_spans(bgr: np.ndarray, expected_views: int = 3) -> List[Tuple[int, int]]:
    """Splits a white-background turnaround sheet horizontally into [front, side, back] X spans."""
    h, w = bgr.shape[:2]
    b, g, r = bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2]
    min_c = np.minimum(np.minimum(b, g), r)
    max_c = np.maximum(np.maximum(b, g), r)
    fg = ((min_c < 244) | ((max_c.astype(np.int16) - min_c.astype(np.int16)) > 12)).astype(np.uint8)
    col_counts = fg.sum(axis=0)
    # Ignore sparse whisper-thin anti-aliased fringes (< 1.5% height) so close views stay separated
    col_has = col_counts > max(6, int(h * 0.015))

    spans: List[Tuple[int, int]] = []
    in_span = False
    x0 = 0
    for x, has in enumerate(col_has):
        if has and not in_span:
            in_span = True
            x0 = x
        elif not has and in_span:
            if x - x0 > 20:
                spans.append((x0, x))
            in_span = False
    if in_span and (w - x0) > 20:
        spans.append((x0, w))

    # Merge tiny isolated fragments (e.g. whisker stray px) if > expected_views
    while len(spans) > expected_views:
        gaps = [spans[i + 1][0] - spans[i][1] for i in range(len(spans) - 1)]
        m_idx = int(np.argmin(gaps))
        spans[m_idx : m_idx + 2] = [(spans[m_idx][0], spans[m_idx + 1][1])]

    # If a wide 16:9 sheet still merged 2+ adjacent views (e.g. MUOP_CAM ear touching tail), split at min-density valley
    while len(spans) < expected_views and w > h * 1.35:
        widest_idx = int(np.argmax([b - a for a, b in spans]))
        wa, wb = spans[widest_idx]
        if (wb - wa) < int(w * 0.42):
            break
        mid_a = wa + int((wb - wa) * 0.30)
        mid_b = wa + int((wb - wa) * 0.70)
        valley_rel = int(np.argmin(col_counts[mid_a:mid_b]))
        split_x = mid_a + valley_rel
        spans[widest_idx : widest_idx + 1] = [(wa, split_x), (split_x + 1, wb)]

    if not spans:
        return [(0, w)]
    return spans


def extract_clean_bgra_cutout(crop_bgr: np.ndarray) -> np.ndarray:
    """Removes border-connected pure-white background while keeping interior whites 100% opaque."""
    pad = 8
    padded = cv2.copyMakeBorder(crop_bgr, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    hsv = cv2.cvtColor(padded, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(padded, cv2.COLOR_BGR2GRAY)

    # Candidate background pixels: very bright AND very low saturation
    bg_cand = ((gray >= 238) & (hsv[:, :, 1] <= 24)).astype(np.uint8)
    num_labels, labels = cv2.connectedComponents(bg_cand, connectivity=8)

    border_labels = set(np.unique(labels[0, :]).tolist())
    border_labels.update(np.unique(labels[-1, :]).tolist())
    border_labels.update(np.unique(labels[:, 0]).tolist())
    border_labels.update(np.unique(labels[:, -1]).tolist())
    border_labels.discard(0)

    is_bg = np.isin(labels, list(border_labels)) if border_labels else np.zeros_like(gray, dtype=bool)
    alpha = np.where(is_bg, 0, 255).astype(np.uint8)

    # Clean 1px soft anti-aliased edge + subtle white-halo decontamination
    alpha_f = alpha.astype(np.float32) / 255.0
    blurred_a = cv2.GaussianBlur(alpha_f, (3, 3), 0.75)
    # Keep solid interior strictly 1.0 and outer background strictly 0.0; feather only 1px rim
    rim_mask = (blurred_a > 0.02) & (blurred_a < 0.98)
    final_a = np.where(rim_mask, blurred_a, alpha_f)
    final_a[is_bg & ~rim_mask] = 0.0

    # Decontaminate white background bleed along semi-transparent edge pixels
    rgb_f = padded.astype(np.float32)
    edge_decon = rim_mask & (final_a >= 0.15)
    for c in range(3):
        ch = rgb_f[:, :, c]
        ch[edge_decon] = np.clip((ch[edge_decon] - (1.0 - final_a[edge_decon]) * 255.0) / final_a[edge_decon], 0.0, 255.0)

    bgra = np.dstack([rgb_f.astype(np.uint8), np.clip(final_a * 255.0, 0, 255).astype(np.uint8)])

    # Crop tightly to non-transparent character bounds (foot bottom = exact h-1)
    ys, xs = np.where(bgra[:, :, 3] > 20)
    if len(ys) == 0 or len(xs) == 0:
        return bgra[pad:-pad, pad:-pad]
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    return bgra[y0:y1, x0:x1]


def build_standees(series_slug: str, force: bool = False) -> Path:
    sdir = get_series_dir(series_slug)
    roster_path = sdir / "assets" / "characters" / "character_roster.json"
    roster = json.loads(roster_path.read_text(encoding="utf-8"))

    out_dir = sdir / "assets" / "standees"
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_chars: Dict[str, Any] = {}
    view_names = ("front", "side", "back")

    for ch in roster.get("characters", []):
        cid = ch["id"]
        code = ch["canonical_code"]
        sheet_rel = ch.get("sheet_png") or f"assets/characters/sheets/{code}.png"
        sheet_path = sdir / sheet_rel
        if not sheet_path.exists():
            print(f"[standees] WARN: missing sheet for {cid} at {sheet_path}")
            continue

        bgr = cv2.imread(str(sheet_path), cv2.IMREAD_COLOR)
        if bgr is None:
            print(f"[standees] WARN: unreadable sheet {sheet_path}")
            continue

        spans = find_horizontal_view_spans(bgr, expected_views=3)
        height_cm = float(ch.get("height_cm", 75))
        # Compact chair-fit clay adult doll factor (0.85) keeps humans cleanly below 1.78m fridge & 2.15m door
        visual_height_m = round((height_cm / 100.0) * (0.85 if height_cm >= 120.0 else 1.0), 3)

        views_meta: Dict[str, Any] = {}
        for idx, vname in enumerate(view_names):
            span = spans[idx] if idx < len(spans) else spans[0]
            x0, x1 = max(0, span[0] - 4), min(bgr.shape[1], span[1] + 4)
            crop = bgr[:, x0:x1]
            out_png = out_dir / f"{code}_{vname}.png"
            if force or not out_png.exists():
                bgra = extract_clean_bgra_cutout(crop)
                cv2.imwrite(str(out_png), bgra)
            else:
                bgra = cv2.imread(str(out_png), cv2.IMREAD_UNCHANGED)
            vh, vw = bgra.shape[:2]
            views_meta[vname] = {
                "file": out_png.name,
                "width": int(vw),
                "height": int(vh),
                "aspect": round(vw / max(1.0, float(vh)), 4),
            }

        manifest_chars[cid] = {
            "id": cid,
            "canonical_code": code,
            "height_cm": height_cm,
            "visual_height_m": visual_height_m,
            "views": views_meta,
        }
        print(
            f"  OK {code:12s} | height={height_cm:5.1f}cm -> visual_3d={visual_height_m:.3f}m | "
            + ", ".join(f"{k}={v['width']}x{v['height']}" for k, v in views_meta.items())
        )

    man_path = out_dir / "standee_manifest.json"
    man_path.write_text(
        json.dumps({"series_slug": series_slug, "characters": manifest_chars}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[standees] Built {len(manifest_chars)} character standee sets -> {man_path}")
    return man_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build metric RGBA standee cutouts from turnaround sheets")
    parser.add_argument("--series", default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    build_standees(cfg["active_series"], force=args.force)


if __name__ == "__main__":
    main()
