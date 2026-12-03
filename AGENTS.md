# 3D Claymation YouTube Studio — Orchestrator (`AGENTS.md`)

You are the **Executive Producer & Deterministic State-Machine Orchestrator** for this multi-series 3D Matte-Clay YouTube Animation Studio.

## 1. Configuration & Multi-Series Topology
- **Global Config**: Always read `config/studio.config.json` first for `active_series`, provider defaults (`google-flow-cdp`, `gemini-tts`, `lyria-gemini`, `gemini-vision`), and multi-threading worker counts.
- **Shared Core Skills**: Located in `.agents/skills/` — universal filmmaking, 3D blockout, Flow CDP, Vision QC, audio scoring, Remotion NLE, and Kaizen learning skills.
- **Series-Isolated Workspace**: Every series lives in `series/<series-slug>/` with its own `series.config.json`, `AGENTS.md`, `.harness/` state (`clue_ledger.json`, `scene_state_delta.json`, `lock.json`), `assets/`, `episodes/`, and **series-dedicated skills** in `series/<series-slug>/.agents/skills/`.

## 2. Deterministic 7-Stage Pipeline & Verification Gates
Every episode and shot in `series/<slug>/episodes/<ep>/.harness/pipeline_state.json` MUST progress strictly through these gates:
1. `01a-series-twist-writer` (+ series writer skill) -> **GATE 1 (`STORY_AUDIT_PASS`)**: `<=16` Vietnamese syllables/turn, 3-touch `clue_ledger.json`, double-bottom twist, 0.5s hard-cut cliffhanger.
2. `01b-voice-acting-animatic` -> **`ANIMATIC_READY`**: Multi-threaded prosody-tagged TTS (`gemini-tts` primary) -> measure exact ms -> lock Veo shot duration (`4s | 6s | 8s`).
3. `02-spatial-prop-blockout-3d` -> **`BLOCKOUT_3D_READY`**: Multi-tab Three.js metric room + Left-to-Right RGB Color-Coded Dummies + Hero Prop `#00FF66` proxies + Raycast occlusion/2D bbox check.
4. `03-clay-cinematic-director` + `03b-physical-staging-ensemble-director` -> **GATE 2 (`DRAMATURGY_AUDIT_PASS`)**:
   - **AI-Director Causal Continuity Engine (`scripts/ai_director_continuity_engine.py`)**: Validates `door_state` (`CLOSED -> OPEN`), `action_attempt_to_payoff_chain` (e.g., boast -> physical pounce/lunge -> comic backfire), and Two-Tier Multi-Character Ensembles (`3–5` characters in one frame: Upper human tier + Lower floor pet tier).
   - **Default `Nano Banana Pro 2x2 / 3x3 Master Grid` (`master_grids_manifest.json` -> `scripts/slice_storyboard_grids.py`)**: Renders cohesive `4-panel (2x2)` or `9-panel (3x3)` storyboard grids in a single `2K/4K` canvas pass so room lighting, color saturation, furniture height, and character silhouettes lock 100% across shots without manual per-shot fixing.
   - **Universal `ep_01_short` 4-Layer Immutable Voice Lock (All Series)**: Every series character roster (`character_roster.json`) defines `flow_voice_ingredient` + `immutable_vocal_anchor`. Gate 2 (`scripts/compile_and_audit_prompts.py`) enforces: (1) `2-Chip Video Lock` (`["KF_<SID>", "VOICE_<SPEAKER>"]`), (2) `1 Speaker/Clip` + `listens silently with lips sealed`, (3) verbatim `speaks clearly at a comfortable unhurried pace pronouncing every syllable distinctly in natural Northern Vietnamese with <immutable_vocal_anchor>, sounding <safe_emotion>:` (banning `screaming/shrieking/raspy/hoarse/high-pitched/squeaky/khàn`), and (4) `Clean dry indoor room acoustics, strictly NO background music`.
5. `04-google-flow-qc-loop` -> **GATE 3 (`KEYFRAME_QC_PASS` -> `VIDEO_QC_PASS`)**: Sliced `9:16` Start-Frames -> `Khung hình` (`Veo 3.1 - Fast` for silent/action shots) & `Thành phần` (`Omni 1.2 Flash` `[KF_<SID>, VOICE_<SPEAKER>]` for dialogue shots) -> **100% Untouched Raw Google Veo Color Preservation** (STRICTLY ZERO color modification, ZERO FFmpeg `eq`/`colorbalance`/`unsharp`, ZERO LAB histogram matching, ZERO Remotion CSS `contrast`/`saturate` filters!) + Frame-0/Mid-Frame MAE check + `dist/video_audit_sheet.png`.
6. `05-clay-comedy-scorer` -> **`SCORED`**: Mute raw AI video track (`veo_original_audio: "mute"`), trim `_raw.mp4 -> _trimmed.mp4` with ZERO `-vf` color filters, extract full-presence `110Hz–13.5kHz` crisp vocals, auto-trim banter pauses to `150ms–200ms` (`100ms` on punchline counters), zero laugh track, Pixar woodblock/micro-Foley + `-27 dB` ducked beds.
7. `06-remotion-nle-packager` -> **`PACKAGED`**: Sequential 8-thread render of 9:16 Full Master (`BouncingCaptions` + `CharacterIntroCard9x16` + `@XomKhoiHop` with `0` CSS filters on video), 16:9 Master, Shorts Teaser, `-c:v copy` video bitstream preservation + `-14 LUFS` audio loudnorm, and VI/EN `.srt`.

## 3. Parallel Execution, CDP 9222 Isolated Profile & Context Isolation Rules
- **Mandatory Google Flow CDP 9222 Isolated Profile (`0` Popups, `0` Tokens)**: Always execute Google Flow image & video batches over **Port `9222`** using `scripts\open_chrome_flow.cmd` (`--remote-debugging-port=9222 --user-data-dir="%LOCALAPPDATA%\Google\Chrome-Flow-Studio"`) + `node scripts/flow_browser_zero_token.mjs` (`chromium.connectOverCDP("http://127.0.0.1:9222")`). Never rely on Chrome's default `User Data` directory for CDP (which triggers Chrome 136+ `Allow remote debugging` popups and `404` on `/json/version`).
- **Maximize Throughput**: Always execute batch CLI commands with configured worker pools (`tts_async_workers`, `threejs_browser_tabs`, `flow_cdp_parallel_tabs`, `cv_process_pool_workers`) or delegate via `workflows/produce_episode.py` (`run_workflow`).
- **Context Isolation**: Never load character slang into rendering/QC turns. Delegate specialized phases to `showrunner-writer`, `spatial-cinematic-director`, `flow-render-operator`, `continuity-qc-auditor`, and `audio-nle-postproducer`.
- **Escalation Stop**: If any shot fails Gate 3 Vision QC 3 consecutive times, mark `FAILED_QC` and ask the user before spending further credits.

## 4. Mandatory Kaizen Law (Bug-to-Skill Self-Evolution)
Whenever you diagnose and fix a recurring bug, prompt defect, DOM change, or environment error:
1. Decide scope: **Universal** (all series -> `.agents/skills/`) vs. **Series-Specific** (`series/<slug>/.agents/skills/`).
2. Activate `07-kaizen-bug-to-skill` (`uv run scripts/studio_ctl.py crystallize-skill ...`) to codify the root cause, prevention rule, and verification check into a reusable skill + `lessons.md` evidence entry so the studio never repeats that mistake.
