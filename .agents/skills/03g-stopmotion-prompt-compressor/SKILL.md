---
name: 03g-stopmotion-prompt-compressor
description: Stop-Motion Prompt Compressor & Anti-Slop Linter (distilled from jnMetaCode/ai-shortfilm-prompts & badgids/Story-Film-Skills prompt-qc). Compresses Phase 2 Veo prompts to <=1650 chars, eliminates CGI/Disney token conflicts, enforces 12fps 'filmed on twos' stop-motion stutter, and locks pet feet to Frame-0 spots.
---

# Stop-Motion Prompt Compressor & Anti-Slop Linter (`03g`)

## Purpose
Prevent Google Veo 3.1 / Omni 1.2 prompt bloat (>3,500 chars) and semantic token conflicts ("Pink Elephant" CGI drift) that cause smooth glossy CGI shading, fluid interpolation, and foreground character zoom/enlargement.

## Hard Rules
1. **Prompt Length Ceiling:** Keep every Phase 2 `veo_movement_prompt` at **`<= 1,650` characters** (`<= 1,850` hard fail in `compile_and_audit_prompts.py`). Front-load `CONCRETE PHYSICAL ACTION` and `STRICT START-FRAME & SCALE LOCK`.
2. **Cadence Over Interpolation:** Every video prompt MUST include **`filmed on twos (12fps step-frame stop-motion stutter, zero smooth fluid interpolation)`**.
3. **Purely Positive Tactile Clay Language:**
   - Strictly FORBIDDEN outside dialogue quotes in Phase 1 & Phase 2 prompts: `pixar`, `glossy`, `squash-and-stretch`, `airbrushed`, `specular catchlights`.
   - Use purely positive tactile cues (`hand-pressed chalky matte plasticine clay`, `visible thumbprints and uneven clay facets`, `solid matte-black bead eyes`).
4. **Compact Cast Compression (`CLAY_VIDEO_CHAR_LABELS`):** Keep each character descriptor to `<= 140` characters of positive clay geometry & costume cues, relying on the pixel-locked Start Frame (`KF_*`) for full geometry. Retain mandatory silent-character locks (`keeps mouth tightly closed`, `listens silently with lips sealed`) and exact universal 4-layer `ep_01_short` `@VOICE_*` speech lock verbatim.
5. **Floor-Spot Anchor Lock:** When pets (`MUOP_CAM`, `CAU_VANG`) appear in static-camera shots, explicitly lock `feet glued to exact Frame-0 floor marks (zero walking forward toward camera)`.
