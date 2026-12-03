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
     - Every Phase 2 video prompt MUST include `STRICT START-FRAME & SCALE LOCK`, `3D stylized soft-matte clay and designer vinyl toy caricature animation, strictly ZERO photorealism, NO real animal fur, NO live-action human skin`, `SOLO SINGLE-CHARACTER FRAME` (when 1 char), and **ZERO metric numbers (`42cm`, `1:3`)**.
   - **Mandatory Post-Video Audit Gate**: Run `verify_continuity_gate.py --mode video` (which verifies Frame-0 & Mid-Frame MAE against `*_start.png` and builds `dist/video_qc_contact_sheet.png`) and visually confirm `0` live-action frames and `0` burned-in text BEFORE running Remotion NLE!

---

## 2. Emergency Fallback Channel (`browser` Subagent `Model="flash"`)
Use ONLY if DOM selectors on `flow.google.com` change and need live inspection:
1. Force `Model="flash"`, max `8–9` shots per lot, zero `take_screenshot` polling, and NEVER touch `textarea.g-recaptcha-response` (target strictly `div.ProseMirror[aria-label="Bạn muốn tạo những gì?"]`).
2. Once the updated selector is identified, patch `scripts/flow_browser_zero_token.mjs` immediately so batch rendering stays on **CDP Port `9222` (`0` tokens)**.
