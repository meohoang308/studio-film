---
name: 01d-script-beat-dedup-and-spoiler-gate
description: Script Beat-Deduplication & Anti-Spoiler Twist Gate (distilled from badgids/Story-Film-Skills story-architecture). Gate 1B scans spoken turns within each scene to prevent earlier dialogue from spoiling a payoff reveal 1-5 shots later.
---

# Script Beat-Deduplication & Anti-Spoiler Gate (`01d`)

## Purpose
Prevent comedic twists and mystery reveals from losing punch when an earlier character states the exact secret/explanation ("giấu sau bình trà", culprit identity, hidden motive) that the payoff character reveals a few shots later.

## Hard Rules (Gate 1B)
1. **Single-Reveal Information Economy:** Each plot secret or comedic reveal owns **at most ONE** explicit explanatory dialogue turn per scene.
2. **Pre-Twist Hint Rule:** Earlier shots (1–5 shots before the payoff reveal) may point physically, gasp, stall, or drop a subtle misdirection — they MUST NOT name both the hidden object and its causal source/hiding spot before the payoff speaker delivers the twist.
3. **Deterministic Gate (`compile_and_audit_prompts.py`):** Within every `scene_id`, spoken turns `i` and `j` (`1 <= j - i <= 5`) are stripped of Vietnamese stopwords and compared for content-word overlap. Any pair sharing `>= 5` unique content tokens AND `>= 0.35` overlap ratio fails Gate 2 with `[01d-SPOILER-REDUNDANCY]`.
4. **Clean Resolution:** Either delete the redundant shot (`_removed_<sid>/`) or rewrite the earlier turn so it triggers physical interruption without spoiling the explanation.
