---
name: 04e-frame0-pixel-lock-video-engine
description: Enforces strict F0_MAE <= 9.5 pixel-locked start frames in Google Flow Phase 2 Video and provides automatic Hybrid Frames-to-Video (Khung hình Start) fallback whenever Ingredients-to-Video reframes or zooms characters.
---

# 04e — Frame-0 Pixel-Lock Video Engine (`F0_MAE <= 9.5` & Hybrid `Frames` Fallback)

Eliminates Google Omni `Thành phần` (`Ingredients`) stochastic Frame-0 zoom-in / color-jump reframes (~24% occurrence rate, e.g. `sh07, sh14, sh18, sh23, sh27` enlarging pets to 44%–54% height).

## 1. Strict Frame-0 Pixel-Lock Threshold (`scripts/verify_perceptual_and_master_qc.py`)
Every generated video's `t=0.0s` frame MUST match its approved `renders/<shot_id>_start.png`:
- **`F0_MAE <= 9.5`** (`[04d-F0-REFRAME]` if violated — lowered strictly from `48.0`!).
- **Frame-0 Color Match**: `|ΔSat| <= 7.5` and `|ΔVal| <= 8.5` against `renders/<shot_id>_start.png`.
- Note: Verified pixel-locked Omni clips routinely score `F0_MAE = 3.5–6.0`, whereas reframed clips score `19.0–41.1`.

## 2. Two-Stage Render + Hybrid `Frames-to-Video` Fallback (`scripts/flow_browser_zero_token.mjs`)
1. **Primary Mode (`OMNI_FLASH_DIALOGUE` with strict 2-Chip Lock)**:
   - Uses `Thành phần` (`Ingredients`) + `["KF_<SID>_<hash>", "VOICE_<SPEAKER>"]` + `Omni 1.2 Flash` (`9:16`, `x1`).
2. **Automatic `Khung hình` (`Frames`) Fallback (`--video-mode frames` or `"forceFramesMode": true`)**:
   - Whenever a speaking shot fails `[04d-F0-REFRAME]` on retry (or is flagged in manifest with `"forceFramesMode": true`), `flow_browser_zero_token.mjs`:
     - Switches Google Flow Video tab to **`Khung hình` (`Frames`)**, selects **`Veo 3.1 - Fast`** (`9:16`, `x1`, exact `4s/6s/8s` duration),
     - Uploads/attaches ONLY `KF_<SID>_<hash>` into the **`Bắt đầu` (`Start`)** frame slot (never `Thành phần` ingredients!),
     - Strips `@VOICE_*` chip syntax from the prompt while retaining the Northern Vietnamese dialogue text, lip-articulation cues, and dry room acoustics,
     - Produces a **100% geometry- and color-locked Frame-0 video (`F0_MAE ~ 3.4–6.0`)** with natural mouth animation whose speaker vocal timbre is then locked 100% by `05c-local-rvc-seedvc-timbre-and-accent-lock` (`Seed-VC` on local GPU, `$0` API).
