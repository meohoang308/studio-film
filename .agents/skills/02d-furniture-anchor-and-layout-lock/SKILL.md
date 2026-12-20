---
name: 02d-furniture-anchor-and-layout-lock
description: Architectural Furniture-Anchoring & Zero-Layout-Drift Engine across all series and episodes. Locks every hero furniture piece (e.g., oak TV console, dining table, breeze-block divider, refrigerator) between two fixed architectural landmarks (Architectural Sandwich Anchoring), enforces non-occluding 3D actor-to-furniture sightline corridors, prevents duplicate background furniture on direct zooms, bans stray foreground chair repoussoir, and verifies layout stability via automated OpenCV Spatial-Zone Drift Detection ([02d-CABINET-DRIFT]).
---

# 02d — Architectural Furniture-Anchoring & Zero-Layout-Drift Engine (All Series)

Generative image/video models (`Nano Banana Pro` / `Veo 3.1`) frequently drift hero furniture forward/sideways across sequential cuts whenever an actor stands near a piece of furniture or when prompts anchor furniture to a single vague wall (`"against the right wall"`). This skill locks physical room architecture and furniture placement across every cut of a scene.

---

## 1. The Four Invariant Laws

1. **Law 1 — Architectural Sandwich Anchoring (`[BACK_LANDMARK] < [HERO_FURNITURE] < [FRONT_LANDMARK]`)**:
   - NEVER anchor hero furniture using a single vague wall reference (`"against the right wall"`). Every prompt MUST lock hero furniture **between two immutable architectural landmarks**:
     - **`SET_LIVING` Oak TV Console (`tv_cabinet_oak` + `@XamDaiCa`)**: **STRICTLY in the deep back-right corner (`screen x ~ 50%–68%`) flush against the right wall STRICTLY BETWEEN the black-framed glass balcony door (behind/left) AND the perpendicular red terracotta breeze-block divider (in front/right)** matching `@REF_SET_LIVING_V2`. **STRICTLY FORBIDDEN**: sliding the oak TV console or `@XamDaiCa` forward in front of the red terracotta breeze-block divider (`screen x > 74%`) or spawning a second oak cabinet!
     - **`SET_KITCHEN` Left Console (`6`-char wide)**: **STRICTLY on the far-left living-room side (`screen x ~ 0%–14%`) TO THE LEFT OF the red terracotta breeze-block divider**, while the brushed-silver refrigerator (`18%–36%`) and the single oak dining table (`38%–88%`) remain strictly to the right of the divider.

2. **Law 2 — Non-Occluding 3D Actor-to-Furniture Sightline Corridor**:
   - In `scripts/render_3d_layout.mjs`:
     - Orient `SET_LIVING`'s red terracotta breeze-block divider **perpendicularly** jutting out from the right wall (`BoxGeometry(0.66, rh, 0.16)` at `[1.06, rh/2, -1.24]`) IN FRONT OF `tv_cabinet_oak` (`[0.74, 0.0, -2.08]`, `@XamDaiCa` perched at `[0.68, 0.50, -2.04]`) and BEHIND `fridge_brushed_silver` (`[1.34, 0.0, -0.78]`), matching `REF_SET_LIVING_V2.png` 1:1.
     - Never place a standing/kneeling mid-room actor (`@BoCoi`) on the perspective ray blocking the back-right console (`x >= 0.40, z ~ -1.25`). Stage mid-room actors at `x <= 0.24` (`screen x <= 0.53`) so both the Left-to-Right `180°` axis (`actor < console`) AND the unoccluded sightline to the back-right console (`screen x ~ 0.62`, strictly left of the terracotta divider at `screen x ~ 0.76`) hold simultaneously!

3. **Law 3 — Single-Furniture Direct-Zoom Isolation & Zero Stray Foreground Repoussoir**:
   - On `TABLETOP_WAIST_UP` direct zooms (`03j`), explicitly enforce **`SINGLE DINING TABLE LOCK [02d]`**: the zoomed foreground honey-oak tabletop at the bottom of the frame IS the ONLY dining table in the kitchen — strictly **ZERO** second empty dining table behind the characters (only cream kitchen cabinets, tiled backsplash, stove/sink, and silver fridge appear behind them!).
   - In `SET_LIVING`, keep the immediate foreground clean open honey-oak hardwood planks — **NEVER** inject `"warm-oak chair"` corner repoussoir that spawns a stray blurred wooden dining-chair backrest in the living room.

4. **Law 4 — Automated OpenCV Spatial-Zone Furniture & Perch Drift Gate (`[02d-CABINET-DRIFT]`)**:
   - Enforced post-render by `scripts/verify_perceptual_and_master_qc.py` (`Detector 1E`): on every `SET_LIVING` wide keyframe containing `@XamDaiCa`, OpenCV detects the terracotta breeze-block column (`x_breeze`) and `@XamDaiCa`'s cool blue-grey + dark-sunglasses perch centroid (`x_xam`) and **automatically fails any shot where `x_xam > 0.74 * w` or `x_xam > x_breeze`** (proving the TV console drifted forward in front of the terracotta partition).

---

## 2. Verification & Sync Commands
```powershell
# Re-render 3D Standee guides, run perceptual + cabinet-drift QC, and sync Gate 0 across all episodes:
node scripts/render_3d_layout.mjs --series dai-chien-chung-cu --episode <ep> --mode standee --preview-sheet
uv run python scripts/verify_perceptual_and_master_qc.py --series dai-chien-chung-cu --episode <ep> --mode keyframe
uv run python scripts/sync_and_audit_skills.py --all-episodes --auto-refresh
```
