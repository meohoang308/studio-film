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
import tempfile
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

DAYTIME_COLOR_SETS = ("SET_LIVING", "SET_KITCHEN", "SET_FOYER", "SET_FOYER_ENTRANCE", "SET_HALLWAY")


def _infer_effective_subgroup_mode(shot: Dict[str, Any]) -> str:
    sg_mode = str(shot.get("subgroup_cam_mode") or "").upper()
    if not sg_mode and bool(shot.get("subgroup_shot")):
        present_ids = {c["id"] for c in shot.get("characters_left_to_right", [])}
        pet_ids = {"char_muop_cam", "char_cau_vang", "char_xam_dai_ca"}
        if present_ids and present_ids <= pet_ids:
            sg_mode = "PET_FLOOR_CLOSEUP"
        elif present_ids & pet_ids:
            sg_mode = "MIXED_SUBGROUP"
        elif (shot.get("set_id") or "").upper() == "SET_KITCHEN":
            sg_mode = "TABLETOP_WAIST_UP"
        else:
            sg_mode = "HUMAN_WAIST_UP"
    return sg_mode


def evaluate_daytime_color_metrics(
    hsv: np.ndarray,
    set_id: str,
    bgr: Optional[np.ndarray] = None,
    camera_shot_type: str = "",
    is_direct_zoom: bool = False,
) -> Tuple[Dict[str, float], List[str]]:
    """
    Detector 1D (Skill 03f All-Zone Color Script Lock):
    Checks Hallway corridor zone + Interior 3800K gold band (Living, Kitchen, Foyer, Shelf Perch, Floor Macro)
    catching pale washout (`nhạt`), dark crush (`tối/đậm`), and cross-zone shifts.
    """
    hh = hsv.shape[0]
    h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    mean_sat = float(np.mean(s_ch))
    mean_val = float(np.mean(v_ch))
    black_p05 = float(np.percentile(v_ch, 5))

    lo_h, lo_s, lo_v = h_ch[int(0.45 * hh) :, :], s_ch[int(0.45 * hh) :, :], v_ch[int(0.45 * hh) :, :]
    wood_mask = (lo_h >= 8) & (lo_h <= 28) & (lo_v >= 45) & (lo_s >= 62)
    if np.count_nonzero(wood_mask) > 500:
        wood_sat = float(np.median(lo_s[wood_mask]))
        wood_val = float(np.median(lo_v[wood_mask]))
    else:
        wood_sat = mean_sat
        wood_val = mean_val

    warmth_rb = 68.0
    if bgr is not None:
        warmth_rb = float(bgr[:, :, 2].mean() - bgr[:, :, 0].mean())

    metrics = {
        "mean_sat": round(mean_sat, 1),
        "mean_val": round(mean_val, 1),
        "black_p05": round(black_p05, 1),
        "wood_sat": round(wood_sat, 1),
        "wood_val": round(wood_val, 1),
        "warmth_rb": round(warmth_rb, 1),
    }
    errs: List[str] = []
    is_foyer = set_id in ("SET_FOYER", "SET_FOYER_ENTRANCE")
    is_hallway = set_id == "SET_HALLWAY"
    ct_up = (camera_shot_type or "").upper()

    if is_hallway:
        sat_min = 72.0 if is_direct_zoom else 82.0
        rb_min = 32.0 if is_direct_zoom else 49.0
        if mean_sat < sat_min or warmth_rb < rb_min or mean_val > 188.0:
            errs.append(f"[04d-COLOR-FADED] Hallway corridor too pale/cool (S={mean_sat:.1f}, R-B={warmth_rb:.1f}, V={mean_val:.1f})")
        if mean_sat > 114.0 or warmth_rb > 72.0 or mean_val < 148.0 or black_p05 < 52.0:
            errs.append(f"[04d-COLOR-DARK] Hallway corridor too dark/orange (S={mean_sat:.1f}, R-B={warmth_rb:.1f}, V={mean_val:.1f}, P05={black_p05:.1f})")
    elif is_foyer:
        if wood_sat < 96.0 or warmth_rb < 54.0 or mean_val > 192.0:
            errs.append(f"[04d-COLOR-FADED] Foyer shot too pale (sat={mean_sat:.1f}, R-B={warmth_rb:.1f}, val={mean_val:.1f})")
        if mean_val < 148.0 or black_p05 < 56.0:
            errs.append(f"[04d-COLOR-DARK] Foyer shot too dark (val={mean_val:.1f}, p05={black_p05:.1f})")
    else:
        sat_floor = 85.0 if ct_up == "HIGH_ANGLE_PERCH" else 98.0
        rb_floor = 44.0 if ct_up == "HIGH_ANGLE_PERCH" else 60.0
        p05_floor = 42.0 if ct_up == "HIGH_ANGLE_PERCH" else 58.0
        val_floor = 138.0 if ct_up == "HIGH_ANGLE_PERCH" else 148.0
        wood_val_floor = 90.0 if ct_up == "HIGH_ANGLE_PERCH" else 140.0
        if mean_sat < sat_floor or warmth_rb < rb_floor or mean_val > 184.0:
            errs.append(
                f"[04d-COLOR-FADED] Daytime room paler/whiter than Scene 3 gold band (S={mean_sat:.1f}, R-B={warmth_rb:.1f}, V={mean_val:.1f}; target S>={sat_floor:.0f}, R-B>={rb_floor:.0f}, V<=184)"
            )
        if mean_sat > 138.0 or warmth_rb > 88.0 or mean_val < val_floor or wood_val < wood_val_floor or black_p05 < p05_floor:
            errs.append(
                f"[04d-COLOR-DARK] Daytime room darker/heavier than Scene 3 gold band (S={mean_sat:.1f}, R-B={warmth_rb:.1f}, V={mean_val:.1f}, wood_V={wood_val:.1f}, P05={black_p05:.1f})"
            )
    return metrics, errs


def apply_cross_shot_matrix_guards(
    reports: List[Dict[str, Any]],
    shots: List[Dict[str, Any]],
    metric_prefix: str = "",
) -> List[str]:
    """
    04d-v2 Cross-Shot Matrix Gatekeeper:
    1. Pairwise consecutive same-set color smoothness (`|dS|<=9, |dV|<=10, |dRB|<=8.5`).
    2. Same-set / same-rig pet height-% consistency (`max/min <= 1.48x` so pets never double in size across cuts).
    """
    added: List[str] = []
    rep_by_sid = {r["shot_id"]: r for r in reports}
    s_key = f"{metric_prefix}mean_sat"
    v_key = f"{metric_prefix}mean_val"
    rb_key = f"{metric_prefix}warmth_rb"

    last_by_set: Dict[str, Tuple[str, float, float, float]] = {}
    heights_by_group: Dict[Tuple[str, str], List[Tuple[str, float, str]]] = {}

    for sh in shots:
        sid = sh["shot_id"]
        rep = rep_by_sid.get(sid)
        if not rep or rep.get("skipped"):
            continue
        m = rep.get("metrics", {})
        set_id = (sh.get("set_id") or "").upper()
        sg_mode = _infer_effective_subgroup_mode(sh)
        set_color_key = f"{set_id}:{sg_mode}"
        ct = (sh.get("camera_shot_type") or "").upper()
        rz = (sh.get("room_zone") or "").lower()
        is_day = "day" in rz and "night" not in rz
        is_bridge_closeup = (
            sh.get("video_render_tier") == "VEO_BRIDGE_FIRST_LAST"
            or sh.get("combo_3d_mode") == "B_BRIDGE_FIRST_LAST"
        )

        if is_day and set_id in DAYTIME_COLOR_SETS and ct not in ("TOP_DOWN_INSERT",) and not is_bridge_closeup and s_key in m and v_key in m and rb_key in m:
            s_v, v_v, rb_v = float(m[s_key]), float(m[v_key]), float(m[rb_key])
            if set_color_key in last_by_set and ct not in ("MACRO_INSERT", "HIGH_ANGLE_PERCH"):
                prev_sid, ps, pv, prb = last_by_set[set_color_key]
                ds, dv, drb = abs(s_v - ps), abs(v_v - pv), abs(rb_v - prb)
                max_drb = 11.5 if sg_mode in ("HUMAN_WAIST_UP", "TABLETOP_WAIST_UP") else 8.5
                if ds > 9.0 or dv > 10.0 or drb > max_drb:
                    is_kf_color_locked = (
                        "f0_mae" in m
                        and float(m["f0_mae"]) <= 22.0
                        and float(m.get("f0_dsat", 0.0)) <= 11.5
                        and float(m.get("f0_dval", 0.0)) <= 9.5
                    )
                    if is_kf_color_locked:
                        rep.setdefault("warnings", []).append(
                            f"[04d-COLOR-JUMP] Inherited from approved keyframe (F0_MAE={m['f0_mae']}) from {prev_sid} in {set_id} (dS={ds:.1f}, dV={dv:.1f}, dRB={drb:.1f})"
                        )
                    else:
                        rep["errors"].append(
                            f"[04d-COLOR-JUMP] Abrupt color shift from {prev_sid} in {set_id} (dS={ds:.1f}, dV={dv:.1f}, dRB={drb:.1f})"
                        )
                        rep["pass"] = False
                        added.append(sid)
            if ct not in ("MACRO_INSERT", "HIGH_ANGLE_PERCH"):
                last_by_set[set_color_key] = (sid, s_v, v_v, rb_v)

        if ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH") and not is_bridge_closeup:
            # Group same-room same-rig shots for pet height constancy (wide vs closeup don't share pixel scale)
            rig_group = sg_mode if sg_mode else (ct if ct in ("OTS_LOW", "WORMS_EYE_LOW") else ("WIDE_FLOOR_PET" if set_id in ("SET_LIVING", "SET_KITCHEN") else ct))
            is_lying_dog = bool(
                re.search(
                    r"pancake|belly-down|lying\s+flat|sprawling|curled\s+up|sleeping|nằm\s+bẹp",
                    str(sh.get("raw_action_detail") or ""),
                    re.I,
                )
            )
            for pet_k, ar_k, min_ar, pet_lbl in (
                ("muop_bbox_h_ratio", "muop_aspect", 1.02, "MUOP_CAM"),
                ("dog_bbox_h_ratio", "dog_aspect", 1.65, "CAU_VANG"),
            ):
                if pet_lbl == "CAU_VANG" and is_lying_dog:
                    continue
                if pet_k in m and 0.08 <= float(m[pet_k]) <= 0.36:
                    # Only include full-body unclipped detections when aspect ratio confirms un-truncated silhouette
                    if ar_k not in m or float(m[ar_k]) >= min_ar:
                        heights_by_group.setdefault((set_id, f"{rig_group}:{sh.get('scene_id') or ''}:{pet_lbl}"), []).append((sid, float(m[pet_k]), pet_lbl))

            # Track standing human screen heights per set for Detector 2B cross-shot human scale continuity
            for hk, h_lbl in (
                ("bo_coi_h_ratio", "BO_COI"),
                ("me_vuong_h_ratio", "ME_VUONG"),
                ("ba_tron_h_ratio", "BA_TRON"),
            ):
                if hk in m and 0.14 <= float(m[hk]) <= 0.55:
                    heights_by_group.setdefault((set_id, f"HUMAN_STAND:{h_lbl}"), []).append((sid, float(m[hk]), h_lbl))

    for (set_id, grp), items in heights_by_group.items():
        if len(items) < 2:
            continue
        vals = [h for _, h, _ in items]
        med_h = float(np.median(vals))
        is_human = grp.startswith("HUMAN_STAND:")
        if set_id == "SET_SPA" and not is_human:
            continue
        is_wide_pet = grp.startswith("WIDE_FLOOR_PET:")
        max_ratio = 1.26 if is_human else (1.58 if is_wide_pet else 1.48)
        max_dev = 0.20 if is_human else (0.30 if is_wide_pet else 0.42)
        err_tag = "[04d-HUMAN-SCALE-JUMP]" if is_human else "[04d-SCALE-JUMP]"
        if min(vals) > 0 and (max(vals) / min(vals)) > max_ratio:
            for sid, hv, char_lbl in items:
                if abs(hv - med_h) / max(0.01, med_h) > max_dev:
                    rep = rep_by_sid[sid]
                    rm = rep.get("metrics", {})
                    has_midclip_zoom_err = any(
                        "CAT-ZOOM" in e or "CAT-STRETCH" in e for e in rep.get("errors", [])
                    )
                    is_kf_scale_locked = (
                        "f0_mae" in rm
                        and float(rm["f0_mae"]) <= 9.5
                        and not has_midclip_zoom_err
                    )
                    if is_kf_scale_locked:
                        rep.setdefault("warnings", []).append(
                            f"{err_tag} Inherited from approved keyframe (F0_MAE={rm['f0_mae']}): {char_lbl} screen height in {set_id} ({hv:.1%} vs group median {med_h:.1%})"
                        )
                    else:
                        rep["errors"].append(
                            f"{err_tag} {char_lbl} screen height drifted in {set_id} ({hv:.1%} vs group median {med_h:.1%})"
                        )
                        rep["pass"] = False
                        added.append(sid)

    return added


