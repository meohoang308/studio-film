# Evidence-Supported Studio Lessons (`lessons.md`)

> Managed by Harness² recursion & `07-kaizen-bug-to-skill`. Only record verified root causes + deterministic fixes.

- **[ENV-WIN-001] PowerShell `.ps1` ExecutionPolicy & Missing Global FFmpeg**
  - *Symptom*: `npm` fails with `PSSecurityException` and `ffmpeg` throws `CommandNotFoundException` on Windows PowerShell.
  - *Fix*: Invoke Node CLIs via `npm.cmd`/`npx.cmd` or `node`, Python via `uv run`, and resolve FFmpeg via `imageio_ffmpeg.get_ffmpeg_exe()` fallback in `scripts/media_utils.py`.
  - *Scope*: Shared Studio Guardrail.

- **[2026-11-28 | learned-remotion-root-tsx-separation]** (shared)
  - *Symptom*: tsc --noEmit fails with TS1110 Type expected on remotion/index.ts when <Composition> JSX is placed inside a .ts file.
  - *Root Cause*: TypeScript treats angle brackets in .ts files as type assertions rather than JSX elements even when jsx: react-jsx is set in tsconfig.json.
  - *Crystallized Skill*: `.agents/skills/learned-remotion-root-tsx-separation/SKILL.md`

- **[2026-11-28 | learned-natural-cinema-dialogue-pacing]** (shared)
  - *Symptom*: Scenes feel rushed and unnatural when characters speak 0.25s after every cut and jump straight to twists in 5-6 shots without silent reaction beats or gradual back-and-forth dialogue.
  - *Root Cause*: Defaulting to minimal pre/post speech padding and skipping silent reaction cutaways removes real-life conversational breathing room.
  - *Crystallized Skill*: `.agents/skills/learned-natural-cinema-dialogue-pacing/SKILL.md`

- **[2026-11-28 | learned-chrome-cdp-9222-isolated-profile]** (shared)
  - *Symptom*: Connecting Playwright CDP to default Chrome User Data returns 404 on /json/version or hangs on Chrome's Allow remote debugging prompt, while Chrome DevTools MCP blocks local disk upload_file.
  - *Root Cause*: Chrome 136+/140+ restricts remote debugging on the default User Data directory for security, whereas an explicit non-default --user-data-dir opens full HTTP/WS CDP on port 9222 without interactive prompts.
  - *Crystallized Skill*: `.agents/skills/learned-chrome-cdp-9222-isolated-profile/SKILL.md`

- **[2026-11-28 | learned-foreground-prop-scale-master-anchoring]** (shared)
  - *Symptom*: Characters oscillate taller or shorter than a recurring foreground prop (e.g., 42cm stool) across consecutive close-ups (#14 vs #15), or the foreground prop itself inflates taller than background furniture (#04 vs #02).
  - *Root Cause*: Re-compositing independent shots from 16:9 character turnaround sheets without a shared depth plane places characters closer to the lens than the prop or rescales the prop independently.
  - *Crystallized Skill*: `.agents/skills/learned-foreground-prop-scale-master-anchoring/SKILL.md`

- **[2026-11-28 | learned-veo-clay-lock-no-live-action-drift]** (shared)
  - *Symptom*: Speaking clips in Google Flow 'Thanh phan' mode replace approved clay Start-Frames with real live-action cats, golden retrievers, or live-action human faces, spawn phantom heads on solo shots, and burn '42cm' text onto wooden floors.
  - *Root Cause*: In 'Thanh phan' (Omni 1.2) mode, realistic Vietnamese @VOICE_* audio chips paired with generic nouns ('tabby cat', 'puppy', 'young mom') without repeating '3D stylized soft-matte clay and designer vinyl toy finish, strictly ZERO photorealism' + 'STRICT START-FRAME & SCALE LOCK' cause Omni to re-synthesize live-action video; metric numbers ('42cm', '1:3') in video prompts render as on-screen captions; and verify_continuity_gate.py lacked Frame-0 MAE fidelity checks against *_start.png.
  - *Crystallized Skill*: `.agents/skills/learned-veo-clay-lock-no-live-action-drift/SKILL.md`

- **[2026-11-28 | learned-human-chair-fit-and-bipedal-pet-silhouette]** (shared)
  - *Symptom*: Humans bloat to 50-70% of vertical 9:16 height at doorways/tables ('con dau bi to, ba vao cua bi to') and bipedal cartoon pets switch inconsistently between 2 legs and 4 legs.
  - *Root Cause*: Prompts contained 'medium-wide / medium-full / upper body from waist up' on human shots (triggering close-up framing) and 4-legged verbs ('kneads', 'lies sprawled', 'hunter crouch') on bipedal pear-cat MUOP_CAM, plus missing true SET_KITCHEN upload.
  - *Crystallized Skill*: `.agents/skills/learned-human-chair-fit-and-bipedal-pet-silhouette/SKILL.md`

- **[2026-11-28 | learned-4frame-temporal-morph-and-sassy-trim-lock]** (shared)
  - *Symptom*: Single-frame t=1.2s QC missed mid/late-clip morphs (t=2.1s-5.4s fox ears, yellow backpack, angel wings on puppy), grid re-extraction without REF_MUOP_CAM inflated 1:3 tiny cat head, and 1.3s leading silence + afftdn + unhurried-pace prompt dulled sassy voice punch.
  - *Root Cause*: 1) Sampling only 1 timestamp hid mid/late Veo/Omni hallucinations; 2) Extracting 2x2 panels without REF_MUOP_CAM defaulted to generic big kitten heads; 3) Cross-entity 'winged' token bled onto dog in 2-char Omni shots; 4) Leaving 1.3s pre-speech silence and afftdn filtering killed comedy banter energy.
  - *Crystallized Skill*: `.agents/skills/learned-4frame-temporal-morph-and-sassy-trim-lock/SKILL.md`

