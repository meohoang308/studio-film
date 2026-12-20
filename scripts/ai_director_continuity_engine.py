"""
AI-Director Causal Continuity Engine & Nano Banana 2x2/3x3 Master Storyboard Grid Compiler
(`scripts/ai_director_continuity_engine.py`).

Active by default for ALL series (`config/studio.config.json -> director_and_grid_defaults`).
Implements:
1. Storyboard Continuity Engine (`tuoxie0102/ai-director-skill` pattern):
   - Tracks `door_state` (`CLOSED -> OPEN -> CLOSED`) to prevent doorway shadow/ajar-door continuity bugs before a human opens the door.
   - Enforces Physical Action-Attempt -> Payoff Slapstick Chains (`vồ / nhảy / chộp` in dialogue requires an explicit physical lunge/leap/impact beat in the shot or immediate next shot).
   - Verifies Multi-Character Ensemble Staging (`>= 3–4` characters in arrival/meal scenes so humans + pets share unified frames).
2. Master Storyboard Grid Compiler (`ShinChven/nano-banana-skills` `2x2` / `3x3` Grid-to-Slice):
   - Groups episode shots into cohesive `2x2` (4-panel) or `3x3` (9-panel) single-canvas `Nano Banana Pro` Master Grids (`crop_9_16`, `2K`/`4K`), locking lighting, color saturation, furniture scale, and character proportions across every panel simultaneously!
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, load_studio_config

console = Console()

STUNT_TRIGGER_VI = re.compile(
    r"\b(vồ|nhảy bổ|lao vào|chộp|đập bẹp|phóng tới|cào tung|hẩy|rơi vỡ|xòe cánh)\b",
    re.IGNORECASE,
)
PHYSICAL_LUNGE_EN = re.compile(
    r"\b(leaps?|lunges?|pounces?|dives?|slams?|belly-flops?|mid-air|airborne|crashes?|shoves?|topples?|spreads?\s+wings?|buzzes?\s+straight|pins?|claws?)\b",
    re.IGNORECASE,
)

DYNAMIC_SHOT_TYPES = {
    "OTS_LOW",
    "HIGH_ANGLE_PERCH",
    "WORMS_EYE_LOW",
    "MACRO_INSERT",
    "TOP_DOWN_INSERT",
    "DOORWAY_BACKLIT",
    "TWO_TIER_ENSEMBLE",
    "REACTION_CUTAWAY",
}

TIGHT_CAM_TYPES = {
    "HIGH_ANGLE_PERCH",
    "MACRO_INSERT",
    "TOP_DOWN_INSERT",
    "WORMS_EYE_LOW",
}

EXIT_TRIGGER_RE = re.compile(
    r"\b(?:returned\s+off-screen|left\s+the\s+room|walked\s+out|went\s+to\s+sleep|exited\s+frame)\b",
    re.IGNORECASE,
)


def _infer_exits_from_action(raw_action: str) -> set[str]:
    exits: set[str] = set()
    if not EXIT_TRIGGER_RE.search(raw_action):
        return exits
    low = raw_action.lower()
    if any(k in low for k in ("mom", "mẹ vuông", "@mevuong")):
        exits.add("ME_VUONG")
    if any(k in low for k in ("dad", "bố còi", "@bocoi")):
        exits.add("BO_COI")
    if any(k in low for k in ("grandma", "bà tròn", "@batron")):
        exits.add("BA_TRON")
    if any(k in low for k in ("@muopcam", "orange cat")):
        exits.add("MUOP_CAM")
    if any(k in low for k in ("@cauvang", "yellow puppy")):
        exits.add("CAU_VANG")
    return exits


def _infer_addressees_from_dialogue(speaker_code: str, dlg: str, room_cast: set[str]) -> List[str]:
    low = (dlg or "").lower()
    expected: List[str] = []
    if speaker_code == "BO_COI":
        if any(k in low for k in ("em vào", "vợ ơi")) and "ME_VUONG" in room_cast:
            expected.append("ME_VUONG")
        if ("cục bột" in low or "bố chỉ" in low) and "CUC_BOT" in room_cast:
            expected.append("CUC_BOT")
    elif speaker_code == "ME_VUONG":
        if any(k in low for k in ("mẹ nhớ", "mẹ có")) and "BA_TRON" in room_cast:
            expected.append("BA_TRON")
    elif speaker_code == "BA_TRON":
        if any(k in low for k in ("hả con", "chỉ bảo")) and "ME_VUONG" in room_cast:
            expected.append("ME_VUONG")
    return expected


def audit_causal_world_state(sb: Dict[str, Any]) -> Tuple[List[str], List[Dict[str, Any]]]:
    """
    Runs pre-flight causal & physical continuity checks across shots 1..N and emits the World-State Ledger.
    Returns `(violations, world_state_ledger)`.
    """
    violations: List[str] = []
    ledger: List[Dict[str, Any]] = []
    shots = sb.get("shots", [])
    ep_id = str(sb.get("episode_id") or "")

    door_state = "CLOSED"
    has_four_char_ensemble = False
    room_states: Dict[Tuple[str, str], Dict[str, Any]] = {}
    five_char_count_by_block: Dict[Tuple[str, str], List[str]] = {}
    vase_broken = bool(re.match(r"^ep0[2-9]|^ep1\d", ep_id, re.I))
    enforce_03j_subgroup = bool(ep_id) and not ep_id.lower().startswith("ep01")

    for idx, shot in enumerate(shots):
        sid = shot["shot_id"]
        set_id = (shot.get("set_id") or shot.get("room_anchor_id", "")).upper()
        room_anchor = (shot.get("room_anchor_id") or set_id).upper()
        shot_type = (shot.get("camera_shot_type") or "STANDARD_WIDE").upper()
        is_tight = shot_type in TIGHT_CAM_TYPES or bool(shot.get("tight_framing_exempt"))
        raw_action = shot.get("raw_action_detail", "")
        low_act = raw_action.lower()
        chars = shot.get("characters_left_to_right", [])
        present_codes = [c["id"].replace("char_", "").upper() for c in chars]
        scene_key = str(shot.get("scene_id") or ("NIGHT" if "night" in (shot.get("room_zone") or "").lower() else "DAY"))

        if len(present_codes) >= 4:
            has_four_char_ensemble = True

        # Skill 03j: Allow up to <= 6 characters on full-occupancy wide shots; enforce tight zoom lock on sub-group shots (ep02a+)
        if enforce_03j_subgroup:
            if len(present_codes) > 6:
                violations.append(
                    f"[{sid}] [03j-SUBGROUP-CEILING] Shot stages {len(present_codes)} characters (> 6 hard ceiling) — split into direct-zoom Shot/Reverse-Shot!"
                )
            if bool(shot.get("subgroup_shot")):
                if len(present_codes) > 4:
                    violations.append(
                        f"[{sid}] [03j-SUBGROUP-ZOOM-LOCK] Sub-group zoomed shot stages {len(present_codes)} characters (> 4 max)!"
                    )
                if not bool(shot.get("tight_framing_exempt")):
                    violations.append(
                        f"[{sid}] [03j-SUBGROUP-ZOOM-LOCK] Sub-group shot {sid} must set tight_framing_exempt=true paired with direct camera zoom!"
                    )
                sg_cm = str(shot.get("subgroup_cam_mode") or "").upper()
                valid_sg_modes = {"", "AUTO", "HUMAN_WAIST_UP", "TABLETOP_WAIST_UP", "PET_FLOOR_CLOSEUP", "PET_TABLE_EDGE_PUSH", "MACRO_FLOOR_SHARDS", "MACRO_TABLETOP_SCREW", "SPA_GROOMING_TABLE", "SPA_TUB_CLOSEUP"}
                if sg_cm not in valid_sg_modes:
                    violations.append(
                        f"[{sid}] [03j-SUBGROUP-ZOOM-LOCK] Invalid subgroup_cam_mode='{sg_cm}' on {sid}!"
                    )

        # 0. Skill 02b Persistent Room Occupancy, Addressee Presence, Left-Right Anti-Swap & Prop-State Continuity
        if not is_tight:
            rkey = (scene_key, room_anchor)
            rstate = room_states.setdefault(rkey, {"active": set(), "lr_pairs": {}})
            explicit_exits = {str(x).replace("char_", "").upper() for x in (shot.get("room_exits") or [])}
            inferred_exits = _infer_exits_from_action(raw_action)
            exits = explicit_exits | inferred_exits
            explicit_enters = {str(x).replace("char_", "").upper() for x in (shot.get("room_enters") or [])}

            rstate["active"] -= exits
            prior_active = set(rstate["active"])
            missing_chars = sorted(c for c in prior_active if c not in present_codes and c not in explicit_enters)
            if missing_chars:
                violations.append(
                    f"[{sid}] [02b-OCCUPANCY-DROP] Character(s) {missing_chars} were active in {rkey} in prior shot(s) "
                    f"with no exit beat, but vanished from wide shot {sid}!"
                )

            rstate["active"].update(present_codes)
            rstate["active"].update(explicit_enters)

            for ch in chars:
                if ch.get("mouth_state") == "speaking":
                    sp_code = ch["id"].replace("char_", "").upper()
                    expected_addrs = _infer_addressees_from_dialogue(sp_code, ch.get("dialogue_vi", ""), rstate["active"])
                    for addr in expected_addrs:
                        if addr not in present_codes:
                            violations.append(
                                f"[{sid}] [02b-ADDRESSEE-MISSING] {sp_code} directly addresses {addr} in wide shot {sid}, "
                                f"but {addr} is missing from frame!"
                            )

            # Skill 03h: 180-Degree Conversation Axis Lock across ALL cast pairs (humans & pets)
            ordered_cast = list(present_codes)
            explicit_cross = bool(
                re.search(
                    r"\b(crosses|walks?\s+past|switches\s+sides|swaps\s+sides|runs?\s+around|leaps?\s+across|drags?|chases?)\b",
                    low_act,
                )
            )
            for i in range(len(ordered_cast)):
                for j in range(i + 1, len(ordered_cast)):
                    a, b = ordered_cast[i], ordered_cast[j]
                    pair_key = (min(a, b), max(a, b))
                    order_sign = 1 if a == pair_key[0] else -1
                    prev_sign = rstate["lr_pairs"].get(pair_key)
                    if prev_sign is not None and prev_sign != order_sign and not explicit_cross:
                        tag = "[02b-TELEPORT-SWAP]" if (a in ("BA_TRON", "ME_VUONG", "BO_COI", "GA_NHON") and b in ("BA_TRON", "ME_VUONG", "BO_COI", "GA_NHON")) else "[03h-180-AXIS-VIOLATION]"
                        violations.append(
                            f"[{sid}] {tag} {pair_key[0]} and {pair_key[1]} swapped Left<->Right 180-degree axis positions "
                            f"vs earlier shot in {room_anchor} without explicit crossing movement!"
                        )
                    rstate["lr_pairs"][pair_key] = order_sign
        else:
            rkey = (scene_key, room_anchor)
            rstate = room_states.get(rkey)
            if rstate is not None:
                explicit_exits = {str(x).replace("char_", "").upper() for x in (shot.get("room_exits") or [])}
                explicit_enters = {str(x).replace("char_", "").upper() for x in (shot.get("room_enters") or [])}
                rstate["active"] -= explicit_exits
                rstate["active"].update(explicit_enters)
                # Skill 03j: Preserve 180-degree Left-to-Right axis even on Shot/Reverse-Shot sub-group cuts!
                if bool(shot.get("subgroup_shot")) and len(present_codes) >= 2:
                    explicit_cross_sg = bool(
                        re.search(
                            r"\b(crosses|walks?\s+past|switches\s+sides|swaps\s+sides|runs?\s+around|leaps?\s+across|drags?|chases?)\b",
                            low_act,
                        )
                    )
                    for i in range(len(present_codes)):
                        for j in range(i + 1, len(present_codes)):
                            a, b = present_codes[i], present_codes[j]
                            pair_key = (min(a, b), max(a, b))
                            order_sign = 1 if a == pair_key[0] else -1
                            prev_sign = rstate["lr_pairs"].get(pair_key)
                            if prev_sign is not None and prev_sign != order_sign and not explicit_cross_sg:
                                violations.append(
                                    f"[{sid}] [03h-180-AXIS-VIOLATION] Sub-group shot inverted {pair_key[0]} <-> {pair_key[1]} "
                                    f"Left/Right order vs establishing wide in {room_anchor}!"
                                )

        has_vase_prop = any("binh_gom" in str(p).lower() for p in (shot.get("active_prop_ids") or []))
        if not has_vase_prop and any(k in low_act for k in ("shattered", "vỡ tan", "broken ceramic", "broken green vase")):
            vase_broken = True
        if vase_broken and room_anchor == "SET_LIVING" and not has_vase_prop:
            nb_p = ((shot.get("prompts") or {}).get("nano_banana_start_prompt") or "")
            prop_blob = f"{raw_action} {nb_p}".lower()
            pos_vase_m = re.search(
                r"\b(?:with|beside)\s+(?:the\s+|a\s+)?(?:compact\s+[^.;,]*?)?celadon\s+(?:ceramic\s+)?(?:jar-)?vase\b",
                prop_blob,
            )
            if pos_vase_m and not any(
                neg in prop_blob[max(0, pos_vase_m.start() - 30) : pos_vase_m.end() + 30]
                for neg in ("no vase", "zero celadon", "no celadon", "empty", "shattered", "broken", "shards")
            ):
                violations.append(
                    f"[{sid}] [02b-PROP-STATE-REGRESS] Celadon vase already shattered earlier, "
                    f"but {sid} still describes an intact celadon vase ('{pos_vase_m.group(0)}')!"
                )

        # 1. Doorway Causal State Machine (`SET_FOYER*`) + Anti-Mute-Doorway Greeting Law
        if "FOYER" in set_id.upper():
            prev_door = door_state
            human_opens = any(c in present_codes for c in ("ME_VUONG", "BO_COI", "BA_TRON")) and any(
                k in low_act for k in ("opens the", "open solid", "open warm-oak", "welcoming", "threshold")
            )
            explicitly_closed = any(
                k in low_act for k in ("closed solid", "100% closed", "solidly closed", "door closed")
            )
            if explicitly_closed:
                door_state = "CLOSED"
            elif human_opens:
                door_state = "OPEN"

            # Block mute doorway pantomime (>3.5s open-door human welcome with zero spoken greeting!)
            human_count = sum(1 for c in present_codes if c in ("ME_VUONG", "BO_COI", "BA_TRON", "GA_NHON"))
            has_speaker = any(c.get("mouth_state") == "speaking" for c in chars)
            if prev_door == "CLOSED" and door_state == "OPEN" and human_count >= 2 and not has_speaker and float(shot.get("duration_sec", 6)) > 3.5:
                violations.append(
                    f"[{sid}] Mute Doorway Pantomime Violation: Door opens with {human_count} humans standing silent for {shot.get('duration_sec')}s! "
                    f"Host/guest MUST speak immediately upon opening the door."
                )

            # Block magical ajar door or long corridor shadows while door is CLOSED and no human opened it!
            if door_state == "CLOSED" and not human_opens:
                if any(
                    bad in low_act
                    for bad in ("creaks open", "cracks open", "ajar", "silhouette shadow", "newcomer shadows", "light wedge")
                ):
                    violations.append(
                        f"[{sid}] Causal Doorway Violation: Door is still CLOSED (no human has opened it yet), "
                        f"but shot depicts an open door crack or corridor floor shadow!"
                    )

        # 1b. Ban Solo Pet Walk-Toward-Camera Scale Inflation (check active Tier 1/2 foreground chars)
        fg_codes = [c["id"].replace("char_", "").upper() for c in chars if int(c.get("ensemble_tier", 1)) != 3]
        if len(fg_codes) == 1 and fg_codes[0] in ("MUOP_CAM", "CAU_VANG", "XAM_DAI_CA"):
            if re.search(r"\b(walks?\s+(?:forward|into|toward)|approaches?\s+camera|steps?\s+closer)\b", low_act):
                violations.append(
                    f"[{sid}] Solo Pet Walk-Inflation Violation: Solo pet shot contains forward-walk motion ('{raw_action[:70]}...') "
                    f"which causes Veo size inflation & backpack hallucinations! Keep solo pet stationary beside a fixed furniture ruler or stage a 2-pet frame."
                )

        # 1c. Storyboard Cinematography Gatekeeper (`03c` + `03h`):
        # Enforce max_consecutive_single_shots <= 2 (strictly ban 3+ flat solo talking-head shots in a row!)
        if idx >= 2:
            win3 = shots[idx - 2 : idx + 1]
            all_flat_single = all(
                len(w.get("characters_left_to_right", [])) == 1
                and (w.get("camera_shot_type") or "STANDARD_WIDE") == "STANDARD_WIDE"
                and any(ch.get("mouth_state") == "speaking" for ch in w.get("characters_left_to_right", []))
                for w in win3
            )
            if all_flat_single:
                violations.append(
                    f"[{sid}] Cinematography Gatekeeper Violation (`max_consecutive_single_shots > 2`): "
                    f"3 consecutive flat single-character talking shots ({[w['shot_id'] for w in win3]})! "
                    f"Convert one shot to OTS_LOW, HIGH_ANGLE_PERCH, WORMS_EYE_LOW, MACRO_INSERT, or TWO_TIER_ENSEMBLE."
                )

        # Skill 03h Law 3: 30-Degree Rule & Anti-Flat-Jump-Cut Run (>= 4 consecutive spoken wide turns in same room)
        if idx >= 3:
            win4 = shots[idx - 3 : idx + 1]
            same_static_wide_run = all(
                (w.get("room_anchor_id") or w.get("set_id") or "").upper() == room_anchor
                and ((w.get("camera_shot_type") or "STANDARD_WIDE").upper() in ("STANDARD_WIDE", "TWO_TIER_ENSEMBLE"))
                and any(ch.get("mouth_state") == "speaking" for ch in w.get("characters_left_to_right", []))
                for w in win4
            )
            if same_static_wide_run:
                violations.append(
                    f"[{sid}] [03h-FLAT-JUMPCUT-RUN] 4 consecutive spoken turns ({[w['shot_id'] for w in win4]}) "
                    f"share static wide framing in {room_anchor} with zero 30-degree camera shift! "
                    f"Switch alternating turns to OTS_LOW (complementary 3/4 diagonal angle), WORMS_EYE_LOW, HIGH_ANGLE_PERCH, or REACTION_CUTAWAY."
                )

        # 2. Physical Stunt -> Action-Payoff Continuity Check ("Say It -> Do It!")
        for ch in chars:
            dlg = ch.get("dialogue_vi") or ""
            if STUNT_TRIGGER_VI.search(dlg):
                next_act = shots[idx + 1].get("raw_action_detail", "") if idx + 1 < len(shots) else ""
                next2_act = shots[idx + 2].get("raw_action_detail", "") if idx + 2 < len(shots) else ""
                combined_window = f"{raw_action} {next_act} {next2_act}"
                if not PHYSICAL_LUNGE_EN.search(combined_window):
                    violations.append(
                        f"[{sid}] Static Stunt Violation: Dialogue announces physical stunt ('{dlg}'), "
                        f"but neither {sid} nor the next shot depicts a physical lunge/pounce/leap!"
                    )

        ledger.append(
            {
                "shot_index": idx + 1,
                "shot_id": sid,
                "set_id": set_id,
                "door_state": door_state,
                "characters_in_frame": present_codes,
                "ensemble_size": len(present_codes),
                "grid_group_id": shot.get("grid_group_id"),
            }
        )

    # 3. Encourage >= 4-character ensemble presence when >= 4 characters appear in the episode
    unique_ep_chars = {
        c["id"].replace("char_", "").upper()
        for s in shots
        for c in s.get("characters_left_to_right", [])
    }
    if len(unique_ep_chars) >= 4 and not has_four_char_ensemble:
        violations.append(
            f"[EPISODE_ENSEMBLE] Episode has {len(unique_ep_chars)} characters ({sorted(unique_ep_chars)}), "
            f"but 0 unified 4-character ensemble frames! Stage at least one 2-tier family+pet ensemble frame."
        )

    # 4. Enforce `min_dynamic_shots_ratio >= 0.40` (OTS, High/Low Angle, Macro/TopDown Insert, Backlit, or Multi-Char Staging)
    dyn_count = sum(
        1
        for s in shots
        if (s.get("camera_shot_type") in DYNAMIC_SHOT_TYPES) or (len(s.get("characters_left_to_right", [])) >= 2)
    )
    dyn_ratio = dyn_count / max(1, len(shots))
    if len(shots) >= 8 and dyn_ratio < 0.40:
        violations.append(
            f"[CINEMATOGRAPHY_VARIETY] Only {dyn_count}/{len(shots)} ({dyn_ratio:.0%}) dynamic/multi-char/macro shots "
            f"(minimum 40% required by `03c-visual-comedy-cinematography`)."
        )

    # 4b. Episode-1A True Non-Wide Camera-Angle Variety Gate (excludes wide TWO_TIER_ENSEMBLE / STANDARD_WIDE)
    true_non_wide_types = DYNAMIC_SHOT_TYPES - {"TWO_TIER_ENSEMBLE"}
    non_wide_count = sum(1 for s in shots if (s.get("camera_shot_type") or "").upper() in true_non_wide_types)
    non_wide_ratio = non_wide_count / max(1, len(shots))
    if len(shots) >= 12 and non_wide_ratio < 0.35:
        violations.append(
            f"[03c-TRUE-ANGLE-VARIETY] Only {non_wide_count}/{len(shots)} ({non_wide_ratio:.0%}) true non-wide specialty camera angles "
            f"(OTS_LOW / WORMS_EYE_LOW / HIGH_ANGLE_PERCH / REACTION_CUTAWAY / MACRO_INSERT / TOP_DOWN_INSERT / DOORWAY_BACKLIT; minimum 35% required)."
        )

    return violations, ledger


SHORT_CAST_DEFS = {
    "MUOP_CAM": "Orange Cat = compact bipedal inverted-pear-shaped orange striped clay tabby cat standing upright on two short stubby hind legs, small round head 3x narrower than wide round belly, flat horizontal airplane-wing ears, solid matte-black clay bead eyes (zero white sclera), no white muzzle, wearing matte lime-green baby bib (strictly below wooden stool top)",
    "XAM_DAI_CA": "Grey Cat = compact rectangular cube-bodied blue-grey matte plasticine clay cat with tiny round black sunglasses resting flat on his boxy forehead above eyebrows",
    "CAU_VANG": "Yellow Puppy = compact bipedal golden-yellow rural clay puppy standing upright on two short hind legs (NEVER four legs, ZERO leash), rectangular boxy head, single white lower snaggletooth, floppy left ear & upright right ear, red knitted wool vest & beige neck pouch (strictly below wooden stool top)",
    "BA_TRON": "Grandma = compact plump rounded Vietnamese grandmother (~24% panel height, head well below doorway/fridge top), hand-sculpted chalky matte plasticine and modeling-wax puppet with subtle visible fingerprints and uneven clay facets (zero specular highlights, zero smooth CGI sheen), beauty mole near right lip, black velvet hair coil, lavender buttoned shirt & brown crossbody bag",
    "ME_VUONG": "Young Mom = compact slender A-line young mom (~25% panel height, head well below doorway/fridge top), hand-sculpted chalky matte plasticine and modeling-wax puppet with subtle visible fingerprints and uneven clay facets (zero specular highlights, zero smooth CGI sheen), spherical matte-black top hair bun with pink comb, pastel-pink apron",
    "BO_COI": "Dad = slender C-curved matte plasticine clay dad (~26% panel height, head below fridge top) with small oval head, round black glasses, matte sky-blue T-shirt",
    "CUC_BOT": "Toddler = tiny round-headed matte plasticine clay toddler in yellow duckling onesie",
    "GA_NHON": "Neighbor = inverted-triangle matte plasticine clay neighbor in purple pajamas",
}


def _resolve_shot_prop_chips(shot: Dict[str, Any]) -> List[str]:
    """Mirror `export_flow_dom_macros.py` hero-prop chip mapping so Grid jobs never miss canonical prop refs."""
    prop_chips: List[str] = []
    raw_act_low = (shot.get("raw_action_detail") or "").lower()
    for pid in shot.get("active_prop_ids", []):
        if pid == "prop_dep_to_ong_hong":
            prop_chips.append("REF_PROP_DEP_TO_ONG_HONG")
        elif pid == "prop_binh_gom_quy_den_15cu":
            prop_chips.append("REF_BINH_GOM_THAP")
        elif any(kw in raw_act_low for kw in ("bracelet", "jewelry", "banknotes", "duck ring", "vàng", "vòng vịt")):
            prop_chips.append("REF_HERO_PROPS")
    if "banknotes" in raw_act_low and "REF_HERO_PROPS" not in prop_chips:
        prop_chips.append("REF_HERO_PROPS")
    return list(dict.fromkeys(prop_chips))


def _resolve_lighting_zone(shot: Dict[str, Any]) -> str:
    """Classify shot lighting zone so daytime interior, cool hallway/outdoor, and night/moonlight never bleed in a Grid."""
    room = str(shot.get("room_anchor_id") or "SET_UNKNOWN").upper()
    blob = " ".join(
        [
            str(shot.get("lighting_mood") or ""),
            str(shot.get("time_of_day") or ""),
            str(shot.get("raw_action_detail") or ""),
        ]
    ).lower()
    if any(k in blob for k in ("moonlight", "midnight", "nighttime", "dark room", "dim night", "gobo shadow")):
        tod = "NIGHT"
    else:
        tod = "DAY"
    return f"{room}::{tod}"


def _collect_grid_chips(
    grid_shots: List[Dict[str, Any]],
    series_dir: Optional[Path] = None,
) -> Tuple[List[str], List[str]]:
    """Collect deduplicated room + character + hero-prop chips for a candidate grid, preserving order."""
    chips: List[str] = []
    cast_codes: List[str] = []
    for s in grid_shots:
        set_chip = f"REF_{s['room_anchor_id'].upper()}"
        if (
            set_chip == "REF_SET_LIVING"
            and series_dir is not None
            and (series_dir / "flow_upload_refs" / "REF_SET_LIVING_V2.png").exists()
        ):
            set_chip = "REF_SET_LIVING_V2"
        if set_chip not in chips:
            chips.append(set_chip)
    for s in grid_shots:
        for c in s["characters_left_to_right"]:
            code = c["id"].replace("char_", "").upper()
            if code not in cast_codes:
                cast_codes.append(code)
            c_chip = f"REF_{code}"
            if c_chip not in chips:
                chips.append(c_chip)
    for s in grid_shots:
        for p_chip in _resolve_shot_prop_chips(s):
            if p_chip not in chips:
                chips.append(p_chip)
    return chips, cast_codes


def build_grid_prompt(
    grid_id: str,
    layout: str,
    grid_shots: List[Dict[str, Any]],
    series_dir: Optional[Path] = None,
    max_prompt_chars: int = 3600,
) -> Tuple[str, List[str]]:
    """
    Builds a concise, high-adherence single-canvas Nano Banana Pro `2x2` (4-panel) or `3x3` (9-panel)
    Master Storyboard Grid prompt (~1,800-2,400 chars): defines Cast & Set Lock ONCE at top, then crisp per-panel staging!
    """
    from scripts.compile_and_audit_prompts import strip_cm_and_metaphors_for_visual

    rows, cols = (2, 2) if layout == "2x2" else (3, 3)
    n_panels = rows * cols
    assert len(grid_shots) == n_panels, f"Grid {grid_id} ({layout}) requires {n_panels} shots, got {len(grid_shots)}"

    pos_names_2x2 = [
        "PANEL 1 (TOP-LEFT)",
        "PANEL 2 (TOP-RIGHT)",
        "PANEL 3 (BOTTOM-LEFT)",
        "PANEL 4 (BOTTOM-RIGHT)",
    ]
    pos_names_3x3 = [
        "PANEL 1 (ROW 1 LEFT)", "PANEL 2 (ROW 1 CENTER)", "PANEL 3 (ROW 1 RIGHT)",
        "PANEL 4 (ROW 2 LEFT)", "PANEL 5 (ROW 2 CENTER)", "PANEL 6 (ROW 2 RIGHT)",
        "PANEL 7 (ROW 3 LEFT)", "PANEL 8 (ROW 3 CENTER)", "PANEL 9 (ROW 3 RIGHT)",
    ]
    pos_names = pos_names_2x2 if layout == "2x2" else pos_names_3x3

    raw_chips, cast_codes = _collect_grid_chips(grid_shots, series_dir=series_dir)
    chips = raw_chips[:6]

    short_handle_map = {
        "@MuopCam": "the bipedal pear-shaped Orange Cat (in green bib, on two short hind legs)",
        "@XamDaiCa": "the boxy Grey Cat (with sunglasses on forehead)",
        "@CauVang": "the bipedal Yellow Puppy (in red wool vest, on two short hind legs, zero leash)",
        "@BaTron": "the compact plump clay Grandma (in lavender shirt)",
        "@MeVuong": "the compact A-line clay Young Mom (in pastel-pink apron)",
        "@BoCoi": "the slender clay Dad",
        "@CucBot": "the clay Toddler",
        "@GaNhon": "the clay Neighbor",
    }

    cast_block = "; ".join(SHORT_CAST_DEFS[c] for c in cast_codes if c in SHORT_CAST_DEFS)
    panel_clauses: List[str] = []
    for p_idx, s in enumerate(grid_shots):
        p_label = pos_names[p_idx]
        act = s.get("raw_action_detail", "")
        for h_k, h_v in short_handle_map.items():
            act = re.sub(rf"{re.escape(h_k)}\b", h_v, act)
        act = strip_cm_and_metaphors_for_visual(act)
        act = re.sub(r"'500K'|\"500K\"", "blue paper", act)
        panel_clauses.append(f"[{p_label}]: {act}")

    all_spa_grid = bool(grid_shots) and all(str(s.get("set_id") or "").upper() == "SET_SPA" for s in grid_shots)
    grid_floor_desc = (
        "clean matte cream square ceramic spa floor tiles (ZERO wooden floor planks)"
        if all_spa_grid
        else "continuous warm honey-oak floor planks"
    )
    header = (
        f"9:16 vertical {layout} Master Storyboard Contact Sheet split into {n_panels} equal-sized vertical 9:16 panels "
        f"({rows} rows x {cols} columns, full-bleed to outer canvas edges) separated ONLY by straight solid black 8px grid lines "
        f"along the exact 50% horizontal and 50% vertical centerlines (STRICTLY ZERO panel numbers, ZERO letters, ZERO text, ZERO speech bubbles, ZERO white outer border!). "
        f"UNIFIED 3D MATTE-CLAY & LIGHTING LOCK ACROSS ALL {n_panels} PANELS: Hand-sculpted 3D stop-motion matte plasticine and wax-clay miniature finish "
        f"(hand-sculpted chalky matte plasticine clay with subtle visible thumbprints and uneven sculpted facets, zero specular highlights, zero smooth CGI sheen, zero plush fur), "
        f"rich warm 3800K/5600K apartment lighting, vibrant consistent saturation, {grid_floor_desc}, ZERO realistic human skin, ZERO real animal fur, relaxed closed mouths. "
        f"CAST SCALE LOCK: {cast_block}. "
    )
    full_prompt = header + " ".join(panel_clauses)
    # Keep prompt within Nano Banana Pro high-adherence length budget by condensing verbose panel text if needed
    if max_prompt_chars > 0 and len(full_prompt) > max_prompt_chars:
        budget_per_panel = max(240, (max_prompt_chars - len(header) - 40) // n_panels)
        trimmed_clauses: List[str] = []
        for clause in panel_clauses:
            if len(clause) > budget_per_panel:
                cut = clause[: budget_per_panel - 1]
                # Break cleanly at sentence/clause boundary when possible
                last_sep = max(cut.rfind("."), cut.rfind(";"), cut.rfind(","))
                if last_sep > int(budget_per_panel * 0.65):
                    cut = cut[: last_sep + 1]
                trimmed_clauses.append(cut.strip())
            else:
                trimmed_clauses.append(clause)
        full_prompt = header + " ".join(trimmed_clauses)
    return full_prompt, chips


def _pack_chunks_within_chip_limit(
    candidate_shots: List[Dict[str, Any]],
    chunk_size: int,
    max_chips: int,
    max_unique_chars: int = 3,
    series_dir: Optional[Path] = None,
) -> Tuple[List[List[Dict[str, Any]]], List[Dict[str, Any]]]:
    """
    Greedily packs `candidate_shots` into `chunk_size`-shot chunks whose combined unique
    `REF_*` chips never exceed `max_chips` (6) and distinct cast count never exceeds
    `max_unique_chars` (3), preserving chronological shot order with zero dropped shots.
    """
    packed: List[List[Dict[str, Any]]] = []
    pool = list(candidate_shots)
    leftover: List[Dict[str, Any]] = []

    while len(pool) >= chunk_size:
        seed = pool.pop(0)
        seed_chips, seed_cast = _collect_grid_chips([seed], series_dir=series_dir)
        if len(seed_chips) > max_chips or (max_unique_chars > 0 and len(seed_cast) > max_unique_chars):
            leftover.append(seed)
            continue
        chunk = [seed]
        deferred: List[Dict[str, Any]] = []
        while len(chunk) < chunk_size and pool:
            cand = pool.pop(0)
            chips_if_added, cast_if_added = _collect_grid_chips(chunk + [cand], series_dir=series_dir)
            if len(chips_if_added) <= max_chips and (max_unique_chars <= 0 or len(cast_if_added) <= max_unique_chars):
                chunk.append(cand)
            else:
                deferred.append(cand)
        if len(chunk) == chunk_size:
            packed.append(chunk)
            pool = deferred + pool
        else:
            # Seed could not complete a valid chunk within chip/cast ceilings; defer ONLY seed and retry remaining pool
            leftover.append(seed)
            pool = chunk[1:] + deferred + pool

    leftover.extend(pool)
    return packed, leftover


def plan_hybrid_2x2_grids(
    sb: Dict[str, Any],
    cfg: Dict[str, Any],
    series_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Smart Hybrid 2K `2x2` Master Grid Planner:
      - Keeps `REMOTION_MOTION_STILL_0CREDIT` shots solo `2K` (crisp static zoom texture).
      - Keeps dense `>= 4`-character ensemble shots solo `2K` (protects small faces & 1:3 pet silhouettes).
      - Keeps hero-prop `MACRO_INSERT` / `TOP_DOWN_INSERT` shots solo `2K` (protects tiny prop/text details).
      - Keeps final cliffhanger payoff / climax impact / thumbnail hero shots solo `2K`.
      - Keeps explicit `anchor_chips` / `anchor_keyframe_shot_id` / `solo_image_only` shots solo.
      - Excludes `REUSE_CACHED_VIDEO_0CREDIT` shots (`0` image calls).
      - Strictly forbids cross-room & cross-lighting-zone mixing (`forbid_cross_room_grid=True`).
      - Packs remaining eligible shots per `(room_anchor_id, day/night)` into `2x2` grids strictly within
        `<= 6` chips (including `REF_PROP_*`) and `<= 3` unique characters, routing remainders cleanly to solo `2K`.
    """
    from scripts.export_flow_dom_macros import classify_video_tier

    dir_cfg = cfg.get("director_and_grid_defaults", {})
    rules = dir_cfg.get("hybrid_grid_rules", {})
    opt_cfg = cfg.get("omni_credit_optimizer", {})

    keep_solo_stills = bool(rules.get("keep_solo_motion_stills", True))
    dense_min_chars = int(rules.get("keep_solo_dense_ensemble_min_chars", 4))
    keep_solo_anchors = bool(rules.get("keep_solo_anchor_edit_shots", True))
    keep_solo_cached = bool(rules.get("keep_solo_cached_reuse", True))
    keep_solo_prop_macros = bool(rules.get("keep_solo_hero_prop_macros", True))
    keep_solo_climax_thumb = bool(rules.get("keep_solo_climax_and_thumbnail", True))
    prefer_same_room = bool(rules.get("prefer_same_room_grouping", True))
    forbid_cross_room = bool(rules.get("forbid_cross_room_grid", True))
    max_chips = int(rules.get("max_chips_per_grid", 6))
    max_unique_chars = int(rules.get("max_unique_chars_per_grid", 3))
    max_prompt_chars = int(rules.get("max_grid_prompt_chars", 3600))
    grid_res = str(dir_cfg.get("grid_download_resolution") or "2K").upper()

    shots = sb.get("shots", [])
    explicit_groups: Dict[str, List[Dict[str, Any]]] = {}
    for s in shots:
        gid = s.get("grid_group_id")
        if gid:
            explicit_groups.setdefault(gid, []).append(s)

    grids: List[Dict[str, Any]] = []
    solo_shot_ids: List[str] = []
    solo_reasons: Dict[str, str] = {}
    cached_reuse_shot_ids: List[str] = []

    if explicit_groups:
        grouped_ids: set[str] = set()
        for gid, g_shots in explicit_groups.items():
            layout = "3x3" if len(g_shots) == 9 else "2x2"
            if len(g_shots) in (4, 9):
                prompt, chips = build_grid_prompt(
                    gid, layout, g_shots, series_dir=series_dir, max_prompt_chars=max_prompt_chars
                )
                grids.append(
                    {
                        "grid_id": gid,
                        "layout": layout,
                        "resolution": "4K" if layout == "3x3" else grid_res,
                        "aspect_ratio": "9:16",
                        "room_anchors": sorted({x["room_anchor_id"] for x in g_shots}),
                        "lighting_zones": sorted({_resolve_lighting_zone(x) for x in g_shots}),
                        "shot_ids": [x["shot_id"] for x in g_shots],
                        "chips": chips,
                        "prompt_chars": len(prompt),
                        "prompt": prompt,
                    }
                )
                grouped_ids.update(x["shot_id"] for x in g_shots)
        for s in shots:
            sid = s["shot_id"]
            if sid not in grouped_ids:
                solo_shot_ids.append(sid)
                solo_reasons[sid] = "ungrouped_explicit_solo"
    else:
        eligible: List[Dict[str, Any]] = []
        last_idx = len(shots) - 1
        for idx, s in enumerate(shots):
            sid = s["shot_id"]
            speaker = next((c for c in s.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"), None)
            tier, _, _, _ = classify_video_tier(s, speaker, opt_cfg)
            n_chars = len(s.get("characters_left_to_right", []))
            shot_type = (s.get("camera_shot_type") or "").upper()
            beat_type = (s.get("cinematic_beat_type") or "").lower()
            nav_phase = (s.get("narrative_phase") or "").lower()
            has_hero_prop = bool(s.get("active_prop_ids")) or bool(_resolve_shot_prop_chips(s))

            if keep_solo_cached and tier == "REUSE_CACHED_VIDEO_0CREDIT":
                cached_reuse_shot_ids.append(sid)
                continue
            if keep_solo_stills and tier == "REMOTION_MOTION_STILL_0CREDIT":
                solo_shot_ids.append(sid)
                solo_reasons[sid] = "motion_still_0credit"
                continue
            if dense_min_chars > 0 and n_chars >= dense_min_chars:
                solo_shot_ids.append(sid)
                solo_reasons[sid] = f"dense_ensemble_{n_chars}chars"
                continue
            if keep_solo_anchors and (s.get("anchor_chips") or s.get("anchor_keyframe_shot_id") or s.get("solo_image_only")):
                solo_shot_ids.append(sid)
                solo_reasons[sid] = "anchor_or_explicit_solo"
                continue
            if keep_solo_prop_macros and shot_type in ("MACRO_INSERT", "TOP_DOWN_INSERT") and has_hero_prop:
                solo_shot_ids.append(sid)
                solo_reasons[sid] = "hero_prop_macro_insert"
                continue
            if keep_solo_climax_thumb and (
                s.get("is_thumbnail_candidate")
                or s.get("is_hero_climax_shot")
                or idx == last_idx
                or (nav_phase == "true_payoff_cliffhanger" and beat_type in ("impact_payoff", "cliffhanger_payoff"))
            ):
                solo_shot_ids.append(sid)
                solo_reasons[sid] = "climax_payoff_or_thumbnail"
                continue
            eligible.append(s)

        chunks: List[List[Dict[str, Any]]] = []
        cross_room_leftover: List[Dict[str, Any]] = []
        shot_pos = {s["shot_id"]: i for i, s in enumerate(shots)}

        if prefer_same_room or forbid_cross_room:
            zone_order: List[str] = []
            by_zone: Dict[str, List[Dict[str, Any]]] = {}
            for s in eligible:
                zkey = _resolve_lighting_zone(s)
                if zkey not in by_zone:
                    zone_order.append(zkey)
                    by_zone[zkey] = []
                by_zone[zkey].append(s)
            for zkey in zone_order:
                r_chunks, r_left = _pack_chunks_within_chip_limit(
                    by_zone[zkey], 4, max_chips, max_unique_chars=max_unique_chars, series_dir=series_dir
                )
                chunks.extend(r_chunks)
                cross_room_leftover.extend(r_left)
            if forbid_cross_room:
                final_leftover = cross_room_leftover
            else:
                cross_room_leftover.sort(key=lambda x: shot_pos.get(x["shot_id"], 0))
                extra_chunks, final_leftover = _pack_chunks_within_chip_limit(
                    cross_room_leftover, 4, max_chips, max_unique_chars=max_unique_chars, series_dir=series_dir
                )
                chunks.extend(extra_chunks)
        else:
            chunks, final_leftover = _pack_chunks_within_chip_limit(
                eligible, 4, max_chips, max_unique_chars=max_unique_chars, series_dir=series_dir
            )

        # Keep grids ordered chronologically by their earliest shot index
        chunks.sort(key=lambda ch: min(shot_pos.get(x["shot_id"], 0) for x in ch))

        for g_idx, chunk in enumerate(chunks, start=1):
            gid = f"GRID_{g_idx:02d}"
            prompt, chips = build_grid_prompt(
                gid, "2x2", chunk, series_dir=series_dir, max_prompt_chars=max_prompt_chars
            )
            _, unique_cast = _collect_grid_chips(chunk, series_dir=series_dir)
            grids.append(
                {
                    "grid_id": gid,
                    "layout": "2x2",
                    "resolution": grid_res,
                    "aspect_ratio": "9:16",
                    "room_anchors": sorted({x["room_anchor_id"] for x in chunk}),
                    "lighting_zones": sorted({_resolve_lighting_zone(x) for x in chunk}),
                    "unique_cast_count": len(unique_cast),
                    "shot_ids": [x["shot_id"] for x in chunk],
                    "chips": chips,
                    "prompt_chars": len(prompt),
                    "prompt": prompt,
                }
            )

        for rem in final_leftover:
            sid = rem["shot_id"]
            solo_shot_ids.append(sid)
            solo_reasons[sid] = "same_room_remainder_or_limit"

        # Preserve storyboard chronological order for solo_shot_ids
        solo_shot_ids.sort(key=lambda sid: shot_pos.get(sid, 0))

    grid_covered = sum(len(g["shot_ids"]) for g in grids)
    total_shots = len(shots)
    total_calls = len(grids) + len(solo_shot_ids)
    reduction_pct = round((1.0 - (total_calls / max(1, total_shots))) * 100.0, 1)

    return {
        "planning_mode": "hybrid-2x2",
        "total_shots": total_shots,
        "total_grids": len(grids),
        "grid_covered_shots": grid_covered,
        "solo_shot_ids": solo_shot_ids,
        "solo_reasons": solo_reasons,
        "cached_reuse_shot_ids": cached_reuse_shot_ids,
        "estimated_phase1_calls": total_calls,
        "phase1_call_reduction_pct": reduction_pct,
        "grids": grids,
    }


def compile_master_grids(series_slug: str, episode_id: str) -> Path:
    cfg = load_studio_config(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    series_dir = ep_dir.parent.parent
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))

    violations, world_ledger = audit_causal_world_state(sb)
    out_dir = ep_dir / "flow_batches"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "world_state_continuity_ledger.json").write_text(
        json.dumps(world_ledger, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    if violations:
        console.print(f"[bold red]✘ AI-DIRECTOR CAUSAL CONTINUITY FAILED ({len(violations)} issue(s)):[/bold red]")
        for v in violations:
            console.print(f"  - {v}", markup=False)
        sys.exit(1)

    plan = plan_hybrid_2x2_grids(sb, cfg, series_dir=series_dir)
    manifest = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "continuity_status": "CAUSAL_WORLD_STATE_PASS",
        **plan,
    }
    out_path = out_dir / "master_grids_manifest.json"
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    console.print(
        f"[bold green]✔ AI-Director Continuity PASS & Hybrid 2x2 Plan -> {out_path.name}[/bold green]\n"
        f"  • Grids={plan['total_grids']} ({plan['grid_covered_shots']} shots) + Solo 2K={len(plan['solo_shot_ids'])} + Cached={len(plan['cached_reuse_shot_ids'])} "
        f"-> {plan['estimated_phase1_calls']}/{plan['total_shots']} Phase 1 calls ({plan['phase1_call_reduction_pct']}% reduction)"
    )
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="AI-Director Continuity Auditor & 2x2/3x3 Master Grid Compiler")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()
    cfg = load_studio_config(args.series)
    compile_master_grids(cfg["active_series"], args.episode)


if __name__ == "__main__":
    main()
