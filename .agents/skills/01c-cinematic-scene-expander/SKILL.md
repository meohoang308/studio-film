---
name: 01c-cinematic-scene-expander
description: Universal theatrical beat-bridge skill (distilled from smixs/visual-skills, jtydhr88/screenwriting-skills, zenstory-ai/drama-skills, and badgids/Story-Film-Skills). Enforces >=25% non-dialogue cinema shots (Shadow-Omen Threshold Entrance, Spatial-Contrast + Eye-Trace Silent Scheming), 3 Physical Details per shot, 1.2s Pre-Impact Dead Silence, relationship_ledger tracking, and Dual-Cut targeting (<165s Shorts + >8m YouTube Feature).
---

# 01c — Cinematic Beat Expander & JSON Dramaturgy Bridge (Shared Core)

Acts as the **JSON Bridge** between prose film theory (`smixs/visual-skills`, `jtydhr88/screenwriting-skills`, `zenstory-ai/drama-skills`, `badgids/Story-Film-Skills`) and our deterministic **Three.js + Google Flow (`4s/6s/8s`) + Remotion** JSON schema — without bloating Antigravity context by installing 40 external prose skills.

## 1. Mandatory `>= 25%` Non-Dialogue Cinema Shots (`mouth_state: "closed_silent"`)
Never write 100% talking-head cuts. At least **25% of shots in every episode** MUST be non-dialogue visual storytelling beats (`cinematic_beat_type` != `"dialogue_sparring"`):

### Pattern A — `THRESHOLD_ENTRANCE` (Causal & Physics-Locked Arrival Sequence)
1. **`threshold_closed_door_alert` (Daytime Doorbell / Knock Reaction)**: When a guest rings/knocks from a corridor with overhead ceiling lights, keep the front wooden door **100% CLOSED** while the resident pet/character perks ears and turns toward the closed door (`sfx: "doorbell.wav"`). **NEVER** show a locked front door magically ajar with long horizontal shadows before a human walks up to open it! *(Reserve `threshold_shadow_omen` strictly for nighttime interior bedroom-door openings under `#0F1E36` `NIGHT_DOOR_CRACK` lighting.)*
2. **`threshold_human_open_ensemble` (Full-Group Welcome Frame)**: Show the human host physically opening the door to welcome guests while resident & newcomer pets react on the floor tier in the **same unified frame** (see `03b-physical-staging-ensemble-director`).

### Pattern B — `SILENT_SCHEMING` (2–4 Linked Shots Before Any Payback Action)
Ban jumping straight from humiliation to revenge. Insert a visual **Sequel** (`Emotion -> Scan -> Plan`):
1. **`silent_scheming_contrast` (Warm/Cool Spatial Contrast)**: Place the defeated character in a cold/uncomfortable foreground zone (rough doormat, under table, dark balcony) lying with paws/hands behind head or tapping tail rhythmically, while in the soft warm background the rival enjoys comfort.
2. **`silent_eye_trace` (Closed-Mouth Eye-Trace onto Target Prop)**: Tight `50mm` close-up (`closed-mouth micro-acting`); pupils scan past mundane props, lock onto the fateful Hero Prop (`#00FF66`), one brow arches, and a `2mm` corner smirk (`evil_grin`) forms silently.

## 2. Three Physical Details Audit (`three_physical_details` — `smixs/visual-skills`)
Ban empty adjectives (`cinematic`, `dramatic`, `sad`, `angry`). Every shot in `compiled_storyboard.json` MUST populate `three_physical_details` with 3 camera-recordable facts:
1. **`env_pressure`**: Physical light/air/surface condition (e.g., `sharp 3800K hallway light wedge across waxed oak planks`, `deep #0F1E36 midnight shadow`).
2. **`body_micro_action`**: Specific posture/stillness signature from `relationship_ledger.json` (e.g., `stubby orange tail thumping floor rhythmically`, `chin tucked 2cm`).
3. **`object_gaze_anchor`**: Exact spatial target locking the character's eye-line (`locked onto 30cm celadon vase rim on oak TV shelf`).

## 3. Scene Value Polarity (`+/-` — `jtydhr88`) & Relationship Ledger (`badgids`)
- Read `series/<slug>/.harness/relationship_ledger.json` before writing so each character's **`stillness_signature`** (how they behave when silent) and **episode-by-episode Rivalry/Alliance shift** remain continuous.
- Every scene must flip emotional/status polarity (`+ -> -` or `- -> +` recorded in `value_polarity_shift`).

## 4. `1.2s` Pre-Impact Dead Silence & Dual-Platform Runtime Strategy
- **Google Flow Bucket Reality**: Always generate Flow clips in valid `4s | 6s | 8s` buckets (never request invalid `2.2s` clips on Flow).
- **Pre-Impact Breath Hold (`pre_impact_silence_sec: 1.2`)**: On the shot right before a major catastrophe (vase shatter, gold reveal, toilet flush), set `audio_direction.pre_impact_silence_sec = 1.2` so Remotion drops music + ambience to **absolute dead silence for the final `1.2s`** right before the impact cut!
- **Dual-Format Output**:
  - **Part A / Part B Shorts Cut (`135s–165s`, `< 180s` YouTube Shorts ceiling)**: Trimmed tightly around speech & silent micro-beats for 9:16 vertical retention.
  - **Merged Cinema Cut (`> 8:00` YouTube Long-Form 16:9)**: Full breathing holds combining Part A + Part B for YouTube Mid-Roll monetization.
