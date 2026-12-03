---
name: 05-clay-comedy-scorer
description: Acoustic stop-motion comedy music & Foley director. Carves 300Hz-3000Hz around Vietnamese speech, schedules Season Sound Kit Leitmotifs, -26dB speech ducking, 0.3s Comedy Hard-Stops, and cliffhanger risers.
---

# 05 — Stop-Motion Comedy Acoustic Scorer & Foley Director (Shared Core)

Prevents wall-to-wall AI music from drowning Vietnamese 6-tone dialogue or killing deadpan comedic timing.

## 4 Acoustic Laws
1. **Voiceover-First & Frequency Carving (`300Hz–3000Hz` Pocket)**: Use plucked/percussive chamber instruments (bassoon staccato, pizzicato cello, marimba, woodblock, đàn bầu, mõ). Ban vocals and thick mid-range synth/guitar pads during speech. See [acoustic_frequency_carving.md](./references/acoustic_frequency_carving.md).
2. **Comedy Hard-Stop (`0.3s` Dead Silence)**: Cut the music bed abruptly to `0` (`hard_stop_at_sec`) `0.3s` (`7–8` frames at 24fps) BEFORE the punchline or reaction beat, leaving only quiet room tone or a dry blink Foley.
3. **Mock-Serious Underscore**: Score petty domestic disputes with tense chamber-detective pizzicato + ticking woodblock, cutting abruptly when the trivial truth surfaces.
4. **Cliffhanger Riser-to-Black**: Attach `stinger_cliffhanger_riser.wav` across the final `3.5s` and hard-cut to silence on the exact black frame.

## Execution
```powershell
uv run python scripts/generate_sound_kit.py --series <slug>
uv run python scripts/score_episode_audio.py --series <slug> --episode <ep_id>
```
Verifies all WAV assets exist in `series/<slug>/assets/audio_bank/`, injects frame-accurate `audio_direction` envelopes into `compiled_storyboard.json`, and stamps `SCORED`.
