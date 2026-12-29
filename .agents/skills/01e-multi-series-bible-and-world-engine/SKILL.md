---
name: 01e-multi-series-bible-and-world-engine
description: Multi-Series Bible, Franchise Engine & Non-Apartment 3D Claymation World-Lock Skill distilled from GitHub jtydhr88/screenwriting-skills (sw-series-engine-bible, sw-sitcom-comedy, sw-character-conflict), badgids/Story-Film-Skills (story-bible-development), zenstory-ai/drama-skills, and AchLim/drama-writer. Enables repeatable 10-episode claymation comedy-mystery series across any Vietnamese setting (rural Tet courtyard, Hanoi street-food alley, primary-school classroom) with 100% Gate 0/1/1B parity.
---

# Multi-Series Bible & Non-Apartment Clay World Engine (`01e`)

## 1. Purpose & Open-Source Provenance
Core studio skills `01a`–`01d` govern single-episode mystery twists, seasonal themes, theatrical pacing, and anti-spoiler deduplication, while `dccc-*` skills lock urban Apartment 802. When bootstrapping **new claymation series** in non-apartment Vietnamese arenas (rural courtyard, street-food alley, school classroom), activate `01e` to guarantee every new series possesses a **sustainable 10+ episode franchise engine**, **zero plot repetition**, **metric non-apartment furniture-horizon scale cages**, and **100% deterministic studio harness compliance**.

Distilled from:
- **`jtydhr88/screenwriting-skills`** (`sw-series-engine-bible`, `sw-sitcom-comedy`, `sw-character-conflict`): Rabkin's Franchise & 100-Episode Engine Test, Oberg's 12-Component Series Bible & 4-Quadrant Information Matrix, Evan S. Smith's Premise-Driven 3-Layer Joke Machine, Nine Situational Predicaments, and Max-2 Toppers Rule.
- **`badgids/Story-Film-Skills`** (`story-bible-development`): Distributed durable state artifacts (`character_roster.json`, `apartment_unit_spec.json`, `clue_ledger.json`, `relationship_ledger.json`, `vn_slang_guardrails.json`, `master_series_bible.json`).
- **`zenstory-ai/drama-skills` & `AchLim/drama-writer`**: 0–2s Vertical Power-Imbalance Cold Opens, Midpoint Status-Flip Mini-Cliffhangers (Shot 12 for 75s Part 1/Part 2 Reels auto-splitting), and 0.5s Hard-Cut Cliffhangers (Shot 24).

---

## 2. Rabkin's Franchise Engine & 8-Character Conflict Web (`sw-series-engine-bible`)
Before writing Episode 1 of any new series, lock the **4 Franchise Pillars** inside `master_series_bible.json`:
1. **Unresolvable Core Friction (100-Episode Fuel):** Two opposing everyday Vietnamese value systems forced to share one tight arena (e.g., *City Snob Cat vs. Rural Courtyard Turf*, *Traditional 12-Hour Phở Craft vs. Gen-Z 4.0 Viral Snack Cart*, *Back-Row Kid Schemes vs. Class Monitor & Discipline Rules*). Never permanently dissolve this core tension before Episode 10.
2. **Tight Physical Pressure-Cooker Arena (`<= 4` Locked 3D Sets):** Characters cannot simply walk away from each other. Every set must have a visible physical boundary line (porch step, yellow curb paint, back-row desk aisle) that creates instant spatial comedy.
3. **8-Character Non-Redundant Conflict Web (`6–10` Roster, `<= 5` Active per Shot):**
   - Every character MUST have an opposing comic want against at least **2** other cast members.
   - Distinct geometric matte-clay silhouettes (pear, brick, peanut, gourd, triangle, tall matchstick, rice-ball, inverted triangle) + unique `default_dummy_hex` + distinct `immutable_vocal_anchor` (Hanoi Northern Vietnamese, zero voice-breaking tokens).
   - Non-speaking animal/mascot comic wildcards (e.g., `NGONG_SU_TU`, `MEO_PHAN`) must use `mouth_state: "closed_silent"` to dominate visual slapstick without consuming vocal slots.
4. **4-Quadrant Information Engine (Oberg):** Every episode alternates across `Mystery` (who swapped the heirloom?) -> `Dramatic Irony` (audience sees the clay prop hidden behind the speaker) -> `Suspense` (`>= 0.8s` tactical dead silence before impact) -> `Surprise` (`false_bottom_twist` flipped by `true_payoff_cliffhanger`).

---

## 3. Evan S. Smith's Premise-Driven Comedy & 10-Episode Predicament Rotation (`sw-sitcom-comedy`)
Humor MUST grow organically from `Situational Predicament -> Tactile Clay Set-Piece -> <=16-Syllable Hanoi Verbal Sparring` (`Kẻ Tung – Người Hứng`), never forced puns or western translationese.

