---
name: learned-cross-room-color-anchor-and-true-scale-framing
description: >-
  Universal shared skill preventing cross-room color washout/darkening, giant OTS foreground inflation, exaggerated pairwise height gaps, shrunk solo characters, Pro image watermarks, and Flow 9:16 dropdown drift across ALL episodes and series.
---

# Kaizen Prevention Skill: `learned-cross-room-color-anchor-and-true-scale-framing`

## Observed Symptom
1. OTS_LOW shots shove giant blurred heads into the foreground breaking miniature scale and 1:3 pear cat silhouette (sh14, sh15, sh17, sh23); 2. Saying '20% taller' makes AI render 35-45% taller dogs; 3. Adjacent rooms (Kitchen vs Living Room) drift paler (4800K white washout) or darker (isolated macro sh26b); 4. Solo low-angle shots shrink pet height (sh26); 5. Pro accounts stamp sparkle/AI watermarks on Phase 1 stills; 6. Flow UI switched aspect ratio to dropdown [role=menuitemradio].

## Verified Root Cause
1. Unconstrained OTS foreground bokeh inflates miniature scale; 2. AI exaggerates numeric height percentages without anatomical landmarks; 3. Separate room prompts without a shared Scene-1 Color Master chip diverge in warmth (R-B) and saturation; 4. Pro tier watermarks still PNGs which bake into Ultra videos; 5. Unhashed KF_/REF_ names reuse stale cached uploads in Flow.

## Mandatory Prevention & Fix Rules
- 1. Replace giant foreground OTS bokeh with True-Scale 3/4 Diagonal Two-Character Framing in compile_and_audit_prompts.py & 03c.
- 2. Lock pairwise height via anatomical landmark ('ONLY SLIGHTLY ~8%-10% taller, shorter forehead reaches taller eye/cheek level') instead of '20% taller'.
- 3. Always transfer the verified Scene-1/Living-Room 3800K Golden Color Master chip into adjacent rooms (Kitchen/Hallway) and chain ALL room sub-shots (including macros like sh26b & climax sh27) directly off that room's verified wide master.
- 4. Enforce 30%-40% vertical frame height on solo low-angle shots (sh26).
- 5. Render Phase 1 clean keyframes on Ultra (--account-tier ultra-only, 0 watermarks), hash updated KF_/REF_ chips (_<4hex>), verify Flow [role=menuitemradio] 9:16 dropdown, and run 04d R-B warmth + S/V band + 16kHz MFCC/F0 vocal QC before Pro-Draft -> User Approval -> Ultra-Final.
- 6. Run the 1-second Pre-Video Phase 1 Keyframe Color-Harmony Normalizer (`uv run python scripts/harmonize_phase1_keyframes.py --episode <ep_id> --anchor-shot <scene1_golden_shot>`) BEFORE Phase 2 Video runs so every daytime room PNG enters Google Omni within ±2 points of the episode's Golden Color Master (`S`, `V`, `R-B`) while keeping 100% untouched raw Google Omni/Veo video colors in post-production!
- 7. Lock tiny secondary creatures/props (insects, coins, screws, rings) to an explicit adjacent-prop ratio (`2-3 kibble pellets long / ~1/6 bowl diameter, strictly NEVER larger than a pet paw`) across ALL shots in the sequence so small props never inflate 2x-3x between shots (`sh24/sh25/sh26b` vs `sh27`).

## Verification Command
```powershell
uv run python scripts/verify_perceptual_and_master_qc.py --episode ep01a_khach_que_bam_chuong_802 --mode keyframe
```