def apply_daytime_spread_guard(
    reports: List[Dict[str, Any]],
    day_wood_vals: List[Tuple[str, float]],
    metric_prefix: str = "",
) -> List[str]:
    """Flags episode-wide cross-scene daytime wood-brightness divergence when P90 - P10 > 32.0."""
    added_fails: List[str] = []
    if len(day_wood_vals) < 4:
        return added_fails
    vals = np.array([v for _, v in day_wood_vals], dtype=np.float32)
    val_spread = float(np.percentile(vals, 90) - np.percentile(vals, 10))
    med_val = float(np.median(vals))
    if val_spread <= 32.0:
        return added_fails
    outlier_ids = {sid for sid, v in day_wood_vals if abs(v - med_val) > 18.0}
    v_key = f"{metric_prefix}wood_val"
    for rep in reports:
        sid = rep["shot_id"]
        if sid in outlier_ids:
            m = rep.get("metrics", {}) or {}
            wv = m.get(v_key, 0.0)
            is_kf_color_locked = (
                metric_prefix == "video_"
                and "f0_mae" in m
                and float(m["f0_mae"]) <= 22.0
                and float(m.get("f0_dsat", 0.0)) <= 11.5
                and float(m.get("f0_dval", 0.0)) <= 9.5
            )
            if is_kf_color_locked:
                rep.setdefault("warnings", []).append(
                    f"[04d-COLOR-SPREAD] Inherited from approved keyframe (F0_MAE={m['f0_mae']}) — wood_val={wv} vs median={med_val:.1f} (P90-P10={val_spread:.1f} > 32.0)"
                )
            else:
                rep["errors"].append(
                    f"[04d-COLOR-SPREAD] Episode daytime wood-brightness spread too wide (P90-P10={val_spread:.1f} > 32.0; shot wood_val={wv} vs median={med_val:.1f})"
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
            if 0.48 * h <= by <= 0.88 * h and 0.00025 * w * h <= area <= 0.08 * w * h and bw <= 0.35 * w:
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
        raw_red = cv2.bitwise_or(r1, r2)
        vest = cv2.morphologyEx(raw_red, cv2.MORPH_CLOSE, np.ones((7, 25), np.uint8))
        yellow_detect = cv2.inRange(hsv, (16, 85, 95), (34, 255, 255))
        yellow_clean = cv2.inRange(hsv, (18, 95, 105), (34, 255, 255))
        num_l2, _, stats2, _ = cv2.connectedComponentsWithStats(vest)
        best2 = None
        best_a2 = 0
        for i in range(1, num_l2):
            vx, vy, vw, vh, area = [int(v) for v in stats2[i]]
            if 0.48 * h <= vy <= 0.88 * h and vh <= 0.16 * h and 0.00018 * w * h <= area <= 0.05 * w * h and vw <= 0.25 * w:
                # Reject repeating red terracotta breeze-block wall columns stacked vertically above vy
                col_top = int(0.18 * h)
                col_bot = max(col_top + 1, int(vy - vh * 0.8))
                if int(np.count_nonzero(raw_red[col_top:col_bot, vx:min(w, vx + vw)])) > area * 0.8:
                    continue
                ref_h = max(vh, int(vw * 0.85))
                hx0 = max(0, int(vx - vw * 0.6))
                hx1 = min(w, int(vx + vw * 1.6))
                hy0 = max(0, int(vy - ref_h * 2.5))
                hy1 = max(hy0 + 1, int(vy))
                ylw = int(np.count_nonzero(yellow_detect[hy0:hy1, hx0:hx1]))
                if ylw >= area * 0.85 and area > best_a2:
                    best_a2 = area
                    best2 = (vx, vy, vw, vh)
        if best2:
            vx, vy, vw, vh = best2
            ref_h = max(vh, int(vw * 0.85))
            rx0 = max(0, int(vx - vw * 0.7))
            rx1 = min(w, int(vx + vw * 1.7))
            ry0 = max(0, int(vy - ref_h * 2.5))
            ry1 = min(h, int(vy + ref_h * 1.85))
            mask = ((yellow_clean[ry0:ry1, rx0:rx1] > 0) | (vest[ry0:ry1, rx0:rx1] > 0)).astype(np.uint8)
            ys, xs = np.where(mask > 0)
            if len(xs) >= 35:
                raw_h = int(ys.max() - ys.min() + 1)
                bh_est = max(raw_h, min(int(h * 0.24), int(ref_h * 3.1)))
                dog_box = (
                    rx0 + int(xs.min()),
                    ry0 + int(ys.min()),
                    int(xs.max() - xs.min() + 1),
                    bh_est,
                )

    return muop_box, dog_box


# ---------------------------------------------------------------------------
# Detector 2B Helpers: Standing Human Wardrobe+Head BBox & MUOP_CAM Pear Ratio
# ---------------------------------------------------------------------------
def _infer_expected_standing_humans(shot: Dict[str, Any]) -> set:
    """Infers which humans (BO_COI, ME_VUONG, BA_TRON) are expected standing in wide shots."""
    present = {c["id"].replace("char_", "").upper() for c in shot.get("characters_left_to_right", [])}
    p1 = str((shot.get("prompts") or {}).get("nano_banana_start_prompt") or "")
    raw = str(shot.get("raw_action_detail") or "")
    # Strip parenthetical wardrobe descriptions so action verbs (kneels/seated) stay adjacent to handles
    txt = re.sub(r"\([^)]*\)", " ", f"{p1} {raw}").lower()
    txt = re.sub(r"\s+", " ", txt)
    standing: set = set()

    def _is_removed(patterns: Tuple[str, ...]) -> bool:
        return any(re.search(pat, txt) for pat in patterns)

    # @BoCoi standing check
    if "BO_COI" in present or "@bocoi" in txt or "bo coi" in txt:
        removed_bo = _is_removed((
            r"remove[^.]{0,50}@?bo\s*coi",
            r"zero\s+(?:father|bo\s*coi|extra\s+standing)",
            r"@?bo\s*coi[^.]{0,40}(?:kneel|seated|sitting|completely\s+gone)",
            r"(?:dad|father|@?bo\s*coi)[^.]{0,30}kneel",
            r"kneeling\s+(?:skinny\s+)?@?bo\s*coi",
            r"both\s+standing\s+humans[^.]{0,30}completely",
        ))
        if not removed_bo:
            standing.add("BO_COI")

    # @MeVuong standing check
    if "ME_VUONG" in present or "@mevuong" in txt or "me vuong" in txt:
        removed_mv = _is_removed((
            r"@?me\s*vuong\s+(?:is\s+)?completely\s+gone",
            r"remove[^.]{0,50}@?me\s*vuong",
            r"both\s+standing\s+humans[^.]{0,30}completely",
            r"@?me\s*vuong[^.]{0,45}(?:seated|behind\s+(?:dining\s+)?table|walking\s+back)",
            r"(?:seated|chair-fit)\s+(?:mom|@?me\s*vuong)",
        ))
        if not removed_mv and ("stands straight" in txt or "standing" in txt or "ME_VUONG" in present):
            # Exclude dining-table scenes where table/highchair occupy foreground
            if "porridge bowl" not in txt and "highchair" not in txt:
                standing.add("ME_VUONG")

    # @BaTron standing check
    if "BA_TRON" in present or "@batron" in txt or "ba tron" in txt:
        removed_bt = _is_removed((
            r"(?:seated|chair-fit)\s+(?:grandma|@?ba\s*tron)",
            r"@?ba\s*tron[^.]{0,45}(?:seated|behind\s+(?:dining\s+)?table)",
        ))
        if not removed_bt and "porridge bowl" not in txt and "highchair" not in txt:
            standing.add("BA_TRON")

    return standing


def detect_human_bboxes(
    bgr: np.ndarray,
    expected_humans: set,
    set_id: str = "",
) -> Dict[str, Tuple[int, int, int, int, float, float]]:
    """
    Detects standing human bboxes as `(x, y_head, w, h_full, y_head_ratio, h_ratio)`
    anchored on signature wardrobe + clay face + dark hair above.
    """
    if bgr is None or bgr.size == 0 or not expected_humans:
        return {}
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    set_up = (set_id or "").upper()
    out: Dict[str, Tuple[int, int, int, int, float, float]] = {}

    def _match_wardrobe(mask: np.ndarray, exclude_living_left: bool = False) -> Optional[Tuple[int, int, int, int, float, float]]:
        m = mask.copy()
        if exclude_living_left and set_up == "SET_LIVING":
            m[:, : int(w * 0.56)] = 0
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        n, _, st, _ = cv2.connectedComponentsWithStats(m)
        best = None
        best_score = 0.0
        for i in range(1, n):
            sx, sy, sw, sh_px, area = [int(v) for v in st[i]]
            if not (
                0.28 * h <= sy <= 0.68 * h
                and 0.0006 * w * h <= area <= 0.04 * w * h
                and 0.020 * w <= sw <= 0.18 * w
                and 0.032 * h <= sh_px <= 0.30 * h
            ):
                continue
            hx0, hx1 = max(0, int(sx - 0.60 * sw)), min(w, int(sx + 1.85 * sw))
            hy0, hy1 = max(0, int(sy - max(int(0.13 * h), int(sh_px * 1.1)))), min(h, sy + int(0.18 * sh_px))
            hroi = hsv[hy0:hy1, hx0:hx1]
            face = cv2.inRange(hroi, (4, 30, 88), (24, 170, 248))
            face = cv2.morphologyEx(face, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            nf, _, stf, _ = cv2.connectedComponentsWithStats(face)
            face_c = None
            max_fa = 0
            for fi in range(1, nf):
                fx, fy, fw, fh_px, fa = [int(v) for v in stf[fi]]
                if 0.0003 * w * h <= fa <= 0.0068 * w * h and 0.020 * w <= fw <= 0.11 * w and 0.020 * h <= fh_px <= 0.11 * h:
                    fh_y0 = max(0, hy0 + fy - int(0.65 * fh_px))
                    fh_y1 = min(h, hy0 + fy + int(0.25 * fh_px))
                    hair_roi = hsv[fh_y0:fh_y1, hx0 + fx : hx0 + fx + fw]
                    hair = cv2.inRange(hair_roi, (0, 0, 2), (180, 145, 78))
                    if np.count_nonzero(hair) >= 0.06 * fw * max(1, fh_y1 - fh_y0) and fa > max_fa:
                        max_fa = fa
                        hys = np.where(hair > 0)[0]
                        y_head = fh_y0 + int(np.percentile(hys, 3)) if len(hys) > 8 else (hy0 + fy)
                        face_c = (hx0 + fx, y_head, fw, fh_px, fa)
            if not face_c:
                continue
            fx, y_head, fw, fh_px, fa = face_c
            head_plus_torso = max(12, (sy + sh_px) - y_head)
            ly0 = max(sy + sh_px, int(0.62 * h))
            ly1 = min(int(0.76 * h), int(y_head + 0.39 * h))
            lx0, lx1 = max(0, int(sx - 0.10 * sw)), min(w, int(sx + 1.10 * sw))
            cand_bot = sy + int(head_plus_torso * 1.62)
            if ly1 > ly0 + 8:
                lroi = hsv[ly0:ly1, lx0:lx1]
                # Strict dark navy shoes (V <= 88 skips bright sky-blue 500K paper bills on floor!) or pink sandals
                foot = cv2.inRange(lroi, (95, 45, 18), (140, 235, 88)) | cv2.inRange(lroi, (152, 40, 115), (179, 190, 248))
                foot = cv2.morphologyEx(foot, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
                fys = np.where(foot > 0)[0]
                if len(fys) > 10:
                    cand_bot = ly0 + int(np.percentile(fys, 95))
            full_h = max(1, cand_bot - y_head)
            score = area + fa * 2.0
            if score > best_score:
                best_score = score
                best = (sx, y_head, sw, full_h, round(y_head / float(h), 3), round(full_h / float(h), 3))
        return best

    if "BO_COI" in expected_humans:
        bo_m = cv2.inRange(hsv, (94, 48, 75), (120, 185, 225))
        res = _match_wardrobe(bo_m, exclude_living_left=True)
        if res:
            out["BO_COI"] = res
    if "ME_VUONG" in expected_humans:
        mv_m = cv2.inRange(hsv, (155, 25, 150), (179, 130, 252))
        res = _match_wardrobe(mv_m, exclude_living_left=False)
        if res:
            out["ME_VUONG"] = res
    if "BA_TRON" in expected_humans:
        bt_m = cv2.inRange(hsv, (124, 28, 85), (156, 135, 225))
        res = _match_wardrobe(bt_m, exclude_living_left=False)
        if res:
            out["BA_TRON"] = res
    return out


def detect_muop_pear_ratio(
    bgr: np.ndarray,
    muop_box: Optional[Tuple[int, int, int, int]],
) -> Optional[float]:
    """
    Measures upright MUOP_CAM head_width / belly_width via contiguous chord runs anchored on the green bib.
    Returns float ratio when belly silhouette is clearly unoccluded, else None.
    """
    if bgr is None or muop_box is None:
        return None
    h, w = bgr.shape[:2]
    bx, by, bw, bh = muop_box
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    bib = cv2.inRange(hsv, (28, 50, 75), (88, 255, 255))
    roi_b = bib[by : min(h, by + bh), bx : min(w, bx + bw)]
    bys, bxs = np.where(roi_b > 0)
    if len(bys) < 15:
        return None
    bcx, bcy = bx + int(np.mean(bxs)), by + int(np.mean(bys))
    bw_bib = max(12, int(np.percentile(bxs, 95) - np.percentile(bxs, 5)))
    rx0, rx1 = max(0, int(bcx - 1.6 * bw_bib)), min(w, int(bcx + 1.6 * bw_bib))
    ry0, ry1 = max(0, int(bcy - 1.8 * bw_bib)), min(h, int(bcy + 2.8 * bw_bib))
    r_lab = lab[ry0:ry1, rx0:rx1]
    r_hsv = hsv[ry0:ry1, rx0:rx1]
    cy_rel, cx_rel = bcy - ry0, bcx - rx0

    cat_hi = (
        (r_hsv[:, :, 0] >= 4) & (r_hsv[:, :, 0] <= 24) & (r_hsv[:, :, 1] >= 105) & (r_hsv[:, :, 2] >= 70) & (r_lab[:, :, 1] >= 143)
    ) | ((r_hsv[:, :, 0] >= 28) & (r_hsv[:, :, 0] <= 88) & (r_hsv[:, :, 1] >= 50))
    cat_m = cv2.morphologyEx(cat_hi.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lbl, _, _ = cv2.connectedComponentsWithStats(cat_m)
    tl = int(lbl[min(lbl.shape[0] - 1, cy_rel), min(lbl.shape[1] - 1, cx_rel)])
    if tl == 0:
        return None
    cm = (lbl == tl).astype(np.uint8)

    def _chord_w(row_m: np.ndarray) -> int:
        xs = np.where(row_m > 0)[0]
        if len(xs) < 3:
            return 0
        diffs = np.where(np.diff(xs) > 3)[0]
        segs = np.split(xs, diffs + 1)
        best_s = min(segs, key=lambda s: abs(0.5 * (s[0] + s[-1]) - cx_rel))
        return int(best_s[-1] - best_s[0] + 1)

    h_rows = [_chord_w(cm[r, :]) for r in range(max(0, cy_rel - int(0.95 * bw_bib)), max(1, cy_rel - int(0.25 * bw_bib)))]
    b_rows = [_chord_w(cm[r, :]) for r in range(min(cm.shape[0] - 1, cy_rel + int(0.55 * bw_bib)), min(cm.shape[0], cy_rel + int(1.45 * bw_bib)))]
    h_rows = [x for x in h_rows if x > 0]
    b_rows = [x for x in b_rows if x > 0]
    if not h_rows or not b_rows:
        return None
    hw = float(np.median(h_rows))
    bl = float(np.median(b_rows))
    # Skip partially occluded chair/edge detections where belly chord < 1.15 * bib width
    if bl < max(18.0, 1.15 * bw_bib):
        return None
    return round(hw / bl, 2)


# ---------------------------------------------------------------------------
# Detector 4 Helper: Google ✦ Sparkle Watermark Detector
# ---------------------------------------------------------------------------
def detect_sparkle_watermark(bgr: np.ndarray) -> Tuple[bool, float, int]:
    """Detects Google Flow / Gemini / Nano Banana 3 `✦` sparkle or `AI` badge across 720p/1080p/2K/4K and 14 aspect ratios."""
    max_star_corr = 0.0
    try:
        try:
            from flow_watermark_cleaner import detect_pro_star_in_frame
        except ImportError:
            _wm_dir = Path(os.environ.get("SHARED_PACKAGES_DIR", str(Path(__file__).resolve().parents[2] / "shared-packages"))) / "flow-watermark-cleaner"
            if _wm_dir.exists() and str(_wm_dir) not in sys.path:
                sys.path.insert(0, str(_wm_dir))
            from flow_watermark_cleaner import detect_pro_star_in_frame

        m_star = detect_pro_star_in_frame(bgr, kind="auto")
        max_star_corr = float(m_star.get("corr", 0.0))
        if m_star.get("detected"):
            return True, round(float(m_star.get("gain", 0.0)) * 100.0, 1), int(round(max_star_corr * 1000))
    except Exception:
        pass

    h, w = bgr.shape[:2]
    scale = min(w, h) / 720.0
    band = max(8, int(round(20 * scale)))
    # Legacy Zone 2 corner `AI` badge fallback (strict dark-surface threshold, suppressed on bright stripes when star corr < 0.25)
    x0, x1 = max(0, int(round(w - 85 * scale))), max(1, int(round(w - 15 * scale)))
    y0, y1 = max(0, int(round(h - 85 * scale))), max(1, int(round(h - 20 * scale)))
    patch_luma = bgr[y0:y1, x0:x1].mean(axis=2)
    bg_top = bgr[max(0, y0 - band) : y0, x0:x1].mean(axis=2).ravel()
    bg_left = bgr[y0:y1, max(0, x0 - band) : x0].mean(axis=2).ravel()
    med_bg = float(np.median(np.concatenate([bg_top, bg_left]))) if (bg_top.size + bg_left.size) else 128.0
    diff = patch_luma - med_bg
    peak_diff = float(np.percentile(diff, 99))
    bright_mask = diff > 48.0
    bright_px = int(np.sum(bright_mask))
    bright_px_norm = int(round(bright_px / max(0.25, scale * scale)))
    border_px = np.concatenate([bright_mask[0, :], bright_mask[-1, :], bright_mask[:, 0], bright_mask[:, -1]])
    border_frac = float(np.mean(border_px)) if border_px.size else 1.0
    peak_thr = 68.0 if max_star_corr < 0.25 else 58.0
    border_thr = 0.08 if max_star_corr < 0.25 else 0.12
    if peak_diff > peak_thr and 100 <= bright_px_norm <= 1250 and border_frac < border_thr:
        return True, peak_diff, bright_px
    return False, peak_diff, bright_px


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
        sg_mode_pre = str(shot.get("subgroup_cam_mode") or "").upper()
        no_floor_zoom_pre = sg_mode_pre in ("TABLETOP_WAIST_UP", "HUMAN_WAIST_UP", "PET_TABLE_EDGE_PUSH", "MACRO_TABLETOP_SCREW")
        if "day" in rz and set_id in ("SET_LIVING", "SET_KITCHEN") and not no_floor_zoom_pre and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH"):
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

    seen_kf_sha1: Dict[str, str] = {}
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

        kf_sha1 = hashlib.sha1(kf_path.read_bytes()).hexdigest()
        if kf_sha1 in seen_kf_sha1:
            errs.append(
                f"[04d-DUPLICATE-KEYFRAME] Identical PNG bytes as {seen_kf_sha1[kf_sha1]} (sha1={kf_sha1[:12]}) — re-roll solo!"
            )
        else:
            seen_kf_sha1[kf_sha1] = sid

        img = cached_imgs.get(sid)
        if img is None:
            errs.append("Corrupt or unreadable *_start.png")
            shot_reports.append({"shot_id": sid, "pass": False, "errors": errs, "metrics": metrics})
            failed_ids.append(sid)
            continue

        h, w = img.shape[:2]
        if w >= h:
            errs.append(f"[04d-ASPECT] Keyframe is landscape ({w}x{h}) instead of 9:16 portrait!")
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        rz = (shot.get("room_zone") or "").lower()
        set_id = (shot.get("set_id") or "").upper()
        ct = (shot.get("camera_shot_type") or "").upper()
        chars = shot.get("characters_left_to_right", [])
        present_codes = {c["id"].replace("char_", "").upper() for c in chars}
        is_day = "day" in rz and "night" not in rz
        sg_mode = _infer_effective_subgroup_mode(shot)
        is_direct_zoom = bool(sg_mode) or bool(shot.get("subgroup_shot"))
        no_floor_zoom = sg_mode in ("TABLETOP_WAIST_UP", "HUMAN_WAIST_UP", "PET_TABLE_EDGE_PUSH", "MACRO_TABLETOP_SCREW")

        # 1A. Bare floor policy (user removed living-room white sheepskin rug): record rug_area_pct as info metric only
        if is_day and set_id == "SET_LIVING" and not no_floor_zoom and (present_codes & {"MUOP_CAM", "CAU_VANG"}) and ct not in ("HIGH_ANGLE_PERCH", "MACRO_INSERT", "TOP_DOWN_INSERT"):
            rug_roi = hsv[int(0.52 * h) : int(0.94 * h), int(0.12 * w) : int(0.88 * w)]
            rug_mask = (rug_roi[:, :, 1] <= 68) & (rug_roi[:, :, 2] >= 175)
            rug_pct = 100.0 * float(np.count_nonzero(rug_mask)) / float(rug_mask.size)
            metrics["rug_area_pct"] = round(rug_pct, 2)

        # 1B. Cross-Shot Floor Material Histogram Continuity
        if set_id in median_floor_hists and not no_floor_zoom and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH") and is_day:
            for item_sid, hist in floor_hists_by_set.get(set_id, []):
                if item_sid == sid:
                    corr = float(cv2.compareHist(hist, median_floor_hists[set_id], cv2.HISTCMP_CORREL))
                    metrics["floor_hist_corr"] = round(corr, 3)
                    # Require strong wooden-floor match in SET_KITCHEN (<0.55 catches tile swaps like old sh21), relaxed slightly for OTS floor occlusion
                    min_corr = 0.55 if set_id == "SET_KITCHEN" else 0.42
                    if corr < min_corr:
                        errs.append(f"[04d-FLOOR] Floor material mismatch vs {set_id} canonical floor (corr={corr:.3f} < {min_corr:.2f})")
                    break

        # 1B-2. HIGH_ANGLE_PERCH Floor Material Guard (catch terracotta ceramic floor tiles & grey cement grout grids beneath oak console!)
        if ct == "HIGH_ANGLE_PERCH" and set_id == "SET_LIVING":
            pf_roi = hsv[int(0.80 * h) : int(0.98 * h), int(0.05 * w) : int(0.95 * w)]
            pf_h = pf_roi[:, :, 0]
            pf_s = pf_roi[:, :, 1]
            pf_v = pf_roi[:, :, 2]
            med_hue = float(np.median(pf_h[(pf_s > 35) & (pf_v > 45)])) if np.any((pf_s > 35) & (pf_v > 45)) else 15.0
            red_tile_frac = float(np.mean((pf_h < 10) & (pf_s > 75) & (pf_v > 70)))
            metrics["perch_floor_med_hue"] = round(med_hue, 1)
            metrics["perch_floor_red_tile_pct"] = round(red_tile_frac * 100.0, 1)
            if med_hue < 10.5 or red_tile_frac > 0.35:
                errs.append(
                    f"[04d-PERCH-FLOOR-TILE] Terracotta/reddish floor tile detected under oak console (med_hue={med_hue:.1f}, red_tile={red_tile_frac*100:.1f}% — MUST be smooth golden honey-oak wood planks!)"
                )

        # 1E. Skill 02d Architectural Furniture-Anchor & Perch Spatial-Zone Drift Guard (`SET_LIVING` wide shots with XAM_DAI_CA)
        if (
            set_id == "SET_LIVING"
            and "XAM_DAI_CA" in present_codes
            and not is_direct_zoom
            and ct not in ("HIGH_ANGLE_PERCH", "MACRO_INSERT", "TOP_DOWN_INSERT")
        ):
            # In canonical Unit 802 (REF_SET_LIVING_V2 & #01), @XamDaiCa + oak TV console sit strictly in BACK-RIGHT (x=0.50..0.71) BEHIND terracotta divider;
            # drifted foreground-right console puts cool blue-grey @XamDaiCa + dark sunglasses in x=0.77..0.99, y=0.47..0.64 above warm oak wood y=0.58..0.76!
            fg_cat_z = hsv[int(0.47 * h) : int(0.64 * h), int(0.77 * w) : int(0.99 * w)]
            fg_cab_z = hsv[int(0.58 * h) : int(0.76 * h), int(0.77 * w) : int(0.99 * w)]
            fg_slate = float(
                np.mean(
                    (fg_cat_z[:, :, 1] < 58)
                    & (fg_cat_z[:, :, 2] >= 55)
                    & (fg_cat_z[:, :, 2] <= 155)
                    & (((fg_cat_z[:, :, 0] >= 85) & (fg_cat_z[:, :, 0] <= 135)) | (fg_cat_z[:, :, 1] < 28))
                )
            )
            fg_dark = float(np.mean(fg_cat_z[:, :, 2] < 38))
            fg_wood = float(
                np.mean(
                    (fg_cab_z[:, :, 0] >= 8)
                    & (fg_cab_z[:, :, 0] <= 24)
                    & (fg_cab_z[:, :, 1] >= 65)
                    & (fg_cab_z[:, :, 2] >= 48)
                )
            )
            metrics["xam_fg_right_slate"] = round(fg_slate, 3)
            metrics["xam_fg_right_dark"] = round(fg_dark, 3)
            metrics["xam_fg_right_wood"] = round(fg_wood, 3)
            if fg_slate > 0.045 and fg_dark > 0.085 and fg_wood > 0.20:
                errs.append(
                    f"[02d-CABINET-DRIFT] XAM_DAI_CA oak TV console drifted forward in front of terracotta breeze-block divider "
                    f"(fg_right slate={fg_slate:.3f}, dark={fg_dark:.3f}, wood={fg_wood:.3f}; MUST stay in deep back-right corner behind divider!)"
                )

        # 1C. Daytime Warm Omni Color Lock (catch cool cyan-blue ceiling tint)
        if is_day:
            ceil_roi = img[int(0.04 * h) : int(0.20 * h), :].astype(np.float32)
            b_minus_r = float(ceil_roi[:, :, 0].mean() - ceil_roi[:, :, 2].mean())
            metrics["ceil_b_minus_r"] = round(b_minus_r, 2)
            if b_minus_r > 14.0:
                errs.append(f"[04d-COLOR] Artificial cool cyan-blue tint in DAY shot (mean_B - mean_R = {b_minus_r:.1f} > 14.0)")

        # 1D. Daytime Exposure & Wood-Material Uniformity Band + Keyframe Watermark Check
        if is_day and set_id in DAYTIME_COLOR_SETS and ct not in ("TOP_DOWN_INSERT",):
            c_met, c_errs = evaluate_daytime_color_metrics(hsv, set_id, bgr=img, camera_shot_type=ct, is_direct_zoom=is_direct_zoom)
            metrics.update(c_met)
            errs.extend(c_errs)
            if ct not in ("MACRO_INSERT", "HIGH_ANGLE_PERCH") and not is_direct_zoom:
                day_sats.append((sid, c_met["wood_val"]))

        has_kf_logo, kf_peak, kf_bpx = detect_sparkle_watermark(img)
        metrics["has_sparkle_logo"] = has_kf_logo
        if has_kf_logo:
            errs.append(f"[04d-KF-LOGO] Pro ✦/AI watermark found on keyframe (peak={kf_peak:.1f}, px={kf_bpx}) — render clean final keyframe on Ultra acc1!")

        # 2A. Pet BBox Detection: Solo Min-Height (prevents Omni auto-zoom stretching) + Dog>Cat Scale Lock
        mb, db = detect_pet_bboxes(img, present_codes)
        if mb:
            metrics["muop_bbox_h_ratio"] = round(mb[3] / float(h), 3)
            metrics["muop_aspect"] = round(mb[3] / max(1.0, float(mb[2])), 2)
            # Skill 02c: Specular highlight glaze & white-sclera CGI eye audit on MUOP_CAM keyframe
            if mb[2] >= 48 and mb[3] >= 60:
                mx0, my0, mx1, my1 = mb[0], mb[1], min(w, mb[0] + mb[2]), min(h, mb[1] + mb[3])
                cat_hsv = hsv[my0:my1, mx0:mx1]
                cat_torso = cat_hsv[int(0.28 * cat_hsv.shape[0]) : int(0.92 * cat_hsv.shape[0]), :]
                if cat_torso.size > 0:
                    spec_mask = (cat_torso[:, :, 2] > 240) & (cat_torso[:, :, 1] < 45)
                    spec_pct = 100.0 * float(np.count_nonzero(spec_mask)) / float(cat_torso[:, :, 0].size)
                    metrics["muop_specular_pct"] = round(spec_pct, 2)
                    if spec_pct > 4.5:
                        errs.append(f"[04d-SPECULAR-CLAY] Glossy specular highlight on MUOP_CAM clay surface ({spec_pct:.1f}% > 4.5%)")
                eye_band = cat_hsv[int(0.14 * cat_hsv.shape[0]) : int(0.38 * cat_hsv.shape[0]), int(0.22 * cat_hsv.shape[1]) : int(0.78 * cat_hsv.shape[1])]
                if eye_band.size > 0:
                    scl_mask = (eye_band[:, :, 2] > 210) & (eye_band[:, :, 1] < 35)
                    scl_pct = 100.0 * float(np.count_nonzero(scl_mask)) / float(eye_band[:, :, 0].size)
                    metrics["muop_sclera_pct"] = round(scl_pct, 2)
                    if ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT") and 3.5 < scl_pct < 24.0:
                        errs.append(f"[04d-CAT-SCLERA] White CGI eye sclera detected on MUOP_CAM ({scl_pct:.1f}% > 3.5%)")
            pear_r = detect_muop_pear_ratio(img, mb)
            if pear_r is not None:
                metrics["muop_pear_ratio"] = pear_r
                if "MUOP_CAM" in present_codes and ct not in ("HIGH_ANGLE_PERCH", "MACRO_INSERT", "TOP_DOWN_INSERT") and pear_r > 0.76:
                    errs.append(f"[04d-PEAR-SHAPE-DRIFT] MUOP_CAM lost pear silhouette (head/belly={pear_r:.2f} > 0.76)")
        if db:
            metrics["dog_bbox_h_ratio"] = round(db[3] / float(h), 3)
            metrics["dog_aspect"] = round(db[3] / max(1.0, float(db[2])), 2)

        # 2B. Standing Human Wardrobe+Head BBox Detection & Fridge-Horizon Ceiling Guard (wide shots only; exempt direct waist-up zooms!)
        expected_humans = _infer_expected_standing_humans(shot)
        if expected_humans and not is_direct_zoom and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH", "WORMS_EYE_LOW", "OTS_LOW_ANGLE", "REACTION_CUTAWAY"):
            h_boxes = detect_human_bboxes(img, expected_humans, set_id=set_id)
            for h_code, (_, _, _, _, yh_r, hr) in h_boxes.items():
                key_pfx = h_code.lower()
                metrics[f"{key_pfx}_head_y_ratio"] = yh_r
                metrics[f"{key_pfx}_h_ratio"] = hr
                max_living_hr = 0.312 if h_code == "BO_COI" else 0.305
                min_living_yh = 0.382 if h_code == "BO_COI" else 0.405
                if set_id == "SET_LIVING" and (hr > max_living_hr or yh_r < min_living_yh):
                    errs.append(
                        f"[04d-HUMAN-TOO-TALL] Standing {h_code} exceeds SET_LIVING fridge horizon (h={hr:.1%}, y_head={yh_r:.3f})"
                    )
                elif set_id in ("SET_KITCHEN", "SET_FOYER", "SET_FOYER_ENTRANCE") and (hr > 0.345 or yh_r < 0.365):
                    errs.append(
                        f"[04d-HUMAN-TOO-TALL] Standing {h_code} exceeds {set_id} ceiling (h={hr:.1%}, y_head={yh_r:.3f})"
                    )

        tier = shot.get("video_render_tier") or ""
        fg_codes = {c["id"].replace("char_", "").upper() for c in chars if int(c.get("ensemble_tier", 1)) != 3}
        if tier == "OMNI_FLASH_DIALOGUE" and len(fg_codes) == 1 and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH", "TWO_TIER_ENSEMBLE"):
            if "MUOP_CAM" in fg_codes and mb is not None and (mb[3] / float(h)) < 0.135:
                errs.append(f"[04d-SIZE] Solo MUOP_CAM too small in keyframe ({mb[3]/h:.1%} < 13.5%)")
            if "CAU_VANG" in fg_codes and db is not None and (db[3] / float(h)) < 0.135:
                errs.append(f"[04d-SIZE] Solo CAU_VANG too small in keyframe ({db[3]/h:.1%} < 13.5%)")

        if ct == "TWO_TIER_ENSEMBLE" and set_id != "SET_SPA" and "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes and mb and db:
            # Verify upright standing pose and plausible whole-pet proportions before enforcing Dog >= Cat
            if 0.10 * h <= mb[3] <= 0.65 * h and 0.10 * h <= db[3] <= 0.65 * h and (db[3] / max(1.0, float(db[2]))) >= 0.90:
                if db[1] > mb[1] + int(0.035 * h) and db[3] < mb[3] * 0.92:
                    errs.append(
                        f"[04d-SCALE] Pet height inversion: CAU_VANG h={db[3]/h:.1%} < MUOP_CAM h={mb[3]/h:.1%} (must match doorway scale Dog > Cat!)"
                    )

        # Kitchen dining-table pet oversize guard (check MUOP_CAM orange+green bib bbox; yellow dog bbox merges with oak dining chairs!)
        has_humans_kf = any(c in present_codes for c in ("BA_TRON", "ME_VUONG", "BO_COI", "GA_NHON", "CUC_BOT"))
        if set_id == "SET_KITCHEN" and has_humans_kf and not is_direct_zoom and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
            if mb and "MUOP_CAM" in present_codes and (mb[3] / float(h)) > 0.27:
                errs.append(f"[04d-PET-TABLE-OVERSIZE] MUOP_CAM too large in SET_KITCHEN ensemble ({mb[3]/h:.1%} > 27%)")

        # Manifest 6-chip REF audit: ensure distinctive pet characters never have their REF_* truncated off
        mf_path_kf = ep_dir / "flow_batches" / "flow_zero_token_manifest.json"
        if mf_path_kf.exists():
            try:
                if not hasattr(run_keyframe_perceptual_qc, "_mf_cache") or run_keyframe_perceptual_qc._mf_cache[0] != str(mf_path_kf):
                    mf_data = json.loads(mf_path_kf.read_text(encoding="utf-8"))
                    run_keyframe_perceptual_qc._mf_cache = (
                        str(mf_path_kf),
                        {j.get("shotId"): j.get("chips", []) for j in mf_data.get("phase1_image_jobs", [])},
                    )
                j_chips = run_keyframe_perceptual_qc._mf_cache[1].get(sid) or []
                is_single_v3 = len(j_chips) == 1 and str(j_chips[0]).startswith("V3KF_")
                if j_chips and not is_single_v3:
                    for pet_code in ("CAU_VANG", "MUOP_CAM", "XAM_DAI_CA"):
                        if pet_code in present_codes and f"REF_{pet_code}" not in j_chips and "REF_PETS_TRIO" not in j_chips:
                            errs.append(f"[04d-MISSING-PET-REF] Shot includes {pet_code} but REF_{pet_code} was truncated from 6-chip Phase 1 manifest!")
            except Exception:
                pass

        ok_shot = len(errs) == 0
        if not ok_shot:
            failed_ids.append(sid)
        shot_reports.append({"shot_id": sid, "pass": ok_shot, "errors": errs, "metrics": metrics})

    spread_fails = apply_daytime_spread_guard(shot_reports, day_sats, metric_prefix="")
    matrix_fails = apply_cross_shot_matrix_guards(shot_reports, shots, metric_prefix="")
    bipedal_fails = run_keyframe_bipedal_dog_qc(sb, ep_dir, shot_reports, load_studio_config())
    for sf in spread_fails + matrix_fails + bipedal_fails:
        if sf not in failed_ids:
            failed_ids.append(sf)

    return shot_reports, failed_ids


def _shot_expects_bipedal_dog(shot: Dict[str, Any]) -> bool:
    """Returns True when CAU_VANG appears and is expected to stand upright on 2 hind legs (not lying/pancake)."""
    chars = shot.get("characters_left_to_right", [])
    if not any(c.get("id") == "char_cau_vang" for c in chars):
        return False
    p_txt = " ".join(
        [
            str(shot.get("raw_action_detail") or ""),
            str((shot.get("prompts") or {}).get("nano_banana_start_prompt") or ""),
        ]
    ).lower()
    if any(k in p_txt for k in ("pancake", "belly-down", "sprawling", "lying flat", "sleeping", "curled up", "asleep", "nằm bẹp")):
        return False
    return True


def run_keyframe_bipedal_dog_qc(
    sb: Dict[str, Any],
    ep_dir: Path,
    shot_reports: List[Dict[str, Any]],
    cfg: Dict[str, Any],
) -> List[str]:
    """Runs OWLv2 cartoon-dog bbox aspect-ratio check on keyframes expecting upright bipedal CAU_VANG."""
    vphys = cfg.get("vision_physics_qc", {})
    if not bool(vphys.get("enabled", True)) or not bool(vphys.get("enable_owlv2_object_count", True)):
        return []
    venv_rel = str(vphys.get("venv_python", ".venv-voice/Scripts/python.exe"))
    venv_py = Path(venv_rel) if Path(venv_rel).is_absolute() else (Path(__file__).resolve().parent.parent / venv_rel)
    helper_py = Path(__file__).resolve().parent / "local_vision_physics_qc.py"
    if not venv_py.exists() or not helper_py.exists():
        return []

    rep_map = {r["shot_id"]: r for r in shot_reports}
    dog_min_ar = float(vphys.get("bipedal_dog_min_ar", 1.44))
    cache_rel = str(vphys.get("qc_cache_dir", ".tools/qc_models"))
    cache_dir = (Path(cache_rel) if Path(cache_rel).is_absolute() else (Path(__file__).resolve().parent.parent / cache_rel)) / "hf_cache"

    clips_payload: List[Dict[str, Any]] = []
    for sh in sb.get("shots", []):
        sid = sh["shot_id"]
        if not _shot_expects_bipedal_dog(sh):
            continue
        kf = ep_dir / "renders" / f"{sid}_start.png"
        if kf.exists():
            clips_payload.append({
                "shot_id": sid,
                "frame_paths": [str(kf)],
                "expected_counts": {"dog": 1},
                "check_bipedal_dog": True,
            })

    if not clips_payload:
        return []

    added_fails: List[str] = []
    with tempfile.TemporaryDirectory(prefix="kf_dog_qc_") as tmp:
        in_j = Path(tmp) / "dog_in.json"
        out_j = Path(tmp) / "dog_out.json"
        in_j.write_text(json.dumps({"clips": clips_payload}, indent=2), encoding="utf-8")
        proc = subprocess.run(
            [
                str(venv_py),
                str(helper_py),
                "--input-json", str(in_j),
                "--output-json", str(out_j),
                "--cache-dir", str(cache_dir),
                "--owlv2-model", str(vphys.get("owlv2_model_id", "google/owlv2-base-patch16-ensemble")),
                "--owl-threshold", "0.20",
                "--dog-min-ar", str(dog_min_ar),
                "--max-vram-mb", str(vphys.get("max_vram_mb", 3800)),
                "--no-dinov2",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0 or not out_j.exists():
            return []
        res = json.loads(out_j.read_text(encoding="utf-8"))
        for sid, pdata in (res.get("clips") or {}).items():
            rep = rep_map.get(sid)
            if not rep:
                continue
            ar = pdata.get("owl_dog_min_ar")
            if ar is not None:
                rep.setdefault("metrics", {})["owl_dog_ar"] = ar
                if float(ar) < dog_min_ar:
                    rep["errors"].append(
                        f"[04d-QUADRUPED-DOG] CAU_VANG appears four-legged/crouched (OWLv2 box h/w={ar:.2f} < {dog_min_ar:.2f} — must stand upright on 2 hind legs!)"
                    )
                    rep["pass"] = False
                    added_fails.append(sid)
    return added_fails


# ---------------------------------------------------------------------------
# Phase 2 Video Continuity + Watermark + FFmpeg Forensics QC
# ---------------------------------------------------------------------------
def _probe_ffmpeg_freeze(mp4: Path, ffmpeg_bin: str, min_dur: float = 2.0) -> List[float]:
    """Detects frozen video segments >= min_dur using FFmpeg freezedetect."""
    proc = subprocess.run(
        [
            ffmpeg_bin, "-hide_banner", "-nostats", "-i", str(mp4),
            "-vf", f"freezedetect=n=-60dB:d={min_dur:.2f}",
            "-an", "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=False,
    )
    return [round(float(m), 2) for m in re.findall(r"freeze_duration:\s*([0-9]+(?:\.[0-9]+)?)", proc.stderr or "")]


def _probe_ffmpeg_silence(media: Path, ffmpeg_bin: str, noise_db: float = -38.0, min_dur: float = 0.35) -> Dict[str, float]:
    """Measures duration, total silence duration, and silence ratio via FFmpeg silencedetect."""
    proc = subprocess.run(
        [
            ffmpeg_bin, "-hide_banner", "-nostats", "-i", str(media),
            "-vn", "-af", f"silencedetect=n={noise_db:.1f}dB:d={min_dur:.2f}",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=False,
    )
    stderr = proc.stderr or ""
    dur_sec = 0.0
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if m_dur:
        dur_sec = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
    sil_durs = [float(x) for x in re.findall(r"silence_duration:\s*([0-9]+(?:\.[0-9]+)?)", stderr)]
    # Handle trailing silence still open at EOF (silence_start without matching silence_duration)
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9]+(?:\.[0-9]+)?)", stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9]+(?:\.[0-9]+)?)", stderr)]
    total_sil = sum(sil_durs)
    if len(starts) > len(ends) and dur_sec > starts[-1]:
        total_sil += max(0.0, dur_sec - starts[-1])
    total_sil = min(dur_sec, total_sil) if dur_sec > 0 else total_sil
    sil_ratio = (total_sil / dur_sec) if dur_sec > 0.05 else 0.0
    return {
        "duration_sec": round(dur_sec, 2),
        "silence_sec": round(total_sil, 2),
        "silence_ratio": round(sil_ratio, 3),
        "active_speech_sec": round(max(0.0, dur_sec - total_sil), 2),
    }


def _probe_ffmpeg_loudness_true_peak(mp4: Path, ffmpeg_bin: str) -> Dict[str, Optional[float]]:
    """Measures EBU R128 Integrated Loudness (LUFS) & True Peak (dBTP)."""
    proc = subprocess.run(
        [
            ffmpeg_bin, "-hide_banner", "-nostats", "-i", str(mp4),
            "-vn", "-filter_complex", "ebur128=peak=true",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        check=False,
    )
    stderr = proc.stderr or ""
    # Parse final Summary section (last match of I: ... LUFS and Peak: ... dBFS)
    m_i = re.findall(r"Summary:[\s\S]*?\bI:\s*(-?\d+(?:\.\d+)?)\s*LUFS", stderr)
    m_tp = re.findall(r"True peak:[\s\S]*?\bPeak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", stderr)
    return {
        "integrated_lufs": round(float(m_i[-1]), 2) if m_i else None,
        "true_peak_dbtp": round(float(m_tp[-1]), 2) if m_tp else None,
    }


def _audit_one_video(args_tuple: Tuple[Dict[str, Any], Path, Path, bool, float, Dict[str, Any]]) -> Dict[str, Any]:
    shot, ep_dir, video_dir, allow_watermark, f0_mae_max, vphys_cfg = args_tuple
    sid = shot["shot_id"]
    tier = shot.get("video_render_tier") or ""
    if tier in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT"):
        return {"shot_id": sid, "pass": True, "skipped": True, "tier": tier, "errors": [], "warnings": [], "metrics": {}}

    mp4 = video_dir / f"{sid}_raw.mp4"
    kf_path = ep_dir / "renders" / f"{sid}_start.png"
    errs: List[str] = []
    warns: List[str] = []
    metrics: Dict[str, Any] = {"video_path": str(mp4.name)}

    if not mp4.exists():
        return {"shot_id": sid, "pass": False, "errors": [f"Missing video file {mp4.name}"], "warnings": [], "metrics": metrics}

    if mp4.stat().st_size < 400_000:
        return {"shot_id": sid, "pass": False, "errors": [f"[04d-CORRUPT-MP4] {mp4.name} too small ({mp4.stat().st_size // 1024} KB < 400 KB — likely image/truncated download)"], "warnings": [], "metrics": metrics}

    cap = cv2.VideoCapture(str(mp4))
    if not cap.isOpened():
        return {"shot_id": sid, "pass": False, "errors": [f"Cannot open {mp4.name}"], "warnings": [], "metrics": metrics}

    vid_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    vid_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    metrics["video_width"] = vid_w
    metrics["video_height"] = vid_h
    is_draft_dir = video_dir.name == "renders_draft"
    if vid_w > 0 and vid_w < 720:
        if is_draft_dir:
            warns.append(f"[04d-LOW-RES-DRAFT] Draft clip is {vid_w}x{vid_h} (< 720px width)")
        else:
            errs.append(f"[04d-LOW-RES] Final clip resolution {vid_w}x{vid_h} < 720px width — MUST download FREE 720p/1080p Upscaled from Flow (NEVER ship raw 360x640!)")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or int(fps * 4))
    dur = total_frames / max(1.0, fps)
    metrics["duration_sec"] = round(dur, 2)

    fracs = vphys_cfg.get("sample_fracs") or [0.0, 0.25, 0.5, 0.75, 0.96]
    sample_times = [
        min(max(0.0, dur - 0.15), (max(0.35 if dur > 1.2 else 0.0, dur * float(fr)) if idx == 1 else dur * float(fr)))
        for idx, fr in enumerate(fracs)
    ]
    sampled_small: List[np.ndarray] = []
    sampled_full: List[Tuple[float, np.ndarray]] = []
    for t_sec in sample_times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t_sec * 1000.0)
        ok, frm = cap.read()
        if ok and frm is not None:
            sampled_full.append((t_sec, frm))
            sampled_small.append(cv2.resize(frm, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32))
    step_025s = max(1, int(round(fps / 4.0)))
    dense_small: List[np.ndarray] = []
    for fidx in range(0, total_frames, step_025s)[:36]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fidx)
        ok, dfrm = cap.read()
        if ok and dfrm is not None:
            dense_small.append(cv2.resize(dfrm, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32))
    cap.release()

    if len(sampled_full) < 2:
        return {"shot_id": sid, "pass": False, "errors": ["Too few readable frames in video clip"], "warnings": [], "metrics": metrics}

    # 3A. Temporal Stability & Frame-0 Drift
    adj_maes = [float(np.abs(sampled_small[i + 1] - sampled_small[i]).mean()) for i in range(len(sampled_small) - 1)]
    max_adj_mae = max(adj_maes) if adj_maes else 0.0
    metrics["max_adjacent_mae"] = round(max_adj_mae, 2)
    # Catch hard camera cuts / room swaps inside an 8s clip (t=0.4s -> later)
    internal_adj_max = max(adj_maes[1:]) if len(adj_maes) > 1 else max_adj_mae
    metrics["internal_drift_mae"] = round(internal_adj_max, 2)
    cam_motion = (shot.get("camera_3d", {}).get("camera_motion") or "locked_static_wes_anderson").lower()
    is_static_cam = cam_motion == "locked_static_wes_anderson"
    ct = (shot.get("camera_shot_type") or "").upper()
    sg_mode = (shot.get("subgroup_cam_mode") or "").upper()
    is_tight_subgroup = (
        sg_mode in ("HUMAN_WAIST_UP", "TABLETOP_WAIST_UP", "PET_FLOOR_CLOSEUP", "PET_TABLE_EDGE_PUSH", "MACRO_FLOOR_SHARDS", "MACRO_TABLETOP_SCREW", "SPA_GROOMING_TABLE")
        or (bool(sg_mode) and "WIDE" not in sg_mode)
        or ct in ("WORMS_EYE_LOW", "OTS_LOW_ANGLE", "CLOSE_UP", "MEDIUM_CLOSE_UP", "HIGH_ANGLE_PERCH", "DOORWAY_BACKLIT")
    )
    jump_maes = [float(np.abs(dense_small[i + 1] - dense_small[i]).mean()) for i in range(len(dense_small) - 1)]
    max_025s_jump = max(jump_maes) if jump_maes else 0.0
    metrics["max_025s_jump_mae"] = round(max_025s_jump, 2)
    bg_025s_jump = 0.0
    if jump_maes:
        peak_j = int(np.argmax(jump_maes))
        d_top = np.abs(dense_small[peak_j + 1][:52, :] - dense_small[peak_j][:52, :])
        bg_025s_jump = float(0.5 * (d_top[:, :48].mean() + d_top[:, 132:].mean()))
    metrics["bg_025s_jump_mae"] = round(bg_025s_jump, 2)
    jump_025s_max = 12.0 if (ct == "MACRO_INSERT" or sg_mode == "MACRO_FLOOR_SHARDS") else (16.5 if sg_mode == "HUMAN_WAIST_UP" else (7.8 if is_tight_subgroup else 4.2))
    bg_jump_min = 5.5 if sg_mode == "HUMAN_WAIST_UP" else 2.6
    if is_static_cam and max_025s_jump > jump_025s_max and (bg_025s_jump >= bg_jump_min or max_025s_jump > max(jump_025s_max * 1.85, 22.0)):
        errs.append(f"[04d-MIDCLIP-JUMPCUT] Abrupt mid-clip jump-cut or character teleport detected (max_025s_jump={max_025s_jump:.1f} > {jump_025s_max:.1f}, bg_jump={bg_025s_jump:.1f})")

    kf_bgr = cv2.imread(str(kf_path)) if kf_path.exists() else None
    f0_mae = 0.0
    if kf_bgr is not None:
        kf_small = cv2.resize(kf_bgr, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
        f0_mae = float(np.abs(sampled_small[0] - kf_small).mean())
        metrics["f0_mae"] = round(f0_mae, 2)
        kf_hsv = cv2.cvtColor(kf_bgr, cv2.COLOR_BGR2HSV)
        f0_hsv = cv2.cvtColor(sampled_full[0][1], cv2.COLOR_BGR2HSV)
        f0_dsat = abs(float(f0_hsv[:, :, 1].mean()) - float(kf_hsv[:, :, 1].mean()))
        f0_dval = abs(float(f0_hsv[:, :, 2].mean()) - float(kf_hsv[:, :, 2].mean()))
        metrics["f0_dsat"] = round(f0_dsat, 1)
        metrics["f0_dval"] = round(f0_dval, 1)
        # Skill 04e Strict Frame-0 Pixel-Lock (`<= f0_mae_max`: 9.5 native, 22.0 360p-upscaled)
        if f0_mae > f0_mae_max:
            errs.append(f"[04d-F0-REFRAME] Frame-0 pixel-lock broken vs start.png (F0_MAE={f0_mae:.1f} > {f0_mae_max:.1f} — reroll or use Frames mode!)")
        if f0_dsat > 11.5 or f0_dval > 9.5:
            errs.append(f"[04d-F0-COLOR] Frame-0 color shifted vs start.png (dSat={f0_dsat:.1f}, dVal={f0_dval:.1f})")

    if bool(vphys_cfg.get("enable_ffmpeg_freeze_silence", True)) and ct not in ("TOP_DOWN_INSERT",):
        min_frz = float(vphys_cfg.get("freeze_min_duration_sec", 2.0))
        frz_durs = _probe_ffmpeg_freeze(mp4, get_ffmpeg_bin(), min_dur=min_frz)
        metrics["freeze_durations_sec"] = frz_durs
        metrics["max_freeze_sec"] = max(frz_durs) if frz_durs else 0.0
        if frz_durs and max(frz_durs) >= min_frz:
            errs.append(f"[04d-VIDEO-FREEZE] Frozen video segment detected ({max(frz_durs):.2f}s >= {min_frz:.1f}s)")

    has_speaker = any(c.get("mouth_state") == "speaking" for c in shot.get("characters_left_to_right", []))
    if has_speaker and bool(vphys_cfg.get("enable_mouth_activity_check", True)) and len(adj_maes) >= 2:
        speech_motion = max(adj_maes[1:])
        metrics["speech_motion_mae"] = round(speech_motion, 2)
        if speech_motion < 0.8:
            errs.append(f"[04d-STATIC-SPEAKER] Speaking shot shows virtually zero visual motion (speech_motion_mae={speech_motion:.2f} < 0.8)")
    rz = (shot.get("room_zone") or "").lower()
    set_id = (shot.get("set_id") or "").upper()
    cut_thresh = 52.0 if set_id == "SET_HALLWAY" else 42.0
    if internal_adj_max > cut_thresh:
        errs.append(f"[04d-CUT] Mid-clip camera cut or abrupt scene morph detected (internal_mae={internal_adj_max:.1f} > {cut_thresh:.1f})")

    # 1D (Video). Daytime Saturation, Exposure Band & Temporal Color Stability (`t=0.4s` -> `t=end`)
    is_day = "day" in rz and "night" not in rz
    if is_day and set_id in DAYTIME_COLOR_SETS and ct not in ("TOP_DOWN_INSERT",):
        _, rep_frm = sampled_full[1] if len(sampled_full) > 1 else sampled_full[0]
        rep_hsv = cv2.cvtColor(rep_frm, cv2.COLOR_BGR2HSV)
        c_met, c_errs = evaluate_daytime_color_metrics(rep_hsv, set_id, bgr=rep_frm, camera_shot_type=ct)
        metrics["video_mean_sat"] = c_met["mean_sat"]
        metrics["video_mean_val"] = c_met["mean_val"]
        metrics["video_black_p05"] = c_met["black_p05"]
        metrics["video_wood_sat"] = c_met["wood_sat"]
        metrics["video_wood_val"] = c_met["wood_val"]
        metrics["video_warmth_rb"] = c_met["warmth_rb"]
        if ct not in ("MACRO_INSERT", "HIGH_ANGLE_PERCH"):
            metrics["_is_daytime_color_checked"] = True
        if kf_bgr is not None and f0_mae <= f0_mae_max and f0_dsat <= 7.5 and f0_dval <= 8.5:
            warns.extend([f"{e} (inherited from approved keyframe)" for e in c_errs])
        else:
            errs.extend(c_errs)
        if len(sampled_full) >= 3 and ct not in ("DOORWAY_BACKLIT",) and set_id != "SET_HALLWAY":
            end_hsv = cv2.cvtColor(sampled_full[-1][1], cv2.COLOR_BGR2HSV)
            dt_sat = abs(float(end_hsv[:, :, 1].mean()) - float(rep_hsv[:, :, 1].mean()))
            dt_val = abs(float(end_hsv[:, :, 2].mean()) - float(rep_hsv[:, :, 2].mean()))
            if dt_sat > 8.0 or dt_val > 9.0:
                errs.append(f"[04d-COLOR-TIMEDRIFT] Clip color shifted over time t=0.4s->end (dSat={dt_sat:.1f}, dVal={dt_val:.1f})")

    # 4. Google ✦ Sparkle & Zone-2 Wordmark Multi-Frame Watermark Check (full-clip 16-frame median + sampled frames)
    has_logo = False
    peak_diff = 0.0
    bright_px = 0
    try:
        try:
            from flow_watermark_cleaner import video_has_pro_watermark
        except ImportError:
            _wm_dir = Path(os.environ.get("SHARED_PACKAGES_DIR", str(Path(__file__).resolve().parents[2] / "shared-packages"))) / "flow-watermark-cleaner"
            if _wm_dir.exists() and str(_wm_dir) not in sys.path:
                sys.path.insert(0, str(_wm_dir))
            from flow_watermark_cleaner import video_has_pro_watermark

        if video_has_pro_watermark(mp4, sample_count=16, start_png_path=kf_path if kf_path.exists() else None):
            has_logo = True
            peak_diff = 100.0
            bright_px = 500
    except Exception:
        pass
    if not has_logo:
        for _, wm_frm in sampled_full:
            f_logo, f_peak, f_bpx = detect_sparkle_watermark(wm_frm)
            if f_peak > peak_diff:
                peak_diff = f_peak
            if f_logo:
                star_hit = False
                max_star_corr = 0.0
                try:
                    from flow_watermark_cleaner import detect_pro_star_in_frame

                    res_list = [detect_pro_star_in_frame(wm_frm, kind=k) for k in ("mp4", "png", "upscale")]
                    star_hit = any(bool(r.get("detected")) for r in res_list)
                    max_star_corr = max(float(r.get("corr", 0.0)) for r in res_list)
                except Exception:
                    star_hit = False
                    max_star_corr = 0.0
                if not star_hit and max_star_corr < 0.25:
                    f_logo = False
                elif kf_bgr is not None and not star_hit:
                    _, kf_corner_peak, _ = detect_sparkle_watermark(kf_bgr)
                    if kf_corner_peak >= 36.0 and f_peak <= kf_corner_peak + 48.0:
                        f_logo = False
                if f_logo:
                    has_logo = True
                    peak_diff = f_peak
                    bright_px = f_bpx
                    break
    metrics["has_sparkle_logo"] = has_logo
    metrics["logo_peak_diff"] = round(peak_diff, 1)
    if has_logo and not allow_watermark:
        errs.append(f"[04d-LOGO] Google ✦/Veo watermark detected (peak_diff={peak_diff:.1f}, bright={bright_px}) — clean via remove_pro_watermark.py or render on Ultra!")

    # 2B. Video Temporal Pet Pear-Shape, Xam Inflation, Static-Clone & Dog>Cat Ratio Check anchored to clip start t=0.4s -> t=6.8s
    present_codes = {c["id"].replace("char_", "").upper() for c in shot.get("characters_left_to_right", [])}
    is_static_cam_global = (shot.get("camera_3d", {}).get("camera_motion") or "locked_static_wes_anderson").lower() == "locked_static_wes_anderson"

    # Detector 2C: Static-Camera Foreground Clone / Giant Morph Detector (6x4 patch-grid vs Frame-0 start.png)
    if is_static_cam_global and kf_bgr is not None and has_speaker and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT") and "door_crack" not in rz:
        max_patch_vs_kf = 0.0
        for sm_idx in range(1, len(sampled_small)):
            pdiff = np.abs(sampled_small[sm_idx] - kf_small)
            for gy in range(6):
                for gx in range(4):
                    pm = float(pdiff[gy * 53 : (gy + 1) * 53, gx * 45 : (gx + 1) * 45].mean())
                    if pm > max_patch_vs_kf:
                        max_patch_vs_kf = pm
        metrics["static_max_patch_mae"] = round(max_patch_vs_kf, 1)
        has_humans_vid = any(c in present_codes for c in ("BA_TRON", "ME_VUONG", "BO_COI", "GA_NHON", "CUC_BOT"))
        max_char_pct = max(
            [float(c.get("projected_body_height_pct_start") or 0.0) for c in shot.get("characters_left_to_right", [])] or [0.0]
        )
        is_fg_closeup = is_tight_subgroup or max_char_pct >= 30.0 or (not has_humans_vid and len(present_codes) <= 3)
        upscale_pad = min(10.0, max(0.0, f0_mae - 5.5)) if (kf_bgr is not None and f0_mae <= f0_mae_max) else 0.0
        tight_pad = 32.0 if sg_mode == "HUMAN_WAIST_UP" else (18.0 if (has_humans_vid and is_fg_closeup) else (14.0 if is_fg_closeup else 0.0))
        clone_patch_thresh = (39.0 if has_humans_vid else 36.5) + upscale_pad + tight_pad
        if max_patch_vs_kf > clone_patch_thresh:
            errs.append(
                f"[04d-STATIC-CLONE-OR-MORPH] Static dialogue shot spawned foreground clone or morphed room patch vs start.png (max_patch_mae={max_patch_vs_kf:.1f} > {clone_patch_thresh:.1f})"
            )

    # Detector 2D: XAM_DAI_CA Blue-Grey Silhouette Inflation Detector (catches 500% giant grey-cat head inflation mid-clip!)
    if "XAM_DAI_CA" in present_codes and is_static_cam_global and kf_bgr is not None and ct not in ("TOP_DOWN_INSERT",):
        def _detect_xam_blob(bgr_img: np.ndarray) -> Optional[Tuple[int, int, int, int, int]]:
            ih, iw = bgr_img.shape[:2]
            hsv_x = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2HSV)
            # Matte blue-grey clay (excludes bright blue night sky at upper balcony & bright white walls)
            mask_x = cv2.inRange(hsv_x, np.array([96, 22, 48]), np.array([126, 130, 178]))
            # Exclude upper ceiling/sky band top 22% (and left balcony night-sky pane when Xam is on right-wall living console)
            mask_x[: int(ih * 0.22), :] = 0
            if set_id == "SET_LIVING" and ct != "HIGH_ANGLE_PERCH":
                mask_x[:, : int(iw * 0.45)] = 0
            elif set_id == "SET_SPA":
                mask_x[:, int(iw * 0.45) :] = 0
            mask_x = cv2.morphologyEx(mask_x, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            mask_x = cv2.morphologyEx(mask_x, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
            num_l, _, stats_x, _ = cv2.connectedComponentsWithStats(mask_x, connectivity=8)
            best_b = None
            best_a = 0
            for li in range(1, num_l):
                x0, y0, ww, hh, area = [int(v) for v in stats_x[li]]
                if area < int(iw * ih * 0.0025):
                    continue
                if ww > int(iw * 0.65) or hh > int(ih * 0.65):
                    continue
                if area > best_a:
                    best_a = area
                    best_b = (x0, y0, ww, hh, area)
            return best_b

        base_xam = _detect_xam_blob(kf_bgr)
        if base_xam is not None:
            bx_x, by_x, bw_x, bh_x, ba_x = base_xam
            kf_h = float(kf_bgr.shape[0])
            base_cx = (bx_x + 0.5 * bw_x) / float(kf_bgr.shape[1])
            for idx_x, (t_sx, frm_x) in enumerate(sampled_full):
                if idx_x == 0:
                    continue
                cur_xam = _detect_xam_blob(frm_x)
                if cur_xam is not None:
                    cx_x, cy_x, cw_x, ch_x, ca_x = cur_xam
                    cur_cx = (cx_x + 0.5 * cw_x) / float(frm_x.shape[1])
                    if abs(cur_cx - base_cx) > 0.35:
                        continue
                    fh_x = float(frm_x.shape[0])
                    # Normalize heights by frame height in case raw video resolution differs from 2K keyframe
                    h_ratio = (ch_x / fh_x) / max(0.01, bh_x / kf_h)
                    area_ratio = (ca_x / (fh_x * frm_x.shape[1])) / max(1e-5, ba_x / (kf_h * kf_bgr.shape[1]))
                    xam_rise = (by_x / kf_h) - (cy_x / fh_x)
                    metrics["xam_height_growth"] = round(max(float(metrics.get("xam_height_growth", 1.0)), h_ratio), 2)
                    metrics["xam_area_growth"] = round(max(float(metrics.get("xam_area_growth", 1.0)), area_ratio), 2)
                    if area_ratio > 2.15 or (h_ratio > 1.55 and area_ratio > 1.45 and xam_rise > -0.02):
                        errs.append(
                            f"[04d-XAM-ZOOM] XAM_DAI_CA inflated/morphed mid-clip at t={t_sx:.1f}s (h={h_ratio:.2f}x, area={area_ratio:.2f}x, rise={xam_rise:.3f})"
                        )
                        break

    base_muop_h: Optional[float] = None
    base_muop_y: Optional[float] = None
    scale_inv_msgs: List[str] = []
    cat_stretch_msgs: List[str] = []
    for idx_f, (t_s, frm) in enumerate(sampled_full):
        if idx_f == 0:
            continue
        fh, fw = frm.shape[:2]
        mb, db = detect_pet_bboxes(frm, present_codes)
        if idx_f == 1 and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH"):
            if mb:
                metrics["muop_bbox_h_ratio"] = round(mb[3] / float(fh), 3)
            if db:
                metrics["dog_bbox_h_ratio"] = round(db[3] / float(fh), 3)
        if mb and "MUOP_CAM" in present_codes and ct not in ("TOP_DOWN_INSERT",):
            ar = mb[3] / max(1.0, float(mb[2]))
            metrics["video_muop_max_ar"] = max(float(metrics.get("video_muop_max_ar", 0.0)), round(ar, 2))
            if ar > 3.0 and mb[2] >= int(0.08 * fw):
                cat_stretch_msgs.append(f"[04d-CAT-STRETCH] MUOP_CAM elongated vertically at t={t_s:.1f}s (h/w={ar:.2f} > 3.00)")
            if base_muop_h is None:
                if (mb[3] / float(fh)) >= 0.08:
                    base_muop_h = float(mb[3])
                    base_muop_y = float(mb[1])
            else:
                growth = float(mb[3]) / base_muop_h
                head_rise = ((base_muop_y or float(mb[1])) - float(mb[1])) / float(fh)
                metrics["muop_height_growth"] = round(max(float(metrics.get("muop_height_growth", 1.0)), growth), 2)
                is_static_cam = (shot.get("camera_3d", {}).get("camera_motion") or "locked_static_wes_anderson").lower() == "locked_static_wes_anderson"
                f0_mae_v = float(metrics.get("f0_mae") or 99.0)
                if set_id == "SET_SPA" and f0_mae_v <= 11.5:
                    cat_zoom_hit = growth > 1.75 and head_rise > 0.08
                else:
                    cat_zoom_hit = (len(present_codes) == 1 and (growth > 1.42 and head_rise > 0.045)) or (is_static_cam and ((growth > 1.85 and head_rise > -0.025) or (growth > 1.48 and head_rise > 0.035))) or (growth > 1.75 and head_rise > 0.08)
                if cat_zoom_hit:
                    errs.append(f"[04d-CAT-ZOOM] MUOP_CAM inflated/approached camera mid-clip at t={t_s:.1f}s (growth={growth:.2f}x, rise={head_rise:.3f})")
        muop_elevated = (
            set_id == "SET_SPA"
            or sg_mode == "PET_TABLE_EDGE_PUSH"
            or any(
                c.get("id") == "char_muop_cam" and isinstance(c.get("pos_3d"), list) and len(c["pos_3d"]) >= 2 and float(c["pos_3d"][1]) > 0.20
                for c in shot.get("characters_left_to_right", [])
            )
        )
        if mb and db and not muop_elevated and _shot_expects_bipedal_dog(shot) and ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT") and "MUOP_CAM" in present_codes and "CAU_VANG" in present_codes:
            if 0.09 * fh <= mb[3] <= 0.68 * fh and 0.09 * fh <= db[3] <= 0.68 * fh and (db[3] / max(1.0, float(db[2]))) >= 0.85:
                if db[1] > mb[1] + int(0.03 * fh) and db[3] < mb[3] * 0.92:
                    scale_inv_msgs.append(f"[04d-SCALE] Video t={t_s:.1f}s CAU_VANG lower & shorter than MUOP_CAM ({db[3]/fh:.1%} < {mb[3]/fh:.1%})")

    if len(cat_stretch_msgs) >= 2:
        errs.extend(cat_stretch_msgs)
    elif len(cat_stretch_msgs) == 1:
        warns.extend(cat_stretch_msgs)
    if len(scale_inv_msgs) >= 2:
        errs.extend(scale_inv_msgs)
    elif len(scale_inv_msgs) == 1:
        warns.extend(scale_inv_msgs)

    return {"shot_id": sid, "pass": len(errs) == 0, "errors": errs, "warnings": warns, "metrics": metrics}


def _infer_expected_objects(shot: Dict[str, Any]) -> Dict[str, int]:
    """Infers expected physical objects/characters per shot for zero-shot OWLv2 counting."""
    prompt_txt = " ".join(
        str(shot.get(k) or "") for k in ("nano_banana_start_prompt", "veo_prompt", "raw_action_detail")
    ).lower()
    props = [str(p).lower() for p in shot.get("active_prop_ids", [])]
    is_broken_vase = any(k in prompt_txt for k in ("shatter", "broken", "shards", "smashed", "falling", "tipping", "mid-air", "crashes"))
    has_vase = (not is_broken_vase) and (
        ("prop_binh_gom" in props)
        or ("celadon" in prompt_txt and "vase" in prompt_txt)
        or ("ceramic vase" in prompt_txt)
        or ("binh gom" in prompt_txt)
    )
    expected: Dict[str, int] = {}
    if has_vase:
        expected["vase"] = 1
    chars = shot.get("characters_left_to_right", [])
    cats = sum(1 for c in chars if c.get("id") in ("char_muop_cam", "char_xam_dai_ca"))
    dogs = sum(1 for c in chars if c.get("id") == "char_cau_vang")
    people = sum(1 for c in chars if c.get("id") in ("char_ba_noi", "char_me_vuong", "char_bo_coi"))
    if cats > 0:
        expected["cat"] = cats
    if dogs > 0:
        expected["dog"] = dogs
    if people > 0:
        expected["person"] = people
    return expected


def export_video_audit_strips(
    shots: List[Dict[str, Any]],
    reports_by_sid: Dict[str, Dict[str, Any]],
    ep_dir: Path,
    video_dir: Path,
) -> Dict[str, Any]:
    """Renders compact 4-clip x 4-frame visual audit sheets into dist/video_audit_*.png."""
    dist_dir = ep_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    panel_w, panel_h, header_h, pad = 270, 480, 42, 8
    cols = 4  # 4 frames per clip: 0%, 33%, 66%, 96%

    rendered_rows: List[Tuple[str, np.ndarray, bool]] = []
    for sh in shots:
        sid = sh["shot_id"]
        rep = reports_by_sid.get(sid)
        if not rep or rep.get("skipped"):
            continue
        mp4 = video_dir / f"{sid}_raw.mp4"
        if not mp4.exists():
            continue
        cap = cv2.VideoCapture(str(mp4))
        if not cap.isOpened():
            continue
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
        tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or int(fps * 4))
        dur = tot / max(1.0, fps)
        panels: List[np.ndarray] = []
        for fr in (0.0, 0.33, 0.66, 0.96):
            t_sec = min(max(0.0, dur - 0.15), dur * fr)
            cap.set(cv2.CAP_PROP_POS_MSEC, t_sec * 1000.0)
            ok, frm = cap.read()
            if ok and frm is not None:
                panels.append(cv2.resize(frm, (panel_w, panel_h), interpolation=cv2.INTER_AREA))
            else:
                panels.append(np.zeros((panel_h, panel_w, 3), dtype=np.uint8))
        cap.release()

        row_w = cols * panel_w + (cols + 1) * pad
        row_img = np.full((header_h + panel_h + pad, row_w, 3), 24, dtype=np.uint8)
        for ci, p in enumerate(panels):
            x0 = pad + ci * (panel_w + pad)
            row_img[header_h : header_h + panel_h, x0 : x0 + panel_w] = p

        m = rep.get("metrics", {})
        status = "FAIL" if not rep.get("pass") else ("WARN" if rep.get("warnings") else "PASS")
        color = (60, 60, 240) if status == "FAIL" else ((0, 200, 255) if status == "WARN" else (80, 220, 120))
        dino_s = f"{m['dino_min_cos_vs_f0']:.2f}" if "dino_min_cos_vs_f0" in m else "-"
        vase_c = (m.get("owl_max_counts") or {}).get("vase", "-")
        f0_s = f"{m['f0_mae']:.1f}" if "f0_mae" in m else "-"
        hdr = f"{sid} | {status} | F0_MAE={f0_s} | DINO={dino_s} | vase_max={vase_c}"
        cv2.putText(row_img, hdr[:82], (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA)
        is_flagged = (not rep.get("pass")) or bool(rep.get("warnings"))
        rendered_rows.append((sid, row_img, is_flagged))

    pages: List[str] = []
    for p_idx in range(0, len(rendered_rows), 4):
        chunk = rendered_rows[p_idx : p_idx + 4]
        sheet = np.vstack([r[1] for r in chunk])
        out_p = dist_dir / f"video_audit_all_p{(p_idx // 4) + 1:02d}.png"
        cv2.imwrite(str(out_p), sheet)
        pages.append(str(out_p.name))

    flagged_rows = [r[1] for r in rendered_rows if r[2]]
    flagged_file = None
    if flagged_rows:
        out_f = dist_dir / "video_audit_flagged.png"
        cv2.imwrite(str(out_f), np.vstack(flagged_rows[:8]))
        flagged_file = str(out_f.name)

    return {"strip_pages": pages, "flagged_strip": flagged_file, "total_clips": len(rendered_rows)}


def run_vision_physics_subcheck(
    sb: Dict[str, Any],
    ep_dir: Path,
    video_dir: Path,
    reports: List[Dict[str, Any]],
    cfg: Dict[str, Any],
) -> Dict[str, Any]:
    """Invokes Dual-GPU DINOv2 + OWLv2 helper in .venv-voice on 5 sampled frames per clip."""
    vphys = cfg.get("vision_physics_qc", {})
    venv_rel = str(vphys.get("venv_python", ".venv-voice/Scripts/python.exe"))
    venv_py = Path(venv_rel) if Path(venv_rel).is_absolute() else (Path(__file__).resolve().parent.parent / venv_rel)
    helper_py = Path(__file__).resolve().parent / "local_vision_physics_qc.py"
    if not venv_py.exists() or not helper_py.exists():
        return {"status": "skipped_missing_venv_or_helper"}

    cache_rel = str(vphys.get("qc_cache_dir", ".tools/qc_models"))
    cache_dir = (Path(cache_rel) if Path(cache_rel).is_absolute() else (Path(__file__).resolve().parent.parent / cache_rel)) / "hf_cache"
    fracs = vphys.get("sample_fracs") or [0.0, 0.25, 0.5, 0.75, 0.96]
    shot_map = {s["shot_id"]: s for s in sb.get("shots", [])}
    rep_map = {r["shot_id"]: r for r in reports}

    with tempfile.TemporaryDirectory(prefix="vphys_qc_") as tmp:
        tmp_dir = Path(tmp)
        clips_payload: List[Dict[str, Any]] = []
        for rep in reports:
            sid = rep["shot_id"]
            if rep.get("skipped"):
                continue
            mp4 = video_dir / f"{sid}_raw.mp4"
            if not mp4.exists() or mp4.stat().st_size < 400_000:
                continue
            cap = cv2.VideoCapture(str(mp4))
            if not cap.isOpened():
                continue
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
            tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or int(fps * 4))
            dur = tot / max(1.0, fps)
            frame_paths: List[str] = []
            for fi, fr in enumerate(fracs):
                t_sec = min(max(0.0, dur - 0.15), dur * float(fr))
                cap.set(cv2.CAP_PROP_POS_MSEC, t_sec * 1000.0)
                ok, frm = cap.read()
                if ok and frm is not None:
                    fp = tmp_dir / f"{sid}_f{fi}.jpg"
                    cv2.imwrite(str(fp), frm, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
                    frame_paths.append(str(fp))
            cap.release()
            if len(frame_paths) >= 2:
                clips_payload.append({
                    "shot_id": sid,
                    "frame_paths": frame_paths,
                    "expected_counts": _infer_expected_objects(shot_map[sid]),
                    "check_bipedal_dog": _shot_expects_bipedal_dog(shot_map[sid]),
                })

        if not clips_payload:
            return {"status": "no_clips"}

        in_json = tmp_dir / "vphys_in.json"
        out_json = tmp_dir / "vphys_out.json"
        in_json.write_text(json.dumps({"clips": clips_payload}, indent=2), encoding="utf-8")
        cmd = [
            str(venv_py),
            str(helper_py),
            "--input-json", str(in_json),
            "--output-json", str(out_json),
            "--cache-dir", str(cache_dir),
            "--dinov2-model", str(vphys.get("dinov2_model_id", "facebook/dinov2-small")),
            "--owlv2-model", str(vphys.get("owlv2_model_id", "google/owlv2-base-patch16-ensemble")),
            "--owl-threshold", str(vphys.get("owlv2_score_threshold", 0.26)),
            "--max-vram-mb", str(vphys.get("max_vram_mb", 3800)),
        ]
        if not bool(vphys.get("enable_dinov2_clay_drift", True)):
            cmd.append("--no-dinov2")
        if not bool(vphys.get("enable_owlv2_object_count", True)):
            cmd.append("--no-owlv2")
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.stdout:
            print(proc.stdout.strip())
        if proc.returncode != 0 or not out_json.exists():
            return {"status": f"error_rc_{proc.returncode}", "stderr": (proc.stderr or "")[-400:]}

        phys = json.loads(out_json.read_text(encoding="utf-8"))
        dino_fail = float(vphys.get("dinov2_fail_cosine", 0.68))
        dino_warn = float(vphys.get("dinov2_warn_cosine", 0.76))
        for sid, pdata in (phys.get("clips") or {}).items():
            rep = rep_map.get(sid)
            if not rep:
                continue
            met = rep.setdefault("metrics", {})
            errs = rep.setdefault("errors", [])
            warns = rep.setdefault("warnings", [])
            for k in (
                "dino_cos_vs_f0", "dino_min_cos_vs_f0", "dino_min_adj_cos",
                "expected_counts", "owl_frame_counts", "owl_max_counts",
                "owl_frames_exceeding", "owl_top_scores", "owl_anomalies",
            ):
                if k in pdata:
                    met[k] = pdata[k]
            ct = (shot_map[sid].get("camera_shot_type") or "").upper()
            cam_mot = (shot_map[sid].get("camera_3d", {}).get("camera_motion") or "locked_static_wes_anderson").lower()
            is_static = cam_mot == "locked_static_wes_anderson"
            eff_dino_fail = max(dino_fail, float(vphys.get("dinov2_static_fail_cosine", 0.88))) if (is_static and ct not in ("MACRO_INSERT",)) else dino_fail
            eff_dino_warn = max(dino_warn, 0.92) if is_static else dino_warn
            d_min = pdata.get("dino_min_cos_vs_f0")
            if d_min is not None:
                if float(d_min) < eff_dino_fail and ct not in ("MACRO_INSERT",):
                    errs.append(f"[04d-CLAY-DRIFT] DINOv2 mid-clip teleport/clone/clay drift (min_cos={d_min:.3f} < {eff_dino_fail:.2f})")
                elif float(d_min) < eff_dino_warn:
                    warns.append(f"[04d-CLAY-WARN] DINOv2 mild scene/pose shift (min_cos={d_min:.3f} < {eff_dino_warn:.2f})")
            exp_v = (pdata.get("expected_counts") or {}).get("vase", 0)
            exc_v = (pdata.get("owl_frames_exceeding") or {}).get("vase", 0)
            if exp_v == 1 and exc_v >= 2:
                vmax = (pdata.get("owl_max_counts") or {}).get("vase", 0)
                errs.append(f"[04d-OBJ-DUPLICATE] OWLv2 detected duplicated vase (expected=1, max_seen={vmax} across {exc_v} frames)")
            if _shot_expects_bipedal_dog(shot_map[sid]) and pdata.get("owl_dog_min_ar") is not None:
                dog_ar = float(pdata["owl_dog_min_ar"])
                met["owl_dog_ar"] = dog_ar
                dog_min_ar = float(vphys.get("bipedal_dog_min_ar", 1.44))
                if dog_ar < dog_min_ar:
                    errs.append(f"[04d-QUADRUPED-DOG] Video CAU_VANG appears four-legged/crouched (OWLv2 box h/w={dog_ar:.2f} < {dog_min_ar:.2f})")
            rep["pass"] = len(errs) == 0

        phys.pop("clips", None)
        return phys


def run_video_perceptual_qc(
    sb: Dict[str, Any],
    ep_dir: Path,
    video_subdir: str,
    allow_watermark: bool,
    workers: int = 6,
    cfg: Optional[Dict[str, Any]] = None,
    with_vision_physics: bool = False,
) -> Tuple[List[Dict[str, Any]], List[str], Dict[str, Any]]:
    cfg = cfg or load_studio_config()
    vphys_cfg = cfg.get("vision_physics_qc", {})
    enforce_360p = bool(cfg.get("omni_credit_optimizer", {}).get("enforce_360p_generation", False))
    f0_mae_max = float(vphys_cfg.get("f0_mae_max_360p_upscaled", 22.0)) if enforce_360p else float(vphys_cfg.get("f0_mae_max_native", 9.5))

    video_dir = ep_dir / video_subdir
    shots = sb.get("shots", [])
    tasks = [(s, ep_dir, video_dir, allow_watermark, f0_mae_max, vphys_cfg) for s in shots]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        reports = list(pool.map(_audit_one_video, tasks))
    day_v_sats = [
        (r["shot_id"], float(r["metrics"]["video_wood_val"]))
        for r in reports
        if r.get("metrics", {}).get("_is_daytime_color_checked") and "video_wood_val" in r.get("metrics", {})
    ]
    for r in reports:
        r.get("metrics", {}).pop("_is_daytime_color_checked", None)
    apply_daytime_spread_guard(reports, day_v_sats, metric_prefix="video_")
    apply_cross_shot_matrix_guards(reports, shots, metric_prefix="video_")

    extra_meta: Dict[str, Any] = {"f0_mae_max_used": f0_mae_max}
    if with_vision_physics and bool(vphys_cfg.get("enabled", True)):
        extra_meta["vision_physics"] = run_vision_physics_subcheck(sb, ep_dir, video_dir, reports, cfg)
    if (with_vision_physics or bool(vphys_cfg.get("export_visual_audit_strips", True))) and any(not r.get("skipped") for r in reports):
        rep_map = {r["shot_id"]: r for r in reports}
        extra_meta["visual_strips"] = export_video_audit_strips(shots, rep_map, ep_dir, video_dir)

    # Skill 03i: Audit any rendered Cross-Shot BRIDGE AI clips (`<sid>_bridge_raw.mp4`) without breaking legacy episodes
    bridge_reports: List[Dict[str, Any]] = []
    for idx_b, sh_b in enumerate(shots):
        sid_b = sh_b["shot_id"]
        bt = sh_b.get("bridge_transition") or {}
        b_mp4 = video_dir / f"{sid_b}_bridge_raw.mp4"
        if not b_mp4.exists():
            if bt.get("enabled") and bt.get("require_rendered"):
                bridge_reports.append(
                    {
                        "shot_id": f"{sid_b}_bridge",
                        "pass": False,
                        "errors": [f"[04d-MISSING-BRIDGE] Missing required bridge clip {b_mp4.name}"],
                        "warnings": [],
                        "metrics": {},
                    }
                )
            continue
        b_errs: List[str] = []
        b_warns: List[str] = []
        b_metrics: Dict[str, Any] = {}
        cap_b = cv2.VideoCapture(str(b_mp4))
        if not cap_b.isOpened():
            b_errs.append(f"[04d-BRIDGE-UNREADABLE] Could not open {b_mp4.name}")
        else:
            bw = int(cap_b.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            bh = int(cap_b.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
            btot = int(cap_b.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            b_metrics["resolution"] = f"{bw}x{bh}"
            if video_subdir == "renders" and bw > 0 and bw < 720:
                b_errs.append(f"[04d-LOW-RES] Bridge {b_mp4.name} width={bw}px < 720px")
            ok0, f0_b = cap_b.read()
            prev_sid_b = str(bt.get("from_shot_id") or (shots[idx_b - 1]["shot_id"] if idx_b > 0 else ""))
            if ok0 and f0_b is not None:
                if not allow_watermark:
                    has_wm_b, peak_b, bpx_b = detect_sparkle_watermark(f0_b)
                    b_metrics["has_sparkle_logo"] = has_wm_b
                    if has_wm_b:
                        b_errs.append(f"[04d-WATERMARK] Bridge {b_mp4.name} has Google sparkle logo (peak={peak_b:.1f}, px={bpx_b})")
                start_kf_b = ep_dir / "renders" / f"{prev_sid_b}_start.png"
                if prev_sid_b and start_kf_b.exists():
                    skf = cv2.imread(str(start_kf_b))
                    if skf is not None:
                        f0_mae_b = float(
                            np.mean(
                                np.abs(
                                    cv2.resize(f0_b, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                                    - cv2.resize(skf, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                                )
                            )
                        )
                        b_metrics["f0_mae"] = round(f0_mae_b, 2)
                        if f0_mae_b > 22.0:
                            b_errs.append(f"[04d-BRIDGE-F0-MISMATCH] Bridge start diverges from {start_kf_b.name} (F0_MAE={f0_mae_b:.1f} > 22.0)")
            if btot > 2:
                cap_b.set(cv2.CAP_PROP_POS_FRAMES, max(0, btot - 2))
                ok_e, fe_b = cap_b.read()
                end_kf_b = ep_dir / "renders" / f"{sid_b}_start.png"
                if ok_e and fe_b is not None and end_kf_b.exists():
                    ekf = cv2.imread(str(end_kf_b))
                    if ekf is not None:
                        fe_mae_b = float(
                            np.mean(
                                np.abs(
                                    cv2.resize(fe_b, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                                    - cv2.resize(ekf, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
                                )
                            )
                        )
                        b_metrics["f_end_mae"] = round(fe_mae_b, 2)
                        if fe_mae_b > 28.0:
                            b_errs.append(f"[04d-BRIDGE-END-MISMATCH] Bridge end diverges from {end_kf_b.name} (F_END_MAE={fe_mae_b:.1f} > 28.0)")
            cap_b.release()
        bridge_reports.append(
            {
                "shot_id": f"{sid_b}_bridge",
                "pass": len(b_errs) == 0,
                "errors": b_errs,
                "warnings": b_warns,
                "metrics": b_metrics,
            }
        )
    if bridge_reports:
        reports.extend(bridge_reports)
        extra_meta["bridge_videos_audited"] = len(bridge_reports)

    failed_ids = [r["shot_id"] for r in reports if not r["pass"]]
    return reports, failed_ids, extra_meta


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
    cfg: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Checks vocal MFCC cosine timbre, F0 stability, FFmpeg silence, BS-RoFormer SNR, and PhoWhisper ASR Gate."""
    cfg = cfg or load_studio_config()
    vtl_cfg = cfg.get("audio_standards", {}).get("voice_timbre_lock", {})
    vphys_cfg = cfg.get("vision_physics_qc", {})
    asr_min_ov = float(vtl_cfg.get("asr_min_word_overlap", 0.72))
    asr_max_ratio = float(vtl_cfg.get("asr_max_len_ratio", 1.55))
    min_snr_db = float(vtl_cfg.get("min_vocal_snr_db", 2.0))
    sil_noise_db = float(vphys_cfg.get("silence_noise_db", -38.0))
    max_sil_ratio = float(vphys_cfg.get("max_silence_ratio_spoken", 0.78))

    sdir = get_series_dir(series_slug)
    voices_dir = sdir / "assets" / "audio_bank" / "voices"
    ffmpeg_bin = get_ffmpeg_bin()

    timbre_by_sid: Dict[str, Dict[str, Any]] = {}
    timbre_rep_path = ep_dir / ".harness" / "voice_timbre_lock_report.json"
    if timbre_rep_path.exists():
        try:
            t_rep = json.loads(timbre_rep_path.read_text(encoding="utf-8"))
            timbre_by_sid = {it["shot_id"]: it for it in t_rep.get("items", []) if "shot_id" in it}
        except Exception:
            timbre_by_sid = {}

    ref_sigs: Dict[str, Tuple[np.ndarray, float]] = {}
    if voices_dir.exists():
        for vf in voices_dir.glob("VOICE_*.mp3"):
            sig = _extract_vocal_signature(vf, ffmpeg_bin)
            if sig is not None:
                ref_sigs[vf.stem.replace("VOICE_", "").upper()] = sig

    by_speaker: Dict[str, List[Tuple[str, np.ndarray, float, Path]]] = {}
    missing_reports: List[Dict[str, Any]] = []
    for shot in sb.get("shots", []):
        sid = shot["shot_id"]
        sp_chars = [c for c in shot.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"]
        if not sp_chars:
            continue
        code = sp_chars[0]["id"].replace("char_", "").upper()
        if prefer_draft:
            draft_mp4 = ep_dir / "renders_draft" / f"{sid}_raw.mp4"
            tts_mp3 = ep_dir / "audio_tts" / f"{sid}_vocal.mp3"
            if not draft_mp4.exists():
                src = draft_mp4
            elif tts_mp3.exists() and tts_mp3.stat().st_mtime >= draft_mp4.stat().st_mtime:
                src = tts_mp3
            else:
                src = draft_mp4
        else:
            raw_mp4 = ep_dir / "renders" / f"{sid}_raw.mp4"
            tts_mp3 = ep_dir / "audio_tts" / f"{sid}_vocal.mp3"
            if tts_mp3.exists() and (not raw_mp4.exists() or tts_mp3.stat().st_mtime >= raw_mp4.stat().st_mtime - 2.0):
                src = tts_mp3
            else:
                src = raw_mp4
        if not src.exists():
            missing_reports.append(
                {
                    "shot_id": sid,
                    "speaker": code,
                    "pass": False,
                    "errors": [f"[04d-VOICE-MISSING] Missing audio/video source for speaking shot {sid}"],
                    "warnings": [],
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
                    "warnings": [],
                    "metrics": {"source": src.name},
                }
            )
            continue
        by_speaker.setdefault(code, []).append((sid, sig[0], sig[1], src))

    reports: List[Dict[str, Any]] = list(missing_reports)
    for code, items in by_speaker.items():
        ref_tuple = ref_sigs.get(code)
        for sid, vec, f0, src_path in items:
            is_rvc_src = src_path.suffix.lower() == ".mp3"
            dom_items = [x for x in items if (x[3].suffix.lower() == ".mp3") == is_rvc_src]
            med_vec = np.median(np.stack([x[1] for x in dom_items]), axis=0)
            f0_vals = [x[2] for x in dom_items if x[2] > 0]
            med_f0 = float(np.median(f0_vals)) if f0_vals else 0.0
            errs: List[str] = []
            warns: List[str] = []
            metrics: Dict[str, Any] = {"speaker": code, "source": src_path.name, "f0_hz": round(f0, 1)}
            if ref_tuple is not None:
                ref_vec, _ = ref_tuple
                cos_ref = float(np.dot(ref_vec, vec) / (np.linalg.norm(ref_vec) * np.linalg.norm(vec) + 1e-9))
                metrics["cos_ref"] = round(cos_ref, 3)
                if cos_ref < -0.05:
                    errs.append(
                        f"[04d-VOICE-DRIFT] {code} vocal timbre inverted from @VOICE_{code} reference (cos_ref={cos_ref:+.3f} < -0.05)"
                    )
            if len(dom_items) >= 2:
                cos_ep = float(np.dot(med_vec, vec) / (np.linalg.norm(med_vec) * np.linalg.norm(vec) + 1e-9))
                metrics["cos_ep_med"] = round(cos_ep, 3)
                ep_med_floor = 0.75 if (src_path.name.endswith("_raw.mp4") and metrics.get("cos_ref", 0.0) >= 0.75) else 0.80
                if cos_ep < ep_med_floor:
                    errs.append(
                        f"[04d-VOICE-DRIFT] {code} speaker timbre drifted from episode median (cos_ep_med={cos_ep:.3f} < {ep_med_floor:.2f})"
                    )
                if f0 > 0.0 and med_f0 > 0.0:
                    ratio = f0 / med_f0
                    metrics["f0_ratio"] = round(ratio, 2)
                    max_f0_ratio = 1.34 if not errs else 1.25
                    if ratio > max_f0_ratio or ratio < 0.74:
                        errs.append(
                            f"[04d-VOICE-DRIFT] {code} pitch octave jump / shouting break (f0={f0:.1f}Hz vs med={med_f0:.1f}Hz, ratio={ratio:.2f}x)"
                        )

            sil_info = _probe_ffmpeg_silence(src_path, ffmpeg_bin, noise_db=sil_noise_db, min_dur=0.35)
            metrics["silence_ratio"] = sil_info["silence_ratio"]
            metrics["active_speech_sec"] = sil_info["active_speech_sec"]
            if sil_info["duration_sec"] > 0.4 and (sil_info["silence_ratio"] > max_sil_ratio or sil_info["active_speech_sec"] < 0.35):
                errs.append(
                    f"[04d-VOICE-DEAD-SILENCE] {src_path.name} mostly silent (sil_ratio={sil_info['silence_ratio']:.2f}, active={sil_info['active_speech_sec']:.2f}s)"
                )

            t_item = timbre_by_sid.get(sid) or {}
            if t_item.get("vocal_snr_db") is not None:
                snr_db = float(t_item["vocal_snr_db"])
                metrics["vocal_snr_db"] = snr_db
                if snr_db < min_snr_db:
                    warns.append(f"[04d-VOICE-BGM-BLEED] Low BS-RoFormer vocal/BGM SNR ({snr_db:.2f} dB < {min_snr_db:.1f} dB)")
            asr_info = t_item.get("asr")
            if isinstance(asr_info, dict):
                metrics["asr_engine"] = asr_info.get("asr_engine")
                metrics["asr_text"] = asr_info.get("asr_text")
                ov = asr_info.get("word_overlap")
                lr = asr_info.get("len_ratio")
                exp_w = int(asr_info.get("expected_words", 0) or 0)
                got_w = int(asr_info.get("asr_words", 0) or 0)
                metrics["word_overlap"] = ov
                if lr is not None:
                    metrics["len_ratio"] = lr
                if ov is not None:
                    eff_min = 0.55 if exp_w <= 4 else asr_min_ov
                    if float(ov) < 0.45 and exp_w >= 3:
                        errs.append(f"[04d-VOICE-ASR-MISMATCH] Speech diverges severely from script (overlap={ov:.2f} < 0.45, got='{asr_info.get('asr_text', '')[:50]}')")
                    elif float(ov) < eff_min:
                        warns.append(f"[04d-VOICE-ASR-WARN] Word overlap below target (overlap={ov:.2f} < {eff_min:.2f}, got='{asr_info.get('asr_text', '')[:50]}')")
                if lr is not None and float(lr) > asr_max_ratio and got_w >= exp_w + 4:
                    errs.append(f"[04d-VOICE-ASR-REPEAT] Tail repeat / hallucinated extra speech (len_ratio={lr:.2f} > {asr_max_ratio:.2f})")

            reports.append({"shot_id": sid, "speaker": code, "pass": len(errs) == 0, "errors": errs, "warnings": warns, "metrics": metrics})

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
        ffmpeg_bin = get_ffmpeg_bin()
        ebur = _probe_ffmpeg_loudness_true_peak(mp4, ffmpeg_bin)

        info: Dict[str, Any] = {
            "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
            "resolution": f"{w}x{h}",
            "duration_sec": round(dur, 2),
            "yuv420p_clean": has_yuv420p,
            "bt709": has_bt709,
            "laplacian_sharpness_mean": round(mean_sharp, 1),
            "integrated_lufs": ebur.get("integrated_lufs"),
            "true_peak_dbtp": ebur.get("true_peak_dbtp"),
            "stream_info": stream_line,
        }

        if not has_yuv420p or not has_bt709:
            results["pass"] = False
            results["errors"].append(f"[GATE4-COLORSPACE] {fname} must be yuv420p + bt709 (got: {stream_line})")
        if mean_sharp < 60.0:
            results["pass"] = False
            results["errors"].append(f"[GATE4-BLUR] {fname} failed sharpness check (Laplacian var={mean_sharp:.1f} < 60.0)!")
        if ebur.get("true_peak_dbtp") is not None and float(ebur["true_peak_dbtp"]) > -0.8:
            results["pass"] = False
            results["errors"].append(f"[GATE4-TRUEPEAK] {fname} True Peak too hot ({ebur['true_peak_dbtp']} dBTP > -0.8 dBTP)")
        if ebur.get("integrated_lufs") is not None and abs(float(ebur["integrated_lufs"]) - (-14.0)) > 2.0:
            results["pass"] = False
            results["errors"].append(f"[GATE4-LOUDNESS] {fname} loudness out of YouTube -14 LUFS band ({ebur['integrated_lufs']} LUFS)")

        # 3. Raw Google Omni RGB color delta check on first non-trimmed spoken raw clip vs 9:16 master
        if not is_16x9:
            frz_master = _probe_ffmpeg_freeze(mp4, ffmpeg_bin, min_dur=2.8)
            info["freeze_segments_ge_2_8s"] = frz_master
            if frz_master and max(frz_master) >= 4.5:
                results["pass"] = False
                results["errors"].append(f"[GATE4-FREEZE] {fname} frozen segment >= 4.5s ({frz_master})")
            sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
            offset_sec = 0.0
            first_shot = None
            for s in sb.get("shots", []):
                arts_s = s.get("artifacts", {}) or {}
                br_raw = float(arts_s.get("bridge_duration_sec") or 0.0) if arts_s.get("bridge_before_mp4") else 0.0
                br_sec = (max(12, int(round(br_raw * 30))) / 30.0) if br_raw > 0.2 else 0.0
                if (renders_dir / f"{s['shot_id']}_raw.mp4").exists():
                    offset_sec += br_sec
                    first_shot = s
                    break
                act_s = arts_s.get("actual_duration_sec")
                base_d = min(float(s["duration_sec"]), float(act_s)) if act_s else float(s["duration_sec"])
                eff_raw = max(1.2, base_d - float(arts_s.get("trim_end_sec", 0.0)))
                dur_s = max(18, int(round(eff_raw * 30))) / 30.0
                offset_sec += br_sec + dur_s
            if first_shot:
                raw_clip = renders_dir / f"{first_shot['shot_id']}_raw.mp4"
                arts = first_shot.get("artifacts", {}) or {}
                trim_start_ms = float(arts.get("trim_start_sec", 0.0) or 0.0) * 1000.0
                actual_dur_ms = float(arts.get("actual_duration_sec", 4.0) or 4.0) * 1000.0
                sample_ms = min(2000.0, max(500.0, actual_dur_ms - 500.0))
                c_raw = cv2.VideoCapture(str(raw_clip))
                c_m9 = cv2.VideoCapture(str(mp4))
                c_raw.set(cv2.CAP_PROP_POS_MSEC, sample_ms + trim_start_ms)
                c_m9.set(cv2.CAP_PROP_POS_MSEC, offset_sec * 1000.0 + sample_ms)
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
        choices=["keyframe", "video-draft", "video-final", "video-physics", "approve-draft", "vocal", "master", "all"],
        required=True,
    )
    parser.add_argument("--allow-watermark", action="store_true", help="Override watermark failure (implied in video-draft & approve-draft)")
    parser.add_argument("--forbid-watermark", action="store_true", help="Enforce 0 watermark (implied in video-final & all)")
    parser.add_argument("--with-vision-physics", action="store_true", help="Also run DINOv2 + OWLv2 during video-draft/video-final")
    parser.add_argument("--skip-vision-physics", action="store_true", help="Skip DINOv2 + OWLv2 during video-physics/all")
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

    if args.mode in ("video-draft", "approve-draft", "video-final", "video-physics", "all"):
        is_draft = args.mode in ("video-draft", "approve-draft")
        v_subdir = "renders_draft" if is_draft else "renders"
        allow_wm = (is_draft or args.allow_watermark) and not args.forbid_watermark
        run_phys = (args.mode in ("video-physics", "all") or args.with_vision_physics) and not args.skip_vision_physics
        v_rep, v_fail, v_meta = run_video_perceptual_qc(
            sb,
            ep_dir,
            v_subdir,
            allow_wm,
            workers=workers,
            cfg=cfg,
            with_vision_physics=run_phys,
        )
        wm_cnt = sum(1 for r in v_rep if r.get("metrics", {}).get("has_sparkle_logo"))
        v_warns = [r for r in v_rep if r.get("warnings")]
        report["video_qc"] = {
            "dir": v_subdir,
            "allow_watermark": allow_wm,
            "sparkle_logos_seen": wm_cnt,
            "passed": len(v_rep) - len(v_fail),
            "total": len(v_rep),
            "failed_shots": v_fail,
            "shots": v_rep,
            **v_meta,
        }
        all_failed_shots.extend(v_fail)
        if v_fail:
            any_fail = True
            console.print(f"[bold red]✘ [04d VIDEO QC FAILED] ({len(v_fail)}/{len(v_rep)} in {v_subdir}/): {v_fail}[/bold red]")
            for r in v_rep:
                if not r["pass"]:
                    console.print(f"  - {r['shot_id']}: {'; '.join(r['errors'])}")
            if not is_draft:
                (ep_dir / ".harness" / "VIDEO_QC_PASS.flag").unlink(missing_ok=True)
        else:
            wm_note = f" | Pro-Draft ✦ watermarks={wm_cnt} (ignored in draft)" if is_draft else f" | Clean ✦ Logos=0/{len(v_rep)}"
            console.print(f"[bold green]✔ [04d VIDEO QC PASS] ({len(v_rep)}/{len(v_rep)} in {v_subdir}/){wm_note}[/bold green]")
            if not is_draft:
                vflag_p = ep_dir / ".harness" / "VIDEO_QC_PASS.flag"
                vflag_p.parent.mkdir(parents=True, exist_ok=True)
                vflag_p.write_text(
                    json.dumps(
                        {
                            "passed_at": datetime.now(timezone.utc).isoformat(),
                            "episode_id": args.episode,
                            "shot_count": len(sb.get("shots", [])),
                            "mode": args.mode,
                            "allow_watermark": allow_wm,
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
        if v_warns:
            for r in v_warns:
                console.print(f"[yellow]  ⚠ {r['shot_id']}: {'; '.join(r['warnings'])}[/yellow]")

    if args.mode in ("vocal", "video-draft", "approve-draft", "video-final", "all"):
        is_draft_vocal = args.mode in ("video-draft", "approve-draft")
        voc_rep, voc_fail = run_vocal_consistency_qc(sb, series_slug, ep_dir, prefer_draft=is_draft_vocal, cfg=cfg)
        voc_warns = [r for r in voc_rep if r.get("warnings")]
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
            console.print(f"[bold green]✔ [04d VOCAL QC PASS] ({len(voc_rep)}/{len(voc_rep)}) — uniform @VOICE_* timbre, ASR gate & silence verified![/bold green]")
        if voc_warns:
            for r in voc_warns:
                console.print(f"[yellow]  ⚠ {r['shot_id']}: {'; '.join(r['warnings'])}[/yellow]")

    if args.mode in ("master", "all"):
        m_rep = check_master_deliverables(ep_dir)
        report["master_qc"] = m_rep
        if not m_rep["pass"]:
            any_fail = True
            console.print(f"[bold red]✘ [GATE 4 MASTER QC FAILED]:[/bold red]")
            for e in m_rep["errors"]:
                console.print(f"  - {e}")
        else:
            console.print("[bold green]✔ [GATE 4 MASTER QC PASS] Both 9x16 & 16x9 pass sharpness, bt709, True-Peak/LUFS & Raw Omni RGB![/bold green]")
            for k, v in m_rep["masters"].items():
                console.print(
                    f"  • {k}: {v['resolution']} | {v['size_mb']}MB | sharp={v['laplacian_sharpness_mean']} | bt709={v['bt709']} | LUFS={v.get('integrated_lufs')} | TP={v.get('true_peak_dbtp')} dBTP | delta={v.get('raw_omni_rgb_delta', 'N/A')}"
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
        tier_flag = " --account-tier pro-draft" if args.mode in ("video-draft", "approve-draft") else (" --account-tier ultra-only" if args.mode == "keyframe" else "")
        ph_flag = "images" if args.mode == "keyframe" else "videos"
        console.print(f"[yellow]↻ Auto-Reroll Command: node scripts/flow_browser_zero_token.mjs --episode {args.episode} --phase {ph_flag}{tier_flag} --only {csv} --force[/yellow]")
        if args.emit_reroll_list:
            print(f"REROLL_CSV={csv}")

    if any_fail:
        sys.exit(1)


if __name__ == "__main__":
    main()
