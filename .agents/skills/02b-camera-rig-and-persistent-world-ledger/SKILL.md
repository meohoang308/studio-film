---
name: 02b-camera-rig-and-persistent-world-ledger
description: Sitcom Multi-Cam Rig (max 3 locked camera setups per room), Phương án A Persistent Room Occupancy Ledger (background characters & hero props stay continuously visible across cuts), and strict 9:16 pixel-height ceilings across all series and episodes.
---

# 02b — Sitcom Multi-Cam Rig & Persistent Room Cast (`Phương án A`)

Eliminates mid-scene disappearing characters/props, floating furniture shifts, and pet/human scale jumps by locking every scene to **at most 3 canonical camera setups** and enforcing **Persistent Room Occupancy**.

## 1. Multi-Cam Sitcom Rig (Max 3 Camera Setups / Room)
Every room/set (`SET_LIVING`, `SET_KITCHEN`, `SET_FOYER`, `SET_HALLWAY`) uses strictly locked camera setups instead of per-line ad-hoc focal distances:
1. **`Setup A — Master Full-Room Wide`** (`TWO_TIER_ENSEMBLE` / wide shots): Shows architectural bounds (e.g., sofa + round stool + rug + right-wall TV cabinet with celadon vase + `@XamDaiCa`, or kitchen dining table with humans seated + pets on floor).
2. **`Setup B — Twin-Character Medium-Wide`** (2-character dialogue shots locked to Setup A's exact camera distance & eye-line height, NEVER zoomed into blurred giant OTS heads).
3. **`Setup C — Locked Macro / Perch Insert`** (`MACRO_INSERT`, `TOP_DOWN_INSERT`, `HIGH_ANGLE_PERCH`): e.g. `XAM_DAI_CA` overlooking from the right-wall TV cabinet beside the celadon vase (`sh03, sh05, sh19`), or floor-level paw/prop insert (`sh07b, sh12b, sh21b`).

## 2. Phương án A — Persistent Room Occupancy Law
Once a character or hero prop enters a room in shot $N$:
- They MUST remain visibly in their canonical zone (as silent background Tier-3 cast with `keeps mouth tightly closed, calm background posture`) in all subsequent wide/medium shots in that room until scripted to exit:
  - **`SET_LIVING`**: `XAM_DAI_CA` stays perched calmly on the **FAR-RIGHT wooden TV cabinet beside the green celadon vase** (shelf strictly flush against the right cream wall, NEVER floating mid-floor!) throughout living-room scenes. The beige sofa on the left MUST stay `100% EMPTY` (NEVER write `"Persistent background occupant in the center-left"` for `XAM_DAI_CA`, which triggers Google Flow to spawn a duplicate clone cat on the left sofa!). Zero spontaneously appearing sheer curtains.
  - **`SET_KITCHEN` — Zero Standing-on-Stool/Chair Law**: `BA_TRON` and `ME_VUONG` MUST **BOTH sit naturally on oak wooden dining chairs behind the oak dining table** (hips resting on wooden chair seats hidden behind the table, feet resting gently on the wooden floor — strictly FORBID small wooden stools under adults and FORBID any human standing on a chair or stool!). BOTH `MUOP_CAM` & `CAU_VANG` + stainless-steel kibble bowl stay in the foreground on honey-oak planks across `sh20..sh27` (until physical exits).
- `compile_and_audit_prompts.py` emits `SOLO SINGLE-CHARACTER FRAME` ONLY when `len(chars) == 1` AND no persistent background occupants are staged.

## 3. Canonical `9:16` Screen-Height & Perspective Ceilings
On a `720x1280` (`9:16`) portrait canvas at canonical mid-room depth:
- **Adults (`BA_TRON`, `ME_VUONG`, `BO_COI`)**: `24%–29%` frame height. NEVER place pets far forward against the bottom lens edge (`>30%`) while adults stand tiny in the doorway (`SET_FOYER` perspective trap!).
- **Bipedal Dog (`CAU_VANG`, short 1/2 snout)**: `15%–20%` frame height (~`8%–12%` taller than `MUOP_CAM` on same floor plane).
- **Bipedal Pear Cat (`MUOP_CAM`, strict 1:3 tiny-head pear)**: `13.5%–18%` frame height.
- **Beetle / Small Prop**: `1.8%–2.8%` frame height — strictly uniform across `sh24, sh25, sh26b, sh27`.

## 4. Verification
- Enforced pre-generation by `scripts/ai_director_continuity_engine.py` & `scripts/compile_and_audit_prompts.py`, and post-generation by `scripts/verify_perceptual_and_master_qc.py` (`04d-v2`).
