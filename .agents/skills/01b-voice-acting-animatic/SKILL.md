---
name: 01b-voice-acting-animatic
description: Multi-threaded Vietnamese prosody tagging and TTS synthesis (Gemini Native Audio TTS primary, ElevenLabs/Edge-TTS fallback) that locks exact millisecond durations into 4s/6s/8s Veo shot windows BEFORE 3D rendering.
---

# 01b — Voice Acting & Audio-First Animatic Lock (Shared Core)

In professional animation studios, **audio timing is recorded BEFORE visual cameras and keyframes are rendered**. Use this skill immediately after `STORY_AUDIT_PASS`.

## Procedure
1. **Read Provider & Concurrency Settings**: Check `config/studio.config.json` -> `providers.tts` (`default: "gemini-tts"`, `fallback_chain`) and `concurrency.tts_async_workers`.
2. **Prosody Acting Injection**:
   - Plain text produces flat robotic comedy. Enrich `prosody_tagged_vi` using the cues in [prosody_acting_tags.md](./references/prosody_acting_tags.md) and the **4-Layer Google Flow `@VOICE_*` Consistency Lock** in [veo31_vn_native_audio_prompting.md](./references/veo31_vn_native_audio_prompting.md) (for `$0` extra-cost native browser audio!).
3. **Run Multi-Threaded TTS & Shot Window Lock**:
   ```powershell
   uv run python scripts/build_voice_animatic.py --series <slug> --episode <ep_id>
   ```
   - Synthesizes all dialogue `.wav` tracks concurrently using `asyncio` worker semaphores.
   - Measures exact sample duration to milliseconds, adds `reaction_beat_sec` (`1.0s–1.5s`) + `start_sec` (`0.25s`), and deterministically locks `shot.duration_sec` to Veo 3.1's valid discrete buckets (`4`, `6`, or `8` seconds) so Remotion playback stretch stays strictly inside `0.92x–1.0x`.
4. **Verification**: Confirm every speaking shot has an existing `.wav` in `episodes/<ep_id>/audio_tts/` and `ANIMATIC_READY` is stamped in `pipeline_state.json`.
