---
name: learned-cross-shot-cast-scale-and-silhouette-qc
description: >-
  Prevents standing human height bloat (e.g. Bo Coi towering over the fridge), multi-hop pear-shape cat distortion, and contact-sheet label confusion across ALL episodes via 1-hop standing-anchor locking and automated 04d Detector 2B.
---

# Kaizen Prevention Skill: `learned-cross-shot-cast-scale-and-silhouette-qc`

## Observed Symptom
Standing Bo Coi in ep02_sc01_sh09 inflated to 33.5% frame height (head towering above the silver refrigerator at y=0.379 vs 25.7% / y=0.439 in sh01-sh03); Muop Cam in multi-hop shots sh20-sh25 lost canonical pear shape; grid contact sheets lacked cell borders so dark top headers touched adjacent bottom edges.

## Verified Root Cause
1) Anchoring standing human edits off kneeling shots (sh05) + 16:9 ref sheets while placing target reach props near the ceiling; 2) multi-hop chaining off chair-climb shots (sh19); 3) 04d QC previously lacked standing-human height bboxes, fridge-horizon ceilings, and Muop pear-ratio checks.

## Mandatory Prevention & Fix Rules
- 1. Always 1-hop anchor standing human edits to an approved wide standing keyframe on the same camera setup (e.g. ['KF_ep02_sc01_sh01', 'KF_ep02_sc01_sh07']) and keep overhead reach props at or below the silver fridge top edge.
- 2. Run Detector 2B in scripts/verify_perceptual_and_master_qc.py enforcing [04d-HUMAN-TOO-TALL] (SET_LIVING <= 30.5% and y_head >= 0.405), [04d-HUMAN-SCALE-JUMP] (same-set standing human max/min <= 1.26x), tightened [04d-SCALE-JUMP] (<= 1.28x), and [04d-PEAR-SHAPE-DRIFT] (Muop head/belly <= 0.76).
- 3. Always render contact sheets with >= 4px white divider borders around every cell so shot ID headers stay visually bound to their own tile.

## Verification Command
```powershell
uv run python scripts/verify_perceptual_and_master_qc.py --episode ep02a_an_nhan_gam_ghe_cuu_quy_den --mode keyframe --allow-watermark
```
