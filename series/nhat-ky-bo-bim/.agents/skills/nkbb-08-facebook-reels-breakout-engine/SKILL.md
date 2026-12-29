---
name: nkbb-08-facebook-reels-breakout-engine
description: >-
  Facebook Reels Million-View Breakout Architecture distilled from the 2026-12-27 live forensic
  WebAudio & Reels Grid audit comparing NhatKyBoBim (437-6.2K views) against viral family comedy
  benchmark Bong Soc Family (1.7M-89M views). Enforces 0.0s child-eye-level medium close-up hooks
  (40%-55% fill), Zero Dead-Air 3-layer breakout audio (Frame-0 Foley + ducked warm acoustic bed +
  real baby giggle payoff + 13.5s-16.5s smart trim), borderless no-spoiler video for global Meta
  distribution, smart warm color contrast anchors, and 1-line curiosity captions with 1-tap Page
  Subscribe deep-links across all episodes of series/nhat-ky-bo-bim.
---

# Facebook Reels Breakout Engine (`nkbb-08-facebook-reels-breakout-engine`)

*Distilled from the empirical **2026-12-27 Live Channel Audit** of `https://web.facebook.com/NhatKyBoBim/reels/` (8 Reels, 14 followers, `437–6.2K` views, `76%–77%` dead-air silence `< -35 dBFS`, `1%–3%` CCTV face size, `0.0s` top spoiler box) vs `Bông Sóc Family` (`1.1M` followers, `1.7M–89M` views, `-6.6 dBFS` Frame-0 crunch transient, `40%–60%` child-eye-level face fill, zero text spoilers, `/subscribenow` pinned comment).*

## Law 1 — `0.0s` Child-Eye-Level Medium Close-Up Hook (`40%–55%` Face/Prop Fill, ZERO 4m CCTV Wide Opening)
- **NEVER open Shot 1 (`0.0s`) with a distant 3.5–4.5m `STANDARD_WIDE` room shot** showing ceiling slabs, wall air-conditioner units, and tiny `1%–3%` baby faces (`ep25+` Gate 1 `[NKBB-08-HOOK]` blocks `STANDARD_WIDE` on Shot 1!).
- **Mandatory Shot 1 Framing (`BABY_EYE_LEVEL_HANDHELD_POV`, `MEDIUM_TWO_SHOT` or `OTS_LOW`)**:
  - Crouch the camera at child eye-level **`0.85m–1.15m`** from the foreground child/baby so their adorable expression + vivid hero prop (flaky golden croissant, colorful picture book, snack bag, toy) fill **`40%–55%` of the vertical `9:16` frame** immediately at `t = 0.0s` with **ZERO ceiling or air-conditioner dead space**.
  - Stage parents (`@BoMinh`, `@MeLinh`, `@BaMai`) in **3-layer deep-focus midground/background right behind the child's shoulder** — iPhone `24mm f/1.8` small-sensor hyperfocal sharpness keeps both foreground child and background parents clearly legible simultaneously without pulling back 4 meters!

## Law 2 — Zero Dead-Air Acoustic Engine (`< 5%` Silence, Frame-0 Transient, `-22.5/-30 dB` Ducked Warm Bed, Real Baby Giggle Payoff & Tight `13.5s–16.5s` Trim)
Raw Flow clips average `0.5s–1.0s` of `-35 dBFS` silence at `0.0s` plus `6–7s` silent stretches (`76%` dead air), causing viewers with sound on to swipe away at `t = 4–6s`. Enforced automatically inside `scripts/package_candid_episode.py`:
1. **Smart Dead-Air Trim (`13.5s–16.5s` High-Completion Loop Target)**:
   - On spoken clips, detect real speech onset/offset via `48kHz` `50ms` RMS envelope: trim leading dead silence down to **`<= 0.14s`** (speech starts immediately after cut!) and cap trailing silence at `0.34s` (preserving `100%` raw Veo `bt709` colors with zero `-vf` color filters).
   - On silent visual-comedy clips, trim excess tail stasis to tight **`3.5s`** (`3.8s` on final payoff shot for crisp `0.5s` hard-cut loop replay!).
2. **3-Layer Authentic Family Audio Mix (`series/nhat-ky-bo-bim/assets/audio_bank/`)**:
   - **Layer A — Frame-0 Diegetic Foley Transient (`t = 0.02s`)**: Mix subtle crisp pastry/wrapper rustle (`sfx/foley_snack_rustle.wav`, `0.65s`, `-16 dBFS` peak) right at Frame 0 so `0.0s–0.5s` RMS is **always `> -24 dBFS`**.
   - **Layer B — Warm Playful Acoustic/Pizzicato Comedy Bed**: Mix `bgm/bgm_playful.wav` at **`-22.5 dBFS` RMS** across silent visual-comedy sections, smoothly sidechain-ducked `-8 dB` down to **`-30.0 dBFS` RMS** during spoken Hanoi Northern dialogue (`100ms` ramps) — eliminating `-35 dBFS` dead silence while keeping natural home-video authenticity.
   - **Layer C — Real Non-Verbal Baby Giggle & Puppy Sniff Accents**: On silent shots featuring `@ThuCungMochi`, layer a quiet real puppy sniff (`voices/VOICE_CUN_MOCHI.wav`, `-19 dBFS`); on silent shots featuring `@BeDau`, layer a joyful 9-month infant coo/giggle burst (`voices/VOICE_BE_DAU.wav`, `-15.4 dBFS`).
