---
name: learned-chrome-cdp-9222-isolated-profile
description: >-
  Enforces isolated --user-data-dir (%LOCALAPPDATA%\Google\Chrome-Flow-Studio) with --remote-debugging-port=9222 via open_chrome_flow.cmd so Playwright chromium.connectOverCDP connects cleanly without Chrome 136+ Allow remote debugging popups or MCP upload_file blocks.
---

# Kaizen Prevention Skill: `learned-chrome-cdp-9222-isolated-profile`

## Observed Symptom
Connecting Playwright CDP to default Chrome User Data returns 404 on /json/version or hangs on Chrome's Allow remote debugging prompt, while Chrome DevTools MCP blocks local disk upload_file.

## Verified Root Cause
Chrome 136+/140+ restricts remote debugging on the default User Data directory for security, whereas an explicit non-default --user-data-dir opens full HTTP/WS CDP on port 9222 without interactive prompts.

## Mandatory Prevention & Fix Rules
- Always launch Chrome via scripts\open_chrome_flow.cmd (--remote-debugging-port=9222 --user-data-dir=%LOCALAPPDATA%\Google\Chrome-Flow-Studio)
- Connect Playwright via chromium.connectOverCDP('http://127.0.0.1:9222') in scripts/flow_browser_zero_token.mjs (0 LLM tokens)
- Upload local REF_*/KF_*/VOICE_* files directly via Playwright setInputFiles and save outputs via download.saveAs()

## Verification Command
```powershell
node scripts/flow_browser_zero_token.mjs --episode ep01a_khach_que_bam_chuong_802 --phase images --dry-check
```