### Mandatory 10-Episode Predicament Rotation (Zero Repeated Episode Skeletons)
Assign each episode in a 10-episode season a **distinct primary situational predicament**:
1. **Ep 01 — Rocks the Boat (Outsider/Boundary Clash):** Status-quo king meets an unstoppable territorial rival or boundary line.
2. **Ep 02 — Surefire Scheme (Backfire Plan):** Overconfident modern/shortcut hack collides with traditional craft or strict authority.
3. **Ep 03 — Big Lie / Forgery Escalation:** One tiny cover-up or fake credential spirals out of control under scrutiny.
4. **Ep 04 — Secret Midnight Experiment / Heist:** Stealth operation goes sideways via tactile sticky/fragile clay physics.
5. **Ep 05 — Trapped in a Space / High-Pressure Inspection:** Forced to keep a straight face during an official check or blackout.
6. **Ep 06 — Misunderstanding / Swap Chaos:** Identical containers/envelopes/jars get scrambled right before judging or gifting.
7. **Ep 07 — Time Bomb / Countdown Recovery:** Hard clock ticks down while suspects launch a comic counter-investigation.
8. **Ep 08 — Rock and a Hard Place (Counter-Trap):** Caught between enemy sabotage and exposing an embarrassing personal secret.
9. **Ep 09 — All-Out Chase / Live Broadcast Reversal:** Public livestream, megaphone, or village chase flips the villain's trap on live witnesses.
10. **Ep 10 — Season Finale Double-Reversal + Next-Season Stinger:** Overarching Chekhov heirloom resolves warmly, then a `0.5s` hard-cut stinger resets the status quo for Season 2!

### Max-2 Toppers Rule & Anti-Spoiler Economy (`01d`)
- **Topper Cap:** Escalate any gag at most **twice** (`Setup -> Escalation -> Topper`), then cut on a deadpan reaction.
- **Zero Spoiler Leakage (`Gate 1B`):** Within any `scene_id`, spoken turns separated by `1..5` shots MUST NOT share `>= 5` unique Vietnamese content words with `>= 0.35` overlap ratio. Earlier turns drop physical hints or misdirection; only the payoff turn reveals the twist.
- **Hanoi Dialect & Kinship Hygiene:** Every spoken line `<= 16` syllables (hard max `20`), `< 4` ALL-CAPS words, zero Southern particles (`ủa, má ơi, tía ơi, hông, nghen, bả, ổng, tui, coi kìa, cho mà coi`), zero `"bà cháu"` misuse, and idiomatic English `dialogue_en_sub` (`!= dialogue_vi`).

---

## 4. Non-Apartment 3D Matte-Clay Spatial & Scale-Horizon Lock
Every series MUST declare **4 canonical locked sets** in `assets/world_3d/apartment_unit_spec.json` and document **3-Tier Metric Furniture-Horizon Cages** in its dedicated `series/<slug>/.agents/skills/<prefix>-*-spatial-lore/SKILL.md`:
- **Tier 1 — Tiny Pets / Mascots (`27–38cm`):** Strictly capped below the set's lowest ground landmark (`35cm` porch step, `28cm` plastic stool, `36cm` student chair). Exceptions (like a `52cm` Guardian Goose) MUST have an explicit taller landmark (`52cm` bamboo tea table rim).
- **Tier 2 — Children / Mid-Furniture (`62–120cm`):** Anchored to `62cm` student desk / `65cm` soy jar / `75cm` phở pot rim.
- **Tier 3 — Adults (`152–178cm`):** Anchored below wall eaves, doorframes (`210cm`), cupboards (`135cm`), or hanging lamps (`185cm`).
- **24-Shot Dual-Cut Structure:**
  - `sc01` (`sh01–sh06`): `cold_open` (0–2s visual power-imbalance hook) + Chekhov Plant (`visual_plant_shot_id`).
  - `sc02` (`sh07–sh12`): `escalation` + Midpoint Mini-Cliffhanger at `sh12` (clean `75s` Part 1 / Part 2 Reels split boundary via `06b`).
  - `sc03` (`sh13–sh18`): `false_bottom_twist` + Chekhov Mid-Reminder (`mid_episode_reminder_shot_id`).
  - `sc04` (`sh19–sh24`): `>= 0.8s` `pre_impact_silence_sec` + `true_payoff_cliffhanger` (`double_twist_payoff_shot_id`) + `0.5s` hard-cut cliffhanger at `sh24`.
- **Camera Parity Defaults (`Gate 0` + `03c` + `03j`):**
  - `>= 29%` silent non-dialogue shots (`>= 7/24`), `>= 50%` `DYNAMIC_CAMERA_TYPES` (`>= 40%` floor), `max_consec_wide <= 2`, `non_wide_pct >= 50%` (`>= 35%` floor), `max_consec_flat_single <= 1`, and `<= 5` characters per shot (`<= 6` ceiling).

---

## 5. Mandatory Distributed Artifacts Checklist
When bootstrapping a new claymation series under `series/<slug>/`, verify all files exist and pass deterministic checks:
1. `series/<slug>/series.config.json` & `series/<slug>/AGENTS.md`
2. `series/<slug>/.agents/skills/<prefix>-*-comedy/SKILL.md` & `<prefix>-*-spatial-lore/SKILL.md`
3. `series/<slug>/assets/characters/character_roster.json` & `vn_slang_guardrails.json`
4. `series/<slug>/assets/world_3d/apartment_unit_spec.json` & `assets/props/hero_props.json`
5. `series/<slug>/.harness/clue_ledger.json`, `relationship_ledger.json`, `character_intro_ledger.json`, `lessons.md`, `lock.json`, `skills_sync_registry.json`
6. `series/<slug>/master_series_bible.json` & `KICH_BAN_10_TAP_DAY_DU.md`
7. `series/<slug>/episodes/ep01_.../compiled_storyboard.json` .. `ep10_.../compiled_storyboard.json` — **10/10 `GATE 1 PASSED (STORY_AUDIT_PASS)`** + **0 Gate 1B `[01d-SPOILER-REDUNDANCY]` violations**.