- **[2026-12-03 | 1-Chip Master Ensemble Anchor for >=4-Char Room State Changes]** (shared)
  - *Symptom*: Multi-character shots (`>= 4` chars) like `sh09` degraded into flat 2D dot-eyed chibi faces and lost Cậu Vàng's square head / Bà Tròn's silver hair when attaching `5` separate turnaround chips + a `5,475`-char prompt while simultaneously changing room geometry (`CLOSED -> OPEN` door vs `REF_SET_FOYER_ENTRANCE`).
  - *Root Cause*: Visual attention dilution across 5 raw reference sheets combined with heavy architectural rewriting caused Nano Banana Pro to fall back to generic chibi priors.
  - *Fix*: Added `anchor_keyframe_shot_id` + `anchor_edit_prompt` to `scripts/export_flow_dom_macros.py`; anchoring `sh09` to a single verified 4-character master frame (`KF_ep01_sc02_sh10`) locked 100% identical 3D sculpted faces, proportions, and foyer lighting in 1 pass.

- **[2026-12-05 | 04d-perceptual-continuity-and-master-qc & 16x9 Flexbox Blur Fix]** (shared)
  - *Symptom*: (1) `episode_master_16x9.mp4` rendered completely blurred while `episode_master_9x16.mp4` had `yuvj420p (bt470bg)` color tags instead of raw `yuv420p (bt709)`; (2) `$0`-API Gate 3 skipped visual continuity checks, letting room-floor swaps (`sh21`), missing rugs, small-pet zoom stretching (`sh02`/`sh04`), and Pro-account `✦` watermarks slip through.
  - *Root Cause*: (1) Placing two `100%`-height video layers inside one Remotion column-flex `<AbsoluteFill>` pushed the sharp foreground below `y = 1080px`, leaving only the `blur(28px)` background visible, while `renderMedia` defaulted away from `bt709`; (2) `verify_continuity_gate.py` lacked deterministic CV perceptual/scale/watermark checks and Gate 4 Master sharpness checks.
  - *Prevention*: Split `16:9` background blur and centered foreground `9:16` frame into independent `AbsoluteFill` layers (`zIndex: 1` & `2`) + enforced `colorSpace: "bt709", pixelFormat: "yuv420p"` in `scripts/render_episode_nle.mjs`; added `.agents/skills/04d-perceptual-continuity-and-master-qc/SKILL.md` (`scripts/verify_perceptual_and_master_qc.py` + `scripts/auto_qc_and_reroll.py`, `< 400 MB RAM` Dell 7760 compatible) and `Pro-Draft -> Ultra-Final` credit-protection gate in `scripts/flow_browser_zero_token.mjs`.

