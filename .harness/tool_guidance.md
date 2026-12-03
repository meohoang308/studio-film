# Studio Tool Guidance (`tool_guidance.md`)

## 1. Google Flow CDP (`google-flow-cdp` on Port 9222)
- Launch persistent Chrome profile once so Google AI Ultra session stays signed in:
  `chrome.exe --remote-debugging-port=9222 --user-data-dir="C:\chrome-flow-profile"`
- **Multi-Tab Concurrency**: Keep `flow_cdp_parallel_tabs` at `2` (or max `3` with 800ms stagger) so Angular `.cdk-overlay-backdrop` modals and ProseMirror prompt editors do not collide.
- **Veo 3.1 Multi-Character Rule**: Never attach `>3` raw character sheets into Veo 3.1 Ingredients mode. Always composite `Start Frame` (`start.png`) and `End Frame` (`end.png`) in **Nano Banana Pro** first, then pass `-s start.png -e end.png` to Veo 3.1 First & Last Frame.
- **DOM Selector Fallback**: If `flow-mcp` or CDP script throws a selector timeout after a Google Flow frontend update, invoke Antigravity's built-in `browser` subagent once to inspect the updated DOM selector, then run `07-kaizen-bug-to-skill` to persist the updated selector.

## 2. Gemini Native Audio TTS (`gemini-tts`)
- Primary voice engine configured in `config/studio.config.json` (`gemini-2.5-flash-preview-tts`).
- Always pass prosody performance directions (e.g., sarcastic sigh, deadpan micro-pause) alongside character `voice_id` from `series/<slug>/assets/characters/character_roster.json`.
- If `GEMINI_API_KEY` is unset during offline testing, `build_voice_animatic.py` automatically cascades along `fallback_chain` (`gemini-tts -> elevenlabs -> edge-tts`) and logs the provider used per line.

## 3. Portable FFmpeg Resolution on Windows
- Global `ffmpeg` may be absent on clean Windows machines. All Python scripts resolve FFmpeg automatically via `scripts/media_utils.py` (`shutil.which("ffmpeg")` -> `imageio_ffmpeg.get_ffmpeg_exe()`). Always use `media_utils.get_ffmpeg_bin()` instead of hardcoding `"ffmpeg"`.