3. **2-Pass EBU R128 Brickwall Mastering (`-c:v copy`)**: Lock final clean master & FB Reels export to **`-14.0 ± 0.9 LUFS`** and **`True Peak <= -1.0 dBTP`**.

## Law 3 — Borderless No-Spoiler Video & Close-Up Face Cover Thumbnail (Unlocks Global Non-VN Distribution)
- **REMOVE Top `0.0–2.2s` ALL-CAPS Vietnamese Spoiler Banner & Bottom Payoff Explainer Box** on `FB_REELS_9x16_1080p.mp4` (`fb_reels_breakout_mode: true`):
  - Never spoil the ending twist in Frame-0 text — viewers must stay through the final second to see what happened (`Completion Rate > 90%`).
  - Keeping the upper frame clean and text-free unlocks **Meta Unconnected Global Distribution** across non-Vietnamese markets (`Indonesia, Philippines, US, Brazil, India`) where silent baby/pet physical comedy scales to `10M–89M` views.
  - Keep ONLY: (a) a subtle small translucent brand mark `"Nhật Ký Bố Bỉm"` at top-left safe zone `(64, 168)`, and (b) compact 1-line spoken dialogue pills (`<= 6` words) strictly inside Meta Safe Zone (`L56 / R148 / B420`) during active speech only.
- **Emoji-Safe Close-Up Face Cover (`THUMBNAIL_*_9x16_1080x1920.png`)**:
  - Default `thumb_shot` to the tightest high-emotion close-up (`SH04` or `SH02`), with max `4–5` bold curiosity-gap words (`zero` spoiler!) and mandatory non-BMP emoji stripping before PIL rendering so missing-glyph tofu boxes (`▯`) NEVER appear again.

