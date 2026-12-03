# Series Evidence-Supported Lessons — Đại Chiến Chung Cư

> Series-specific lessons & prompt calibrations for `dai-chien-chung-cu`.

- **[2026-11-28 | dccc-8th-floor-spatial-lore]** (series `dai-chien-chung-cu`)
  - *Symptom*: Attaching `SET_LIVING` (which looks North toward the balcony glass door) on entrance doorway shots (`sh08..sh11`) caused Nano Banana Pro to turn the balcony glass door into the front wooden door with outdoor balcony railings behind Grandma; also standing pet poses (`sh04`) without stool-underside height cap inflated Mướp Cam above 42cm.
  - *Root Cause*: Missing canonical 4th-wall `180°` reverse-angle concept plate (`SET_FOYER_ENTRANCE.png`) and corridor plate (`SET_HALLWAY_802.png`), plus unconstrained standing-bipedal pet height.
  - *Prevention*: Locked 4-wall 360° Master Set (`SET_LIVING` North balcony, `SET_KITCHEN` East kitchen, `SET_FOYER_ENTRANCE` South 180° windowless entrance door with sofa on right & cabinet on left, `SET_HALLWAY_802` exterior elevator corridor) and enforced `<42cm` stool-underside ear-height cap in `dccc-8th-floor-spatial-lore/SKILL.md`.

- **[2026-11-28 | dccc-foyer-bipedal-and-corridor-axis]** (series `dai-chien-chung-cu`)
  - *Symptom*: (1) Foyer V1 still showed a sofa and TV-like cabinet and revealed elevator doors directly opposite Door 802 contrary to Shot 07's perpendicular corridor; (2) Shot 06 added a dog leash; (3) Shots 07, 09, 13 drew Cậu Vàng on 4 legs; (4) Shot 08 drew Mướp Cam's head too wide from behind.
  - *Root Cause*: Attaching `REF_SET_LIVING` / `REF_SET_HALLWAY_802` leaked sofa and center-frame elevator into foyer shots, and quadruped verbs (`leading`, `sits`, `crouches`) overrode Cậu Vàng's bipedal character design.
  - *Prevention*: Locked sofa-free `SET_FOYER_ENTRANCE` V2 (85cm cream louvered shoe rack + pink/blue slippers + 3-peg wall hook), plain opposite corridor wall when Door 802 opens, global `ALWAYS STANDING UPRIGHT ON TWO SHORT HIND LEGS` + `ZERO LEASH` on `CAU_VANG`, and `3x narrower tangerine head from behind` on `MUOP_CAM`.
