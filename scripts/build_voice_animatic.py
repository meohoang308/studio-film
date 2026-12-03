"""
Stage 1b: Multi-Threaded Vietnamese Voice Acting & Animatic Timing Engine (`build_voice_animatic.py`).
- Primary TTS: Gemini Native Audio TTS (`gemini-2.5-flash-preview-tts`) per `config/studio.config.json`
- Fallback Chain: `gemini-tts` -> `elevenlabs` -> `edge-tts` -> deterministic formant speech synth (air-gapped)
- Executes all shot lines concurrently via `asyncio.Semaphore(tts_async_workers)`
- Measures exact WAV duration in ms and locks Veo 3.1 discrete shot durations (4s | 6s | 8s)
  so Remotion playback_rate stays inside safe [0.92x, 1.0x].
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Dict, Tuple

import httpx
import numpy as np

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


def write_pcm16_wav(path: Path, pcm_bytes: bytes, sample_rate: int = 24000, channels: int = 1) -> float:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    num_samples = len(pcm_bytes) // (2 * channels)
    return round(num_samples / float(sample_rate), 3)


def measure_wav_duration_sec(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return round(wf.getnframes() / float(wf.getframerate()), 3)


def normalize_wav_lufs_sync(wav_path: Path, target_lufs: float = -16.0) -> None:
    """Normalize dialogue WAV toward -16 LUFS using portable FFmpeg."""
    ffmpeg = get_ffmpeg_bin()
    tmp_out = wav_path.with_suffix(".norm.wav")
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(wav_path),
        "-af",
        f"loudnorm=I={target_lufs}:TP=-1.5:LRA=9",
        "-ar",
        "24000",
        "-ac",
        "1",
        str(tmp_out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and tmp_out.exists():
        tmp_out.replace(wav_path)


async def synth_gemini_tts(
    text_vi: str,
    prosody_prompt: str,
    voice_name: str,
    model_name: str,
    out_wav: Path,
) -> float:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError("GEMINI_API_KEY not configured")

    from google import genai
    from google.genai import types

    def _blocking_call() -> bytes:
        client = genai.Client(api_key=api_key)
        prompt = f"{prosody_prompt}\nTranscript (Vietnamese): {text_vi}"
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                    )
                ),
            ),
        )
        part = response.candidates[0].content.parts[0]
        return part.inline_data.data

    pcm_data = await asyncio.to_thread(_blocking_call)
    return write_pcm16_wav(out_wav, pcm_data, sample_rate=24000)


async def synth_elevenlabs_tts(text_vi: str, voice_id: str, model_id: str, out_wav: Path) -> float:
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key or api_key == "your_elevenlabs_api_key_here":
        raise RuntimeError("ELEVENLABS_API_KEY not configured")

    tmp_mp3 = out_wav.with_suffix(".el.mp3")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            url,
            headers={"xi-api-key": api_key, "Content-Type": "application/json"},
            json={"text": text_vi, "model_id": model_id},
        )
        resp.raise_for_status()
        tmp_mp3.write_bytes(resp.content)

    ffmpeg = get_ffmpeg_bin()
    await asyncio.to_thread(
        subprocess.run,
        [ffmpeg, "-y", "-loglevel", "error", "-i", str(tmp_mp3), "-ar", "24000", "-ac", "1", str(out_wav)],
        check=True,
    )
    tmp_mp3.unlink(missing_ok=True)
    return measure_wav_duration_sec(out_wav)


async def synth_edge_tts(text_vi: str, edge_voice: str, rate: str, out_wav: Path) -> float:
    import edge_tts

    tmp_mp3 = out_wav.with_suffix(".edge.mp3")
    comm = edge_tts.Communicate(text_vi, voice=edge_voice, rate=rate)
    await comm.save(str(tmp_mp3))
    ffmpeg = get_ffmpeg_bin()
    await asyncio.to_thread(
        subprocess.run,
        [ffmpeg, "-y", "-loglevel", "error", "-i", str(tmp_mp3), "-ar", "24000", "-ac", "1", str(out_wav)],
        check=True,
    )
    tmp_mp3.unlink(missing_ok=True)
    return measure_wav_duration_sec(out_wav)


def synth_offline_cadence_fallback(text_vi: str, pitch_hz: float, out_wav: Path) -> float:
    """Air-gapped deterministic syllable-cadence voice placeholder so offline tests never crash."""
    words = [w for w in text_vi.split() if w.strip()]
    sr = 24000
    syl_dur = 0.22
    gap_dur = 0.045
    segments = []
    for idx, word in enumerate(words):
        n = int(sr * syl_dur)
        t = np.linspace(0, syl_dur, n, endpoint=False)
        # Mild Vietnamese tonal contour modulation per syllable
        tone_mod = 1.0 + 0.08 * math.sin(idx * 1.7 + len(word)) * (t / syl_dur)
        f0 = pitch_hz * tone_mod
        sig = (
            0.45 * np.sin(2 * np.pi * f0 * t)
            + 0.25 * np.sin(2 * np.pi * 2 * f0 * t)
            + 0.12 * np.sin(2 * np.pi * 3 * f0 * t)
        )
        env = np.minimum(t / 0.02, 1.0) * np.minimum((syl_dur - t) / 0.04, 1.0)
        segments.append(sig * env * 0.35)
        segments.append(np.zeros(int(sr * gap_dur)))
    full = np.concatenate(segments) if segments else np.zeros(int(sr * 0.8))
    pcm16 = np.clip(full * 32767.0, -32768, 32767).astype(np.int16).tobytes()
    return write_pcm16_wav(out_wav, pcm16, sample_rate=sr)


def snap_veo_duration(
    speech_dur: float,
    start_sec: float,
    reaction_beat_sec: float,
    prefer_unhurried: bool = True,
) -> Tuple[int, float]:
    """
    Choose Veo discrete bucket (6s or 8s for dialogue when prefer_unhurried=True; 4s/6s/8s otherwise)
    and Remotion playback_rate inside [0.92, 1.0] so scenes breathe like real-life cinema.
    """
    raw_total = start_sec + speech_dur + max(1.65, reaction_beat_sec)
    buckets = (6, 8) if prefer_unhurried else (4, 6, 8)
    for bucket in buckets:
        if raw_total <= bucket:
            return bucket, 1.0
        needed_rate = round(bucket / raw_total, 3)
        if 0.92 <= needed_rate <= 1.0:
            return bucket, needed_rate
    return 8, 0.92


async def process_shot_tts(
    sem: asyncio.Semaphore,
    shot: Dict[str, Any],
    roster_map: Dict[str, Dict[str, Any]],
    tts_cfg: Dict[str, Any],
    pacing_cfg: Dict[str, Any],
    tts_dir: Path,
    series_slug: str,
    episode_id: str,
    override_provider: str | None,
) -> str:
    async with sem:
        shot_id = shot["shot_id"]
        speaker = next((c for c in shot["characters_left_to_right"] if c["mouth_state"] == "speaking"), None)

        if not speaker or not speaker.get("dialogue_vi"):
            # Silent establishing / reaction breathing shot: preserve scripted 4s/6s/8s duration
            shot["duration_sec"] = shot.get("duration_sec", 6) if shot.get("duration_sec") in (4, 6, 8) else 6
            shot["artifacts"]["playback_rate"] = 1.0
            shot["audio_direction"]["dialogue_tts"] = None
            update_pipeline_gate(
                series_slug,
                episode_id,
                shot_id=shot_id,
                shot_gate="ANIMATIC_READY",
                new_status="ANIMATIC_READY",
            )
            return f"{shot_id}: silent cinematic breathing beat ({shot['duration_sec']}s)"

        char_id = speaker["id"]
        char_meta = roster_map.get(char_id, {})
        text_vi = speaker["dialogue_vi"]
        prosody = (
            speaker.get("prosody_tagged_vi")
            or f"Speak at an unhurried, grounded real-life Vietnamese film pace with natural pauses: {text_vi}"
        )
        out_wav = tts_dir / f"tts_{shot_id}_{char_id}.wav"

        chain = [override_provider] if override_provider else list(tts_cfg["fallback_chain"])
        default_prov = tts_cfg["default"]
        if not override_provider and default_prov in chain:
            chain.remove(default_prov)
            chain.insert(0, default_prov)

        used_provider = "offline-cadence"
        dur_sec = 0.0

        for prov in chain:
            try:
                if prov == "flow-native-voice":
                    # $0 Extra Cost Mode: Google Flow generates native @VOICE_<CHAR_ID> audio in browser;
                    # synthesize free Microsoft Neural Vietnamese guide track locally to lock exact 6s/8s timing!
                    opts = tts_cfg["options"].get("edge-tts", {})
                    gender = char_meta.get("gender", "male")
                    evoice = char_meta.get(
                        "edge_voice",
                        opts.get("default_female_voice", "vi-VN-HoaiMyNeural")
                        if gender == "female"
                        else opts.get("default_male_voice", "vi-VN-NamMinhNeural"),
                    )
                    dur_sec = await synth_edge_tts(text_vi, evoice, opts.get("rate", "-6%"), out_wav)
                    used_provider = "flow-native-voice(guide)"
                    break
                elif prov == "gemini-tts":
                    opts = tts_cfg["options"]["gemini-tts"]
                    vname = char_meta.get("gemini_voice_name", "Kore")
                    dur_sec = await synth_gemini_tts(text_vi, prosody, vname, opts["model"], out_wav)
                    used_provider = "gemini-tts"
                    break
                elif prov == "elevenlabs":
                    opts = tts_cfg["options"]["elevenlabs"]
                    vid = char_meta.get("elevenlabs_voice_id", "21m00Tcm4TlvDq8ikWAM")
                    dur_sec = await synth_elevenlabs_tts(text_vi, vid, opts["model_id"], out_wav)
                    used_provider = "elevenlabs"
                    break
                elif prov == "edge-tts":
                    opts = tts_cfg["options"]["edge-tts"]
                    gender = char_meta.get("gender", "male")
                    evoice = char_meta.get(
                        "edge_voice",
                        opts["default_female_voice"] if gender == "female" else opts["default_male_voice"],
                    )
                    dur_sec = await synth_edge_tts(text_vi, evoice, opts.get("rate", "-6%"), out_wav)
                    used_provider = "edge-tts"
                    break
            except Exception:
                continue

        if dur_sec <= 0.0:
            pitch = float(char_meta.get("fallback_pitch_hz", 165.0))
            dur_sec = await asyncio.to_thread(synth_offline_cadence_fallback, text_vi, pitch, out_wav)
            used_provider = "offline-cadence"

        await asyncio.to_thread(normalize_wav_lufs_sync, out_wav, -16.0)
        dur_sec = measure_wav_duration_sec(out_wav)

        start_sec = float(pacing_cfg.get("pre_speech_eye_lead_sec", 0.85))
        min_linger = float(pacing_cfg.get("post_speech_linger_min_sec", 1.65))
        prefer_unhurried = bool(pacing_cfg.get("prefer_6s_8s_for_dialogue", True))
        eff_reaction = max(min_linger, float(speaker.get("reaction_beat_sec", min_linger)))

        veo_bucket, pb_rate = snap_veo_duration(dur_sec, start_sec, eff_reaction, prefer_unhurried)
        shot["duration_sec"] = veo_bucket
        shot["artifacts"]["playback_rate"] = pb_rate
        shot["audio_direction"]["dialogue_tts"] = {
            "character_id": char_id,
            "provider_used": used_provider,
            "file": f"audio_tts/{out_wav.name}",
            "start_sec": start_sec,
            "duration_sec": dur_sec,
            "target_lufs": -16.0,
        }

        update_pipeline_gate(
            series_slug,
            episode_id,
            shot_id=shot_id,
            shot_gate="ANIMATIC_READY",
            new_status="ANIMATIC_READY",
        )
        return f"{shot_id}: {used_provider} (lead={start_sec}s + speech={dur_sec:.2f}s -> Veo {veo_bucket}s @ {pb_rate}x)"


async def run_episode_animatic(series_slug: str, episode_id: str, override_provider: str | None) -> None:
    cfg = load_studio_config(series_slug)
    sdir = get_series_dir(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    roster_path = sdir / "assets" / "characters" / "character_roster.json"

    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    roster_data = json.loads(roster_path.read_text(encoding="utf-8")) if roster_path.exists() else {"characters": []}
    roster_map = {c["id"]: c for c in roster_data.get("characters", [])}

    tts_dir = ep_dir / "audio_tts"
    tts_dir.mkdir(parents=True, exist_ok=True)

    workers = int(cfg["concurrency"].get("tts_async_workers", 8))
    sem = asyncio.Semaphore(workers)

    summaries = await asyncio.gather(
        *(
            process_shot_tts(
                sem,
                shot,
                roster_map,
                cfg["providers"]["tts"],
                cfg.get("pacing_standards", {}),
                tts_dir,
                series_slug,
                episode_id,
                override_provider,
            )
            for shot in sb["shots"]
        )
    )

    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
    update_pipeline_gate(series_slug, episode_id, episode_gate="ANIMATIC_READY")

    console.print(
        f"[bold green]✔ Stage 1b ANIMATIC_READY ({len(summaries)} shots processed across {workers} async workers):[/bold green]"
    )
    for line in summaries:
        console.print(f"  • {line}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-threaded Prosody & TTS Animatic Builder")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--tts-provider", default=None, choices=["gemini-tts", "elevenlabs", "edge-tts"])
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    asyncio.run(run_episode_animatic(cfg["active_series"], args.episode, args.tts_provider))


if __name__ == "__main__":
    main()
