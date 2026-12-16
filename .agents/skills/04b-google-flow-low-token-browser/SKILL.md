---
name: 04b-google-flow-low-token-browser
description: Zero-extra-cost ($0 API) & 0-LLM-Token Google Flow automation protocol via isolated Chrome CDP port 9222 (`open_chrome_flow.cmd` -> `%LOCALAPPDATA%\Google\Chrome-Flow-Studio`). Enforces popup-free `chromium.connectOverCDP`, direct local disk `setInputFiles`/`saveAs`, Mandatory 2-Phase Image Review Gate, and 2-Chip Video Scale Lock.
---

# 04b — Zero-Cost & Zero-Token Google Flow CDP 9222 Protocol (Shared Core)

Use this skill whenever generating Character Sheets, Set Plates, `Nano Banana Pro` Start-Frames, or `Veo 3.1 / Omni 1.2` Native Audio videos on **Google Flow (`https://flow.google.com`)** using ONLY the user's logged-in Google account (`$0` API cost).

## 1. Mandatory Primary Channel (`0` LLM Tokens, `0` Popups, `0` Upload Sandbox Blocks)

### Why Isolated `--user-data-dir` + `--remote-debugging-port=9222` is Required
- Chrome 136+/140+ blocks `--remote-debugging-port` on the default `%LOCALAPPDATA%\Google\Chrome\User Data` directory (returning `404` on `/json/version` and triggering interactive `"Allow remote debugging"` popups), and Antigravity's built-in `chrome_devtools` MCP blocks `upload_file` outside MCP roots.
- Launching Chrome via **`scripts\open_chrome_flow.cmd`** with a dedicated **`--user-data-dir="%LOCALAPPDATA%\Google\Chrome-Flow-Studio"`** alongside **`--remote-debugging-port=9222`** opens `http://127.0.0.1:9222` directly for `chromium.connectOverCDP` with **ZERO `"Allow remote debugging"` popups**, native local disk `setInputFiles` upload (`REF_*`, `KF_*`, `VOICE_*`), and direct `download.saveAs()` into `renders/`!

