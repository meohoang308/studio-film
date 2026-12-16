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
3. **Shot Window Lock & Dual Voice Architecture (`Flow Native + 05c RVC` Primary vs `Gemini-TTS` Pre-Timing)**:
   ```powershell
   uv run python scripts/build_voice_animatic.py --series <slug> --episode <ep_id>
   ```
   - Measures or pre-times Vietnamese speech duration and deterministically locks `shot.duration_sec` to valid Google Flow discrete generation buckets (`6` or `8` seconds for dialogue; `4` seconds for silent inserts).
   - **Primary Broadcast Voice Path (`$0` API + `1.0x` Frame-0 Lip-Sync)**: Google Flow Omni 1.2 generates native Vietnamese speech from `["KF_<SID>", "VOICE_<SPEAKER>"]` -> `scripts/score_episode_audio.py` extracts crisp vocals via `BS-RoFormer` + `05c` local `Seed-VC / RVC v2 40kHz` timbre lock, trims pre/post banter dead air to `150ms–240ms` (`100ms` on punchline counters) via `trim_start` + `trim_end_sec`, and plays at strict **`playbackRate: 1.0`** (`0` speed-warping). `gemini-tts` serves strictly as pre-render timing estimator or offline animatic fallback.
4. **Verification**: Confirm every speaking shot has an existing `.wav` in `episodes/<ep_id>/audio_tts/` and `ANIMATIC_READY` is stamped in `pipeline_state.json`.
