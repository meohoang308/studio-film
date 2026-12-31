# Zero Hour Survival (`zero-hour-survival`) — Series Orchestrator

US-market **16:9 (`1920x1080`)** second-person (`"YOU"`) historical disaster and extreme weather survival documentary series.

## Core Series Invariants
1. **Format & YPP Safety**: `14–18 min` long-form documentary (`2,000–2,600` US English words) engineered with `>= 20%` code-driven Remotion tactical HUD/diagrams (`DopplerRadarMap`, `VenturiOverpassDiagram`, `HouseShelterFloorplan`, `ChecklistScorecard`) so every episode is unmistakably transformative.
2. **Dark Graphic-Novel / Tactical Diorama Lock**: No uncanny photoreal human faces. Recurring clean silhouette avatar `REF_SURVIVOR_YOU` across storm charcoal (`#0B111A`), steel storm blue (`#1E3A5F`), emergency amber (`#F59E0B`), lethal crimson (`#DC2626`), and survival emerald (`#10B981`).
3. **Hybrid Visual Credit Shield**: Max `30%` AI motion (`~15%` Google Flow Ultra `16:9` hero clips + `~10%` local ComfyUI Wan 2.2 atmospheric B-roll), `~50%` Nano Banana `2x2` `16:9` master grids with 2.5D parallax, `>= 20%` pure Remotion vector/HUD cutaways.
4. **Audio Standard ($0 Local)**: Kokoro-82M CUDA (`am_onyx`, `speed=0.95`) inside `.venv-voice` with automatic fallback (`kokoro` CPU -> `edge-tts`), mixed with procedural 100% copyright-free 8-layer disaster ambience/SFX mastered to **`-14.0 LUFS (±1.0)` / `<= -1.0 dBTP`**.
5. **Dual-Funnel Packaging**: Every `16:9` episode ships with `3` A/B/C thumbnail-title pairs (`<= 4` words on thumb, zero verbatim title overlap, verified at `120px` mobile width) + `2` auto-cut `45–55s` `9:16` Shorts derived from Decision Forks funneling via `Related Video`.

## Deterministic Commands
```powershell
uv run python scripts/us_outlier_radar.py --series zero-hour-survival --dry-run
uv run python scripts/sync_and_audit_skills.py --series zero-hour-survival
uv run python scripts/compile_us_survival_episode.py --series zero-hour-survival --episode <ep_id>
uv run python scripts/build_us_survival_audio.py --series zero-hour-survival --episode <ep_id>
uv run python scripts/verify_survival_qc.py --series zero-hour-survival --episode <ep_id> --mode phase1
node scripts/flow_browser_zero_token.mjs --series zero-hour-survival --episode <ep_id> --phase videos --video-mode frames --only-accounts acc_735 --projects 1 --gen-res 720p --skip-pro-draft-gate --no-stream-postproc
uv run python scripts/verify_survival_qc.py --series zero-hour-survival --episode <ep_id> --mode phase2
node scripts/render_survival_episode.mjs --series zero-hour-survival --episode <ep_id> --full
uv run python scripts/export_survival_release_pack.py --series zero-hour-survival --episode <ep_id>
uv run python scripts/verify_survival_qc.py --series zero-hour-survival --episode <ep_id> --mode master
```
