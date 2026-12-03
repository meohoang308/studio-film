---
name: 04-google-flow-qc-loop
description: Multi-threaded driver for Google Flow CDP (port 9222), Gemini API, and 3D Animatic fallback, paired with Gate 3 Vision Continuity QC, OpenCV LAB Histogram Color Match, and 2fps mid-clip temporal verification.
---

# 04 — Google Flow Multi-Tab Execution & Gate 3 Vision/Color QC (Shared Core)

Executes high-concurrency image/video generation and enforces visual/color/temporal ground truth before post-production.

## Execution Workflow
1. **Check Active Provider**: Read `config/studio.config.json` -> `providers.video_image.default` (`google-flow-cdp` by default; overrideable via `--provider animatic-3d` for 0-credit Leica Reels or `--provider gemini-api`).
2. **Phase 4A — Parallel Keyframe Generation (`Start` & `End` Frames)**:
   ```powershell
   uv run python scripts/flow_driver.py --series <slug> --episode <ep_id> --stage keyframes
   ```
3. **Phase 4B — Gate 3A Keyframe Vision Continuity QC**:
   ```powershell
   uv run python scripts/verify_continuity_gate.py --series <slug> --episode <ep_id> --mode keyframe
   ```
   - Validates head-height ratio (`<= 10%` vs 3D Guide), Room Anchor floor/cabinet match, zero blocking hallucinations, and facial expression match inside `projected_head_bbox`. Auto-retries failed keyframes up to `3` times before halting.
4. **Phase 4C — Parallel Veo 3.1 First & Last Frame Generation**:
   *(Protected by `.agents/hooks/pre_tool_gate.mjs` — requires `KEYFRAME_QC_PASS`)*
   ```powershell
   uv run python scripts/flow_driver.py --series <slug> --episode <ep_id> --stage veo
   ```
5. **Phase 4D — Gate 3B LAB Histogram Color Match & Mid-Clip Temporal Check**:
   ```powershell
   uv run python scripts/verify_continuity_gate.py --series <slug> --episode <ep_id> --mode video
   ```
   - Matches every clip's LAB color histogram to its `Room Anchor` master image across CPU worker processes, samples `2 fps` frames to catch tail `0.5s` clay melting/mouth glitches (`trim_end_sec`), and stamps `VIDEO_QC_PASS`. See [flow_cdp_and_vision_qc.md](./references/flow_cdp_and_vision_qc.md).
