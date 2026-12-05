---
name: 03d-disney-acting-and-color-script
description: Infuses Disney+/Pixar soul layers (Dug Days, Zootopia+, Bao) into Nano Banana Pro & Google Flow / Veo while keeping 100% untouched raw Google Veo color in post. Enforces 3-Beat Micro-Disney Acting (12 Principles: Eye-Dart/Anticipation -> Weight/Squash-Stretch/Overlapping -> Settle), Living Background breeze, Pixar Color Script (High-Key Warm Rim+SSS -> Dramatic Low-Key -> Moonlight Gobo Shadows), and Pixar 22 Rules empathy core.
---

# 03d — Disney+ Soul Acting, 12 Principles & Pixar Color Script (Shared Core)

Eliminates the "frozen clay statue reading lines under flat cream light" syndrome while obeying **100% Raw Google Veo Color Preservation** in post-production (`0` FFmpeg/CSS color filters).

## 1. 3-Beat Micro-Disney Acting (`veo_movement_prompt` — Safe for Veo 3.1 / Omni 1.2)
Never write a single flat verb (`"pats his belly"`). Structure every character's acting into **3 smooth physical beats with feet anchored to the floor** (avoiding extreme jumps/motion-blur that distort `1:3` clay proportions):
1. **Beat 1 — `Eye-Dart & Anticipation` (`0.0s–0.9s`)**: Glossy black bead eyes dart toward the target/rival and blink cleanly; head leads `4–6` frames before torso; slight shoulder dip or chin tuck before speaking/acting.
2. **Beat 2 — `Weighted Action + Subtle Squash & Stretch + Overlapping` (`0.9s–3.5s`)**: Weight shifts gently onto one stubby hind foot; soft matte-clay round belly jiggles subtly with natural inertia; stubby arms/ears/tail follow through `3–5` frames behind the head/chest motion in rhythm with speech.
3. **Beat 3 — `Smooth Settle & Micro-Reaction` (`3.5s–end`)**: Breath exhale settles shoulders down; tail tip flicks softly; quiet closing blink holds expression without freezing stiffly.

## 2. Living Background Rule (World That Breathes)
Whenever a window, glass balcony door, sheer curtain, potted plant, or warm steam dish appears in the background, append a subtle ambient motion cue in `veo_movement_prompt`:
- `Subtle living background: potted balcony leaves sway gently in a light breeze and sheer curtains breathe faintly while the camera and architecture remain 100% locked.`

## 3. Pixar Color Script & Unified Daytime Exposure (`color_script_lighting` — Baked Into Phase 1 Keyframes ONLY!)
Because post-production **NEVER touches Google Veo's raw colors**, emotional lighting progression MUST be engineered cleanly at Phase 1 `Nano Banana Pro` without creating jarring `nhạt` (washed-out haze) vs `đậm quá` (dark shadow crush) jumps between daytime indoor scenes:
- **Unified Daytime Color & Exposure Band (`BALANCED_DAYTIME_3800K_LOCK` — `ACT_WARM_MORNING_BAO`, `ACT_SPARRING_CONTRAST`, `ACT_CRISIS_LOW_KEY`)**: All daytime indoor scenes (`SET_LIVING`, `SET_KITCHEN`, `SET_FOYER_ENTRANCE`) MUST share one identical balanced medium-warm `3800K` soft-diffused daylight grade (`HSV Saturation in [94, 134]`, `V_mean in [132, 180]`, `Black_P05 >= 52`, cross-scene daytime spread `P90_sat - P10_sat <= 30`):
  - **No Washed-Out Haze (`nhạt`)**: Strictly forbid bright white sunlit balcony glare/haze (`high-key`) that washes out cream walls and desaturates clay textures below `HSV sat < 94`.
  - **No Dark/Oversaturated Shadow Crush (`đậm quá`)**: Strictly forbid heavy dark low-key under-table shadows or overly saturated amber/orange tints that drive `HSV sat > 134` or drop `V_mean < 130` in daytime kitchen/living shots.
  - **`ACT_WARM_MORNING_BAO` / `ACT_SPARRING_CONTRAST` / `ACT_CRISIS_LOW_KEY`**: Differentiate mood cleanly through camera framing, `3200K` practical rim highlights vs gentle `5200K` diffused window bounce, and crisp white specular eye catchlights while keeping wood floor, cream walls, and clay colors 100% locked across every daytime shot.
- **`ACT_MIDNIGHT_GOBO`** (*2 AM Night Scene ONLY — Vase Shatter / Hallway Midnight Reveal*): Deep cool moonlit blue indoor darkness casting crisp diagonal breeze-block lattice gobo shadows across honey-oak floor planks; on bedroom-door reveal, sharp `3200K` golden-amber doorway backlight casting dramatic elongated silhouettes.
- **Anti-Video-Frame-Anchor Law**: NEVER extract a frame from a compressed `*_raw.mp4` video to use as a Phase 1 `Nano Banana Pro` reference anchor (each compressed video-to-image loop washes out contrast and shifts white balance). Always anchor Phase 1 strictly to clean 1st-generation PNGs (`REF_SET_*` or verified `renders/*_start.png`).

## 4. Pixar 22 Rules Emotional Core (Stage 1 Writing)
- Pair witty Northern Vietnamese everyday banter (`ăn miếng trả miếng`) with a **relatable childlike vulnerability**: e.g., `Mướp Cam` acts pompous and schemes not out of malice, but out of a Woody-in-*Toy Story* fear of being replaced as the household's favorite child. Include at least one quiet `1.5s` vulnerability eye-drop beat per episode before his bravado snaps back!
