---
name: 05b-disney-8layer-sound-and-polish
description: 8-Layer Pixar/Disney Sound Bible (Voice, Physical Foley + local GTX 1080 Ti MMAudio option, Continuous Zone Ambience, Spot Effects, Ducked Score, Stingers, J-Cut/L-Cut 6-8 frames, 0.8s-1.2s Pre-Impact Tactical Silence) + zero-color-shift Remotion DisneyPolishLayer (Spring Impact Shake & subtle Dust Motes).
---

# 05b — Disney+ 8-Layer Sound Bible & Zero-Color-Shift Remotion Polish (Shared Core)

Eliminates "Dead Air" between dialogue lines and brings tactile Pixar/Disney physical presence to Remotion timelines **WITHOUT modifying a single pixel of Google Veo's original video color**.

## 1. 8-Layer Sound Bible Architecture
Every episode timeline in `compiled_storyboard.json` + `EpisodeMaster16x9.tsx` layers:
1. **Layer 1 — Locked `@VOICE_*` Dialogue (`-14.5 LUFS`)**: Frame-0 synchronized native Vietnamese vocals (`MFCC >= 0.95`, zero `asetrate`, exact `word_timings`).
2. **Layer 2 — Physical Surface Foley (`-19 to -24 dB`)**: Every visible physical event receives a synced Foley cue within `<= 1 frame`: `sfx_paw_wood_step.wav`, `sfx_kibble_rattle.wav`, `sfx_basket_rustle.wav`, `sfx_roach_wing_buzz.wav`, `sfx_elevator_ding.wav`, `doorbell.wav`, `doorknob_click.wav`, `paper_flutter.wav`, `slipper_slap.wav`, `crash_shatter.wav`.
   - *Optional Local Neural Foley (`GTX 1080 Ti 11GB`, `$0`)*: `scripts/generate_local_foley_mmaudio.py` invokes `hkchengrex/MMAudio` (`157M` FP16) on silent `Khung hình` action clips to synthesize frame-locked Foley beds mixed cleanly at `-23 dB`.
3. **Layer 3 — Continuous Zone Ambience (`-34 dB`, Zero Dead Air!)**: Merged seamlessly across consecutive same-zone shots in Remotion so cuts NEVER drop into sterile digital silence:
   - `amb_apartment_morning.wav` (soft sunlit room air + faint distant Hanoi birds/breeze)
   - `amb_hallway_hum.wav` (subtle tiled corridor ventilation hum)
   - `amb_apartment_night_crickets.wav` (quiet midnight indoor air + faint distant balcony crickets)
4. **Layer 4 — Comedy Spot Effects (`-19 dB`)**: `sfx_double_blink_woodblock.wav`, `sfx_dan_bau_awkward_slide.wav`, `whoosh_tip.wav`, `cartoon_boing.wav`.
5. **Layer 5 — Continuous Mood-Segmented Score (`-19.5 dB` base, `-23 dB` ducked under speech)**: Merged continuous spans (`bgm_playful`, `bgm_sneaky`, `bgm_tension`), harmonized with `05-clay-comedy-scorer`.
6. **Layer 6 — Dramatic Stingers (`-16 dB`)**: `stinger_cliffhanger_riser.wav`, `cliffhanger_slam.wav`.
7. **Layer 7 — Zero-Drift Conversational `J-Cut` & `L-Cut` (`j_cut_lead_sec: 0.17–0.24s`, `5–7` frames)**: Consecutive same-scene dialogue turns pre-lap incoming speech/Foley `5–7` frames under outgoing listener reaction tail while keeping `0.00ms` Frame-0 lip-sync (`03h`), plus `0.12s` episode-level vocal tail release so trailing Vietnamese consonants are never chopped.
8. **Layer 8 — `Tactical Pre-Impact Silence` (`pre_impact_silence_sec: 0.8–1.2s`)**: Remotion drops BOTH BGM Score AND Zone Ambience to **absolute `0.0` volume** for the final `0.8s–1.2s` before major catastrophe/punchline impacts (roach strike, vase drop, doorway slam), maximizing comic shock!

## 2. Zero-Color-Shift Remotion `<DisneyPolishLayer/>`
- **STRICT COLOR GUARDRAIL**: ZERO CSS `filter`, ZERO color tint/vignette overlays, ZERO `-vf eq/colorbalance/unsharp` (`-c:v copy` at final `-14 LUFS` mastering).
- **`Spring Impact Shake`**: Damped `3–5 frame` (`±4px–7px`) spring micro-shake triggered strictly on `shot.visual_polish.impact_shake_at_sec` (e.g., cockroach lunge, slipper slap, vase shatter, door slam).
- **`Subtle Floating Dust Motes`**: `10–14` tiny soft translucent white specks (`opacity <= 0.12`, zero tint!) drifting slowly on sunlit daytime rooms (`room_zone` containing `day`), disabled on corridor/night shots.

## 3. Stage 5 Execution & Snappy Vocal Alignment (`scripts/score_episode_audio.py`)
- **Voiceover-First & Frequency Carving (`300Hz–3000Hz` Pocket)**: Use plucked/percussive acoustic comedy beds (`bgm_playful`, `bgm_sneaky`, `bgm_tension`), zero laugh tracks, `0.3s` BGM hard-stops before verbal punchlines, and `3.5s` cliffhanger risers. See [acoustic_frequency_carving.md](./references/acoustic_frequency_carving.md).
- **Snappy Banter Trim & `10ms` Forced Syllable Alignment (`0` Color Filters)**:
  - Automatically calls `scripts/remove_pro_watermark.py` conditionally if any Pro `✦` logo exists on `_raw.mp4`, then trims `_raw.mp4 -> _trimmed.mp4` with **ZERO `-vf` color filters** (`150ms–240ms` banter gaps, `100ms` on punchline counters).
  - Detects vocal onset (`40ms -31 dB` PCM), computes `10ms` `250Hz–3800Hz` Butterworth DP forced syllable alignment (`word_timings`), strips `>= 3.0s` full-sentence duplicate echoes ONLY, and locks speaker timbre via `05c` (`BS-RoFormer + RVC v2 40kHz`).
```powershell
uv run python scripts/generate_sound_kit.py --series <slug>
uv run python scripts/score_episode_audio.py --series <slug> --episode <ep_id>
```
