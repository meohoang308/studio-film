---
name: 03c-visual-comedy-cinematography
description: Edgar Wright / Aardman / Pixar visual-comedy camera grammar & Storyboard Cinematography Gatekeeper. Enforces Scale-Contrast Rig (OTS Low-Angle, High-Angle Sniper Perch, Worm's-Eye, Macro Insert, Top-Down, Doorway Backlit), Walter Murch Eye-Trace cuts, max 2 consecutive single-character shots, >=40% dynamic shots, Show-Don't-Tell action inserts, and Chekhov 3-Touch visual tracking.
---

# 03c — Visual Comedy Cinematography & Storyboard Gatekeeper (Shared Core)

Active across **ALL series** alongside `03-clay-cinematic-director` and `03b-physical-staging-ensemble-director`. Eliminates flat eye-level talking-head ping-pong and "Tell, Don't Show" exposition.

## 1. Storyboard Cinematography Hard Guardrails (Enforced by Gate 1/2 Python Auditors)
1. **`max_consecutive_single_shots <= 2`**: Strictly FORBID 3 or more consecutive single-character talking shots. Break runs with a `TWO_SHOT_OTS`, `HIGH_ANGLE_PERCH`, `MACRO_INSERT`, `TWO_TIER_ENSEMBLE`, or `REACTION_CUTAWAY`.
2. **`min_dynamic_shots_ratio >= 0.40`**: At least **40%** of shots in every episode MUST use an explicit non-flat `camera_shot_type`:
   - `OTS_LOW`: True-scale `3/4` diagonal two-character conversational medium-wide angle keeping BOTH miniature characters crisp at true scale on the same floor plane (STRICTLY FORBID shoving a giant blurred foreground shoulder/back into the lens that inflates apparent character scale or deforms `1:3` silhouettes!).
   - `HIGH_ANGLE_PERCH`: Elevated `30°` downward sniper-perch angle (e.g., from atop TV cabinet beside celadon vase looking down at the living-room floor arena).
   - `WORMS_EYE_LOW`: Floor-level `20cm` lens tilting upward from pet perspective toward looming human slippers, aprons, and dining table underside.
   - `MACRO_INSERT`: `1.5s–2.5s` silent prop/action close-up (zero lip-sync! Ideal for `Veo 3.1 - Fast` `Khung hình`): e.g., doorbell finger press, paw nudging vase rim `2cm`, slipper slam, cockroach antennae/wings opening, braised-fish jar reveal.
   - `TOP_DOWN_INSERT`: Overhead `90°` table/floor layout reveal (shattered shards + sky-blue banknotes + folded yellow heart note, or kibble vs braised fish).
   - `DOORWAY_BACKLIT`: Dramatic doorway backlight casting elongated shadows across floor planks.
   - `TWO_TIER_ENSEMBLE`: Full-room 3–5 character upper human tier + lower floor pet tier.
3. **`show_dont_tell_enforcement = true`**: Any dialogue announcing a physical action/disaster (`vồ`, `nhảy`, `cào tung`, `đập`, `hẩy`, `rơi vỡ`, `xòe cánh`, `phóng tới`) MUST have an explicit visual action or `MACRO_INSERT` shot depicting the event rather than having characters merely recount it afterwards.
4. **`chekhov_twist_tracker`**: Every episode MUST track `visual_plant_shot_id`, `mid_episode_reminder_shot_id`, and `double_twist_payoff_shot_id` in `compiled_storyboard.json` (so clues are planted visually from the opening act, e.g., `Xám Đại Ca` accidentally nudging the celadon vase with a soft paper-rustle sound in Ep 1A!).
5. **Walter Murch *Rule of Six* & `Eye-Trace Cut`**: When shot `N` ends with a character darting their gaze toward screen-left or screen-right (or upward to a shelf), shot `N+1` places the target subject/prop in that exact quadrant so cuts feel seamless and theatrical.
6. **Conversational `3/4` Eye-Line Law (ZERO Back-Turned Dialogue)**:
   - Whenever Character A speaks to Character B inside the same frame (whether side-by-side on the floor, seated behind a dining table, or foreground-to-background shelf like `MUOP_CAM` talking to `XAM_DAI_CA` on the TV cabinet), **BOTH characters MUST turn `3/4` toward each other with locked visual eye-lines** (e.g., left character angled `3/4` right toward right character; foreground character angled `3/4` side-back looking UP-RIGHT toward a shelf occupant while keeping their expressive `3/4` face & belly visible to camera).
   - **STRICTLY FORBID** dialogue keyframes where the speaker faces straight forward toward the camera with their **back turned to their listener**, or two sparring characters staring dead-straight forward like passport photos.
   - **Zero Negative-Word Priming in Video Prompts**: Never mention `"big chibi head"` or `"white sclera"` inside negative clauses of Veo/Omni motion prompts; describe positive visual locks instead (`"keep exact compact Frame-0 tiny flat-topped head and 1:3 chubby pear clay body 100% locked"`).

## 2. Scale-Safety Compatibility Rule (Never Break Series Lore)
- Even on `OTS_LOW`, `WORMS_EYE_LOW`, and `HIGH_ANGLE_PERCH`, strictly preserve all series physical invariants (`dccc-8th-floor-spatial-lore`: bipedal 2-legged pets, `1:3` tiny tangerine cat head with solid black bead eyes, chair-fit human scale, short-necked celadon vase `REF_SET_LIVING_V2`, and zero metric numbers or hex strings in visual prompts).