- **[2026-12-05 | learned-cross-room-color-anchor-and-true-scale-framing]** (shared)
  - *Symptom*: 1. OTS_LOW shots shove giant blurred heads into the foreground breaking miniature scale and 1:3 pear cat silhouette (sh14, sh15, sh17, sh23); 2. Saying '20% taller' makes AI render 35-45% taller dogs; 3. Adjacent rooms (Kitchen vs Living Room) drift paler (4800K white washout) or darker (isolated macro sh26b); 4. Solo low-angle shots shrink pet height (sh26); 5. Pro accounts stamp sparkle/AI watermarks on Phase 1 stills; 6. Flow UI switched aspect ratio to dropdown [role=menuitemradio].
  - *Root Cause*: 1. Unconstrained OTS foreground bokeh inflates miniature scale; 2. AI exaggerates numeric height percentages without anatomical landmarks; 3. Separate room prompts without a shared Scene-1 Color Master chip diverge in warmth (R-B) and saturation; 4. Pro tier watermarks still PNGs which bake into Ultra videos; 5. Unhashed KF_/REF_ names reuse stale cached uploads in Flow.
  - *Crystallized Skill*: `.agents/skills/learned-cross-room-color-anchor-and-true-scale-framing/SKILL.md`

- **[2026-12-12 | learned-cross-shot-cast-scale-and-silhouette-qc]** (shared)
  - *Symptom*: Standing Bo Coi in ep02_sc01_sh09 inflated to 33.5% frame height (head towering above the silver refrigerator at y=0.379 vs 25.7% / y=0.439 in sh01-sh03); Muop Cam in multi-hop shots sh20-sh25 lost canonical pear shape; grid contact sheets lacked cell borders so dark top headers touched adjacent bottom edges.
  - *Root Cause*: 1) Anchoring standing human edits off kneeling shots (sh05) + 16:9 ref sheets while placing target reach props near the ceiling; 2) multi-hop chaining off chair-climb shots (sh19); 3) 04d QC previously lacked standing-human height bboxes, fridge-horizon ceilings, and Muop pear-ratio checks.
  - *Crystallized Skill*: `.agents/skills/learned-cross-shot-cast-scale-and-silhouette-qc/SKILL.md`

- **[2026-12-14 | learned-script-logic-kinship-and-causality-gate]** (shared)
  - *Symptom*: Episode 2 Scene 2 had contradictory prank motivation ('lập công chuộc tội' + 'cho bà cháu cãi nhau chơi'), mislabeled Grandma-vs-Mom as 'bà cháu', had Mom dip a pen into dark beef sauce while looking straight at white porridge, and used ambiguous 'chấm ké'.
  - *Root Cause*: Gate 1 audited syllables and slang only, without checking character self-interest logic, kinship accuracy, sightline plausibility, or separate-prop clarity.
  - *Crystallized Skill*: `.agents/skills/learned-script-logic-kinship-and-causality-gate/SKILL.md`

- **[2026-12-19 | 02d-furniture-anchor-and-layout-lock]** (shared)
  - *Symptom*: In Episode 2A (`#05 ep02_sc01_sh04`, `#06 ep02_sc01_sh05`), the low oak TV console with `@XamDaiCa` slid forward in front of the red terracotta breeze-block divider into the right foreground instead of staying in the deep back-right corner behind the terracotta divider (`REF_SET_LIVING_V2.png` / `#01`); `#13 ep02_sc02_sh11` also duplicated an empty dining table behind the zoomed tabletop; `#01/#05/#06` showed a stray foreground wooden chair back in the bottom-left corner.
  - *Root Cause*: (1) `render_3d_layout.mjs` drew `breezeWall` parallel to the right wall instead of perpendicular in front of `tv_cabinet_oak`, and `@BoCoi` stood at `x=0.45` occluding the back-right console ray, forcing Nano Banana to push the TV console forward to keep `@XamDaiCa` right of `@BoCoi`; (2) `shelf_cat_lock` lacked an Architectural Sandwich Anchor (`BETWEEN balcony glass door AND terracotta divider`); (3) `TABLETOP_WAIST_UP` lacked `SINGLE DINING TABLE LOCK`; (4) `SET_LIVING` `depth_3layer_clause` requested a `"warm-oak chair"` foreground corner.
  - *Crystallized Skill*: `.agents/skills/02d-furniture-anchor-and-layout-lock/SKILL.md` + automated OpenCV `[02d-CABINET-DRIFT]` detector in `scripts/verify_perceptual_and_master_qc.py`.

