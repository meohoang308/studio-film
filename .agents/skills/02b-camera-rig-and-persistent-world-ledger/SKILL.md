---
name: 02b-camera-rig-and-persistent-world-ledger
description: Sitcom Multi-Cam Rig (max 3 locked camera setups per room), Phương án A Persistent Room Occupancy Ledger (background characters & hero props stay continuously visible across cuts), and strict 9:16 pixel-height ceilings across all series and episodes.
---

# 02b — Sitcom Multi-Cam Rig & Persistent Room Cast (`Phương án A`)

Eliminates mid-scene disappearing characters/props, floating furniture shifts, and pet/human scale jumps by locking every scene to **at most 3 canonical camera setups** and enforcing **Persistent Room Occupancy**.

## 1. Multi-Cam Sitcom Rig (Max 3 Camera Setups / Room)
Every room/set (`SET_LIVING`, `SET_KITCHEN`, `SET_FOYER`, `SET_HALLWAY`) uses strictly locked camera setups instead of per-line ad-hoc focal distances:
1. **`Setup A — Master Full-Room Wide`** (`TWO_TIER_ENSEMBLE` / wide shots): Shows architectural bounds (e.g., sofa + round stool + rug + right-wall TV cabinet with celadon vase + `@XamDaiCa`, or kitchen dining table with humans seated + pets on floor).
2. **`Setup B — True-Scale 3/4 Diagonal Two-Character Framing`** (complementary `3/4` conversational angles shifted `>= 30°` horizontally while keeping Setup A's true miniature floor scale & eye-line height, NEVER zoomed into blurred giant OTS foreground heads; see `03h-cinematic-axis-eyeline-and-match-cut`).
3. **`Setup C — Locked Macro / Perch Insert`** (`MACRO_INSERT`, `TOP_DOWN_INSERT`, `HIGH_ANGLE_PERCH`): e.g. `XAM_DAI_CA` overlooking from the right-wall TV cabinet beside the celadon vase (`sh03, sh05, sh19`), or floor-level paw/prop insert (`sh07b, sh12b, sh21b`).

## 2. Phương án A — Persistent Room Occupancy Law
Once a character or hero prop enters a room in shot $N$:
- They MUST remain visibly in their canonical zone (as silent background Tier-3 cast with `keeps mouth tightly closed, calm background posture`) in all subsequent wide/medium shots in that room until scripted to exit:
  - **`SET_LIVING`**: `XAM_DAI_CA` stays perched calmly on the **FAR-RIGHT wooden TV cabinet beside the green celadon vase** (shelf strictly flush against the right cream wall, NEVER floating mid-floor!) throughout living-room scenes. The beige sofa on the left MUST stay `100% EMPTY` (NEVER write `"Persistent background occupant in the center-left"` for `XAM_DAI_CA`, which triggers Google Flow to spawn a duplicate clone cat on the left sofa!). Zero spontaneously appearing sheer curtains.
  - **`SET_KITCHEN` — Chair-Fit Posture & Zero Standing-on-Stool/Chair Law**: Humans (`BA_TRON`, `ME_VUONG`, `BO_COI`) in `SET_KITCHEN` may EITHER **sit naturally on oak wooden dining chairs behind the `75cm` oak dining table** (hips resting on wooden chair seats, feet resting on the wooden floor) OR **stand naturally on the wooden floor** within the `<= 34.5%` fridge-horizon ceiling (`y_head >= 0.365`). Strictly FORBID small wooden stools under seated adults and FORBID any human climbing or standing *on top of* a chair or stool! Always 1-hop anchor standing human edits to an approved wide standing keyframe on the same camera setup (never off a kneeling/crouching frame). BOTH `MUOP_CAM` & `CAU_VANG` + foreground props stay visible on honey-oak planks across cuts until physical exits.
- `compile_and_audit_prompts.py` emits `SOLO SINGLE-CHARACTER FRAME` ONLY when `len(chars) == 1` AND no persistent background occupants are staged.

## 3. Canonical `9:16` Screen-Height & Scale-Master Anchoring Table (Single Source of Truth)
On a `720x1280` / `1080x1920` (`9:16`) portrait canvas at canonical room depth (enforced by `04d` Detectors `2A–2B`):
- **Standing Adults (`BA_TRON`, `ME_VUONG`, `BO_COI`, `GA_NHON`)**: `24%–28%` target vertical frame height (hard ceiling `<= 30.5%` with `y_head >= 0.405` in `SET_LIVING`; `<= 34.5%` with `y_head >= 0.365` in `SET_KITCHEN`/`SET_FOYER`; shoulder width `~1` dining chair back; head below silver fridge top; same-set max/min `<= 1.26x`). NEVER place pets far forward against the bottom lens edge (`>24%`) while adults stand tiny in a doorway.
- **Seated Baby (`CUC_BOT` in pastel high-chair)**: `16%–20%` total seated visual silhouette matching table height.
- **Bipedal Dog (`CAU_VANG`, short 1/2 snout, red vest)**: `15%–19%` vertical frame height (~`8%–12%` taller than `MUOP_CAM` on the same floor-plank depth line; `h/w >= 1.44`).
- **Bipedal Pear Cat (`MUOP_CAM`, strict 1:3 tiny-head pear, lime bib)**: `13.5%–17.5%` vertical frame height (`muop_pear_ratio <= 0.76`; same-set max/min `<= 1.28x`; both pets' ear tips strictly below the `42cm` round wooden stool top, and stool top strictly below the `60cm` sofa armrest!).
- **Perched Brick Cat (`XAM_DAI_CA` on `54cm` TV shelf)**: `13%–16.5%` vertical body height perched atop the right-wall oak TV cabinet.
- **Insects / Tiny Props (cockroach, screw, coin, ring)**: `1.8%–2.8%` frame height (`~2–3` kibble pellets long, strictly smaller than a pet paw across all cuts).
- **Scale-Master & Contact-Sheet Rule**: Lock 1 verified Master Occupied Set Plate per `(scene_id, room_anchor_id)` first and attach `KF_<MASTER_SID>` to dependent same-room shots (`03h`); render contact sheets with `>= 4px` white cell borders so shot headers never touch adjacent tiles.

## 4. Verification
- Enforced pre-generation by `scripts/ai_director_continuity_engine.py` & `scripts/compile_and_audit_prompts.py`, and post-generation by `scripts/verify_perceptual_and_master_qc.py` (`04d-v2`).
- `audit_causal_world_state()` enforces 4 hard room-state checks across wide/medium shots (`camera_shot_type` not in `HIGH_ANGLE_PERCH | MACRO_INSERT | TOP_DOWN_INSERT | WORMS_EYE_LOW`) using `room_enters` / `room_exits`:
  1. **`[02b-OCCUPANCY-DROP]`**: Blocks any character already present in a scene/room block from vanishing in a later wide shot without an explicit `room_exits` beat or off-screen exit action.
  2. **`[02b-ADDRESSEE-MISSING]`**: Blocks wide shots where speaker A directly addresses character B (e.g., `"em vào ngủ"`, `"mẹ nhớ"`, `"cục bột"`) while B is missing from `characters_left_to_right`.
  3. **`[02b-TELEPORT-SWAP]`**: Blocks humans from swapping Left↔Right order between wide shots in the same room block without explicit crossing movement.
  4. **`[02b-PROP-STATE-REGRESS]`**: Tracks broken props (e.g., shattered celadon vase in `ep02..ep10`) and blocks subsequent shots from reverting to intact prop descriptions.
