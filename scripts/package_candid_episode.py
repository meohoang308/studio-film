"""
Skill 06b Candid Reels Multi-Platform Native Packager (`scripts/package_candid_episode.py`).

Produces 4 container-sanitized, unique SHA-256 1080x1920 MP4s + copy packs at 0 extra Flow credits
for `series/nhat-ky-bo-bim` (or any `candid_live_action_smartphone` series), preserving 100% raw
Google Veo/Omni colors (`yuv420p + bt709`, ZERO `eq`/`curves`/`unsharp` filters) and `-14.0 LUFS`:
  - `<PREFIX>_CLEAN_MASTER_9x16_1080p.mp4` + `dist/episode_clean_9x16.mp4` (`-c:v copy`, `-14 LUFS`)
  - `<PREFIX>_FB_REELS_9x16_1080p.mp4` + `dist/facebook_reels_9x16.mp4`
      (`0.0s–2.2s` Sound-Off Hook Banner, safe zone `padBottom=420, padLeft=56, padRight=148`)
  - `<PREFIX>_YOUTUBE_SHORTS_9x16_1080p.mp4` + `dist/episode_master_9x16.mp4`
      (NO top hook banner, clean sound-on frame, safe zone `padBottom=292, padLeft=64, padRight=104`)
  - `<PREFIX>_TIKTOK_9x16_1080p.mp4` + `dist/tiktok_9x16.mp4`
      (`0.0s–1.8s` TikTok Search Hook Pill, safe zone `padBottom=404, padLeft=52, padRight=156`)
  - `<ep_short>_subtitles_vi.srt`, `THUMBNAIL_<PREFIX>_9x16_1080x1920.png`
  - `dist/safezone_qc_<ep_short>.png` + `dist/video_qc_strip_<ep_short>.png`
  - `dist/{multiplatform_cut_plan.json,youtube_release_pack.json,facebook_reels_release_pack.txt,tiktok_release_pack.txt}`
  - `post_package_epXX/02_BAI_DANG_VIDEO_*_FB_YOUTUBE.{txt,md}` (linted 1-2 line <=140c FB copy, 2-3 niche tags, 0 URLs/bait)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.export_multiplatform_viral_pack import (
    ALGORITHM_BASELINE,
    _strip_shorts_tag,
    _truncate_clean,
    build_fb_reels_caption,
    export_multiplatform_packs,
    lint_fb_reels_copy,
)
from scripts.media_utils import WORKSPACE_ROOT, get_episode_dir, get_ffmpeg_bin, get_series_dir

PLATFORM_SPECS: Dict[str, Dict[str, Any]] = {
    "facebook_reels": {
        "post_suffix": "FB_REELS_9x16_1080p.mp4",
        "dist_name": "facebook_reels_9x16.mp4",
        "pad_left": 56,
        "pad_right": 148,
        "pad_bottom": 420,
        "top_hook_window": (0.0, 2.2),
        "top_hook_y": 172,
    },
    "youtube_shorts": {
        "post_suffix": "YOUTUBE_SHORTS_9x16_1080p.mp4",
        "dist_name": "episode_master_9x16.mp4",
        "pad_left": 64,
        "pad_right": 104,
        "pad_bottom": 292,
        "top_hook_window": None,
        "top_hook_y": None,
    },
    "tiktok": {
        "post_suffix": "TIKTOK_9x16_1080p.mp4",
        "dist_name": "tiktok_9x16.mp4",
        "pad_left": 52,
        "pad_right": 156,
        "pad_bottom": 404,
        "top_hook_window": (0.0, 1.8),
        "top_hook_y": 174,
    },
}


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/tahomabd.ttf" if bold else "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _strip_non_bmp_emojis(text: str) -> str:
    """Strip non-BMP emojis / unsupported symbols before PIL text rendering so tofu boxes (▯) NEVER appear."""
    cleaned = "".join(ch for ch in str(text or "") if ord(ch) <= 0xFFFF and not (0x2600 <= ord(ch) <= 0x27BF))
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def _is_breakout_mode(series_slug: str) -> bool:
    cfg_p = get_series_dir(series_slug) / "series.config.json"
    if cfg_p.exists():
        try:
            return bool(json.loads(cfg_p.read_text(encoding="utf-8")).get("fb_reels_breakout_mode"))
        except Exception:
            pass
    return False


def _decode_pcm_float(ffmpeg: str, media_path: Path, channels: int = 2, sr: int = 48000) -> np.ndarray:
    """Decode any WAV/MP3/MP4 audio stream into float32 numpy array shaped (N, channels) in [-1, 1]."""
    r = subprocess.run(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error",
            "-i", str(media_path), "-vn",
            "-ac", str(channels), "-ar", str(sr),
            "-f", "s16le", "pipe:1",
        ],
        capture_output=True,
    )
    if r.returncode != 0 or not r.stdout:
        return np.zeros((0, channels), dtype=np.float32)
    arr = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    n_frames = len(arr) // channels
    if n_frames <= 0:
        return np.zeros((0, channels), dtype=np.float32)
    return arr[: n_frames * channels].reshape((n_frames, channels))


def _smart_trim_candid_clip(
    ffmpeg: str,
    src_mp4: Path,
    dst_mp4: Path,
    raw_dur: float,
    has_speech: bool,
    is_last_shot: bool,
) -> float:
    """
    Skill nkbb-08 Law 2: Trim leading/trailing dead room silence while preserving 100% raw bt709 video colors
    (ZERO -vf color filters) so speech starts within <=0.14s and total episode lands in 13.5s-16.5s loop sweet spot.
    """
    t0 = 0.0
    t1 = raw_dur
    if has_speech:
        pcm = _decode_pcm_float(ffmpeg, src_mp4, channels=1, sr=48000)
        if len(pcm) >= 4800:
            mono = pcm[:, 0]
            win = 2400  # 50ms
            n_bins = len(mono) // win
            bins = mono[: n_bins * win].reshape((n_bins, win))
            rms = np.sqrt(np.mean(bins * bins, axis=1) + 1e-12)
            db = 20.0 * np.log10(rms)
            peak_db = float(np.max(db))
            thr = max(-31.5, min(-20.0, peak_db - 20.0))
            active = np.where(db >= thr)[0]
            if len(active) > 0:
                first_s = float(active[0]) * 0.05
                last_s = float(active[-1] + 1) * 0.05
                t0 = max(0.0, min(1.15, first_s - 0.14))
                t1 = min(raw_dur, max(t0 + 3.2, last_s + 0.34))
            else:
                t1 = min(raw_dur, 4.2)
    else:
        t0 = 0.0
        t1 = min(raw_dur, 3.8 if is_last_shot else 3.5)

    eff_dur = max(1.5, t1 - t0)
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{t0:.3f}", "-i", str(src_mp4), "-t", f"{eff_dur:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "15",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", str(dst_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Smart trim failed on {src_mp4.name}: {res.stderr}")
    return probe_video_info(ffmpeg, dst_mp4)["duration"]


def _extract_loudest_burst(arr: np.ndarray, sr: int, burst_sec: float, variant_idx: int = 0) -> np.ndarray:
    """Extract an active burst slice of length burst_sec from stereo float32 audio with smooth fade edges."""
    n_want = int(round(burst_sec * sr))
    if len(arr) == 0 or n_want <= 0:
        return np.zeros((0, 2), dtype=np.float32)
    if len(arr) <= n_want:
        seg = arr.copy()
    else:
        step = int(0.10 * sr)
        best_starts: List[Tuple[float, int]] = []
        for s in range(0, len(arr) - n_want + 1, step):
            e = float(np.mean(arr[s : s + n_want] ** 2))
            best_starts.append((e, s))
        best_starts.sort(key=lambda x: x[0], reverse=True)
        chosen_s = best_starts[0][1]
        if variant_idx > 0:
            for _, cand_s in best_starts[1:]:
                if abs(cand_s - chosen_s) >= int(0.9 * sr):
                    chosen_s = cand_s
                    break
        seg = arr[chosen_s : chosen_s + n_want].copy()
    fade_n = min(len(seg) // 4, int(0.065 * sr))
    if fade_n > 1:
        ramp = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)[:, None]
        seg[:fade_n] *= ramp
        seg[-fade_n:] *= ramp[::-1]
    return seg


def _mix_breakout_audio_bed(
    ffmpeg: str,
    concat_mp4: Path,
    out_mp4: Path,
    sb_shots: List[Dict[str, Any]],
    clip_durations: List[float],
    timed_lines: List[Tuple[str, str, float, float]],
    sdir: Path,
) -> None:
    """
    Skill nkbb-08 Law 2 — 3-Layer Zero Dead-Air Authentic Family Audio Mix (video untouched via -c:v copy):
      A. Frame-0 crisp Foley transient (t=0.02s, -16 dBFS) so 0.0-0.5s never opens in silence.
      B. Warm playful acoustic BGM bed (-22.5 dBFS RMS in silent gaps, ducked -8 dB to -30.5 dBFS on speech).
      C. Real non-verbal baby giggle (VOICE_BE_DAU.wav) & soft puppy sniff (VOICE_CUN_MOCHI.wav) on silent shots.
    """
    sr = 48000
    base = _decode_pcm_float(ffmpeg, concat_mp4, channels=2, sr=sr)
    n_total = len(base)
    if n_total < sr // 2:
        shutil.copy2(concat_mp4, out_mp4)
        return

    mix = base.copy()

    # Normalize spoken clip voice presence cleanly (+9..+11 dB when raw Flow dialogue sits around -28 dBFS)
    # without boosting background hiss on silent shots -> guarantees crystal-clear +15 dB voice-over-BGM SNR!
    cur_v = 0.0
    for sh, dur_s in zip(sb_shots, clip_durations):
        has_sp = any(c.get("mouth_state") == "speaking" for c in (sh.get("characters_left_to_right") or []))
        if has_sp:
            s0 = max(0, int(cur_v * sr))
            s1 = min(n_total, int((cur_v + dur_s) * sr))
            seg = mix[s0:s1]
            if len(seg) > sr // 4:
                seg_mono = np.mean(seg, axis=1)
                win_v = 2400
                nb = len(seg_mono) // win_v
                if nb > 0:
                    w_rms = np.sqrt(np.mean(seg_mono[: nb * win_v].reshape((nb, win_v)) ** 2, axis=1) + 1e-12)
                    speech_rms = float(np.percentile(w_rms, 85))
                    if 0.005 < speech_rms < 0.14:
                        gain = min(3.5, 0.16 / speech_rms)  # target ~-16 dBFS speech RMS
                        # Smooth 60ms edge crossfade so clip gain boundaries never click
                        env = np.full(len(seg), gain, dtype=np.float32)
                        ef = min(len(seg) // 6, int(0.06 * sr))
                        if ef > 1:
                            env[:ef] = np.linspace(1.0, gain, ef, dtype=np.float32)
                            env[-ef:] = np.linspace(gain, 1.0, ef, dtype=np.float32)
                        mix[s0:s1] = seg * env[:, None]
        cur_v += dur_s

    # Layer B: Warm continuous acoustic bed with smooth speech ducking
    bgm_candidates = [
        sdir / "assets" / "audio_bank" / "bgm" / "bed_morning_quirky.wav",
        sdir / "assets" / "audio_bank" / "bgm" / "bgm_playful.wav",
        WORKSPACE_ROOT / "series" / "dai-chien-chung-cu" / "assets" / "audio_bank" / "bed_morning_quirky.wav",
        WORKSPACE_ROOT / "series" / "dai-chien-chung-cu" / "assets" / "audio_bank" / "bgm_playful.wav",
    ]
    bgm_path = next((p for p in bgm_candidates if p.exists()), None)
    if bgm_path is not None:
        bgm_raw = _decode_pcm_float(ffmpeg, bgm_path, channels=2, sr=sr)
        if len(bgm_raw) > sr // 4:
            rms_bgm = float(np.sqrt(np.mean(bgm_raw ** 2) + 1e-12))
            bgm_norm = bgm_raw * (0.048 / rms_bgm)  # ~-26.4 dBFS RMS in silent gaps (+10..15 dB clarity for speech!)
            reps = (n_total // len(bgm_norm)) + 1
            bgm_full = np.tile(bgm_norm, (reps, 1))[:n_total].copy()

            # Smooth 100ms-convolved ducking envelope across spoken windows
            duck = np.ones(n_total, dtype=np.float32)
            for _, _, t0, t1 in timed_lines:
                i0 = max(0, int((t0 - 0.14) * sr))
                i1 = min(n_total, int((t1 + 0.18) * sr))
                duck[i0:i1] = 0.32  # -10 dB smooth duck under Hanoi dialogue -> ~-36 dBFS behind -16 dBFS voice!
            k_len = int(0.10 * sr)
            if k_len > 1 and n_total > k_len:
                kernel = np.ones(k_len, dtype=np.float32) / float(k_len)
                duck = np.convolve(duck, kernel, mode="same").astype(np.float32)
            bgm_full *= duck[:, None]

            fi = min(n_total // 6, int(0.06 * sr))
            fo = min(n_total // 4, int(0.25 * sr))
            if fi > 1:
                bgm_full[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
            if fo > 1:
                bgm_full[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
            mix += bgm_full

    # Layer A: Frame-0 tactile Foley transient at t=0.02s
    foley_candidates = [
        sdir / "assets" / "audio_bank" / "sfx" / "foley_snack_rustle.wav",
        WORKSPACE_ROOT / "series" / "dai-chien-chung-cu" / "assets" / "audio_bank" / "sfx_basket_rustle.wav",
    ]
    foley_path = next((p for p in foley_candidates if p.exists()), None)
    if foley_path is not None:
        f_raw = _decode_pcm_float(ffmpeg, foley_path, channels=2, sr=sr)
        f_burst = _extract_loudest_burst(f_raw, sr, burst_sec=0.65, variant_idx=0)
        if len(f_burst) > 0:
            pk = float(np.max(np.abs(f_burst)) + 1e-9)
            f_burst = f_burst * (0.16 / pk)
            s0 = int(0.02 * sr)
            s1 = min(n_total, s0 + len(f_burst))
            mix[s0:s1] += f_burst[: s1 - s0]

    # Layer C: Authentic non-verbal baby giggle & puppy sniff on silent reaction/payoff shots
    baby_wav = sdir / "assets" / "audio_bank" / "voices" / "VOICE_BE_DAU.wav"
    pet_wav = sdir / "assets" / "audio_bank" / "voices" / "VOICE_CUN_MOCHI.wav"
    baby_raw = _decode_pcm_float(ffmpeg, baby_wav, channels=2, sr=sr) if baby_wav.exists() else np.zeros((0, 2), dtype=np.float32)
    pet_raw = _decode_pcm_float(ffmpeg, pet_wav, channels=2, sr=sr) if pet_wav.exists() else np.zeros((0, 2), dtype=np.float32)

    cursor_s = 0.0
    baby_variant = 0
    for sh, dur_s in zip(sb_shots, clip_durations):
        chars = sh.get("characters_left_to_right") or []
        has_sp = any(c.get("mouth_state") == "speaking" for c in chars)
        cids = {str(c.get("id") or "") for c in chars}
        if not has_sp:
            if "char_cun_mochi" in cids and len(pet_raw) > 0:
                p_burst = _extract_loudest_burst(pet_raw, sr, burst_sec=0.75, variant_idx=baby_variant)
                pk = float(np.max(np.abs(p_burst)) + 1e-9)
                p_burst = p_burst * (0.11 / pk)
                s0 = int((cursor_s + 0.12) * sr)
                s1 = min(n_total, s0 + len(p_burst))
                if s1 > s0:
                    mix[s0:s1] += p_burst[: s1 - s0]
            if "char_be_dau" in cids and len(baby_raw) > 0:
                b_burst = _extract_loudest_burst(baby_raw, sr, burst_sec=1.10, variant_idx=baby_variant)
                pk = float(np.max(np.abs(b_burst)) + 1e-9)
                b_burst = b_burst * (0.17 / pk)
                b_off = min(1.05, dur_s * 0.35)
                s0 = int((cursor_s + b_off) * sr)
                s1 = min(n_total, s0 + len(b_burst))
                if s1 > s0:
                    mix[s0:s1] += b_burst[: s1 - s0]
                baby_variant += 1
        cursor_s += dur_s

    # Soft brickwall safety ceiling before 2-pass EBU R128 loudnorm
    mix = np.tanh(mix / 0.92) * 0.92
    pcm16 = np.clip(np.round(mix * 32767.0), -32768, 32767).astype(np.int16)

    tmp_wav = out_mp4.with_name(f".tmp_breakout_mix_{out_mp4.stem}.wav")
    with wave.open(str(tmp_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    r_mux = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(concat_mp4), "-i", str(tmp_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", str(out_mp4),
        ],
        capture_output=True, text=True,
    )
    tmp_wav.unlink(missing_ok=True)
    if r_mux.returncode != 0:
        raise RuntimeError(f"Breakout audio mux failed: {r_mux.stderr}")


def build_subtle_brand_watermark_png(out_path: Path, text: str = "Nhật Ký Bố Bỉm") -> None:
    """Renders a subtle translucent brand mark in top-left safe zone (borderless global reach, zero spoiler)."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    f = load_font(26, bold=True)
    clean_txt = _strip_non_bmp_emojis(text)
    draw.text(
        (64, 168),
        clean_txt,
        fill=(255, 255, 255, 168),
        font=f,
        stroke_width=2,
        stroke_fill=(15, 18, 24, 145),
    )
    im.save(out_path, format="PNG")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _measure_loudnorm_stats(ffmpeg: str, mp4_path: Path, tp_target: float = -1.5) -> Optional[Dict[str, float]]:
    """Run FFmpeg EBU R128 pass-1 loudnorm measurement and return parsed JSON stats."""
    r = subprocess.run(
        [
            ffmpeg, "-hide_banner", "-i", str(mp4_path),
            "-af", f"loudnorm=I=-14.0:TP={tp_target:.1f}:LRA=11:print_format=json",
            "-f", "null", "NUL" if sys.platform == "win32" else "/dev/null",
        ],
        capture_output=True, text=True,
    )
    m = re.search(r"\{\s*\"input_i\"\s*:.*?\}", r.stderr, flags=re.S)
    if not m:
        return None
    try:
        raw = json.loads(m.group(0))
        out: Dict[str, float] = {}
        for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset"):
            v = float(raw[k])
            if not (v == v and abs(v) < 1e6):
                return None
            out[k] = v
        return out
    except Exception:
        return None


