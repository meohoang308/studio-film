---
name: nkbb-04-live-action-cast-and-room-continuity
description: >-
  Live-action East Asian family identity (6 locked official cast members), pure Hanoi Northern
  Vietnamese 4-layer voice lock, infant-age & Pomeranian scale lock, room continuity (REF_SET_*),
  raw smartphone indoor audio rules, and Google Flow Pro-Image / Ultra-1080p-Video credit discipline
  for series/nhat-ky-bo-bim.
---

# Live-Action Cast, Pure Northern Voice & Room Continuity (`nkbb-04-live-action-cast-and-room-continuity`)

*Adapts Google Flow's 6-chip Nano Banana 3 + `Omni 1.2 Flash` (`Frames-to-Video` and 2-Chip `Ingredients-to-Video`) pipeline to real human, infant, and pet continuity without any clay/stop-motion crossover.*

## 1. Official Locked 6-Character Cast (`REF_*` + `KF_*`, Locked by User)
Always ground Phase 1 Nano Banana 3 keyframes using the verified `2K` reference portraits in `series/nhat-ky-bo-bim/flow_upload_refs/` paired with lighting-matched empty room plates (`REF_SET_*`, see `nkbb-06-apartment-spatial-lore-and-layout-lock`) and room-master chaining (`KF_<MASTER_SID>`):
- **`@BeDau` (`REF_BE_DAU` — Bé A)**: Chubby 9-month East Asian Vietnamese baby boy (`71cm`, seated `44cm`), rosy mochi cheeks, sparkling dark boba eyes, sweet two lower milk teeth, soft cream cotton bear-ear snap romper. Non-verbal (`VOICE_BE_DAU.mp4` — soft infant coos/giggles only; NEVER ages into a toddler!).
- **`@BoMinh` (`REF_BO_MINH` — Bố A)**: Handsome warm 27yo East Asian Vietnamese young father (`176cm`), gentle cheek dimple, clean fluffy dark layered hair, soft cream-white cotton waffle-knit home crewneck and dark lounge shorts. Pure Hanoi Northern voice (`VOICE_BO_MINH.mp4` — `Orus` profile).
- **`@MeLinh` (`REF_ME_LINH` — Mẹ A)**: Very pretty cute 25yo East Asian Vietnamese young mother (`162cm`), sweet oval face, chestnut-brown half-up hair with cream claw clip, soft blush-cream knit cardigan over clean white tee. Pure Hanoi Northern voice (`VOICE_ME_LINH.mp4` — `Zephyr` profile).
- **`@ChiKem` (`REF_CHI_KEM` — Chị A)**: Adorable 4yo East Asian Vietnamese little girl (`102cm`), cute double round space-bun hair, soft peach-cream cotton pinafore dress over white tee. Pure Hanoi Northern voice (`VOICE_CHI_KEM.mp4` — `Leda` profile).
- **`@BaMai` (`REF_BA_MAI` — Bà B)**: Cheerful warm 56yo East Asian Vietnamese grandmother (`156cm`), lightweight thin reading glasses, neat short-waved dark hair with subtle silver highlights, soft dusty-rose breathable linen home blouse. Pure Hanoi Northern voice (`VOICE_BA_MAI.mp4` — `Aoede` profile).
- **`@ThuCungMochi` (`REF_CUN_MOCHI` — Pet B)**: Real living quadrupedal fluffy cream-white Pomeranian house dog (`26cm` < `43cm` sofa cushion), round cotton-ball fur, strictly on four real dog paws. Non-verbal (`VOICE_CUN_MOCHI.mp4` — soft quiet sniff/pant only).
- **6-Chip Ceiling Hygiene**: Never exceed 6 photographic Flow chips per Phase 1 prompt (`[REF_SET_<ROOM>, KF_<MASTER_SID>, REF_<CHAR_1>, REF_<CHAR_2>, ...]`). Keep wireframe `guides_3d/<sid>_start_guide.png` on disk for metric layout verification without attaching graphic diagrams as live-action chips.
- **Identity-vs-Wardrobe Separation (`nkbb-07` Color-Pop Presets)**: `REF_*` portraits lock 100% permanent facial features, age, hair, and metric height (`character_roster.json` remains untouched). Episodes (`ep25+`) apply coordinated cheerful cotton/knit color-pop outfits via `color_palette_preset` (`berry_butter`, `sunshine_sky`, `mint_peach`, `festive_warm`) or `wardrobe_overrides` in `raw_script.json`, chained across all 4 shots via `KF_<MASTER_SID>` so subjects pop brightly off the cream/oak apartment background with zero identity drift.
- **Anti-`@Handle` Burn-In & Clean-`REF_*` Corner Law**: Always strip raw non-chip character handles (`@BoMinh`, `@MeLinh`, `@BeDau`, `@ChiKem`, `@BaMai`, `@ThuCungMochi`) into plain natural descriptors inside BOTH Phase 1 `Nano Banana 3` prompts AND Phase 2 `Frames-to-Video` prompts (keeping only valid chip names `@REF_*`, `@KF_*`, and Phase 2 `Ingredients` `@VOICE_*`) so neither Nano Banana 3 nor Omni 1.2 Flash renders floating `@Handle` labels onto walls/headboards. Ensure every `2K` plate in `flow_upload_refs/REF_*.png` is free of residual bottom-right `(1275, 2464)` hollow `✦` outlines so Nano Banana 3 never hallucinates 3D-embossed floor stars.

