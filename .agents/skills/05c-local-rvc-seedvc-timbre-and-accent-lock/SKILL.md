---
name: 05c-local-rvc-seedvc-timbre-and-accent-lock
description: Dual-GPU (GTX 1080 Ti 11GB SM 6.1 & Dell Precision 7760 8GB VRAM SM 8.6) offline Seed-VC / RVC v2 zero-shot voice timbre conversion preserving exact 0ms lip-sync alignment + faster-whisper Vietnamese ASR dialect & pronunciation QC ($0 API cost).
---

# 05c — Local `Seed-VC / RVC` Voice Timbre Lock & `Whisper` ASR QC (`<= 3.8 GB VRAM`, `$0` API)

Guarantees **100% voice actor timbre consistency** across every turn in an episode and across all 10 episodes while keeping **exact `0.0ms` lip-sync alignment** with the Google Flow video.

## 1. Dual-Hardware Compatibility (`GTX 1080 Ti` + `Dell Precision 7760 8GB`)
- Runs inside isolated `.venv-voice` (Python `3.11`) with **`torch==2.5.1+cu121`** (`--index-url https://download.pytorch.org/whl/cu121`) so CUDA kernels support BOTH **Pascal `SM 6.1` (`GTX 1080 Ti 11GB`)** and **Ampere `SM 8.6` (`Dell 7760 8GB RTX A3000/A4000`)** — never install PyTorch 2.6+ (`cu126+`) which dropped Pascal SM 6.1!
- Main studio `.venv` remains PyTorch-free (`< 400 MB` RAM). `scripts/local_voice_timbre_lock.py` auto-delegates cleanly to `.venv-voice\Scripts\python.exe`.
- **Peak VRAM Budget (`<= 3.8 GB`)**: Uses speech-only `Seed-VC` (`fp16=True`, NEVER `bfloat16`; `f0_condition=False`, `whisper-small` content encoder, `diffusion_steps=20`, `cfg_rate=0.7`, `length_adjust=1.0`), converts strictly trimmed active dialogue islands (`<= 6.5s`), unloads & calls `torch.cuda.empty_cache()`, and only then loads `faster-whisper` (`small`, `compute_type="int8"`) for ASR verification.

## 2. Studio Voice Architecture: `Flow Native → BS-RoFormer Stem → RVC v2 40 kHz (RMVPE)`
1. **Stage A — Vocal Stem Separation (`audio-separator` + `BS-RoFormer` 12.97 SDR)**:
   - Strips Google Flow room rumble, stray footsteps, beetle buzz, and hallway echo from every raw 48 kHz clip BEFORE voice conversion (`~1.0s/clip`, `~1.5 GB VRAM` — safe on GTX 1080 Ti & Dell 7760 8GB).