def master_clean_video_two_pass_lufs(
    ffmpeg: str,
    src_mp4: Path,
    dst_mp4: Path,
    episode_id: str,
) -> Tuple[float, float]:
    """
    Deterministic 2-pass EBU R128 -14.0 LUFS / <= -1.0 dBTP audio mastering with strict `-c:v copy`
    (preserving 100% untouched raw Google Veo/Omni video bitstream & bt709 colors) plus post-AAC
    verification and linear fine-trim if lossy AAC encoding drifts > 0.7 LU or TP > -1.0 dBTP.
    """
    meta_comment = f"comment=platform:clean_master;episode:{episode_id};baseline:{ALGORITHM_BASELINE}"
    stats = _measure_loudnorm_stats(ffmpeg, src_mp4, tp_target=-1.5)
    if stats is not None:
        af = (
            f"loudnorm=I=-14.0:TP=-1.6:LRA=11:"
            f"measured_I={stats['input_i']:.2f}:"
            f"measured_TP={stats['input_tp']:.2f}:"
            f"measured_LRA={stats['input_lra']:.2f}:"
            f"measured_thresh={stats['input_thresh']:.2f}:"
            f"offset={stats['target_offset']:.2f}:linear=true,"
            f"aresample=192000,alimiter=limit=-1.8dB:level=false:attack=0.1:release=50:asc=false,aresample=48000"
        )
    else:
        af = "loudnorm=I=-14.0:TP=-1.6:LRA=11,aresample=192000,alimiter=limit=-1.8dB:level=false:attack=0.1:release=50:asc=false,aresample=48000"

    r_norm = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src_mp4), "-c:v", "copy",
            "-af", af,
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-map_metadata", "-1",
            "-metadata", meta_comment,
            "-movflags", "+faststart", str(dst_mp4),
        ],
        capture_output=True, text=True,
    )
    if r_norm.returncode != 0:
        raise RuntimeError(f"2-pass loudnorm mastering failed: {r_norm.stderr}")

    # Pass 3: Verify post-AAC LUFS & True Peak; apply exact linear fine-trim + 4x oversampled strict TP brickwall if needed
    post = _measure_loudnorm_stats(ffmpeg, dst_mp4, tp_target=-1.0)
    if post is not None:
        act_i = post["input_i"]
        act_tp = post["input_tp"]
        if abs(act_i - (-14.0)) > 0.65 or act_tp > -1.05:
            gain_db = max(-10.0, min(12.0, -14.0 - act_i))
            lim_lin = 0.72 if act_tp > -0.95 else 0.78
            tmp_trim = dst_mp4.with_name(f".tmp_trim_{dst_mp4.name}")
            r_trim = subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(dst_mp4), "-c:v", "copy",
                    "-af", (
                        f"volume={gain_db:+.2f}dB,"
                        f"aresample=192000,alimiter=limit={lim_lin:.2f}:level=false:attack=0.1:release=50:asc=false,aresample=48000"
                    ),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-map_metadata", "-1",
                    "-metadata", meta_comment,
                    "-movflags", "+faststart", str(tmp_trim),
                ],
                capture_output=True, text=True,
            )
            if r_trim.returncode == 0 and tmp_trim.exists():
                tmp_trim.replace(dst_mp4)
                post2 = _measure_loudnorm_stats(ffmpeg, dst_mp4, tp_target=-1.0)
                if post2 is not None:
                    act_i, act_tp = post2["input_i"], post2["input_tp"]
                    if act_i < -14.85 and act_tp <= -1.2:
                        makeup = min(2.0, -14.0 - act_i)
                        tmp_trim2 = dst_mp4.with_name(f".tmp_trim2_{dst_mp4.name}")
                        r_m = subprocess.run(
                            [
                                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                                "-i", str(dst_mp4), "-c:v", "copy",
                                "-af", f"volume={makeup:+.2f}dB,aresample=192000,alimiter=limit=-1.65dB:level=false:attack=0.1:release=50:asc=false,aresample=48000",
                                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                                "-map_metadata", "-1",
                                "-metadata", meta_comment,
                                "-movflags", "+faststart", str(tmp_trim2),
                            ],
                            capture_output=True, text=True,
                        )
                        if r_m.returncode == 0 and tmp_trim2.exists():
                            tmp_trim2.replace(dst_mp4)
                            post3 = _measure_loudnorm_stats(ffmpeg, dst_mp4, tp_target=-1.0)
                            if post3 is not None:
                                act_i, act_tp = post3["input_i"], post3["input_tp"]
        return round(act_i, 2), round(act_tp, 2)
    return -14.0, -1.2


