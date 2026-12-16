---
name: 03b-physical-staging-ensemble-director
description: Default Studio AI-Director Layer (combining tuoxie0102/ai-director-skill Causal Continuity Engine, Nano Banana Pro 2x2/3x3 Master Storyboard Grid-to-Slice, 4-character ensemble staging, physical slapstick pounce choreography, and ep_02_short viral Vietnamese prosody). Active by default for ALL series.
---

# 03b — AI-Director Causal Continuity, `2x2/3x3` Master Grid & Ensemble Staging (Global Default)

This skill is **ACTIVE BY DEFAULT across ALL series** (`config/studio.config.json -> director_and_grid_defaults.enabled_for_all_series = true`). Run `scripts/ai_director_continuity_engine.py` and `scripts/slice_storyboard_grids.py` automatically in every episode pipeline.

## 1. AI-Director Storyboard Continuity Engine (`tuoxie0102/ai-director-skill` Pattern)
Before generating any image, `scripts/ai_director_continuity_engine.py` builds and validates a continuous **World-State Ledger** across shots `1..N`:
1. **Door & Threshold State Machine (`CLOSED -> OPENING -> OPEN -> CLOSED`)**:
   - When a guest rings/knocks from a ceiling-lit corridor, the interior reaction shot MUST show the door **100% SOLIDLY CLOSED** with **ZERO doorway light wedge and ZERO fake floor shadows**.
   - Only AFTER a human physically turns the handle (`OPENING / OPEN`) can guests appear in the doorway.
2. **Physical Action-Attempt -> Slapstick Payoff Chain (`BOAST -> LUNGE/POUNCE -> BACKFIRE`)**:
   - Whenever dialogue announces a physical stunt (`"vồ con gián"`, `"chộp"`, `"nhảy bổ"`, `"đạp"`), the next shot MUST depict the character **physically executing the lunge/leap/slam in mid-action** (e.g., `Mướp Cam` leaping airborne slamming both paws onto the floor and missing as the cockroach takes flight), followed by the comic backfire! Static talking-head cuts across a physical stunt are blocked by Gate 2.
3. **Two-Tier Multi-Character Ensemble Framing (`3–5` Characters in One Frame)**:
   - Arrival, greeting, and family dining scenes MUST include **Two-Tier Ensemble Master Shots** (`Mẹ + Bà + Chó + Mèo` in the same `9:16` frame):
     - **Upper Human Tier (`24%–28%` vertical height, ceiling `<= 30.5%` living / `<= 34.5%` kitchen)**: Compact chair-fit humans (`Mẹ Vuông`, `Bà Tròn`, `Bố Còi`) at doorway or behind/around the `75cm` dining table (`02b` Canonical Scale Table).
     - **Lower Floor Pet Tier (`CAU_VANG 15%–19%`, `MUOP_CAM 13.5%–17.5%` vertical height)**: Bipedal pets standing upright on two short hind legs strictly below human knee & `42cm` stool level reacting in the foreground!

## 2. Master Occupied Set Plate First & `Nano Banana Pro 2x2 / 3x3 Master Grid` Pipeline
Eliminates shot-by-shot scale drift, vanishing background cast, lighting mismatch, and manual per-shot fixing:
0. **Anchor-First Master Occupied Set Plate**: Render & verify **1 Master Occupied Set Plate (`9:16`)** per `(scene_id, room_anchor_id)` first (`export_flow_dom_macros.py` automatically chains `KF_<MASTER_SID>` onto dependent same-room shots via `03h`; keep `anchor_edit_prompt < 950 chars` and rely on SHA1 content-hash chip names `KF_<SID>_<6hex>` so updated masters bust cache cleanly).
1. **Group Consecutive Same-Set Shots into Cohesive Grids**:
   - **`2x2` Grid (`4` panels in `9:16` `2K` `1512x2688` canvas)**: Default for 4-shot scene beats (`Panel 1 Top-Left`, `Panel 2 Top-Right`, `Panel 3 Bottom-Left`, `Panel 4 Bottom-Right`). Because $\frac{W/2}{H/2} = \frac{9}{16}$, every panel has exact native `9:16` geometry!
   - **`3x3` Grid (`9` panels in `9:16` `4K` canvas)**: Used when a continuous scene has `6–9` shots in a single room.
