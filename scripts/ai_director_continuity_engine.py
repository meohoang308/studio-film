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
from typing import Any, Dict, List, Tuple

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


def audit_causal_world_state(sb: Dict[str, Any]) -> Tuple[List[str], List[Dict[str, Any]]]:
    """
    Runs pre-flight causal & physical continuity checks across shots 1..N and emits the World-State Ledger.
    Returns `(violations, world_state_ledger)`.
    """
    violations: List[str] = []
    ledger: List[Dict[str, Any]] = []
    shots = sb.get("shots", [])

    door_state = "CLOSED"
    has_four_char_ensemble = False

    for idx, shot in enumerate(shots):
        sid = shot["shot_id"]
        set_id = shot.get("set_id") or shot.get("room_anchor_id", "")
        raw_action = shot.get("raw_action_detail", "")
        low_act = raw_action.lower()
        chars = shot.get("characters_left_to_right", [])
        present_codes = [c["id"].replace("char_", "").upper() for c in chars]

        if len(present_codes) >= 4:
            has_four_char_ensemble = True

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

        # 1c. Storyboard Cinematography Gatekeeper (`03c-visual-comedy-cinematography`):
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

    return violations, ledger


SHORT_CAST_DEFS = {
    "MUOP_CAM": "Orange Cat = compact bipedal inverted-pear-shaped orange striped clay tabby cat standing upright on two short stubby hind legs, small round head 3x narrower than wide round belly, flat horizontal airplane-wing ears, glossy black bead eyes, no white muzzle, wearing lime-green baby bib (strictly below wooden stool top)",
    "XAM_DAI_CA": "Grey Cat = compact rectangular cube-bodied blue-grey clay cat with tiny round black sunglasses resting flat on his boxy forehead above eyebrows",
    "CAU_VANG": "Yellow Puppy = compact bipedal golden-yellow rural clay puppy standing upright on two short hind legs (NEVER four legs, ZERO leash), rectangular boxy head, single white lower snaggletooth, floppy left ear & upright right ear, red knitted wool vest & beige neck pouch (strictly below wooden stool top)",
    "BA_TRON": "Grandma = compact plump rounded Vietnamese clay grandmother (~24% panel height, head well below doorway/fridge top), smooth soft-matte clay-vinyl skin, beauty mole near right lip, black velvet hair coil, lavender buttoned shirt & brown crossbody bag",
    "ME_VUONG": "Young Mom = compact slender A-line clay young mom (~25% panel height, head well below doorway/fridge top), smooth soft-matte clay-vinyl skin, spherical matte-black top hair bun with pink comb, pastel-pink apron",
    "BO_COI": "Dad = slender C-curved clay dad with small oval head, round black glasses, matte sky-blue T-shirt",
    "CUC_BOT": "Toddler = tiny round-headed clay toddler in yellow duckling onesie",
    "GA_NHON": "Neighbor = inverted-triangle clay neighbor in purple pajamas",
}


def build_grid_prompt(grid_id: str, layout: str, grid_shots: List[Dict[str, Any]]) -> Tuple[str, List[str]]:
    """
    Builds a concise, high-adherence single-canvas Nano Banana Pro `2x2` (4-panel) or `3x3` (9-panel)
    Master Storyboard Grid prompt (~1,800-2,400 chars): defines Cast & Set Lock ONCE at top, then crisp per-panel staging!
    """
    from scripts.compile_and_audit_prompts import HANDLE_TO_CODE, strip_cm_and_metaphors_for_visual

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

    chips: List[str] = []
    cast_codes: List[str] = []
    for s in grid_shots:
        set_chip = f"REF_{s['room_anchor_id'].upper()}"
        if set_chip not in chips:
            chips.append(set_chip)
    for s in grid_shots:
        for c in s["characters_left_to_right"]:
            code = c["id"].replace("char_", "").upper()
            if code not in cast_codes:
                cast_codes.append(code)
            c_chip = f"REF_{code}"
            if c_chip not in chips and len(chips) < 6:
                chips.append(c_chip)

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

    header = (
        f"9:16 vertical {layout} Master Storyboard Contact Sheet split into {n_panels} equal-sized vertical 9:16 panels "
        f"({rows} rows x {cols} columns, full-bleed to outer canvas edges) separated ONLY by straight solid black 8px grid lines "
        f"along the exact 50% horizontal and 50% vertical centerlines (STRICTLY ZERO panel numbers, ZERO letters, ZERO text, ZERO speech bubbles, ZERO white outer border!). "
        f"UNIFIED 3D MATTE-CLAY & LIGHTING LOCK ACROSS ALL {n_panels} PANELS: Handcrafted 3D soft-matte clay and designer vinyl toy miniature finish, "
        f"rich warm 3800K/5600K apartment lighting, vibrant consistent saturation, continuous warm honey-oak floor planks, ZERO realistic human skin, ZERO real animal fur, relaxed closed mouths. "
        f"CAST SCALE LOCK: {cast_block}. "
    )
    full_prompt = header + " ".join(panel_clauses)
    return full_prompt, chips


def compile_master_grids(series_slug: str, episode_id: str) -> Path:
    cfg = load_studio_config(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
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

    # Group shots by explicit `grid_group_id` if present, otherwise auto-chunk same-room consecutive blocks into 2x2 grids!
    explicit_groups: Dict[str, List[Dict[str, Any]]] = {}
    ungrouped: List[Dict[str, Any]] = []
    for s in sb["shots"]:
        gid = s.get("grid_group_id")
        if gid:
            explicit_groups.setdefault(gid, []).append(s)
        else:
            ungrouped.append(s)

    grids: List[Dict[str, Any]] = []
    if explicit_groups:
        for gid, g_shots in explicit_groups.items():
            layout = "3x3" if len(g_shots) == 9 else "2x2"
            if len(g_shots) in (4, 9):
                prompt, chips = build_grid_prompt(gid, layout, g_shots)
                grids.append(
                    {
                        "grid_id": gid,
                        "layout": layout,
                        "resolution": "4K" if layout == "3x3" else "2K",
                        "aspect_ratio": "9:16",
                        "shot_ids": [x["shot_id"] for x in g_shots],
                        "chips": chips,
                        "prompt": prompt,
                    }
                )
    else:
        # Automatic chunking into 2x2 grids of 4 consecutive shots
        shots = sb["shots"]
        for i in range(0, len(shots) - 3, 4):
            chunk = shots[i : i + 4]
            gid = f"GRID_{(i // 4) + 1:02d}"
            prompt, chips = build_grid_prompt(gid, "2x2", chunk)
            grids.append(
                {
                    "grid_id": gid,
                    "layout": "2x2",
                    "resolution": "2K",
                    "aspect_ratio": "9:16",
                    "shot_ids": [x["shot_id"] for x in chunk],
                    "chips": chips,
                    "prompt": prompt,
                }
            )

    manifest = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "continuity_status": "CAUSAL_WORLD_STATE_PASS",
        "total_grids": len(grids),
        "grids": grids,
    }
    out_path = out_dir / "master_grids_manifest.json"
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    console.print(
        f"[bold green]✔ AI-Director Continuity PASS & Compiled {len(grids)} Master Storyboard Grid(s) -> {out_path.name}[/bold green]"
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
