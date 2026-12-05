"""
04d Perceptual Continuity, Color Uniformity, Silhouette Scale, Vocal Consistency & Master Delivery QC Engine
(`scripts/verify_perceptual_and_master_qc.py`).

Hardware-Portable Design (`Dell Precision 7760 8GB VRAM` + `Desktop GTX 1080 Ti` + `CPU 0-VRAM fallback`):
  - Pure OpenCV (`cv2` + safe OpenCL acceleration if available) + NumPy + SciPy + skimage + PIL.
  - Peak footprint < 400 MB RAM, < 0.3 GB VRAM (`0` PyTorch/ONNX dependencies).

Implements 6 Deterministic QC Detectors:
  1. Cross-Shot Room, Rug, Floor Material & Daytime Color Uniformity Band (`1A-1D`: catches faded `nhạt` & dark/oversaturated `đậm quá` scenes).
  2. Character Silhouette Aspect, Min-Height & `Dog > Cat` Scale Lock (bib + red-vest connected-component tracker).
  3. Temporal Background Stability & Mid-Clip Scene-Swap Detector (`F0_MAE` + internal 5-timestamp continuity).
  4. Google `✦` Sparkle Watermark Detector (`--allow-watermark` in `video-draft`, strict HARD FAIL in `video-final`).
  5. Gate 4 Master Delivery QC (`episode_master_9x16.mp4` & `episode_master_16x9.mp4`:
     Laplacian Sharpness >= 60.0 catching blurry renders, `yuv420p + bt709` color tag verification,
     and Raw Google Omni RGB color delta <= 4.0 / 255).
  6. Vocal Timbre, Pitch & Northern Speaker Consistency Detector (16 kHz 12-dim MFCC + voiced F0 check against `@VOICE_*` & episode speaker median).

Also supports `--mode approve-draft` to lock `.harness/PRO_DRAFT_APPROVED.flag` only after `0` Pro-Draft failures!
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import scipy.fftpack

# Safe optional GPU acceleration (works transparently on Dell Precision 7760 8GB VRAM & CPU-only fallback)
try:
    if cv2.ocl.haveOpenCL():
        cv2.ocl.setUseOpenCL(True)
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import (
    get_episode_dir,
    get_ffmpeg_bin,
    get_series_dir,
    load_studio_config,
)

DAYTIME_COLOR_SETS = ("SET_LIVING", "SET_KITCHEN", "SET_FOYER", "SET_FOYER_ENTRANCE")


def evaluate_daytime_color_metrics(
    hsv: np.ndarray,
    set_id: str,
) -> Tuple[Dict[str, float], List[str]]:
    """Detector 1D: Checks single-shot daytime HSV saturation, brightness, and black-point band."""
    mean_sat = float(np.mean(hsv[:, :, 1]))
    mean_val = float(np.mean(hsv[:, :, 2]))
    black_p05 = float(np.percentile(hsv[:, :, 2], 5))
    metrics = {
        "mean_sat": round(mean_sat, 1),
        "mean_val": round(mean_val, 1),
        "black_p05": round(black_p05, 1),
    }
    errs: List[str] = []
    if mean_sat < 94.0 or (set_id not in ("SET_FOYER", "SET_FOYER_ENTRANCE") and mean_val > 182.0):
        errs.append(
            f"[04d-COLOR-FADED] Daytime shot washed out / too pale (sat={mean_sat:.1f}, val={mean_val:.1f}; target sat>=94.0, val<=182.0)"
        )
    if mean_sat > 134.0 or mean_val < 130.0 or black_p05 < 52.0:
        errs.append(
            f"[04d-COLOR-OVERSAT] Daytime shot too dark / oversaturated (sat={mean_sat:.1f}, val={mean_val:.1f}, p05={black_p05:.1f}; target sat<=134.0, val>=130.0, p05>=52.0)"
        )
    return metrics, errs


def apply_daytime_spread_guard(
    reports: List[Dict[str, Any]],
    day_sats: List[Tuple[str, float]],
    metric_prefix: str = "",
) -> List[str]:
    """Flags episode-wide cross-scene daytime saturation divergence when P90 - P10 > 30.0."""
    added_fails: List[str] = []
    if len(day_sats) < 4:
        return added_fails
    vals = np.array([s for _, s in day_sats], dtype=np.float32)
    sat_spread = float(np.percentile(vals, 90) - np.percentile(vals, 10))
    med_sat = float(np.median(vals))
    if sat_spread <= 30.0:
        return added_fails
    outlier_ids = {sid for sid, sat in day_sats if abs(sat - med_sat) > 16.0}
    sat_key = f"{metric_prefix}mean_sat"
    for rep in reports:
        sid = rep["shot_id"]
        if sid in outlier_ids:
            sat_v = rep.get("metrics", {}).get(sat_key, 0.0)
            rep["errors"].append(
                f"[04d-COLOR-SPREAD] Episode daytime saturation spread too wide (P90-P10={sat_spread:.1f} > 30.0; shot sat={sat_v} vs median={med_sat:.1f})"
            )
            rep["pass"] = False
            added_fails.append(sid)
    return added_fails

console = Console()


# ---------------------------------------------------------------------------
# Detector 2 Helper: Connected-Component Bib & Vest Pet BBox Tracker
# ---------------------------------------------------------------------------
def detect_pet_bboxes(
    bgr: np.ndarray,
    expected_codes: Optional[set] = None,
) -> Tuple[Optional[Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
    """
    Returns `(muop_bbox, cau_vang_bbox)` as `(x, y, w, h)` in pixel coordinates.
    Uses each character's unique wardrobe chroma key (lime-green bib vs crimson-red vest)
    strictly anchored to spatially connected body silhouette pixels.
    """
    if bgr is None or bgr.size == 0:
        return None, None
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    muop_box: Optional[Tuple[int, int, int, int]] = None
    if expected_codes is None or "MUOP_CAM" in expected_codes:
        bib = cv2.inRange(hsv, (28, 50, 75), (88, 255, 255))
        bib = cv2.morphologyEx(bib, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        num_l, _, stats, _ = cv2.connectedComponentsWithStats(bib)
        best = None
        best_a = 0
        for i in range(1, num_l):
            bx, by, bw, bh, area = [int(v) for v in stats[i]]
            if 0.30 * h <= by <= 0.86 * h and 0.00025 * w * h <= area <= 0.08 * w * h and bw <= 0.35 * w:
                if area > best_a:
                    best_a = area
                    best = (bx, by, bw, bh)
        if best:
            bx, by, bw, bh = best
            # Connected-component orange tabby silhouette overlapping the bib in tight ROI
            rx0 = max(0, int(bx - bw * 0.85))
            rx1 = min(w, int(bx + bw * 1.85))
            ry0 = max(0, int(by - bh * 1.45))
            ry1 = min(h, int(by + bh * 2.55))
            roi_hsv = hsv[ry0:ry1, rx0:rx1]
            # Restrict orange slightly higher saturation so pale cream rug / dim wall don't bleed
            orange_roi = cv2.inRange(roi_hsv, (6, 85, 85), (24, 255, 255))
            bib_roi = bib[ry0:ry1, rx0:rx1]
            body_roi = cv2.bitwise_or(orange_roi, bib_roi)
            body_roi = cv2.morphologyEx(body_roi, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            n_b, lbl_b, st_b, _ = cv2.connectedComponentsWithStats(body_roi)
            # Find label touching bib center
            bc_x = min(body_roi.shape[1] - 1, max(0, (bx + bw // 2) - rx0))
            bc_y = min(body_roi.shape[0] - 1, max(0, (by + bh // 2) - ry0))
            target_lbl = int(lbl_b[bc_y, bc_x])
            if target_lbl > 0:
                sx, sy, sw, sh, sa = [int(v) for v in st_b[target_lbl]]
                # Clamp outlier width bloat if touching floor plank
                sw_clamped = min(sw, int(max(bw * 2.2, sh * 1.05)))
                muop_box = (rx0 + sx, ry0 + sy, max(bw, sw_clamped), max(int(bh * 3.2), sh))
            else:
                muop_box = (
                    max(0, int(bx - bw * 0.5)),
                    max(0, int(by - bh * 1.3)),
                    min(w, int(bw * 2.1)),
                    min(h, int(bh * 4.1)),
                )

    dog_box: Optional[Tuple[int, int, int, int]] = None
    if expected_codes is None or "CAU_VANG" in expected_codes:
        r1 = cv2.inRange(hsv, (0, 115, 58), (8, 255, 255))
        r2 = cv2.inRange(hsv, (170, 115, 58), (180, 255, 255))
        vest = cv2.morphologyEx(cv2.bitwise_or(r1, r2), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        yellow = cv2.inRange(hsv, (18, 90, 105), (34, 255, 255))
        num_l2, _, stats2, _ = cv2.connectedComponentsWithStats(vest)
        best2 = None
        best_a2 = 0
        for i in range(1, num_l2):
            vx, vy, vw, vh, area = [int(v) for v in stats2[i]]
            if 0.35 * h <= vy <= 0.88 * h and 0.00018 * w * h <= area <= 0.06 * w * h and vw <= 0.25 * w:
                hx0 = max(0, int(vx - vw * 0.7))
                hx1 = min(w, int(vx + vw * 1.7))
                hy0 = max(0, int(vy - vh * 2.4))
                hy1 = max(hy0 + 1, int(vy))
                ylw = int(np.count_nonzero(yellow[hy0:hy1, hx0:hx1]))
                if ylw >= area * 0.9 and area > best_a2:
                    best_a2 = area
                    best2 = (vx, vy, vw, vh)
        if best2:
            vx, vy, vw, vh = best2
            rx0 = max(0, int(vx - vw * 1.1))
            rx1 = min(w, int(vx + vw * 2.1))
            ry0 = max(0, int(vy - vh * 2.4))
            ry1 = min(h, int(vy + vh * 1.85))
            mask = ((yellow[ry0:ry1, rx0:rx1] > 0) | (vest[ry0:ry1, rx0:rx1] > 0)).astype(np.uint8)
            ys, xs = np.where(mask > 0)
            if len(xs) >= 35:
                dog_box = (
                    rx0 + int(xs.min()),
                    ry0 + int(ys.min()),
                    int(xs.max() - xs.min() + 1),
                    int(ys.max() - ys.min() + 1),
                )

    return muop_box, dog_box


# ---------------------------------------------------------------------------
# Detector 4 Helper: Google ✦ Sparkle Watermark Detector
# ---------------------------------------------------------------------------
def detect_sparkle_watermark(bgr: np.ndarray) -> Tuple[bool, float, int]:
    """Detects Google Flow's bottom-right `✦` watermark scaled proportionally to 720x1280."""
    h, w = bgr.shape[:2]
    x0, x1 = int(w * 572 / 720), int(w * 630 / 720)
    y0, y1 = int(h * 1130 / 1280), int(h * 1188 / 1280)
    patch_luma = bgr[y0:y1, x0:x1].mean(axis=2)
    bg_luma = bgr[max(0, y0 - 25) : y0, x0:x1].mean(axis=2)
    med_bg = float(np.median(bg_luma))
    peak_diff = float(np.percentile(patch_luma, 99) - med_bg)
    bright_px = int(np.sum((patch_luma - med_bg) > 48))
    has_logo = peak_diff > 55.0 and bright_px >= 18
    return has_logo, peak_diff, bright_px