2. **Single-Canvas Token Consistency**:
   - Attach the scene's `REF_SET_*` + participating `REF_<CHAR>` sheets (`<= 6` total) and render all 4 (or 9) panels in **ONE `Nano Banana Pro` generation** separated by thin `4px` solid black divider lines (`ZERO panel numbers, ZERO text, ZERO captions`).
3. **Deterministic OpenCV Auto-Slicing (`scripts/slice_storyboard_grids.py`) & `REF_*` Head-Ratio Lock**:
   - Automatically detects horizontal & vertical divider lines, trims `100%` of divider borders + safety margin, center-locks `9:16`, and upscales via `lanczos4` + subtle `unsharp` to `renders/<shot_id>_start.png` (`756x1344`).
   - **CRITICAL `1:3` HEAD-RATIO RULE**: NEVER run a secondary `Nano Banana Pro` quadrant extraction on a `2x2` grid without attaching the character's canonical `REF_<CHAR>` sheet! For extreme geometric caricatures (e.g., `MUOP_CAM`'s `1:3` tiny tangerine head + solid black bead eyes), attach `REF_MUOP_CAM` directly on full `9:16` `1K` renders so head-to-belly ratio and black bead eyes never inflate into a `1:1.4` white-sclera kitten head.

## 3. Universal `ep_01_short` 4-Layer Immutable Voice Lock, 100% Untouched Raw Veo Color & 4-Frame Temporal QC
1. **4-Layer Google Flow Voice Lock (Mandatory Across ALL Series)**:
   - **Layer 1 (`2-Chip Video Lock`)**: Spoken shots attach ONLY `["KF_<SID>", "VOICE_<SPEAKER>"]` (`1` chip `["KF_<SID>"]` on silent shots; NEVER attach `16:9` `REF_<CHAR>` in Phase 2 Video).
   - **Layer 2 (`1 Speaker / Clip + Sealed Listener Lips`)**: Max `1` speaking character per shot; every other character in frame gets `listens silently with lips sealed and keeps mouth tightly closed`.
   - **Layer 3 (`Immutable Vocal-Tract Anchor + Unhurried Distinct Articulation + Safe Prosody`)**: Reads `flow_voice_ingredient` + `immutable_vocal_anchor` from `series/<slug>/assets/characters/character_roster.json` and emits verbatim: `speaks clearly at a comfortable unhurried pace pronouncing every syllable distinctly in natural Northern Vietnamese with <immutable_vocal_anchor>, sounding <safe_emotion>: "<Dialogue>"`. **Strictly ban** pitch-warping words (`screaming`, `shrieking`, `raspy`, `hoarse`, `gravelly`, `high-pitched`, `squeaky`, `khàn`).
   - **Layer 4 (`Dry Room Acoustics & 100% Raw Veo Color Preservation`)**: End every video prompt with `Clean dry indoor room acoustics, strictly NO background music, NO singing, NO subtitles`, paired with `score_episode_audio.py` `word_timings` + `F0` consistency guard, and **strictly preserve 100% of Google Veo's original video color (`0` FFmpeg `eq`/`colorbalance`/`unsharp`, `0` LAB histogram grading, `0` Remotion CSS `contrast`/`saturate` filter)**.
2. **4-Timestamp Temporal Morph & Prop-Scale Gate (`5%, 36%, 66%, 90%`)**: Always inspect `dist/video_audit_4frame_strips.png` across all 4 timestamps per clip AND ensure container props (e.g. braised fish jar/box) are physically smaller than the carrier basket they came out of (`~60%` basket width).
