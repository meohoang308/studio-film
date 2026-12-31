---
name: zhs-02-tactical-diorama-and-remotion-hud
description: Dark Graphic-Novel / Tactical 3D Diorama visual direction & Remotion HUD architecture distilled from madhavsomani/animation-skills (case-file-explainer), remotion-dev/skills (remotion-best-practices), and vidmoat/skills. Enforces 4-tier hybrid credit shielding (<=30% AI motion, >=20% Remotion vector HUD/diagrams), consistent storm-noir palette, REF_SURVIVOR_YOU silhouette lock, and -14.0 LUFS broadcast audio.
---

# ZHS-02 — Tactical Diorama Visuals & Remotion HUD Craft

Distilled from:
- `madhavsomani/animation-skills/case-file-explainer`: Charcoal tactical room aesthetic, glowing single-accent routing lines, clean diagram cards, zero clutter.
- `remotion-dev/skills/remotion-best-practices`: `interpolate()` / `spring()` determinism, `calculateMetadata`, clean frame-quantized timing, `OffthreadVideo`.
- `vidmoat/skills`: Audio ducking (`-26 dB`), crisp transitions, zero dead air, `-14.0 LUFS` delivery.

## 1. Visual Identity & Palette Lock (Non-Uncanny Graphic-Novel / Diorama)
- **Background Charcoal**: `#0B111A` | **Card Slate**: `#111827` | **Storm Steel Blue**: `#1E3A5F`
- **Emergency Amber**: `#F59E0B` | **Lethal Crimson**: `#DC2626` | **Survival Emerald**: `#10B981`
- **Recurring Avatar (`REF_SURVIVOR_YOU`)**: Rim-lit silhouette survivor wearing charcoal tactical rain jacket with subtle amber hood seam and matte backpack. Avoid close-up photoreal human faces in AI prompts to keep art direction unified and uncanny-free. **No Detached POV Hands**: never prompt floating first-person hands emerging from frame edges beside seats/bodies (prevents mismatched hand/thigh anatomy); instead frame standalone hero objects mounted on dashboards/tables/stands or full upper-body third-person `REF_SURVIVOR_YOU` silhouettes.

## 2. 4-Tier Hybrid Visual Budget (`16:9`, `1920x1080`)
- **`flow_motion` (`<= 20%`, target `~15%`)**: Cold open hero cuts + climax storm impacts on Google Flow `16:9` (Ultra or Pro auto-cleaned via `flow-watermark-cleaner`). **Anti-rate-limit lock**: always run single-window (`--projects 1 --gen-res 720p --skip-pro-draft-gate --no-stream-postproc`) on `acc_735` to prevent `'hoạt động bất thường'` throttling. **Anti-hallucination lock**: every Phase 2 I2V prompt prepends `STRICT FRAME-0 OBJECT LOCK` banning new lamps, props, doors, or floating objects.
- **`wan_local` (`<= 15%`, target `~10%`)**: Atmospheric weather B-roll (clouds, rain, water surge, dust) via local ComfyUI Wan 2.2 (`$0`).
- **`grid_parallax` (`~50%`)**: `2x2` `16:9` Master Grids sliced cleanly into `1920x1080` plates with auto-trimmed white gutter lines & dark pillarboxes (`scripts/slice_storyboard_grids.py`), plus deterministic Remotion Ken Burns push, storm shake synced to `wind_mph`, and rain/debris layers.
- **`remotion_hud` (`>= 20%`)**: Pure-code React/SVG tactical assets (`DopplerRadarMap`, `VenturiOverpassDiagram`, `HouseShelterFloorplan`, `ChecklistScorecard`) — `$0` AI credits and unmistakable YPP transformative originality.
- **US Documentary Long Subtitles**: Always keep `burnSubtitles: false` on `16:9` Long Masters (ship `dist/subtitles_en.srt` for native YouTube CC); keep bold Decision Fork cards/text on `9:16` Shorts. **Strictly zero debug/internal text on screen**: never render raw `visual_prompt`, `beat_id`, or `visual_tier` inside production Remotion compositions (`verify_survival_qc.py --mode master` enforces this automatically).

## 3. Audio Layer Discipline & Multi-Mode QC Gates
- Voice: **Kokoro-82M CUDA (`am_onyx`, `dynamic_cadence: true` -> `0.91x`/`0.95x`/`1.00x`)** in `.venv-voice`, with clean edge-trimming (`0.22s` standard gap, `0.90s` pre-reveal silence) and real-WAV Shorts duration hard-guard (`<= 60.0s`).
- Procedural Copyright-Free 8-Layer SFX: Dynamic wind roar scaled to `wind_mph`, distant siren sweep, radar pings, sub-bass tension drone (`-26 dB` ducked under voice), heartbeat pulse on Decision Forks, impact thuds.
- Final Master: `-14.0 LUFS (±1.0)`, True Peak `<= -1.0 dBTP`, `-c:v copy` muxing + stripped metadata (`-map_metadata -1`).
- **Mandatory Automated QC (`scripts/verify_survival_qc.py`)**: Run `--mode phase1` (border-bleed + `16:9` + sharpness) before Phase 2 video, `--mode phase2` (resolution + duration + motion delta + sharpness) before Remotion render, and `--mode master` (LUFS + `yuv420p` + non-black spot-check) before release.
