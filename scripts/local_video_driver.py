"""
Stage 4 Local AI Video Driver (`scripts/local_video_driver.py`) — PA1 Wan 2.2 Dual-Engine + Hybrid Router.

Engines supported:
1. `local-comfy-wan22`:
   - Silent / action shots -> Wan 2.2 I2V-A14B (HighNoise + LowNoise GGUF Q4_K_M + LightX2V 4-step LoRA)
   - Speaking shots        -> Wan 2.2 S2V-14B (GGUF Q4_K_M + LightX2V 4-step LoRA) driven by local Vietnamese WAV
                             (VieNeu-TTS v3 Turbo + optional RVC v2 cast lock -> edge-tts fallback)
   - Tuned for Dell Precision 7760 (NVIDIA RTX A4000 Laptop 8GB VRAM + 64GB System RAM):
     renders 480x832 @ 16fps (4n+1 frames) -> cleanly rescales to 720x1280 @ 24fps (yuv420p + bt709)
     with ZERO color modification filters (honoring raw video color preservation guardrails).
2. `hybrid-local-omni`:
   - Deterministic per-shot router sending silent & simple dialogue shots to `local-comfy-wan22` ($0)
     and complex multi-character / physical slapstick / cliffhanger hero shots to `google-flow-cdp` (Omni).

Usage:
  uv run python scripts/local_video_driver.py --check-setup
  uv run python scripts/local_video_driver.py --episode ep01a_khach_que_bam_chuong_802 --stage veo --dry-run
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.table import Table

from scripts.media_utils import (
    WORKSPACE_ROOT,
    get_episode_dir,
    get_ffmpeg_bin,
    get_series_dir,
    load_studio_config,
)

console = Console()

WORKFLOWS_DIR = WORKSPACE_ROOT / "scripts" / "comfy_workflows"
I2V_WORKFLOW_TEMPLATE = WORKFLOWS_DIR / "wan22_i2v_a14b_lightx2v_q4.json"
S2V_WORKFLOW_TEMPLATE = WORKFLOWS_DIR / "wan22_s2v_14b_lightx2v_q4.json"


async def is_comfy_reachable(comfy_url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            resp = await client.get(f"{comfy_url.rstrip('/')}/system_stats")
            return resp.status_code == 200
    except Exception:
        return False


def is_comfy_reachable_sync(comfy_url: str) -> bool:
    try:
        with httpx.Client(timeout=1.5) as client:
            resp = client.get(f"{comfy_url.rstrip('/')}/system_stats")
            return resp.status_code == 200
    except Exception:
        return False


def _resolve_comfy_root(opts: Dict[str, Any]) -> Path:
    env_root = os.getenv("COMFYUI_ROOT", "").strip()
    raw = env_root or str(opts.get("comfy_root", r"E:\CK\ai-video-server\ComfyUI"))
    return Path(raw)


def _resolve_models_root(opts: Dict[str, Any], comfy_root: Path) -> Path:
    env_models = os.getenv("COMFYUI_MODELS_ROOT", "").strip()
    raw = env_models or str(opts.get("models_root") or "")
    return Path(raw) if raw else (comfy_root / "models")


def _first_existing(paths: List[Path]) -> Path:
    for p in paths:
        if p.is_file():
            return p
    return paths[0]


def check_local_wan22_setup(opts: Dict[str, Any]) -> Dict[str, Any]:
    """Inspect ComfyUI server reachability, ComfyUI-GGUF custom node, and all 9 Wan 2.2 model files."""
    comfy_url = str(opts.get("comfy_url", "http://127.0.0.1:8188")).rstrip("/")
    comfy_root = _resolve_comfy_root(opts)
    models_root = _resolve_models_root(opts, comfy_root)
    models = opts.get("models", {})

    te_name = str(models.get("text_encoder", ""))
    te_path = _first_existing([
        models_root / "text_encoders" / te_name,
        models_root / "clip" / te_name,
        comfy_root / "models" / "text_encoders" / te_name,
        comfy_root / "models" / "clip" / te_name,
    ])

    expected_files: List[Tuple[str, str, Path]] = [
        ("unet (I2V High)", models.get("i2v_high_noise_gguf", ""), models_root / "unet" / models.get("i2v_high_noise_gguf", "")),
        ("unet (I2V Low)", models.get("i2v_low_noise_gguf", ""), models_root / "unet" / models.get("i2v_low_noise_gguf", "")),
        ("unet (S2V)", models.get("s2v_gguf", ""), models_root / "unet" / models.get("s2v_gguf", "")),
        ("lora (I2V High)", models.get("i2v_high_lora", ""), models_root / "loras" / models.get("i2v_high_lora", "")),
        ("lora (I2V Low)", models.get("i2v_low_lora", ""), models_root / "loras" / models.get("i2v_low_lora", "")),
        ("lora (S2V)", models.get("s2v_lora", ""), models_root / "loras" / models.get("s2v_lora", "")),
        ("text_encoder", te_name, te_path),
        ("vae", models.get("vae", ""), models_root / "vae" / models.get("vae", "")),
        ("audio_encoder", models.get("audio_encoder", ""), models_root / "audio_encoders" / models.get("audio_encoder", "")),
    ]

    file_statuses = []
    present_count = 0
    for role, fname, fpath in expected_files:
        ok = bool(fname) and fpath.is_file()
        if ok:
            present_count += 1
        file_statuses.append({"role": role, "filename": fname, "path": str(fpath), "exists": ok})

    gguf_node_dir = comfy_root / "custom_nodes" / "ComfyUI-GGUF"
    return {
        "comfy_url": comfy_url,
        "comfy_online": is_comfy_reachable_sync(comfy_url),
        "comfy_root": str(comfy_root),
        "comfy_root_exists": comfy_root.is_dir(),
        "gguf_node_installed": gguf_node_dir.is_dir(),
        "models_present": present_count,
        "models_total": len(expected_files),
        "files": file_statuses,
        "ready_for_render": (
            is_comfy_reachable_sync(comfy_url)
            and comfy_root.is_dir()
            and gguf_node_dir.is_dir()
            and present_count == len(expected_files)
        ),
    }


def get_speaking_character(shot: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    for ch in shot.get("characters_left_to_right", []):
        if ch.get("mouth_state") == "speaking" and str(ch.get("dialogue_vi") or "").strip():
            return ch
    return None


def sanitize_prompt_for_wan(shot: Dict[str, Any]) -> str:
    """
    Build a crisp visual motion prompt for Wan 2.2 from storyboard fields,
    stripping Google Flow @VOICE_* / @KF_* chip tokens, voice-timbre instructions, and spoken quotes.
    """
    prompts = shot.get("prompts") or {}
    raw_prompt = str(
        prompts.get("veo_movement_prompt")
        or prompts.get("veo_motion_prompt")
        or ""
    ).strip()

    cleaned_parts: List[str] = [
        "3D soft-matte clay and designer vinyl toy stop-motion miniature animation, "
        "100% locked stationary camera, preserve exact Frame-0 character scale, silhouette, and lighting."
    ]

    raw_action = str(shot.get("raw_action_detail") or "").strip()
    raw_motion = str(shot.get("raw_motion_detail") or "").strip()
    if raw_action:
        cleaned_parts.append(re.sub(r"@[A-Za-z0-9_]+", "", raw_action).strip())
    if raw_motion:
        cleaned_parts.append(re.sub(r"@[A-Za-z0-9_]+", "", raw_motion).strip())

    for ch in shot.get("characters_left_to_right", []):
        beat = str(ch.get("physical_acting_beat") or "").strip()
        if beat:
            if ch.get("mouth_state") == "speaking":
                cleaned_parts.append(f"{ch.get('id', 'character')}: {beat}, natural expressive jaw and lip movement while speaking.")
            else:
                cleaned_parts.append(f"{ch.get('id', 'character')}: {beat}, keeps mouth tightly closed, silent listening.")

    if not raw_action and not raw_motion and raw_prompt:
        # Fallback: strip Google Flow chip handles and quoted dialogue from veo prompt
        txt = re.sub(r"@(?:VOICE|KF|REF)_[A-Za-z0-9_]+", "", raw_prompt)
        txt = re.sub(r'"[^"]+"', "", txt)
        txt = re.sub(r"speaks clearly.*?:", "", txt, flags=re.IGNORECASE)
        txt = re.sub(r"Clean dry indoor room acoustics.*$", "", txt, flags=re.IGNORECASE)
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt:
            cleaned_parts.append(txt[:900])

    final_prompt = " ".join(p for p in cleaned_parts if p)
    final_prompt = re.sub(r"\s+", " ", final_prompt).strip()
    return final_prompt[:1400]


def compute_wan_frame_count(duration_sec: float, native_fps: int, max_frames_cap: int) -> int:
    """Wan VAE requires temporal frame counts of form 4n + 1."""
    raw = max(17, int(round(float(duration_sec) * float(native_fps))) + 1)
    n = max(4, round((raw - 1) / 4.0))
    frames = 4 * n + 1
    cap_n = max(4, (int(max_frames_cap) - 1) // 4)
    cap_frames = 4 * cap_n + 1
    return min(frames, cap_frames)


def build_comfy_workflow_for_shot(
    shot: Dict[str, Any],
    opts: Dict[str, Any],
    start_image_name: str,
    audio_file_name: Optional[str] = None,
    seed: Optional[int] = None,
) -> Tuple[str, Dict[str, Any]]:
    """Construct ready-to-queue ComfyUI API prompt dict for either Wan 2.2 S2V or I2V."""
    models = opts.get("models", {})
    gen = opts.get("generation", {})

    base_w = int(gen.get("base_width", 480))
    base_h = int(gen.get("base_height", 832))
    native_fps = int(gen.get("native_fps", 16))
    max_cap = int(gen.get("max_frames_cap", 129))
    frames = compute_wan_frame_count(float(shot.get("duration_sec", 4)), native_fps, max_cap)

    pos_prompt = sanitize_prompt_for_wan(shot)
    neg_prompt = str(gen.get("negative_prompt") or "blurry, watermark, distorted, photorealistic fur")
    sid = str(shot["shot_id"])
    use_seed = int(seed if seed is not None else abs(hash(sid)) % 2_000_000_000)

    if audio_file_name:
        wf = json.loads(S2V_WORKFLOW_TEMPLATE.read_text(encoding="utf-8"))
        use_4step = bool(models.get("s2v_use_4step_lora", True))

        wf["1"]["inputs"]["unet_name"] = models.get("s2v_gguf", "Wan2.2-S2V-14B-Q4_K_M.gguf")
        wf["2"]["inputs"]["lora_name"] = models.get("s2v_lora", "wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors")
        if use_4step:
            wf["3"]["inputs"]["model"] = ["2", 0]
            steps = int(gen.get("s2v_steps_fast", 4))
            cfg = float(gen.get("s2v_cfg_fast", 1.0))
            sampler = str(gen.get("s2v_sampler_fast", "euler"))
        else:
            # Bypass LoRA node cleanly and connect UNet directly to ModelSamplingSD3
            wf["3"]["inputs"]["model"] = ["1", 0]
            wf.pop("2", None)
            steps = int(gen.get("s2v_steps_quality", 20))
            cfg = float(gen.get("s2v_cfg_quality", 6.0))
            sampler = str(gen.get("s2v_sampler_quality", "uni_pc"))

        wf["3"]["inputs"]["shift"] = float(gen.get("s2v_shift", 8.0))
        wf["4"]["inputs"]["clip_name"] = models.get("text_encoder", "umt5_xxl_fp8_e4m3fn_scaled.safetensors")
        wf["4"]["inputs"]["device"] = models.get("text_encoder_device", "cpu")
        wf["5"]["inputs"]["vae_name"] = models.get("vae", "wan_2.1_vae.safetensors")
        wf["6"]["inputs"]["audio_encoder_name"] = models.get("audio_encoder", "wav2vec2_large_english_fp16.safetensors")
        wf["7"]["inputs"]["audio"] = audio_file_name
        wf["9"]["inputs"]["image"] = start_image_name
        wf["10"]["inputs"]["text"] = pos_prompt
        wf["11"]["inputs"]["text"] = neg_prompt
        wf["12"]["inputs"]["width"] = base_w
        wf["12"]["inputs"]["height"] = base_h
        wf["12"]["inputs"]["length"] = frames
        wf["13"]["inputs"]["seed"] = use_seed
        wf["13"]["inputs"]["steps"] = steps
        wf["13"]["inputs"]["cfg"] = cfg
        wf["13"]["inputs"]["sampler_name"] = sampler
        wf["13"]["inputs"]["scheduler"] = str(gen.get("s2v_scheduler", "simple"))
        wf["15"]["inputs"]["fps"] = float(native_fps)
        wf["16"]["inputs"]["filename_prefix"] = f"studio_film/{sid}"
        return "wan22-s2v", wf

    wf = json.loads(I2V_WORKFLOW_TEMPLATE.read_text(encoding="utf-8"))
    i2v_steps = int(gen.get("i2v_steps", 4))
    i2v_split = int(gen.get("i2v_split_step", max(1, i2v_steps // 2)))
    i2v_cfg = float(gen.get("i2v_cfg", 1.0))
    i2v_shift = float(gen.get("i2v_shift", 5.0))
    i2v_sampler = str(gen.get("i2v_sampler", "euler"))
    i2v_scheduler = str(gen.get("i2v_scheduler", "simple"))

    wf["1"]["inputs"]["unet_name"] = models.get("i2v_high_noise_gguf", "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf")
    wf["2"]["inputs"]["unet_name"] = models.get("i2v_low_noise_gguf", "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf")
    wf["3"]["inputs"]["lora_name"] = models.get("i2v_high_lora", "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors")
    wf["4"]["inputs"]["lora_name"] = models.get("i2v_low_lora", "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors")
    wf["5"]["inputs"]["shift"] = i2v_shift
    wf["6"]["inputs"]["shift"] = i2v_shift
    wf["7"]["inputs"]["clip_name"] = models.get("text_encoder", "umt5_xxl_fp8_e4m3fn_scaled.safetensors")
    wf["7"]["inputs"]["device"] = models.get("text_encoder_device", "cpu")
    wf["8"]["inputs"]["vae_name"] = models.get("vae", "wan_2.1_vae.safetensors")
    wf["9"]["inputs"]["image"] = start_image_name
    wf["10"]["inputs"]["text"] = pos_prompt
    wf["11"]["inputs"]["text"] = neg_prompt
    wf["12"]["inputs"]["width"] = base_w
    wf["12"]["inputs"]["height"] = base_h
    wf["12"]["inputs"]["length"] = frames
    wf["13"]["inputs"]["noise_seed"] = use_seed
    wf["13"]["inputs"]["steps"] = i2v_steps
    wf["13"]["inputs"]["cfg"] = i2v_cfg
    wf["13"]["inputs"]["sampler_name"] = i2v_sampler
    wf["13"]["inputs"]["scheduler"] = i2v_scheduler
    wf["13"]["inputs"]["end_at_step"] = i2v_split
    wf["14"]["inputs"]["noise_seed"] = use_seed
    wf["14"]["inputs"]["steps"] = i2v_steps
    wf["14"]["inputs"]["cfg"] = i2v_cfg
    wf["14"]["inputs"]["sampler_name"] = i2v_sampler
    wf["14"]["inputs"]["scheduler"] = i2v_scheduler
    wf["14"]["inputs"]["start_at_step"] = i2v_split
    wf["14"]["inputs"]["end_at_step"] = i2v_steps
    wf["16"]["inputs"]["fps"] = float(native_fps)
    wf["17"]["inputs"]["filename_prefix"] = f"studio_film/{sid}"
    return "wan22-i2v", wf


def _load_cast_entry(sdir: Path, char_id: str) -> Dict[str, Any]:
    roster_path = sdir / "assets" / "characters" / "character_roster.json"
    if roster_path.exists():
        data = json.loads(roster_path.read_text(encoding="utf-8"))
        for ch in data.get("characters", []):
            if ch.get("id") == char_id:
                return ch
    return {}


async def _synth_edge_tts_mp3(text_vi: str, voice_name: str, out_mp3: Path) -> None:
    import edge_tts

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text=text_vi, voice=voice_name, rate="-4%")
    await communicate.save(str(out_mp3))


def _try_vieneu_tts_wav(text_vi: str, ref_voice_path: Optional[Path], out_wav: Path, opts: Dict[str, Any]) -> bool:
    """
    Attempt local VieNeu-TTS v3 Turbo synthesis in isolated ComfyUI venv or .venv-voice if installed.
    Returns True if out_wav was created, False to cleanly fall back to edge-tts.
    """
    py_candidates: List[Path] = []
    if opts.get("venv_python"):
        py_candidates.append(Path(str(opts["venv_python"])))
    py_candidates.extend([
        _resolve_comfy_root(opts) / ".venv" / "Scripts" / "python.exe",
        _resolve_comfy_root(opts).parent / ".venv" / "Scripts" / "python.exe",
        WORKSPACE_ROOT / ".venv-voice" / "Scripts" / "python.exe",
    ])
    code = (
        "import sys\n"
        "try:\n"
        "    from vieneu import Vieneu\n"
        "except Exception as exc:\n"
        "    print(f'import_err={exc}', file=sys.stderr)\n"
        "    sys.exit(42)\n"
        "text, ref_p, out_p = sys.argv[1], sys.argv[2], sys.argv[3]\n"
        "tts = Vieneu(mode='v3turbo', device='cpu')\n"
        "if ref_p:\n"
        "    audio = tts.infer(text=text, ref_audio=ref_p)\n"
        "else:\n"
        "    audio = tts.infer(text=text)\n"
        "tts.save(audio, out_p)\n"
    )
    hf_cache_dir = _resolve_comfy_root(opts).parent / "_hf_cache"
    hf_cache_dir.mkdir(parents=True, exist_ok=True)
    sub_env = dict(os.environ)
    sub_env["HF_HOME"] = str(hf_cache_dir)
    sub_env["HF_XET_HIGH_PERFORMANCE"] = "1"
    sub_env["HF_HUB_DISABLE_TELEMETRY"] = "1"
    sub_env["PYTHONIOENCODING"] = "utf-8"

    for py_exe in py_candidates:
        if not py_exe.exists():
            continue
        ref_arg = str(ref_voice_path) if (ref_voice_path and ref_voice_path.exists()) else ""
        res = subprocess.run(
            [str(py_exe), "-c", code, text_vi, ref_arg, str(out_wav)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=sub_env,
            check=False,
        )
        if res.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 2048:
            console.print(f"[green]🎙️ VieNeu-TTS v3 Turbo synthesized ({out_wav.name})[/green]")
            return True
        if res.returncode != 42:
            err_tail = (res.stderr or res.stdout or "").strip()[-240:]
            console.print(f"[yellow]⚠ VieNeu-TTS failed via {py_exe.name} (code={res.returncode}): {err_tail}[/yellow]")
    return False


def synthesize_local_dialogue_wav(
    shot: Dict[str, Any],
    speaker: Dict[str, Any],
    sdir: Path,
    ep_dir: Path,
    opts: Dict[str, Any],
    force: bool = False,
) -> Path:
    """
    Generate a clean 48kHz mono PCM WAV (-15.5 LUFS) with pre-speech lead & post-speech padding
    for Wan 2.2 S2V lip-sync and downstream score_episode_audio.py extraction.
    """
    sid = str(shot["shot_id"])
    tts_dir = ep_dir / "audio_tts"
    tts_dir.mkdir(parents=True, exist_ok=True)
    out_wav = tts_dir / f"{sid}_local_s2v.wav"
    if out_wav.exists() and not force and out_wav.stat().st_size > 4096:
        return out_wav

    text_vi = str(speaker.get("dialogue_vi") or "").strip()
    cast = _load_cast_entry(sdir, str(speaker.get("id", "")))
    canonical_code = str(cast.get("canonical_code") or "").strip()
    ref_voice = sdir / "assets" / "audio_bank" / "voices" / f"VOICE_{canonical_code}.mp3" if canonical_code else None
    edge_voice = str(cast.get("edge_voice") or ("vi-VN-HoaiMyNeural" if cast.get("gender") == "female" else "vi-VN-NamMinhNeural"))

    tts_cfg = opts.get("tts_pipeline", {})
    lead_sec = float(tts_cfg.get("pre_speech_lead_sec", 0.65))
    pad_sec = float(tts_cfg.get("post_speech_pad_sec", 0.45))

    raw_audio = tts_dir / f"{sid}_raw_tts.wav"
    used_vieneu = False
    if tts_cfg.get("preferred_engine") == "vieneu-rvc-local":
        used_vieneu = _try_vieneu_tts_wav(text_vi, ref_voice, raw_audio, opts)

    if not used_vieneu:
        console.print(f"[yellow]ℹ Falling back to edge-tts ({edge_voice}) for {sid}[/yellow]")
        tmp_mp3 = tts_dir / f"{sid}_raw_edge.mp3"
        asyncio.run(_synth_edge_tts_mp3(text_vi, edge_voice, tmp_mp3))
        raw_audio = tmp_mp3

    ffmpeg = get_ffmpeg_bin()
    lead_ms = max(0, int(round(lead_sec * 1000)))
    af_chain = (
        f"adelay={lead_ms}:all=1,"
        f"apad=pad_dur={pad_sec:.3f},"
        f"loudnorm=I=-15.5:TP=-1.5:LRA=9"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(raw_audio),
        "-af",
        af_chain,
        "-ar",
        "48000",
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_wav.exists():
        raise RuntimeError(f"FFmpeg WAV conditioning failed for {sid}: {res.stderr}")
    if raw_audio.exists() and raw_audio != out_wav:
        raw_audio.unlink(missing_ok=True)
    return out_wav


def postprocess_local_video_to_studio_master(
    raw_comfy_mp4: Path,
    out_raw_mp4: Path,
    target_w: int,
    target_h: int,
    target_fps: int,
    dialogue_wav: Optional[Path] = None,
) -> None:
    """
    Convert ComfyUI output MP4 to studio `_raw.mp4` contract (720x1280 @ 24fps, yuv420p, bt709).
    Strictly ZERO color filters (no eq/curves/colorbalance/unsharp).
    """
    out_raw_mp4.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = get_ffmpeg_bin()
    vf = f"scale={target_w}:{target_h}:flags=lanczos,fps={target_fps}"
    cmd: List[str] = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(raw_comfy_mp4),
    ]
    if dialogue_wav and dialogue_wav.exists():
        cmd.extend(["-i", str(dialogue_wav), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest"])
    else:
        cmd.extend(["-map", "0:v:0", "-an"])

    cmd.extend([
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "medium",
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(out_raw_mp4),
    ])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_raw_mp4.exists():
        raise RuntimeError(f"FFmpeg video postprocess failed for {out_raw_mp4.name}: {res.stderr}")


def _upload_file_to_comfy(
    client: httpx.Client,
    comfy_url: str,
    local_path: Path,
    kind: str,
    comfy_root: Optional[Path] = None,
) -> str:
    if kind == "audio" and comfy_root is not None:
        input_dir = comfy_root / "input"
        if input_dir.parent.is_dir():
            input_dir.mkdir(parents=True, exist_ok=True)
            dest = input_dir / local_path.name
            shutil.copy2(local_path, dest)
            return local_path.name

    endpoint = f"{comfy_url}/upload/image"
    field_name = "image"
    mime = "image/png" if local_path.suffix.lower() == ".png" else "audio/wav"
    with local_path.open("rb") as f:
        resp = client.post(
            endpoint,
            files={field_name: (local_path.name, f, mime)},
            data={"overwrite": "true"},
        )
    if resp.status_code == 200:
        payload = resp.json()
        sub = payload.get("subfolder")
        name = payload.get("name", local_path.name)
        return f"{sub}/{name}" if sub else name
    if comfy_root is not None and comfy_root.is_dir():
        input_dir = comfy_root / "input"
        input_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local_path, input_dir / local_path.name)
        return local_path.name
    raise RuntimeError(f"ComfyUI upload ({endpoint}) failed ({resp.status_code}): {resp.text[:300]}")


def _queue_and_wait_comfy(
    client: httpx.Client,
    comfy_url: str,
    workflow: Dict[str, Any],
    timeout_sec: int,
) -> Dict[str, Any]:
    resp = client.post(f"{comfy_url}/prompt", json={"prompt": workflow})
    if resp.status_code != 200:
        raise RuntimeError(f"ComfyUI /prompt rejected workflow ({resp.status_code}): {resp.text[:400]}")
    prompt_id = resp.json()["prompt_id"]

    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        hresp = client.get(f"{comfy_url}/history/{prompt_id}")
        if hresp.status_code == 200:
            hist = hresp.json()
            if prompt_id in hist:
                entry = hist[prompt_id]
                status_info = entry.get("status", {})
                if status_info.get("status_str") == "error":
                    raise RuntimeError(f"ComfyUI execution error for {prompt_id}: {json.dumps(status_info)[:500]}")
                if entry.get("outputs"):
                    return entry
        time.sleep(2.5)
    raise TimeoutError(f"ComfyUI prompt {prompt_id} exceeded timeout ({timeout_sec}s)")


def _download_comfy_video(client: httpx.Client, comfy_url: str, history_entry: Dict[str, Any], dest_mp4: Path) -> Path:
    outputs = history_entry.get("outputs", {})
    for _node_id, node_out in outputs.items():
        for bucket in ("videos", "gifs", "images"):
            for item in node_out.get(bucket, []) or []:
                fname = item.get("filename", "")
                if fname.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
                    params = urllib.parse.urlencode({
                        "filename": fname,
                        "subfolder": item.get("subfolder", ""),
                        "type": item.get("type", "output"),
                    })
                    r = client.get(f"{comfy_url}/view?{params}")
                    r.raise_for_status()
                    dest_mp4.parent.mkdir(parents=True, exist_ok=True)
                    dest_mp4.write_bytes(r.content)
                    return dest_mp4
    raise RuntimeError(f"No video output found in ComfyUI history: {list(outputs.keys())}")


def run_local_comfy_wan22_stage(
    opts: Dict[str, Any],
    shots: List[Dict[str, Any]],
    ep_dir: Path,
    sdir: Path,
    stage: str,
    *,
    only_shots: Optional[set[str]] = None,
    force: bool = False,
    dry_run: bool = False,
    out_dir: str = "renders",
) -> None:
    renders_dir = ep_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    out_renders_dir = ep_dir / out_dir
    out_renders_dir.mkdir(parents=True, exist_ok=True)
    comfy_root = _resolve_comfy_root(opts)

    target_shots = [s for s in shots if not only_shots or s["shot_id"] in only_shots]
    if not target_shots:
        console.print("[yellow]ℹ No matching shots for local-comfy-wan22.[/yellow]")
        return

    if stage == "keyframes":
        missing = [s["shot_id"] for s in target_shots if not (renders_dir / f"{s['shot_id']}_start.png").exists()]
        if not missing:
            console.print(f"[green]✔ All {len(target_shots)} Phase 1 Start-Frame PNGs already exist; skipping regeneration.[/green]")
            for s in target_shots:
                sid = s["shot_id"]
                s.setdefault("artifacts", {})["keyframe_start_png"] = f"renders/{sid}_start.png"
                s["artifacts"]["keyframe_end_png"] = f"renders/{sid}_start.png"
            return
        raise RuntimeError(
            f"Missing {len(missing)} Phase 1 keyframe(s) ({missing[:4]}). "
            f"local-comfy-wan22 preserves Phase 1 keyframes via '{opts.get('keyframes_delegate', 'google-flow-cdp')}'."
        )

    comfy_url = str(opts.get("comfy_url", "http://127.0.0.1:8188")).rstrip("/")
    gen = opts.get("generation", {})
    native_fps = int(gen.get("native_fps", 16))
    max_cap = int(gen.get("max_frames_cap", 129))
    target_w = int(gen.get("output_width", 720))
    target_h = int(gen.get("output_height", 1280))
    target_fps = int(gen.get("output_fps", 24))
    timeout_sec = int(gen.get("poll_timeout_sec", 1800))

    if dry_run:
        wf_out_dir = ep_dir / "renders_local_workflows"
        wf_out_dir.mkdir(parents=True, exist_ok=True)
        tbl = Table(title=f"🧪 Local Wan 2.2 Dry-Run ({ep_dir.name})")
        tbl.add_column("Shot", style="cyan")
        tbl.add_column("Mode", style="green")
        tbl.add_column("Frames", justify="right")
        tbl.add_column("Speaker")
        tbl.add_column("Workflow JSON", style="dim")

        for shot in target_shots:
            sid = shot["shot_id"]
            speaker = get_speaking_character(shot)
            frames = compute_wan_frame_count(float(shot.get("duration_sec", 4)), native_fps, max_cap)
            audio_placeholder = f"{sid}_local_s2v.wav" if speaker else None
            mode, wf = build_comfy_workflow_for_shot(shot, opts, f"{sid}_start.png", audio_placeholder)
            wf_path = wf_out_dir / f"{sid}_workflow.json"
            wf_path.write_text(json.dumps(wf, indent=2, ensure_ascii=False), encoding="utf-8")
            tbl.add_row(
                sid,
                mode,
                str(frames),
                speaker.get("handle_pascal", "-") if speaker else "(silent)",
                str(wf_path.relative_to(ep_dir)),
            )
        console.print(tbl)
        return

    if not is_comfy_reachable_sync(comfy_url):
        raise RuntimeError(
            f"ComfyUI server not reachable at {comfy_url}. "
            f"Run '{opts.get('setup_script', 'scripts\\setup_local_wan22.ps1')}' (once) "
            f"then launch '{opts.get('launcher_cmd', 'scripts\\start_comfyui_local.cmd')}'."
        )

    with httpx.Client(timeout=60.0) as client:
        for shot in target_shots:
            sid = shot["shot_id"]
            out_raw_mp4 = out_renders_dir / f"{sid}_raw.mp4"
            if out_raw_mp4.exists() and not force:
                console.print(f"[dim]↷ Skipping {sid} (already rendered: {out_dir}/{out_raw_mp4.name})[/dim]")
                if out_dir == "renders":
                    shot.setdefault("artifacts", {})["raw_video_mp4"] = f"{out_dir}/{out_raw_mp4.name}"
                continue

            start_png = renders_dir / f"{sid}_start.png"
            if not start_png.exists():
                raise RuntimeError(f"Missing Phase 1 start frame for {sid}: {start_png}")

            speaker = get_speaking_character(shot)
            dialogue_wav: Optional[Path] = None
            audio_comfy_name: Optional[str] = None
            if speaker:
                dialogue_wav = synthesize_local_dialogue_wav(shot, speaker, sdir, ep_dir, opts, force=force)
                audio_comfy_name = _upload_file_to_comfy(client, comfy_url, dialogue_wav, "audio", comfy_root=comfy_root)

            img_comfy_name = _upload_file_to_comfy(client, comfy_url, start_png, "image", comfy_root=comfy_root)
            mode, wf = build_comfy_workflow_for_shot(shot, opts, img_comfy_name, audio_comfy_name)
            console.print(f"[cyan]▶ Queueing {sid} on Local ComfyUI ({mode})...[/cyan]")
            t0 = time.perf_counter()

            history_entry = _queue_and_wait_comfy(client, comfy_url, wf, timeout_sec)
            tmp_comfy_mp4 = out_renders_dir / f"{sid}_comfy_tmp.mp4"
            _download_comfy_video(client, comfy_url, history_entry, tmp_comfy_mp4)
            postprocess_local_video_to_studio_master(
                tmp_comfy_mp4,
                out_raw_mp4,
                target_w,
                target_h,
                target_fps,
                dialogue_wav=dialogue_wav,
            )
            tmp_comfy_mp4.unlink(missing_ok=True)
            dt = time.perf_counter() - t0
            if out_dir == "renders":
                shot.setdefault("artifacts", {})["raw_video_mp4"] = f"{out_dir}/{out_raw_mp4.name}"
            console.print(f"[green]✔ [DONE] {sid} -> {out_dir}/{out_raw_mp4.name} in {dt:.1f}s[/green]")


def classify_hybrid_shot(shot: Dict[str, Any], hybrid_opts: Dict[str, Any]) -> Tuple[str, str]:
    """Deterministically route a shot between local-comfy-wan22 and google-flow-cdp."""
    sid = str(shot["shot_id"])
    overrides = hybrid_opts.get("per_shot_overrides", {})
    if sid in overrides:
        return str(overrides[sid]), "per_shot_override"

    hero_provider = str(hybrid_opts.get("hero_shot_provider", "google-flow-cdp"))
    beat = str(shot.get("cinematic_beat_type") or "")
    phase = str(shot.get("narrative_phase") or "")
    if beat in set(hybrid_opts.get("hero_cinematic_beat_types", [])):
        return hero_provider, f"hero_beat:{beat}"
    if phase in set(hybrid_opts.get("hero_narrative_phases", [])):
        return hero_provider, f"hero_phase:{phase}"

    min_chars = int(hybrid_opts.get("hero_min_characters_for_omni", 3))
    chars = shot.get("characters_left_to_right", [])
    if len(chars) >= min_chars:
        return hero_provider, f"ensemble:{len(chars)}_chars"

    if get_speaking_character(shot) is not None:
        return str(hybrid_opts.get("simple_dialogue_provider", "local-comfy-wan22")), "simple_dialogue"
    return str(hybrid_opts.get("silent_shot_provider", "local-comfy-wan22")), "silent_action"


def print_setup_report(opts: Dict[str, Any]) -> None:
    report = check_local_wan22_setup(opts)
    tbl = Table(title="🧩 Local PA1 Wan 2.2 Readiness Check (RTX A4000 8GB + 64GB RAM)")
    tbl.add_column("Component / Model", style="cyan")
    tbl.add_column("Status", style="bold")
    tbl.add_column("Path / URL", style="dim")

    tbl.add_row(
        "ComfyUI API Server",
        "[green]ONLINE[/green]" if report["comfy_online"] else "[yellow]OFFLINE[/yellow]",
        report["comfy_url"],
    )
    tbl.add_row(
        "ComfyUI Root",
        "[green]FOUND[/green]" if report["comfy_root_exists"] else "[yellow]NOT INSTALLED[/yellow]",
        report["comfy_root"],
    )
    tbl.add_row(
        "ComfyUI-GGUF Node",
        "[green]INSTALLED[/green]" if report["gguf_node_installed"] else "[yellow]MISSING[/yellow]",
        str(Path(report["comfy_root"]) / "custom_nodes" / "ComfyUI-GGUF"),
    )
    for item in report["files"]:
        tbl.add_row(
            f"{item['role']}: {item['filename']}",
            "[green]OK[/green]" if item["exists"] else "[yellow]MISSING[/yellow]",
            item["path"],
        )
    console.print(tbl)
    if not report["ready_for_render"]:
        console.print(
            "\n[cyan]To install ComfyUI + Wan 2.2 Q4_K_M models onto E:\\AI-Tools\\ComfyUI:[/cyan]\n"
            "  powershell -ExecutionPolicy Bypass -File scripts\\setup_local_wan22.ps1\n"
            "[cyan]Then start ComfyUI headless server:[/cyan]\n"
            "  scripts\\start_comfyui_local.cmd"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Wan 2.2 ComfyUI Driver (PA1)")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None)
    parser.add_argument("--stage", choices=["keyframes", "veo"], default="veo")
    parser.add_argument("--only", default=None, help="Comma-separated shot IDs")
    parser.add_argument("--out-dir", default="renders", help="Output folder relative to episode dir (default: renders)")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check-setup", action="store_true")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    opts = cfg["providers"]["video_image"]["options"]["local-comfy-wan22"]

    if args.check_setup or not args.episode:
        print_setup_report(opts)
        if not args.episode:
            return

    sdir = get_series_dir(cfg["active_series"])
    ep_dir = get_episode_dir(cfg["active_series"], args.episode)
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    only_set = {s.strip() for s in args.only.split(",") if s.strip()} if args.only else None

    run_local_comfy_wan22_stage(
        opts,
        sb["shots"],
        ep_dir,
        sdir,
        args.stage,
        only_shots=only_set,
        force=args.force,
        dry_run=args.dry_run,
        out_dir=args.out_dir,
    )
    if not args.dry_run and args.out_dir == "renders":
        sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
