# Series Lessons — Nhật Ký Bố Bỉm (`nhat-ky-bo-bim`)

- **[2026-12-19 | empirical-policy-and-realism-test]** (`series`)
  - *Test Evidence*: Verified on `saodoingoi731@gmail.com` (Google Flow PRO, port `9228`): Stage A (`Nano Banana 3` 9:16 photorealistic dad + 8-month baby), Stage B (`REF_TEST_BABY_DAD.png` local disk upload), and Stage C (`Omni 1.2 Flash` `360p -> Free 720p` 8s video with spoken English dialogue + baby) all returned `PASS` with `0` policy warnings and `8` total credits spent.
  - *Observed Visual Defect*: The generated test clip still looked "AI / synthetic" rather than genuinely natural candid home footage.
  - *Verified Root Causes*:
    1. Prompting `"cozy evening indoor light"`, `"warm minimalist modern"`, and `"realistic skin"` pushed Nano Banana 3 & Omni 1.2 into an IKEA-catalog / stock-photo look with overly smooth skin and sterile symmetrical background.
    2. `"Static locked-off tripod camera"` created a dead-frozen `0.0px` background cinemagraph instead of organic handheld smartphone micro-sway.
    3. Side-by-side front-facing staging + 8 seconds of continuous symmetric baby smiling/clapping felt posed rather than caught `in-medias-res`.
    4. Full 12-word theatrical dialogue sounded scripted compared to viral `Thiên Dương Daily` `2–6` word natural whispers/mutters.
  - *Crystallized Prevention*: Codified directly into `nkbb-01-viral-reels-baby-comedy-hook`, `nkbb-02-iphone-isp-anti-ai-photorealism`, `nkbb-03-handheld-camerawork-and-unscripted-baby-acting`, and enforced mechanically by the Anti-AI Token Firewall in `scripts/compile_candid_reels_series.py`.


- **[2026-12-27 | cheerful-color-pop-and-3layer-cute-comedy-upgrade]** (`series`)
  - *Comparative Benchmark Evidence*: Side-by-side audit of viral Facebook Reels benchmark `Bông Sóc Family` (20.4K likes, `"Chị đâu có ăn gì và cái kết"`, 3-layer behind-back fried-chicken heist) against `nhat-ky-bo-bim` indoor episodes (`ep01`, `ep08`, `ep24`) + distillation of 5 open-source GitHub Agent Skills (`zlbigger/story-video-director` `ACTING SKILL.md`, `smixs/visual-skills`, `leynos/visual-storytelling-skills`, `lssuzie/Short-Drama-Concept-Creator`, `vyralcontent/content-skills`).
  - *Observed Opportunities & Uncanny Pitfalls*:
    1. Early indoor `nhat-ky-bo-bim` shots suffered from monochrome "beige-on-beige" low contrast (cream romper + cream crewneck against beige sofa/cream mat/off-white walls) and high standing-level camera framing showing ~35–40% wasted upper wall & ceiling AC unit, plus flat indoor corner shadows.
    2. Conversely, the viral benchmark leaked obvious AI artifacts (`Nội dung AI`) via porcelain-smooth doll skin, cartoon bug-eyed/wailing facial contortions at `18–22s`, shallow `f/2.2` studio blur, and a 25s frozen tripod chain.
  - *Crystallized Prevention*: Created `nkbb-07-cheerful-color-pop-and-3layer-cute-comedy`, updated `nkbb-02..05` + `AGENTS.md`, and upgraded `scripts/compile_candid_reels_series.py` & `scripts/plan_vn_seasonal_and_trend_episodes.py` with 4 coordinated cheerful `CHEERFUL_WARDROBE_PALETTE_PRESETS` (`berry_butter`, `sunshine_sky`, `mint_peach`, `festive_warm` decoupled from `REF_*` face locks), bright cheerful natural window daylight with lively eye catchlights, crouched `75–95cm` `BABY_EYE_LEVEL_HANDHELD_POV` framing, 5 new 3-Layer Vertical Dramatic-Irony archetypes (`#16–#20`), and Anti-Uncanny Cuteness Firewall regexes (`porcelain skin`, `doll-like`, `bug-eyed`, `unhinged jaw`, `wailing meltdown`).


