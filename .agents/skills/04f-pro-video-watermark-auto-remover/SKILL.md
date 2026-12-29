---
name: 04f-pro-video-watermark-auto-remover
description: Universal creation-time Google Flow / Gemini / Nano Banana 3 Pro watermark & logo auto-remover v2.3 across all series. Triggers ONLY on newly generated videos/images rendered via Google AI Pro accounts (0-subprocess skip on Ultra, zero retroactive bulk scanning of existing videos), removing 4-point ✦ stars across all 14 Nano Banana 3 aspect ratios (1K/2K/4K) + Gemini Web + Flow 9:16/16:9 and Zone-2 Veo/AI badges via D4-symmetric multi-aspect closed-loop float32 alpha unblending, self-sanitized *_start.png/*_end.png donor fusion, and yuv444p->yuv420p bt709 compositing.
---

# 04f — Universal Creation-Time Pro Video & Multi-Aspect Image Watermark Auto-Remover (`v2.3`, All Series)

Guarantees that **every newly created video (and keyframe image) rendered on a Google AI Pro account** across **ALL studio series** (`dai-chien-chung-cu`, `nhat-ky-bo-bim`, and any future series — claymation `9:16`, candid smartphone Reels `9:16`, or landscape `16:9`) automatically gets watermark-cleaned immediately upon download, with **zero retroactive bulk scanning** of historical videos and **zero overhead** on Ultra accounts.

## 1. Strict Creation-Time Pro-Account Trigger Law (All Series)
1. **Strictly Creation-Time (`flow_browser_zero_token.mjs` Download Hook)**:
   - Automatic watermark removal triggers **ONLY** inside `scripts/flow_browser_zero_token.mjs` right after a **newly generated** video (`renders/*_raw.mp4` or `renders_draft/*_raw.mp4`) or image (`renders/*.png`) finishes downloading from a **Google AI Pro** worker.
   - Live account tier is resolved both from `config/studio.config.json` (`tier === "pro"` or `has_video_watermark === true`) AND live Flow UI probing (`beforeInfo.tier === "PRO"`).
   - For `03i` continuous-camera First-&-Last-Frame bridge clips (`*_bridge_raw.mp4`), `flow_browser_zero_token.mjs` automatically passes **both** `--start-png <bridgeStartKeyframe>` AND `--end-png <bridgeEndKeyframe>` so the full camera glide is restored seamlessly from both endpoints.
2. **Zero Overhead & 0-Byte Untouched on Google AI Ultra Accounts**:
   - On Google AI **Ultra** accounts (`acc_735`, `acc_qt`, `acc1`, etc.), `flow_browser_zero_token.mjs` automatically disables Flow's *"Visible Watermark / Hình mờ hiển thị"* switch at session start, and `jobMeta._isProAccount` evaluates to `false` -> `remove_pro_watermark.py` is **NEVER spawned** (`0` Python subprocesses, `0.0s` overhead, `0` bytes touched).
3. **Zero Retroactive Bulk Scanning of Existing Videos**:
   - `scripts/stream_shot_postproc.py` does **NOT** run watermark removal on existing/pre-warmed clips or Ultra clips (newly created Pro clips are already cleaned in `flow_browser_zero_token.mjs` before queuing into the streaming QC sidecar).
   - `scripts/score_episode_audio.py` does **NOT** scan existing episode `_raw.mp4` files unless explicitly requested via opt-in `--clean-pro-watermarks`.
   - Manual single-file cleaning remains available on demand:
     ```powershell
     uv run python scripts/remove_pro_watermark.py --video <path_to_mp4> [--start-png <path_to_start_png>] [--end-png <path_to_end_png>]
     ```

## 2. v2.4 Shared Core Engine (`e:\CK\shared-packages\flow-watermark-cleaner` -> `scripts/remove_pro_watermark.py`)
The watermark removal core now lives in the shared cross-project package **`flow-watermark-cleaner`** (`e:\CK\shared-packages\flow-watermark-cleaner`, Git repo `https://github.com/meohoang308/shared-packages`), with `scripts/remove_pro_watermark.py` acting as a thin studio adapter (`--episode` / `--series` support). When a newly generated Pro-account video/image is cleaned:
1. **Multi-Aspect / Multi-Origin Star Candidate ROI Bank & Dual-Zone Detection (`14` Nano Banana 3 Ratios `1K/2K/4K` + Gemini Web + Flow `9:16` / `16:9`)**:
   - Evaluates canonical Flow `flow_z1` (`min(w, h) / 720.0`) FIRST, plus deduplicated Gemini Web / Nano Banana 3 discrete profiles (`gemini_48_m32` `48x48 @ margin 32px`, `gemini_96_m64` `96x96 @ margin 64px`, `gemini_192_m128` `192x192 @ margin 128px`) and `flow_area_z1` for extreme `>=2.15:1` ratios (`21:9, 4:1, 1:4, 8:1, 1:8`), with wider multi-scale sub-pixel search (`0.86..1.14`) and strict secondary zero-false-positive gates (`corr >= 0.50, raw_gain >= 0.15`).
   - Anchors rectangular Zone 2 (`"Veo"` / `"AI"` corner wordmark) from the bottom-right corner scaled strictly by `min(w, h) / 720.0` (never stretched on `16:9`).
   - Fast sequential `cap.grab()` + `cap.retrieve()` frame sampling (`~5x` faster than random H.264 seeks).
2. **Zone 1 (`✦` 4-Point Star) Float32 Closed-Loop Image Solver (`PNG/JPG/WEBP`) + Tri-Template (`mp4`, `png`, `upscale`) + Step-Edge Reference & Mid-Clip D4 Hollow-Ring Detection**:
   - Enforces exact 8-way dihedral `D4` symmetry across native `40x40` (`mp4`, `png`), empirical `60x60` **`1080p/2K Đã tăng độ phân giải` flat-plateau (`upscale`)**, and signed `60x60` **`hollow_ring`** residual templates.
   - `clean_image_bgr_array()` / `ensure_image_watermark_cleaned()` runs a 3-pass `float32` closed-loop alpha-composition solver (`0.94` ceiling, zero `uint8` rounding drift) across `("png", "upscale", "mp4")` + 1D vertical-stripe baseline cancellation + conditional upscale seam bridge + matched-grain opaque-core (`alpha > 0.72`) polish + single-frame `2K` hollow-ring recovery (eliminating `(1275, 2464)` hollow `✦` outlines on `REF_*` / `*_start.png` plates while saving `.png`/`.jpg`/`.webp` atomically).
   - **In-Memory Video Donor Self-Sanitization Guard**: Both `video_has_pro_watermark()` and `ensure_watermark_cleaned()` run `clean_image_bgr_array()` in memory on `start_png_path` / `end_png_path` before resizing so an uncleaned keyframe can never suppress `emp_vs_ref` detection or paste a star back onto the video!
   - Reference-assisted detection aligns clean `*_start.png` on the outer `16px` border (`lf_mae < 7.0`) so stars straddling sharp vertical edges (dark table leg / ankle vs cream tiles) lock with `corr ~ 0.89–0.90`, while `_detect_midclip_hollow_ring()` samples up to 8 timestamps (incl. `25%, 50%, 75%`) across smooth background pixels to catch any mid-clip moving-camera/shadow ring (`0/10` false positives on Ultra clips).
   - Estimates per-channel watermark highlight color `[C_B, C_G, C_R]` and runs a **3-pass in-memory closed-loop residual solver** before encoding once (`post_corr ~ 0.00`).
3. **Zone 2 (`"Veo"` / `"AI"` Corner Wordmark) Multi-Scale Glyph Detector**:
   - Matches canonical multi-scale `"Veo"` / `"AI"` templates against temporal `p20` elevation + split-half temporal consistency (`corr >= 0.54`, `gain >= 0.16`, `corr_halves >= 0.75`), achieving `0/86` false positives on rugs, wood planks, and ceramic tiles.
4. **v2.2 Shadow-Invariant Multi-Keyframe (`start_png` + `end_png`) Similarity + Smooth `DISOpticalFlow` + `(R - B)` Chroma-Occluder Gate**:
   - Fast static path accepts rigid corners immediately (`p75 < 4.5`, `p98 < 9.5`, `< 0.4ms/frame`).
   - On moving-camera bridges (`03i` pans/zooms), swaying limbs, or diagonal arm shadows, evaluates static + multi-scale (`0.94..1.06`) shadow-invariant **bandpass** & **lowpass** similarity candidates across both `start_png` and `end_png`, plus clamped (`±10px`) ultra-smooth exterior-interpolated `DISOpticalFlow` (`finestScale=2, patchSize=24`, 12-pass Gaussian hole diffusion).
   - Per-pixel `(R - B)` chroma-occluder gating (`|Δ(R - B)| < 32`) isolates moving hands/props passing across the corner so they never corrupt the 2D illumination shading plane (`_shading_match_ref`) or get overwritten with background texture, while HF texture sharpness matching (`_match_hf_sharpness`) blends seamlessly on top of the closed-loop unblended base (`0` star, `0` ring, `0` limb jog).
5. **Zero-Chroma-Bleed Full-Res `yuv444p` Overlay + Raw Color Lock**:
   - Composites the isolated BGRA silhouette (`alpha=0` everywhere outside the watermark) in `yuv444p` (`yuva444p`) before encoding `yuv420p bt709` (`-crf 13 -preset fast -c:a copy`), preserving raw Google Veo color (`outside_MAE ~ 0.23/255`).

## 3. Gate 3 Multi-Frame Enforcement (`scripts/verify_perceptual_and_master_qc.py`)
- Gate 3 (`--mode video-final`) verifies final `renders/*_raw.mp4` clips via multi-frame 16-sample `video_has_pro_watermark()` (covering full stars, mid-clip D4 hollow rings, **1D vertical-stripe-cancelled Zone-1 detection** `corr >= 0.58, raw_gain >= 0.16, |dx|,|dy| <= 9.0` for stars over high-contrast striped garments like `@BoCoi`'s shorts, and Zone-2 badges), confirming newly cleaned Pro videos pass with `0` remaining logos.
- Legacy `detect_sparkle_watermark()` fallback in `scripts/verify_perceptual_and_master_qc.py` runs `detect_pro_star_in_frame()` across `("mp4", "png", "upscale")` unconditionally and suppresses bright-stripe corner false positives whenever `not star_hit and max_star_corr < 0.25`.