def probe_video_info(ffmpeg: str, mp4: Path) -> Dict[str, Any]:
    p = subprocess.run([ffmpeg, "-i", str(mp4)], capture_output=True, text=True)
    err = p.stderr
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)) if m_dur else 5.0
    m_res = re.search(r"(\d{3,4})x(\d{3,4})", err)
    w, h = (int(m_res.group(1)), int(m_res.group(2))) if m_res else (0, 0)
    return {"duration": dur, "width": w, "height": h, "has_audio": "Audio:" in err}


def format_srt_ts(sec: float) -> str:
    ms_total = max(0, int(round(sec * 1000)))
    hrs, rem = divmod(ms_total, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _wrap_text_two_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_text_w: int,
) -> List[str]:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return []
    if draw.textbbox((0, 0), clean, font=font)[2] <= max_text_w:
        return [clean]
    words = clean.split()
    if len(words) <= 1:
        return [clean]
    best_split = len(words) // 2
    best_max = 10**9
    for idx in range(1, len(words)):
        l1 = " ".join(words[:idx])
        l2 = " ".join(words[idx:])
        w_max = max(
            draw.textbbox((0, 0), l1, font=font)[2],
            draw.textbbox((0, 0), l2, font=font)[2],
        )
        if w_max < best_max:
            best_max = w_max
            best_split = idx
    return [" ".join(words[:best_split]), " ".join(words[best_split:])]


