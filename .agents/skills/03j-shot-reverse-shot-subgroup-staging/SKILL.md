---
name: 03j-shot-reverse-shot-subgroup-staging
description: Enforces Full-Occupancy Wide Shots (<= 6 characters with 100% present cast) paired with True Direct-Zoom ("zoom trực tiếp") Shot/Reverse-Shot Sub-Group Staging (1-3 characters) across all episodes (ep02a+). Prohibits vanishing characters in wide frames, requires dedicated tight 3D camera frustums (HUMAN_WAIST_UP / TABLETOP_WAIST_UP / PET_FLOOR_CLOSEUP / MACRO_FLOOR_SHARDS) on every sub-group shot so off-group seats/floor/console are 100% cropped out of frame, and preserves 100% direct REF_<CHAR> fidelity within Google Flow's 6-chip ceiling.
---

# 03j — Full-Occupancy Wide vs. True Direct-Zoom Sub-Group Staging Law (All Series)

Google Flow Phase 1 (`Nano Banana 3` / `Nano Banana Pro`) accepts at most **`6` reference chips** per generation:
- Chip #1: **`GUIDE_<shot_id>`** (3D Metric Standee spatial/scale blueprint)
- Chip #2: **`REF_SET_<ROOM>`** (clean room architecture) or **`KF_<base_plate>`** (verified occupied room plate)
- Chips #3–#6: **Up to `4` direct character turnaround sheets (`REF_<CHAR>`)**

---

## 1. The Four Invariant Laws

1. **Law 1 — Full Cast Occupancy on Every Wide / Unzoomed Shot (`<= 6` Characters, ZERO Vanishing People)**:
   - Whenever a wide or medium-wide room shot shows the room's seats, yellow baby highchair, floor, or TV console, **100% of physically present room occupants (up to `6` characters) MUST appear in frame**.
   - **STRICTLY FORBIDDEN**: Deleting `2–3` characters from a wide room camera while leaving their wooden chair, pastel-yellow baby highchair, floor area, or oak TV console visibly empty!
   - If a beat connects both tabletop and floor (or establishes the room) and cannot be zoomed directly onto `1–3` characters, keep **all** physically present characters (`4–6`) in the wide shot. For `5–6` character wide shots, attach `[GUIDE_<sid>, KF_<base_plate>] + 4 prioritized REF_*` (putting pets & newly entering cast first) so all `5–6` characters receive 100% reference coverage within Google Flow's `6`-chip ceiling.

2. **Law 2 — Sub-Group Shots (`1–3` Characters) ONLY via Genuine Direct Camera Zoom (`zoom trực tiếp`)**:
   - A shot may stage a `1–3` character sub-group (`subgroup_shot: true`, `tight_framing_exempt: true`) **ONLY** when both the 3D Standee camera (`scripts/render_3d_layout.mjs`) AND the Nano Banana prompt execute a **genuine direct tight camera zoom (`subgroup_cam_mode`)** that crops `100%` of off-group characters' chairs, yellow highchair, floor, and TV console outside the `9:16` frame:
     - **`HUMAN_WAIST_UP` (`1–2` standing humans)**: `85mm` waist-up medium close-up cutting bottom edge at human waist (`y >= 0.64m`) — **ZERO floor, ZERO rug, ZERO pets, ZERO low TV console**.
     - **`TABLETOP_WAIST_UP` (`2–3` dining-table humans)**: `85mm` waist-up tabletop close-up cutting bottom edge at the `0.75m` oak dining tabletop / highchair tray (`y >= 0.67m`) — **ZERO floor planks, ZERO floor pets, ZERO living-room TV console**.
     - **`PET_FLOOR_CLOSEUP` (`1–2` floor pets)**: low `85mm` floor close-up zooming directly onto `@MuopCam` & `@CauVang` filling `45%–55%` of vertical height (`y <= 0.60m`) — **ZERO dining tabletop, ZERO yellow baby highchair, ZERO refrigerator, ZERO humans, ZERO TV console top**.
     - **`SPA_GROOMING_TABLE` / `SPA_TUB_CLOSEUP` (dual-elevation table + bath-tub staging)**: when a shot stages an elevated table pet (`@MuopCam`, `y = 0.72m`) beside a submerged bath-tub pet (`@CauVang`, `y > 0.15m` chest-deep inside the stainless tub behind `foamTop`), the `9:16` 3D camera frustum MUST keep **100% of visible characters** cleanly inside `screen_center_x ∈ [0.15, 0.88]` (never cropping the secondary tub listener off-screen, which causes Nano Banana to invent floating/floor positions and bloated scale). **Submerged-in-Tub Posture Override**: whenever a pet sits chest-deep inside a bath tub, NEVER prepend unconditional `"MUST stand upright anthropomorphically on TWO short hind legs"` or floor-plane `OTS_LOW` `"full-body silhouettes"` clauses; emit a chest-deep submerged lock where legs & lower belly remain 100% hidden beneath opaque foam & tub rim.
     - **`MACRO_FLOOR_SHARDS` (`0`-char prop insert)**: tight downward macro zoom directly onto floor props/shards — **ZERO wide empty room**.
     - **`HIGH_ANGLE_PERCH` (`1` perched cat)**: tight zoom onto `@XamDaiCa` on the low oak TV console beside the terracotta breeze-block divider, with smooth elongated warm honey-oak hardwood floor planks beneath the console legs (**ZERO terracotta/ceramic floor tiles**).

3. **Law 3 — 180° Axis & Clean Chip Isolation**:
   - Every sub-group zoom shot preserves the exact Left-to-Right `180°` axis order from the establishing wide shot, attaches `100%` direct `REF_<CHAR>` chips for every visible character alongside `GUIDE_<sid>` and `REF_SET_<ROOM>`, and enforces `STRICT SUB-GROUP SHOT/REVERSE-SHOT CAST LOCK` (never inventing omitted characters).
   - Cross-shot Bridge AI (`03i`) never auto-bridges across wide-to-zoomed cast cuts (`subgroup_cam_mode` mismatches).

4. **Law 4 — Automated Gate 0, Gate 2 & Gate 3 Enforcement (`ep02a+`)**:
   - Enforced across all active non-ep01 episodes by `scripts/render_3d_layout.mjs`, `scripts/compile_and_audit_prompts.py`, `scripts/export_flow_dom_macros.py`, `scripts/ai_director_continuity_engine.py`, `scripts/verify_perceptual_and_master_qc.py`, and `scripts/sync_and_audit_skills.py`.

---

## 2. CLI Workflow
```powershell
# Re-render 3D Standee guides with direct-zoom frustums & verify Gate 0 parity across the entire series:
node scripts/render_3d_layout.mjs --series dai-chien-chung-cu --episode <ep> --mode standee --preview-sheet
uv run python scripts/sync_and_audit_skills.py --all-episodes --auto-refresh
```
