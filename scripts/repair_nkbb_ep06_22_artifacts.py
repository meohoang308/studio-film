"""
Surgical Visual Artifact Repair Engine for `series/nhat-ky-bo-bim` (`ep06..ep22` + any new Pro shots).

Fixes two distinct visual artifacts while keeping 100% untouched raw Google Veo/Omni colors
outside tiny alpha-feathered repair masks (`yuva444p` overlay -> `yuv420p bt709 -crf 13 -c:a copy`):
  1. **Pass A — Fixed Screen-Space Pro Video Watermark (`✦` Star / Zone-2 Badge)**:
     Runs `scripts/remove_pro_watermark.py::ensure_watermark_cleaned(..., start_png_path=None)`
     to unblend translucent white Pro video `✦` stars off moving skin/clothes/floor cleanly
     (e.g. `ep08_sc01_sh03`).
  2. **Pass B — Start-Frame-Inherited 3D-Embossed / Hollow Corner Stars (`x: 800..1080, y: 1640..1920`)**:
     Detects both dipole-lit 3D-embossed floor/playmat/duvet stars and hollow astroid outlines
     inherited from the old `REF_SET_*.png` `(1275, 2464)` star, heals `*_start.png` (`1530x2720`)
     and constructs a crisp grain-matched Frame-0/anchor clean patch, tracks planar floor motion
     frame-by-frame via incremental exterior-collar template matching + 2D illumination plane +
     occluder gate, and composites ONLY the tiny astroid mask onto `*_raw.mp4`.
  3. **Pass C — Omni-Generated Floating `@Handle` Text Removal (`ep07_sc01_sh01`, `ep20_sc01_sh01`)**:
     Uses the 100% clean, text-free `*_start.png` photograph as a pixel-accurate real donor for
     the headboard (`ep07_sc01_sh01`) and fridge/cabinet/wall (`ep20_sc01_sh01`), aligned frame-by-frame
     via exterior-collar sub-pixel tracking + 2D illumination plane + foreground hair-occluder guard.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.media_utils import get_ffmpeg_bin
from scripts.remove_pro_watermark import (
    _get_tpl40,
    _shading_match_ref,
    ensure_watermark_cleaned,
    video_has_pro_watermark,
)

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
NKBB_EPISODES_DIR = WORKSPACE_ROOT / "series" / "nhat-ky-bo-bim" / "episodes"

# Verified floating @Handle text boxes at 1080x1920 (start_png is 100% text-free donor!)
# Format: shot_id -> list of (label, x0, y0, x1, y1, anchor_t_sec)
KNOWN_TEXT_PATCHES: Dict[str, List[Tuple[str, int, int, int, int, float]]] = {
    "ep07_sc01_sh01": [
        ("BoMinh_headboard", 272, 914, 414, 972, 2.0),
    ],
    "ep20_sc01_sh01": [
        ("BoMinh_fridge_cabinet", 88, 642, 316, 712, 2.0),
        ("MeLinh_wall", 778, 642, 990, 712, 2.0),
    ],
}

# Visually confirmed 3D-embossed/hollow corner stars from video_qc_strip_ep06..ep22 inspection
# Format: shot_id -> (approx_cx_1080, approx_cy_1080, anchor_t_sec, refine_radius_px)
VISUAL_CORNER_STAR_HINTS: Dict[str, Tuple[int, int, float, int]] = {
    "ep16_sc01_sh02": (904, 1742, 2.0, 32),
    "ep16_sc01_sh04": (952, 1844, 2.0, 48),
    "ep17_sc01_sh02": (1006, 1786, 2.0, 48),
    "ep17_sc01_sh03": (904, 1742, 2.0, 32),
    "ep19_sc01_sh01": (902, 1742, 2.0, 32),
    "ep19_sc01_sh02": (990, 1738, 2.0, 44),
    "ep19_sc01_sh03": (902, 1742, 2.0, 32),
    "ep19_sc01_sh04": (902, 1742, 2.0, 32),
    "ep20_sc01_sh01": (904, 1742, 2.0, 32),
    "ep20_sc01_sh02": (908, 1744, 2.0, 32),
    "ep20_sc01_sh03": (1036, 1894, 2.0, 44),
    "ep21_sc01_sh01": (904, 1742, 2.0, 32),
    "ep22_sc01_sh03": (904, 1738, 2.0, 32),
}


def _build_star_kernels(rad: int = 44) -> Dict[str, np.ndarray]:
    """Build positive, 4-angle 3D-embossed dipole, and hollow-ring 4-point astroid kernels at 1080p scale."""
    sz = rad * 2 + 1
    tpl = cv2.resize(_get_tpl40("upscale"), (sz, sz), interpolation=cv2.INTER_CUBIC)
    tpl = np.clip(tpl, 0.0, 1.0).astype(np.float32)
    tpl[tpl < 0.015] = 0.0

    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32) - float(rad)
    # 4 dipole angles covering all 8 light directions via abs(corr)
    dipoles = {}
    for deg in (0, 45, 90, 135):
        th = np.deg2rad(float(deg))
        proj = xx * np.cos(th) + yy * np.sin(th)
        dip = (tpl * np.clip(proj / max(8.0, rad * 0.30), -1.0, 1.0)).astype(np.float32)
        dipoles[f"dip_{deg}"] = dip

    d_ast = (np.abs(xx) ** 0.58 + np.abs(yy) ** 0.58) / (max(1.0, float(rad) * 0.92) ** 0.58)
    ring = np.exp(-((d_ast - 1.0) ** 2) / (2 * 0.09 ** 2)).astype(np.float32)
    return {"pos": tpl, "ring": ring, **dipoles}


_KERNEL_CACHE: Dict[int, Dict[str, np.ndarray]] = {}


def _get_kernels(rad: int) -> Dict[str, np.ndarray]:
    if rad not in _KERNEL_CACHE:
        _KERNEL_CACHE[rad] = _build_star_kernels(rad)
    return _KERNEL_CACHE[rad]


def _make_astroid_mask(h: int, w: int, cx: float, cy: float, rad: float, dilate_px: int = 5) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = (np.abs(xx - cx) ** 0.58 + np.abs(yy - cy) ** 0.58) / (max(1.0, rad) ** 0.58)
    m = (d <= 1.0).astype(np.uint8) * 255
    if dilate_px > 0:
        k = dilate_px * 2 + 1
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)), iterations=1)
    return m


def _eval_star_in_frame(
    frame_1080: np.ndarray,
    search_box: Tuple[int, int, int, int] = (790, 1630, 1080, 1920),
    radii: Tuple[int, ...] = (38, 44, 50),
) -> Dict[str, Any]:
    """Detect positive, 3D-embossed dipole, or hollow-ring 4-point star inside bottom-right search_box."""
    bx0, by0, bx1, by1 = search_box
    roi = frame_1080[by0:by1, bx0:bx1]
    g = roi.astype(np.float32).mean(axis=2)
    bg = cv2.medianBlur(np.clip(g, 0, 255).astype(np.uint8), 45).astype(np.float32)
    hp = g - bg
    hp_abs = np.abs(g - cv2.GaussianBlur(g, (13, 13), 3.5))

    best = {"score": 0.0, "mode": "", "cx": 900, "cy": 1739, "rad": 44, "energy": 0.0}
    for rad in radii:
        ks = _get_kernels(rad)
        sz = rad * 2 + 1
        if roi.shape[0] <= sz + 2 or roi.shape[1] <= sz + 2:
            continue
        for mode, kern in ks.items():
            src = hp_abs if mode == "ring" else hp
            res = cv2.matchTemplate(src, kern, cv2.TM_CCOEFF_NORMED)
            min_v, max_v, min_l, max_l = cv2.minMaxLoc(res)
            if mode.startswith("dip_"):
                if abs(min_v) > abs(max_v):
                    sc, loc = abs(min_v), min_l
                else:
                    sc, loc = abs(max_v), max_l
            else:
                sc, loc = float(max_v), max_l
            cx = bx0 + int(loc[0]) + rad
            cy = by0 + int(loc[1]) + rad
            # Favor canonical Zone-1 neighborhood slightly when signal is borderline
            dist_z1 = float(np.hypot(cx - 900.0, cy - 1739.0))
            eff_sc = sc + (0.04 if dist_z1 <= 24.0 else 0.0)
            if eff_sc > best["score"]:
                # Measure local high-pass amplitude inside the astroid vs outside ring
                lx0 = max(0, loc[0])
                ly0 = max(0, loc[1])
                patch_hp = hp[ly0 : ly0 + sz, lx0 : lx0 + sz]
                ast_m = _make_astroid_mask(patch_hp.shape[0], patch_hp.shape[1], rad, rad, rad * 0.92, dilate_px=0) > 0
                energy = float(np.percentile(np.abs(patch_hp[ast_m]), 94)) if np.any(ast_m) else 0.0
                best = {
                    "score": round(float(sc), 4),
                    "eff_score": round(float(eff_sc), 4),
                    "mode": mode,
                    "cx": int(cx),
                    "cy": int(cy),
                    "rad": int(rad),
                    "energy": round(energy, 2),
                    "dist_z1": round(dist_z1, 1),
                }
    return best


def _heal_patch_with_grain(roi_bgr: np.ndarray, mask_u8: np.ndarray, seed: int = 17) -> np.ndarray:
    """Inpaint mask inside roi_bgr (TELEA + NS blend) and restore subtle matched exterior HF texture grain."""
    if not np.any(mask_u8):
        return roi_bgr.copy()
    in_t = cv2.inpaint(roi_bgr, mask_u8, 5.5, cv2.INPAINT_TELEA).astype(np.float32)
    in_n = cv2.inpaint(roi_bgr, mask_u8, 5.5, cv2.INPAINT_NS).astype(np.float32)
    comb = 0.55 * in_t + 0.45 * in_n

    roi_f = roi_bgr.astype(np.float32)
    ext = mask_u8 == 0
    if int(np.sum(ext)) > 60:
        ext_hf = roi_f - cv2.GaussianBlur(roi_f, (0, 0), 1.4)
        hf_std = np.clip(np.std(ext_hf[ext], axis=0), 0.5, 10.0)
        rng = np.random.default_rng(seed)
        grain = rng.normal(0.0, 1.0, size=roi_f.shape).astype(np.float32) * hf_std.reshape(1, 1, 3) * 0.50
        grain = cv2.GaussianBlur(grain, (3, 3), 0.6)
        comb = np.clip(comb + grain, 0.0, 255.0)
    return np.clip(comb, 0, 255).astype(np.uint8)


def _overlay_bgra_subwindow_ffmpeg(
    mp4_path: Path,
    sub_x0: int,
    sub_y0: int,
    sub_w: int,
    sub_h: int,
    fps: float,
    bgra_frames_iter,
) -> bool:
    """
    Composite a compact (sub_w x sub_h) BGRA patch sequence onto mp4_path using FFmpeg
    full-resolution yuva444p overlay -> yuv420p bt709 (-crf 13 -preset fast -c:a copy),
    leaving 100% of pixels outside the sub-window and outside alpha>0 untouched!
    """
    ffmpeg = get_ffmpeg_bin()
    tmp_out = mp4_path.with_name(f".tmp_repair_{mp4_path.name}")
    # Ensure even origin & dimensions for yuv420p safety
    assert sub_x0 % 2 == 0 and sub_y0 % 2 == 0 and sub_w % 2 == 0 and sub_h % 2 == 0

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(mp4_path),
        "-f", "rawvideo", "-pix_fmt", "bgra",
        "-s", f"{sub_w}x{sub_h}",
        "-r", f"{fps:.6f}",
        "-i", "-",
        "-filter_complex",
        f"[0:v]format=yuv444p[base];[1:v]format=yuva444p[ov];[base][ov]overlay={sub_x0}:{sub_y0}:format=yuv444:shortest=1,format=yuv420p[outv]",
        "-map", "[outv]", "-map", "0:a:0?",
        "-c:v", "libx264", "-preset", "fast", "-crf", "13",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(tmp_out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for bgra in bgra_frames_iter:
            proc.stdin.write(bgra.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0 or not tmp_out.exists() or tmp_out.stat().st_size < 100_000:
            tmp_out.unlink(missing_ok=True)
            raise RuntimeError(f"FFmpeg overlay failed (rc={rc}): {stderr[:400]}")
        tmp_out.replace(mp4_path)
        return True
    except Exception:
        if proc.poll() is None:
            proc.kill()
        tmp_out.unlink(missing_ok=True)
        raise


def _track_and_heal_corner_star_video(
    mp4_path: Path,
    start_png_path: Path,
    anchor_cx: int,
    anchor_cy: int,
    star_rad: int,
    anchor_frame_idx: int,
) -> Dict[str, Any]:
    """
    Heal a 3D-embossed / hollow corner star across all frames of mp4_path via incremental
    exterior-collar tracking from anchor_frame_idx + 2D illumination plane + occluder guard.
    Also heals the corresponding 2K region on start_png_path.
    """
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
        return {"repaired": False, "reason": "no_frames"}

    n_frames = len(frames)
    anchor_idx = max(0, min(n_frames - 1, anchor_frame_idx))

    # Sub-window covering bottom-right 380x380 (even-aligned)
    sub_x0 = (w - 380) & ~1
    sub_y0 = (h - 380) & ~1
    sub_w = w - sub_x0
    sub_h = h - sub_y0

    # Local patch template size around the star (180x180)
    half_p = 90
    pw = ph = half_p * 2

    def _extract_centered(img: np.ndarray, cx_f: float, cy_f: float) -> np.ndarray:
        M = np.array([[1.0, 0.0, half_p - cx_f], [0.0, 1.0, half_p - cy_f]], dtype=np.float32)
        return cv2.warpAffine(img, M, (pw, ph), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    anc_patch = _extract_centered(frames[anchor_idx], float(anchor_cx), float(anchor_cy))
    star_mask = _make_astroid_mask(ph, pw, float(half_p), float(half_p), float(star_rad) + 3.0, dilate_px=5)
    soft_alpha = cv2.GaussianBlur((star_mask > 0).astype(np.float32), (9, 9), 2.2)
    collar_bool = (star_mask == 0)
    collar_u8 = collar_bool.astype(np.uint8) * 255

    clean_patch_u8 = _heal_patch_with_grain(anc_patch, star_mask, seed=anchor_idx + 17)
    clean_patch_f = clean_patch_u8.astype(np.float32)

    # Incremental bidirectional exterior-collar tracking from anchor_idx
    track_xy: List[Tuple[float, float]] = [(float(anchor_cx), float(anchor_cy))] * n_frames

    def _step_track(prev_img: np.ndarray, cur_img: np.ndarray, prev_x: float, prev_y: float) -> Tuple[float, float]:
        # Build small 120x120 exterior template around prev_x, prev_y (strictly masking out star interior!)
        t_rad = 68
        sr = 18  # max frame-to-frame shift +-18px
        px0 = int(round(prev_x)) - t_rad
        py0 = int(round(prev_y)) - t_rad
        # Clamp safely inside frame
        px0_c = max(sr, min(w - 2 * t_rad - sr, px0))
        py0_c = max(sr, min(h - 2 * t_rad - sr, py0))
        dx_off = prev_x - (px0_c + t_rad)
        dy_off = prev_y - (py0_c + t_rad)

        tpl_p = prev_img[py0_c : py0_c + 2 * t_rad, px0_c : px0_c + 2 * t_rad]
        win_p = cur_img[py0_c - sr : py0_c + 2 * t_rad + sr, px0_c - sr : px0_c + 2 * t_rad + sr]
        # Mask out star interior inside tpl_p
        m_int = _make_astroid_mask(2 * t_rad, 2 * t_rad, float(t_rad) + dx_off, float(t_rad) + dy_off, float(star_rad) + 2.0, dilate_px=3)
        m_ext = ((m_int == 0).astype(np.uint8)) * 255
        if int(np.sum(m_ext > 0)) < 200:
            return prev_x, prev_y
        # Convert to gray for fast robust NCC
        g_tpl = cv2.cvtColor(tpl_p, cv2.COLOR_BGR2GRAY)
        g_win = cv2.cvtColor(win_p, cv2.COLOR_BGR2GRAY)
        res = cv2.matchTemplate(g_win, g_tpl, cv2.TM_CCORR_NORMED, mask=m_ext)
        # Penalize far jumps slightly so uniform carpets don't drift randomly
        ry, rx = np.mgrid[0 : res.shape[0], 0 : res.shape[1]].astype(np.float32)
        dist2 = (rx - sr) ** 2 + (ry - sr) ** 2
        res_reg = res - 0.00018 * dist2
        _, max_v, _, max_l = cv2.minMaxLoc(res_reg)
        if max_v < 0.78:
            return prev_x, prev_y
        step_x = float(max_l[0] - sr)
        step_y = float(max_l[1] - sr)
        nx = float(np.clip(prev_x + step_x, sub_x0 + 20, w - 10))
        ny = float(np.clip(prev_y + step_y, sub_y0 + 20, h - 10))
        return nx, ny

    cx_cur, cy_cur = float(anchor_cx), float(anchor_cy)
    for fi in range(anchor_idx + 1, n_frames):
        cx_cur, cy_cur = _step_track(frames[fi - 1], frames[fi], cx_cur, cy_cur)
        track_xy[fi] = (cx_cur, cy_cur)

    cx_cur, cy_cur = float(anchor_cx), float(anchor_cy)
    for fi in range(anchor_idx - 1, -1, -1):
        cx_cur, cy_cur = _step_track(frames[fi + 1], frames[fi], cx_cur, cy_cur)
        track_xy[fi] = (cx_cur, cy_cur)

    # Smooth track gently (3-frame box filter) to avoid 1px quantization jitter
    xs = np.array([p[0] for p in track_xy], dtype=np.float32)
    ys = np.array([p[1] for p in track_xy], dtype=np.float32)
    if n_frames >= 5:
        k_sm = np.array([0.2, 0.6, 0.2], dtype=np.float32)
        xs_s = np.convolve(np.pad(xs, 1, mode="edge"), k_sm, mode="valid")
        ys_s = np.convolve(np.pad(ys, 1, mode="edge"), k_sm, mode="valid")
        track_xy = list(zip(xs_s.tolist(), ys_s.tolist()))

    # Also heal start_png_path at Frame-0 tracked coordinate!
    if start_png_path.exists():
        sp = cv2.imread(str(start_png_path))
        if sp is not None:
            sh_p, sw_p = sp.shape[:2]
            sx = sw_p / float(w)
            sy = sh_p / float(h)
            c0x, c0y = track_xy[0]
            px_s = int(round(c0x * sx))
            py_s = int(round(c0y * sy))
            rad_s = int(round((star_rad + 5) * sx))
            pad_s = rad_s + 40
            x0s, x1s = max(0, px_s - pad_s), min(sw_p, px_s + pad_s)
            y0s, y1s = max(0, py_s - pad_s), min(sh_p, py_s + pad_s)
            roi_s = sp[y0s:y1s, x0s:x1s]
            m_s = _make_astroid_mask(roi_s.shape[0], roi_s.shape[1], float(px_s - x0s), float(py_s - y0s), float(rad_s), dilate_px=6)
            healed_s = _heal_patch_with_grain(roi_s, m_s, seed=99)
            sm_s = cv2.GaussianBlur((m_s > 0).astype(np.float32), (11, 11), 2.5)[..., None]
            sp[y0s:y1s, x0s:x1s] = np.clip(healed_s * sm_s + roi_s.astype(np.float32) * (1.0 - sm_s), 0, 255).astype(np.uint8)
            cv2.imwrite(str(start_png_path), sp)

    # Stream compact BGRA sub-window patches into FFmpeg yuva444p overlay
    def _gen_bgra():
        for fi in range(n_frames):
            fr = frames[fi]
            cx_f, cy_f = track_xy[fi]
            cur_patch = _extract_centered(fr, cx_f, cy_f).astype(np.float32)

            # Per-pixel chroma & luma occluder gate on exterior collar + interior
            rb_cur = cv2.GaussianBlur(cur_patch[..., 2] - cur_patch[..., 0], (5, 5), 1.2)
            rb_ref = cv2.GaussianBlur(clean_patch_f[..., 2] - clean_patch_f[..., 0], (5, 5), 1.2)
            chroma_diff = np.abs(rb_cur - rb_ref)
            inlier = collar_bool & (chroma_diff < 28.0)
            if int(np.sum(inlier)) < 80:
                inlier = collar_bool

            shaded_ref = _shading_match_ref(cur_patch, clean_patch_f, inlier)
            # Check collar match error; if a large moving limb/hand covers the corner, smoothly fade alpha to 0
            collar_err = float(np.percentile(np.abs(cur_patch - shaded_ref).mean(axis=2)[inlier], 75))
            frame_conf = float(np.clip((18.0 - collar_err) / 8.0, 0.0, 1.0))

            # Protect moving foreground objects with high chroma jump (e.g. skin/clothing passing over floor)
            w_non_occ = cv2.GaussianBlur(np.clip((34.0 - chroma_diff) / 12.0, 0.0, 1.0), (5, 5), 1.0)
            eff_alpha = soft_alpha * w_non_occ * frame_conf

            # Warp shaded_ref + eff_alpha from local (pw, ph) into compact sub-window (sub_w, sub_h)
            lx_sub = cx_f - float(sub_x0)
            ly_sub = cy_f - float(sub_y0)
            M_inv = np.array([[1.0, 0.0, lx_sub - half_p], [0.0, 1.0, ly_sub - half_p]], dtype=np.float32)
            bgr_sub = cv2.warpAffine(
                np.clip(shaded_ref, 0, 255).astype(np.uint8),
                M_inv,
                (sub_w, sub_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0),
            )
            a_sub = cv2.warpAffine(
                np.clip(eff_alpha * 255.0, 0, 255).astype(np.uint8),
                M_inv,
                (sub_w, sub_h),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=0,
            )
            bgra = np.dstack([bgr_sub, a_sub])
            yield bgra

    _overlay_bgra_subwindow_ffmpeg(mp4_path, sub_x0, sub_y0, sub_w, sub_h, fps, _gen_bgra())
    return {
        "repaired": True,
        "frames": n_frames,
        "anchor_xy": (anchor_cx, anchor_cy),
        "f0_xy": (round(track_xy[0][0], 1), round(track_xy[0][1], 1)),
        "f_end_xy": (round(track_xy[-1][0], 1), round(track_xy[-1][1], 1)),
    }


def _repair_burned_handle_text_from_start_png(
    mp4_path: Path,
    start_png_path: Path,
    boxes: List[Tuple[str, int, int, int, int, float]],
) -> Dict[str, Any]:
    """
    Remove Omni-generated floating `@BoMinh` / `@MeLinh` text overlays by restoring the exact
    100% clean wall/headboard/cabinet background directly from `*_start.png`, aligned frame-by-frame
    with exterior-collar tracking, 2D illumination shading match, and dark-hair occluder protection.
    """
    sp_raw = cv2.imread(str(start_png_path))
    if sp_raw is None:
        return {"repaired": False, "reason": "missing_start_png"}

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
        return {"repaired": False, "reason": "no_frames"}

    donor = cv2.resize(sp_raw, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    n_frames = len(frames)

    # Build one compact even-aligned sub-window encompassing all text boxes (+80px collar margin)
    pad_m = 64
    sub_x0 = max(0, (min(b[1] for b in boxes) - pad_m) & ~1)
    sub_y0 = max(0, (min(b[2] for b in boxes) - pad_m) & ~1)
    sub_x1 = min(w, ((max(b[3] for b in boxes) + pad_m) + 1) & ~1)
    sub_y1 = min(h, ((max(b[4] for b in boxes) + pad_m) + 1) & ~1)
    sub_w = sub_x1 - sub_x0
    sub_h = sub_y1 - sub_y0

    # Precompute exterior tracking mask & soft feathered text box masks inside sub-window
    union_text = np.zeros((sub_h, sub_w), dtype=np.uint8)
    for _, x0, y0, x1, y1, _ in boxes:
        union_text[max(0, y0 - sub_y0) : min(sub_h, y1 - sub_y0), max(0, x0 - sub_x0) : min(sub_w, x1 - sub_x0)] = 255

    soft_union = cv2.GaussianBlur((union_text > 0).astype(np.float32), (15, 15), 4.0)
    donor_sub = donor[sub_y0:sub_y1, sub_x0:sub_x1]
    donor_sub_gray = cv2.cvtColor(donor_sub.astype(np.uint8), cv2.COLOR_BGR2GRAY)

    # Track global sub-window background shift (dx, dy) against clean donor_sub strictly on exterior collar
    # (excluding text boxes AND lower hair/head region where characters move!)
    sr = 34
    s_x0, s_y0 = max(0, sub_x0 - sr), max(0, sub_y0 - sr)
    s_x1, s_y1 = min(w, sub_x1 + sr), min(h, sub_y1 + sr)
    ox0 = sub_x0 - s_x0
    oy0 = sub_y0 - s_y0

    # Use upper + side border collar (strictly outside text boxes, avoiding bottom 20px where hair sits!)
    ext_track_mask = (union_text == 0).astype(np.uint8) * 255
    ext_track_mask[-24:, :] = 0

    def _gen_bgra():
        for fi in range(n_frames):
            fr = frames[fi]
            # Align clean donor sub-window to current frame's wall/headboard/cabinet
            win_g = cv2.cvtColor(fr[s_y0:s_y1, s_x0:s_x1], cv2.COLOR_BGR2GRAY)
            res = cv2.matchTemplate(win_g, donor_sub_gray, cv2.TM_CCORR_NORMED, mask=ext_track_mask)
            _, _, _, ml = cv2.minMaxLoc(res)
            dx = float(ml[0] - ox0)
            dy = float(ml[1] - oy0)

            # Extract aligned donor patch matching current frame coordinates
            M = np.array([[1.0, 0.0, dx], [0.0, 1.0, dy]], dtype=np.float32)
            aligned_donor = cv2.warpAffine(donor_sub, M, (sub_w, sub_h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            cur_sub = fr[sub_y0:sub_y1, sub_x0:sub_x1].astype(np.float32)

            out_bgr = cur_sub.copy()
            out_a = np.zeros((sub_h, sub_w), dtype=np.float32)

            # Process each text box independently so left fridge/cabinet & right cream wall get exact local shading!
            for _, bx0, by0, bx1, by1, _ in boxes:
                lx0 = max(0, bx0 - sub_x0 - 28)
                ly0 = max(0, by0 - sub_y0 - 28)
                lx1 = min(sub_w, bx1 - sub_x0 + 28)
                ly1 = min(sub_h, by1 - sub_y0 + 28)

                loc_cur = cur_sub[ly0:ly1, lx0:lx1]
                loc_don = aligned_donor[ly0:ly1, lx0:lx1]
                loc_txt = union_text[ly0:ly1, lx0:lx1] > 0
                loc_ext = ~loc_txt
                # Exclude dark hair pixels from illumination plane fit
                loc_luma_diff = np.abs(loc_cur.mean(axis=2) - loc_don.mean(axis=2))
                inlier_ext = loc_ext & (loc_luma_diff < 28.0)
                if int(np.sum(inlier_ext)) < 40:
                    inlier_ext = loc_ext

                loc_shaded = _shading_match_ref(loc_cur, loc_don, inlier_ext)

                # Hair-occluder guard: dark black hair (`cur_luma < 65` AND `don_luma > 130` forming thick dark mass > 12px)
                # Note: thin black stroke around white text is <= 4px wide and adjacent to bright white text (`> 220`)!
                # Morphological opening with 9x9 removes thin 3-4px text outline while keeping real dark hair 100% protected!
                dark_mass = ((loc_cur.mean(axis=2) < 82.0) & (loc_don.mean(axis=2) > 125.0)).astype(np.uint8) * 255
                hair_mask = cv2.morphologyEx(dark_mass, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
                hair_mask = cv2.dilate(hair_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
                w_no_hair = 1.0 - cv2.GaussianBlur((hair_mask > 0).astype(np.float32), (7, 7), 1.6)

                loc_alpha = soft_union[ly0:ly1, lx0:lx1] * w_no_hair
                out_bgr[ly0:ly1, lx0:lx1] = loc_shaded
                out_a[ly0:ly1, lx0:lx1] = np.maximum(out_a[ly0:ly1, lx0:lx1], loc_alpha)

            yield np.dstack([np.clip(out_bgr, 0, 255).astype(np.uint8), np.clip(out_a * 255.0, 0, 255).astype(np.uint8)])

    _overlay_bgra_subwindow_ffmpeg(mp4_path, sub_x0, sub_y0, sub_w, sub_h, fps, _gen_bgra())
    return {"repaired": True, "boxes": [b[0] for b in boxes], "frames": n_frames}


def main() -> None:
    ap = argparse.ArgumentParser(description="Surgical Visual Artifact Repair for NKBB ep06..ep22 (and new Pro shots)")
    ap.add_argument("--episodes", default=None, help="Optional CSV of episode IDs (default: all ep06..ep22)")
    ap.add_argument("--detect-only", action="store_true", help="Report detected artifacts without modifying files")
    ap.add_argument("--skip-pass-a", action="store_true")
    ap.add_argument("--skip-pass-b", action="store_true")
    ap.add_argument("--skip-pass-c", action="store_true")
    args = ap.parse_args()

    if args.episodes:
        eps = [NKBB_EPISODES_DIR / e.strip() for e in args.episodes.split(",") if e.strip()]
    else:
        eps = sorted([d for d in NKBB_EPISODES_DIR.iterdir() if d.is_dir() and re.match(r"ep(0[6-9]|1\d|2[0-2])_", d.name)])

    report: List[Dict[str, Any]] = []
    pass_a_hits = 0
    pass_b_hits = 0
    pass_c_hits = 0

    for ep_dir in eps:
        rdir = ep_dir / "renders"
        mp4s = sorted(rdir.glob("*_raw.mp4"))
        for mp4 in mp4s:
            sid = mp4.stem.replace("_raw", "")
            sp = rdir / f"{sid}_start.png"
            rec: Dict[str, Any] = {"episode": ep_dir.name, "shot_id": sid, "actions": []}

            # Pass A: Fixed Screen-Space Pro Watermark (start_png_path=None so dirty start_png never suppresses!)
            if not args.skip_pass_a:
                has_wm = video_has_pro_watermark(mp4, sample_count=16, start_png_path=None)
                if has_wm:
                    pass_a_hits += 1
                    if args.detect_only:
                        rec["actions"].append("PASS_A_PRO_WM_DETECTED")
                    else:
                        res_a = ensure_watermark_cleaned(mp4, start_png_path=None, quiet=True)
                        rec["actions"].append(f"PASS_A_CLEANED({res_a.get('cleaned')})")

            # Pass B: 3D-Embossed / Hollow Corner Star Detection + Planar Tracking Removal
            if not args.skip_pass_b:
                cap = cv2.VideoCapture(str(mp4))
                fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
                tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1)
                f0_ok, f0 = cap.read()
                t2_idx = min(tot - 1, int(round(2.0 * fps)))
                cap.set(cv2.CAP_PROP_POS_FRAMES, t2_idx)
                f2_ok, f2 = cap.read()
                cap.release()

                det_f0 = _eval_star_in_frame(f0) if (f0_ok and f0 is not None) else {"score": 0.0}
                det_f2 = _eval_star_in_frame(f2) if (f2_ok and f2 is not None) else {"score": 0.0}

                # Check visual hint override first if present
                hint = VISUAL_CORNER_STAR_HINTS.get(sid)
                need_b = False
                anc_cx, anc_cy, anc_rad, anc_idx = 900, 1739, 44, 0
                det_tag = ""

                if hint is not None and f2_ok and f2 is not None:
                    hcx, hcy, ht, rbox = hint
                    h_idx = min(tot - 1, int(round(ht * fps)))
                    loc_box = (max(780, hcx - rbox - 44), max(1620, hcy - rbox - 44), min(1080, hcx + rbox + 44), min(1920, hcy + rbox + 44))
                    det_h = _eval_star_in_frame(f2, search_box=loc_box, radii=(38, 44, 50))
                    anc_cx = det_h["cx"] if (det_h["score"] >= 0.28 and np.hypot(det_h["cx"] - hcx, det_h["cy"] - hcy) <= rbox) else hcx
                    anc_cy = det_h["cy"] if (det_h["score"] >= 0.28 and np.hypot(det_h["cx"] - hcx, det_h["cy"] - hcy) <= rbox) else hcy
                    anc_rad = det_h.get("rad", 44) if det_h["score"] >= 0.28 else 44
                    anc_idx = h_idx
                    need_b = True
                    det_tag = f"hint@{anc_cx},{anc_cy}(sc={det_h['score']})"
                else:
                    # Strictly restrict automatic Pass B to canonical Zone-1 (dist_z1 <= 26px) AFTER Pass A,
                    # preventing false positives on clean bedsheet folds or table legs away from Zone 1!
                    z1_box = (824, 1664, 976, 1816)
                    det_z0 = _eval_star_in_frame(f0, search_box=z1_box, radii=(38, 44, 50)) if (f0_ok and f0 is not None) else {"score": 0.0}
                    det_z2 = _eval_star_in_frame(f2, search_box=z1_box, radii=(38, 44, 50)) if (f2_ok and f2 is not None) else {"score": 0.0}
                    cand = (det_z0, 0) if det_z0.get("score", 0.0) >= det_z2.get("score", 0.0) else (det_z2, t2_idx)
                    d_best, b_idx = cand
                    sc = float(d_best.get("score", 0.0))
                    en = float(d_best.get("energy", 0.0))
                    dz = float(d_best.get("dist_z1", 999.0))
                    mode = str(d_best.get("mode", ""))
                    if dz <= 24.0 and ((mode in ("pos", "ring") and sc >= 0.34 and en >= 7.0) or (mode.startswith("dip_") and sc >= 0.38 and en >= 9.0)):
                        need_b = True
                        anc_cx, anc_cy, anc_rad, anc_idx = d_best["cx"], d_best["cy"], d_best["rad"], b_idx
                        det_tag = f"{mode}@{anc_cx},{anc_cy}(sc={sc},en={en},f={anc_idx})"

                if need_b:
                    pass_b_hits += 1
                    if args.detect_only:
                        rec["actions"].append(f"PASS_B_STAR_DETECTED[{det_tag}]")
                    else:
                        res_b = _track_and_heal_corner_star_video(mp4, sp, anc_cx, anc_cy, anc_rad, anc_idx)
                        rec["actions"].append(f"PASS_B_HEALED[{det_tag}->f0={res_b.get('f0_xy')},end={res_b.get('f_end_xy')}]")

            # Pass C: Burned-in @BoMinh / @MeLinh floating text restored directly from clean *_start.png
            if not args.skip_pass_c and sid in KNOWN_TEXT_PATCHES:
                pass_c_hits += 1
                if args.detect_only:
                    rec["actions"].append(f"PASS_C_TEXT_DETECTED({[b[0] for b in KNOWN_TEXT_PATCHES[sid]]})")
                else:
                    res_c = _repair_burned_handle_text_from_start_png(mp4, sp, KNOWN_TEXT_PATCHES[sid])
                    rec["actions"].append(f"PASS_C_TEXT_CLEANED({res_c.get('boxes')})")

            if rec["actions"]:
                print(f"  • {sid}: " + " | ".join(rec["actions"]), flush=True)
            report.append(rec)

    print(
        f"\n✔ Done ({'DETECT-ONLY' if args.detect_only else 'APPLIED'}) across {len(eps)} episodes ({len(report)} shots): "
        f"PassA={pass_a_hits} | PassB={pass_b_hits} | PassC={pass_c_hits}"
    )


if __name__ == "__main__":
    main()
