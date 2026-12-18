---
trigger: always_on
---

# Studio Hard Guardrails (Invariant Laws)

1. **Zero Translationese in Dialogue**: Ban dubbed-sitcom phrasing ("Ôi Chúa ơi", "Anh đang đùa tôi đấy à?"). Every Vietnamese dialogue turn MUST be `<= 16` syllables (`< 5.0s`), conversational, and free of self-explaining punchlines.
2. **Spatial & Multi-Character Lock**:
   - Never mutate canonical `apartment_unit_spec.json` or character heights without running `uv run scripts/studio_ctl.py lock-world --force`.
   - Every character in a shot MUST have a unique high-contrast `dummy_hex` ordered strictly **Left-to-Right** (`characters_left_to_right`).
   - Bypass Veo 3.1's 3-ingredient ceiling by compositing `>= 3` characters in **Nano Banana Pro** (`Start` & `End` frames, `<= 6` reference images/pass) first, then sending ONLY `start.png` + `end.png` to **Veo 3.1 First & Last Frame**.
3. **Cinematography, Acting & 100% Raw Veo Color Preservation**:
   - **NEVER Modify Google Veo Video Colors**: Keep 100% of Google Veo's original video colors untouched from `_raw.mp4` -> `_trimmed.mp4` -> Remotion NLE -> final `.mp4` (`0` FFmpeg `eq`/`colorbalance`/`curves`/`unsharp`, `0` CIE-LAB histogram matching, `0` Remotion CSS `contrast()`/`saturate()` filters, and `-c:v copy` during final `-14 LUFS` audio mastering).
   - Ban abstract emotion/lighting adjectives (`sad`, `nervous`, `angry`, `bright lighting`, `cinematic lighting`). Translate into physical Eye-Lead (`0.5s`), double micro-blink, hand/prop subtext, and motivated `3200K`/`5600K` practical sources.
   - Max **1** camera movement per `4s/6s/8s` shot.
   - Every non-speaking character MUST explicitly include `keeps mouth tightly closed` in Veo prompts.
4. **Audio, 4-Layer `ep_01_short` Voice Lock & Broadcast Mastering (All Series)**:
   - Across ALL series, every spoken video prompt MUST embed the character's verbatim `immutable_vocal_anchor` (`character_roster.json`), `speaks clearly at a comfortable unhurried pace pronouncing every syllable distinctly`, `<= 1` speaker per clip (`listens silently with lips sealed` on listeners), `2-Chip Video Lock` (`["KF_<SID>", "VOICE_<SPEAKER>"]`), and `Clean dry indoor room acoustics, strictly NO background music`; strictly ban voice-breaking words (`screaming, shrieking, raspy, hoarse, gravelly, high-pitched, squeaky, childlike, khàn`).
   - Mute raw AI video track (`veo_original_audio: "mute"`). Drive Frame-0 lip timing (`playbackRate: 1.0`) with `-14.5 LUFS` extracted vocals + `10ms` Butterworth `word_timings` syllable alignment + `F0` pitch-band consistency guard, continuous mood-segmented BGM, and final master normalized via FFmpeg `loudnorm` to **`-14 LUFS (±1.0)`** and **`< -1.0 dBTP`**.
5. **Windows & Chrome CDP 9222 Execution Hygiene**:
   - Always invoke Python via `uv run python ...` (never bare `pip` or system python).
   - Always invoke Node package CLIs via `node ...` or `npm.cmd` / `npx.cmd` (avoid `.ps1` wrappers blocked by PowerShell ExecutionPolicy).
   - Always run Google Flow browser automation over **CDP Port `9222` with the isolated profile** in `scripts\open_chrome_flow.cmd` (`--remote-debugging-port=9222 --user-data-dir="%LOCALAPPDATA%\Google\Chrome-Flow-Studio"`) via `node scripts/flow_browser_zero_token.mjs` (`chromium.connectOverCDP`), preventing Chrome 136+ `"Allow remote debugging"` popups, `upload_file` sandbox blocks, and LLM token burn.
6. **Mandatory Pre-Render Live Skill Scan & Cross-Episode Quality Sync (`Gate 0: SKILLS_SYNC_PASS`)**:
   - Every image or video generation run across ALL series MUST first scan ALL shared core skills (`.agents/skills/*/SKILL.md`) AND ALL series-dedicated skills (`series/<slug>/.agents/skills/*/SKILL.md`) via `scripts/sync_and_audit_skills.py` (enforced automatically inside `flow_browser_zero_token.mjs`, `auto_qc_and_reroll.py`, `export_flow_dom_macros.py`, and `run_episode_pipeline.py`).
   - Whenever any skill is added or updated, stale episode manifests MUST auto-refresh to the live `skills_catalog_sha256` before rendering so quality (`9:16` 3D Standee blockout, max-2-wide Episode-1A camera transitions, 4-layer voice lock, raw Veo color) stays 100% synchronized across every episode in the series.