## Law 4 — Smart High-Contrast Visual Pop Against Beige Camouflage (Zero Waxy AI Faces)
- **Rotate `35%–45%` Outdoor / High-Contrast Episodes (`SET_OUTDOOR_*`)**: Schedule at least `1–2` outdoor outings every `3–4` episodes (sunny green park lawn, garden cafe, colorful supermarket, warm night festive promenade — proven by the channel's #1 `6.2K` Noel outdoor hit).
- **Indoor Warm Color Anchors**: Keep 100% locked `REF_*` human faces/outfits and raw uneven iPhone daylight, while placing **2 warm saturated real-world color anchors** in frame (e.g., terracotta-crimson & mustard-gold cotton throw pillows on the beige sofa + vivid golden-amber food / illustrated picture book / bright red fruit in the foreground) so every Reel pops off the mobile 3-column grid.

## Law 5 — `1`-Line Curiosity-Gap Caption + Global-Friendly Hashtags + `1`-Tap Page Subscribe Funnel
- **Main Facebook Reels Caption (`1` short line `<= 85` chars, ZERO twist spoiler — `[NKBB-08-NO-SPOILER]`)**: Tease ONLY the setup/excuse and end on curiosity (`"..."`), NEVER naming the twist payoff!
- **3 Hybrid Brand + Global-Discovery Hashtags**: Use `#NhatKyBoBim #baby #cute` (or `#NhatKyBoBim #<SeasonalTag> #baby` on seasonal/holiday episodes) — zero generic spam tags (`#viral`, `#fyp`, `#reels`, `#xuhuong`), 100% compliant with `lint_fb_reels_copy` while tapping Meta's global baby/family interest clusters.
- **Pinned First Comment with 1-Tap Follow Deep-Link**: Automatically include `https://www.facebook.com/61597528151007/subscribenow?surface=pinned_comments` in `[Bình luận đầu tiên tự ghim]` to convert cold Reels viewers into Page followers at scale.

## Law 6 — `3`-or-`4`-Shot Beat Economy, Q&A Dialogue Adjacency & Prop-Occlusion Physics Gate (`[NKBB-08-QA-ADJACENCY]` + `[NKBB-08-OCCLUSION-PHYSICS]`)
*Distilled from the 2026-12-27 Episode 25 editorial audit (`SH02` forward-feeding limb inversion & premature theft cutaway between Question `SH01` and Denial `SH03`).*

1. **3-Shot Ultra-Tight Option (`10.5s–12.5s` Trimmed — Zero Filler Cutaways)**:
   - Whenever Shot 1 (`0.0s` Hook) **already visually establishes BOTH the hidden mischief AND the accomplice/pet threat** (e.g., Sister hiding croissant behind her back while `@ThuCungMochi` is right behind sniffing it) and asks a direct question (`?`), cut **directly** from Shot 1 (Question) -> Shot 2 (Instant Denial/Excuse) -> Shot 3 (Surprise Empty-Hand / Betrayal Payoff).
   - **NEVER pad a clean 3-beat joke into 4 shots** with a redundant middle cutaway that repeats Shot 1 or prematurely reveals the theft *before* the character delivers their denial (`[NKBB-08-QA-ADJACENCY]` hard compiler gate on `ep25+`).
2. **Prop-Occlusion & Disembodied-Limb Ban (`[NKBB-08-OCCLUSION-PHYSICS]`)**:
   - **NEVER prompt disembodied frame-edge hands/fingers holding food or props** (`"far-left edge shows ... fingers/hand holding"`, `"cropped off-frame ... only hand visible"`) while omitting the holding character from `characters_left_to_right`. Without the character's torso/shoulder orientation and `REF_<CHAR>` chip in frame, diffusion priors default to a forward-facing knee & forward-reaching hand feeding the pet — inverting `"hiding behind back"` into `"deliberately feeding"`.
   - Any shot depicting a `"behind-the-back"` (`behind her/his back`, `sau lưng`) hidden-prop interaction MUST keep the hiding character's full upper torso & shoulder orientation in `characters_left_to_right`.
3. **Single-Cavity Open Container Rule (`[NKBB-08-SINGLE-CAVITY-PROP]`)**:
   - **NEVER animate mid-clip lid-prying (`prying at the lid / pry open the lid`)** on food tins/boxes in Phase-2 video (causes Veo/Omni to hallucinate bizarre 2-compartment/double-lid morphs when Frame 0 shows an open tin!). Always start with a **single-cavity undivided open container** (`strictly one single undivided round compartment, zero internal dividers, separate flat lid already resting beside on the mat`) and have the child simply hold or pick up a single cookie/snack piece.
4. **Anti-Floor-Toy-Duplication Rule (`exclude_stacking_rings` + Static Floor Props Lock)**:
   - Exclude loose plastic `stacking rings` / donut rings from foreground clutter around moving baby feet/hands (`exclude_stacking_rings: true` / automatically stripped on `nkbb_08_breakout` & `ep25+`) and enforce `"strictly static floor props with zero new toys or extra objects appearing mid-shot"` in every Phase-2 video prompt so optical-flow disocclusion around kicking feet never spawns duplicate circle toys mid-clip.
   - Disembodied frame-edge limb ban (`[NKBB-08-OCCLUSION-PHYSICS]`) ALSO forbids `"edge of @Char's sleeve/arm/hand visible on far left/right"` when the character is omitted from `characters_left_to_right`.
5. **No Unanchored Off-List Characters or Intruding Limbs (`[NKBB-08-NO-UNANCHORED-CHAR]`)**:
   - **NEVER** mention or depict a character, peeking face (`"mom peeking"`), or intruding limb/sleeve (`"dad's hand/sleeve"`, `"mom's arm"`, `"sister's sleeve"`) unless that character is included in `characters_left_to_right` with their `REF_<CHAR>` chip attached. Omitting the character from `characters_left_to_right` causes Nano Banana 3 / Veo to hallucinate wrong identities (Mom's face instead of Dad in `ep11`, stranger peeking behind crib in `ep12`) or disembodied limbs leaning on furniture (`ep13`).
6. **Canonical Bedroom Axis & Locked Seat Coordinate (`[NKBB-08-BEDROOM-AXIS]`)**:
   - In `SET_BEDROOM_CRIB` (`REF_SET_BEDROOM_CRIB.png`), strictly obey **LEFT = white wooden bedroom doorway + oak nightstand**, **CENTER = single wooden queen bed with cream upholstered headboard** (`strictly ONE bed in the room, zero background bed behind characters seated on the bed`), **RIGHT = natural beechwood slatted baby crib + window curtain**. Never prompt a `"right doorway"`.
   - Keep any character seated on the bed at **ONE consistent bed coordinate** across cuts in the same scene (e.g., front-center foot edge of the queen bed throughout `SH01 -> SH02 -> SH03`) so actors never teleport between bed edges.
7. **Single-Sided Solid-Opaque-Backed Mirror Rule (`[NKBB-08-SINGLE-SIDE-MIRROR]`)**:
   - **NEVER** prompt a thin rear-facing swivel tabletop mirror between camera and baby (diffusion priors render transparent or 2-sided mirror glass reflecting floor props on the back side). Always use a **single-sided floor/play mirror with a thick solid opaque grained oak wooden backing board** angled `45 degrees` open so ONLY the single front reflective surface faces the baby/camera while the rear/outer side shows unmistakable solid opaque wood (`zero rear glass, zero transparency`).
