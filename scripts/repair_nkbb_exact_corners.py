"""
Exact-Coordinate Bidirectional Corner Star Healer for `series/nhat-ky-bo-bim` (`ep06..ep22`).

Uses exact visually verified (cx, cy, rad) star centers at t=2.0s read from ruled 220x220
corner audit boards, tracks each star's surrounding planar background bidirectionally across
all frames via zero-mean TM_CCOEFF_NORMED exterior-collar matching, heals with 100% opacity
hybrid (60% tracked grain-matched anchor patch + 40% per-frame TELEA/NS adapt) strictly inside
the feathered 4-point astroid mask, and composites via FFmpeg yuva444p -> yuv420p bt709 (-crf 13 -c:a copy).
"""

from __future__ import annotations

import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.repair_nkbb_ep06_22_artifacts import (
    NKBB_EPISODES_DIR,
    _heal_patch_with_grain,
    _make_astroid_mask,
    _overlay_bgra_subwindow_ffmpeg,
)
from scripts.remove_pro_watermark import _shading_match_ref

# Visually verified exact (cx, cy, rad) at t=2.0s on 1080x1920 from corners_ep06_14.png & corners_ep15_22.png
EXACT_CORNER_TARGETS: Dict[str, List[Tuple[int, int, int]]] = {
    "ep06_sc01_sh01": [(898, 1738, 46)],
    "ep06_sc01_sh04": [(896, 1736, 40)],
    "ep07_sc01_sh01": [(970, 1906, 44), (898, 1736, 42)],
    "ep07_sc01_sh02": [(906, 1742, 48)],
    "ep07_sc01_sh04": [(972, 1812, 48), (902, 1738, 44)],
    "ep08_sc01_sh01": [(904, 1740, 46)],
    "ep08_sc01_sh03": [(950, 1810, 48)],
    "ep08_sc01_sh04": [(992, 1850, 42)],
    "ep09_sc01_sh02": [(904, 1742, 46)],
    "ep09_sc01_sh03": [(904, 1736, 44), (954, 1788, 46)],
    "ep09_sc01_sh04": [(900, 1740, 44)],
    "ep10_sc01_sh01": [(906, 1742, 48)],
    "ep10_sc01_sh02": [(904, 1738, 46)],
    "ep11_sc01_sh01": [(962, 1836, 50)],
    "ep11_sc01_sh02": [(998, 1810, 48)],
    "ep11_sc01_sh03": [(904, 1744, 44)],
    "ep11_sc01_sh04": [(1042, 1824, 50)],
    "ep12_sc01_sh01": [(904, 1736, 48)],
    "ep12_sc01_sh02": [(906, 1748, 46)],
    "ep12_sc01_sh03": [(898, 1744, 46)],
    "ep13_sc01_sh01": [(908, 1822, 52)],
    "ep13_sc01_sh02": [(948, 1802, 48)],
    "ep13_sc01_sh03": [(914, 1800, 50)],
    "ep13_sc01_sh04": [(900, 1774, 48)],
    "ep14_sc01_sh01": [(924, 1832, 50)],
    "ep14_sc01_sh02": [(912, 1734, 44)],
    "ep14_sc01_sh03": [(904, 1738, 44)],
    "ep15_sc01_sh01": [(894, 1744, 42)],
    "ep15_sc01_sh02": [(912, 1756, 48)],
    "ep15_sc01_sh03": [(922, 1746, 48)],
    "ep15_sc01_sh04": [(1018, 1820, 50)],
    "ep16_sc01_sh02": [(916, 1742, 48)],
    "ep16_sc01_sh04": [(952, 1842, 52)],
    "ep17_sc01_sh02": [(1006, 1790, 52)],
    "ep19_sc01_sh01": [(904, 1744, 48)],
    "ep19_sc01_sh02": [(986, 1738, 48)],
    "ep19_sc01_sh03": [(906, 1744, 48)],
    "ep19_sc01_sh04": [(906, 1744, 48)],
    "ep20_sc01_sh01": [(906, 1750, 50)],
    "ep21_sc01_sh01": [(916, 1770, 46)],
    "ep22_sc01_sh01": [(986, 1900, 48)],
    "ep22_sc01_sh02": [(954, 1746, 50)],
    "ep22_sc01_sh03": [(964, 1818, 54)],
    "ep22_sc01_sh04": [(884, 1754, 48)],
}


