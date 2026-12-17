---
name: 03i-bridge-ai-continuous-camera
description: Selective BRIDGE AI (Veo 3.1 First & Last Frame) continuous one-take camera glides ([KF_prev -> KF_curr]) paired with 3-Layer Miniature Diorama Depth & Living Micro-Life across all episodes and series.
---

# 03i — Selective `BRIDGE AI` Continuous Camera & 3-Layer Diorama Depth (Shared Core)

Adapts the **`TAKE + BRIDGE AI (Veo 3.1 First & Last Frame)`** one-take camera technique (`e:\Googlechorme\2D camera.mp4`) specifically for **3D Hand-Sculpted Matte Plasticine Stop-Motion** — delivering deep 3-plane tabletop parallax and seamless camera travel between key room moments with **ZERO** green-screen spill, **ZERO** cardboard foot-sliding, and **ZERO** extra Phase 1 image credits.

---

## 1. Why Hybrid `TAKE + BRIDGE AI` Beats Raw 2D Green-Screen Billboards for 3D Claymation
1. **Preserves Physical 3D Clay Lighting & Contact Shadows**: Raw Three.js blockout sets cannot replace `Nano Banana Pro`'s warm `3200K/3800K` matte-clay miniatures, and chroma-key green screens clash with `Mướp Cam`'s lime-green bib while exposing flat billboard bottoms on bare honey-oak planks.
2. **Protects Dialogue Scale & Lip-Sync**: Spoken `Omni 1.2` dialogue shots (`TAKE`) stay strictly locked on static Multi-Cam setups (`03h` + `04e`), while selective **`BRIDGE AI (Veo 3.1 - Fast · Khung hình Đầu + Cuối · 4s)`** glides handle the dramatic spatial transitions (`[Start = KF_<prev_sid>, End = KF_<sid>]`).
3. **Zero Video-Frame Generation Loss**: Both `KF_<prev_sid>` and `KF_<sid>` are clean 1st-generation `1K/2K` PNG keyframes already rendered in Phase 1 (`0` extra Phase 1 credits, zero compressed video-to-image degradation).

---

## 2. Three Qualified `BRIDGE AI` Spatial Archetypes (Auto-Selected, Max `4` / Episode)
`scripts/export_flow_dom_macros.py` (`select_cinematic_bridge_transitions`) automatically selects up to `max_bridges_per_episode = 4` high-impact transitions per episode (overrideable per shot in `compiled_storyboard.json` via `"bridge_from_prev": true | false`):
1. **`CROSS_ZONE_DIORAMA_GLIDE` (Priority `90`)**:
   - Connects open interior zones (`SET_LIVING <-> SET_KITCHEN` laterally across the terracotta breeze-block column & silver fridge on continuous honey-oak planks, or `SET_FOYER <-> SET_LIVING`) within the same time-of-day.
2. **`ELEVATION_CRANE_BRIDGE` (Priority `85`)**:
   - Connects `HIGH_ANGLE_PERCH` (e.g. `XAM_DAI_CA` perched on the `54cm` oak TV console) ↔ `SET_LIVING` floor/rug cast via one smooth vertical 3D crane/tilt glide.
3. **`DRAMATIC_PUSH_PULL_BRIDGE` (Priority `75`)**:
   - Connects wide ensemble staging ↔ `MACRO_INSERT` / `MEDIUM_TABLE_CLOSEUP` prop or reaction reveal (smooth 3D dolly push-in or pull-out).

**Hard Exclusions**:
- NEVER bridge across Day ↔ Night time jumps.
- NEVER bridge across a closed exterior hallway door (`SET_HALLWAY` unless door is explicitly open).
- NEVER bridge into the final hard-cut cliffhanger (`true_payoff_cliffhanger`) unless explicitly overridden with `"bridge_from_prev": true`.
- NEVER bridge when either adjacent shot is `REMOTION_MOTION_STILL_0CREDIT` or `REUSE_CACHED_VIDEO_0CREDIT`.
- **Anti-Character-Drop Bridge Guard**: NEVER auto-bridge same-room shots when an active character in `KF_prev` disappears from `KF_curr` (e.g., 2-character floor dialogue -> 1-character tight perch shot, except pure 0-char prop `MACRO_INSERT`/`TOP_DOWN_INSERT`), because Veo 3.1 First & Last Frame interprets the omitted character as walking/running off-screen mid-conversation!