- **[2026-12-27 | ep25-ab-realism-vs-synthetic-wardrobe-override]** (`series`)
  - *Empirical A/B Evidence*: Side-by-side comparison of `ep25 v1` (`berry_butter` repainted burgundy/yellow outfits, `"bright cheerful / lively catchlights / vibrant colors"` daytime ISP, 4 identical static-angle 4-char frames, `360p` silent clips) against `ep16` / `ep06` / `ep22` (locked `REF_*` outfits, uneven raw window daylight, `Wide -> 1-2 Char Close-Up -> 2-Shot -> Close Floor Payoff` cuts, `720p->1080p` all 4 shots). User immediately flagged `ep25 v1` as `"nhìn video không tự nhiên và giống thật như các video trước"`.
  - *Verified Root Causes*:
    1. Repainting `REF_*` clothing prevented Nano Banana 3 from copying real photographic skin pores, exact Vietnamese facial bone structure, and exact `REF_SET_LIVING_PLAYMAT` room architecture — turning faces waxy/doll-like and hallucinating black balcony frames & taupe curtains.
    2. Keeping all 4 characters in 4 identical wide-angle frames produced jarring AI jump-cuts on a frozen background instead of natural mom-handheld multi-scale cuts.
    3. Adding `"bright cheerful... lively catchlights... vibrant colors"` to `IPHONE_ISP_BASE_DAY` triggered glossy commercial AI sheen.
    4. Rendering `SH02` & `SH04` at `360p` (`720x1280`) softened small live-action baby/child faces into uncanny motion artifacts.
  - *Crystallized Prevention*: Restored `IPHONE_ISP_BASE_DAY`/`IPHONE_ISP_OUTDOOR_DAY` to exact `ep01..ep24` imperfect raw smartphone optics, locked `REF_*` outfits by default (`allow_wardrobe_override=False` in `compile_candid_reels_series.py`), enforced `rec_gen_res = "720p"` (`1080x1920`) on all 4 live-action shots, and updated `nkbb-07` to put cheerful colors strictly into real everyday props + outdoor outings while enforcing true multi-scale `Wide -> Tight Close-Up -> Tight 2-Shot -> Floor Payoff` cuts.

## 2026-12-27 — Live Facebook Reels Channel Audit (`NhatKyBoBim` 5–6K Ceiling vs `Bông Sóc Family` 1.7M–89M Views -> `nkbb-08`)
- **Evidence**: Live inspection + WebAudio `0.5s` RMS decoding of `https://web.facebook.com/NhatKyBoBim/reels/` (8 Reels, 14 followers, top `#3=6.2K` outdoor Noel, `#2=5.9K`, `#4=4.9K`, others `437–1.7K`) vs `Bông Sóc Family` (`1.1M` followers, `1856436072274024=1.7M`, pinned hits `39M–89M`).
- **Root Causes Identified**:
  1. `76%–77%` of indoor Reel runtime was dead room silence (`< -35 dBFS`), including `0.5s–1.0s` dead silence at `t = 0.0s` and `6–7s` silent gaps between dialogue lines (vs `-6.6 dBFS` Frame-0 crunch transient & `61%` active audio density on viral benchmark).
  2. `7/8` Reels opened with distant `3.5–4.5m` `STANDARD_WIDE` apartment shots where baby face occupied only `1%–3%` of frame (`65%–85%` blank walls/ceiling) vs `40%–60%` child-eye-level medium close-up at `0.0s`.
  3. Burned-in 2-line ALL-CAPS Vietnamese top banner at `0–2.2s` spoiled the twist at `t = 0.0s` AND blocked global non-Vietnamese Meta distribution (plus rendered a missing-emoji tofu box `▯` on Reel #8).
  4. Beige-on-beige monochrome indoor palette lacked scroll-stopping grid contrast (only the colorful outdoor Noel Reel broke `6K`).
  5. Main captions revealed the twist and Pinned Comments lacked the 1-tap Page Subscribe link (`https://www.facebook.com/61597528151007/subscribenow?surface=pinned_comments`).
- **Fix Crystallized**: Created `nkbb-08-facebook-reels-breakout-engine/SKILL.md`, upgraded `compile_candid_reels_series.py` (`[NKBB-08-HOOK]` + `[NKBB-08-NO-SPOILER]` on `ep25+`), `export_multiplatform_viral_pack.py` (1-line curiosity caption + `#NhatKyBoBim #baby #cute` + `/subscribenow` pinned comment), and `package_candid_episode.py` (smart `13.5–16.5s` dead-air trim + 3-layer Frame-0 Foley / ducked `-22.5/-30 dB` playful acoustic bed / real baby giggle mix + borderless no-spoiler video + emoji-safe close-up thumbnail).

## 2026-12-27 — Ep25 `SH02` Redundant Cutaway & Disembodied-Hand Physics Inversion (`nkbb-08` Law 6)
- **Evidence**: User review of `ep25` `SH02` (`0:04/0:14`) spotted two defects: (1) cropping `@ChiKem`'s torso off-frame while prompting `"far-left edge shows ... small child fingers holding a golden flaky mini butter croissant"` caused Nano Banana 3 to render forward-facing knees + a forward-reaching hand feeding `@ThuCungMochi` (reversing `"hiding behind back"` into `"feeding the dog"`), and (2) placing a theft cutaway *between* Dad's question (`SH01: "Kem giấu gì sau lưng thế?"`) and Sister's denial (`SH03: "Con đọc sách, đâu ăn gì!"`) broke Q&A pacing and spoiled the theft early when `SH01` already showed the croissant + Mochi behind her back.
- **Fix Crystallized**: Added **Law 6** in `nkbb-08/SKILL.md` (aligned `nkbb-01` & `nkbb-07` to `3`-or-`4`-shot tight cuts) and codified mechanical compiler gates `[NKBB-08-OCCLUSION-PHYSICS]` (bans disembodied edge-hand prop prompts) and `[NKBB-08-QA-ADJACENCY]` (bans premature theft cutaways between spoken Question and Denial) in `scripts/compile_candid_reels_series.py`. Trimmed `ep25` cleanly to 3 shots (`11.0s`, `0` Flow credits).
