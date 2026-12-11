---
name: learned-human-chair-fit-and-bipedal-pet-silhouette
description: >-
  Prevents oversized bloated human heads/bodies at doorways and kitchen tables and prevents bipedal cartoon pets from morphing into 4-legged animals.
---

# Kaizen Prevention Skill: `learned-human-chair-fit-and-bipedal-pet-silhouette`

## Observed Symptom
Humans bloat to 50-70% of vertical 9:16 height at doorways/tables ('con dau bi to, ba vao cua bi to') and bipedal cartoon pets switch inconsistently between 2 legs and 4 legs.

## Verified Root Cause
Prompts contained 'medium-wide / medium-full / upper body from waist up' on human shots (triggering close-up framing) and 4-legged verbs ('kneads', 'lies sprawled', 'hunter crouch') on bipedal pear-cat MUOP_CAM, plus missing true SET_KITCHEN upload.

## Mandatory Prevention & Fix Rules
- 1. Ban 'close-up', 'medium-wide', 'medium-full', and 'upper body from waist up' on all human shots; enforce Wide full-room framing with 23%-26% vertical height and CHAIR-FIT & FRIDGE-WIDTH PROPORTIONAL LOCK.
- 2. Enforce 100% upright bipedal posture ('ALWAYS STANDING UPRIGHT ON TWO SHORT HIND LEGS') and 'NO white muzzle pads' on both MUOP_CAM and CAU_VANG across all image and video prompts.
- 3. Upload exact local V6_SET_* and V6_KF_* PNGs over CDP 9222/9223 setInputFiles so zero wrong or missing room/keyframe chips occur.
- 4. Ban positive quadruped verbs (`sniff`, `sniffs`, `sniffing`, `crouch`, `crawl`, `knead`) on bipedal pets (positive action verbs override negative `NEVER on four legs` clauses in Google Omni/Veo; enforced automatically by `assertPreFlightCreditShield` in `scripts/flow_browser_zero_token.mjs`).
- 5. Enforce Persistent Room Occupancy across alternating dialogue shots on the same camera framing (never use `SOLO SINGLE-CHARACTER FRAME` when the co-star stands in the same frame in adjacent turns).

## Verification Command
```powershell
uv run python scripts/compile_and_audit_prompts.py --series dai-chien-chung-cu --episode ep01a_khach_que_bam_chuong_802
```
