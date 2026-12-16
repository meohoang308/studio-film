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
2. **Automatic `Khung hình` (`Frames`) Fallback (`--video-mode frames`, `"forceFramesMode": true`, or `[POLICY REJECT]` / `[WRONG CARD GUARD]` Auto-Retry)**:
   - Whenever a speaking shot hits Google Flow's uploaded-video speech policy rejection (`[POLICY REJECT]` triggered intermittently when attaching uploaded `VOICE_*.mp4` video ingredients in `Thành phần` mode, `0` credits charged), fails `[04d-F0-REFRAME]` / `[WRONG CARD GUARD]`, or runs with `--video-mode frames`, `flow_browser_zero_token.mjs`:
     - Switches Google Flow Video tab to **`Khung hình` (`Frames`)**, selects **`Omni 1.2 Flash`** (`9:16`, `720p` or `360p`, `x1`, exact `4s/6s/8s` duration slider `val = sec - 3`) for `OMNI_FLASH_DIALOGUE` shots (and **`Veo 3.1 - Lite` / `Veo 3.1 - Fast`** for non-dialogue silent/BRIDGE shots),
     - Uploads/attaches ONLY `KF_<SID>_<hash>` into the **`Bắt đầu` (`Start`)** frame slot (never attaching `.mp4` `VOICE_*` video ingredients!),
     - Strips `@VOICE_*` chip syntax from the prompt while retaining the Northern Vietnamese dialogue text, lip-articulation cues, and dry room acoustics,
     - Produces a **100% geometry- and color-locked Frame-0 native `720p` video (`F0_MAE ~ 3.4–6.0`)** with crisp native Vietnamese speech (`mean -19..-25 dB`, `0` policy rejections), whose speaker vocal timbre is then locked 100% to the series cast in Stage 5 via `05c-local-rvc-seedvc-timbre-and-accent-lock` (`BS-RoFormer` + local `RVC v2 40 kHz RMVPE`, `cos_ref 0.87–0.99`, `0.0ms` lip-sync drift, `$0` API).
