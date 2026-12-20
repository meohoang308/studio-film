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
