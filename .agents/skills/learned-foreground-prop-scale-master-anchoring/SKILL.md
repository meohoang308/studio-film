---
name: learned-foreground-prop-scale-master-anchoring
description: >-
  Prevents character-to-furniture scale oscillation across shot-reverse-shot sequences by enforcing a Triple-Tier Height Invariant (Character < Foreground Prop < Midground Furniture) on the same floor depth plane and anchoring subsequent close-ups directly to the verified Scale-Master keyframe.
---

# Kaizen Prevention Skill: `learned-foreground-prop-scale-master-anchoring`

## Observed Symptom
Characters oscillate taller or shorter than a recurring foreground prop (e.g., 42cm stool) across consecutive close-ups (#14 vs #15), or the foreground prop itself inflates taller than background furniture (#04 vs #02).

## Verified Root Cause
Re-compositing independent shots from 16:9 character turnaround sheets without a shared depth plane places characters closer to the lens than the prop or rescales the prop independently.

## Mandatory Prevention & Fix Rules
- Enforce a 3-tier height inequality in prompts (e.g., Pet head + ear tips < 42cm Stool top < 60cm Sofa armrest) on the exact same floor-plank depth line
- Generate and visually verify ONE Scale-Master keyframe per character at that camera setup
- Attach that verified Scale-Master keyframe directly as the sole image reference chip for all subsequent turns sharing that camera angle

## Verification Command
```powershell
uv run python scripts/build_contact_sheet.py --episode ep01a_khach_que_bam_chuong_802
```
