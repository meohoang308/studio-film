---
name: 03c-visual-comedy-cinematography
description: Edgar Wright / Aardman / Pixar visual-comedy camera grammar & Storyboard Cinematography Gatekeeper. Enforces Scale-Contrast Rig (OTS Low-Angle, High-Angle Sniper Perch, Worm's-Eye, Macro Insert, Top-Down, Doorway Backlit), Walter Murch Eye-Trace cuts, max 2 consecutive single-character shots, >=40% dynamic shots, Show-Don't-Tell action inserts, and Chekhov 3-Touch visual tracking.
---

# 03c — Visual Comedy Cinematography & Storyboard Gatekeeper (Shared Core)

Active across **ALL series** alongside `03-clay-cinematic-director` and `03b-physical-staging-ensemble-director`. Eliminates flat eye-level talking-head ping-pong and "Tell, Don't Show" exposition.

## 1. Storyboard Cinematography Hard Guardrails (Enforced by Gate 1/2 Python Auditors)
1. **`max_consecutive_single_shots <= 2`**: Strictly FORBID 3 or more consecutive single-character talking shots. Break runs with a `TWO_SHOT_OTS`, `HIGH_ANGLE_PERCH`, `MACRO_INSERT`, `TWO_TIER_ENSEMBLE`, or `REACTION_CUTAWAY`.
2. **`min_dynamic_shots_ratio >= 0.40`**: At least **40%** of shots in every episode MUST use an explicit non-flat `camera_shot_type`:
   - `OTS_LOW`: Over-the-shoulder low-angle placing foreground character's back/ear softly blurred (`f/2.8 bokeh`, 15–22% frame edge) framing the rival across depth.
   - `HIGH_ANGLE_PERCH`: Elevated `30°` downward sniper-perch angle (e.g., from atop TV cabinet beside celadon vase looking down at the living-room floor arena).
   - `WORMS_EYE_LOW`: Floor-level `20cm` lens tilting upward from pet perspective toward looming human slippers, aprons, and dining table underside.
   - `MACRO_INSERT`: `1.5s–2.5s` silent prop/action close-up (zero lip-sync! Ideal for `Veo 3.1 - Fast` `Khung hình`): e.g., doorbell finger press, paw nudging vase rim `2cm`, slipper slam, cockroach antennae/wings opening, braised-fish jar reveal.
   - `TOP_DOWN_INSERT`: Overhead `90°` table/floor layout reveal (shattered shards + sky-blue banknotes + folded yellow heart note, or kibble vs braised fish).
   - `DOORWAY_BACKLIT`: Dramatic doorway backlight casting elongated shadows across floor planks.
   - `TWO_TIER_ENSEMBLE`: Full-room 3–5 character upper human tier + lower floor pet tier.
3. **`show_dont_tell_enforcement = true`**: Any dialogue announcing a physical action/disaster (`vồ`, `nhảy`, `cào tung`, `đập`, `hẩy`, `rơi vỡ`, `xòe cánh`, `phóng tới`) MUST have an explicit visual action or `MACRO_INSERT` shot depicting the event rather than having characters merely recount it afterwards.
4. **`chekhov_twist_tracker`**: Every episode MUST track `visual_plant_shot_id`, `mid_episode_reminder_shot_id`, and `double_twist_payoff_shot_id` in `compiled_storyboard.json` (so clues are planted visually from the opening act, e.g., `Xám Đại Ca` accidentally nudging the celadon vase with a soft paper-rustle sound in Ep 1A!).
5. **Walter Murch *Rule of Six* & `Eye-Trace Cut`**: When shot `N` ends with a character darting their gaze toward screen-left or screen-right (or upward to a shelf), shot `N+1` places the target subject/prop in that exact quadrant so cuts feel seamless and theatrical.

## 2. Scale-Safety Compatibility Rule (Never Break Series Lore)
- Even on `OTS_LOW`, `WORMS_EYE_LOW`, and `HIGH_ANGLE_PERCH`, strictly preserve all series physical invariants (`dccc-8th-floor-spatial-lore`: bipedal 2-legged pets, `1:3` tiny tangerine cat head with solid black bead eyes, chair-fit human scale, short-necked celadon vase `REF_SET_LIVING_V2`, and zero metric numbers or hex strings in visual prompts).
