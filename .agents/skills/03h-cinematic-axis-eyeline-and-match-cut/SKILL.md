---
name: 03h-cinematic-axis-eyeline-and-match-cut
description: Continuity Editing, 180-Degree Axis, Automatic 3/4 Conversational Eyeline Vectors, Locked Multi-Cam Focal Rig (zero auto-FOV scale drift), Room-Master Plate Chaining, and Zero-Drift Visual-Overhang J-Cut/L-Cut transitions across all episodes and series.
---

# 03h — Cinematic 180° Axis, `3/4` Eyeline Lock, Multi-Cam Focal Lock & Seamless Match-Cuts (Shared Core)

Eliminates the 4 classic multi-shot continuity defects in AI stop-motion episodes:
1. Characters staring straight into the lens like passport photos instead of looking at each other when speaking,
2. Character heights oscillating 15%–30% between cuts in the same room due to per-shot camera FOV drift,
3. Room occupants vanishing mid-conversation when switching between wide and diagonal dialogue angles,
4. Stiff, choppy cuts between consecutive dialogue lines or missing physical transitions.

---

## 1. 180-Degree Conversation Axis & Automatic `3/4` Eyeline Vectors (`[03h-EYELINE-LOCK]`)
1. **Strict 180-Degree Line of Action (`[03h-180-AXIS-VIOLATION]`)**:
   - Once two or more characters establish a Left-to-Right spatial order (`characters_left_to_right`) in a room block, all subsequent wide and `3/4` diagonal (`OTS_LOW`, `REACTION_CUTAWAY`) shots in that room block MUST stay on the **same side of the 180° conversation axis** so the left character remains screen-left and the right character remains screen-right unless an explicit physical crossing motion is staged.
2. **Automatic `3/4` Facing & Eyeline Target Inference (`render_3d_layout.mjs` + `compile_and_audit_prompts.py`)**:
   - Whenever `len(characters_left_to_right) >= 2`, characters NEVER default to deadpan `"front"` lens stares:
     - **Active Speaker (`mouth_state == "speaking"`)**: Turns **`3/4` toward their primary addressee** (left of addressee -> `angled 3/4 screen-right facing <Addressee> with direct eye contact`; right of addressee -> `angled 3/4 screen-left facing <Addressee> with direct eye contact`; floor pet addressing `XAM_DAI_CA` on the right-wall TV cabinet -> `angled 3/4 looking up-right toward the boxy grey clay cat on the oak TV shelf`; shelf cat addressing floor cast -> `angled 3/4 looking down-left toward the floor cast`).
     - **Silent Listeners (`mouth_state != "speaking"`)**: Turn **`3/4` toward the active speaker** (`angled 3/4 screen-left/right watching <Speaker> intently with lips sealed`).
   - **Active Speaker Face-Visible Lock (`[03h-SPEAKER-FACE-VISIBLE]`)**: NEVER stage a speaking character in `"3/4 back-right"`, `"3/4 back-left"`, `"back to the camera"`, or `"from behind"`! If Frame 0 hides the speaker's face, Veo spins them toward the camera to lip-sync and hallucinates a completely alien face. Always stage speakers in **open `3/4 front-left` / `3/4 front-right` conversational profile** so both eyes and mouth are 100% visible in Frame 0 while angled toward their partner.
   - **Silent Listeners Sealed-Mouth Phase 1 Lock**: Every non-speaking character (`mouth_state == "closed_silent"`) automatically receives `"with lips 100% closed sealed"` in Phase 1 `nano_banana_start_prompt` so Phase 1 never draws an open-mouthed listener that tempts Veo into double-talking.

---

## 2. Locked Multi-Cam Focal Rig — Zero Per-Shot `autoFramePortrait` FOV Drift
To keep character pixel heights `100%` consistent with the Canonical `9:16` Scale Table (`02b`) from cut to cut:
1. **Fixed Room Camera Presets (`scripts/render_3d_layout.mjs`)**:
   - Every `(set_id, camera_rig)` pair uses an **immutable `(position, lookAt, fov)` camera preset**:
     - `CAM_A_WIDE_MASTER` (`TWO_TIER_ENSEMBLE` / `STANDARD_WIDE`): Fixed room master focal length (`FOV 50°–54°`) locking full architecture and furniture horizon 1:1.
     - `CAM_B_DIAG_3Q_LEFT` / `CAM_B_DIAG_3Q_RIGHT` (`OTS_LOW` / `REACTION_CUTAWAY`): Complementary `3/4` conversational camera shifted `>= 30°` horizontally along the safe side of the 180° axis at true miniature scale (**zero** giant blurred foreground shoulder bloat!).
     - `CAM_C_PERCH_OR_INSERT` (`HIGH_ANGLE_PERCH`, `MEDIUM_TABLE_CLOSEUP`, `MACRO_INSERT`, `TOP_DOWN_INSERT`, `WORMS_EYE_LOW`).
