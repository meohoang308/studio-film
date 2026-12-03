---
name: learned-veo-clay-lock-no-live-action-drift
description: >-
  Prevents Veo 3.1 / Omni 1.2 Ingredients-to-Video from drifting into live-action furry animals or real human faces and prevents metric numbers ('42cm') from burning text onto floors.
---

# Kaizen Prevention Skill: `learned-veo-clay-lock-no-live-action-drift`

## Observed Symptom
Speaking clips in Google Flow 'Thanh phan' mode replace approved clay Start-Frames with real live-action cats, golden retrievers, or live-action human faces, spawn phantom heads on solo shots, and burn '42cm' text onto wooden floors.

## Verified Root Cause
In 'Thanh phan' (Omni 1.2) mode, realistic Vietnamese @VOICE_* audio chips paired with generic nouns ('tabby cat', 'puppy', 'young mom') without repeating '3D stylized soft-matte clay and designer vinyl toy finish, strictly ZERO photorealism' + 'STRICT START-FRAME & SCALE LOCK' cause Omni to re-synthesize live-action video; metric numbers ('42cm', '1:3') in video prompts render as on-screen captions; and verify_continuity_gate.py lacked Frame-0 MAE fidelity checks against *_start.png.

## Mandatory Prevention & Fix Rules
- 1. Prepend 'STRICT START-FRAME & SCALE LOCK' and '3D stylized soft-matte clay and designer vinyl toy caricature animation, strictly ZERO photorealism, NO real animal fur, NO live-action human skin' to every video prompt and inside every character clause.
- 2. Strip all metric numbers ('42cm', '75cm', '1:3') and off-screen nouns ('newcomer') from video prompts, injecting 'SOLO SINGLE-CHARACTER FRAME' when len(chars)==1.
- 3. Use 'Khung hinh' (Frames to Video) for silent shots and verify exact KF_<SID> + VOICE_<SPEAKER> attachment in 'Thanh phan' mode.
- 4. Enforce Frame-0 & Mid-Frame MAE threshold in verify_continuity_gate.py --mode video to block live-action drift before Remotion NLE.

## Verification Command
```powershell
uv run python scripts/compile_and_audit_prompts.py --series dai-chien-chung-cu --episode ep01a_khach_que_bam_chuong_802
```