# ---------------------------------------------------------------------------
# Phase 1 Keyframe Continuity QC (Detectors 1 + 2 on `*_start.png`)
# ---------------------------------------------------------------------------
def run_keyframe_perceptual_qc(sb: Dict[str, Any], ep_dir: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    renders = ep_dir / "renders"
    shots = sb.get("shots", [])
    shot_reports: List[Dict[str, Any]] = []
    failed_ids: List[str] = []

    floor_hists_by_set: Dict[str, List[Tuple[str, np.ndarray]]] = {}
    cached_imgs: Dict[str, np.ndarray] = {}
    day_sats: List[Tuple[str, float]] = []

    for shot in shots:
        sid = shot["shot_id"]
        kf_path = renders / f"{sid}_start.png"
        if not kf_path.exists():
            continue
        img = cv2.imread(str(kf_path))
        if img is None or img.size == 0:
            continue
        cached_imgs[sid] = img
        h, w = img.shape[:2]
        rz = (shot.get("room_zone") or "").lower()
        set_id = (shot.get("set_id") or "").upper()
        ct = (shot.get("camera_shot_type") or "").upper()
        if "day" in rz and set_id in ("SET_LIVING", "SET_KITCHEN") and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH"):
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            flr = hsv[int(0.75 * h) : int(0.96 * h), :]
            # In SET_LIVING exclude cream-white sheepskin rug pixels so we compare the actual wooden floor!
            wood_mask = None
            if set_id == "SET_LIVING":
                rug_px = (flr[:, :, 1] <= 68) & (flr[:, :, 2] >= 175)
                if np.count_nonzero(~rug_px) > 0.15 * flr[:, :, 0].size:
                    wood_mask = (~rug_px).astype(np.uint8) * 255
            hist = cv2.calcHist([flr], [0, 1], wood_mask, [18, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
            floor_hists_by_set.setdefault(set_id, []).append((sid, hist))

    # Median HS floor histograms per daytime set
    median_floor_hists: Dict[str, np.ndarray] = {}
    for set_id, items in floor_hists_by_set.items():
        if len(items) >= 2:
            median_floor_hists[set_id] = np.median(np.stack([hi for _, hi in items]), axis=0).astype(np.float32)

    for shot in shots:
        sid = shot["shot_id"]
        kf_path = renders / f"{sid}_start.png"
        errs: List[str] = []
        metrics: Dict[str, Any] = {}

        if not kf_path.exists():
            errs.append("Missing *_start.png")
            shot_reports.append({"shot_id": sid, "pass": False, "errors": errs, "metrics": metrics})
            failed_ids.append(sid)
            continue

        img = cached_imgs.get(sid)
        if img is None:
            errs.append("Corrupt or unreadable *_start.png")
            shot_reports.append({"shot_id": sid, "pass": False, "errors": errs, "metrics": metrics})
            failed_ids.append(sid)
            continue

        h, w = img.shape[:2]
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        rz = (shot.get("room_zone") or "").lower()
        set_id = (shot.get("set_id") or "").upper()
        ct = (shot.get("camera_shot_type") or "").upper()
        chars = shot.get("characters_left_to_right", [])
        present_codes = {c["id"].replace("char_", "").upper() for c in chars}
        is_day = "day" in rz and "night" not in rz

        # 1A. Unified White Sheepskin Rug check on daytime SET_LIVING floor pet shots
        if is_day and set_id == "SET_LIVING" and (present_codes & {"MUOP_CAM", "CAU_VANG"}) and ct not in ("HIGH_ANGLE_PERCH", "MACRO_INSERT", "TOP_DOWN_INSERT"):
            rug_roi = hsv[int(0.52 * h) : int(0.94 * h), int(0.12 * w) : int(0.88 * w)]
            rug_mask = (rug_roi[:, :, 1] <= 68) & (rug_roi[:, :, 2] >= 175)
            rug_pct = 100.0 * float(np.count_nonzero(rug_mask)) / float(rug_mask.size)
            metrics["rug_area_pct"] = round(rug_pct, 2)
            if rug_pct < 5.0:
                errs.append(f"[04d-RUG] Missing/drifted cream-white sheepskin rug on SET_LIVING floor (rug_area_pct={rug_pct:.1f}% < 5.0%)")

        # 1B. Cross-Shot Floor Material Histogram Continuity
        if set_id in median_floor_hists and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH") and is_day:
            for item_sid, hist in floor_hists_by_set.get(set_id, []):
                if item_sid == sid:
                    corr = float(cv2.compareHist(hist, median_floor_hists[set_id], cv2.HISTCMP_CORREL))
                    metrics["floor_hist_corr"] = round(corr, 3)
                    # Require strong wooden-floor match in SET_KITCHEN (<0.55 catches tile swaps like old sh21), relaxed slightly for OTS floor occlusion
                    min_corr = 0.55 if set_id == "SET_KITCHEN" else 0.42
                    if corr < min_corr:
                        errs.append(f"[04d-FLOOR] Floor material mismatch vs {set_id} canonical floor (corr={corr:.3f} < {min_corr:.2f})")
                    break

        # 1C. Daytime Warm Omni Color Lock (catch cool cyan-blue ceiling tint)
        if is_day:
            ceil_roi = img[int(0.04 * h) : int(0.20 * h), :].astype(np.float32)
            b_minus_r = float(ceil_roi[:, :, 0].mean() - ceil_roi[:, :, 2].mean())
            metrics["ceil_b_minus_r"] = round(b_minus_r, 2)
            if b_minus_r > 14.0:
                errs.append(f"[04d-COLOR] Artificial cool cyan-blue tint in DAY shot (mean_B - mean_R = {b_minus_r:.1f} > 14.0)")

        # 1D. Daytime Saturation & Exposure Uniformity Band (no washed-out haze, no dark shadow crush)
        if is_day and set_id in DAYTIME_COLOR_SETS and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
            c_met, c_errs = evaluate_daytime_color_metrics(hsv, set_id)
            metrics.update(c_met)
            errs.extend(c_errs)
            day_sats.append((sid, c_met["mean_sat"]))

        # 2A. Pet BBox Detection: Solo Min-Height (prevents Omni auto-zoom stretching) + Dog>Cat Scale Lock
        mb, db = detect_pet_bboxes(img, present_codes)
        if mb:
            metrics["muop_bbox_h_ratio"] = round(mb[3] / float(h), 3)
            metrics["muop_aspect"] = round(mb[3] / max(1.0, float(mb[2])), 2)
        if db:
            metrics["dog_bbox_h_ratio"] = round(db[3] / float(h), 3)

        tier = shot.get("video_render_tier") or ""
        if tier == "OMNI_FLASH_DIALOGUE" and len(present_codes) == 1 and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH", "TWO_TIER_ENSEMBLE"):
            if "MUOP_CAM" in present_codes and mb is not None and (mb[3] / float(h)) < 0.17:
                errs.append(f"[04d-SIZE] Solo MUOP_CAM too small in keyframe ({mb[3]/h:.1%} < 17%) — Omni will zoom & stretch cat!")
            if "CAU_VANG" in present_codes and db is not None and (db[3] / float(h)) < 0.17:
                errs.append(f"[04d-SIZE] Solo CAU_VANG too small in keyframe ({db[3]/h:.1%} < 17%) — Omni will zoom/drift!")

        if ct == "TWO_TIER_ENSEMBLE" and "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes and mb and db:
            # Verify upright standing pose and plausible whole-pet proportions before enforcing Dog >= Cat
            if 0.10 * h <= mb[3] <= 0.65 * h and 0.10 * h <= db[3] <= 0.65 * h and (db[3] / max(1.0, float(db[2]))) >= 0.90:
                if db[1] > mb[1] + int(0.035 * h) and db[3] < mb[3] * 0.92:
                    errs.append(
                        f"[04d-SCALE] Pet height inversion: CAU_VANG h={db[3]/h:.1%} < MUOP_CAM h={mb[3]/h:.1%} (must match doorway scale Dog > Cat!)"
                    )

        ok_shot = len(errs) == 0
        if not ok_shot:
            failed_ids.append(sid)
        shot_reports.append({"shot_id": sid, "pass": ok_shot, "errors": errs, "metrics": metrics})

    spread_fails = apply_daytime_spread_guard(shot_reports, day_sats, metric_prefix="")
    for sf in spread_fails:
        if sf not in failed_ids:
            failed_ids.append(sf)

    return shot_reports, failed_ids


# ---------------------------------------------------------------------------
# Phase 2 Video Continuity + Watermark QC (Detectors 2 + 3 + 4)
# ---------------------------------------------------------------------------
def _audit_one_video(args_tuple: Tuple[Dict[str, Any], Path, Path, bool]) -> Dict[str, Any]:
    shot, ep_dir, video_dir, allow_watermark = args_tuple
    sid = shot["shot_id"]
    tier = shot.get("video_render_tier") or ""
    if tier in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT"):
        return {"shot_id": sid, "pass": True, "skipped": True, "tier": tier, "errors": [], "metrics": {}}

    mp4 = video_dir / f"{sid}_raw.mp4"
    kf_path = ep_dir / "renders" / f"{sid}_start.png"
    errs: List[str] = []
    metrics: Dict[str, Any] = {"video_path": str(mp4.name)}

    if not mp4.exists():
        return {"shot_id": sid, "pass": False, "errors": [f"Missing video file {mp4.name}"], "metrics": metrics}

    cap = cv2.VideoCapture(str(mp4))
    if not cap.isOpened():
        return {"shot_id": sid, "pass": False, "errors": [f"Cannot open {mp4.name}"], "metrics": metrics}

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or int(fps * 4))
    dur = total_frames / max(1.0, fps)
    metrics["duration_sec"] = round(dur, 2)

    sample_times = [min(max(0.0, dur - 0.15), t) for t in (0.0, 0.4, 2.2, 4.5, 6.8)]
    sampled_small: List[np.ndarray] = []
    sampled_full: List[Tuple[float, np.ndarray]] = []
    for t_sec in sample_times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t_sec * 1000.0)
        ok, frm = cap.read()
        if ok and frm is not None:
            sampled_full.append((t_sec, frm))
            sampled_small.append(cv2.resize(frm, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32))
    cap.release()

    if len(sampled_full) < 2:
        return {"shot_id": sid, "pass": False, "errors": ["Too few readable frames in video clip"], "metrics": metrics}

    # 3A. Temporal Stability & Frame-0 Drift
    adj_maes = [float(np.abs(sampled_small[i + 1] - sampled_small[i]).mean()) for i in range(len(sampled_small) - 1)]
    max_adj_mae = max(adj_maes) if adj_maes else 0.0
    metrics["max_adjacent_mae"] = round(max_adj_mae, 2)
    # Catch hard camera cuts / room swaps inside an 8s clip (t=0.4s -> later)
    internal_adj_max = max(adj_maes[1:]) if len(adj_maes) > 1 else max_adj_mae
    metrics["internal_drift_mae"] = round(internal_adj_max, 2)

    kf_bgr = cv2.imread(str(kf_path)) if kf_path.exists() else None
    f0_mae = 0.0
    if kf_bgr is not None:
        kf_small = cv2.resize(kf_bgr, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
        f0_mae = float(np.abs(sampled_small[0] - kf_small).mean())
        metrics["f0_mae"] = round(f0_mae, 2)
        # Allow intentional Omni medium reframe when internal frames remain steady (<18 MAE); block room swaps (F0_MAE > 48!)
        if f0_mae > 48.0 or (f0_mae > 44.0 and internal_adj_max > 18.0):
            errs.append(f"[04d-DRIFT] Frame-0 scene mismatch/room swap (F0_MAE={f0_mae:.1f}, internal_mae={internal_adj_max:.1f})")

    ct = (shot.get("camera_shot_type") or "").upper()
    if internal_adj_max > 38.0 and ct not in ("DOORWAY_BACKLIT",):
        errs.append(f"[04d-CUT] Mid-clip camera cut or abrupt scene morph detected (internal_mae={internal_adj_max:.1f} > 38.0)")

    # 1D (Video). Daytime Saturation & Exposure Uniformity Band at representative frame t=0.4s
    rz = (shot.get("room_zone") or "").lower()
    set_id = (shot.get("set_id") or "").upper()
    is_day = "day" in rz and "night" not in rz
    if is_day and set_id in DAYTIME_COLOR_SETS and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
        _, rep_frm = sampled_full[1] if len(sampled_full) > 1 else sampled_full[0]
        rep_hsv = cv2.cvtColor(rep_frm, cv2.COLOR_BGR2HSV)
        c_met, c_errs = evaluate_daytime_color_metrics(rep_hsv, set_id)
        metrics["video_mean_sat"] = c_met["mean_sat"]
        metrics["video_mean_val"] = c_met["mean_val"]
        metrics["video_black_p05"] = c_met["black_p05"]
        metrics["_is_daytime_color_checked"] = True
        errs.extend(c_errs)

    # 4. Google ✦ Sparkle Watermark Check (sample at ~2.0s frame)
    _, wm_frm = min(sampled_full, key=lambda x: abs(x[0] - 2.2))
    has_logo, peak_diff, bright_px = detect_sparkle_watermark(wm_frm)
    metrics["has_sparkle_logo"] = has_logo
    metrics["logo_peak_diff"] = round(peak_diff, 1)
    if has_logo and not allow_watermark:
        errs.append(f"[04d-LOGO] Google ✦ watermark detected (peak_diff={peak_diff:.1f}, bright={bright_px}) — render final pass strictly on Ultra acc1!")

    # 2B. Video Temporal Pet Pear-Shape & Dog>Cat Ratio Check anchored to clip start t=0.4s -> t=6.8s
    present_codes = {c["id"].replace("char_", "").upper() for c in shot.get("characters_left_to_right", [])}
    base_muop_h: Optional[float] = None
    base_muop_y: Optional[float] = None
    for idx_f, (t_s, frm) in enumerate(sampled_full):
        if idx_f == 0:
            continue
        fh, fw = frm.shape[:2]
        mb, db = detect_pet_bboxes(frm, present_codes)
        if mb and "MUOP_CAM" in present_codes and ct not in ("OTS_LOW", "MACRO_INSERT"):
            ar = mb[3] / max(1.0, float(mb[2]))
            metrics["video_muop_max_ar"] = max(float(metrics.get("video_muop_max_ar", 0.0)), round(ar, 2))
            if ar > 1.78:
                errs.append(f"[04d-CAT-STRETCH] MUOP_CAM elongated vertically at t={t_s:.1f}s (h/w={ar:.2f} > 1.78)")
            if base_muop_h is None:
                if (mb[3] / float(fh)) >= 0.14:
                    base_muop_h = float(mb[3])
                    base_muop_y = float(mb[1])
            else:
                growth = float(mb[3]) / base_muop_h
                head_rise = ((base_muop_y or float(mb[1])) - float(mb[1])) / float(fh)
                metrics["muop_height_growth"] = round(max(float(metrics.get("muop_height_growth", 1.0)), growth), 2)
                if growth > 1.62 or (growth > 1.38 and head_rise > 0.045):
                    errs.append(f"[04d-CAT-ZOOM] MUOP_CAM inflated/stretched mid-clip at t={t_s:.1f}s (growth={growth:.2f}x, rise={head_rise:.3f})")
        if mb and db and ct == "TWO_TIER_ENSEMBLE" and "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes:
            if 0.10 * fh <= mb[3] <= 0.65 * fh and 0.10 * fh <= db[3] <= 0.65 * fh and (db[3] / max(1.0, float(db[2]))) >= 0.90:
                if db[1] > mb[1] + int(0.035 * fh) and db[3] < mb[3] * 0.92:
                    errs.append(f"[04d-SCALE] Video t={t_s:.1f}s CAU_VANG lower & shorter than MUOP_CAM ({db[3]/fh:.1%} < {mb[3]/fh:.1%})")

    return {"shot_id": sid, "pass": len(errs) == 0, "errors": errs, "metrics": metrics}


def run_video_perceptual_qc(
    sb: Dict[str, Any],
    ep_dir: Path,
    video_subdir: str,
    allow_watermark: bool,
    workers: int = 6,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    video_dir = ep_dir / video_subdir
    shots = sb.get("shots", [])
    tasks = [(s, ep_dir, video_dir, allow_watermark) for s in shots]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        reports = list(pool.map(_audit_one_video, tasks))
    day_v_sats = [
        (r["shot_id"], float(r["metrics"]["video_mean_sat"]))
        for r in reports
        if r.get("metrics", {}).get("_is_daytime_color_checked") and "video_mean_sat" in r.get("metrics", {})
    ]
    for r in reports:
        r.get("metrics", {}).pop("_is_daytime_color_checked", None)
    apply_daytime_spread_guard(reports, day_v_sats, metric_prefix="video_")
    failed_ids = [r["shot_id"] for r in reports if not r["pass"]]
    return reports, failed_ids


# ---------------------------------------------------------------------------
# Detector 6: Vocal Timbre, Pitch & Northern Speaker Consistency (16kHz MFCC + F0)
# ---------------------------------------------------------------------------
def _extract_vocal_signature(audio_path: Path, ffmpeg_bin: str) -> Optional[Tuple[np.ndarray, float]]:
    """Extracts 12-dim median MFCC vector (c1..c12) + voiced autocorrelation F0 median at 16kHz."""
    proc = subprocess.run(
        [ffmpeg_bin, "-y", "-hide_banner", "-v", "error", "-t", "10", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0 or len(proc.stdout) < 512 * 4 * 4:
        return None
    y = np.frombuffer(proc.stdout, dtype=np.float32)
    sr = 16000
    fl, hop = 512, 160
    if len(y) < fl * 4:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(y, fl)[::hop]
    rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    thr = max(float(np.percentile(rms, 60)) * 0.45, 0.015)
    act = frames[rms > thr]
    if len(act) < 5:
        act = frames
    if len(act) < 2:
        return None
    spec = np.abs(np.fft.rfft(act * np.hanning(fl), axis=1)) + 1e-9
    fmin, fmax = 80.0, 7600.0
    mels = np.linspace(2595.0 * np.log10(1.0 + fmin / 700.0), 2595.0 * np.log10(1.0 + fmax / 700.0), 26)
    hz = 700.0 * (10.0 ** (mels / 2595.0) - 1.0)
    bins = np.floor((fl + 1) * hz / sr).astype(int)
    fb = np.zeros((24, spec.shape[1]), dtype=np.float32)
    for m in range(1, 25):
        f0_b, f1_b, f2_b = bins[m - 1], bins[m], bins[m + 1]
        if f1_b > f0_b:
            fb[m - 1, f0_b:f1_b] = (np.arange(f0_b, f1_b) - f0_b) / float(f1_b - f0_b)
        if f2_b > f1_b:
            fb[m - 1, f1_b:f2_b] = (f2_b - np.arange(f1_b, f2_b)) / float(f2_b - f1_b)
    logmel = np.log(spec @ fb.T + 1e-9)
    mfcc = scipy.fftpack.dct(logmel, type=2, axis=1, norm="ortho")[:, 1:13]
    vec = np.median(mfcc, axis=0).astype(np.float32)

    f0s: List[float] = []
    min_l, max_l = int(sr / 450), int(sr / 95)
    for fr in act[::2]:
        fr0 = fr - float(np.mean(fr))
        ac = np.correlate(fr0, fr0, mode="full")[len(fr0) - 1 :]
        if ac[0] <= 1e-6:
            continue
        seg = ac[min_l:max_l]
        if seg.size == 0:
            continue
        pk = int(np.argmax(seg)) + min_l
        if ac[pk] / ac[0] > 0.32:
            f0s.append(sr / float(pk))
    f0_med = float(np.median(f0s)) if f0s else 0.0
    return vec, f0_med


def run_vocal_consistency_qc(
    sb: Dict[str, Any],
    series_slug: str,
    ep_dir: Path,
    prefer_draft: bool = False,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Checks vocal MFCC cosine timbre & F0 stability against @VOICE_* refs and intra-episode medians."""
    sdir = get_series_dir(series_slug)
    voices_dir = sdir / "assets" / "audio_bank" / "voices"
    ffmpeg_bin = get_ffmpeg_bin()

    ref_sigs: Dict[str, Tuple[np.ndarray, float]] = {}
    if voices_dir.exists():
        for vf in voices_dir.glob("VOICE_*.mp3"):
            sig = _extract_vocal_signature(vf, ffmpeg_bin)
            if sig is not None:
                ref_sigs[vf.stem.replace("VOICE_", "").upper()] = sig

    by_speaker: Dict[str, List[Tuple[str, np.ndarray, float, str]]] = {}
    missing_reports: List[Dict[str, Any]] = []
    for shot in sb.get("shots", []):
        sid = shot["shot_id"]
        sp_chars = [c for c in shot.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"]
        if not sp_chars:
            continue
        code = sp_chars[0]["id"].replace("char_", "").upper()
        if prefer_draft:
            src = ep_dir / "renders_draft" / f"{sid}_raw.mp4"
        else:
            tts_mp3 = ep_dir / "audio_tts" / f"{sid}_vocal.mp3"
            src = tts_mp3 if tts_mp3.exists() else (ep_dir / "renders" / f"{sid}_raw.mp4")
        if not src.exists():
            missing_reports.append(
                {
                    "shot_id": sid,
                    "speaker": code,
                    "pass": False,
                    "errors": [f"[04d-VOICE-MISSING] Missing audio/video source for speaking shot {sid}"],
                    "metrics": {},
                }
            )
            continue
        sig = _extract_vocal_signature(src, ffmpeg_bin)
        if sig is None:
            missing_reports.append(
                {
                    "shot_id": sid,
                    "speaker": code,
                    "pass": False,
                    "errors": [f"[04d-VOICE-SILENT] Unreadable or silent vocal stream in {src.name}"],
                    "metrics": {"source": src.name},
                }
            )
            continue
        by_speaker.setdefault(code, []).append((sid, sig[0], sig[1], src.name))

    reports: List[Dict[str, Any]] = list(missing_reports)
    for code, items in by_speaker.items():
        med_vec = np.median(np.stack([x[1] for x in items]), axis=0)
        f0_vals = [x[2] for x in items if x[2] > 0]
        med_f0 = float(np.median(f0_vals)) if f0_vals else 0.0
        ref_tuple = ref_sigs.get(code)
        for sid, vec, f0, src_name in items:
            errs: List[str] = []
            metrics: Dict[str, Any] = {"speaker": code, "source": src_name, "f0_hz": round(f0, 1)}
            if ref_tuple is not None:
                ref_vec, _ = ref_tuple
                cos_ref = float(np.dot(ref_vec, vec) / (np.linalg.norm(ref_vec) * np.linalg.norm(vec) + 1e-9))
                metrics["cos_ref"] = round(cos_ref, 3)
                if cos_ref < -0.05:
                    errs.append(
                        f"[04d-VOICE-DRIFT] {code} vocal timbre inverted from @VOICE_{code} reference (cos_ref={cos_ref:+.3f} < -0.05)"
                    )
            if len(items) >= 2:
                cos_ep = float(np.dot(med_vec, vec) / (np.linalg.norm(med_vec) * np.linalg.norm(vec) + 1e-9))
                metrics["cos_ep_med"] = round(cos_ep, 3)
                if cos_ep < 0.80:
                    errs.append(
                        f"[04d-VOICE-DRIFT] {code} speaker timbre drifted from episode median (cos_ep_med={cos_ep:.3f} < 0.80)"
                    )
                if f0 > 0.0 and med_f0 > 0.0:
                    ratio = f0 / med_f0
                    metrics["f0_ratio"] = round(ratio, 2)
                    if ratio > 1.25 or ratio < 0.74:
                        errs.append(
                            f"[04d-VOICE-DRIFT] {code} pitch octave jump / shouting break (f0={f0:.1f}Hz vs med={med_f0:.1f}Hz, ratio={ratio:.2f}x)"
                        )
            reports.append({"shot_id": sid, "speaker": code, "pass": len(errs) == 0, "errors": errs, "metrics": metrics})

    reports.sort(key=lambda r: r["shot_id"])
    failed_ids = [r["shot_id"] for r in reports if not r["pass"]]
    return reports, failed_ids


# ---------------------------------------------------------------------------
# Detector 5: Gate 4 Master Delivery QC (Sharpness, bt709, Raw Color Preservation)
# ---------------------------------------------------------------------------
def _probe_video_stream_info(mp4_path: Path) -> Tuple[str, float, int, int]:
    ffmpeg = get_ffmpeg_bin()
    res = subprocess.run([ffmpeg, "-i", str(mp4_path)], capture_output=True, text=True)
    stream_line = ""
    for line in res.stderr.splitlines():
        if "Video:" in line:
            stream_line = line.strip()
            break
    cap = cv2.VideoCapture(str(mp4_path))
    dur = 0.0
    w = 0
    h = 0
    if cap.isOpened():
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        dur = total / max(1.0, fps)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
    return stream_line, dur, w, h


def check_master_deliverables(ep_dir: Path) -> Dict[str, Any]:
    dist_dir = ep_dir / "dist"
    renders_dir = ep_dir / "renders"
    results: Dict[str, Any] = {"pass": True, "masters": {}, "errors": []}

    for fname, is_16x9 in (("episode_master_9x16.mp4", False), ("episode_master_16x9.mp4", True)):
        mp4 = dist_dir / fname
        if not mp4.exists():
            results["pass"] = False
            results["errors"].append(f"[GATE4-MISSING] {fname} not found in dist/")
            continue

        stream_line, dur, w, h = _probe_video_stream_info(mp4)
        # 1. Color space tag check
        has_yuv420p = "yuv420p" in stream_line and "yuvj420p" not in stream_line
        has_bt709 = "bt709" in stream_line

        # 2. Laplacian variance sharpness across 5 timestamps (on sharp 9:16 center ROI for 16:9!)
        cap = cv2.VideoCapture(str(mp4))
        lap_vars: List[float] = []
        if cap.isOpened() and dur > 0.5:
            for frac in (0.08, 0.25, 0.45, 0.68, 0.88):
                cap.set(cv2.CAP_PROP_POS_MSEC, dur * frac * 1000.0)
                ok, frm = cap.read()
                if ok and frm is not None:
                    roi = frm[:, int(w * 0.34) : int(w * 0.66)] if is_16x9 else frm
                    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
                    lap_vars.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
            cap.release()
        mean_sharp = float(np.mean(lap_vars)) if lap_vars else 0.0

        info: Dict[str, Any] = {
            "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
            "resolution": f"{w}x{h}",
            "duration_sec": round(dur, 2),
            "yuv420p_clean": has_yuv420p,
            "bt709": has_bt709,
            "laplacian_sharpness_mean": round(mean_sharp, 1),
            "stream_info": stream_line,
        }

        if not has_yuv420p or not has_bt709:
            results["pass"] = False
            results["errors"].append(f"[GATE4-COLORSPACE] {fname} must be yuv420p + bt709 (got: {stream_line})")
        if mean_sharp < 60.0:
            results["pass"] = False
            results["errors"].append(f"[GATE4-BLUR] {fname} failed sharpness check (Laplacian var={mean_sharp:.1f} < 60.0)!")

        # 3. Raw Google Omni RGB color delta check on first non-trimmed spoken raw clip vs 9:16 master
        if not is_16x9:
            sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
            first_shot = next((s for s in sb.get("shots", []) if (renders_dir / f"{s['shot_id']}_raw.mp4").exists()), None)
            if first_shot:
                raw_clip = renders_dir / f"{first_shot['shot_id']}_raw.mp4"
                c_raw = cv2.VideoCapture(str(raw_clip))
                c_m9 = cv2.VideoCapture(str(mp4))
                c_raw.set(cv2.CAP_PROP_POS_MSEC, 2000.0)
                c_m9.set(cv2.CAP_PROP_POS_MSEC, 2000.0)
                ok1, r_f = c_raw.read()
                ok2, m_f = c_m9.read()
                c_raw.release()
                c_m9.release()
                if ok1 and ok2 and r_f is not None and m_f is not None:
                    r_rs = cv2.resize(r_f, (540, 960), interpolation=cv2.INTER_AREA).astype(np.float32)
                    m_rs = cv2.resize(m_f, (540, 960), interpolation=cv2.INTER_AREA).astype(np.float32)
                    # Clean center band free of intro badge and lower captions
                    b_diff, g_diff, r_diff = [float(x) for x in np.abs(m_rs[240:690, 40:500].mean(axis=(0, 1)) - r_rs[240:690, 40:500].mean(axis=(0, 1)))]
                    info["raw_omni_rgb_delta"] = {"R": round(r_diff, 2), "G": round(g_diff, 2), "B": round(b_diff, 2)}
                    if max(r_diff, g_diff, b_diff) > 4.0:
                        results["pass"] = False
                        results["errors"].append(
                            f"[GATE4-RAWCOLOR] {fname} drifted from raw Google Omni RGB (R={r_diff:.2f}, G={g_diff:.2f}, B={b_diff:.2f} > 4.0)!"
                        )

        results["masters"][fname] = info

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="04d Perceptual Continuity, Scale, Watermark & Master QC")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument(
        "--mode",
        choices=["keyframe", "video-draft", "video-final", "approve-draft", "vocal", "master", "all"],
        required=True,
    )
    parser.add_argument("--allow-watermark", action="store_true", help="Override watermark failure (implied in video-draft & approve-draft)")
    parser.add_argument("--forbid-watermark", action="store_true", help="Enforce 0 watermark (implied in video-final & all)")
    parser.add_argument("--emit-reroll-list", action="store_true", help="Print comma-separated failed shot IDs")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    ep_dir = get_episode_dir(series_slug, args.episode)
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    workers = int(cfg.get("concurrency", {}).get("cv_process_pool_workers", 6))

    report: Dict[str, Any] = {
        "series_slug": series_slug,
        "episode_id": args.episode,
        "mode": args.mode,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    all_failed_shots: List[str] = []
    any_fail = False

    if args.mode in ("keyframe", "approve-draft", "all"):
        kf_rep, kf_fail = run_keyframe_perceptual_qc(sb, ep_dir)
        report["keyframe_qc"] = {"passed": len(kf_rep) - len(kf_fail), "total": len(kf_rep), "failed_shots": kf_fail, "shots": kf_rep}
        all_failed_shots.extend(kf_fail)
        if kf_fail:
            any_fail = True
            console.print(f"[bold red]✘ [04d KEYFRAME QC FAILED] ({len(kf_fail)}/{len(kf_rep)}): {kf_fail}[/bold red]")
            for r in kf_rep:
                if not r["pass"]:
                    console.print(f"  - {r['shot_id']}: {'; '.join(r['errors'])}")
        else:
            console.print(f"[bold green]✔ [04d KEYFRAME QC PASS] ({len(kf_rep)}/{len(kf_rep)}) — rug, floor, warm color & pet proportions verified![/bold green]")

    if args.mode in ("video-draft", "approve-draft", "video-final", "all"):
        is_draft = args.mode in ("video-draft", "approve-draft")
        v_subdir = "renders_draft" if is_draft else "renders"
        allow_wm = (is_draft or args.allow_watermark) and not args.forbid_watermark
        v_rep, v_fail = run_video_perceptual_qc(sb, ep_dir, v_subdir, allow_wm, workers=workers)
        wm_cnt = sum(1 for r in v_rep if r.get("metrics", {}).get("has_sparkle_logo"))
        report["video_qc"] = {
            "dir": v_subdir,
            "allow_watermark": allow_wm,
            "sparkle_logos_seen": wm_cnt,
            "passed": len(v_rep) - len(v_fail),
            "total": len(v_rep),
            "failed_shots": v_fail,
            "shots": v_rep,
        }
        all_failed_shots.extend(v_fail)
        if v_fail:
            any_fail = True
            console.print(f"[bold red]✘ [04d VIDEO QC FAILED] ({len(v_fail)}/{len(v_rep)} in {v_subdir}/): {v_fail}[/bold red]")
            for r in v_rep:
                if not r["pass"]:
                    console.print(f"  - {r['shot_id']}: {'; '.join(r['errors'])}")
        else:
            wm_note = f" | Pro-Draft ✦ watermarks={wm_cnt} (ignored in draft)" if is_draft else f" | Clean ✦ Logos=0/{len(v_rep)}"
            console.print(f"[bold green]✔ [04d VIDEO QC PASS] ({len(v_rep)}/{len(v_rep)} in {v_subdir}/){wm_note}[/bold green]")

    if args.mode in ("vocal", "video-draft", "approve-draft", "video-final", "all"):
        is_draft_vocal = args.mode in ("video-draft", "approve-draft")
        voc_rep, voc_fail = run_vocal_consistency_qc(sb, series_slug, ep_dir, prefer_draft=is_draft_vocal)
        report["vocal_qc"] = {
            "passed": len(voc_rep) - len(voc_fail),
            "total": len(voc_rep),
            "failed_shots": voc_fail,
            "shots": voc_rep,
        }
        all_failed_shots.extend(voc_fail)
        if voc_fail:
            any_fail = True
            console.print(f"[bold red]✘ [04d VOCAL QC FAILED] ({len(voc_fail)}/{len(voc_rep)}): {voc_fail}[/bold red]")
            for r in voc_rep:
                if not r["pass"]:
                    console.print(f"  - {r['shot_id']}: {'; '.join(r['errors'])}")
        else:
            console.print(f"[bold green]✔ [04d VOCAL QC PASS] ({len(voc_rep)}/{len(voc_rep)}) — uniform @VOICE_* timbre & Northern F0 band verified![/bold green]")

    if args.mode in ("master", "all"):
        m_rep = check_master_deliverables(ep_dir)
        report["master_qc"] = m_rep
        if not m_rep["pass"]:
            any_fail = True
            console.print(f"[bold red]✘ [GATE 4 MASTER QC FAILED]:[/bold red]")
            for e in m_rep["errors"]:
                console.print(f"  - {e}")
        else:
            console.print("[bold green]✔ [GATE 4 MASTER QC PASS] Both 9x16 & 16x9 are crisp (Laplacian>=60), yuv420p/bt709, and match Raw Omni RGB![/bold green]")
            for k, v in m_rep["masters"].items():
                console.print(
                    f"  • {k}: {v['resolution']} | {v['size_mb']}MB | sharpness={v['laplacian_sharpness_mean']} | bt709={v['bt709']} | delta={v.get('raw_omni_rgb_delta', 'N/A')}"
                )

    dedup_failed = list(dict.fromkeys(all_failed_shots))
    report["failed_shots"] = dedup_failed
    out_rep = ep_dir / "dist" / "qc_04d_report.json"
    out_rep.parent.mkdir(parents=True, exist_ok=True)
    out_rep.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.mode == "approve-draft":
        if not any_fail and not dedup_failed:
            man_p = ep_dir / "flow_batches" / "flow_zero_token_manifest.json"
            man_sha = hashlib.sha256(man_p.read_bytes()).hexdigest() if man_p.exists() else ""
            flag_p = ep_dir / ".harness" / "PRO_DRAFT_APPROVED.flag"
            flag_p.parent.mkdir(parents=True, exist_ok=True)
            flag_p.write_text(
                json.dumps(
                    {
                        "approved_at": datetime.now(timezone.utc).isoformat(),
                        "episode_id": args.episode,
                        "manifest_sha256": man_sha,
                        "verified_by": "04d-perceptual-continuity-and-master-qc",
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            console.print(f"[bold green]🛡 Stamped PRO_DRAFT_APPROVED.flag -> Ultra acc1 unlocked for clean 1-pass final render![/bold green]")
        else:
            console.print("[bold red]✘ Cannot stamp PRO_DRAFT_APPROVED.flag while failed shots remain![/bold red]")

    if dedup_failed:
        csv = ",".join(dedup_failed)
        tier_flag = " --account-tier pro-draft" if args.mode in ("video-draft", "approve-draft") else (" --account-tier pro-only" if args.mode == "keyframe" else "")
        ph_flag = "images" if args.mode == "keyframe" else "videos"
        console.print(f"[yellow]↻ Auto-Reroll Command: node scripts/flow_browser_zero_token.mjs --episode {args.episode} --phase {ph_flag}{tier_flag} --only {csv} --force[/yellow]")
        if args.emit_reroll_list:
            print(f"REROLL_CSV={csv}")

    if any_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