- **[2026-12-19 | 04f-pro-video-watermark-auto-remover]** (shared)
  - *Symptom*: v1 `scripts/remove_pro_watermark.py` had an asymmetric noisy `_TPL_MP4_40_B64` template, integer-only single-scale alignment, unused `*_start.png` clean reference, hardcoded `[255,255,255]` single-pass MP4 unblending, 9:16-only Zone-1 coordinates without Zone-2 `"Veo"`/`"AI"` badge coverage, `yuva420p` half-res diagonal alpha overlay, and unconditionally scanned existing videos in `stream_shot_postproc.py` & `score_episode_audio.py`.
  - *Root Cause*: Single-pass integer template matching on noisy empirical MP4 extraction left faint embossed/tinted residuals (`29.1 dB` on high-contrast wood grooves), while downstream hooks scanned already-clean Ultra/historical videos unnecessarily.
  - *Crystallized Skill*: `.agents/skills/04f-pro-video-watermark-auto-remover/SKILL.md` — upgraded `scripts/remove_pro_watermark.py` to v2.0 (D4-symmetric template, full-ROI multi-scale + `0.25px` sub-pixel alignment, per-channel `[C_B,C_G,C_R]` 3-pass closed-loop solver, `*_start.png` ref-diff alignment/core fusion, Zone-2 `"Veo"`/`"AI"` wordmark template matching, `yuv444p` overlay -> `bt709` `-crf 13`, sequential `cap.grab()`; verified `0/86` Ultra false positives & `38.3..43.9 dB` PSNR), and gated automatic execution strictly to newly created Pro-account videos/images inside `scripts/flow_browser_zero_token.mjs` across all series.

- **[2026-12-20 | Spa Table-vs-Tub 3D Frustum, Submerged Posture Override & Ceramic Floor Lock]** (shared + series)
  - *Symptom*: In Episode 3A `ep03_sc02_sh11` (`1:02`), `@CauVang` floated in front of the stainless bubble tub with legs erased behind the pink grooming table; in `ep03_sc02_sh13` (`1:16`), `@CauVang` stood giant on the floor taller than `@MuopCam` elevated on the grooming table (sibling shots `sh14` and `sh17` also had `@CauVang` pulled out of the tub onto the floor/table). Wooden planks also leaked onto `SET_SPA` 3D guides and prompts.
  - *Root Cause*: (1) `SPA_GROOMING_TABLE` 9:16 frustum in `scripts/render_3d_layout.mjs` cropped `@CauVang` & the tub completely off-screen (`screen_center_x = 1.24..1.28`), leaving Nano Banana with no spatial guide for `@CauVang`; (2) `makeWoodPlankTexture()` ignored `baseHex` and hardcoded brown planks onto `SET_SPA`/`SET_BATHROOM`/`SET_HALLWAY`/`SET_BALCONY`; (3) `scripts/export_flow_dom_macros.py` unconditionally prepended `"MUST stand upright anthropomorphically on TWO short hind legs"` onto tub shots; (4) `scripts/compile_and_audit_prompts.py` leaked `OTS_LOW` `"same floor-plank plane / full-body silhouettes"`, `SET_SPA` `"yellow clay puppy visibly taller"`, and `"honey-oak floor planks"` into tub shots; (5) `scripts/ai_director_continuity_engine.py` hardcoded honey-oak floors in `build_grid_prompt()`.
  - *Prevention*: Added `makeCeramicTileTexture()` + widened dual-pet `SPA_GROOMING_TABLE`/`SPA_TUB_CLOSEUP` 3D frustum (`ceCauTub.cy=0.52`, `head_cx ≈ 0.19/0.78`) in `scripts/render_3d_layout.mjs`; added tub-aware `is_cau_in_tub` / `expects_tub_dog` submerged posture & `SPA TABLE-VS-TUB VERTICAL SCALE LOCK` + `SET_SPA` ceramic-floor sanitization across `compile_and_audit_prompts.py`, `export_flow_dom_macros.py`, and `ai_director_continuity_engine.py`. Codified in `.agents/skills/03j-shot-reverse-shot-subgroup-staging/SKILL.md` and `series/dai-chien-chung-cu/.agents/skills/dccc-8th-floor-spatial-lore/SKILL.md`.

