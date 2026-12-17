---
name: 01a-series-twist-writer
description: Universal multi-episode comedy/mystery screenwriting engine with Chekhov 3-touch clue ledger, double-bottom twists, and 0.5s hard-cut cliffhangers. Always pair with the active series's dedicated writer skill in series/<slug>/.agents/skills/.
---

# 01a — Multi-Episode Twist & Cliffhanger Screenwriter (Shared Core)

Use this skill at **Stage 1** when drafting or revising an episode script (`script_master.json` / `compiled_storyboard.json`) for ANY animated series in `series/<slug>/`.

## Mandatory Execution Sequence
1. **Identify Active Series**: Read `config/studio.config.json` -> `active_series` (or `--series <slug>`).
2. **Load Series-Specific Voice Skill**: Read all writing/lore skills inside `series/<slug>/.agents/skills/` (for example, Vietnamese apartment slang, pronoun shifts, and character archetypes) + `series/<slug>/.harness/clue_ledger.json`.
3. **Map Information Matrix (Oberg's 4 Quadrants)**:
   - What the *Audience knows* vs. what the *Protagonist assumes* vs. *Hidden Ground Truth*.
   - Reference [twist_cliffhanger_matrix.md](./references/twist_cliffhanger_matrix.md), [langgpt_tuong_thanh_templates.md](./references/langgpt_tuong_thanh_templates.md) (`Kẻ Tung - Người Hứng` & `Bao Phục`), and [anti_ai_khau_ngu_vn.md](./references/anti_ai_khau_ngu_vn.md) for authentic Vietnamese sparring and cliffhanger formulas (plus `2.5s Cold Overlap` at the start of Episodes `2..N`).
4. **Update Chekhov's 3-Touch Ledger (`clue_ledger.json`)**:
   - Every payoff prop/line MUST progress across 3 touches:
     1. `PLANTED_AS_JOKE` (disguised as a harmless gag/quirk).
     2. `BACKGROUND_BRUSH_BY` (visible in room background while characters argue about a red herring).
     3. `PAID_OFF` (reverses the climax assumption).
5. **Enforce Veo 3.1 Dialogue & Real-Life Cinema Pacing Discipline**:
   - **Never rush scenes like TikTok**: Every episode MUST have `>= 12–24` shots (`2–4` minutes), with **4–7 shots per scene** so conversations unfold gradually.
   - **Back-and-Forth Verbal Sparring ("Ăn Miếng Trả Miếng")**: Never jump straight to accusations or confessions in 1–2 lines. Progress through: *(a) Casual mundane opening -> (b) Polite probe & smooth deflection -> (c) Catching a tiny everyday contradiction -> (d) Silent reaction beat -> (e) Counter-reversal*.
   - **Mandatory Silent Breathing Shots (`>= 15%` of total shots)**: Weave in `4s–6s` non-verbal shots (morning atmosphere, silent awkward stare, sipping tea, inspecting a clue) so characters think before speaking.
   - Maximum **16 Vietnamese syllables** per line (`< 5.0s` natural speech), maximum **1 speaking character** per `4s/6s/8s` shot, with `0.85s` pre-speech eye-lead and `>= 1.65s` post-speech reaction linger.
   - **Mandatory End-of-Every-Episode Twist & `0.5s` Hard-Cut Cliffhanger (`[01a-END-TWIST-REQUIRED]` — Applies to BOTH Part A & Part B!)**: NEVER slice a split `Part A` (`epXXa`) ending flat inside `escalation`. Every standalone or split episode (`epXXa` AND `epXXb`) MUST build through `false_bottom_twist` and finish with `true_payoff_cliffhanger` on at least one of its final 2 shots + a `0.5s` (`0.3s–0.8s`) hard-cut cliffhanger and non-empty `hook_question_for_next_ep`.
6. **Verify Gate 1**:
   ```powershell
   uv run python scripts/audit_story_gate.py --series <slug> --episode <ep_id>
   ```
   Do not proceed to Stage 2 until `STORY_AUDIT_PASS` is recorded in `pipeline_state.json`.

## Pure Hanoi Northern Dialect & Anti-Caps Lock (Enforced by Gate 1)
- **Zero Southern Dialect Triggers**: Ban regional Southern particles/exclamations (`má ơi`, `tía ơi`, `ủa`, `coi kìa`, `nghen`, `hông`, `dữ vậy`, `bả`, `ổng`, `tui`, `chời ơi`) — they hijack Google Flow Omni 1.2 Native Audio into Saigon accent mid-episode! Always write natural Hanoi Northern Vietnamese (`Ối mẹ ơi`, `Ối giời ơi`, `Ơ kìa`, `Anh Xám nhìn này`).
- **Anti-Caps & Syllable Discipline**: Strictly `<= 20` syllables/turn (ideal `<= 16` so Omni 1.2 Flash's exact `4s/5s/6s/7s/8s` 1s slider minimizes credit cost!), strictly `< 4` ALL-CAPS words per line, and zero voice-breaking adjectives (`screaming`, `shrieking`, `raspy`, `hoarse`, `gravelly`, `high-pitched`, `squeaky`, `khàn`, `panicked`, `frantic`). Reference [veo31_vn_native_audio_prompting.md](./references/veo31_vn_native_audio_prompting.md).

## Script Logic, Motivation & Physical Causality Gate (Mandatory Pre-Audit)
Before finalizing any episode script or running Gate 1, verify all 5 causality rules on every scene:
1. **Explicit Selfish Motivation ("Được Lợi Gì?")**: Every prank, frame-up, or sabotage MUST give the instigator a clear, self-serving payoff (e.g., reclaiming a territory, escaping blame, gaining treats). Ban aimless filler like `"cãi nhau chơi"` or contradictory motives.
2. **Verified Family/Character Kinship & Pronouns**: Double-check every relationship label (`mẹ chồng – nàng dâu` vs `bà cháu`, `vợ – chồng`, etc.) against the exact pair of characters actually in conflict.
3. **Physical Sightline Plausibility**: Any accidental swap, mix-up, or mistaken-prop gag MUST explicitly establish why the character failed to notice (e.g., looking away mid-debate while lowering a tool, or dim lighting) — never make someone stare straight at dark sauce and mistake it for white porridge.
4. **Explicit Prop-Separation Clarity**: Whenever two visually similar food dishes or containers share a scene (e.g., baby porridge bowl vs. adult leftover sauce saucer), dialogue MUST name the separate dish/location cleanly — ban vague verbs like `"chấm ké"` that confuse audiences into thinking the food itself was contaminated.
5. **Logical Post-Backfire Excuse/Reaction**: When a scheme backfires or hits the wrong person, follow-up blame/excuses MUST trace directly back to who pushed/caused the mistake rather than inventing unrelated grudges.
