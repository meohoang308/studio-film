---
name: learned-natural-cinema-dialogue-pacing
description: >-
  Prevents rushed TikTok-style cutting in animated episodes by enforcing 0.85s pre-speech eye-lead, >=1.65s post-speech linger, 6s-8s conversational shot buckets, multi-turn verbal sparring, and >=15% silent breathing shots.
---

# Kaizen Prevention Skill: `learned-natural-cinema-dialogue-pacing`

## Observed Symptom
Scenes feel rushed and unnatural when characters speak 0.25s after every cut and jump straight to twists in 5-6 shots without silent reaction beats or gradual back-and-forth dialogue.

## Verified Root Cause
Defaulting to minimal pre/post speech padding and skipping silent reaction cutaways removes real-life conversational breathing room.

## Mandatory Prevention & Fix Rules
- 1. Enforce pre_speech_eye_lead_sec >= 0.85s and post_speech_linger_min_sec >= 1.65s in studio.config.json & build_voice_animatic.py.
- 2. Lock conversational dialogue shots to 6s or 8s buckets (never cram dialogue into 4s).
- 3. Require >= 12 shots per episode and >= 15% silent establishing/reaction shots in audit_story_gate.py.
- 4. Write 4-6 turn probe-parry-contradiction-counter exchanges per scene.

## Verification Command
```powershell
uv run python scripts/audit_story_gate.py --series dai-chien-chung-cu --episode ep01_chiec_dep_to_ong
```
