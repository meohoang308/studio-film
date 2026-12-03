---
name: learned-4frame-temporal-morph-and-sassy-trim-lock
description: >-
  Prevents mid-clip temporal morphing (ear stretching, backpacks, cross-entity insect wings, chibi head inflation) via 4-timestamp audit strips and restores snappy sassy voice punch via physical trim_start + un-smeared -14.5 LUFS vocal extraction.
---

# Kaizen Prevention Skill: `learned-4frame-temporal-morph-and-sassy-trim-lock`

## Observed Symptom
Single-frame t=1.2s QC missed mid/late-clip morphs (t=2.1s-5.4s fox ears, yellow backpack, angel wings on puppy), grid re-extraction without REF_MUOP_CAM inflated 1:3 tiny cat head, and 1.3s leading silence + afftdn + unhurried-pace prompt dulled sassy voice punch.

## Verified Root Cause
1) Sampling only 1 timestamp hid mid/late Veo/Omni hallucinations; 2) Extracting 2x2 panels without REF_MUOP_CAM defaulted to generic big kitten heads; 3) Cross-entity 'winged' token bled onto dog in 2-char Omni shots; 4) Leaving 1.3s pre-speech silence and afftdn filtering killed comedy banter energy.

## Mandatory Prevention & Fix Rules
- Always attach canonical REF_<CHAR> sheets on full 9:16 renders to lock 1:3 head-to-belly ratios and solid black bead eyes
- Share ONE verified 4-character Room Master Keyframe across back-to-back dialogue turns (`sh09/sh10`, `sh20/sh21`) with explicit `IDENTICAL EYE LEVEL AND IDENTICAL SHOULDER HEIGHT` for `Bà Tròn` & `Mẹ Vuông` and `100% VERTICALLY UPRIGHT ON TWO SHORT HIND LEGS` (ban `"bowing"` onto 4 legs) for `Cậu Vàng`
- Enforce Character-Zone (`y=38%..88%`) MAE `<= 14.0` on Frame 0 and `SINGLE-TAKE LOCKED WIDE FRAME (ZERO CAMERA CUTS, ZERO ZOOM-IN)` in `scripts/verify_continuity_gate.py` so static apartment walls cannot hide character redraws, height inflation, or 0.4s internal zoom cuts
- Ban ear-stretching verbs ('perk/stretch ears') and isolate 'wing/flying' keywords away from multi-character puppy frames
- Stage pet arguments together in a unified 2-pet frame beside a 42cm stool ruler and explicitly lock `smooth solid soft-matte clay vinyl toy surface, ZERO fur, ZERO realistic dog hair`
- Use `doi-thuong-veo-studio` 40ms `-31dB` PCM onset + `10ms` `250Hz–3800Hz` Butterworth DP forced syllable alignment (`word_timings`) + `duplicate_full_scream` (`>= 3.0s` full-sentence repeat) stripping ONLY in `scripts/score_episode_audio.py` — NEVER pop short `<= 0.65s` ending islands after natural comma pauses (`extra_adlib_tail` / `impossible_for_last_clause`), which chops legitimate closing phrases like `"sủa ầm nhé con."`; always run `score_episode_audio.py` AFTER `verify_continuity_gate.py --mode video` paired with `30fps` `BouncingCaptions`
- Verify dist/video_audit_4frame_strips.png (6%, 36%, 66%, 90%) across every clip before Remotion NLE

## Verification Command
```powershell
uv run python scripts/verify_continuity_gate.py --episode ep01a_khach_que_bam_chuong_802 --mode video
```
