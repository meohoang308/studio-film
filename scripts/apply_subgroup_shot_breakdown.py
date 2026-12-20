#!/usr/bin/env python3
"""
Skill 03j: Shot / Reverse-Shot Sub-Group Staging & 6-Chip Direct-REF Breakdown (`ep02a+`).

Enforces across all active non-ep01 episodes:
  1. Zero shots with >= 6 characters.
  2. At most ONE 5-character Master Establishing Wide per `(scene_id, room_anchor_id)` block.
  3. All subsequent shots in that block are cleanly split into 2-3 character (max 4)
     Shot / Reverse-Shot sub-groups (`subgroup_shot: true`, `tight_framing_exempt: true`,
     `combo_3d_mode: "A_SCALE_LOCK_START"`), preserving strict 180-degree Left-to-Right order,
     speaker `ensemble_tier == 1`, valid `lens_mm in (35, 50)`, and clean off-camera cast hygiene.
  4. Strictly skips released `ep01a` & `ep01b` archives.
  5. Recompiles ONLY modified shots via `compile_shot_prompts()` and regenerates their
     3D Standee guides via `scripts/render_3d_layout.mjs --only <modified_csv> --preview-sheet`.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.compile_and_audit_prompts import compile_shot_prompts
from scripts.media_utils import (
    WORKSPACE_ROOT,
    get_episode_dir,
    get_series_dir,
    load_studio_config,
)

console = Console()

PET_IDS = {"char_muop_cam", "char_cau_vang", "char_xam_dai_ca"}
HUMAN_IDS = {"char_ba_tron", "char_me_vuong", "char_bo_coi", "char_cuc_bot", "char_ga_nhon"}

# Vietnamese dialogue cue -> target character ID
DLG_ADDRESSEE_PATTERNS: List[Tuple[str, str]] = [
    (r"\b(?:mướp|thái\s+tử)\b", "char_muop_cam"),
    (r"\b(?:cậu\s+vàng|chó\s+quê|vàng\s+ơi)\b", "char_cau_vang"),
    (r"\b(?:anh\s+xám|quân\s+sư|thầy\s+xám|đại\s+ca)\b", "char_xam_dai_ca"),
    (r"\b(?:cục\s+bột|con\s+trai)\b", "char_cuc_bot"),
    (r"\b(?:bà\s+nội|bà\s+tròn|bà\s+ơi|mẹ\s+nhớ|mẹ\s+ơi|mẹ\s+cứ|tặng\s+cả\s+mẹ)\b", "char_ba_tron"),
    (r"\b(?:anh\s+còi|thằng\s+còi|bố\s+còi|còi!)\b", "char_bo_coi"),
    (r"\b(?:vợ\s+đừng|vợ\s+ơi|lẫn\s+vợ|hả\s+con|em\s+vào)\b", "char_me_vuong"),
    (r"\b(?:anh\s+nhọn|lão|hàng\s+xóm|tên\s+trộm)\b", "char_ga_nhon"),
]

# English action-detail keywords -> character ID
ACTION_MENTION_PATTERNS: List[Tuple[str, str]] = [
    (r"\b(?:@muopcam|orange\s+(?:striped\s+)?(?:clay\s+)?(?:tabby\s+)?cat|red-vested\s+orange\s+cat)\b", "char_muop_cam"),
    (r"\b(?:@cauvang|golden(?:-yellow)?\s+(?:rural\s+)?puppy|yellow\s+(?:clay\s+)?puppy|ankle-high\s+(?:golden\s+)?puppy|papaya-stuffed\s+puppy|\bpuppy\b)\b", "char_cau_vang"),
    (r"\b(?:@xamdaica|grey\s+brick\s+cat|boxy\s+grey\s+cat|grey\s+cat)\b", "char_xam_dai_ca"),
    (r"\b(?:@cucbot|toddler|baby\s+in\s+highchair|yellow\s+(?:toddler\s+)?highchair)\b", "char_cuc_bot"),
    (r"\b(?:@batron|grandmother|grandma)\b", "char_ba_tron"),
    (r"\b(?:@bocoi|lanky\s+dad|wet-sleeved\s+lanky\s+dad|\bdad\b)\b", "char_bo_coi"),
    (r"\b(?:@mevuong|\bmom\b|mother|pink\s+apron)\b", "char_me_vuong"),
    (r"\b(?:@ganhon|villain|bandaged\s+villain|neighbor|pointy-chinned)\b", "char_ga_nhon"),
]

# Handle/label maps for clean sub-group action descriptions
CHAR_SHORT_DESC: Dict[str, str] = {
    "char_muop_cam": "@MuopCam",
    "char_cau_vang": "@CauVang",
    "char_xam_dai_ca": "@XamDaiCa",
    "char_cuc_bot": "@CucBot in the 4-legged pastel-yellow highchair",
    "char_ba_tron": "@BaTron",
    "char_bo_coi": "@BoCoi",
    "char_me_vuong": "@MeVuong",
    "char_ga_nhon": "@GaNhon",
}

OFFSCREEN_CLEANUP_PATTERNS: Dict[str, List[str]] = {
    "char_ba_tron": [r"@BaTron", r"\bplump\s+grandmother\b", r"\bgrandmother\b", r"\bgrandma\b", r"\bbà\s+nội\b"],
    "char_me_vuong": [r"@MeVuong", r"\byoung\s+mom\b", r"\bmom\b"],
    "char_bo_coi": [r"@BoCoi", r"\bwet-sleeved\s+lanky\s+dad\b", r"\blanky\s+dad\b", r"\bdad\b"],
    "char_cuc_bot": [r"@CucBot", r"\bgiant-headed\s+toddler\b", r"\btoddler\b", r"\b(?:pastel-)?yellow\s+(?:toddler\s+|baby\s+)?highchair\b"],
    "char_ga_nhon": [r"@GaNhon", r"\bpointy-chinned\s+neighbor\b", r"\bneighbor\b", r"\bbandaged\s+villain\b", r"\bvillain\b"],
    "char_muop_cam": [r"@MuopCam", r"\borange\s+(?:striped\s+)?(?:clay\s+)?cat\b"],
    "char_cau_vang": [r"@CauVang", r"\bgolden(?:-yellow)?\s+(?:rural\s+)?puppy\b", r"\bankle-high\s+golden\s+puppy\b", r"\bpuppy\b"],
    "char_xam_dai_ca": [r"@XamDaiCa", r"\bgrey\s+brick\s+cat\b", r"\bgrey\s+cat\b", r"\bgray\s+cat\b"],
}

# Bespoke director-grade 5-shot Shot / Reverse-Shot breakdown for Episode 2A Scene 2 (`sh19` kept as 5-char Master Wide)
EP02A_SUBGROUP_OVERRIDES: Dict[str, Dict[str, Any]] = {
    "ep02_sc02_sh20": {
        "keep_ids": ["char_me_vuong", "char_muop_cam", "char_cau_vang"],
        "camera_shot_type": "OTS_LOW",
        "lens_mm": 35,
        "fov": 38,
        "medium_table_closeup": True,
        "tiers": {"char_me_vuong": 2, "char_muop_cam": 1, "char_cau_vang": 1},
        "pos_3d_overrides": {
            "char_me_vuong": [0.32, 0, -2.14],
            "char_muop_cam": [0.62, 0, -1.18],
            "char_cau_vang": [0.96, 0, -1.16],
        },
        "raw_action_detail": (
            "Morning kitchen right-side sub-group view beside the honey-oak dining table: "
            "@MeVuong stands behind the oak dining table holding the white digital salinity pen in her right hand "
            "turning 3/4 left looking off-camera distractedly (the single small dark ceramic bowl of dark-brown braised beef & gravy "
            "is now nudged out into plain front-center view on the oak table beside the white baby porridge bowl and in front of the cream ceramic teapot, "
            "with STRICTLY ZERO pen stuck in any bowl). Down on the honey-oak floor planks right beside the right oak dining table leg "
            "(strictly BELOW dining chair seat height, never reaching tabletop!), tiny bipedal @MuopCam stands upright on two short hind legs "
            "grinning slyly with paws tucked in mischief while tiny bipedal @CauVang stands upright on two short hind legs right beside him "
            "waving both front clay paws in panic staring up toward the exposed dark braised beef bowl."
        ),
        "raw_motion_detail": (
            "Me Vuong glances distractedly toward the left holding the white salinity pen while Muop Cam smirks slyly beside the dining table leg "
            "and Cau Vang waves both front clay paws urgently in panic staring up at the dark braised beef bowl."
        ),
        "tabletop_continuity_lock": (
            "TABLETOP CONTINUITY LOCK: ONLY 3 tabletop items sit clearly on the honey-oak dining table: "
            "(1) white ceramic baby porridge bowl with spoon on the LEFT, (2) cream ceramic teapot in BACK-CENTER, and "
            "(3) the small dark ceramic bowl of dark-brown braised beef & rich gravy now pushed OUT IN PLAIN VIEW in FRONT-CENTER "
            "beside the white porridge bowl — STRICTLY ZERO salinity pen left stuck inside any bowl; the yellow highchair on the left is EMPTY with ZERO baby inside!"
        ),
        "body_micro_action": (
            "Muop Cam smirks slyly tucking tiny orange paws against his lime-green bib while Cau Vang waves both short yellow clay paws urgently staring up toward the exposed braised beef bowl"
        ),
    },
    "ep02_sc02_sh22": {
        "keep_ids": ["char_ba_tron", "char_cuc_bot", "char_me_vuong"],
        "camera_shot_type": "OTS_LOW",
        "lens_mm": 50,
        "fov": 35,
        "medium_table_closeup": True,
        "tiers": {"char_ba_tron": 2, "char_cuc_bot": 3, "char_me_vuong": 1},
        "raw_action_detail": (
            "Human kitchen table sub-group shot at the honey-oak dining table: @BaTron stands on the LEFT beside the brushed-silver refrigerator "
            "watching calmly, toddler @CucBot sits calmly inside the 4-legged pastel-yellow baby highchair in CENTER foreground holding his wrapped TV remote, "
            "and @MeVuong behind the oak dining table leans slightly forward glancing sideways toward @BaTron while dipping the thin silver probe tip "
            "of her white digital salinity pen straight DOWN into the single dark ceramic bowl of dark-brown braised beef sitting in front-center of the table "
            "beside the white baby porridge bowl and cream ceramic teapot (pen screen still dark/unlit, left hand resting on oak table edge, all lips tightly sealed)."
        ),
        "raw_motion_detail": (
            "Me Vuong briefly dips the metal sensor tip of the white digital salinity pen into the dark braised beef bowl, "
            "then lifts the pen cleanly back up in her right hand as its indicator flashes bright red while Ba Tron and Cuc Bot watch silently."
        ),
        "tabletop_continuity_lock": (
            "TABLETOP & HIGHCHAIR CONTINUITY LOCK: ONLY 3 tabletop items sit visibly on the honey-oak dining table: "
            "(1) white ceramic baby porridge bowl with spoon on the LEFT, (2) cream ceramic teapot in BACK-CENTER, and "
            "(3) the small dark ceramic bowl of dark-brown braised beef & rich gravy in FRONT-CENTER where Mom dips her salinity pen probe — NO extra bowl in Mom's hands!"
        ),
        "body_micro_action": "crisp upright A-line posture leaning gently forward dipping the thin silver probe tip into the dark braised beef bowl",
    },
    "ep02_sc02_sh23": {
        "keep_ids": ["char_ba_tron", "char_cuc_bot", "char_me_vuong"],
        "camera_shot_type": "OTS_LOW",
        "lens_mm": 50,
        "fov": 35,
        "medium_table_closeup": False,
        "tiers": {"char_ba_tron": 2, "char_cuc_bot": 3, "char_me_vuong": 1},
        "raw_action_detail": (
            "Closer human kitchen table reverse-shot matching the end of the test beat: @MeVuong behind the honey-oak dining table "
            "HOLDS THE RED-FLASHING WHITE DIGITAL SALINITY PEN UP IN HER RIGHT HAND at chest height staring wide-eyed at its glowing red readout "
            "while leaning over to inspect the single dark braised beef bowl on the table (the dark braised beef bowl rests beside the white baby porridge bowl "
            "and cream ceramic teapot with STRICTLY ZERO pen stuck inside any bowl!). @BaTron on the LEFT looks genuinely bewildered with lips sealed, "
            "and @CucBot watches calmly from the 4-legged pastel-yellow highchair."
        ),
        "raw_motion_detail": (
            "Me Vuong holds the red-flashing salinity pen up in her right hand gesturing dramatically, then leans forward glancing closely "
            "toward the dark braised beef bowl in comic confusion while Ba Tron and Cuc Bot listen silently."
        ),
        "tabletop_continuity_lock": (
            "TABLETOP & HIGHCHAIR CONTINUITY LOCK: ALL 3 tabletop items remain visibly on the oak dining table: "
            "(1) white ceramic baby porridge bowl with spoon on the LEFT, (2) cream ceramic teapot in BACK-CENTER, and "
            "(3) the small dark ceramic bowl of dark-brown braised beef & rich gravy in FRONT-CENTER beside the white porridge bowl — "
            "STRICTLY ZERO salinity pen left stuck or resting inside any bowl!"
        ),
        "body_micro_action": "crisp upright A-line posture holding the glowing red white salinity pen up at chest height in comic shock",
    },
    "ep02_sc02_sh24": {
        "keep_ids": ["char_ba_tron", "char_cuc_bot", "char_me_vuong"],
        "camera_shot_type": "OTS_LOW",
        "lens_mm": 50,
        "fov": 35,
        "medium_table_closeup": False,
        "tiers": {"char_ba_tron": 1, "char_cuc_bot": 3, "char_me_vuong": 2},
        "raw_action_detail": (
            "Human kitchen table reverse-shot matching #23: @BaTron standing on the LEFT looks indignant and protests earnestly pointing one hand "
            "toward the single dark braised beef bowl in front-center of the honey-oak table, @CucBot watches calmly from the 4-legged pastel-yellow highchair "
            "in CENTER foreground, and @MeVuong standing behind the table holds ONLY the glowing red white salinity pen up in her right hand with NO bowl in her hands "
            "and lips tightly sealed (strictly ZERO pen stuck in any bowl, ONLY ONE white porridge bowl + ONLY ONE dark braised beef bowl + ONE cream ceramic teapot on table, "
            "space behind teapot completely clear!)."
        ),
        "raw_motion_detail": (
            "Ba Tron points emphatically with both hands toward the dark braised beef bowl and cream teapot pleading innocence "
            "while Me Vuong holds up her red salinity pen listening silently."
        ),
        "tabletop_continuity_lock": (
            "TABLETOP & HIGHCHAIR CONTINUITY LOCK: ALL 3 tabletop items remain visibly on the oak dining table: "
            "(1) white ceramic baby porridge bowl with spoon on the LEFT, (2) cream ceramic teapot in BACK-CENTER, and "
            "(3) the small dark ceramic bowl of dark-brown braised beef & rich gravy in FRONT-CENTER beside the white porridge bowl — "
            "STRICTLY ZERO salinity pen left stuck or resting inside any bowl!"
        ),
        "body_micro_action": "indignant grandmotherly posture gesturing earnestly with one hand toward the dark braised beef bowl on the table",
    },
    "ep02_sc02_sh25": {
        "keep_ids": ["char_muop_cam", "char_cau_vang"],
        "camera_shot_type": "REACTION_CUTAWAY",
        "lens_mm": 35,
        "fov": 38,
        "medium_table_closeup": False,
        "tiers": {"char_muop_cam": 1, "char_cau_vang": 1},
        "pos_3d_overrides": {
            "char_muop_cam": [0.16, 0, -0.34],
            "char_cau_vang": [0.54, 0, -0.36],
        },
        "raw_action_detail": (
            "Deadpan silent 2-pet cliffhanger cutaway on the warm sunlit honey-oak kitchen floor planks beside the honey-oak dining table leg: "
            "compact bipedal orange striped clay tabby cat @MuopCam (standing upright on two short hind legs on the LEFT) freezes wide-eyed guilty "
            "pressing both short orange paws awkwardly against his lime-green bib, while compact bipedal golden-yellow clay puppy @CauVang "
            "(standing upright on two short hind legs on the RIGHT) cringes dramatically raising both front paws beside his stubby snout in silent panic — "
            "both pets keep lips tightly sealed glancing upward off-camera toward the dining table."
        ),
        "raw_motion_detail": (
            "Silent cliffhanger hold on the kitchen floor planks as Muop Cam freezes wide-eyed stiffly and Cau Vang flinches slightly "
            "covering his stubby snout with tiny yellow clay paws, mouths tightly sealed."
        ),
        "tabletop_continuity_lock": None,
        "body_micro_action": (
            "Muop Cam freezes stiffly with wide guilty eyes pressing orange paws to his lime-green bib while Cau Vang cringes covering his stubby snout with tiny yellow paws"
        ),
    },
}


def _select_subgroup_ids(shot: Dict[str, Any]) -> List[str]:
    """Deterministic 03j selector returning 2-3 (max 4) character IDs in exact original Left-to-Right order."""
    chars = shot.get("characters_left_to_right") or []
    present_ids = [c["id"] for c in chars]
    present_set = set(present_ids)
    speaker = next((c for c in chars if c.get("mouth_state") == "speaking"), None)
    raw_action = shot.get("raw_action_detail") or ""
    raw_motion = shot.get("raw_motion_detail") or ""

    must_keep: List[str] = []
    if speaker is not None:
        must_keep.append(speaker["id"])
        dlg = str(speaker.get("dialogue_vi") or "")
        for pat, cid in DLG_ADDRESSEE_PATTERNS:
            if cid in present_set and cid not in must_keep and re.search(pat, dlg, re.IGNORECASE):
                must_keep.append(cid)

    action_mentions: List[str] = []
    blob = f"{raw_action} {raw_motion}"
    for pat, cid in ACTION_MENTION_PATTERNS:
        if cid in present_set and cid not in action_mentions and re.search(pat, blob, re.IGNORECASE):
            action_mentions.append(cid)

    chosen: set[str] = set(must_keep)
    # Target 3 characters (or 4 ONLY if must_keep already has 4; allow 2 for tight 2-pet/2-char action cutaways)
    target_n = max(3, min(4, len(must_keep)))

    if speaker is None:
        # Silent reaction/action cutaway: prioritize explicitly named characters in raw_action_detail
        for cid in action_mentions:
            if len(chosen) < target_n:
                chosen.add(cid)
        # Next prioritize ensemble_tier 1/2
        for c in sorted(chars, key=lambda x: (int(x.get("ensemble_tier") or 3), present_ids.index(x["id"]))):
            if len(chosen) < target_n:
                chosen.add(c["id"])
    else:
        sp_id = speaker["id"]
        sp_is_pet = sp_id in PET_IDS
        sp_idx = present_ids.index(sp_id)
        # First add explicit action mentions
        for cid in action_mentions:
            if len(chosen) < target_n:
                chosen.add(cid)
        # Next add tier-2 active listener(s)
        for c in chars:
            if len(chosen) < target_n and c["id"] not in chosen and int(c.get("ensemble_tier") or 3) <= 2:
                chosen.add(c["id"])
        # Next prefer same group (pet-pet or human-human), closest in L->R index
        remaining = [
            c["id"]
            for c in chars
            if c["id"] not in chosen
        ]
        remaining.sort(
            key=lambda cid: (
                0 if ((cid in PET_IDS) == sp_is_pet) else 1,
                abs(present_ids.index(cid) - sp_idx),
            )
        )
        for cid in remaining:
            if len(chosen) < target_n:
                chosen.add(cid)

    # Hard ceiling: never exceed 4
    ordered = [cid for cid in present_ids if cid in chosen]
    if len(ordered) > 4:
        # Keep speaker + first addressees up to 4, preserving L->R order
        trimmed = set(must_keep[:4])
        for cid in ordered:
            if len(trimmed) < 4:
                trimmed.add(cid)
        ordered = [cid for cid in present_ids if cid in trimmed]
    return ordered


def _sanitize_text_for_kept_cast(text: str, kept_ids: List[str], dropped_ids: List[str], room_anchor: str, speaker_id: Optional[str]) -> str:
    """Ensure converted sub-group action/motion text does not reference dropped off-camera characters."""
    cleaned = text or ""
    # Strip legacy IN-PLACE SCENE EDIT wrappers
    cleaned = re.sub(r"IN-PLACE\s+SCENE\s+EDIT\s+OF\s+@KF_[A-Za-z0-9_]+\s*\([^)]*\)\s*:?\s*", "", cleaned, flags=re.IGNORECASE).strip()

    has_leak = False
    for d_id in dropped_ids:
        for pat in OFFSCREEN_CLEANUP_PATTERNS.get(d_id, []):
            if re.search(pat, cleaned, flags=re.IGNORECASE):
                has_leak = True
                break
        if has_leak:
            break

    if not has_leak and cleaned:
        return cleaned

    # Clean explicit dropped handles first; if dropped cast nouns remain, rebuild a crisp sub-group description
    kept_handles = ", ".join(CHAR_SHORT_DESC.get(cid, cid) for cid in kept_ids)
    room_nice = {
        "SET_KITCHEN": "warm sunlit Unit 802 kitchen beside the honey-oak dining table",
        "SET_LIVING": "warm sunlit Unit 802 living room",
        "SET_FOYER": "Unit 802 entrance foyer",
        "SET_HALLWAY_802": "8th-floor apartment hallway outside Unit 802",
        "SET_BALCONY": "Unit 802 balcony",
    }.get(room_anchor.upper(), f"Unit 802 {room_anchor.lower()}")

    # Keep prop/event hints while stripping dropped-character mentions cleanly
    sanitized = cleaned
    for d_id in dropped_ids:
        for pat in OFFSCREEN_CLEANUP_PATTERNS.get(d_id, []):
            sanitized = re.sub(pat, "", sanitized, flags=re.IGNORECASE)
    sanitized = re.sub(r"\s{2,}", " ", sanitized)
    sanitized = re.sub(r"\s+([,.;:!?])", r"\1", sanitized).strip(" ,;:")

    if speaker_id:
        sp_h = CHAR_SHORT_DESC.get(speaker_id, speaker_id)
        others = [CHAR_SHORT_DESC.get(cid, cid) for cid in kept_ids if cid != speaker_id]
        others_txt = " and ".join(others)
        return (
            f"Focused Shot/Reverse-Shot sub-group inside {room_nice}: "
            f"{sp_h} speaks expressively angled 3/4 toward {others_txt} (who listen silently with lips tightly sealed). "
            f"Scene context: {sanitized}"
        ).strip()
    return (
        f"Focused silent Shot/Reverse-Shot reaction cutaway inside {room_nice}: "
        f"{kept_handles} freeze exchanging stunned silent glances with lips tightly sealed. "
        f"Scene context: {sanitized}"
    ).strip()


def apply_subgroup_breakdown_to_episode(
    series_slug: str,
    episode_id: str,
    roster_map: Dict[str, Any],
    props_map: Dict[str, Any],
    dry_run: bool = False,
) -> Tuple[List[str], List[str]]:
    """Returns `(modified_shot_ids, gate2_errors)`."""
    if episode_id.lower().startswith("ep01"):
        console.print(f"[dim]Skipping released archive {episode_id} (per 03j rule)[/dim]")
        return [], []

    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    if not sb_path.exists():
        return [], []

    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    shots = sb.get("shots", [])

    # Group >=5-char shots by (scene_id, room_anchor_id)
    blocks: Dict[Tuple[str, str], List[int]] = {}
    over5_indices: List[int] = []
    for i, s in enumerate(shots):
        n_ch = len(s.get("characters_left_to_right") or [])
        if n_ch >= 6:
            over5_indices.append(i)
        if n_ch >= 5:
            sc_k = str(s.get("scene_id") or ("NIGHT" if "night" in (s.get("room_zone") or "").lower() else "DAY"))
            ra_k = (s.get("room_anchor_id") or s.get("set_id") or "").upper()
            blocks.setdefault((sc_k, ra_k), []).append(i)

    to_convert: set[int] = set(over5_indices)
    kept_masters: List[str] = []
    for blk_key, idxs in blocks.items():
        if len(idxs) <= 1:
            continue
        # Pick 1 Master Establishing Wide: first TWO_TIER_ENSEMBLE 5-char shot, else first 5-char shot
        master_idx = next(
            (
                i
                for i in idxs
                if len(shots[i].get("characters_left_to_right") or []) == 5
                and (shots[i].get("camera_shot_type") or "").upper() == "TWO_TIER_ENSEMBLE"
            ),
            next((i for i in idxs if len(shots[i].get("characters_left_to_right") or []) == 5), None),
        )
        if master_idx is not None:
            kept_masters.append(shots[master_idx]["shot_id"])
        for i in idxs:
            if i != master_idx:
                to_convert.add(i)

    if not to_convert:
        return [], []

    modified_sids: List[str] = []
    gate2_errors: List[str] = []

    vase_broken_by_idx: List[bool] = []
    vb = bool(re.match(r"^ep0[2-9]|^ep1\d", episode_id, re.I))
    for s in shots:
        low_ra = (s.get("raw_action_detail") or "").lower()
        if any(k in low_ra for k in ("shattered", "vỡ tan", "broken ceramic", "broken green vase")):
            vb = True
        vase_broken_by_idx.append(vb)

    for idx in sorted(to_convert):
        shot = shots[idx]
        sid = shot["shot_id"]
        orig_chars = shot.get("characters_left_to_right") or []
        orig_ids = [c["id"] for c in orig_chars]
        room_anchor = (shot.get("room_anchor_id") or shot.get("set_id") or "").upper()
        override = EP02A_SUBGROUP_OVERRIDES.get(sid) if episode_id.startswith("ep02a") else None

        if override:
            keep_ids = [cid for cid in override["keep_ids"] if cid in orig_ids]
            # Preserve exact L->R order relative to orig_ids
            keep_ids = [cid for cid in orig_ids if cid in set(keep_ids)]
        else:
            keep_ids = _select_subgroup_ids(shot)

        dropped_ids = [cid for cid in orig_ids if cid not in set(keep_ids)]
        new_chars = [c for c in orig_chars if c["id"] in set(keep_ids)]
        speaker = next((c for c in new_chars if c.get("mouth_state") == "speaking"), None)

        if override:
            shot["camera_shot_type"] = override["camera_shot_type"]
            shot["medium_table_closeup"] = override["medium_table_closeup"]
            shot["raw_action_detail"] = override["raw_action_detail"]
            shot["raw_motion_detail"] = override["raw_motion_detail"]
            if override.get("tabletop_continuity_lock") is None:
                shot.pop("tabletop_continuity_lock", None)
            else:
                shot["tabletop_continuity_lock"] = override["tabletop_continuity_lock"]
            if override.get("body_micro_action") and isinstance(shot.get("three_physical_details"), dict):
                shot["three_physical_details"]["body_micro_action"] = override["body_micro_action"]
            tiers = override.get("tiers") or {}
            pos_ovr = override.get("pos_3d_overrides") or {}
            for c in new_chars:
                if c["id"] in tiers:
                    c["ensemble_tier"] = tiers[c["id"]]
                if c["id"] in pos_ovr:
                    c["pos_3d"] = pos_ovr[c["id"]]
            cam = shot.setdefault("camera_3d", {})
            cam["lens_mm"] = override["lens_mm"]
            cam["fov"] = override["fov"]
        else:
            if speaker is not None:
                shot["camera_shot_type"] = "OTS_LOW"
                cam = shot.setdefault("camera_3d", {})
                cam["lens_mm"] = 50
                cam["fov"] = 35
            else:
                shot["camera_shot_type"] = "REACTION_CUTAWAY"
                cam = shot.setdefault("camera_3d", {})
                cam["lens_mm"] = 35
                cam["fov"] = 38

            # Ensure speaker tier == 1 and at least one partner tier <= 2
            for c in new_chars:
                if speaker is not None and c["id"] == speaker["id"]:
                    c["ensemble_tier"] = 1
                elif speaker is not None:
                    c["ensemble_tier"] = 2 if int(c.get("ensemble_tier") or 3) <= 2 else 2
                else:
                    c["ensemble_tier"] = 2

            shot["raw_action_detail"] = _sanitize_text_for_kept_cast(
                shot.get("raw_action_detail") or "",
                keep_ids,
                dropped_ids,
                room_anchor,
                speaker["id"] if speaker else None,
            )
            if shot.get("raw_motion_detail"):
                shot["raw_motion_detail"] = _sanitize_text_for_kept_cast(
                    shot.get("raw_motion_detail") or "",
                    keep_ids,
                    dropped_ids,
                    room_anchor,
                    speaker["id"] if speaker else None,
                )

        shot["characters_left_to_right"] = new_chars
        shot["subgroup_shot"] = True
        shot["tight_framing_exempt"] = True
        shot["combo_3d_mode"] = "A_SCALE_LOCK_START"
        for stale_key in ("anchor_chips", "anchor_keyframe_shot_id", "anchor_edit_prompt", "attach_3d_guide_with_anchor"):
            shot.pop(stale_key, None)
        if isinstance(shot.get("artifacts"), dict):
            shot["artifacts"].pop("keyframe_end_png", None)

        # Recompile ONLY this modified shot so untouched shots remain 100% stable!
        _, errs = compile_shot_prompts(
            shot,
            roster_map,
            props_map,
            is_post_vase_break_override=vase_broken_by_idx[idx],
        )
        if errs:
            gate2_errors.extend(errs)

        modified_sids.append(sid)
        console.print(
            f"  [cyan]{episode_id}[/cyan] | [bold]{sid}[/bold]: "
            f"{len(orig_ids)} -> [green]{len(keep_ids)}[/green] chars ({', '.join(keep_ids)}) "
            f"| type={shot['camera_shot_type']} | kept_master={kept_masters}"
        )

    if not dry_run:
        sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    return modified_sids, gate2_errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Skill 03j: Apply Shot/Reverse-Shot Sub-Group Breakdown (ep02a+)")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None, help="Single episode ID")
    parser.add_argument("--all-from-ep02", action="store_true", help="Apply across all canonical episodes ep02a..ep10b (skipping ep01a/ep01b)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-3d-guides", action="store_true")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    sdir = get_series_dir(series_slug)

    roster_path = sdir / "assets" / "characters" / "character_roster.json"
    props_path = sdir / "assets" / "props" / "hero_props.json"
    roster_map = (
        {c["id"]: c for c in json.loads(roster_path.read_text(encoding="utf-8")).get("characters", [])}
        if roster_path.exists()
        else {}
    )
    props_map = (
        {p["prop_id"]: p for p in json.loads(props_path.read_text(encoding="utf-8")).get("props", [])}
        if props_path.exists()
        else {}
    )

    if args.all_from_ep02:
        ledger_path = sdir / ".harness" / "character_intro_ledger.json"
        canonical_eps = json.loads(ledger_path.read_text(encoding="utf-8"))["canonical_episode_order"]
        target_eps = [e for e in canonical_eps if not e.lower().startswith("ep01")]
    elif args.episode:
        target_eps = [args.episode]
    else:
        parser.error("Pass --episode <id> or --all-from-ep02")
        return

    total_modified = 0
    all_errors: List[str] = []
    modified_by_ep: Dict[str, List[str]] = {}

    for ep_id in target_eps:
        mod_sids, errs = apply_subgroup_breakdown_to_episode(
            series_slug, ep_id, roster_map, props_map, dry_run=args.dry_run
        )
        if mod_sids:
            modified_by_ep[ep_id] = mod_sids
            total_modified += len(mod_sids)
        all_errors.extend(errs)

    console.print(
        f"\n[bold green]✔ Skill 03j Sub-Group Breakdown Summary:[/bold green] "
        f"{total_modified} shot(s) converted across {len(modified_by_ep)} episode(s) (ep01a/ep01b untouched)."
    )

    if all_errors:
        console.print(f"[bold red]✘ Gate 2 prompt errors on modified shots ({len(all_errors)}):[/bold red]")
        for e in all_errors[:20]:
            console.print(f"  - {e}")
        sys.exit(1)

    if not args.dry_run and not args.skip_3d_guides and modified_by_ep:
        console.print("\n[bold cyan]📐 Regenerating 3D Standee Guides for all modified sub-group shots...[/bold cyan]")
        for ep_id, sids in modified_by_ep.items():
            only_csv = ",".join(sids)
            cmd = [
                "node",
                "scripts/render_3d_layout.mjs",
                "--series",
                series_slug,
                "--episode",
                ep_id,
                "--only",
                only_csv,
                "--mode",
                "standee",
                "--preview-sheet",
            ]
            console.print(f"  -> {ep_id} ({len(sids)} shots): {only_csv}")
            res = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
            if res.returncode != 0:
                console.print(f"[bold red]✘ 3D guide render failed for {ep_id}:[/bold red]\n{(res.stdout + res.stderr)[-1200:]}")
                sys.exit(1)
        console.print("[bold green]✔ All modified 3D Standee Guides regenerated cleanly![/bold green]")


if __name__ == "__main__":
    main()
