---
name: 03d-disney-acting-and-color-script
description: Infuses tactile Aardman/Laika/Bao stop-motion soul layers into Nano Banana Pro & Google Flow / Veo while keeping 100% untouched raw Google Veo color in post. Enforces 3-Beat Tactile Clay Micro-Acting on Twos (12fps step-frame Eye-Dart -> Hand-Moved Clay Weight Shift -> Dry Matte Settle), Living Background breeze, All-Zone Color Script, and vulnerability empathy core.
---

# 03d — Tactile Stop-Motion Soul Acting on Twos & Color Script (Shared Core)

Eliminates the "frozen clay statue reading lines under flat cream light" syndrome while obeying **100% Raw Google Veo Color Preservation** in post-production (`0` FFmpeg/CSS color filters) and **12fps 'filmed on twos' matte plasticine physics** (`03g`).

## 1. 3-Beat Tactile Clay Micro-Acting on Twos (`veo_movement_prompt` — Safe for Veo 3.1 / Omni 1.2)
Never write a single flat verb (`"pats his belly"`) and never use rubbery CGI elasticity tokens. Structure every character's acting into **3 crisp 12fps step-frame stop-motion clay beats with feet glued to their Frame-0 floor spots**:
1. **Beat 1 — `Step-Frame Eye-Dart & Anticipation` (`0.0s–0.9s`)**: Solid matte-black clay bead eyes dart toward the conversational partner (`03h` `3/4` eyeline) and double-blink cleanly; head turns `3/4` `4–6` frames before torso; slight chin tuck before speaking.
2. **Beat 2 — `Hand-Moved Clay Weight Shift & Overlapping Gesture` (`0.9s–3.5s`)**: Tactile hand-animated plasticine posture shifts slightly while both stubby feet remain planted on their exact Frame-0 spots; short clay arms/tail gesture in discrete `12fps filmed on twos` increments synced to speech without rubbery stretching or head inflation.
3. **Beat 3 — `Dry Matte Settle & Micro-Reaction` (`3.5s–end`)**: Shoulders settle down cleanly; tail tip flicks once in step-frame cadence; quiet closing clay eyelid blink holds expression without morphing.

## 2. Living Background Rule (World That Breathes)
Whenever a window, glass balcony door, sheer curtain, potted plant, or warm steam dish appears in the background, append a subtle ambient motion cue in `veo_movement_prompt`:
- `Subtle living background: potted balcony leaves sway gently in a light breeze and sheer curtains breathe faintly while the camera and architecture remain 100% locked.`

## 3. Pixar Color Script & Unified Daytime Exposure (`color_script_lighting` — Baked Into Phase 1 Keyframes ONLY!)
Because post-production **NEVER touches Google Veo's raw colors**, emotional lighting progression MUST be engineered cleanly at Phase 1 `Nano Banana Pro` without creating jarring `nhạt` (washed-out haze) vs `đậm quá` (dark shadow crush) jumps between daytime indoor scenes:
- **Unified Daytime Color & Exposure Band (`BALANCED_DAYTIME_3800K_LOCK` — `ACT_WARM_MORNING_BAO`, `ACT_SPARRING_CONTRAST`, `ACT_CRISIS_LOW_KEY`)**: All daytime indoor scenes (`SET_LIVING`, `SET_KITCHEN`, `SET_FOYER_ENTRANCE`) MUST share one identical balanced medium-warm `3800K` soft-diffused daylight grade (`HSV Saturation in [94, 134]`, `V_mean in [132, 180]`, `Black_P05 >= 52`, cross-scene daytime spread `P90_sat - P10_sat <= 30`):
  - **No Washed-Out Haze (`nhạt`)**: Strictly forbid bright white sunlit balcony glare/haze (`high-key`) that washes out cream walls and desaturates clay textures below `HSV sat < 94`.
  - **No Dark/Oversaturated Shadow Crush (`đậm quá`)**: Strictly forbid heavy dark low-key under-table shadows or overly saturated amber/orange tints that drive `HSV sat > 134` or drop `V_mean < 130` in daytime kitchen/living shots.
  - **`ACT_WARM_MORNING_BAO` / `ACT_SPARRING_CONTRAST` / `ACT_CRISIS_LOW_KEY`**: Differentiate mood cleanly through camera framing, `3200K` practical rim highlights vs gentle `5200K` diffused window bounce, and soft matte-clay rim shading (zero wet specular highlights) while keeping wood floor, cream walls, and clay colors 100% locked across every daytime shot.
- **`ACT_MIDNIGHT_GOBO`** (*2 AM Night Scene ONLY — Vase Shatter / Hallway Midnight Reveal*): Deep cool moonlit blue indoor darkness casting crisp diagonal breeze-block lattice gobo shadows across honey-oak floor planks; on bedroom-door reveal, sharp `3200K` golden-amber doorway backlight casting dramatic elongated silhouettes.
- **Anti-Video-Frame-Anchor Law**: NEVER extract a frame from a compressed `*_raw.mp4` video to use as a Phase 1 `Nano Banana Pro` reference anchor (each compressed video-to-image loop washes out contrast and shifts white balance). Always anchor Phase 1 strictly to clean 1st-generation PNGs (`REF_SET_*` or verified `renders/*_start.png`).
- **Pre-Video All-Zone PNG Harmonization (`ZONE_APT_INTERIOR` & `ZONE_CORRIDOR_802`)**: Before rendering Phase 2 videos, optionally harmonize Phase 1 PNGs into the canonical interior (`S = 108 ± 6, V = 167 ± 7, R-B = 66 ± 6`) and corridor (`S = 98 ± 5, V = 165 ± 6, R-B = 58 ± 5`) bands via `uv run python scripts/harmonize_phase1_keyframes.py --series <slug> --episode <ep_id> --all-zones` — keeping 100% untouched raw Google Veo video colors in post-production.

## 4. Pixar 22 Rules Emotional Core (Stage 1 Writing)
- Pair witty Northern Vietnamese everyday banter (`ăn miếng trả miếng`) with a **relatable childlike vulnerability**: e.g., `Mướp Cam` acts pompous and schemes not out of malice, but out of a Woody-in-*Toy Story* fear of being replaced as the household's favorite child. Include at least one quiet `1.5s` vulnerability eye-drop beat per episode before his bravado snaps back!