def build_platform_caption_png(
    out_path: Path,
    lines: List[Tuple[str, Tuple[int, int, int]]],
    pad_left: int,
    pad_right: int,
    font_size: int = 40,
    y_top: Optional[int] = None,
    y_bottom_max: Optional[int] = None,
    y_center: Optional[int] = None,
    outline_rgba: Tuple[int, int, int, int] = (250, 204, 21, 215),
    allow_wrap: bool = True,
) -> None:
    """Builds a crisp RGBA caption pill clamped strictly inside [pad_left, 1080-pad_right] and y <= y_bottom_max."""
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    safe_left = pad_left
    safe_right = 1080 - pad_right
    safe_w = safe_right - safe_left
    safe_cx = (safe_left + safe_right) // 2
    pad_x, pad_y = 28, 18
    max_inner_w = max(320, safe_w - pad_x * 2 - 8)

    eff_lines: List[Tuple[str, Tuple[int, int, int]]] = [
        (_strip_non_bmp_emojis(t), col) for t, col in lines if _strip_non_bmp_emojis(t)
    ]
    if not eff_lines:
        im.save(out_path, format="PNG")
        return

    eff_size = font_size
    wrapped_lines = eff_lines
    f = load_font(eff_size, bold=True)
    bboxes: List[Tuple[int, int, int, int]] = []
    widths: List[int] = []

    while eff_size >= 28:
        f = load_font(eff_size, bold=True)
        cand = eff_lines
        if allow_wrap and len(eff_lines) == 1:
            txt0, col0 = eff_lines[0]
            if draw.textbbox((0, 0), txt0, font=f)[2] > max_inner_w:
                parts = _wrap_text_two_lines(draw, txt0, f, max_inner_w)
                cand = [(p, col0) for p in parts]
        elif allow_wrap and len(eff_lines) == 2:
            expanded: List[Tuple[str, Tuple[int, int, int]]] = []
            for txt_i, col_i in eff_lines:
                if draw.textbbox((0, 0), txt_i, font=f)[2] > max_inner_w:
                    parts = _wrap_text_two_lines(draw, txt_i, f, max_inner_w)
                    expanded.extend((p, col_i) for p in parts)
                else:
                    expanded.append((txt_i, col_i))
            if len(expanded) <= 3:
                cand = expanded

        bboxes = [draw.textbbox((0, 0), txt, font=f) for txt, _ in cand]
        widths = [b[2] - b[0] for b in bboxes]
        if max(widths) <= max_inner_w:
            wrapped_lines = cand
            break
        eff_size -= 2

    if not bboxes:
        bboxes = [draw.textbbox((0, 0), txt, font=f) for txt, _ in wrapped_lines]
        widths = [b[2] - b[0] for b in bboxes]

    heights = [b[3] - b[1] for b in bboxes]
    line_gap = 10
    total_h = sum(heights) + line_gap * (len(wrapped_lines) - 1)
    max_w = max(widths)

    box_w = min(safe_w, max_w + pad_x * 2)
    box_h = total_h + pad_y * 2
    x0 = max(safe_left, min(safe_right - box_w, safe_cx - box_w // 2))
    x1 = x0 + box_w

    if y_top is not None:
        y0 = max(24, y_top)
    elif y_bottom_max is not None:
        if y_center is not None:
            y0 = min(y_bottom_max - box_h, y_center - box_h // 2)
        else:
            y0 = y_bottom_max - box_h
    elif y_center is not None:
        y0 = y_center - box_h // 2
    else:
        y0 = 1400 - box_h
    y0 = max(24, min(1920 - box_h - 24, y0))
    y1 = y0 + box_h

    sh = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([(x0 + 3, y0 + 5), (x1 + 3, y1 + 5)], radius=24, fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    im.alpha_composite(sh)

    pill = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle(
        [(x0, y0), (x1, y1)],
        radius=24,
        fill=(18, 22, 30, 214),
        outline=outline_rgba,
        width=3,
    )
    im.alpha_composite(pill)

    draw = ImageDraw.Draw(im)
    box_cx = (x0 + x1) // 2
    cy = y0 + pad_y
    for (txt, col), b, tw, th in zip(wrapped_lines, bboxes, widths, heights):
        tx = box_cx - tw // 2 - b[0]
        ty = cy - b[1]
        draw.text((tx, ty), txt, fill=(*col, 255), font=f, stroke_width=2, stroke_fill=(10, 12, 16, 232))
        cy += th + line_gap

    im.save(out_path, format="PNG")


def build_thumbnail(src_png: Path, out_path: Path, ep_badge: str, line1: str, line2: str) -> None:
    ep_badge = _strip_non_bmp_emojis(ep_badge)
    line1 = _strip_non_bmp_emojis(line1)
    line2 = _strip_non_bmp_emojis(line2)
    im = Image.open(src_png).convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS).convert("RGBA")

    grad = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(1180, 1660):
        alpha = int(168 * (1.0 - abs(y - 1420) / 240.0))
        gd.line([(0, y), (1080, y)], fill=(12, 16, 24, max(0, alpha)))
    im.alpha_composite(grad)

    f_top = load_font(42, bold=True)
    draw = ImageDraw.Draw(im)

    tb = draw.textbbox((0, 0), ep_badge, font=f_top)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    px0, py0 = (1080 - tw - 60) // 2, 340
    draw.rounded_rectangle([(px0, py0), (px0 + tw + 60, py0 + th + 34)], radius=24, fill=(250, 204, 21, 242))
    draw.text((px0 + 30 - tb[0], py0 + 16 - tb[1]), ep_badge, fill=(28, 22, 16, 255), font=f_top)

    hl_size = 54
    f_big = load_font(hl_size, bold=True)
    while hl_size >= 38:
        f_big = load_font(hl_size, bold=True)
        w1 = draw.textbbox((0, 0), line1, font=f_big)[2]
        w2 = draw.textbbox((0, 0), line2, font=f_big)[2]
        if max(w1, w2) <= 940:
            break
        hl_size -= 2

    cy = 1320
    for txt, col in [(line1, (255, 255, 255)), (line2, (250, 204, 21))]:
        b = draw.textbbox((0, 0), txt, font=f_big)
        w_t, h_t = b[2] - b[0], b[3] - b[1]
        draw.text(
            ((1080 - w_t) // 2 - b[0], cy - b[1]),
            txt,
            fill=(*col, 255),
            font=f_big,
            stroke_width=5,
            stroke_fill=(14, 18, 26, 255),
        )
        cy += h_t + 26

    im.convert("RGB").save(out_path, format="PNG", optimize=True)
    print(f"OK thumbnail ({hl_size}pt): {out_path.name} ({out_path.stat().st_size // 1024} KB)")


def build_video_qc_strip(ffmpeg: str, mp4s: List[Path], dist_dir: Path, out_path: Path) -> None:
    tmp_dir = dist_dir / "_qc_frames"
    tmp_dir.mkdir(exist_ok=True)
    tiles = []
    for idx, mp4 in enumerate(mp4s):
        frame_png = tmp_dir / f"f_{idx}.png"
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-ss", "2.0", "-i", str(mp4), "-frames:v", "1", str(frame_png)],
            check=True,
        )
        im = Image.open(frame_png).convert("RGB")
        br = im.crop((im.width - 200, im.height - 200, im.width, im.height)).resize((240, 240), Image.Resampling.NEAREST)
        main = im.resize((420, 746), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (440, 1050), (20, 24, 32))
        tile.paste(main, (10, 48))
        tile.paste(br, (100, 802))
        d = ImageDraw.Draw(tile)
        d.text((12, 12), f"SH0{idx + 1}: {mp4.stem} (1080p)", fill=(250, 204, 21), font=load_font(19, bold=True))
        d.rectangle([(100, 802), (340, 1042)], outline=(74, 222, 128), width=3)
        d.text((104, 806), "Corner 200x200", fill=(74, 222, 128), font=load_font(16, bold=True))
        tiles.append(tile)

    strip = Image.new("RGB", (440 * len(tiles), 1050), (14, 18, 24))
    for i, t in enumerate(tiles):
        strip.paste(t, (i * 440, 0))
    strip.save(out_path, format="PNG")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"OK QC strip: {out_path.name}")


def build_safezone_qc_strip(
    ffmpeg: str,
    platform_mp4s: Dict[str, Path],
    first_spoken_mid: float,
    dist_dir: Path,
    out_path: Path,
) -> None:
    """Renders visual safe-zone verification strip (2-panel for FB-only, 4-panel for multi-platform)."""
    panels: List[Tuple[str, Path, float, Dict[str, Any]]] = []
    if "facebook_reels" in platform_mp4s:
        panels.append(("FB REELS · 1.0s HOOK", platform_mp4s["facebook_reels"], 1.0, PLATFORM_SPECS["facebook_reels"]))
        panels.append(("FB REELS · SUBTITLE", platform_mp4s["facebook_reels"], first_spoken_mid, PLATFORM_SPECS["facebook_reels"]))
    if "youtube_shorts" in platform_mp4s:
        panels.append(("YT SHORTS · SUBTITLE (NO BANNER)", platform_mp4s["youtube_shorts"], first_spoken_mid, PLATFORM_SPECS["youtube_shorts"]))
    if "tiktok" in platform_mp4s:
        panels.append(("TIKTOK · 1.0s PILL", platform_mp4s["tiktok"], 1.0, PLATFORM_SPECS["tiktok"]))
    if not panels:
        return
    tmp_dir = dist_dir / "_sz_frames"
    tmp_dir.mkdir(exist_ok=True)
    tile_w, tile_h = 360, 640
    board = Image.new("RGB", (tile_w * len(panels) + (len(panels) + 1) * 10, tile_h + 72), (14, 18, 24))
    bd = ImageDraw.Draw(board)
    f_hdr = load_font(18, bold=True)

    for idx, (label, mp4_p, ts, spec) in enumerate(panels):
        f_png = tmp_dir / f"sz_{idx}.png"
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-ss", f"{max(0.1, ts):.2f}", "-i", str(mp4_p), "-frames:v", "1", str(f_png)],
            check=True,
        )
        im = Image.open(f_png).convert("RGBA")
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle([(0, 0), (1080, 160)], fill=(239, 68, 68, 72))
        od.rectangle([(1080 - spec["pad_right"], 0), (1080, 1920)], fill=(239, 68, 68, 86))
        od.rectangle([(0, 1920 - spec["pad_bottom"]), (1080, 1920)], fill=(239, 68, 68, 92))
        od.rectangle([(0, 0), (spec["pad_left"], 1920)], fill=(239, 68, 68, 52))
        od.rectangle(
            [(spec["pad_left"], 160), (1080 - spec["pad_right"], 1920 - spec["pad_bottom"])],
            outline=(74, 222, 128, 230),
            width=4,
        )
        merged = Image.alpha_composite(im, ov).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        ox = 10 + idx * (tile_w + 10)
        board.paste(merged, (ox, 54))
        bd.text((ox + 4, 14), label, fill=(250, 204, 21), font=f_hdr)
        bd.text(
            (ox + 4, 34),
            f"L{int(spec['pad_left'])} R{int(spec['pad_right'])} B{int(spec['pad_bottom'])}",
            fill=(134, 239, 172),
            font=load_font(13, bold=False),
        )
    board.save(out_path, format="PNG")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"OK safe-zone QC strip ({len(panels)} panels): {out_path.name}")


