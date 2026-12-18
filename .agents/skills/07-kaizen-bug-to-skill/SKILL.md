---
name: 07-kaizen-bug-to-skill
description: Self-evolving Kaizen engine. Activate EVERY TIME you fix a recurring bug, QC failure pattern, prompt glitch, DOM change, or environment issue to crystallize the root cause and prevention rule into a shared (.agents/skills/) or series-specific (series/<slug>/.agents/skills/) skill.
---

# 07 — Kaizen Bug-to-Skill Crystallizer (Self-Evolving Studio Memory)

Whenever a bug, pipeline error, visual artifact, or prompt defect is diagnosed and resolved, **do not leave the fix buried in chat history**. Codify it into an executable guardrail or skill so no future episode or series ever hits the same failure.

## Step 1: Classify Scope (`shared` vs. `series`)
- **`--scope shared` (`.agents/skills/learned-<slug>/SKILL.md`)**:
  - Choose when the fix applies to **ANY** animated series (e.g., Windows/FFmpeg/Remotion issue, Google Flow CDP `.cdk-overlay-backdrop` fix, Veo 3.1 mouth-flap prompt pattern, Three.js WebGL shadow/frustum bug, OpenCV color-space edge case).
- **`--scope series` (`series/<series_slug>/.agents/skills/series-learned-<slug>/SKILL.md`)**:
  - Choose when the fix applies ONLY to **one specific series's characters, props, slang, or 3D set** (e.g., `@ToTruong`'s glasses clipping at `fov > 45`, `dai-chien-chung-cu` balcony glass reflection under `3200K`, character-specific Vietnamese catchphrase syllable overflow).

## Step 2: Crystallize via Deterministic CLI
Run `studio_ctl.py crystallize-skill` to generate a validated `SKILL.md` (with proper YAML frontmatter), register the path in `.agents/skills.json`, and append an evidence record to `.harness/lessons.md`:

```powershell
uv run python scripts/studio_ctl.py crystallize-skill `
  --scope shared `
  --name veo-silent-mouth-lock `
  --description "Prevents Veo 3.1 background clay characters from moving their mouths during group dialogue shots." `
  --symptom "Tier-2 and Tier-3 characters lip-sync along with Tier-1 speaker's Vietnamese line." `
  --root-cause "Veo 3.1 broadcasts audio energy to unanchored faces unless explicitly locked per dummy position." `
  --fix-steps "1. Append 'keeps mouth tightly closed, lips sealed still' to every non-speaking character clause.||2. Verify via 2fps optical-flow mouth check in verify_continuity_gate.py." `
  --verify-cmd "uv run python scripts/compile_and_audit_prompts.py --series dai-chien-chung-cu --episode ep01_chiec_dep_to_ong"
```

## Step 3: Anti-Sprawl Consolidation Law (Update Core Skill First!)
- **Default (`95%` of fixes)**: Fold new rules, thresholds, and banned tokens **directly into the canonical owning Core Skill (`01a`..`06`, `03h`, or series `dccc-*`)** AND append `[LEARNED-XXX]` to `.harness/lessons.md` — NEVER spawn redundant `learned-*` files that contradict or duplicate existing Core Skills!
- **Standalone Skill Exception**: Create a new numbered domain skill (or `crystallize-skill`) ONLY when introducing an orthogonal pipeline subsystem with its own CLI/detectors; archive superseded `learned-*` drafts into `.agents/_archived_skills/` immediately after merging.

## Step 4: Mandatory Series-Wide Skill Sync Propagation (`Gate 0`)
- Immediately after creating or updating ANY shared or series skill, run:
  ```powershell
  uv run python scripts/sync_and_audit_skills.py --all-episodes --auto-refresh
  ```
- This recomputes `skills_catalog_sha256` across all `.agents/skills/*/SKILL.md` and `series/<slug>/.agents/skills/*/SKILL.md`, updates `series/<slug>/.harness/skills_sync_registry.json`, and refreshes stale manifests across every episode so every upcoming video run inherits the latest skill automatically!
