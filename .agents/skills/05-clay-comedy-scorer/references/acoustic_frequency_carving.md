# Season Sound Kit & Loudness Mixing Targets

## 1. Standard Season Sound Kit (`series/<slug>/assets/audio_bank/`)
- `theme_opening_10s.wav` — 10s signature series leitmotif.
- **5 Loopable Instrumental Mood Beds (No Vocals)**:
  1. `bed_morning_quirky.wav` (108 BPM — marimba + light pizzicato)
  2. `bed_petty_detective.wav` (116 BPM — sneaky bassoon + harpsichord/woodblock)
  3. `bed_zalo_chaos.wav` (132 BPM — accelerating woodblock + pizzicato strings)
  4. `bed_awkward_tension.wav` (96 BPM — sparse contrabass + dry clock/gecko click)
  5. `bed_fake_touching.wav` (84 BPM — overly dramatic chamber strings before Tier-2 reversal)
- **6 Signature Stingers (`0.4s–3.5s`)**:
  - `sfx_double_blink_woodblock.wav`, `sfx_dan_bau_awkward_slide.wav`, `sfx_slipper_shuffle.wav`, `sfx_zalo_ping_pop.wav`, `sfx_record_scratch_reveal.wav`, `stinger_cliffhanger_riser.wav`.

## 2. Broadcast Gain Staging
- **Veo 3.1 Original Audio**: Muted (`"mute"`).
- **Room Tone (`amb_apartment_room_tone.wav`)**: `-36 dBFS` continuous bed so J/L-cuts never drop to digital zero.
- **Vietnamese Dialogue TTS**: Normalized to `-16 LUFS`.
- **Music Bed**: `-18 dB` open -> auto-ducked to `-26 dB` (`150ms` smooth ramp) whenever `dialogue_tts` is active.
- **Final Episode Master**: FFmpeg `loudnorm=I=-14:TP=-1.0:LRA=11` (`-14 LUFS ±1.0`, True Peak `< -1.0 dBTP`).
