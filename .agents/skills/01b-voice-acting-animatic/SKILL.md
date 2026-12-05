---
name: 01b-voice-acting-animatic
description: Multi-threaded Vietnamese prosody tagging and TTS synthesis (Gemini Native Audio TTS primary, ElevenLabs/Edge-TTS fallback) that locks exact millisecond durations into 4s/6s/8s Veo shot windows BEFORE 3D rendering.
---

# 01b — Voice Acting & Audio-First Animatic Lock (Shared Core)

In professional animation studios, **audio timing is recorded BEFORE visual cameras and keyframes are rendered**. Use this skill immediately after `STORY_AUDIT_PASS`.

## Procedure
1. **Read Provider & Concurrency Settings**: Check `config/studio.config.json` -> `providers.tts` (`default: "gemini-tts"`, `fallback_chain`) and `concurrency.tts_async_workers`.
2. **Prosody Acting Injection & 100% Pure Northern Dialect Lock**:
   - Plain text produces flat robotic comedy. Enrich `prosody_tagged_vi` using the cues in [prosody_acting_tags.md](./references/prosody_acting_tags.md) and the **4-Layer Google Flow `@VOICE_*` Consistency Lock** in [veo31_vn_native_audio_prompting.md](./references/veo31_vn_native_audio_prompting.md) (for `$0` extra-cost native browser audio!).
   - **Pure Hanoi Northern Dialect Law (Anti-Accent-Drift in Omni 1.2)**:
     - **Ban Southern Dialect Triggers**: Never write Southern regional particles or exclamations (`má ơi`, `tía ơi`, `ủa`, `anh xám coi`, `coi kìa`, `nghen`, `hông`, `dữ vậy`, `dữ thần`, `bả`, `ổng`, `tui`, `tụi bây`, `chời ơi`, `bộ tưởng`, `mập địch`) — they cause Omni 1.2 Native Audio to switch from Northern to Saigon accent mid-episode! Always use Northern phrasing (`Ối mẹ ơi`, `Ối giời ơi`, `Ơ kìa`, `Ơ sao`, `Anh Xám nhìn này`).
     - **Ban ALL-CAPS Shouting Lines & Voice-Breaking Prosody**: Never write `>= 4` consecutive ALL-CAPS words in `dialogue_vi` and never use voice-warping adjectives (`screaming`, `shrieking`, `raspy`, `hoarse`, `gravelly`, `high-pitched`, `squeaky`, `childlike`, `khàn`, `frantic`, `panicked`, `hyped`, `hysterical`, `yelling`, `shouting`). Use normal sentence case with `!` + `sounding startled, urgent, and expressive`.
     - **Layer 3 Explicit Phonology Lock**: Every spoken Veo/Omni prompt MUST embed `"strictly consistent pure Hanoi Northern Vietnamese accent from start to finish (100% Northern Vietnamese phonology, strictly NO Southern Vietnamese accent shift and NO shouting voice break)"`.
3. **Run Multi-Threaded TTS & Shot Window Lock**:
   ```powershell
   uv run python scripts/build_voice_animatic.py --series <slug> --episode <ep_id>
   ```
   - Synthesizes all dialogue `.wav` tracks concurrently using `asyncio` worker semaphores.
   - Measures exact sample duration to milliseconds, adds `reaction_beat_sec` (`1.0s–1.5s`) + `start_sec` (`0.25s`), and deterministically locks `shot.duration_sec` to Veo 3.1's valid discrete buckets (`4`, `6`, or `8` seconds) so Remotion playback stretch stays strictly inside `0.92x–1.0x`.
4. **Verification**: Confirm every speaking shot has an existing `.wav` in `episodes/<ep_id>/audio_tts/` and `ANIMATIC_READY` is stamped in `pipeline_state.json`.
