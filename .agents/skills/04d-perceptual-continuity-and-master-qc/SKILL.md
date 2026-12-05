---
name: 04d-perceptual-continuity-and-master-qc
description: Portable Dell Precision 7760 (8GB VRAM / <400MB RAM) perceptual continuity, pet silhouette/scale, Google sparkle watermark, and Gate 4 Master delivery sharpness + bt709 QC loop paired with Zero-Waste Pro-Draft -> Ultra-Final workflow.
---

# 04d — Perceptual Continuity, Silhouette Scale & Master QC (`Dell 7760 8GB` + `Pro -> Ultra` Zero-Waste)

Replaces the silent no-op fallback in `$0` Vision QC with **5 fast deterministic OpenCV/skimage detectors** (`scripts/verify_perceptual_and_master_qc.py`), paired with **automated targeted rerolls** (`scripts/auto_qc_and_reroll.py`) and the **Pro-Draft -> Ultra-Final Credit Protection Gate** (`scripts/flow_browser_zero_token.mjs`).

## 1. Hardware Compatibility (`Dell Precision 7760 · 8GB VRAM` & Desktop Workstations)
- Uses pure `cv2` (with safe `cv2.ocl.setUseOpenCL(True)` acceleration where supported) + `skimage` + `numpy`.
- **Zero PyTorch / ONNX Runtime bloat**: peak memory **< 400 MB RAM** and **< 0.3 GB VRAM** (`0 GB VRAM` safe CPU fallback), executing a full 28-shot + 2-master audit in **~8–10 seconds**.

## 2. Five Deterministic QC Detectors (`scripts/verify_perceptual_and_master_qc.py`)
1. **Cross-Shot Room, Sheepskin Rug & Wooden-Floor Continuity**:
   - Verifies canonical oval cream-white sheepskin rug presence (`>= 5%` ROI) on daytime `SET_LIVING` floor-pet shots.
   - Compares wood floor 2D Hue-Saturation histograms across shots in the same daytime `set_id` (excluding rug pixels in living room) to reject floor-tile swaps (`sh21` bug).
   - Verifies daytime ceilings stay warm golden (`mean_B - mean_R <= 14.0`, catching artificial cyan-blue tints).
2. **Character Silhouette Aspect, Min-Height & `Dog > Cat` Scale Lock**:
   - Tracks `MUOP_CAM` via lime-green bib + connected orange pear silhouette and `CAU_VANG` via crimson red vest + yellow body.
   - Blocks wide solo speaking keyframes where pet height `< 17%` (prevents Omni zoom-stretching like old `sh02`/`sh04`).
   - Detects mid-clip cat vertical stretching (`h/w > 1.78` or `growth > 1.62x`) and upright height inversion where `CAU_VANG < MUOP_CAM`.
3. **Temporal Background Stability & Mid-Clip Scene-Swap Detector**:
   - Samples `0.0s, 0.4s, 2.2s, 4.5s, 6.8s` to flag room-swap hallucinations (`F0_MAE > 48`) and mid-clip camera cuts (`internal_mae > 38`).
4. **Google `✦` Sparkle Watermark Detector**:
   - Scans bottom-right `✦` zone scaled to `720x1280` (`peak_diff > 55` and `bright_px >= 18`).
   - Allowed in `video-draft` (`renders_draft/` on Pro accounts), **strictly forbidden** in `video-final` (`renders/` on Ultra `acc1`).
5. **Gate 4 Master Delivery QC (`episode_master_9x16.mp4` & `episode_master_16x9.mp4`)**:
   - **Sharpness (`Laplacian Variance >= 60.0`)**: instantly catches blurry CSS/layout compositions (such as the old Flexbox overlap on `16x9`).
   - **Color-Space Lock (`yuv420p` + `bt709`)**: prevents `yuvj420p/bt470bg` player shifts.
   - **Raw Omni RGB Match**: enforces per-channel `abs(mean_diff) <= 4.0 / 255` vs original Google Omni clips.

## 3. Zero-Waste `Pro-Draft -> Ultra-Final` Workflow (Watermark Policy Compliant)
Do **NOT** strip Google `✦` watermarks with local `delogo`/inpainting (hurts texture quality and breaks untouched bitstream invariance). Instead, protect `Ultra` credits strictly in 3 steps:

1. **Step 1 — Phase 1 Keyframes on `Pro` (`acc2, acc3`, 0 `✦` logo on stills)**:
   ```powershell
   uv run python scripts/auto_qc_and_reroll.py --episode <ep_id> --stage images --max-retries 2
   ```
2. **Step 2 — Phase 2A Video Draft on `Pro` (`acc2, acc3` -> `renders_draft/`) + Auto-Reroll until `0` errors**:
   ```powershell
   uv run python scripts/auto_qc_and_reroll.py --episode <ep_id> --stage pro-draft --max-retries 2
   ```
   *(Validates animation, shape, scale, and continuity with `--allow-watermark`, then stamps `.harness/PRO_DRAFT_APPROVED.flag`.)*
3. **Step 3 — Phase 2B Clean Final Master on `Ultra` (`acc1` -> `renders/`, 0 `✦` watermark)**:
   ```powershell
   uv run python scripts/auto_qc_and_reroll.py --episode <ep_id> --stage ultra-final
   ```
   *(Blocked automatically unless `.harness/PRO_DRAFT_APPROVED.flag` exists or `--skip-pro-draft-gate` is explicitly passed.)*
4. **Step 4 — Post-Production + Gate 4 Master Verification**:
   ```powershell
   uv run python scripts/verify_perceptual_and_master_qc.py --episode <ep_id> --mode all
   ```