---

## 3. Double Frame-Lock QC & Zero-Cut NLE Splice
1. **Google Flow `Khung hình` (`Frames`) Generation (`scripts/flow_browser_zero_token.mjs`)**:
   - Attaches `[Start = KF_<prev_sid>, End = KF_<sid>]` (`VEO_BRIDGE_FIRST_LAST`, `Veo 3.1 - Fast`, `4s`, `9:16`, `x1`).
   - Saves to `renders_draft/<sid>_bridge_raw.mp4` (`pro-draft`) or `renders/<sid>_bridge_raw.mp4` (`ultra-final`).
   - **Double Frame Guard**: Validates BOTH `Frame 0` against `renders/<prev_sid>_start.png` (`F0_MAE <= 22.0`) AND `Last Frame` against `renders/<sid>_start.png` (`F_END_MAE <= 28.0`), enforced again in `scripts/verify_perceptual_and_master_qc.py`.
2. **Untouched Bitstream Copy + Full-Trajectory Remotion Splice (`score_episode_audio.py` + `Root.tsx` + `EpisodeMaster16x9.tsx`)**:
   - **NEVER chop off the tail** of a First-to-Last bridge clip (truncating `-t 2.1` would cut off the camera halfway before reaching `KF_<sid>`!).
   - `score_episode_audio.py` strips only audio via `-c:v copy -an` (`renders/<sid>_bridge_trimmed.mp4`, `100%` untouched raw Veo color & bitstream) and computes `bridge_playback_rate = clamp(raw_dur / target_dur, 1.0, 1.75)` (~`1.6x` -> smooth `~2.1s–2.5s` glide across the entire trajectory from `KF_<prev_sid>` straight onto exact `Frame 0` of `KF_<sid>`).
   - Remotion disables incoming J-Cut visual overhang whenever `bridgeFrames > 0` and extends continuous BGM + Zone Ambience cleanly across the camera glide.

---

## 4. 3-Layer Miniature Diorama Depth & Living Micro-Life
1. **3D Foreground Corner Repoussoir (`scripts/render_3d_layout.mjs`)**:
   - On wide room setups (`SET_LIVING`, `SET_KITCHEN`), places a subtle non-occluding foreground corner depth anchor tucked strictly into the extreme `8%–13%` bottom corner margin (verified against projected character coordinates so it NEVER overlaps any character!).
2. **Phase 1 `3-LAYER DIORAMA DEPTH` Prompting (`scripts/compile_and_audit_prompts.py`)**:
   - Guides `Nano Banana Pro` to build 3 distinct depth planes: softly defocused `10%` corner foreground edge → razor-sharp mid-room tactile matte clay cast with grounded floor contact shadows → recessed architectural background with warm/cool practical light falloff (strictly zero giant blurred foreground shoulders).
3. **Phase 2 Ambient Micro-Life (`<= 1,850 chars`, `03g` Safe)**:
   - Kitchen food/tea shots: faint warm steam wisps drifting above table bowls + natural staggered blinks on silent listeners with sealed lips.
   - Daytime living room shots: faint balcony leaf breeze in deep background + natural staggered blinks on silent listeners with sealed lips.

---

## 5. Verification Commands
```powershell
uv run python scripts/compile_and_audit_prompts.py --series <slug> --episode <ep_id>
uv run python scripts/export_flow_dom_macros.py --series <slug> --episode <ep_id> --use-3d-guide
node scripts/render_3d_layout.mjs --series <slug> --episode <ep_id> --preview-sheet
```