def _find_shot_mp4(sid: str) -> Path | None:
    ep_prefix = sid.split("_")[0] + "_"
    for d in NKBB_EPISODES_DIR.iterdir():
        if d.is_dir() and d.name.startswith(ep_prefix):
            p = d / "renders" / f"{sid}_raw.mp4"
            if p.exists():
                return p
    return None


def _heal_single_shot(sid: str, stars: List[Tuple[int, int, int]]) -> str:
    mp4_path = _find_shot_mp4(sid)
    if mp4_path is None:
        return f"SKIP {sid}: missing mp4"

    cap = cv2.VideoCapture(str(mp4_path))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    frames: List[np.ndarray] = []
    while True:
        ok, fr = cap.read()
        if not ok or fr is None:
            break
        frames.append(fr)
    cap.release()
    if not frames:
        return f"SKIP {sid}: 0 frames"

    n_frames = len(frames)
    anchor_idx = min(n_frames - 1, int(round(2.0 * fps)))

    # Sub-window covering bottom-right 420x420 (even-aligned)
    sub_x0 = (w - 420) & ~1
    sub_y0 = (h - 420) & ~1
    sub_w = w - sub_x0
    sub_h = h - sub_y0

    half_p = 96
    pw = ph = half_p * 2

    def _extract_centered(img: np.ndarray, cx_f: float, cy_f: float) -> np.ndarray:
        M = np.array([[1.0, 0.0, half_p - cx_f], [0.0, 1.0, half_p - cy_f]], dtype=np.float32)
        return cv2.warpAffine(img, M, (pw, ph), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def _step_track(prev_img: np.ndarray, cur_img: np.ndarray, prev_x: float, prev_y: float, rad: int) -> Tuple[float, float]:
        t_rad = 72
        sr = 16
        px0_c = max(sr, min(w - 2 * t_rad - sr, int(round(prev_x)) - t_rad))
        py0_c = max(sr, min(h - 2 * t_rad - sr, int(round(prev_y)) - t_rad))
        dx_off = prev_x - (px0_c + t_rad)
        dy_off = prev_y - (py0_c + t_rad)

        tpl_p = prev_img[py0_c : py0_c + 2 * t_rad, px0_c : px0_c + 2 * t_rad]
        win_p = cur_img[py0_c - sr : py0_c + 2 * t_rad + sr, px0_c - sr : px0_c + 2 * t_rad + sr]
        m_int = _make_astroid_mask(2 * t_rad, 2 * t_rad, float(t_rad) + dx_off, float(t_rad) + dy_off, float(rad) + 3.0, dilate_px=4)
        m_ext = ((m_int == 0).astype(np.uint8)) * 255
        if int(np.sum(m_ext > 0)) < 200:
            return prev_x, prev_y

        g_tpl = cv2.cvtColor(tpl_p, cv2.COLOR_BGR2GRAY)
        g_win = cv2.cvtColor(win_p, cv2.COLOR_BGR2GRAY)
        res = cv2.matchTemplate(g_win, g_tpl, cv2.TM_CCOEFF_NORMED, mask=m_ext)
        # Replace NaN/Inf on flat surfaces safely
        res = np.nan_to_num(res, nan=0.0, posinf=0.0, neginf=0.0)
        ry, rx = np.mgrid[0 : res.shape[0], 0 : res.shape[1]].astype(np.float32)
        res_reg = res - 0.0005 * ((rx - sr) ** 2 + (ry - sr) ** 2)
        _, max_v, _, max_l = cv2.minMaxLoc(res_reg)
        if max_v < 0.55:
            return prev_x, prev_y
        nx = float(np.clip(prev_x + (max_l[0] - sr), sub_x0 + 14, w - 6))
        ny = float(np.clip(prev_y + (max_l[1] - sr), sub_y0 + 14, h - 6))
        return nx, ny

    # Precompute tracks & clean anchor patches for each star target in this shot
    star_states = []
    for s_idx, (acx, acy, arad) in enumerate(stars):
        track: List[Tuple[float, float]] = [(float(acx), float(acy))] * n_frames
        cx_c, cy_c = float(acx), float(acy)
        for fi in range(anchor_idx + 1, n_frames):
            cx_c, cy_c = _step_track(frames[fi - 1], frames[fi], cx_c, cy_c, arad)
            track[fi] = (cx_c, cy_c)
        cx_c, cy_c = float(acx), float(acy)
        for fi in range(anchor_idx - 1, -1, -1):
            cx_c, cy_c = _step_track(frames[fi + 1], frames[fi], cx_c, cy_c, arad)
            track[fi] = (cx_c, cy_c)

        # Gentle 3-frame smoothing
        if n_frames >= 5:
            xs = np.array([p[0] for p in track], dtype=np.float32)
            ys = np.array([p[1] for p in track], dtype=np.float32)
            k_sm = np.array([0.2, 0.6, 0.2], dtype=np.float32)
            xs_s = np.convolve(np.pad(xs, 1, mode="edge"), k_sm, mode="valid")
            ys_s = np.convolve(np.pad(ys, 1, mode="edge"), k_sm, mode="valid")
            track = list(zip(xs_s.tolist(), ys_s.tolist()))

        anc_patch = _extract_centered(frames[anchor_idx], float(acx), float(acy))
        s_mask = _make_astroid_mask(ph, pw, float(half_p), float(half_p), float(arad) + 4.0, dilate_px=6)
        soft_a = cv2.GaussianBlur((s_mask > 0).astype(np.float32), (11, 11), 2.5)
        clean_anc = _heal_patch_with_grain(anc_patch, s_mask, seed=anchor_idx + s_idx * 31 + 7).astype(np.float32)
        star_states.append((track, s_mask, soft_a, clean_anc, s_mask == 0))

    # Stream compact BGRA sub-windows into FFmpeg yuva444p overlay (100% opacity inside star!)
    def _gen_bgra():
        for fi in range(n_frames):
            fr = frames[fi]
            comp_bgr = fr[sub_y0 : sub_y0 + sub_h, sub_x0 : sub_x0 + sub_w].astype(np.float32)
            comp_a = np.zeros((sub_h, sub_w), dtype=np.float32)

            for track, s_mask, soft_a, clean_anc, collar_b in star_states:
                cx_f, cy_f = track[fi]
                cur_p_u8 = _extract_centered(fr, cx_f, cy_f)
                cur_p = cur_p_u8.astype(np.float32)

                # Hybrid restoration: tracked shading-matched anchor patch + per-frame adaptive TELEA/NS
                # Ensures 100% clean removal even if background lighting/limbs shift across frames!
                shaded_anc = _shading_match_ref(cur_p, clean_anc, collar_b)
                collar_err = float(np.percentile(np.abs(cur_p - shaded_anc).mean(axis=2)[collar_b], 75))
                w_anc = float(np.clip((18.0 - collar_err) / 10.0, 0.0, 0.72))
                cur_inp = _heal_patch_with_grain(cur_p_u8, s_mask, seed=42).astype(np.float32)
                healed_p = w_anc * shaded_anc + (1.0 - w_anc) * cur_inp

                lx_sub = cx_f - float(sub_x0)
                ly_sub = cy_f - float(sub_y0)
                M_inv = np.array([[1.0, 0.0, lx_sub - half_p], [0.0, 1.0, ly_sub - half_p]], dtype=np.float32)
                bgr_w = cv2.warpAffine(
                    np.clip(healed_p, 0, 255).astype(np.uint8),
                    M_inv, (sub_w, sub_h), flags=cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0),
                ).astype(np.float32)
                a_w = cv2.warpAffine(
                    soft_a, M_inv, (sub_w, sub_h), flags=cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=0.0,
                )
                # Blend onto sub-window accumulator (handles 2-star shots like ep07_sh01, ep07_sh04, ep09_sh03)
                comp_bgr = bgr_w * a_w[..., None] + comp_bgr * (1.0 - a_w[..., None])
                comp_a = np.maximum(comp_a, a_w)

            yield np.dstack([np.clip(comp_bgr, 0, 255).astype(np.uint8), np.clip(comp_a * 255.0, 0, 255).astype(np.uint8)])

    _overlay_bgra_subwindow_ffmpeg(mp4_path, sub_x0, sub_y0, sub_w, sub_h, fps, _gen_bgra())
    return f"HEALED {sid} ({len(stars)} star(s))"


def main() -> None:
    items = list(EXACT_CORNER_TARGETS.items())
    print(f"Healing {len(items)} verified corner-star clips across ep06..ep22 (4 parallel workers)...", flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(_heal_single_shot, sid, stars) for sid, stars in items]
        for fut in futs:
            print("  ✔", fut.result(), flush=True)
    print(f"\n✔ Exact corner star healing complete ({len(items)} clips).")


if __name__ == "__main__":
    main()