2. **Stage-Zone Clamping Instead of FOV Mutation**:
   - NEVER back the camera out or widen `camera.fov` (`54° -> 72°`) per shot when a character stands near a frame edge! Instead, `clampCharacterIntoFrustumSafeZone()` gently pulls edge-clipping character `(x, z)` coordinates `8–20cm` inward inside the locked camera's `9:16` safe stage zone (`sx in [0.11, 0.89]`), keeping furniture size and character height ratios 1:1 identical across every cut.

---

## 3. 30-Degree Rule & Anti-Jump-Cut Shot Progression (`[03h-FLAT-JUMPCUT-RUN]`)
- **Ban Static Same-Camera Talking Runs**: Never chain `>= 4` consecutive spoken shots in the same room on an identical static `TWO_TIER_ENSEMBLE` / `STANDARD_WIDE` setup without a `>= 30°` complementary diagonal angle (`OTS_LOW`), `HIGH_ANGLE_PERCH`, `MACRO_INSERT`, or `REACTION_CUTAWAY`.
- **Recommended Scene Rhythm**:
  `CAM_A_WIDE_MASTER` (Establish full cast & geography) -> `CAM_B_DIAG_3Q_LEFT` (Speaker A `3/4` right) -> `CAM_B_DIAG_3Q_RIGHT` (Speaker B `3/4` left counter) -> `CAM_C` (`MACRO_INSERT` / `HIGH_ANGLE_PERCH` clue or deadpan reaction) -> `CAM_A_WIDE_MASTER` (Ensemble payoff).

---

## 4. Automatic Room-Master Occupied Plate Chaining & Non-Macro Occupancy Lock
1. **Auto-Chained `KF_<MASTER_SID>` (`scripts/export_flow_dom_macros.py`)**:
   - Within every continuous `(scene_id, room_anchor_id)` block, the first full-cast wide shot is automatically registered as the **Room-Master Occupied Plate (`KF_<MASTER_SID>`)**.
   - Subsequent same-room wide/diagonal shots automatically attach `KF_<MASTER_SID>` inside their Phase 1 reference chips (respecting Flow's `<= 6` chip cap) whenever no manual `KF_*` anchor was specified, guaranteeing 1:1 continuity of lighting, floor planks, furniture height, and background cast.
2. **Strict Non-Macro Occupancy (`scripts/ai_director_continuity_engine.py`)**:
   - `[02b-OCCUPANCY-DROP]` applies across ALL room/conversational shots (`TWO_TIER_ENSEMBLE`, `STANDARD_WIDE`, `OTS_LOW`, `DOORWAY_BACKLIT`, `REACTION_CUTAWAY`), exempting **ONLY** true tight focus shots (`MACRO_INSERT`, `TOP_DOWN_INSERT`, `HIGH_ANGLE_PERCH`, `WORMS_EYE_LOW`) or shots explicitly tagged `"tight_framing_exempt": true`.

---

## 5. Match-on-Action & Zero-Drift Visual-Overhang `J-Cut / L-Cut`
1. **Match-on-Action Causal Bridges**:
   - Any vertical elevation change (`TV shelf <-> floor`), posture transition (`standing <-> kneeling`), or physical state jump (`neat hair -> messy bun`, `intact prop -> moved/broken prop`) MUST cut *on the physical motion* via an action/bridge beat rather than teleporting between static states.
2. **Zero-Drift Visual-Overhang `J-Cut` (`score_episode_audio.py` + `EpisodeMaster16x9.tsx`)**:
   - On consecutive same-scene spoken dialogue turns (excluding scene openers, tactical-silence catastrophe cuts, impact-shake shots, and final cliffhangers), `score_episode_audio.py` assigns `j_cut_lead_sec = 0.18` (`5` frames at `30fps`):
     - Incoming Shot `N+1` starts both its `<OffthreadVideo>` and `<Audio>` at `startFrame[N+1]` in **100% `0.00ms` Frame-0 lip-sync** (`playbackRate: 1.0`).
     - Outgoing Shot `N` extends its listener/reaction video tail by `5` natural frames (`0.17s`) over the start of Shot `N+1` (whenever `rawFrames >= durFrames + 5`) while Shot `N+1`'s opening breath/consonant & Foley pre-lap cleanly underneath, followed by a crisp cut onto Shot `N+1` already mid-articulation — delivering authentic cinema J-Cut flow with zero lip-sync drift and zero video re-encoding filters.

---

## 6. Verification Commands
```powershell
uv run python scripts/ai_director_continuity_engine.py --episode <ep_id>
uv run python scripts/compile_and_audit_prompts.py --series <slug> --episode <ep_id>
node scripts/render_3d_layout.mjs --series <slug> --episode <ep_id>
```
