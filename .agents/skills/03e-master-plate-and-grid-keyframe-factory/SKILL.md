---
name: 03e-master-plate-and-grid-keyframe-factory
description: Master Occupied Set Plate (9:16) + 2x2 Nano Banana Pro Grid / In-Place Pose-Edit Factory locking 100% architecture, TV shelf position, curtains, cast scale, and lighting across all Phase 1 keyframes.
---

# 03e — Master Occupied Set Plate & `2x2` Grid Keyframe Factory

Prevents room geometry drift, vanishing background cast, and scale oscillation in Phase 1 (`Nano Banana Pro` `9:16` on Ultra `acc1` for `0` watermarks).

## 1. Master Occupied Set Plate First (`Anchor-First Generation`)
Before generating any dependent shot in a scene, render & verify **1 Master Occupied Set Plate (`9:16`)** per room/camera rig:
- `SET_LIVING` Perch Rig: `ep01_sc01_sh05` (`XAM_DAI_CA` perched beside celadon vase on TV cabinet flush against RIGHT cream wall).
- `SET_LIVING` Floor Rig: `ep01_sc03_sh16` (Full sunlit `3800K` living room with oval sheepskin rug, round `42cm` stool, sofa, TV cabinet flush against right wall holding celadon vase + background `XAM_DAI_CA`, and `CAU_VANG` + `MUOP_CAM` on rug).
- `SET_HALLWAY` Rig: `ep01_sc02_sh06` (`BA_TRON` + `CAU_VANG` mid-corridor outside numbered doors, elevator far at corridor end).
- `SET_FOYER` Rig: `ep01_sc02_sh10` (Dedicated entryway: cream shoe rack left, `38cm` round stool right, solid front door to plain cream hall wall, zero foreground pet zoom distortion).
- `SET_KITCHEN` Rig: `ep01_sc04_sh20` (`BA_TRON` + `ME_VUONG` seated at oak dining table, `MUOP_CAM` + `CAU_VANG` + stainless kibble bowl on honey-oak foreground planks).

## 2. Dependent Shot Synthesis (`In-Place Edit` OR `2x2` Grid)
1. **Ultra `acc1` Clean Renders**: Always generate final Phase 1 `9:16` PNGs via `--account-tier ultra-only` (`0` Google `✦` watermarks).
2. **In-Place Pose Anchor (`V3KF_<ANCHOR_SID>` or `anchor_chips`)**: Keep `anchor_edit_prompt` crisp (`< 950` chars, avoiding repeated anatomy clauses that trigger `[POLICY REJECT]`), locking background architecture, furniture distance, background Tier-3 cast, and camera zoom 1:1 while changing ONLY the foreground character pose/expression or adding the active speaker.
3. **`2x2` Master Grid Batching (`scripts/slice_storyboard_grids.py`)**: Whenever generating 4 cohesive beats simultaneously, pack 4 `9:16` panels separated by `4px` black borders on one `2K` canvas and slice deterministically — always passing `REF_<CHAR>` when extreme caricatures (`MUOP_CAM` 1:3 pear, `CAU_VANG` 1/2 short snout) act up close.
4. **Content-Hash Cache Busting**: `flow_browser_zero_token.mjs` hashes keyframe PNGs (`KF_<SID>_<4hex>` / `V3KF_<ANCHOR>_<4hex>`) so updated masters always propagate cleanly into dependent edits and Phase 2 videos.