## 2. 4-Layer Pure Hanoi Northern Vietnamese Voice Lock & Raw Phone Acoustics
Every Phase 2 `Omni 1.2 Flash` spoken video prompt MUST enforce all 4 layers:
1. **Speaker-First `ACTION:` & Max 1 Speaker/Clip**: Begin with `ACTION: ONLY @<Handle> moves and speaks` (plus `@VOICE_<SPEAKER>` in `rawIngredientsPrompt` for 2-Chip `Ingredients-to-Video` `["KF_<SID>", "VOICE_<SPEAKER>"]`). All other visible humans keep relaxed closed lips; `@BeDau` and `@ThuCungMochi` NEVER speak intelligible adult words.
2. **Pure Hanoi Northern Vietnamese Accent Lock**: Explicitly mandate `speaks clearly at a comfortable unhurried pace pronouncing every syllable distinctly in strictly consistent pure Hanoi Northern Vietnamese accent (chuẩn giọng Hà Nội miền Bắc, tròn vành rõ chữ, tuyệt đối không pha giọng miền Nam)` paired with the speaker's verbatim `immutable_vocal_anchor`.
3. **Zero Voice-Breaking Tokens**: Ban `screaming, shrieking, raspy, hoarse, gravelly, high-pitched, squeaky, childlike, khàn, frantic, panicked, hysterical, yelling, shouting` in delivery notes so Flow never cracks or shifts accents.
4. **Raw Smartphone Room Acoustics (0 BGM in Flow)**: *"Raw unedited consumer smartphone microphone indoor room acoustics: faint everyday apartment fridge/AC hum, natural close-mic room slap, soft realistic domestic Foley. Strictly NO background music, NO laugh track, NO dramatic movie SFX, NO subtitles, NO on-screen text."*

## 3. Credit-Efficient Production Routing (Pro Images + Ultra 1080p Videos)
- **Phase 1 Keyframes & Room Plates (`0` credits)**: Generate on **Pro or Ultra** accounts using `Nano Banana 3`, `9:16`, `x1`, `2K` download. Strip any Pro-tier bottom-right `✦` sparkle logo cleanly with `scripts/remove_pro_watermark.py --image` before uploading.
- **Phase 2 Videos (`Omni 1.2 Flash`, `x1`)**: Supports both default `Frames-to-Video` (`--video-mode frames`, F0 pixel-locked) and 2-Chip `Ingredients-to-Video` (`--video-mode ingredients`, `["KF_<SID>", "VOICE_<SPEAKER>"]` for direct voice timbre lock).
- **100% Untouched Raw Video Color & 2-Pass `-14 LUFS` Brickwall Mastering**: Preserve raw Google Flow video pixels untouched in post-production (`0` CSS/FFmpeg color filters, `-c:v copy` during audio mastering). Master short `18–24s` Reels via 2-pass linear EBU R128 `loudnorm` + `4x` oversampled (`192kHz`) `alimiter(..., asc=false)` in `scripts/package_candid_episode.py` so every export deterministically hits **`-14.0 ± 0.9 LUFS` and `True Peak <= -1.0 dBTP`**, and log actual credits via `scripts/report_flow_credits.py --series nhat-ky-bo-bim`.
