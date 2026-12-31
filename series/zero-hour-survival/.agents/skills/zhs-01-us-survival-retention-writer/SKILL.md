---
name: zhs-01-us-survival-retention-writer
description: US-market 14-18 min second-person ("YOU") survival documentary screenwriting skill distilled from creator-studio/youtube-script-writer, Jamailar/high-retention-video-script (HKRR + Stimulus Clock), vidmoat/skills (Documentary Storyteller & Retention Editor), and hoodini/ai-agents-skills (director). Enforces 0-35s In-Medias-Res Cold Open, 6-Act Open-Loop pacing, >=2 counterintuitive Decision Forks, zero Wikipedia intros, and fact_ledger citations.
---

# ZHS-01 — US Survival Documentary Retention Writer (`14–18 min`)

Distilled from:
- `creator-studio/skills/youtube-script-writer`: Surviving the first-30s retention cliff, beat-sheet mini-hooks, over-delivering payoffs.
- `Jamailar/high-retention-video-script`: HKRR (Hook, Keep, Reward, Re-hook) + Stimulus Clock visual shifts.
- `vidmoat/skills`: Documentary Storyteller paper edits & Retention Editor zero-filler discipline.
- `hoodini/ai-agents-skills/director`: Lock the narrative spine in words before rendering a single pixel.

## Core Screenwriting Laws
1. **Second-Person Immersion (`"YOU"`)**: Every act places the viewer inside the clock (`"It's 5:34 PM. You have 47 seconds..."`). Never open with `"In 2011, Wikipedia states..."` or flat textbook summaries.
2. **Cold Open Match (`00:00–00:35`)**: Frame 0 matches the thumbnail promise instantly — siren/impact cue, physical danger cue, countdown clock (`T-00:47`), and initial `SURVIVAL ODDS: 11%`.
3. **6-Act Open-Loop Skeleton (`1,900–2,800` US English words)**:
   - Cold Open -> Act 1 (Calm & Ignored Signs) -> Act 2 (**Decision Fork #1**, Mid-Roll #1 cliffhanger at `~05:30`) -> Act 3 (Peak Physics & Myth Debunk) -> Act 4 (**Decision Fork #2** structural crisis) -> Act 5 (**Decision Fork #3** silent aftermath killers, Mid-Roll #2 cliffhanger at `~11:30`) -> Act 6 (Final Odds Score, 5-Rule Checklist & Ep N+1 Teaser).
4. **Counterintuitive Decision Forks (`>= 2`, ideal `3`)**: Present an intuitive-sounding deadly choice (`Choice A: FATAL`) vs. the real physics-backed lifesaving move (`Choice B: SURVIVE`). Insert a **`0.90s` tactical dead silence** immediately before every reveal stamp.
5. **Stimulus Clock & Visual Discipline**: Target `<= 10.5s` average spoken beat (`4–6.5s` effective visual change via parallax, gauges, or diagram layers) and cite verified `fact_id` entries from `.harness/fact_ledger.json`.
6. **Natural Spoken American Cadence**: Short punchy sentences (`6–14` words alternating with `15–22` word tension builders). Zero AI buzzwords (`delve`, `tapestry`, `testament`, `embark`, `ever-evolving`).
7. **Monotonic Event Clock, Anti-Spoiler Before Forks & Contiguous Shorts Slices**: Enforce non-decreasing `act_number` (`0` -> `1..6`), strictly monotonic real-time `clock_label` timestamps across Acts `1..6` (supports overnight/multi-day rollover via `DAY N` or `>= 8 PM -> <= 6 AM`), mandatory `pause_after_sec >= 0.75s` on every Fork `prompt` immediately followed by its `reveal` beat, zero `danger_level == "SAFE"` spoilers in the 3 beats preceding a Fork `prompt`, and contiguous `short_clip_tag` slices opening on full-motion video (`flow_motion`/`wan_local`, target `<= 58.0s`). Enforced automatically in Gate 1 (`scripts/compile_us_survival_episode.py`).
8. **Dynamic Emotional Cadence & Eyewitness Grounding (Ep 02+)**: Enable `dynamic_cadence: true` (`0.91x` eerie calm/aftermath valleys, `0.95x` narration baseline, `1.00x` countdown/climax peaks) in Kokoro-82M synthesis and weave `2–3` brief verified `eyewitness_quote` cards into Act valleys to heighten US documentary realism.