### Step-by-Step Execution (`0` LLM Tokens)
1. **Launch Isolated Chrome (`1` Account or `3`-Account Parallel Pool)**:
   - Single account (`acc1`, port `9223`):
     ```powershell
     scripts\open_chrome_flow.cmd
     ```
   - **3 Independent Google Flow Accounts (`3x` throughput, `3x` credit pool, `0` cross-tab mix-ups!)**:
     ```powershell
     scripts\open_chrome_flow_pool.cmd
     ```
     *(Opens 3 isolated profiles: `Chrome-Flow-Studio` on port `9223`, `Chrome-Flow-Studio-2` on port `9224`, `Chrome-Flow-Studio-3` on port `9225`. Sign into each Google account & open/create 1 Flow Project per window ONCE — `flow_browser_zero_token.mjs --workers 3` automatically detects & saves each account's `/project/...` URL into `config/studio.config.json` and auto-uploads missing `REF_*`/`KF_*`/`VOICE_*` ingredients per worker!)*
2. **Compile Clean Scale-Cage Prompts & Zero-Token Flow Manifest**:
   ```powershell
   uv run python scripts/compile_and_audit_prompts.py --series dai-chien-chung-cu --episode <ep_id>
   uv run python scripts/export_flow_dom_macros.py --series dai-chien-chung-cu --episode <ep_id>
   ```
3. **Phase 1 — Generate Start-Frame Images ONLY (`Nano Banana Pro · 9:16 · x1`) & Build Contact Sheet**:
   ```powershell
   node scripts/flow_browser_zero_token.mjs --episode <ep_id> --phase images --workers 3
   uv run python scripts/build_contact_sheet.py --episode <ep_id>
   ```
   *(To regenerate only specific shots after inspection: `node scripts/flow_browser_zero_token.mjs --episode <ep_id> --phase images --only ep01_sc01_sh04,ep01_sc02_sh08`)*
   -> **HARD STOP & SHOW CONTACT SHEET TO USER FOR PROPORTION APPROVAL!** Never run `--phase videos` before `IMAGES_APPROVED.flag` exists!
4. **Phase 2 — Generate Videos (`Khung hình` for Silent + `Thành phần` 2-Chip Lock for Dialogue) After User Approval**:
   ```powershell
   New-Item -ItemType File -Force series/dai-chien-chung-cu/episodes/<ep_id>/.harness/IMAGES_APPROVED.flag
   node scripts/flow_browser_zero_token.mjs --episode <ep_id> --phase videos
   uv run python scripts/verify_continuity_gate.py --series dai-chien-chung-cu --episode <ep_id> --mode video
   ```
   - **Silent Shots (`mouth_state != "speaking"`) -> Force `Khung hình` (`Frames to Video`)**: Attach `KF_<SID>` into the `Bắt đầu` (`Start Frame`) slot for **100% Frame-0 pixel lock** and zero live-action drift.
   - **Speaking Shots -> Strict 2-Chip `Thành phần` (`Ingredients`) + Exact `KF_<SID>` Rename/AssetKey Match**:
     - Rename every approved Start-Frame in Flow to `KF_<SID>` (or match strictly by exact `assetKey` / uploaded `KF_<SID>.png` — NEVER search ambiguous auto-titles like `"Tabby cat..."` which collide across multiple cards!).
     - Attach **ONLY `["KF_<SID>", "VOICE_<SPEAKER>"]`** (`chipCount === 2` verified before clicking `Bắt đầu tạo`!). **NEVER** attach 16:9 `REF_<CHAR>` in Phase 2.
     - Every Phase 2 video prompt (`<= 1,850 chars`, `03g`) MUST include `STRICT START-FRAME & SCALE LOCK`, `12fps stop-motion animation filmed on twos, hand-sculpted matte plasticine clay miniature (chalky matte texture, visible thumbprints, zero specular highlights, zero CGI sheen, zero real fur/skin)`, `SOLO SINGLE-CHARACTER FRAME` (when 1 char), and **ZERO metric numbers (`42cm`, `1:3`)**.
   - **Asynchronous Cloud-to-Local Streaming GPU Sidecar (ON by default in `--phase videos`, disable via `--no-stream-postproc`)**:
     - Whenever `--phase videos` runs, `flow_browser_zero_token.mjs` spawns one persistent local GPU sidecar (`scripts/stream_shot_postproc.py --daemon`, `<= 1.8–3.8 GB` Peak VRAM on Dell 7760 8GB & GTX 1080 Ti 11GB).
     - Each downloaded `_raw.mp4` / `_bridge_raw.mp4` is dispatched non-blockingly (`0ms` wait on browser workers) to run per-shot `04d` Video QC + dead-silence check + FFmpeg untouched trim + `BS-RoFormer` + `RVC v2 40kHz (RMVPE)` + live CPU `faster-whisper-small` ASR verification concurrently while Google Flow renders subsequent clips!
     - Any clip failing visual QC, dead-silence, or severe ASR divergence is deleted and **re-queued immediately onto the active Flow pool** (up to `--max-stream-rerolls 2`, automatically engaging `04e` Hybrid Frames fallback on `[04d-F0-REFRAME]`), and all passing clips write `audio_tts/.stream_postproc_cache.json` + `.vc_sha1_cache.json` so Stage 5 `score_episode_audio.py` hits `0.00s` stream-cache!
   - **Mandatory Post-Video Audit Gate**: Run `verify_perceptual_and_master_qc.py --episode <ep_id> --mode video` (which verifies Frame-0 MAE, DINOv2 clay stability, OWLv2 prop/bipedal checks, `[04d-CAT-ZOOM]`, `[04d-SPECULAR-CLAY]`, and stamps `.harness/VIDEO_QC_PASS.flag`) BEFORE running `score_episode_audio.py` or Remotion NLE!

---

## 2. Dec 2026 Google Flow DOM & Single-Account 3-Project Parallelism (`--projects 3`)
1. **Mandatory `flow-settings-dialog` Direct-Studio Switch Guard (`ensureDirectStudioMode()`)**:
   - New Google Flow accounts default to **Flow Agent mode** (`Sử dụng Tác nhân Flow mới = true`, which hides `settings-trigger-button` and forces `16:9 x2` + `Confirm Always`) and may default to **`Trả về video không có âm thanh = true`** (which silently mutes all Phase 2 videos!).
   - Before every session, `flow_browser_zero_token.mjs` MUST open `flow-settings-dialog` and toggle OFF: `Sử dụng Tác nhân Flow mới`, `Trả về video không có âm thanh`, and (on Ultra accounts) `Hình mờ có thể nhìn thấy`.
2. **Updated Dec 2026 Flow Selectors**:
   - Asset picker popover: target `<flow-add-menu-popover-content>` directly (dismiss `flow-change-log-modal` / tooltips that otherwise occupy `.cdk-overlay-pane[0]`).
   - Do NOT truncate gallery scans to `.slice(0, 24)` — left sidebar `40x40` `/asb/` thumbnails consume early slots; match strictly by `base(img.src)`.
   - Video model & duration controls: silent/BRIDGE `Khung hình` clips at `720p` use **`Veo 3.1 - Lite`** (`4 giây / 6 giây / 8 giây` buttons), while dialogue clips use **`Omni 1.2 Flash`** (`720p`) with duration range slider `<input type="range" aria-label="Độ dài">` where `value = seconds - 3` (e.g., `8s -> 5`).
3. **Single-Account Multi-Project Pool (`--projects 3 --only-accounts <id>`)**:
   - A single high-credit Google AI Ultra account (e.g., `acc_qt` on isolated profile `Chrome-Flow-Studio-QT`, port `9226`) can run **3 parallel `/project/<uuid>` tabs** (`ensureMultiProjectPages()`) guarded by a per-browser UI mutex (`withBrowserUiLock()`) + periodic `page.bringToFront()` to prevent Chrome background-tab throttling while executing 3x concurrent renders cleanly.

---

## 3. Emergency Fallback Channel (`browser` Subagent `Model="flash"`)
Use ONLY if DOM selectors on `flow.google.com` change and need live inspection:
1. Force `Model="flash"`, max `8–9` shots per lot, zero `take_screenshot` polling, and NEVER touch `textarea.g-recaptcha-response` (target strictly `div.ProseMirror[aria-label="Bạn muốn tạo những gì?"]`).
2. Once the updated selector is identified, patch `scripts/flow_browser_zero_token.mjs` immediately so batch rendering stays on **CDP Port `9222` (`0` tokens)**.
