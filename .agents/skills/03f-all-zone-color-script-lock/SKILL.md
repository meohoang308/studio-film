---
name: 03f-all-zone-color-script-lock
description: Pre-video All-Zone Phase 1 PNG color harmonization locking Interior Apartment zones (Living, Kitchen, Foyer, Shelf, Floor Macro) and Hallway Corridor zones within strict HSV Saturation, Value, and R-B warmth bands while keeping 100% untouched raw Google Veo/Omni video colors in post-production.
---

# 03f — All-Zone Color Script Lock (Zero Post Video Color Modification)

Eliminates cross-room color jarring (cool pale foyer, over-orange floor macro, dimmed TV shelf) **BEFORE** Phase 2 video rendering, while preserving the studio law of **0% video color grading in post-production**.

## 1. Two Canonical Daytime Zones (`scripts/harmonize_phase1_keyframes.py --all-zones`)
1. **`ZONE_APT_INTERIOR`** (`SET_LIVING`, `SET_KITCHEN`, `SET_FOYER` — including `MACRO_INSERT` & `HIGH_ANGLE_PERCH`):
   - Anchored to the verified interior Golden Color Master (`ep01_sc03_sh16` / `ep01_sc01_sh02`):
   - **Target Band**: `HSV S = 108 ± 6`, `HSV V = 167 ± 7`, `R - B = 66 ± 6` (natural warm `3800K` apartment morning daylight; never cold cyan `<56`, never heavy orange `>82`).
   - Fixes Foyer cool washout (`sh09, sh10` lifted gently into warm daylight), Floor Macro orange oversaturation (`sh12b` `S=134 -> ~114, R-B=87 -> ~71`), and TV-shelf overcast (`sh03, sh05, sh19` warmed & brightened cleanly into the Living Room band).
2. **`ZONE_CORRIDOR_802`** (`SET_HALLWAY`: `sh06, sh07, sh07b`):
   - Anchored to the episode hallway master (`ep01_sc02_sh06` or calibrated mid-band):
   - **Target Band**: `HSV S = 98 ± 5`, `HSV V = 165 ± 6`, `R - B = 58 ± 5` — prevents the hallway from snapping from cool-grey `sh06` to bright orange `sh07`.

## 2. Hard Invariants
- All harmonization operates strictly on **Phase 1 still PNGs (`renders/*_start.png`)** using bounded organic white-balance `(R, B)` and gentle HSV `(S, V)` scaling (`max ±10%–22%`). Original pre-harmony PNGs are backed up in `.tmp/phase1_pre_harmony/`.
- Phase 2 Google Flow Video (`Omni 1.2` / `Veo 3.1`) receives those harmonized PNGs and emits raw `.mp4` streams that stay **100% pixel/bitstream untouched** in `score_episode_audio.py`, `render_episode_nle.mjs`, and `master_and_package_yt.py`.
- Both Phase 1 PNGs and Phase 2 Videos are audited by `04d-v2` for pairwise consecutive color delta (`|ΔS| <= 8, |ΔV| <= 9, |Δ(R-B)| <= 7`) and intra-clip temporal color drift (`t=0.4s -> 6.8s`).