- **[2026-12-25 | 06b-facebook-reels-short-copy-and-nkbb-safezone]** (shared + `nhat-ky-bo-bim`)
  - *Symptom*: `series/nhat-ky-bo-bim` Facebook Reels post packages (`post_package_ep*/02_BAI_DANG_VIDEO_*.txt`) had 3-paragraph ~340-char captions, 7 hashtags including generic `#ReelsVietNam`, engagement-bait prompts (`điểm danh`), `#Shorts` inside YouTube titles, and a single shared `EPXX_CO_PHU_DE_9x16_1080p.mp4` (`box_w <= 980px` reaching `x=1030px`) colliding with Meta's right `148px` icon column and showing top banners on YouTube Shorts. Even `export_multiplatform_viral_pack.py` emitted 5 FB hashtags + multi-line CTAs.
  - *Root Cause*: `package_candid_episode.py` and `bootstrap_nkbb_*.py` bypassed Shared Skill `06b-single-source-multiplatform-viral-exporter`, lacked an automated FB caption/hashtag/anti-bait linter, and wrote platform-agnostic overlays without per-platform container hashes.
  - *Prevention*: Tightened `.agents/skills/06b-single-source-multiplatform-viral-exporter/SKILL.md` and `nkbb-01-viral-reels-baby-comedy-hook/SKILL.md` with Section 2B (`1–2` line FB body `<= 140` chars / hard `<= 160`, strictly `2–3` focused niche hashtags, `0` URLs, `0` Meta engagement bait, Pinned First Comment); added `pick_fb_niche_hashtags()`, `build_fb_reels_caption()`, and `lint_fb_reels_copy()` in `scripts/export_multiplatform_viral_pack.py`; enforced FB hook & caption gates + in-place chronological `content_dedup_ledger.json` updates in `scripts/compile_candid_reels_series.py`; upgraded `scripts/package_candid_episode.py` to emit 4 container-sanitized unique-SHA256 MP4s (`CLEAN_MASTER`, `FB_REELS`, `YOUTUBE_SHORTS`, `TIKTOK`) + `safezone_qc_<ep>.png` + unified `06b` copy packs at `0` extra Flow credits.
- **[2026-12-25] `nhat-ky-bo-bim` Floating `@Handle` Wall Text, `REF_SET_*` Embossed Corner Stars & Short-Reel True-Peak Clipping (`ep06..ep24`)**:
  - *Symptom*: (1) Phase 2 `Omni 1.2 Flash` (`Frames-to-Video`) rendered literal `"@BoMinh"` / `"@MeLinh"` text mid-clip onto the bedroom headboard (`ep07_sc01_sh01`) and kitchen walls (`ep20_sc01_sh01`) even when `*_start.png` was spotless; (2) residual hollow `✦` outlines at `(1275, 2464)` on `flow_upload_refs/REF_SET_*.png` caused Nano Banana 3 to hallucinate 3D-embossed dipole-lit floor stars that evaded positive-only D4 correlation; (3) 1-pass `loudnorm` left `12/17` short `20s` Reels at `-15.1..-18.0 LUFS` and `alimiter(asc=true)` allowed inter-sample AAC True Peak overshoots (`+0.62..+1.6 dBTP` on `ep08/ep17/ep22`).
  - *Root Cause & Fix*: Added `_sanitize_p1_non_chip_handles()` in `scripts/compile_candid_reels_series.py` to strip raw non-chip `@BoMinh`/`@MeLinh`/etc. handles in BOTH Phase 1 `p1_prompt` and Phase 2 `Frames-to-Video` `p2_prompt` (preserving `@REF_*`, `@KF_*`, and Phase 2 `Ingredients` `@VOICE_*`); healed `(1275, 2464)` hollow stars on `flow_upload_refs/REF_*.png` and `ep06..ep22`; upgraded `scripts/package_candid_episode.py` to `master_clean_video_two_pass_lufs()` with 2-pass linear `loudnorm` + `4x` oversampled (`192kHz`) `alimiter(..., asc=false)` brickwall and `-c:v copy` (0 color change). Verified `0` `@Handle` text on `ep23`/`ep24` and `17/17` `ep06..ep22` locked inside `-14.9..-14.0 LUFS` and `TP <= -1.05 dBTP`.
