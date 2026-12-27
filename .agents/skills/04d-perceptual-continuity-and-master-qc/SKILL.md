---
name: 04d-perceptual-continuity-and-master-qc
description: Portable Dell Precision 7760 (8GB VRAM / <400MB RAM) perceptual continuity, pet silhouette/scale, Google sparkle watermark, and Gate 4 Master delivery sharpness + bt709 QC loop paired with Zero-Waste Pro-Draft -> Ultra-Final workflow.
---

# 04d — Perceptual Continuity, Silhouette Scale & Master QC (`Dell 7760 8GB` + `Pro -> Ultra` Zero-Waste)

Replaces the silent no-op fallback in `$0` Vision QC with **6 fast deterministic OpenCV/skimage/SciPy detectors** (`scripts/verify_perceptual_and_master_qc.py`), paired with **automated targeted rerolls** (`scripts/auto_qc_and_reroll.py`) and the **Pro-Draft -> Ultra-Final Credit Protection Gate** (`scripts/flow_browser_zero_token.mjs`).

## 1. Hardware Compatibility (`Dell Precision 7760 · 8GB VRAM SM 8.6` & `PC GTX 1080 Ti · 11GB VRAM SM 6.1`)
- Core detectors run in pure `cv2` + `scipy` + `numpy` + FFmpeg (`< 400 MB` RAM).
- Upgraded neural QC checks (`vinai/PhoWhisper-medium`, `facebook/dinov2-small`, `google/owlv2-base-patch16-ensemble`) run sequentially inside isolated `.venv-voice` with SM-aware dtype selection:
  - **SM >= 7.0 (Laptop RTX A4000 8GB)**: `torch.float16`
  - **SM < 7.0 (Desktop GTX 1080 Ti 11GB SM 6.1)**: `torch.float32` (never `bfloat16` or `flash_attn`, preventing Pascal NaN)
  - Strict model-by-model load -> `del` + `gc.collect()` + `torch.cuda.empty_cache()` keeps peak VRAM **<= 3.8 GB** on both machines, with automatic fallback to `faster-whisper-small` / CPU if offline or uncached.
- HuggingFace QC weights cache locally inside `.tools/qc_models/hf_cache/` (excluded from Git via `.tools/`, optional USB copy between PC & laptop).

## 2. Nine Deterministic + Dual-GPU QC Detectors (`scripts/verify_perceptual_and_master_qc.py` + `scripts/local_vision_physics_qc.py`)
1. **Cross-Shot Room, Sheepskin Rug, Wooden-Floor & Daytime Color Band Continuity (`1A–1D`)**:
   - **1A**: Verifies canonical oval cream-white sheepskin rug presence (`>= 5%` ROI) on daytime `SET_LIVING` floor-pet shots.
   - **1B**: Compares wood floor 2D Hue-Saturation histograms across shots in the same daytime `set_id` (excluding rug pixels in living room) to reject floor-tile swaps (`sh21` bug).
   - **1C**: Verifies daytime ceilings stay warm golden (`mean_B - mean_R <= 14.0`, catching artificial cyan-blue tints).
   - **1D (Daytime Saturation & Exposure Uniformity Band)**: Enforces unified `HSV Saturation in [94, 134]`, `V_mean >= 130`, `Black_P05 >= 52`, non-foyer `V_mean <= 182`, and cross-scene spread `P90_sat - P10_sat <= 30.0` across BOTH Phase 1 keyframes and Phase 2 videos (flags faded backlit `nhạt` shots `< 94` and overly dark/saturated `đậm quá` shots `> 134` with `[04d-COLOR-FADED]`, `[04d-COLOR-OVERSAT]`, `[04d-COLOR-SPREAD]`).
2. **Character Silhouette Aspect, Min-Height, Standing Human Ceiling & Pear-Shape Scale Lock (`2A–2B`)**:
   - **2A (Pets)**: Tracks `MUOP_CAM` via lime-green bib + connected orange pear silhouette (`muop_pear_ratio <= 0.76`, flagging `[04d-PEAR-SHAPE-DRIFT]`) and `CAU_VANG` via crimson red vest + yellow body. Blocks shrunk solo speaking keyframes (`< 13.5%`), upright `Dog < Cat` inversions, and tightened same-set/same-rig pet scale jumps (`max/min <= 1.28x`).
   - **2B (Standing Humans)**: Detects `BO_COI` / `ME_VUONG` / `BA_TRON` via signature wardrobe + clay face + dark hair bboxes, enforcing the wide fridge-horizon standing ceiling (`[04d-HUMAN-TOO-TALL]`: `h <= 30.5%` and `y_head >= 0.405` in `SET_LIVING`; `h <= 34.5%` and `y_head >= 0.365` in `SET_KITCHEN`/`SET_FOYER`) and same-set standing human scale consistency (`[04d-HUMAN-SCALE-JUMP]`: `max/min <= 1.26x`).