2. **Stage B — Primary Trained `RVC v2 40 kHz (RMVPE)` Mode (Series-Locked Cast)**:
   - **Why `40 kHz` (NEVER `48 kHz`) on `24 kHz` AI Studio Golden Bank sources**: `Gemini 3.8 Flash TTS` WAVs are `24,000 Hz` (Nyquist `12 kHz`). Forcing `48 kHz` creates an empty `12–24 kHz` ultrasonic band that causes metallic hiss/sibilance artifacts on Vietnamese fricatives (`s/x/ch/tr`). **`40 kHz` (`f0G40k.pth` / `f0D40k.pth` + `RMVPE`)** eliminates artificial hiss, trains ~20% faster, and resamples cleanly to 48 kHz during final audio mastering.
   - **High-F0 Dynamic Range Corpus (`12–15 min` per character, 100% Pure Northern Vietnamese)**: Combine narrative chunks with **snappy short-line comedic banter bursts** (shouting, gasping `<gasp>`, pouting `<sigh>`, mocking scoff `<laugh>`, whispered plotting, and dense Northern `hỏi / ngã / nặng` tones) so TTS never drifts into monotone reading and RVC retains full theatrical F0 swing.
   - **Anti-Overfitting Epoch Budget**: Strictly **`200–250` epochs** for ~6-minute datasets, and **`250–300` epochs** (default `260`, `save_every_epoch=50`) for `12–15` minute datasets — NEVER train >300–350 epochs (prevents dry/robotic timbre or faint metallic echo).
   - **Windows + Pascal SM 6.1 Speed Law & WDDM `P0` Keepalive**: Inside `.tools/rvc-applio/rvc/train/train.py`, ALWAYS set `torch.backends.cudnn.benchmark = False` (Applio's `os.name == "nt"` default triggers 5–10s cuDNN kernel searches on every variable-length audio bucket batch, causing a 40x slowdown!) AND restrict `fp16` to `get_device_capability()[0] >= 7` (Ampere/Dell 7760) while running Pascal `GTX 1080 Ti (SM 6.1)` in native `fp32` (`11.3 TFLOPS`, `bs=8`). Furthermore, on Windows WDDM NVIDIA drivers (`560.94+`), `Prefer maximum performance` ONLY locks `P0` (`1746–1911 MHz / 5508 MHz`) while an OpenGL/Direct3D 3D context exists — pure headless CUDA triggers `clocks_event_reasons: Idle (0x1)` after ~6.5s and drops to `P5 (734 / 810 MHz)` (`4×` slower!). `scripts/train_rvc_40k_cast.py` therefore auto-launches `scripts/nv_p0_keepalive.py --watch-pid <PID>` (a hidden 16×16 Win32 OpenGL context pulsing every 2s, `0%` CPU/GPU overhead) so GTX 1080 Ti stays locked at `P0` (`~1.18 it/s`, `~31s/epoch`) continuously and exits automatically when training completes.
   - **Inference (`0.3s/clip`, `~1.4 GB VRAM` — Dell 7760 8GB SAFE)**: When `series/<slug>/assets/audio_bank/rvc_models/<CHAR>.pth` (+ `.index`) exists, automatically computes `auto_f0_up_key` (clamped safely to `[-6, +6]` or full octave-safe gender correction when Flow drifts gender, e.g., female Flow on `MUOP_CAM`!), runs RVC v2 `40 kHz RMVPE` (`index_rate=0.58`, `protect=0.38`, `rms_mix_rate=0.25`), and locks exact `0.0ms` lip-sync alignment!
3. **Stage C — Fallback `Seed-VC 44.1 kHz (RMVPE F0-Conditioned)` Mode**:
   - Used ONLY for minor/guest characters without a trained `.pth` model (NEVER use `f0_condition=False` 22 kHz flat mode, which strips comedic pitch acting!).
4. **Sample-Exact Preservation & SHA-1 Caching (`0.0ms` Lip-Sync)**:
   - Converts strictly trimmed active dialogue islands, resamples to exact input PCM sample count (`abs(drift) < 1ms`), fades edges (`15ms`), caches by SHA-1 hash (`raw_clip + model + params`), and normalizes to `-14.5 LUFS`.

## 3. Pipeline Integration & CLI (`scripts/local_voice_timbre_lock.py`)
- Stage 5 (`scripts/score_episode_audio.py`) automatically invokes `local_voice_timbre_lock.py` when `config/studio.config.json -> voice_timbre_lock.enabled == true` BEFORE running `align_vietnamese_words_to_audio`, ensuring `BouncingCaptions` align to the locked vocal track.
- Standalone test / batch run:
  ```powershell
  uv run python scripts/local_voice_timbre_lock.py --episode <ep_id>
  ```
- **Asynchronous Streaming Mode (`scripts/stream_shot_postproc.py`)**:
  - Automatically spawned as a persistent single-GPU JSONL daemon by `scripts/flow_browser_zero_token.mjs --phase videos` (default ON; opt-out via `--no-stream-postproc`), processing each clip on local GPU (`BS-RoFormer` + `RVC v2 40 kHz` + warm CPU `int8` `faster-whisper-small` ASR + untouched trim) while Google Flow renders remaining clips in the cloud (`~1.8 GB` Peak VRAM verified on RTX A4000 8GB, dynamic free-VRAM guard `< 1.8 GB` auto-unloads between stages).
  - Writes `audio_tts/.stream_postproc_cache.json` + `.vc_sha1_cache.json` + `.harness/voice_timbre_lock_report.json` so Stage 5 `score_episode_audio.py` skips redundant FFmpeg extraction and RVC re-conversion (`0.00s` cache hit).
  - Self-test without mutating episodes: `uv run python scripts/stream_shot_postproc.py --self-test`.
- Inspects `.harness/voice_timbre_lock_report.json` for `peak_vram_mb <= 3800`, `duration_drift_ms <= 5.0`, `cos_ref_after`, `cos_ep_after`, intra-clip `F0` swing, and `faster-whisper` transcript similarity.
