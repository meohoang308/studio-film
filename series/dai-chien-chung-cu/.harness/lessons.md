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

- **[2026-12-05 | 03d-color-band-and-01b-northern-dialect-lock]** (studio-wide + `dai-chien-chung-cu`)
  - *Symptom*: (1) `ep01a` opening living shots (`sh02`: `HSV sat=88.3, val=163.5`) looked washed-out (`nhạt`), while late kitchen shots (`sh20..sh27`: `sat=132.5..147.9, val=128..135, Black_P05=49`) looked overly dark & oversaturated (`đậm quá`); (2) `MUOP_CAM` switched from Northern Hanoi accent (`f0 ~ 291 Hz`) in early shots to a shouting Southern accent (`f0=400 Hz`, `cos_ref=-0.247`) in climax shot `ep01_sc04_sh27`.
  - *Root Cause*: (1) Diverging daytime `COLOR_SCRIPT_PRESETS` (`ACT_WARM_MORNING_BAO` backlit window haze vs `ACT_CRISIS_LOW_KEY` deep shadows), re-anchoring `sh02_start.png` from compressed `sh16_raw.mp4`, and missing saturation-band QC; (2) Southern regional words (`MÁ ƠI`, `Ủa`, `Anh Xám coi`) + ALL-CAPS screaming lines + high-arousal prosody (`frantic`) hijacked Google Omni 1.2's dialect & timbre away from `@VOICE_MUOP_CAM`.
  - *Prevention*: Locked all daytime indoor presets to `BALANCED_DAYTIME_3800K_LOCK` (`HSV sat in [94, 134]`, `V_mean in [132, 180]`), banned video-frame Phase 1 re-anchoring, added Southern dialect & `>= 4` ALL-CAPS bans in Gate 1 + Layer 3 Hanoi phonology lock in Gate 2, and added Detector 1D (Color Saturation/Exposure Band) + Detector 6 (16kHz MFCC+F0 Vocal Drift) in `scripts/verify_perceptual_and_master_qc.py` (`04d`).
