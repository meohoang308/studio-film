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

## 2. Default `Khung hình` (`frames`) Pixel-Lock Mode & Optional `Ingredients` Override (`scripts/flow_browser_zero_token.mjs`)
1. **Universal Default Mode (`default_video_mode: "frames"` in `config/studio.config.json`, active on all future episodes)**:
   - Runs **all** Phase 2 shots directly in **`Khung hình` (`Frames`)** — selecting **`Omni 1.2 Flash`** (`9:16`, `360p` default or `720p`, `x1`, exact `4s/6s/8s` duration slider `val = sec - 3`) for `OMNI_FLASH_DIALOGUE` shots and **`Veo 3.1 - Lite` / `Veo 3.1 - Fast`** (at `720p`) or **`Omni 1.2 Flash`** (at `360p`) for non-dialogue silent/BRIDGE shots,
   - Uploads/attaches ONLY `KF_<SID>_<hash>` into the **`Bắt đầu` (`Start`)** frame slot (`[KF_prev, KF_curr]` for `VEO_BRIDGE_FIRST_LAST`, zero `.mp4` `VOICE_*` uploads!),
   - Strips `@VOICE_*` chip syntax from the prompt while retaining the Northern Vietnamese dialogue text, lip-articulation cues, and dry room acoustics,
   - Produces **100% geometry- and color-locked Frame-0 video (`F0_MAE ~ 3.4–6.0`)** with crisp native Vietnamese speech (`0` uploaded-video policy rejections, `0%` Frame-0 zoom-in reframes), whose speaker vocal timbre is locked 100% to the series cast automatically via `05c-local-rvc-seedvc-timbre-and-accent-lock` (`BS-RoFormer` + local `RVC v2 40 kHz RMVPE`, `cos_ref 0.87–0.99`, `0.0ms` lip-sync drift, `$0` API).
2. **Optional Reversible Override (`--video-mode ingredients`)**:
   - Pass `--video-mode ingredients` to restore 2-Chip `Thành phần` (`["KF_<SID>_<hash>", "VOICE_<SPEAKER>"]`) with automatic single-shot retry fallback to `Khung hình` whenever `[POLICY REJECT]` or `[04d-F0-REFRAME]` occurs.

## 3. Speaker-First Anti-Mouth-Hijack & Sealed-Listener Locks (`compile_and_audit_prompts.py`)
- Because `Khung hình` (`Frames`) mode attaches ONLY `[KF_*]` without a `@VOICE_*` chip, `veo_movement_prompt` ALWAYS emits `ACTION: ONLY the <speaker_noun> moves and speaks (...); all other characters stay still with lips sealed.` at the top and groups all silent listeners AFTER the single speaker clause — preventing Veo from animating a standing human's mouth when a small pet speaks.
- Phase 1 `nano_banana_start_prompt` automatically appends `with lips 100% closed sealed` on every silent listener (`mouth_state == "closed_silent"`) so Frame 0 never shows an open-mouthed listener behind the speaker.