3. **Temporal Background Stability, Frame-0 Pixel Lock & Cross-Shot Matrix (`04d-v2`)**:
   - Samples `0%, 25%, 50%, 75%, 96%` timestamps (`F0_MAE <= 9.5` native / `<= 22.0` in `360p->720p/1080p` upscaled mode), blocking mid-clip cuts (`internal_mae > 42`), intra-clip color drift (`|ΔS| > 8, |ΔV| > 9`), and same-setup pet height-% inflation (`max/min > 1.45x`).
   - **Frame-0 bt709 H.264 Chroma Tolerance (`[04d-F0-COLOR]`)**: Uses `f0_dsat <= 11.5` and `f0_dval <= 9.5` (synced with `is_kf_color_locked`) because Google Veo's native `yuv420p bt709` chroma encoding deterministically offsets HSV saturation mean by `7.8–9.5` on pixel-locked (`f0_mae < 6.0`) warm living-room scenes; relaxing from `7.5` to `11.5` prevents infinite false-positive Stream-GPU/video-final credit-burning reroll loops. Similarly, pre-RVC `*_raw.mp4` clips with strong reference match (`cos_ref >= 0.75`) use a `0.75` episode-median floor in `[04d-VOICE-DRIFT]` until Stage 5B RVC extracts `*_vocal.mp3`.
   - Tight sub-group rigs (any non-`WIDE` `subgroup_cam_mode` including `SPA_GROOMING_TABLE`, or `WORMS_EYE_LOW` / `OTS_LOW_ANGLE` / `CLOSE_UP` / `MEDIUM_CLOSE_UP`) use the `7.8` `0.25s` motion threshold, and `[04d-MIDCLIP-JUMPCUT]` cross-checks the top `22%` static background strip (`bg_025s_jump >= 2.2` unless `max_025s_jump > 7.8`) so locked-tripod foreground slapstick never triggers false-positive credit-burning rerolls.
   - Enforces All-Zone Color Continuity (`SET_HALLWAY`, `SET_FOYER`, `SET_LIVING`, `SET_KITCHEN`) and pairwise consecutive same-set color smoothness (`|ΔS| <= 8, |ΔV| <= 9, |Δ(R-B)| <= 7`).
4. **Google `✦` Sparkle Watermark Detector**:
   - Scans bottom-right `✦` zone scaled to `720x1280` (`peak_diff > 55` and `bright_px >= 18`).
   - Allowed in `video-draft` (`renders_draft/` on Pro accounts), **strictly forbidden** in `video-final` (`renders/` on Ultra `acc1`).
5. **Gate 4 Master Delivery QC (`episode_master_9x16.mp4` & `episode_master_16x9.mp4`)**:
   - **Sharpness (`Laplacian Variance >= 60.0`)** & **Color-Space Lock (`yuv420p` + `bt709`)**.
   - **FFmpeg EBU R128 Forensic Audio (`-14.0 ± 2.0 LUFS`, `True Peak <= -0.8 dBTP`)** + `freezedetect` segment check.
   - **Raw Omni RGB Match**: enforces per-channel `abs(mean_diff) <= 4.0 / 255` vs original Google Omni clips.
6. **Vocal Timbre, Pitch, Silence & BS-RoFormer SNR (`--mode vocal`)**:
   - Decodes `16 kHz` mono speech PCM -> 12-dim MFCC + `F0` median (`[04d-VOICE-DRIFT]`).
   - FFmpeg `silencedetect` rejects dead/muted spoken clips (`[04d-VOICE-DEAD-SILENCE]`) and checks BS-RoFormer stem `vocal_snr_db` (`[04d-VOICE-BGM-BLEED]`).
