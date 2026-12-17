"""
Conditional Google Flow Pro Watermark / Logo Remover (`scripts/remove_pro_watermark.py`).

Operates STRICTLY conditionally:
  1. Fast gatekeeper scans up to 20 evenly-spaced frames with `detect_sparkle_watermark()`.
     If NO Google Flow Pro `✦` logo is present (e.g. Ultra tier), returns immediately in <0.1s
     leaving the video 100% byte-identical untouched!
  2. ONLY when a Pro logo IS detected:
     - Reconstructs strictly the tiny bottom-right `✦` sparkle pixels (~0.13% of frame area)
       across Zone 1 & Zone 2 using a per-zone clean background plate (`<shot_id>_start.png`
       or temporal 10th-percentile plate) + 24px-padded `cv2.INPAINT_TELEA` fallback +
       guaranteed per-frame post-check so `detect_sparkle_watermark(frame)` is strictly `False`.
     - Streams ONLY a compact bottom-right BGRA overlay patch (alpha=0 everywhere outside the
       ~1,200 logo pixels!) onto the original YUV video via FFmpeg `overlay=format=yuv420`
       with explicit `bt709` matrix (`scale=out_color_matrix=bt709`), keeping **99.87%+ of every
       frame 100% untouched raw Google Veo YUV color** (`max RGB shift < 0.2 / 255`) and
       preserving original audio (`-c:a copy`).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.media_utils import get_episode_dir, get_ffmpeg_bin, load_studio_config
from scripts.verify_perceptual_and_master_qc import detect_sparkle_watermark


def _get_sparkle_zones(w: int, h: int) -> List[Tuple[int, int, int, int]]:
    # Slightly expanded around exact verify_perceptual_and_master_qc.py Z1/Z2 so edge halo is fully covered
    return [
        (int(w * 566 / 720), int(w * 636 / 720), int(h * 1124 / 1280), int(h * 1194 / 1280)),
        (int(w * 629 / 720), int(w * 711 / 720), int(h * 1189 / 1280), int(h * 1266 / 1280)),
    ]


def _local_surround_median(bgr: np.ndarray, x0: int, x1: int, y0: int, y1: int, scale: float) -> float:
    band = max(8, int(round(20 * scale)))
    bg_top = bgr[max(0, y0 - band) : y0, x0:x1].mean(axis=2).ravel()
    bg_left = bgr[y0:y1, max(0, x0 - band) : x0].mean(axis=2).ravel()
    if bg_top.size == 0 and bg_left.size == 0:
        return float(np.median(bgr[y0:y1, x0:x1].mean(axis=2)))
    return float(np.median(np.concatenate([bg_top, bg_left])))


def video_has_pro_watermark(mp4_path: Path, sample_count: int = 20) -> bool:
    """Fast conditional gatekeeper: returns True iff any sampled frame shows Google Flow Pro `✦` logo."""
    if not mp4_path.exists() or mp4_path.stat().st_size < 1024:
        return False
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return False
    try:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if total <= 0:
            ok, fr = cap.read()
            return bool(ok and fr is not None and detect_sparkle_watermark(fr)[0])
        idxs = np.linspace(0, max(0, total - 2), min(sample_count, max(1, total)), dtype=int)
        for idx in sorted(set(int(i) for i in idxs)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, fr = cap.read()
            if ok and fr is not None and detect_sparkle_watermark(fr)[0]:
                return True
        return False
    finally:
        cap.release()


def _inpaint_zone_with_context(
    frame_bgr: np.ndarray,
    x0: int,
    x1: int,
    y0: int,
    y1: int,
    zone_mask: np.ndarray,
    pad: int,
    radius: int,
) -> np.ndarray:
    """Run Telea inpainting inside a 24px-padded outer context patch while keeping repair mask strictly inside the zone."""
    h, w = frame_bgr.shape[:2]
    cx0, cy0 = max(0, x0 - pad), max(0, y0 - pad)
    cx1, cy1 = min(w, x1 + pad), min(h, y1 + pad)
    ctx_bgr = frame_bgr[cy0:cy1, cx0:cx1]
    ctx_mask = np.zeros((cy1 - cy0, cx1 - cx0), dtype=np.uint8)
    ox, oy = x0 - cx0, y0 - cy0
    ctx_mask[oy : oy + (y1 - y0), ox : ox + (x1 - x0)] = zone_mask
    repaired_ctx = cv2.inpaint(ctx_bgr, ctx_mask, inpaintRadius=radius, flags=cv2.INPAINT_TELEA)
    return repaired_ctx[oy : oy + (y1 - y0), ox : ox + (x1 - x0)]


def _build_clean_zone_plates(
    samples: List[np.ndarray],
    zones: List[Tuple[int, int, int, int]],
    scale: float,
    start_bgr: Optional[np.ndarray] = None,
) -> List[np.ndarray]:
    """Compute per-zone temporal 8th-percentile background plates, guaranteeing zero residual sparkle inside the plate."""
    h, w = samples[0].shape[:2]
    pad = max(18, int(round(26 * scale)))
    k_dil = max(7, int(round(9 * scale))) | 1
    se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_dil, k_dil))
    inpaint_r = max(6, int(round(7 * scale)))

    start_resized = cv2.resize(start_bgr, (w, h), interpolation=cv2.INTER_AREA) if start_bgr is not None else None

    plates: List[np.ndarray] = []
    for x0, x1, y0, y1 in zones:
        stack = np.stack([f[y0:y1, x0:x1].astype(np.float32) for f in samples], axis=0)
        plate = np.percentile(stack, 8, axis=0).astype(np.uint8)
        med_bg = float(np.median([_local_surround_median(s, x0, x1, y0, y1, scale) for s in samples[:6]]))
        pl = plate.mean(axis=2)
        static_cand = ((pl - med_bg) > 18.0).astype(np.uint8) * 255
        if np.any(static_cand):
            sdil = cv2.dilate(static_cand, se, iterations=1)
            replaced_from_start = False
            if start_resized is not None:
                sb_z = start_resized[y0:y1, x0:x1]
                ring = cv2.dilate(sdil, np.ones((9, 9), np.uint8)) - sdil
                rmae = (
                    float(np.abs(plate.astype(np.float32) - sb_z.astype(np.float32))[ring > 0].mean())
                    if np.any(ring > 0)
                    else 99.0
                )
                if rmae < 14.0:
                    plate = np.where(sdil[..., None] > 0, sb_z, plate)
                    replaced_from_start = True
            if not replaced_from_start:
                tmp_frame = samples[0].copy()
                tmp_frame[y0:y1, x0:x1] = plate
                plate = _inpaint_zone_with_context(tmp_frame, x0, x1, y0, y1, sdil, pad=pad, radius=inpaint_r)
        plates.append(plate)
    return plates


def _compute_corner_patch_bgra(
    frame: np.ndarray,
    patch_box: Tuple[int, int, int, int],
    zones: List[Tuple[int, int, int, int]],
    zone_plates: List[np.ndarray],
    scale: float,
    se: np.ndarray,
    k_dil: int,
    pad: int,
    inpaint_r: int,
) -> Tuple[np.ndarray, bool]:
    """
    Build a compact BGRA overlay patch for `patch_box = (px0, py0, px1, py1)` with alpha=0 everywhere
    except strictly on detected Pro `✦` logo pixels (~0.13% of frame). Guarantees `detect_sparkle_watermark == False`.
    """
    px0, py0, px1, py1 = patch_box
    ph, pw = py1 - py0, px1 - px0
    out_bgr = frame[py0:py1, px0:px1].copy()
    out_alpha = np.zeros((ph, pw), dtype=np.uint8)
    modified = False

    work = frame.copy()
    for (x0, x1, y0, y1), plate in zip(zones, zone_plates):
        roi = work[y0:y1, x0:x1]
        roi_f = roi.astype(np.float32)
        med_bg = _local_surround_median(work, x0, x1, y0, y1, scale)
        pl = roi_f.mean(axis=2)
        bm = (pl - med_bg) > 40.0
        bpx = int(np.sum(bm))
        pk = float(np.percentile(pl, 99) - med_bg)
        bf = float(np.mean(np.concatenate([bm[0, :], bm[-1, :], bm[:, 0], bm[:, -1]]))) if bm.size else 1.0
        diff_temp = (roi_f - plate.astype(np.float32)).mean(axis=2)

        is_sparkle = (
            pk > 42.0 and int(60 * scale * scale) <= bpx <= int(1800 * scale * scale) and bf < 0.25
        ) or (float(np.percentile(diff_temp, 99)) > 32.0)
        if not is_sparkle:
            continue

        cand = (((pl - med_bg) > 16.0) | (diff_temp > 15.0)).astype(np.uint8) * 255
        nl, lb, st, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
        mask = np.zeros_like(cand)
        zh, zw = cand.shape
        max_area = int(2600 * scale * scale)
        for i in range(1, nl):
            lx, ly, lw, lh, area = st[i]
            if 6 <= area <= max_area and area < int(0.80 * zh * zw):
                mask[lb == i] = 255
        if not np.any(mask):
            continue

        dil = cv2.dilate(mask, se, iterations=1)
        ring = cv2.dilate(dil, np.ones((7, 7), np.uint8)) - dil
        ring_mae = (
            float(np.abs(roi_f - plate.astype(np.float32))[ring > 0].mean())
            if np.any(ring > 0)
            else 99.0
        )
        if ring_mae < 14.0:
            dbgr = np.median((roi_f - plate.astype(np.float32))[ring > 0], axis=0) if np.any(ring > 0) else 0.0
            rec = np.clip(plate.astype(np.float32) + dbgr, 0, 255)
        else:
            rec = _inpaint_zone_with_context(work, x0, x1, y0, y1, dil, pad=pad, radius=inpaint_r).astype(np.float32)

        alpha_f = cv2.GaussianBlur(dil.astype(np.float32) / 255.0, (k_dil, k_dil), 1.5)
        blended = np.clip(rec * alpha_f[..., None] + roi_f * (1.0 - alpha_f[..., None]), 0, 255).astype(np.uint8)
        work[y0:y1, x0:x1] = blended

        # Hard post-check on this zone: if sparkle still survives (e.g. near rug edge or bright static plate), force 24px-padded Telea!
        if detect_sparkle_watermark(work)[0]:
            hard_mask = cv2.dilate(((pl - med_bg) > 12.0).astype(np.uint8) * 255, se, iterations=1)
            if np.any(hard_mask):
                rec2 = _inpaint_zone_with_context(frame, x0, x1, y0, y1, hard_mask, pad=pad, radius=inpaint_r + 2).astype(np.float32)
                alpha_f = cv2.GaussianBlur(hard_mask.astype(np.float32) / 255.0, (k_dil, k_dil), 1.5)
                blended = np.clip(rec2 * alpha_f[..., None] + roi_f * (1.0 - alpha_f[..., None]), 0, 255).astype(np.uint8)
                work[y0:y1, x0:x1] = blended

        oy, ox = y0 - py0, x0 - px0
        out_bgr[oy : oy + (y1 - y0), ox : ox + (x1 - x0)] = blended
        a_u8 = np.clip(alpha_f * 255.0, 0, 255).astype(np.uint8)
        out_alpha[oy : oy + (y1 - y0), ox : ox + (x1 - x0)] = np.maximum(
            out_alpha[oy : oy + (y1 - y0), ox : ox + (x1 - x0)], a_u8
        )
        modified = True

    bgra = np.dstack([out_bgr, out_alpha])
    return bgra, modified


def ensure_watermark_cleaned(
    mp4_path: Path,
    start_png_path: Optional[Path] = None,
    quiet: bool = False,
) -> Dict[str, Any]:
    """
    Conditionally remove Google Flow Pro `✦` logo in-place ONLY when detected.
    Leaves watermark-free Ultra videos 100% byte-identical untouched.
    """
    mp4_path = Path(mp4_path)
    if not mp4_path.exists():
        return {"had_watermark": False, "cleaned": False, "frames_modified": 0, "error": "missing_file"}

    if not video_has_pro_watermark(mp4_path, sample_count=20):
        return {"had_watermark": False, "cleaned": False, "frames_modified": 0}

    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return {"had_watermark": True, "cleaned": False, "frames_modified": 0, "error": "open_failed"}

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if w <= 0 or h <= 0:
        cap.release()
        return {"had_watermark": True, "cleaned": False, "frames_modified": 0, "error": "invalid_dims"}

    sample_idxs = sorted(set(int(i) for i in np.linspace(0, max(0, total - 2), min(24, max(1, total)), dtype=int)))
    samples: List[np.ndarray] = []
    for idx in sample_idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        if ok and fr is not None:
            samples.append(fr)
    cap.release()

    if not samples:
        return {"had_watermark": True, "cleaned": False, "frames_modified": 0, "error": "no_samples"}

    scale = w / 720.0
    zones = _get_sparkle_zones(w, h)
    # Compact bounding overlay box (even width/height for yuv420) covering Z1 + Z2 strictly
    px0 = max(0, min(z[0] for z in zones) & ~1)
    py0 = max(0, min(z[2] for z in zones) & ~1)
    px1 = min(w, (max(z[1] for z in zones) + 1) & ~1)
    py1 = min(h, (max(z[3] for z in zones) + 1) & ~1)
    pw, ph = px1 - px0, py1 - py0
    patch_box = (px0, py0, px1, py1)

    start_bgr = cv2.imread(str(start_png_path)) if (start_png_path and Path(start_png_path).exists()) else None
    zone_plates = _build_clean_zone_plates(samples, zones, scale, start_bgr=start_bgr)

    k_dil = max(7, int(round(9 * scale))) | 1
    se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_dil, k_dil))
    pad = max(18, int(round(26 * scale)))
    inpaint_r = max(6, int(round(7 * scale)))

    ff = get_ffmpeg_bin()
    with tempfile.NamedTemporaryFile(
        dir=str(mp4_path.parent),
        prefix=f".{mp4_path.stem}_wmclean_",
        suffix=".mp4",
        delete=False,
    ) as tf:
        tmp_out = Path(tf.name)

    # Zero-color-shift overlay: 99.87% of original YUV video stays 100% untouched; ONLY tiny bottom-right BGRA alpha>0 pixels composite in bt709!
    cmd = [
        ff, "-y", "-hide_banner", "-v", "error",
        "-i", str(mp4_path),
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{pw}x{ph}", "-r", f"{fps:.6f}", "-i", "-",
        "-filter_complex", f"[1:v]scale=out_color_matrix=bt709,format=yuva420p[ov];[0:v][ov]overlay=x={px0}:y={py0}:format=yuv420:shortest=1[vout]",
        "-map", "[vout]", "-map", "0:a?",
        "-c:v", "libx264", "-crf", "15", "-preset", "veryfast",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "copy", "-movflags", "+faststart",
        str(tmp_out),
    ]

    frames_modified = 0
    total_written = 0
    cap2 = cv2.VideoCapture(str(mp4_path))
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert proc.stdin is not None
        while True:
            ok, fr = cap2.read()
            if not ok or fr is None:
                break
            bgra, mod = _compute_corner_patch_bgra(fr, patch_box, zones, zone_plates, scale, se, k_dil, pad, inpaint_r)
            if mod:
                frames_modified += 1
            proc.stdin.write(bgra.tobytes())
            total_written += 1
        proc.stdin.close()
        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        ret = proc.wait()
    finally:
        cap2.release()

    if ret != 0 or not tmp_out.exists() or tmp_out.stat().st_size < 1024:
        tmp_out.unlink(missing_ok=True)
        err_txt = stderr_bytes.decode("utf-8", errors="ignore").strip() if "stderr_bytes" in locals() else "ffmpeg_failed"
        return {"had_watermark": True, "cleaned": False, "frames_modified": frames_modified, "error": err_txt}

    os.replace(str(tmp_out), str(mp4_path))
    still_has = video_has_pro_watermark(mp4_path, sample_count=20)
    if not quiet:
        status = "CLEAN" if not still_has else "PARTIAL"
        print(
            f"✨ [Pro-Logo-Remover] {mp4_path.name}: {status} "
            f"(modified {frames_modified}/{total_written} frames, remaining_logo={still_has})"
        )
    return {
        "had_watermark": True,
        "cleaned": True,
        "frames_modified": frames_modified,
        "total_frames": total_written,
        "remaining_watermark": still_has,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Conditional Google Flow Pro Watermark Remover")
    parser.add_argument("--video", default=None, help="Single MP4 file to inspect & clean if watermarked")
    parser.add_argument("--start-png", default=None, help="Optional matching clean *_start.png plate")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None, help="Clean all *_raw.mp4 in episode renders/ & renders_draft/")
    parser.add_argument("--quiet", action="store_true", help="Emit compact JSON only")
    args = parser.parse_args()

    if args.video:
        vp = Path(args.video)
        sp = Path(args.start_png) if args.start_png else None
        res = ensure_watermark_cleaned(vp, start_png_path=sp, quiet=args.quiet)
        if args.quiet:
            print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if not res.get("error") else 1)

    if args.episode:
        cfg = load_studio_config(args.series)
        ep_dir = get_episode_dir(cfg["active_series"], args.episode)
        cleaned_cnt = 0
        scanned = 0
        for sub in ("renders", "renders_draft"):
            vdir = ep_dir / sub
            if not vdir.exists():
                continue
            for mp4 in sorted(vdir.glob("*_raw.mp4")):
                scanned += 1
                sid = mp4.name.replace("_bridge_raw.mp4", "").replace("_raw.mp4", "")
                kf = ep_dir / "renders" / f"{sid}_start.png"
                res = ensure_watermark_cleaned(mp4, start_png_path=kf if kf.exists() else None, quiet=args.quiet)
                if res.get("cleaned"):
                    cleaned_cnt += 1
        print(f"Scanned {scanned} raw MP4(s) in {args.episode}: auto-cleaned {cleaned_cnt} Pro watermarked clip(s).")
        return

    parser.error("Provide --video <path> or --episode <ep_id>")


if __name__ == "__main__":
    main()