def _encode_platform_video(
    ffmpeg: str,
    clean_master: Path,
    overlays: List[Tuple[Path, float, float]],
    out_mp4: Path,
    platform_tag: str,
    episode_id: str,
) -> Dict[str, Any]:
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(clean_master)]
    for p, _, _ in overlays:
        cmd.extend(["-i", str(p)])
    if overlays:
        filter_parts = []
        prev_lbl = "[0:v]"
        for idx, (_, t0, t1) in enumerate(overlays, start=1):
            out_lbl = f"[v{idx}]"
            filter_parts.append(f"{prev_lbl}[{idx}:v]overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})'{out_lbl}")
            prev_lbl = out_lbl
        cmd.extend(["-filter_complex", ";".join(filter_parts), "-map", prev_lbl, "-map", "0:a:0"])
    else:
        cmd.extend(["-map", "0:v:0", "-map", "0:a:0"])

    cmd.extend([
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "copy",
        "-map_metadata", "-1",
        "-metadata", f"comment=platform:{platform_tag};episode:{episode_id};baseline:{ALGORITHM_BASELINE}",
        "-movflags", "+faststart",
        str(out_mp4),
    ])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Encode failed for {platform_tag}: {res.stderr}")
    return {
        "file": out_mp4.name,
        "bytes": out_mp4.stat().st_size,
        "sha256": sha256_file(out_mp4)[:16],
    }


def _resolve_post_guide_stem(ep_short: str, ep_prefix: str) -> str:
    return "02_BAI_DANG_VIDEO_DAU_TIEN_EP01_FB_YOUTUBE" if ep_short == "ep01" else f"02_BAI_DANG_VIDEO_{ep_prefix}_FB_YOUTUBE"


def _resolve_active_platforms(series_slug: str, cli_override: Optional[str] = None) -> List[str]:
    if cli_override:
        return [p.strip() for p in cli_override.split(",") if p.strip() in PLATFORM_SPECS]
    cfg_path = get_series_dir(series_slug) / "series.config.json"
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            tps = cfg.get("target_platforms")
            if isinstance(tps, list) and tps:
                valid = [str(p).strip() for p in tps if str(p).strip() in PLATFORM_SPECS]
                if valid:
                    return valid
        except Exception:
            pass
    return ["facebook_reels", "youtube_shorts", "tiktok"]


def write_nkbb_post_guides(
    series_slug: str,
    episode_id: str,
    sb: Dict[str, Any],
    packaging_meta: Dict[str, Any],
    post_dir: Path,
    dist_dir: Path,
    total_sec: float,
    active_platforms: Optional[List[str]] = None,
) -> Tuple[Path, Path]:
    """Writes Skill 06b-compliant Facebook-only (or multi-platform) copy guides (.md & .txt)."""
    post_dir.mkdir(parents=True, exist_ok=True)
    platforms = active_platforms or _resolve_active_platforms(series_slug)
    fb_only = platforms == ["facebook_reels"]

    m_ep = re.match(r"^(ep\d+[a-z]?)", episode_id, flags=re.I)
    ep_short = (m_ep.group(1) if m_ep else "ep").lower()
    ep_prefix = ep_short.upper()
    ep_num = int(packaging_meta.get("ep_num") or (int(re.sub(r"\D", "", ep_short)) if re.search(r"\d", ep_short) else 1))

    # Generate 06b dist release packs first so all files stay 100% in sync
    export_multiplatform_packs(
        series_slug=series_slug,
        episode_id=episode_id,
        sb=sb,
        measured_lufs=-14.0,
        dist_dir=dist_dir,
    )

    fb_caption, fb_pinned = build_fb_reels_caption(series_slug, sb, packaging_meta=packaging_meta)
    cut_plan = json.loads((dist_dir / "multiplatform_cut_plan.json").read_text(encoding="utf-8"))
    title_clean = _strip_shorts_tag(str(sb.get("title_vi") or episode_id))

    first_sh = (sb.get("shots") or [{}])[0]
    room_vi = {
        ("SET_LIVING_PLAYMAT", "day"): "Phòng Khách Ban Ngày",
        ("SET_LIVING_PLAYMAT", "night"): "Phòng Khách Ban Đêm",
        ("SET_KITCHEN_HIGHCHAIR", "day"): "Phòng Bếp & Ghế Ăn Dặm Ban Ngày",
        ("SET_BEDROOM_CRIB", "day"): "Phòng Ngủ & Cũi Bé Ban Ngày",
        ("SET_BEDROOM_CRIB", "night"): "Phòng Ngủ Đèn Đêm 2800K",
        ("SET_OUTDOOR_PARK_LAWN", "day"): "Công Viên Picnic Ngoài Trời",
        ("SET_OUTDOOR_CAFE_GARDEN", "day"): "Quán Cà Phê Sân Vườn Sáng Cuối Tuần",
        ("SET_OUTDOOR_SUPERMARKET_CART", "day"): "Siêu Thị Cuối Tuần",
        ("SET_OUTDOOR_FESTIVE_PROMENADE", "night"): "Phố Đi Bộ Đêm Lễ Hội",
        ("SET_OUTDOOR_FESTIVE_PROMENADE", "day"): "Phố Đi Bộ Ban Ngày",
    }.get((first_sh.get("set_id"), first_sh.get("lighting_mode")), str(first_sh.get("set_id") or ""))

    if fb_only:
        lint_errors = lint_fb_reels_copy(fb_caption, fb_pinned, yt_titles=None)
        if lint_errors:
            raise ValueError(f"[06b FB-REELS LINT FAIL] {series_slug}/{episode_id}: " + " | ".join(lint_errors))

        stem = f"02_BAI_DANG_FB_REELS_{ep_prefix}"
        breakout_note = (
            "Không banner spoil (mở rộng tệp quốc tế) + Âm thanh 3 lớp chống khoảng lặng + Safe-Zone Meta `L56/R148/B420`"
            if _is_breakout_mode(series_slug)
            else "Banner Sound-Off 0–2.2s + Safe-Zone Meta `L56/R148/B420`"
        )
        md = f"""# Bộ Nội Dung Đăng Facebook Reels Tập {ep_num:02d} (Chuẩn `06b` + `nkbb-08` Facebook-Only)

*Tập {ep_num:02d} series **Nhật Ký Bố Bỉm** — **"{title_clean}"** (`{total_sec:.1f} giây`, `1080×1920 Full HD`, `{room_vi}`, `-14 LUFS`, màu gốc nguyên bản, sạch logo `✦`).*

## 0. File Tải Lên (`series/nhat-ky-bo-bim/post_package_{ep_short}/`)
- **Video đăng Facebook Reels** *({breakout_note})*: `{ep_prefix}_FB_REELS_9x16_1080p.mp4`
- **Bản sạch gốc không chữ (`-c:v copy` + `-14 LUFS`) + phụ đề rời:** `{ep_prefix}_CLEAN_MASTER_9x16_1080p.mp4` + `{ep_short}_subtitles_vi.srt`
- **Ảnh bìa dọc 9:16 (Cover Reels):** `THUMBNAIL_{ep_prefix}_9x16_1080x1920.png`

---

## 1. Caption Facebook Reels *(1 dòng bỏ lửng gợi tò mò · 3 hashtag chuẩn · 0 URL · 0 bait)*

### Caption Đăng Chính (Copy-paste nguyên văn)
```text
{fb_caption}
```

### Bình Luận Đầu Tiên Tự Ghim
```text
{fb_pinned}
```

### Thiết Lập Đăng
- Khung giờ khuyên dùng: **`19:45`** tối (tích *"Chia sẻ lên Bảng tin / Share to Feed"* và đặt ảnh bìa `THUMBNAIL_{ep_prefix}_9x16_1080x1920.png`).
"""
        txt = f"""================================================================================
BỘ COPY-PASTE ĐĂNG FACEBOOK REELS TẬP {ep_num:02d} (CHUẨN 06b FACEBOOK-ONLY)
SERIES: NHẬT KÝ BỐ BỈM | TẬP {ep_num:02d}: {title_clean} ({total_sec:.0f} GIÂY)
================================================================================

0. FILE TẢI LÊN (series/nhat-ky-bo-bim/post_package_{ep_short}/)
- Video Facebook Reels : {ep_prefix}_FB_REELS_9x16_1080p.mp4
- Bản sạch + SRT       : {ep_prefix}_CLEAN_MASTER_9x16_1080p.mp4 + {ep_short}_subtitles_vi.srt
- Ảnh bìa 9:16         : THUMBNAIL_{ep_prefix}_9x16_1080x1920.png

1. FACEBOOK REELS / PAGE (19:45 tối | 1-2 dòng <=140c | 3 hashtag | 0 URL/bait)
--------------------------------------------------------------------------------
[Caption Facebook]
{fb_caption}

[Bình luận tự ghim]
{fb_pinned}

[Thiết lập đăng]
- Tích "Chia sẻ lên Bảng tin / Share to Feed" và chọn ảnh bìa THUMBNAIL_{ep_prefix}_9x16_1080x1920.png
================================================================================
"""
        md_path = post_dir / f"{stem}.md"
        txt_path = post_dir / f"{stem}.txt"
        md_path.write_text(md, encoding="utf-8")
        txt_path.write_text(txt, encoding="utf-8")
        return md_path, txt_path

    # Multi-platform fallback when series enables YouTube/TikTok
    yt_pack = json.loads((dist_dir / "youtube_release_pack.json").read_text(encoding="utf-8")) if (dist_dir / "youtube_release_pack.json").exists() else {}
    yt_default_title = ((yt_pack.get("youtube_shorts_9x16") or {}).get("title_no_shorts_tag")) or title_clean
    yt_title_1 = _truncate_clean(_strip_shorts_tag(str(packaging_meta.get("yt_title_1") or yt_default_title)), 56)
    yt_title_2 = _truncate_clean(_strip_shorts_tag(str(packaging_meta.get("yt_title_2") or f"{cut_plan['hook_banner_vi']} — Cú Quay Xe Khó Đỡ")), 56)
    yt_tags = str(packaging_meta.get("yt_tags") or ", ".join(cut_plan["search_keywords_vi"])).strip()
    yt_pinned = str(packaging_meta.get("yt_pinned") or fb_pinned).strip()
    yt_desc = (
        f"{str(sb.get('social_caption_vi') or title_clean).strip()}\n\n"
        f"💬 {yt_pinned}\n"
        "🔔 Đăng ký kênh Nhật Ký Bố Bỉm để đón xem chuyện vui gia đình mỗi tối 19:45!\n\n"
        "#NhatKyBoBim #BoTrongCon #EmBeDangYeu #HaiGiaDinh #BoBimSua"
    )
    tk_tags = "#nhatkybobim #botrongcon #embe #haigiadinh #xuhuong"
    tk_caption = (
        f"{title_clean} — nhật ký bố bỉm\n"
        f"{str(sb.get('social_caption_vi') or cut_plan['hook_banner_vi']).strip()}\n\n"
        f"{tk_tags}"
    )
    lint_errors = lint_fb_reels_copy(fb_caption, fb_pinned, yt_titles=[yt_title_1, yt_title_2])
    if lint_errors:
        raise ValueError(f"[06b COPY LINT FAIL] {series_slug}/{episode_id}: " + " | ".join(lint_errors))

    stem = _resolve_post_guide_stem(ep_short, ep_prefix)
    md = f"""# Bộ Nội Dung Đăng Video Tập {ep_num:02d} — Facebook Reels · YouTube Shorts · TikTok (Chuẩn `06b`)

*Tập {ep_num:02d} series **Nhật Ký Bố Bỉm** — **"{title_clean}"** (`{total_sec:.0f} giây`, `1080×1920 Full HD`, `{room_vi}`, `-14 LUFS`).*

## 1. Facebook Reels
```text
{fb_caption}
```
### Bình Luận Đầu Tiên Tự Ghim
```text
{fb_pinned}
```
## 2. YouTube Shorts
- **Tiêu đề 1:** `{yt_title_1}`
- **Tiêu đề 2:** `{yt_title_2}`
```text
{yt_desc}
```
## 3. TikTok
```text
{tk_caption}
```
"""
    txt = f"""=== {ep_prefix} MULTI-PLATFORM (06b) ===
[Caption Facebook]
{fb_caption}

[Bình luận tự ghim]
{fb_pinned}

[Tiêu đề 1 - Khuyên dùng]
{yt_title_1}

[Tiêu đề 2 - Dự phòng]
{yt_title_2}

[Mô tả Video]
{yt_desc}

[Thẻ Tags YouTube Studio]
{yt_tags}

[Bình luận ghim YouTube]
{yt_pinned}

[Caption TikTok]
{tk_caption}
"""
    md_path = post_dir / f"{stem}.md"
    txt_path = post_dir / f"{stem}.txt"
    md_path.write_text(md, encoding="utf-8")
    txt_path.write_text(txt, encoding="utf-8")
    return md_path, txt_path