7. **PhoWhisper-medium Vietnamese ASR Hard Gate (`scripts/local_voice_timbre_lock.py`)**:
   - Runs `vinai/PhoWhisper-medium` (with automatic `faster-whisper-small` fallback) over locked `*_vocal.mp3` clips (`--asr-only` supported).
   - Flags severe script divergence (`[04d-VOICE-ASR-MISMATCH]` when `word_overlap < 0.45`) and tail-repeat hallucinations (`[04d-VOICE-ASR-REPEAT]` when `len_ratio > 1.55`).
8. **FFmpeg `freezedetect` + Speaking Visual Motion Check**:
   - Flags stuck/frozen tails (`>= 2.0s`, `[04d-VIDEO-FREEZE]`) and zero-motion speaking clips (`speech_motion_mae < 0.8`, `[04d-STATIC-SPEAKER]`).
9. **Dual-GPU DINOv2 Clay-Drift + OWLv2 Physical Object Counter + Bipedal Dog Aspect Lock + `4×4` Visual Audit Strips (`--mode keyframe` / `video-physics` / `all`)**:
   - `facebook/dinov2-small` catches mid-clip style/morph jumps (`[04d-CLAY-DRIFT]`).
   - `google/owlv2-base-patch16-ensemble` counts expected physical props (`vase == 1`, cast counts) across sampled frames to catch prop duplication (`[04d-OBJ-DUPLICATE]`, e.g. 2 celadon vases) AND measures `"cartoon dog"` bounding-box aspect ratio (`[04d-QUADRUPED-DOG]` if `h/w < 1.44` when upright `CAU_VANG` is expected, catching four-legged drift cleanly even under warm 3200K night light!).
   - Exports compact `4-clip × 4-frame` visual strips to `dist/video_audit_all_p*.png` (and `dist/video_audit_flagged.png` when warnings/errors occur).
10. **Final Video Minimum Resolution Gate (`[04d-LOW-RES]` + Flow `[LOW-RES GUARD]`)**:
   - Even when Omni generates at `360p` to save credits, `scripts/flow_browser_zero_token.mjs` MUST download the **FREE `720p` / `1080p` Upscaled** stream into `renders/*_raw.mp4`.
   - `validateSavedMp4Integrity()` in `scripts/flow_browser_zero_token.mjs` rejects any final non-draft `_raw.mp4` with `width < 720` (`[LOW-RES GUARD]`), and `_audit_one_video()` in `scripts/verify_perceptual_and_master_qc.py` fails `[04d-LOW-RES]` on any `renders/*_raw.mp4` narrower than `720px` (drafts in `renders_draft/` emit `[04d-LOW-RES-DRAFT]` warning only).

## 3. Direct Pro-Account Production & Creation-Time Auto Logo Removal (`04f-pro-video-watermark-auto-remover`)
Google AI **Pro** accounts (`acc2`, `acc3`, or any Pro account) can render production videos directly (`360p` + Free `1080p/720p` Upscale + exact `4s..8s` 1s slider) WITHOUT double-burning Ultra credits — governed by `.agents/skills/04f-pro-video-watermark-auto-remover/SKILL.md`:
- **Strictly Creation-Time on New Pro Videos Only (`0`-subprocess skip on Ultra, ZERO bulk scanning of old videos)**: `scripts/flow_browser_zero_token.mjs` invokes `scripts/remove_pro_watermark.py` v2.0 automatically **ONLY** when a newly downloaded video/image was generated by a **Pro** account (`liveTier === "PRO"` or `has_video_watermark === true`). Ultra accounts skip the subprocess completely (`0` bytes touched), and `stream_shot_postproc.py` / `score_episode_audio.py` never retroactively scan existing episode videos on disk.
- **v2.0 Dual-Zone Sub-Pixel Unblending (`✦` Star + `"Veo"`/`"AI"` Badge, `9:16` & `16:9`)**: Uses a D4-symmetrized star template, `0.25px` sub-pixel + multi-scale alignment, per-channel `[C_B, C_G, C_R]` 3-pass closed-loop residual elimination, clean `*_start.png` static-core restoration, and full-res `yuv444p -> yuv420p bt709` (`-crf 13 -c:a copy`) compositing keeping raw Google Veo color untouched (`outside_MAE ~ 0.23/255`).
- Opt-in manual single-file cleaner CLI:
  ```powershell
  uv run python scripts/remove_pro_watermark.py --video <path_to_mp4> [--start-png <path_to_start_png>]
  ```
