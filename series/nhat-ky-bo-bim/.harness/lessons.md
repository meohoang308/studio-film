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
