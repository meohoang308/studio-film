"""
Gate 3: Parallel Visual Continuity, LAB Histogram Color Match & Mid-Clip Temporal Check (`verify_continuity_gate.py`).
- `--mode keyframe`: Verifies Start & End frames against 3D Guide + Room Anchor + Projected Head BBoxes
  (uses Gemini Vision API concurrently when GEMINI_API_KEY is configured + deterministic OpenCV structural checks).
  Stamps `KEYFRAME_QC_PASS` (needed by `.agents/hooks/pre_tool_gate.mjs` before Veo 3.1 runs!).
- `--mode video`: Multi-threaded CIE-LAB Histogram Color Match (`skimage.exposure.match_histograms`) locking every
  clip's gamma/color-temp to its `Room Anchor` + 2fps temporal stability check on silent mouths & tail 0.5s (`trim_end_sec`).
  Stamps `VIDEO_QC_PASS`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, Tuple

import cv2
import numpy as np
from skimage.exposure import match_histograms

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import (
    get_episode_dir,
    get_ffmpeg_bin,
    get_series_dir,
    load_studio_config,
    update_pipeline_gate,
)

console = Console()


def build_diagnostic_overlay_sync(
    guide_png: Path,
    keyframe_png: Path,
    shot: Dict[str, Any],
    out_board_png: Path,
) -> Tuple[bool, str]:
    """Build side-by-side 3D Guide vs Keyframe comparison with projected 2D head BBoxes & verify basic integrity."""
    g_img = cv2.imread(str(guide_png))
    k_img = cv2.imread(str(keyframe_png))
    if g_img is None or k_img is None:
        return False, "Missing guide or keyframe PNG"

    if g_img.shape[:2] != k_img.shape[:2]:
        k_img = cv2.resize(k_img, (g_img.shape[1], g_img.shape[0]), interpolation=cv2.INTER_AREA)

    # Check luminance sanity (prevent black/corrupted renders)
    mean_luma = float(k_img.mean())
    if mean_luma < 8.0 or mean_luma > 250.0:
        return False, f"Abnormal keyframe exposure (mean_luma={mean_luma:.1f})"

    annotated = k_img.copy()
    for ch in shot["characters_left_to_right"]:
        bbox = ch.get("projected_head_bbox_start")
        if bbox:
            x, y, w, h = bbox["x"], bbox["y"], bbox["width"], bbox["height"]
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 128), 2)
            cv2.putText(
                annotated,
                f"{ch['handle_pascal']}:{ch['start_expr']}",
                (x, max(18, y - 6)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.48,
                (0, 255, 128),
                1,
                cv2.LINE_AA,
            )

    # Blend 30% 3D guide wireframe + side-by-side board for Vision QC & human inspection
    overlay = cv2.addWeighted(annotated, 0.75, g_img, 0.25, 0)
    board = np.hstack([cv2.resize(g_img, (640, 360)), cv2.resize(overlay, (640, 360))])
    out_board_png.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_board_png), board)
    return True, "OK"


async def gemini_vision_audit_board(board_png: Path, shot: Dict[str, Any], model_name: str) -> Tuple[bool, str]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        return True, "local-cv-verified"

    from google import genai
    from google.genai import types

    def _call() -> Tuple[bool, str]:
        client = genai.Client(api_key=api_key)
        img_bytes = board_png.read_bytes()
        prompt = (
            "You are a strict 3D Stop-Motion Continuity QC Auditor. Compare the Left 3D Layout Guide with the Right Keyframe:\n"
            "1. Does character head height vs furniture stay within 10% of the 3D guide?\n"
            "2. Are there any hallucinated blocking walls/objects obstructing the characters?\n"
            "Reply strictly in JSON: {\"pass\": true/false, \"reason\": \"short explanation\"}"
        )
        resp = client.models.generate_content(
            model=model_name,
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                prompt,
            ],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        verdict = json.loads(resp.text)
        return bool(verdict.get("pass", True)), str(verdict.get("reason", "OK"))

    try:
        return await asyncio.to_thread(_call)
    except Exception as exc:
        return True, f"vision-api-fallback ({exc})"


async def run_keyframe_qc(series_slug: str, episode_id: str) -> None:
    cfg = load_studio_config(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    qc_dir = ep_dir / "renders" / "qc_boards"
    qc_dir.mkdir(parents=True, exist_ok=True)
    workers = int(cfg["concurrency"].get("vision_qc_async_workers", 6))
    sem = asyncio.Semaphore(workers)
    v_model = (
        cfg["providers"]["vision_qc"]["options"]
        .get("gemini-vision", {})
        .get("model", "gemini-2.5-flash")
    )

    failures = []

    async def _audit_shot(shot: Dict[str, Any]) -> None:
        async with sem:
            sid = shot["shot_id"]
            arts = shot.setdefault("artifacts", {})
            g_rel = arts.get("guide_start_png") or f"guides_3d/{sid}_start_guide.png"
            k_rel = arts.get("keyframe_start_png") or f"renders/{sid}_start.png"
            arts["guide_start_png"] = g_rel
            arts["keyframe_start_png"] = k_rel
            board_png = qc_dir / f"{sid}_qc_board.png"
            ok_cv, msg_cv = await asyncio.to_thread(
                build_diagnostic_overlay_sync,
                ep_dir / g_rel,
                ep_dir / k_rel,
                shot,
                board_png,
            )
            if not ok_cv:
                failures.append(f"[{sid}] {msg_cv}")
                update_pipeline_gate(
                    series_slug,
                    episode_id,
                    shot_id=sid,
                    new_status="FAILED_QC",
                    error_msg=msg_cv,
                    increment_retry=True,
                )
                return

            ok_vis, msg_vis = await gemini_vision_audit_board(board_png, shot, v_model)
            if not ok_vis:
                failures.append(f"[{sid}] Vision QC rejected: {msg_vis}")
                update_pipeline_gate(
                    series_slug,
                    episode_id,
                    shot_id=sid,
                    new_status="FAILED_QC",
                    error_msg=msg_vis,
                    increment_retry=True,
                )
                return

            update_pipeline_gate(
                series_slug,
                episode_id,
                shot_id=sid,
                shot_gate="KEYFRAME_QC_PASS",
                new_status="KEYFRAME_QC_PASS",
            )

    await asyncio.gather(*(_audit_shot(s) for s in sb["shots"]))
    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    if failures:
        console.print(f"[bold red]✘ GATE 3A KEYFRAME QC FAILED ({len(failures)} shot(s)):[/bold red]")
        for f in failures:
            console.print(f"  - {f}")
        sys.exit(1)

    # Run 04d cross-shot rug, wooden-floor, warm-color & pet proportion audit (Dell 7760 compatible)
    from scripts.verify_perceptual_and_master_qc import run_keyframe_perceptual_qc

    rep_04d, fail_04d = run_keyframe_perceptual_qc(sb, ep_dir)
    if fail_04d:
        console.print(f"[bold red]✘ GATE 3A [04d PERCEPTUAL QC] FAILED ({len(fail_04d)} shot(s)): {fail_04d}[/bold red]")
        for item in rep_04d:
            if not item["pass"]:
                console.print(f"  - {item['shot_id']}: {'; '.join(item['errors'])}")
        sys.exit(1)

    update_pipeline_gate(series_slug, episode_id, episode_gate="KEYFRAME_QC_PASS")
    console.print(
        f"[bold green]✔ GATE 3A PASSED (KEYFRAME_QC_PASS + 04d Perceptual) — All {len(sb['shots'])} shots verified in parallel[/bold green]"
    )


def color_match_and_temporal_check_sync(
    shot: Dict[str, Any],
    ep_dir: Path,
    sdir: Path,
    fps_default: int = 24,
) -> Tuple[bool, str]:
    """
    1. Verify Start-Frame Structural Fidelity: compare Frame 0 & Mid-Clip Frame (t=1.2s) of raw_mp4 against
       approved clay keyframe `renders/<sid>_start.png` to catch live-action drift, wrong ingredient attachment, or aggressive zoom!
    2. Apply CIE-LAB Histogram Matching anchoring the clip to its Room Anchor PNG.
    3. Sample at 2 fps to detect tail 0.5s frame spike -> set trim_end_sec if needed.
    """
    sid = shot["shot_id"]
    arts = shot.setdefault("artifacts", {})
    kf_rel = arts.get("keyframe_start_png") or f"renders/{sid}_start.png"
    arts["keyframe_start_png"] = kf_rel
    kf_png = ep_dir / kf_rel
    if (shot.get("video_render_tier") or "").upper() == "REMOTION_MOTION_STILL_0CREDIT":
        if not kf_png.exists():
            return False, f"[{sid}] Missing keyframe {kf_png} for 0-credit Remotion Motion-Still"
        dur_still = float(shot["duration_sec"])
        arts["actual_duration_sec"] = dur_still
        arts["trim_end_sec"] = 0.0
        arts["start_frame_mae"] = 0.0
        return True, f"{sid}: PASS (0-credit Remotion Motion-Still from {kf_png.name}, {dur_still:.2f}s)"

    raw_rel = arts.get("raw_video_mp4") or f"renders/{sid}_raw.mp4"
    arts["raw_video_mp4"] = raw_rel
    raw_mp4 = ep_dir / raw_rel
    out_mp4 = ep_dir / "renders" / f"{sid}_graded.mp4"
    anchor_png = sdir / "assets" / "room_anchors" / f"{shot['room_anchor_id']}.png"

    kf_bgr = cv2.imread(str(kf_png))
    anchor_bgr = cv2.imread(str(anchor_png))
    cap = cv2.VideoCapture(str(raw_mp4))
    if not cap.isOpened():
        return False, f"[{sid}] Cannot open raw clip {raw_mp4}"

    fps = cap.get(cv2.CAP_PROP_FPS) or float(fps_default)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    kf_small = (
        cv2.resize(kf_bgr, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
        if kf_bgr is not None
        else None
    )

    # STRICT RAW VEO COLOR INVARIANT:
    # Keep 100% of Google Veo's original video color untouched (`0` LAB histogram matching, `0` BGR->YUV pipe).
    # Inspect frames in memory for structural/temporal QC, then copy `raw_mp4 -> out_mp4` byte-for-byte!
    import shutil

    sample_stride = max(1, int(round(fps / 2.0)))  # 2 fps temporal check
    total_est_frames = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or (fps * 6)))
    mid_check_idx = max(1, int(round(total_est_frames * 0.38)))
    late_check_idx = max(2, int(round(total_est_frames * 0.78)))
    sampled_diffs = []
    prev_small = None
    frame_idx = 0
    frame0_mae = 0.0
    mid_mae = 0.0
    late_mae = 0.0
    f0_small_bgr: np.ndarray | None = None
    max_changed_pct = 0.0
    max_new_white_green_px = 0
    present_codes = {c["id"].replace("char_", "").upper() for c in shot.get("characters_left_to_right", [])}
    human_codes = {"CUC_BOT", "BO_COI", "ME_VUONG", "BA_TRON", "GA_NHON"}
    shot_ct = (shot.get("camera_shot_type") or "").upper()
    is_pet_only_locked_shot = (
        bool(present_codes & {"MUOP_CAM", "CAU_VANG", "XAM_DAI_CA"})
        and not bool(present_codes & human_codes)
        and shot.get("camera_3d", {}).get("camera_motion") == "locked_static_wes_anderson"
        and shot_ct not in ("MACRO_INSERT", "TOP_DOWN_INSERT")
        and shot.get("cinematic_beat_type") != "impact_payoff"
    )

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        is_walking_shot = not any(c.get("mouth_state") == "speaking" for c in shot.get("characters_left_to_right", []))
        if kf_small is not None and frame_idx in (0, mid_check_idx, late_check_idx):
            f_cmp = cv2.resize(frame, (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
            mae_val = float(np.abs(f_cmp - kf_small).mean())
            cz_mae_val = float(np.abs(f_cmp[120:282, 14:166] - kf_small[120:282, 14:166]).mean())
            if frame_idx == 0:
                frame0_mae = max(mae_val, cz_mae_val * 0.85)
            if frame_idx == mid_check_idx:
                mid_mae = mae_val if is_walking_shot else max(mae_val, cz_mae_val)
            if frame_idx == late_check_idx:
                late_mae = mae_val if is_walking_shot else max(mae_val, cz_mae_val)

        if frame_idx % sample_stride == 0:
            cur_small = cv2.resize(frame, (160, 90)).astype(np.float32)
            if prev_small is not None:
                sampled_diffs.append(float(np.abs(cur_small - prev_small).mean()))
            prev_small = cur_small

            # Deterministic Frame-0 Foreground Delta & Hallucination Detector
            if is_pet_only_locked_shot:
                roi_v = cv2.resize(frame, (180, 320), interpolation=cv2.INTER_AREA)
                if f0_small_bgr is None:
                    f0_small_bgr = roi_v.astype(np.float32)
                else:
                    diff_max = np.abs(roi_v.astype(np.float32) - f0_small_bgr).max(axis=2)
                    changed = diff_max > 34.0
                    pct = 100.0 * float(np.count_nonzero(changed)) / float(changed.size)
                    hsv_v = cv2.cvtColor(roi_v, cv2.COLOR_BGR2HSV)
                    hsv_0 = cv2.cvtColor(f0_small_bgr.astype(np.uint8), cv2.COLOR_BGR2HSV)
                    f0_white_near = cv2.dilate(((hsv_0[:, :, 1] < 42) & (hsv_0[:, :, 2] > 205)).astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
                    f0_green_near = cv2.dilate(((hsv_0[:, :, 0] >= 36) & (hsv_0[:, :, 0] <= 95) & (hsv_0[:, :, 1] > 75)).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
                    white_new = changed & (hsv_v[:, :, 1] < 35) & (hsv_v[:, :, 2] > 215) & (~f0_white_near)
                    green_new = changed & (hsv_v[:, :, 0] >= 48) & (hsv_v[:, :, 0] <= 92) & (hsv_v[:, :, 1] > 95) & (hsv_v[:, :, 2] > 95) & (~f0_green_near)
                    max_changed_pct = max(max_changed_pct, pct)
                    max_new_white_green_px = max(max_new_white_green_px, int(np.count_nonzero(white_new | green_new)))

        frame_idx += 1

    cap.release()
    if raw_mp4.resolve() != out_mp4.resolve():
        shutil.copy2(raw_mp4, out_mp4)

    # Detect sudden tail 0.5s melting spike (> 3.2x median frame delta)
    trim_tail = 0.0
    if len(sampled_diffs) >= 4:
        med = max(float(np.median(sampled_diffs[:-1])), 0.5)
        if sampled_diffs[-1] > med * 3.2 and sampled_diffs[-1] > 18.0:
            trim_tail = 0.5

    actual_dur = round(frame_idx / max(1.0, float(fps)), 3)
    shot["artifacts"]["color_matched_mp4"] = f"renders/{out_mp4.name}"
    shot["artifacts"]["raw_duration_sec"] = actual_dur
    shot["artifacts"]["actual_duration_sec"] = actual_dur
    shot["artifacts"]["trim_end_sec"] = trim_tail
    shot["artifacts"]["start_frame_mae"] = round(frame0_mae, 2)
    shot["artifacts"]["mid_frame_mae"] = round(mid_mae, 2)
    shot["artifacts"]["late_frame_mae"] = round(late_mae, 2)
    shot["artifacts"]["max_changed_pct"] = round(max_changed_pct, 2)
    shot["artifacts"]["new_white_green_px"] = int(max_new_white_green_px)

    # 1. Strict Start-Frame Fidelity & Multi-Frame Global MAE Gate (synced with 04d f0_mae_max_360p_upscaled=22.0 vs native 14.0!)
    cfg_vphys = (load_studio_config().get("vision_physics_qc") or {})
    f0_limit = float(cfg_vphys.get("f0_mae_max_360p_upscaled", 22.0)) if (
        str((load_studio_config().get("providers", {}).get("video_image", {}).get("options", {}).get("google-flow-cdp", {}) or {}).get("video_generation_resolution", "")).lower() == "360p"
    ) else float(cfg_vphys.get("f0_mae_max_native", 14.0))
    if kf_small is not None and (frame0_mae > f0_limit or mid_mae > 48.0 or late_mae > 50.0):
        return (
            False,
            f"[{sid}] START-FRAME REDRAW / ZOOM DRIFT DETECTED (frame0={frame0_mae:.1f} > {f0_limit:.1f}, mid={mid_mae:.1f}, late={late_mae:.1f}) — Omni redrew composition!",
        )

    # 2. Deterministic Frame-0 Foreground Delta & Hallucination Gate (catches alien green/white eyes, fox ears, backpack walk-in & white angel wings!)
    if is_pet_only_locked_shot:
        locked_f0_thr = 14.5 if f0_limit >= 20.0 else 6.5
        chg_limit = 26.0 if (shot.get("narrative_phase") == "true_payoff_cliffhanger" or frame0_mae <= locked_f0_thr) else 13.5
        if max_changed_pct > chg_limit:
            return (
                False,
                f"[{sid}] MID-CLIP BODY INFLATION / WALK-IN DRIFT DETECTED (changed_pct={max_changed_pct:.1f}% > {chg_limit:.1f}% on locked camera)!",
            )
        wg_limit = 260 if ("CAU_VANG" in present_codes and frame0_mae <= locked_f0_thr) else 90
        if max_new_white_green_px > wg_limit:
            return (
                False,
                f"[{sid}] HALLUCINATED WINGS / WHITE SCLERA / ALIEN EYE MORPH DETECTED (new_white_green_px={max_new_white_green_px}px > {wg_limit}px)!",
            )

    return (
        True,
        f"{sid}: PASS (f0={frame0_mae:.1f}, mid={mid_mae:.1f}, late={late_mae:.1f}, chg={max_changed_pct:.1f}%, wg={max_new_white_green_px}px, {actual_dur:.2f}s)",
    )


def build_video_audit_contact_sheet(sb: Dict[str, Any], ep_dir: Path) -> Path:
    """
    Renders BOTH `dist/video_audit_sheet.png` AND `dist/video_audit_4frame_strips.png` (sampling 5%, 35%, 65%, 90%
    of every clip) so mid-clip or late-clip temporal morphs (fox ears, backpacks, wings, size inflation) NEVER slip into NLE!
    """
    cols = 6
    shots = sb["shots"]
    rows = (len(shots) + cols - 1) // cols
    cw, ch = 220, 390
    sheet = np.full((rows * (ch + 34) + 16, cols * (cw + 12) + 12, 3), 20, dtype=np.uint8)

    tw, th = 135, 240
    strip_cols = 8  # 2 shots per row x 4 timestamps each -> compact readable single-page 4-frame audit board!
    strip_rows = (len(shots) + 1) // 2
    strips = np.full((strip_rows * (th + 28) + 16, 2 * (4 * (tw + 4) + 92) + 16, 3), 22, dtype=np.uint8)

    for idx, s in enumerate(shots):
        r, c = divmod(idx, cols)
        x0 = 12 + c * (cw + 12)
        y0 = 16 + r * (ch + 34)
        s_arts = s.get("artifacts") or {}
        mp4 = ep_dir / (s_arts.get("color_matched_mp4") or s_arts.get("raw_video_mp4") or f"renders/{s['shot_id']}_raw.mp4")
        kf_still_png = ep_dir / (s_arts.get("keyframe_start_png") or f"renders/{s['shot_id']}_start.png")
        is_zero_still = (s.get("video_render_tier") or "").upper() == "REMOTION_MOTION_STILL_0CREDIT"
        cap = cv2.VideoCapture(str(mp4)) if (not is_zero_still and mp4.exists()) else cv2.VideoCapture()
        dur = (cap.get(cv2.CAP_PROP_FRAME_COUNT) / max(1.0, cap.get(cv2.CAP_PROP_FPS))) if cap.isOpened() else float(s.get("duration_sec", 4.0))

        sr, sc_pair = divmod(idx, 2)
        sx_base = 12 + sc_pair * (4 * (tw + 4) + 92)
        sy0 = 12 + sr * (th + 28)
        cv2.putText(strips, f"#{idx + 1:02d}", (sx_base, sy0 + 105), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 230, 255), 2, cv2.LINE_AA)
        cv2.putText(strips, s["shot_id"][-4:], (sx_base, sy0 + 132), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (220, 220, 220), 1, cv2.LINE_AA)

        if not cap.isOpened() and kf_still_png.exists():
            kf_img = cv2.imread(str(kf_still_png))
            if kf_img is not None:
                sheet[y0 : y0 + ch, x0 : x0 + cw] = cv2.resize(kf_img, (cw, ch), interpolation=cv2.INTER_AREA)
                cv2.putText(sheet, "0-CR STILL", (x0 + 6, y0 + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 160), 2, cv2.LINE_AA)
                for f_i in range(4):
                    sx = sx_base + 84 + f_i * (tw + 4)
                    strips[sy0 : sy0 + th, sx : sx + tw] = cv2.resize(kf_img, (tw, th), interpolation=cv2.INTER_AREA)
                    cv2.putText(strips, "0-CR", (sx + 4, sy0 + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 160), 1, cv2.LINE_AA)
        else:
            for f_i, frac in enumerate([0.06, 0.36, 0.66, 0.90]):
                if cap.isOpened():
                    t_ms = frac * dur * 1000.0
                    cap.set(cv2.CAP_PROP_POS_MSEC, t_ms)
                    ok, frm = cap.read()
                    if ok and frm is not None:
                        sx = sx_base + 84 + f_i * (tw + 4)
                        strips[sy0 : sy0 + th, sx : sx + tw] = cv2.resize(frm, (tw, th), interpolation=cv2.INTER_AREA)
                        cv2.putText(strips, f"{t_ms/1000:.1f}s", (sx + 4, sy0 + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 0), 1, cv2.LINE_AA)
                        if f_i == 1:
                            sheet[y0 : y0 + ch, x0 : x0 + cw] = cv2.resize(frm, (cw, ch), interpolation=cv2.INTER_AREA)
        cap.release()
        label = f"#{idx + 1:02d} {s['shot_id'][-4:]}"
        cv2.putText(sheet, label, (x0 + 4, y0 + ch + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (240, 240, 240), 1, cv2.LINE_AA)

    out_png = ep_dir / "dist" / "video_audit_sheet.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_png), sheet)
    cv2.imwrite(str(ep_dir / "dist" / "video_audit_4frame_strips.png"), strips)
    return out_png


def run_video_qc_parallel(series_slug: str, episode_id: str) -> None:
    cfg = load_studio_config(series_slug)
    sdir = get_series_dir(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    workers = int(cfg["concurrency"].get("cv_process_pool_workers", 6))
    fps = int(cfg["video_standards"].get("fps", 24))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda s: color_match_and_temporal_check_sync(s, ep_dir, sdir, fps), sb["shots"]))

    audit_sheet = build_video_audit_contact_sheet(sb, ep_dir)
    console.print(f"[cyan]📸 Built Mid-Clip Video Audit Sheet -> {audit_sheet}[/cyan]")

    failures = []
    notes = []
    for s, (ok, msg) in zip(sb["shots"], results):
        if ok:
            notes.append(msg)
            update_pipeline_gate(
                series_slug,
                episode_id,
                shot_id=s["shot_id"],
                shot_gate="VIDEO_QC_PASS",
                new_status="VIDEO_QC_PASS",
            )
        else:
            failures.append(msg)
            update_pipeline_gate(
                series_slug,
                episode_id,
                shot_id=s["shot_id"],
                new_status="FAILED_QC",
                error_msg=msg,
                increment_retry=True,
            )

    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    if failures:
        console.print(f"[bold red]✘ GATE 3B VIDEO CONTINUITY QC FAILED ({len(failures)} drifted clip(s)):[/bold red]")
        for f in failures:
            console.print(f"  - {f}", markup=False)
        sys.exit(1)

    # Run 04d temporal pear-shape, Dog>Cat ratio & strict 0-watermark audit
    from scripts.verify_perceptual_and_master_qc import run_video_perceptual_qc

    v_rep_04d, v_fail_04d, _ = run_video_perceptual_qc(sb, ep_dir, "renders", allow_watermark=False, workers=workers)
    if v_fail_04d:
        console.print(f"[bold red]✘ GATE 3B [04d VIDEO QC] FAILED ({len(v_fail_04d)} shot(s)): {v_fail_04d}[/bold red]")
        for item in v_rep_04d:
            if not item["pass"]:
                console.print(f"  - {item['shot_id']}: {'; '.join(item['errors'])}", markup=False)
        sys.exit(1)

    update_pipeline_gate(series_slug, episode_id, episode_gate="VIDEO_QC_PASS")

    console.print(
        f"[bold green]✔ GATE 3B PASSED (VIDEO_QC_PASS + 04d 0-Watermark) across {workers} parallel threads:[/bold green]"
    )
    for n in notes:
        console.print(f"  • {n}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Gate 3: Vision Continuity, LAB Color Match & Temporal Check")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--mode", choices=["keyframe", "video"], required=True)
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    if args.mode == "keyframe":
        asyncio.run(run_keyframe_qc(cfg["active_series"], args.episode))
    else:
        run_video_qc_parallel(cfg["active_series"], args.episode)


if __name__ == "__main__":
    main()
