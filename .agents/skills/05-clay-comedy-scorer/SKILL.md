---
name: 05-clay-comedy-scorer
description: Acoustic stop-motion comedy music & Foley director. Carves 300Hz-3000Hz around Vietnamese speech, extracts crisp -14.5 LUFS vocals with snappy 150ms-240ms banter trim, schedules Season Sound Kit Leitmotifs at unified -23dB speech ducking, 0.3s Punchline Hard-Stops, and cliffhanger risers.
---

# 05 — Stop-Motion Comedy Acoustic Scorer & Snappy Vocal Trimmer (Shared Core)

Prevents wall-to-wall AI music from drowning Vietnamese 6-tone dialogue or killing deadpan comedic timing, and requires `.harness/VIDEO_QC_PASS.flag` before executing.

## 5 Acoustic & Vocal Extraction Laws
1. **Voiceover-First, Frequency Carving (`300Hz–3000Hz` Pocket) & Unified `-23 dB` Speech Ducking**: Use plucked/percussive chamber instruments (bassoon staccato, pizzicato cello, marimba, woodblock, đàn bầu, mõ). Duck continuous BGM score cleanly to `-23 dB` (`-19.5 dB` base during silent beats). Ban vocals and thick mid-range synth/guitar pads during speech. See [acoustic_frequency_carving.md](./references/acoustic_frequency_carving.md).
2. **Snappy Banter Trim & `word_timings` Forced Alignment (`0` Color Filters)**:
   - Trim `_raw.mp4 -> _trimmed.mp4` with **ZERO `-vf` color filters** (`100%` untouched raw Veo/Omni colors), cutting pre/post speech dead air down to `150ms–240ms` (`100ms` on punchline counters).
   - Detect vocal onset (`40ms -31dB` PCM), compute `10ms` `250Hz–3800Hz` Butterworth DP forced syllable alignment (`word_timings`), strip `>= 3.0s` full-sentence duplicate echoes ONLY, and NEVER chop legitimate `<= 0.65s` closing words after comma pauses.
3. **Punchline Hard-Stop (`0.3s`) vs. Pre-Catastrophe Tactical Silence (`0.8s–1.2s`, `05b`)**: Use a crisp `0.3s` BGM hard-stop (`hard_stop_at_sec`) before verbal punchlines, and reserve `0.8s–1.2s` full BGM+Ambience `pre_impact_silence_sec` strictly for major physical disasters (vase shatter, roach strike, doorway reveal).
4. **Mock-Serious Underscore**: Score petty domestic disputes with tense chamber-detective pizzicato + ticking woodblock, cutting abruptly when the trivial truth surfaces.
5. **Cliffhanger Riser-to-Black**: Attach `stinger_cliffhanger_riser.wav` across the final `3.5s` and hard-cut to silence on the exact black frame.

## Execution
```powershell
uv run python scripts/generate_sound_kit.py --series <slug>
uv run python scripts/score_episode_audio.py --series <slug> --episode <ep_id>
```
Verifies all WAV assets exist in `series/<slug>/assets/audio_bank/`, injects frame-accurate `audio_direction` envelopes into `compiled_storyboard.json`, and stamps `SCORED`.
