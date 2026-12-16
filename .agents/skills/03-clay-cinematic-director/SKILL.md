---
name: 03-clay-cinematic-director
description: Translates 3D blockouts and scripts into tactile stop-motion miniature prompts for Nano Banana Pro and Veo 3.1, enforcing dual color-temperature practical lighting, 3-layer depth, Expression Atlas faceplates, and 4 physical clay acting laws.
---

# 03 — Tactile Stop-Motion Cinematography & Clay Acting Director (Shared Core)

Transforms sterile AI renders into handcrafted **Aardman / Laika / Wes Anderson** miniature stop-motion cinema.

## Mandatory Directing Rules
1. **Motivated Dual-Temperature Lighting**:
   - Ban `"bright lighting"` and `"cinematic lighting"`.
   - Always specify 2 physical apartment light sources with contrasting Kelvin temperatures (e.g., `3200K warm tungsten kitchen pendant` vs. `5600K cool balcony daylight`) + `subtle soft rim light` + `subtle thumbprint matte-clay micro-texture`.
2. **3-Layer Depth & Scale-Safe Lens Lock**:
   - Wide ensemble & human room shots: `35mm lens, f/4–f/5.6` keeping full room architecture, furniture horizon, and all miniature characters crisp at true scale (`strictly ban "close-up", "medium-wide", "medium-full", "upper body from waist up"` on human shots!).
   - Diagonal conversational two-shots (`OTS_LOW`): True-scale `3/4` diagonal framing keeping BOTH speaking partners sharp on the same floor plane without giant blurred foreground shoulders (`03h-cinematic-axis-eyeline-and-match-cut`).
   - Silent Prop Macro (`MACRO_INSERT` ONLY): `50mm macro prime lens, natural shallow depth of field` reserved strictly for `1.5s–4s` non-speaking prop/paw inserts.
3. **Motivated Camera Grammar**: Exactly **ONE** camera behavior per `4s/6s/8s` shot (`locked_static_wes_anderson`, `imperceptibly_slow_dolly_in`, or `smooth_rack_focus`).
4. **Expression Atlas + 4 Soulful Clay Acting Laws**:
   - Map `start_expr` and `end_expr` to pre-baked character Expression Atlas IDs (`neutral`, `smug_side_eye`, `shocked_jaw_drop`, `angry_pout`, `deadpan_blink`, `crying_comic`).
   - Apply the 4 acting laws and 4-tier Ensemble Staging in [clay_acting_and_lighting.md](./references/clay_acting_and_lighting.md).
   - Append `keeps mouth tightly closed` for every character with `mouth_state == "closed_silent"`.
5. **Veo 3.1 / Omni 1.2 Anti-Realism & Start-Frame Lock (Mandatory on ALL Video Prompts)**:
   - **Why**: In Google Flow `Thành phần` (`Ingredients to Video`), attaching a realistic Vietnamese `@VOICE_*` chip alongside generic nouns (`"tabby cat"`, `"golden puppy"`, `"young mom"`) without repeating the clay toy material lock causes `Omni 1.2` to discard the clay Start-Frame and hallucinate **photorealistic live-action humans and furry animals**!
   - **Header Lock**: Every `veo_movement_prompt` MUST open with:
     `STRICT START-FRAME & SCALE LOCK: use the attached 9:16 cartoon image as the exact 1:1 pixel-locked starting frame (Frame 0 MUST match the attached image 100%) with a 100% stationary locked camera (STRICTLY NO zoom-in, NO camera push-in, NO cropping, NO reframing, NO enlarging characters); keep the entire room architecture, furniture distance, floor planks, and compact small character heights 100% locked from frame 0 to the end.`
   - **Per-Character Clay Material & Bipedal Verb Lock**: Expand every character in both Phase 1 and Phase 2 prompts with `hand-sculpted 3D stop-motion matte plasticine and wax-clay miniature finish (chalky matte clay surface, subtle thumbprint texture, zero specular highlights, zero CGI sheen, zero plush fur, zero photorealism, no real animal fur, no live-action human skin)` — strictly avoid glossy toy or smooth CGI tokens, and ban positive quadruped verbs (`sniff`, `crouch`, `crawl`, `knead`, `sprawled on four legs`) on bipedal cartoon pets as well as ear-stretching (`perk/stretch ears`) or cross-entity `wing/flying` bleed onto puppies.
   - **Solo-Frame & Off-Screen Entity Lock**: Whenever `len(characters_left_to_right) == 1`, inject `SOLO SINGLE-CHARACTER FRAME (strictly ONLY 1 character in the entire shot, clean empty frame corners with zero other creatures)` and strip off-screen nouns (`"newcomer"`, `"listener"`, off-screen `@Handles`).
   - **Zero Metric Numbers in Video Prompts**: NEVER include numeric measurements (`42cm`, `75cm`, `30cm`, `1:3`) inside `veo_movement_prompt` — `Omni 1.2` renders `"42cm"` as literal white caption text on the floor! Use relative spatial phrasing (`"staying well below the round wooden stool top"`) and end with `NO text, NO numbers, NO Vietnamese words, NO labels on walls.`
6. **Compile & Run Gate 2 Linter**:
   ```powershell
   uv run python scripts/compile_and_audit_prompts.py --series <slug> --episode <ep_id>
   ```
   Must achieve `DRAMATURGY_AUDIT_PASS` with zero forbidden adjectives, zero metric numbers in video prompts, and full anti-realism locks.