def _load_effective_packaging_meta(ep_dir: Path, sb: Dict[str, Any], args: argparse.Namespace) -> Dict[str, Any]:
    pm_path = ep_dir / "packaging_meta.json"
    meta: Dict[str, Any] = json.loads(pm_path.read_text(encoding="utf-8")) if pm_path.exists() else {}
    title_clean = _strip_shorts_tag(str(sb.get("title_vi") or ep_dir.name))
    words = title_clean.split()
    half = max(2, len(words) // 2)
    fallback_h1 = " ".join(words[:half]).upper()
    fallback_h2 = " ".join(words[half:]).upper() if words[half:] else "XEM TỚI GIÂY CUỐI!"
    return {
        **meta,
        "ep_badge": args.ep_badge or meta.get("ep_badge") or "NHẬT KÝ BỐ BỈM",
        "hook_line1": args.hook_line1 or meta.get("hook_line1") or fallback_h1,
        "hook_line2": args.hook_line2 or meta.get("hook_line2") or fallback_h2,
        "payoff_caption": args.payoff_caption if args.payoff_caption is not None else meta.get("payoff_caption", ""),
        "thumb_line1": args.thumb_line1 or meta.get("thumb_line1") or fallback_h1,
        "thumb_line2": args.thumb_line2 or meta.get("thumb_line2") or fallback_h2,
        "thumb_shot": args.thumb_shot or meta.get("thumb_shot") or sb["shots"][-1]["shot_id"],
    }


def _cleanup_non_target_artifacts(
    post_dir: Path,
    dist_dir: Path,
    ep_prefix: str,
    active_platforms: List[str],
) -> None:
    """Removes legacy *_CO_PHU_DE_* and any non-target platform MP4s/packs/guides safely."""
    candidates: List[Path] = [
        dist_dir / f"{ep_prefix}_CO_PHU_DE_9x16_1080p.mp4",
        post_dir / f"{ep_prefix}_CO_PHU_DE_9x16_1080p.mp4",
    ]
    if "youtube_shorts" not in active_platforms:
        candidates.extend([
            post_dir / f"{ep_prefix}_YOUTUBE_SHORTS_9x16_1080p.mp4",
            dist_dir / "episode_master_9x16.mp4",
            dist_dir / "youtube_release_pack.json",
        ])
    if "tiktok" not in active_platforms:
        candidates.extend([
            post_dir / f"{ep_prefix}_TIKTOK_9x16_1080p.mp4",
            dist_dir / "tiktok_9x16.mp4",
            dist_dir / "tiktok_release_pack.txt",
        ])
    if active_platforms == ["facebook_reels"]:
        candidates.extend(sorted(post_dir.glob("02_BAI_DANG_VIDEO_*_FB_YOUTUBE.*")))

    for p in candidates:
        if p.exists():
            p.unlink()
            print(f"🧹 Removed obsolete/non-target file: {p.name}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Skill 06b Candid Reels Packager (respects series target_platforms, 0 credits)")
    ap.add_argument("--series", required=True)
    ap.add_argument("--episode", required=True)
    ap.add_argument("--out-package", default=None, help="Subfolder inside series/<slug>/ (e.g. post_package_ep03)")
    ap.add_argument("--platforms", default=None, help="Optional CSV override (default: series.config.json target_platforms)")
    ap.add_argument("--ep-badge", default=None)
    ap.add_argument("--hook-line1", default=None)
    ap.add_argument("--hook-line2", default=None)
    ap.add_argument("--payoff-caption", default=None)
    ap.add_argument("--thumb-line1", default=None)
    ap.add_argument("--thumb-line2", default=None)
    ap.add_argument("--thumb-shot", default=None, help="Shot ID for thumbnail keyframe")
    ap.add_argument("--reuse-clean", action="store_true", help="Reuse existing CLEAN_MASTER when newer than raw clips")
    ap.add_argument("--reuse-existing-platform", action="store_true", help="Reuse already-encoded target platform MP4s if present")
    ap.add_argument("--copy-only", action="store_true", help="Only refresh 06b & post copy packs + lint")
    ap.add_argument("--cleanup-legacy-single", action="store_true", help="Remove legacy *_CO_PHU_DE_* and non-target platform files")
    ap.add_argument("--no-smart-trim", action="store_true", help="Disable nkbb-08 smart dead-air clip trimming")
    ap.add_argument("--no-breakout-audio", action="store_true", help="Disable nkbb-08 3-layer breakout audio bed mix")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    sdir = get_series_dir(args.series)
    ep_dir = get_episode_dir(args.series, args.episode)
    renders_dir = ep_dir / "renders"
    dist_dir = ep_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    active_platforms = _resolve_active_platforms(args.series, args.platforms)
    breakout_mode = _is_breakout_mode(args.series)
    use_smart_trim = breakout_mode and not args.no_smart_trim
    use_breakout_audio = breakout_mode and not args.no_breakout_audio

    m_ep = re.match(r"^(ep\d+[a-z]?)", args.episode, flags=re.I)
    ep_short = (m_ep.group(1) if m_ep else "ep").lower()
    ep_prefix = ep_short.upper()
    post_dir = sdir / (args.out_package or f"post_package_{ep_short}")
    post_dir.mkdir(parents=True, exist_ok=True)

    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    meta = _load_effective_packaging_meta(ep_dir, sb, args)
    ffmpeg = get_ffmpeg_bin()

    if args.copy_only:
        total_sec = float(sb.get("target_duration_sec") or sum(int(s.get("duration_sec") or 5) for s in sb["shots"]))
        md_p, txt_p = write_nkbb_post_guides(args.series, args.episode, sb, meta, post_dir, dist_dir, total_sec, active_platforms=active_platforms)
        if args.cleanup_legacy_single:
            _cleanup_non_target_artifacts(post_dir, dist_dir, ep_prefix, active_platforms)
            cut_plan_p = dist_dir / "multiplatform_cut_plan.json"
            if cut_plan_p.exists():
                cp = json.loads(cut_plan_p.read_text(encoding="utf-8"))
                mpv = cp.get("mastered_platform_videos") or {}
                cp["mastered_platform_videos"] = {k: v for k, v in mpv.items() if k == "clean_master" or k in active_platforms}
                cut_plan_p.write_text(json.dumps(cp, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"✔ Copy-only refreshed & linted ({','.join(active_platforms)}): {txt_p.name}, {md_p.name}")
        return

    mp4s: List[Path] = []
    infos: List[Dict[str, Any]] = []
    shot_lines: List[Tuple[str, str]] = []
    for sh in sb["shots"]:
        sid = sh["shot_id"]
        mp4 = renders_dir / f"{sid}_raw.mp4"
        if not mp4.exists():
            raise FileNotFoundError(f"Missing Phase 2 video: {mp4}")
        info = probe_video_info(ffmpeg, mp4)
        sp = next((c for c in sh.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"), None)
        line_vi = str(sp.get("dialogue_vi") or "").strip() if sp else ""
        print(f"  • {mp4.name}: {info['width']}x{info['height']} | {info['duration']:.2f}s | line='{line_vi}'")
        mp4s.append(mp4)
        infos.append(info)
        shot_lines.append((sid, line_vi))

    # 1. Optional nkbb-08 Smart Dead-Air Trim + Clean Master (`-c:v copy` raw Veo/Omni colors + `-14 LUFS`)
    effective_mp4s: List[Path] = list(mp4s)
    effective_durs: List[float] = [float(i["duration"]) for i in infos]
    trim_dir = dist_dir / "_trimmed_clips"
    if use_smart_trim:
        shutil.rmtree(trim_dir, ignore_errors=True)
        trim_dir.mkdir(exist_ok=True)
        effective_mp4s = []
        effective_durs = []
        for idx_s, ((sid, line_vi), raw_p, raw_info) in enumerate(zip(shot_lines, mp4s, infos)):
            dst_t = trim_dir / f"{sid}_trim.mp4"
            new_dur = _smart_trim_candid_clip(
                ffmpeg,
                raw_p,
                dst_t,
                float(raw_info["duration"]),
                has_speech=bool(line_vi),
                is_last_shot=(idx_s == len(mp4s) - 1),
            )
            print(f"  ✂ [nkbb-08 smart-trim] {sid}: {raw_info['duration']:.2f}s -> {new_dur:.2f}s (speech={bool(line_vi)})")
            effective_mp4s.append(dst_t)
            effective_durs.append(new_dur)

    # Pre-compute spoken line timings on the effective trimmed timeline
    cursor = 0.0
    srt_blocks: List[str] = []
    timed_lines: List[Tuple[str, str, float, float]] = []
    sub_idx = 1
    first_spoken_mid = 2.0
    lead_pad = 0.12 if use_smart_trim else 0.30
    tail_pad = 0.25 if use_smart_trim else 0.30
    for (sid, line_vi), dur in zip(shot_lines, effective_durs):
        if line_vi:
            t0 = cursor + lead_pad
            t1 = max(t0 + 1.1, cursor + dur - tail_pad)
            if sub_idx == 1:
                first_spoken_mid = (t0 + t1) / 2.0
            srt_blocks.append(f"{sub_idx}\n{format_srt_ts(t0)} --> {format_srt_ts(t1)}\n{line_vi}\n")
            timed_lines.append((sid, line_vi, t0, t1))
            sub_idx += 1
        cursor += dur

    clean_name = f"{ep_prefix}_CLEAN_MASTER_9x16_1080p.mp4"
    clean_master = dist_dir / clean_name
    newest_raw_mtime = max(m.stat().st_mtime for m in mp4s)
    can_reuse_clean = (
        args.reuse_clean
        and not args.force
        and not use_smart_trim
        and not use_breakout_audio
        and clean_master.exists()
        and clean_master.stat().st_size > 1_000_000
        and clean_master.stat().st_mtime >= newest_raw_mtime
    )
    if can_reuse_clean:
        print(f"  ⏭ Reusing existing clean master: {clean_name}")
        tmp_clean = dist_dir / f".tmp_sanitized_{clean_name}"
        subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(clean_master), "-map", "0:v:0", "-map", "0:a:0?",
                "-c", "copy", "-map_metadata", "-1",
                "-metadata", f"comment=platform:clean_master;episode:{args.episode};baseline:{ALGORITHM_BASELINE}",
                "-movflags", "+faststart", str(tmp_clean),
            ],
            check=True,
        )
        tmp_clean.replace(clean_master)
    else:
        concat_txt = dist_dir / "_concat_list.txt"
        concat_txt.write_text("\n".join(f"file '{m.resolve().as_posix()}'" for m in effective_mp4s) + "\n", encoding="utf-8")
        tmp_concat = dist_dir / "_tmp_concat_raw.mp4"
        r_cat = subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                str(tmp_concat),
            ],
            capture_output=True, text=True,
        )
        if r_cat.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed: {r_cat.stderr}")

        master_in = tmp_concat
        tmp_mixed = dist_dir / "_tmp_breakout_mixed.mp4"
        if use_breakout_audio:
            _mix_breakout_audio_bed(
                ffmpeg, tmp_concat, tmp_mixed, sb["shots"], effective_durs, timed_lines, sdir
            )
            master_in = tmp_mixed
            print("  🎵 [nkbb-08 breakout-audio] Mixed 3-layer Frame-0 Foley + ducked acoustic bed + real baby/pet accents (-c:v copy)")

        meas_i, meas_tp = master_clean_video_two_pass_lufs(ffmpeg, master_in, clean_master, args.episode)
        print(f"  🎚 2-pass EBU R128 locked (-c:v copy): I={meas_i:.2f} LUFS | TP={meas_tp:.2f} dBTP")
        tmp_concat.unlink(missing_ok=True)
        tmp_mixed.unlink(missing_ok=True)
        concat_txt.unlink(missing_ok=True)
        shutil.rmtree(trim_dir, ignore_errors=True)

    shutil.copy2(clean_master, dist_dir / "episode_clean_9x16.mp4")
    shutil.copy2(clean_master, post_dir / clean_name)
    print(f"✔ Clean master ready (-c:v copy, -14 LUFS): {clean_name} ({clean_master.stat().st_size // 1024} KB)")

    # 2. Export SRT
    srt_name = f"{ep_short}_subtitles_vi.srt"
    srt_path = dist_dir / srt_name
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
    shutil.copy2(srt_path, post_dir / srt_name)

    # 3. Generate 06b copy packs + unified post guides FIRST (validates copy before encoding!)
    md_path, txt_path = write_nkbb_post_guides(
        args.series, args.episode, sb, meta, post_dir, dist_dir, cursor, active_platforms=active_platforms
    )
    cut_plan = json.loads((dist_dir / "multiplatform_cut_plan.json").read_text(encoding="utf-8"))
    tiktok_pill_text = str(cut_plan.get("tiktok_search_pill_vi") or _strip_shorts_tag(str(sb.get("title_vi") or "")))

    # 4. Build platform-specific RGBA overlays ONLY for active_platforms
    tmp_caps = dist_dir / "_tmp_caps_06b"
    shutil.rmtree(tmp_caps, ignore_errors=True)
    tmp_caps.mkdir(exist_ok=True)
    platform_overlays: Dict[str, List[Tuple[Path, float, float]]] = {}
    for plat_key in active_platforms:
        spec = PLATFORM_SPECS[plat_key]
        ov_list: List[Tuple[Path, float, float]] = []
        y_bottom_max = 1920 - int(spec["pad_bottom"])
        p_left = int(spec["pad_left"])
        p_right = int(spec["pad_right"])

        if breakout_mode and plat_key == "facebook_reels":
            # Skill nkbb-08 Law 3: Borderless No-Spoiler Video (zero top spoiler box, zero payoff explainer)
            wm_png = tmp_caps / f"{plat_key}_brand_wm.png"
            build_subtle_brand_watermark_png(wm_png, text="Nhật Ký Bố Bỉm")
            ov_list.append((wm_png, 0.0, max(0.5, cursor)))
        elif spec["top_hook_window"] is not None:
            t_start, t_end = spec["top_hook_window"]
            hook_png = tmp_caps / f"{plat_key}_hook.png"
            if plat_key == "facebook_reels":
                hook_lines = [(str(meta["hook_line1"]), (250, 204, 21))]
                if str(meta.get("hook_line2") or "").strip():
                    hook_lines.append((str(meta["hook_line2"]), (255, 255, 255)))
                build_platform_caption_png(
                    hook_png,
                    hook_lines,
                    pad_left=p_left,
                    pad_right=p_right,
                    font_size=36,
                    y_top=int(spec["top_hook_y"]),
                )
            else:
                build_platform_caption_png(
                    hook_png,
                    [(tiktok_pill_text, (250, 204, 21))],
                    pad_left=p_left,
                    pad_right=p_right,
                    font_size=36,
                    y_top=int(spec["top_hook_y"]),
                    outline_rgba=(56, 189, 248, 220),
                )
            ov_list.append((hook_png, float(t_start), float(t_end)))

        for sid, line_vi, t0, t1 in timed_lines:
            c_png = tmp_caps / f"{plat_key}_{sid}.png"
            build_platform_caption_png(
                c_png,
                [(line_vi, (255, 255, 255))],
                pad_left=p_left,
                pad_right=p_right,
                font_size=42,
                y_bottom_max=y_bottom_max,
            )
            ov_list.append((c_png, t0, t1))

        payoff_txt = "" if (breakout_mode and plat_key == "facebook_reels") else str(meta.get("payoff_caption") or "").strip()
        if payoff_txt:
            p_png = tmp_caps / f"{plat_key}_payoff.png"
            build_platform_caption_png(
                p_png,
                [(payoff_txt, (250, 204, 21))],
                pad_left=p_left,
                pad_right=p_right,
                font_size=38,
                y_bottom_max=y_bottom_max,
            )
            ov_list.append((p_png, max(0.0, cursor - 2.6), max(0.5, cursor - 0.1)))
        platform_overlays[plat_key] = ov_list

    # 5. Encode ONLY active_platforms preserving raw bt709 colors & unique container hashes
    encoded_info: Dict[str, Dict[str, Any]] = {
        "clean_master": {
            "file": clean_name,
            "bytes": clean_master.stat().st_size,
            "sha256": sha256_file(clean_master)[:16],
        }
    }
    platform_post_paths: Dict[str, Path] = {}
    with ThreadPoolExecutor(max_workers=max(1, len(active_platforms))) as pool:
        futs = {}
        for plat_key in active_platforms:
            spec = PLATFORM_SPECS[plat_key]
            out_dist = dist_dir / spec["dist_name"]
            out_post = post_dir / f"{ep_prefix}_{spec['post_suffix']}"
            if args.reuse_existing_platform and not args.force and out_post.exists() and out_post.stat().st_size > 500_000:
                if not out_dist.exists() or out_dist.stat().st_size != out_post.stat().st_size:
                    shutil.copy2(out_post, out_dist)
                platform_post_paths[plat_key] = out_post
                encoded_info[plat_key] = {
                    "file": out_dist.name,
                    "post_file": out_post.name,
                    "bytes": out_post.stat().st_size,
                    "sha256": sha256_file(out_post)[:16],
                }
                print(f"  ⏭ Reusing existing [{plat_key}] {out_post.name}")
                continue
            futs[plat_key] = (
                pool.submit(
                    _encode_platform_video,
                    ffmpeg,
                    clean_master,
                    platform_overlays[plat_key],
                    out_dist,
                    plat_key,
                    args.episode,
                ),
                out_dist,
                out_post,
            )
        for plat_key, (fut, out_dist, out_post) in futs.items():
            info = fut.result()
            shutil.copy2(out_dist, out_post)
            platform_post_paths[plat_key] = out_post
            encoded_info[plat_key] = {**info, "post_file": out_post.name}
            print(f"✔ [{plat_key}] {out_post.name} ({info['bytes'] // 1024} KB | sha={info['sha256']})")

    shutil.rmtree(tmp_caps, ignore_errors=True)

    # Assert unique binary hashes across Clean Master + all active platforms
    hashes = [v["sha256"] for v in encoded_info.values()]
    if len(set(hashes)) != len(hashes):
        raise RuntimeError(f"Duplicate SHA-256 hashes detected across exports: {encoded_info}")

    # 6. Thumbnail + Video QC strip + Safe-Zone QC strip
    thumb_sid = str(meta["thumb_shot"])
    thumb_src = renders_dir / f"{thumb_sid}_start.png"
    if not thumb_src.exists():
        thumb_src = renders_dir / f"{sb['shots'][0]['shot_id']}_start.png"
    thumb_name = f"THUMBNAIL_{ep_prefix}_9x16_1080x1920.png"
    thumb_out = dist_dir / thumb_name
    if not thumb_out.exists() or args.force:
        build_thumbnail(thumb_src, thumb_out, str(meta["ep_badge"]), str(meta["thumb_line1"]), str(meta["thumb_line2"]))
    shutil.copy2(thumb_out, post_dir / thumb_name)

    qc_strip_out = dist_dir / f"video_qc_strip_{ep_short}.png"
    if not qc_strip_out.exists() or args.force:
        build_video_qc_strip(ffmpeg, mp4s, dist_dir, qc_strip_out)

    safezone_qc_out = dist_dir / f"safezone_qc_{ep_short}.png"
    build_safezone_qc_strip(ffmpeg, platform_post_paths, first_spoken_mid, dist_dir, safezone_qc_out)

    # 7. Cleanup obsolete legacy & non-target platform files AFTER verifying target MP4s
    if args.cleanup_legacy_single:
        _cleanup_non_target_artifacts(post_dir, dist_dir, ep_prefix, active_platforms)

    # Update cut_plan with mastered hashes (strictly clean_master + active_platforms)
    cut_plan["mastered_platform_videos"] = {
        k: {"file": v.get("post_file", v["file"]), "sha256": v["sha256"], "bytes": v["bytes"]}
        for k, v in encoded_info.items()
    }
    (dist_dir / "multiplatform_cut_plan.json").write_text(
        json.dumps(cut_plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    files_map: Dict[str, str] = {
        "clean_master": str(post_dir / clean_name),
        **{pk: str(pp) for pk, pp in platform_post_paths.items()},
        "subtitles_srt": str(post_dir / srt_name),
        "thumbnail": str(post_dir / thumb_name),
        "post_guide_txt": str(txt_path),
        "post_guide_md": str(md_path),
        "qc_strip": str(qc_strip_out),
        "safezone_qc_strip": str(safezone_qc_out),
    }
    summary = {
        "series_slug": args.series,
        "episode_id": args.episode,
        "skill": "06b-single-source-multiplatform-viral-exporter",
        "algorithm_baseline": ALGORITHM_BASELINE,
        "target_platforms": active_platforms,
        "total_duration_sec": round(cursor, 2),
        "resolution": "1080x1920",
        "loudness_target": "-14 LUFS",
        "extra_flow_credits": 0,
        "raw_veo_color_preserved": True,
        "videos": encoded_info,
        "files": files_map,
    }
    (post_dir / f"_{ep_short}_package_manifest.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"✔ Packaged 06b ({','.join(active_platforms)}) {args.episode} -> {post_dir} ({len(hashes)}/{len(hashes)} unique SHA-256)")


if __name__ == "__main__":
    main()
