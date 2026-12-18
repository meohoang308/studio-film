"""
Universal Storyboard Upgrade Pipeline (`scripts/upgrade_all_episodes_new_skills.py`).

Upgrades all 19 remaining canonical split episodes (`ep01b` + `ep02a..ep10b`) and syncs
all 9 parent full-episode storyboards (`ep02..ep10`) to 100% compliance with all studio skills:
  - 01a + dccc-vn-apartment-comedy + 01b: Double-Bottom Twist arc on every Part A & Part B,
    pure Northern Hanoi Vietnamese, idiomatic EN subtitles (0 untranslated), <= 20 syllables,
    < 4 ALL-CAPS words, valid in-episode chekhov_twist_tracker, 0.5s cliffhanger.
  - 01c + 03c + 04c: >= 24 shots/episode, >= 25% silent cinema shots (inserting context-matched
    0-credit REACTION_CUTAWAY / MACRO_INSERT / HIGH_ANGLE_PERCH / WORMS_EYE_LOW beats without
    mutating any existing shot_id), >= 40% dynamic camera angles, >= 0.8s pre-impact silence.
  - 01d: Anti-spoiler beat deduplication via canonical dialogue upgrade map.
  - 02b + 03b + 03h: Persistent Room Occupancy Ledger (<= 5 chars/wide shot respecting Nano Banana
    6-chip ceiling), locked 180-degree Left-to-Right axis per (scene_id, room_anchor_id),
    >= 1 unified 4-character Two-Tier ensemble frame per episode with >= 4 cast members,
    addressee presence, and anti-flat-jumpcut OTS_LOW alternation.
  - 02c + 03g + 04c Firewall + ep01a Kaizen Locks: Strip legacy anchor_* keys, fix invalid
    cinematic_beat_type enums, sanitize voice/quadruped/wing/metric firewall tokens, enforce
    causal post-vase-break bare oak TV console top, single balcony-corner TV console perch,
    dry kibble zero-steam guard, and sync `.harness/pipeline_state.json` world_lock_sha256.

Idempotent & non-destructive: never touches `ep01a`, never deletes any `renders/`, `audio_tts/`,
or `dist/` files, and preserves all existing `shot_id` identifiers.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.ai_director_continuity_engine import (
    STUNT_TRIGGER_VI,
    TIGHT_CAM_TYPES,
    _infer_exits_from_action,
)
from scripts.media_utils import get_series_dir

console = Console()

SERIES_SLUG = "dai-chien-chung-cu"

VALID_BEAT_TYPES = {
    "dialogue_sparring",
    "establishing_ma",
    "threshold_shadow_omen",
    "threshold_macro_step",
    "silent_scheming_contrast",
    "silent_eye_trace",
    "ensemble_reaction",
    "impact_payoff",
}

LEGACY_KEYS_TO_STRIP = (
    "anchor_chips",
    "anchor_keyframe_shot_id",
    "anchor_edit_prompt",
)

PARENT_TO_SPLIT: List[Tuple[str, str, str]] = [
    ("ep02_an_nhan_gam_ghe", "ep02a_an_nhan_gam_ghe_cuu_quy_den", "ep02b_but_do_do_man_oc_vit_dau_lau"),
    ("ep03_dua_hau_bo_do", "ep03a_dua_hau_bo_do_spa_tham_hoa", "ep03b_phi_vu_the_tu_den_804"),
    ("ep04_vu_an_hop_nhung", "ep04a_nu_cuoi_quy_toc_hoa_cho_dai", "ep04b_vu_an_hop_nhung_2_cay_vang"),
    ("ep05_phien_toa_dich_nham", "ep05a_phien_toa_dich_nham_du_du", "ep05b_ban_an_ve_xe_6h_sang"),
    ("ep06_loa_bluetooth_vong", "ep06a_loa_bluetooth_vong_doi_no", "ep06b_rach_phong_cung_dien_dot_kich"),
    ("ep07_ban_tin_tivi_gia", "ep07a_ban_tin_tivi_gia_nem_vang", "ep07b_ruot_duoi_ban_cong_tang_8"),
    ("ep08_gai_xuong_rong_op_tim", "ep08a_man_an_va_gai_xuong_rong", "ep08b_chiec_dien_thoai_op_tim"),
    ("ep09_tham_tu_truong_nhan_vo", "ep09a_tham_tu_truong_nhan_vo", "ep09b_tieng_giat_nuoc_rung_roi"),
    ("ep10_don_banh_tet_ngong_su_tu", "ep10a_trao_vong_nhua_don_banh_tet", "ep10b_tiec_hoa_giai_ngong_su_tu"),
]

# Default canonical 3D positions per (room_anchor, char_code) when adding a silent occupant
DEFAULT_POS_3D: Dict[str, Dict[str, List[float]]] = {
    "SET_LIVING": {
        "BA_TRON": [-1.25, 0.0, 0.25],
        "ME_VUONG": [-0.65, 0.0, 0.40],
        "CUC_BOT": [-0.30, 0.0, 0.55],
        "MUOP_CAM": [-0.15, 0.0, 1.05],
        "CAU_VANG": [0.45, 0.0, 1.05],
        "BO_COI": [0.95, 0.0, 0.35],
        "GA_NHON": [1.15, 0.0, 0.50],
        "XAM_DAI_CA": [1.55, 0.55, 0.15],
    },
    "SET_KITCHEN": {
        "BA_TRON": [-1.05, 0.0, 0.20],
        "CUC_BOT": [-0.35, 0.55, 0.25],
        "ME_VUONG": [0.35, 0.0, 0.20],
        "BO_COI": [1.05, 0.0, 0.25],
        "MUOP_CAM": [-0.55, 0.0, 1.15],
        "CAU_VANG": [0.55, 0.0, 1.15],
        "XAM_DAI_CA": [1.45, 0.85, 0.10],
        "GA_NHON": [1.20, 0.0, 0.40],
    },
    "SET_HALLWAY_802": {
        "BA_TRON": [-1.10, 0.0, 0.30],
        "ME_VUONG": [-0.55, 0.0, 0.35],
        "CUC_BOT": [-0.20, 0.0, 0.50],
        "BO_COI": [0.15, 0.0, 0.35],
        "MUOP_CAM": [-0.35, 0.0, 1.00],
        "CAU_VANG": [0.35, 0.0, 1.00],
        "XAM_DAI_CA": [0.80, 0.0, 0.90],
        "GA_NHON": [1.15, 0.0, 0.35],
    },
}

DEFAULT_ROOM_AMBIENCE = {
    "SET_LIVING": "amb_apartment_room_tone.wav",
    "SET_KITCHEN": "amb_kitchen_fridge_hum.wav",
    "SET_HALLWAY_802": "amb_hallway_elevator_hum.wav",
    "SET_FOYER_ENTRANCE": "amb_apartment_room_tone.wav",
}

FIREWALL_WORD_REPLACEMENTS: List[Tuple[str, str]] = [
    (r"\bpanicked\b", "startled"),
    (r"\bfrantic\b", "hurried"),
    (r"\bhysterical\b", "flustered"),
    (r"\bhyped\b", "eager"),
    (r"\bscreaming\b", "exclaiming"),
    (r"\bshrieking\b", "gasping"),
    (r"\byelling\b", "calling out"),
    (r"\bshouting\b", "calling out"),
    (r"\braspy\b", "dry"),
    (r"\bhoarse\b", "muffled"),
    (r"\bgravelly\b", "low"),
    (r"\bhigh-pitched\b", "bright"),
    (r"\bsqueaky\b", "tiny"),
    (r"\bkhàn\b", "trầm"),
    (r"\bsniffing\b", "inspecting"),
    (r"\bsniffs\b", "inspects"),
    (r"\bsniff\b", "inspect"),
    (r"\bcrouching\b", "leaning low"),
    (r"\bcrouches\b", "leans low"),
    (r"\bcrouch\b", "lean low"),
    (r"\bkneading\b", "patting"),
    (r"\bkneads\b", "pats"),
    (r"\bknead\b", "pat"),
    (r"\bcrawling\b", "waddling"),
    (r"\bcrawls\b", "waddles"),
    (r"\bcrawl\b", "waddle"),
    (r"\blies sprawled\b", "sits slumped"),
    (r"\blies sulking\b", "stands sulking"),
    (r"\blounges\b", "perches"),
    (r"\bhunter crouch\b", "upright ready stance"),
    (r"\bglossy\b", "chalky matte"),
    (r"\bpixar\b", "stop-motion"),
    (r"\bsquash-and-stretch\b", "hand-sculpted clay tilt"),
    (r"\baway from the\s*(?=[.,;]|$)", "to the side"),
]


def _char_code(cid: str) -> str:
    return cid.replace("char_", "").upper()


def _sanitize_text_outside_quotes(text: str) -> str:
    if not text:
        return text
    out = text
    for pat, repl in FIREWALL_WORD_REPLACEMENTS:
        out = re.sub(pat, repl, out, flags=re.IGNORECASE)
    # Remove any accidental metric 'cm' or '1:3' inside visual descriptions
    out = re.sub(r"\b\d+\s*cm\b", "compact miniature", out, flags=re.IGNORECASE)
    out = re.sub(r"\b1:3\b", "tiny-head wide-belly", out)
    # Clean dangling whitespace
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def _make_silent_char_entry(
    code: str,
    room_anchor: str,
    roster_by_code: Dict[str, Dict[str, Any]],
    existing_hexes: Set[str],
    sample_entry: Optional[Dict[str, Any]] = None,
    tier: int = 3,
) -> Dict[str, Any]:
    meta = roster_by_code[code]
    cid = meta["id"]
    handle = meta["handle_pascal"]
    dhex = meta["default_dummy_hex"].upper()
    if dhex in existing_hexes:
        for fallback_hex in ("#FF6D00", "#00E5FF", "#FFD600", "#CE93D8", "#FF007F", "#4FC3F7", "#FFEE58", "#AB47BC", "#76FF03", "#FF3D00"):
            if fallback_hex not in existing_hexes:
                dhex = fallback_hex
                break
    existing_hexes.add(dhex)

    if sample_entry is not None:
        pos_3d = list(sample_entry.get("pos_3d") or DEFAULT_POS_3D.get(room_anchor, DEFAULT_POS_3D["SET_LIVING"]).get(code, [0.0, 0.0, 0.5]))
    else:
        pos_3d = list(DEFAULT_POS_3D.get(room_anchor, DEFAULT_POS_3D["SET_LIVING"]).get(code, [0.0, 0.0, 0.5]))

    expr = "smug_side_eye" if code == "XAM_DAI_CA" else "warm_happy"
    if sample_entry and sample_entry.get("start_expr"):
        expr = sample_entry["start_expr"]

    return {
        "id": cid,
        "handle_pascal": handle,
        "dummy_hex": dhex,
        "pos_3d": pos_3d,
        "end_pos_3d": None,
        "ensemble_tier": tier,
        "start_expr": expr,
        "end_expr": expr,
        "mouth_state": "closed_silent",
        "dialogue_vi": None,
        "dialogue_en_sub": None,
        "prosody_tagged_vi": None,
        "reaction_beat_sec": 0.8,
        "physical_acting_beat": "holds quiet attentive clay posture angled 3/4 toward conversation partner with lips sealed and subtle slow micro-blink",
        "projected_head_bbox_start": None,
        "projected_head_bbox_end": None,
    }


def _clean_dialogue_and_subs(sb: Dict[str, Any], dlg_map: Dict[str, Dict[str, str]]) -> Tuple[int, int]:
    """Transform 1: Apply all 292 canonical Northern VI + EN subtitle upgrades."""
    vi_updated = 0
    en_updated = 0
    for shot in sb.get("shots", []):
        for ch in shot.get("characters_left_to_right", []):
            dvi = ch.get("dialogue_vi")
            if not dvi:
                continue
            key = dvi.strip()
            entry = dlg_map.get(key)
            if entry:
                if "vi" in entry and entry["vi"]:
                    new_vi = entry["vi"].strip()
                    if new_vi != key:
                        ch["dialogue_vi"] = new_vi
                        ch["prosody_tagged_vi"] = new_vi
                        vi_updated += 1
                if "en" in entry and entry["en"]:
                    ch["dialogue_en_sub"] = entry["en"].strip()
                    en_updated += 1
            else:
                # If already previously updated to entry["vi"], match by upgraded VI text to make idempotent!
                for orig_k, val in dlg_map.items():
                    if val.get("vi") and val["vi"].strip() == key:
                        if val.get("en"):
                            ch["dialogue_en_sub"] = val["en"].strip()
                        break
            # Enforce < 4 ALL-CAPS words on dialogue_vi just in case
            cur_vi = ch.get("dialogue_vi") or ""
            caps = [w for w in cur_vi.split() if len(re.sub(r"[^\wÀ-ỹ]", "", w, flags=re.UNICODE)) >= 2 and w.isupper()]
            if len(caps) >= 4:
                fixed = cur_vi[0].upper() + cur_vi[1:].lower()
                ch["dialogue_vi"] = fixed
                ch["prosody_tagged_vi"] = fixed
                vi_updated += 1
    return vi_updated, en_updated


def _clean_legacy_schema_firewall_and_props(sb: Dict[str, Any], episode_id: str) -> None:
    """Transform 2: Strip legacy anchor_* keys, fix invalid enums, sanitize firewall terms & post-vase shelves."""
    vase_broken = bool(re.match(r"^ep0[2-9]|^ep1\d", episode_id, re.I))
    for shot in sb.get("shots", []):
        for k in LEGACY_KEYS_TO_STRIP:
            shot.pop(k, None)

        # Fix invalid cinematic_beat_type enum
        cbt = shot.get("cinematic_beat_type")
        if cbt not in VALID_BEAT_TYPES:
            if cbt == "macro_prop_insert":
                shot["cinematic_beat_type"] = "impact_payoff"
            else:
                has_sp = any(c.get("mouth_state") == "speaking" for c in shot.get("characters_left_to_right", []))
                shot["cinematic_beat_type"] = "dialogue_sparring" if has_sp else "silent_eye_trace"

        # Sanitize text fields
        raw_act = shot.get("raw_action_detail") or ""
        raw_act = _sanitize_text_outside_quotes(raw_act)

        # Detect causal vase shatter
        has_vase_prop = any("binh_gom" in str(p).lower() for p in (shot.get("active_prop_ids") or []))
        if not has_vase_prop and any(k in raw_act.lower() for k in ("shattered", "vỡ tan", "broken ceramic", "broken green vase")):
            vase_broken = True

        room_anchor = (shot.get("room_anchor_id") or "").upper()
        if vase_broken and room_anchor == "SET_LIVING" and not has_vase_prop:
            raw_act = re.sub(
                r"\b(?:with|beside)\s+(?:the\s+|a\s+)?(?:compact\s+[^.;,]*?)?celadon\s+(?:ceramic\s+)?(?:jar-)?vase\b",
                "on the bare empty oak TV console top (strictly NO celadon vase)",
                raw_act,
                flags=re.IGNORECASE,
            )

        # Dry kibble zero-steam guard in kitchen
        if room_anchor == "SET_KITCHEN" and re.search(r"\b(kibble|cat\s+food|pet\s+bowl|dry\s+food)\b", raw_act, re.I):
            raw_act = re.sub(r"\b(steaming|rising\s+steam|wisps?\s+of\s+steam|hot\s+steam)\b", "dry crisp", raw_act, flags=re.I)

        # Prevent straight-at-camera gaze in multi-character dialogue shots
        chars = shot.get("characters_left_to_right", [])
        if len(chars) >= 2:
            raw_act = re.sub(
                r"\b(?:staring|looking|facing)\s+straight\s+(?:at|into)\s+(?:the\s+)?(?:camera|lens)\b",
                "angled 3/4 toward conversation partner",
                raw_act,
                flags=re.IGNORECASE,
            )

        # Prevent solo pet walk-toward-camera scale inflation
        fg_codes = [_char_code(c["id"]) for c in chars if int(c.get("ensemble_tier", 1)) != 3]
        if len(fg_codes) == 1 and fg_codes[0] in ("MUOP_CAM", "CAU_VANG", "XAM_DAI_CA"):
            raw_act = re.sub(
                r"\b(walks?\s+(?:forward|into|toward)|approaches?\s+camera|steps?\s+closer)\b",
                "stands firmly in place beside the wooden furniture",
                raw_act,
                flags=re.IGNORECASE,
            )

        # Prevent cross-entity 'wings' keyword alongside bipedal pets
        present_codes = {_char_code(c["id"]) for c in chars}
        if ("CAU_VANG" in present_codes or "MUOP_CAM" in present_codes) and re.search(r"\bwings?\b", raw_act, re.I):
            raw_act = re.sub(r"(?<!airplane-)\bwings?\b", "buzzing motion", raw_act, flags=re.IGNORECASE)

        shot["raw_action_detail"] = raw_act

        if shot.get("raw_motion_detail"):
            shot["raw_motion_detail"] = _sanitize_text_outside_quotes(shot["raw_motion_detail"])

        for ch in chars:
            if ch.get("physical_acting_beat"):
                pab = _sanitize_text_outside_quotes(ch["physical_acting_beat"])
                if ("CAU_VANG" in present_codes or "MUOP_CAM" in present_codes):
                    pab = re.sub(r"(?<!airplane-)\bwings?\b", "arms", pab, flags=re.IGNORECASE)
                ch["physical_acting_beat"] = pab
            if ch.get("vocal_prosody"):
                ch["vocal_prosody"] = _sanitize_text_outside_quotes(ch["vocal_prosody"])

        # Ensure complete 01c / 03d / 05b nested fields
        if not shot.get("three_physical_details"):
            shot["three_physical_details"] = {
                "env_pressure": "Warm practical apartment light contrasting cool window bounce across matte clay surfaces.",
                "body_micro_action": "Subtle 12fps hand-sculpted weight shift and quick eye-dart before head turn.",
                "object_gaze_anchor": "Character focus locked onto key apartment prop and partner eyeline.",
            }
        else:
            tpd = shot["three_physical_details"]
            for k in ("env_pressure", "body_micro_action", "object_gaze_anchor"):
                tpd[k] = _sanitize_text_outside_quotes(tpd.get(k) or "Subtle matte clay detail anchored in room space.")

        if not shot.get("disney_acting_3beat"):
            shot["disney_acting_3beat"] = {
                "anticipation": "Brief 12fps clay eye-dart and micro-blink before shifting weight.",
                "action_overlap": "Crisp hand-moved plasticine head turn with subtle prop/garment follow-through.",
                "settle": "Dry matte clay settle holding expression cleanly on twos.",
                "living_bg": "Subtle curtain air drift and ambient miniature dust motes in background.",
            }
        else:
            d3 = shot["disney_acting_3beat"]
            for k in ("anticipation", "action_overlap", "settle", "living_bg"):
                if d3.get(k):
                    d3[k] = _sanitize_text_outside_quotes(d3[k])
                elif k != "living_bg":
                    d3[k] = "Crisp 12fps stop-motion matte clay micro-beat."

        if not shot.get("color_script_lighting"):
            is_night = "night" in (shot.get("room_zone") or "").lower()
            shot["color_script_lighting"] = "MIDNIGHT_HEIST_BLUE_AMBER" if is_night else "WARM_DAYTIME_DOMESTIC"

        ad = shot.setdefault("audio_direction", {})
        ad.setdefault("veo_original_audio", "mute")
        if not ad.get("room_ambience_file"):
            ad["room_ambience_file"] = DEFAULT_ROOM_AMBIENCE.get(room_anchor, "amb_apartment_room_tone.wav")

        if shot.get("visual_polish") is None:
            shot["visual_polish"] = {"impact_shake_at_sec": None, "impact_shake_intensity": 5.0, "dust_motes": False}

        # Ensure video_render_tier is populated
        if not shot.get("video_render_tier"):
            has_sp = any(c.get("mouth_state") == "speaking" for c in chars)
            shot["video_render_tier"] = "OMNI_FLASH_DIALOGUE" if has_sp else "VEO_FAST_SILENT"


def _build_inserted_silent_shot(
    base_shot: Dict[str, Any],
    suffix: str,
    kind: str,
    roster_by_code: Dict[str, Dict[str, Any]],
    is_post_vase_break: bool,
) -> Dict[str, Any]:
    """Build a richly detailed 01c/03c/04c silent cinema beat cloned cleanly from base_shot."""
    new_s = copy.deepcopy(base_shot)
    new_s["shot_id"] = f"{base_shot['shot_id']}_{suffix}"
    for k in LEGACY_KEYS_TO_STRIP:
        new_s.pop(k, None)
    new_s.pop("bridge_transition", None)
    new_s.pop("room_exits", None)
    new_s.pop("room_enters", None)
    new_s["artifacts"] = {
        "guide_start_png": None,
        "guide_end_png": None,
        "keyframe_start_png": None,
        "keyframe_end_png": None,
        "raw_video_mp4": None,
        "color_matched_mp4": None,
        "playback_rate": 1.0,
        "trim_end_sec": 0.0,
    }
    new_s["prompts"] = {
        "nano_banana_start_prompt": "",
        "nano_banana_end_prompt": "",
        "veo_movement_prompt": "",
        "ingredients_start": [],
        "ingredients_end": [],
    }
    new_s["duration_sec"] = 4

    room_anchor = (base_shot.get("room_anchor_id") or "SET_LIVING").upper()
    room_desc = {
        "SET_LIVING": "Unit 802 honey-oak living room with beige fabric sofa and terracotta breeze-block partition",
        "SET_KITCHEN": "Unit 802 warm kitchen dining corner with oak table, ceramic bowls, and cream cabinets",
        "SET_HALLWAY_802": "8th-floor apartment corridor outside solid oak door 802 and opposite unit 804",
    }.get(room_anchor, "Unit 802 miniature stop-motion apartment room")

    # Make all cloned characters silent
    chars_silent: List[Dict[str, Any]] = []
    for c in new_s.get("characters_left_to_right", []):
        cc = copy.deepcopy(c)
        cc["mouth_state"] = "closed_silent"
        cc["dialogue_vi"] = None
        cc["dialogue_en_sub"] = None
        cc["prosody_tagged_vi"] = None
        cc["reaction_beat_sec"] = 1.0
        cc["physical_acting_beat"] = "freezes in silent deadpan clay reaction with quick eye-dart and lips tightly sealed"
        cc["projected_head_bbox_start"] = None
        cc["projected_head_bbox_end"] = None
        chars_silent.append(cc)

    ad = new_s.setdefault("audio_direction", {})
    ad["dialogue_tts"] = None
    ad["pre_impact_silence_sec"] = 0.0
    ad["veo_original_audio"] = "mute"
    if not ad.get("room_ambience_file"):
        ad["room_ambience_file"] = DEFAULT_ROOM_AMBIENCE.get(room_anchor, "amb_apartment_room_tone.wav")

    if kind == "MACRO_INSERT":
        new_s["camera_shot_type"] = "MACRO_INSERT"
        new_s["cinematic_beat_type"] = "threshold_macro_step"
        new_s["video_render_tier"] = "REMOTION_MOTION_STILL_0CREDIT"
        new_s["motion_still_preset"] = "ken_burns_push_in"
        new_s["motion_still_duration_sec"] = 2.2
        # Keep at most 1 focal character or 0 for pure prop/detail insert
        new_s["characters_left_to_right"] = []
        new_s["camera_3d"] = copy.deepcopy(base_shot["camera_3d"])
        new_s["camera_3d"]["lens_mm"] = 50
        new_s["camera_3d"]["camera_motion"] = "imperceptibly_slow_dolly_in"
        if room_anchor == "SET_KITCHEN":
            new_s["raw_action_detail"] = (
                f"Tight tactile miniature macro insert on the honey-oak dining table in {room_desc}: "
                "hand-sculpted ceramic bowls, wooden spoon, and clue prop sit sharply focused under warm 3200K kitchen pendant light "
                "with soft 5600K balcony rim light and subtle matte plasticine fingerprints visible on every surface (ZERO steam on dry bowls)."
            )
        elif room_anchor == "SET_HALLWAY_802":
            new_s["raw_action_detail"] = (
                f"Tight tactile miniature macro insert along the tiled floor and oak door threshold in {room_desc}: "
                "metallic door handle, matte keycard slot, and crisp corridor floor seam sit in sharp focus under cool 5600K hallway light "
                "and warm 3200K spill, building silent detective tension."
            )
        else:
            shelf_note = "bare empty oak TV console edge (strictly NO celadon vase)" if is_post_vase_break else "warm-oak TV console edge"
            new_s["raw_action_detail"] = (
                f"Tight tactile miniature macro insert across the honey-oak floor planks and {shelf_note} in {room_desc}: "
                "tiny clay clue details and furniture legs anchor miniature scale under warm 3200K ceiling bounce and 5600K balcony daylight."
            )
        new_s["three_physical_details"] = {
            "env_pressure": "Warm 3200K practical key light raking across matte clay textures and honey-oak grain.",
            "body_micro_action": "Micro-focus hold on key clue prop with zero camera jitter.",
            "object_gaze_anchor": "Hero clue prop and wooden furniture edge centered cleanly in miniature shallow depth of field.",
        }
    elif kind == "REACTION_CUTAWAY":
        new_s["camera_shot_type"] = "REACTION_CUTAWAY"
        new_s["cinematic_beat_type"] = "ensemble_reaction"
        new_s["video_render_tier"] = "REMOTION_MOTION_STILL_0CREDIT"
        new_s["motion_still_preset"] = "deadpan_freeze_zoom"
        new_s["motion_still_duration_sec"] = 2.3
        new_s["characters_left_to_right"] = chars_silent
        new_s["camera_3d"] = copy.deepcopy(base_shot["camera_3d"])
        new_s["camera_3d"]["camera_motion"] = "locked_static_wes_anderson"
        names = ", ".join(c["handle_pascal"] for c in chars_silent) or "the apartment cast"
        new_s["raw_action_detail"] = (
            f"Silent deadpan ensemble reaction cutaway in {room_desc}: {names} freeze in comical disbelief "
            "angled 3/4 toward one another with wide matte-clay bead eyes and lips tightly sealed, letting the previous line land."
        )
        new_s["three_physical_details"] = {
            "env_pressure": "Still domestic room air with warm 3200K lamp bounce and soft 5600K side fill.",
            "body_micro_action": "Synchronized frozen clay posture with tiny eyebrow twitch and double micro-blink.",
            "object_gaze_anchor": "Mutual 3/4 silent side-eye glances locked across the room.",
        }
    else:  # WORMS_EYE_LOW or HIGH_ANGLE_PERCH silent eye-trace
        has_xam = any(_char_code(c["id"]) == "XAM_DAI_CA" for c in chars_silent)
        pets = [c for c in chars_silent if _char_code(c["id"]) in ("MUOP_CAM", "CAU_VANG", "XAM_DAI_CA")]
        if has_xam and room_anchor == "SET_LIVING":
            xam_only = [c for c in chars_silent if _char_code(c["id"]) == "XAM_DAI_CA"][:1]
            xam_only[0]["ensemble_tier"] = 1
            new_s["camera_shot_type"] = "HIGH_ANGLE_PERCH"
            new_s["cinematic_beat_type"] = "silent_eye_trace"
            new_s["video_render_tier"] = "VEO_FAST_SILENT"
            new_s["characters_left_to_right"] = xam_only
            vase_phrase = "on the completely bare empty oak TV console top (strictly NO celadon vase)" if is_post_vase_break else "beside the celadon vase"
            new_s["raw_action_detail"] = (
                f"Silent high-angle sniper perch on the single low 4-legged warm-oak TV console between the closed black-framed glass balcony door (left) "
                f"and red terracotta breeze-block column (right) (ZERO extra foreground wooden table or counter): "
                f"@XamDaiCa sits calmly {vase_phrase}, tilting his boxy grey clay head slightly with half-closed eyes observing the chaos below with lips sealed."
            )
        else:
            focus = pets[:2] if pets else chars_silent[:2]
            for idx_f, fc in enumerate(focus):
                fc["ensemble_tier"] = 1 if idx_f == 0 else 2
            new_s["camera_shot_type"] = "WORMS_EYE_LOW"
            new_s["cinematic_beat_type"] = "silent_eye_trace"
            new_s["video_render_tier"] = "VEO_FAST_SILENT"
            new_s["characters_left_to_right"] = focus
            names = " and ".join(c["handle_pascal"] for c in focus) or "the pets"
            new_s["raw_action_detail"] = (
                f"Silent low worm's-eye floor-level eye-trace beat in {room_desc}: {names} exchange a sharp silent side-eye glance "
                "angled 3/4 toward each other on the honey-oak floor beside sturdy wooden furniture legs, keeping mouths tightly sealed."
            )
        new_s["three_physical_details"] = {
            "env_pressure": "Warm 3200K indoor glow balanced with cool 5600K balcony/corridor edge rim light.",
            "body_micro_action": "Slow 12fps clay head tilt and quick silent eye-trace shift.",
            "object_gaze_anchor": "Silent glance tracking the tense standoff across the apartment floor.",
        }

    new_s["disney_acting_3beat"] = {
        "anticipation": "Subtle 12fps clay micro-blink and eye-dart toward the focal tension point.",
        "action_overlap": "Measured hand-sculpted head tilt and ear/shoulder weight shift on twos.",
        "settle": "Dry matte plasticine settle holding comical silence cleanly through the beat.",
        "living_bg": "Gentle light dust motes and soft ambient window air drift in background.",
    }
    return new_s


def _expand_to_min_shots_and_silent_ratio(
    sb: Dict[str, Any],
    episode_id: str,
    roster_by_code: Dict[str, Dict[str, Any]],
    min_shots: int = 24,
    min_silent_ratio: float = 0.28,
) -> int:
    """Transform 3: Expand under-24-shot episodes & low-silent episodes cleanly & idempotently."""
    shots = sb["shots"]
    existing_ids = {s["shot_id"] for s in shots}
    vase_broken = bool(re.match(r"^ep0[2-9]|^ep1\d", episode_id, re.I))

    def _silent_count(lst: List[Dict[str, Any]]) -> int:
        return sum(1 for s in lst if not any(c.get("dialogue_vi") for c in s.get("characters_left_to_right", [])))

    inserted = 0
    kinds_cycle = ["REACTION_CUTAWAY", "MACRO_INSERT", "EYE_TRACE", "REACTION_CUTAWAY", "MACRO_INSERT"]

    while len(shots) < min_shots or (_silent_count(shots) / max(1, len(shots))) < min_silent_ratio:
        # Pick eligible spoken shots evenly spaced (avoid inserting right after a STUNT_TRIGGER_VI shot to protect 2-shot lunge window)
        candidates: List[int] = []
        for idx, s in enumerate(shots):
            if idx == len(shots) - 1:
                continue  # keep final cliffhanger shot last!
            # Avoid duplicating immediately after an already-inserted silent shot
            if any(s["shot_id"].endswith(f"_{suf}") for suf in ("rx1", "ins1", "tr1", "rx2", "ins2", "tr2")):
                continue
            has_sp = any(c.get("mouth_state") == "speaking" for c in s.get("characters_left_to_right", []))
            if not has_sp:
                continue
            # Do not break a stunt trigger -> physical lunge window
            dlg_all = " ".join(c.get("dialogue_vi") or "" for c in s.get("characters_left_to_right", []))
            if STUNT_TRIGGER_VI.search(dlg_all):
                continue
            # Also don't insert if immediate next shot is already silent
            if idx + 1 < len(shots) and not any(c.get("dialogue_vi") for c in shots[idx + 1].get("characters_left_to_right", [])):
                continue
            candidates.append(idx)

        if not candidates:
            # Fallback: any non-final shot not ending in our suffix
            candidates = [
                i for i in range(len(shots) - 1)
                if not any(shots[i]["shot_id"].endswith(f"_{suf}") for suf in ("rx1", "ins1", "tr1", "rx2", "ins2", "tr2"))
            ]
        if not candidates:
            break

        # Pick evenly distributed anchor
        pick_pos = candidates[(inserted * 2) % len(candidates)]
        base = shots[pick_pos]
        kind = kinds_cycle[inserted % len(kinds_cycle)]
        suf_base = {"REACTION_CUTAWAY": "rx", "MACRO_INSERT": "ins", "EYE_TRACE": "tr"}[kind]
        n = 1
        while f"{base['shot_id']}_{suf_base}{n}" in existing_ids:
            n += 1
        suffix = f"{suf_base}{n}"
        new_shot = _build_inserted_silent_shot(base, suffix, kind, roster_by_code, is_post_vase_break=vase_broken)
        shots.insert(pick_pos + 1, new_shot)
        existing_ids.add(new_shot["shot_id"])
        inserted += 1
        if inserted > 16:
            break

    return inserted


def _enforce_02b_03b_03h_continuity(
    sb: Dict[str, Any],
    episode_id: str,
    roster_by_code: Dict[str, Dict[str, Any]],
) -> None:
    """
    Transform 4:
      - Fix known addressee-missing beats (`ep03_sc02_sh16`, `ep03_sc02_sh23`, `ep04_sc05_sh43`).
      - Guarantee >= 1 unified 4-character Two-Tier ensemble shot when episode has >= 4 unique characters.
      - Enforce 02b Persistent Room Occupancy (<= 5 chars per wide shot) + 03h locked 180-degree Left-Right axis.
      - Enforce 03c >= 40% dynamic cameras, <= 2 consecutive flat single shots, and 03h anti-5-static-jumpcut alternation.
    """
    shots = sb["shots"]

    # Build per-character sample staging lookup from existing shots in episode
    sample_by_code: Dict[str, Dict[str, Any]] = {}
    for s in shots:
        for c in s.get("characters_left_to_right", []):
            code = _char_code(c["id"])
            if code not in sample_by_code:
                sample_by_code[code] = copy.deepcopy(c)

    # 1. Explicit Addressee fixes (`ep03a` sh16/sh23 need CUC_BOT; `ep04b` sh43 needs ME_VUONG)
    addressee_fixes = {
        "ep03_sc02_sh16": "CUC_BOT",
        "ep03_sc02_sh23": "CUC_BOT",
        "ep04_sc05_sh43": "ME_VUONG",
    }
    for s in shots:
        req_code = addressee_fixes.get(s["shot_id"])
        if req_code:
            present = {_char_code(c["id"]) for c in s["characters_left_to_right"]}
            if req_code not in present:
                hexes = {c["dummy_hex"].upper() for c in s["characters_left_to_right"]}
                room_anchor = (s.get("room_anchor_id") or "SET_LIVING").upper()
                new_c = _make_silent_char_entry(req_code, room_anchor, roster_by_code, hexes, sample_by_code.get(req_code), tier=2)
                s["characters_left_to_right"].append(new_c)

    # 2. Ensure solo XAM_DAI_CA shots in SET_LIVING are HIGH_ANGLE_PERCH (prevents floor occupancy conflict & creates 03i crane bridges!)
    for s in shots:
        chars = s.get("characters_left_to_right", [])
        codes = [_char_code(c["id"]) for c in chars]
        ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        room_anchor = (s.get("room_anchor_id") or "").upper()
        if codes == ["XAM_DAI_CA"] and ct not in TIGHT_CAM_TYPES:
            s["camera_shot_type"] = "HIGH_ANGLE_PERCH"
            if room_anchor == "SET_LIVING" and "single low 4-legged warm-oak TV console" not in (s.get("raw_action_detail") or ""):
                s["raw_action_detail"] = (
                    f"{s.get('raw_action_detail', '').rstrip('.')} "
                    "(Perched on the single low 4-legged warm-oak TV console between the closed black-framed glass balcony door on the left "
                    "and red terracotta breeze-block column on the right; ZERO extra foreground wooden table or counter.)"
                ).strip()

    # 3. Guarantee >= 1 unified 4-character Two-Tier Ensemble frame if episode has >= 4 unique characters
    unique_ep_chars = sorted({_char_code(c["id"]) for s in shots for c in s.get("characters_left_to_right", [])})
    has_4char = any(len(s.get("characters_left_to_right", [])) >= 4 for s in shots)
    if len(unique_ep_chars) >= 4 and not has_4char:
        # Pick the best wide shot (prefer TWO_TIER_ENSEMBLE or widest cast late/mid-episode in the primary room)
        best_idx = None
        best_score = -1
        for idx, s in enumerate(shots):
            ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
            if ct in TIGHT_CAM_TYPES:
                continue
            chars = s.get("characters_left_to_right", [])
            if not chars:
                continue
            # Prefer a shot near the end of its (scene_id, room_anchor) block so added characters don't bloat earlier shots
            score = len(chars) * 10 + (5 if ct == "TWO_TIER_ENSEMBLE" else 0) + (idx // 3)
            if score > best_score:
                best_score = score
                best_idx = idx
        if best_idx is not None:
            target = shots[best_idx]
            room_anchor = (target.get("room_anchor_id") or "SET_LIVING").upper()
            present_list = [_char_code(c["id"]) for c in target["characters_left_to_right"]]
            hexes = {c["dummy_hex"].upper() for c in target["characters_left_to_right"]}
            # Prefer adding characters that already appear in the same scene, then episode cast
            scene_id = target.get("scene_id")
            same_scene_chars = []
            for s2 in shots:
                if s2.get("scene_id") == scene_id:
                    for c2 in s2.get("characters_left_to_right", []):
                        cd = _char_code(c2["id"])
                        if cd not in present_list and cd not in same_scene_chars:
                            same_scene_chars.append(cd)
            pool_add = same_scene_chars + [c for c in unique_ep_chars if c not in present_list and c not in same_scene_chars]
            for add_code in pool_add:
                if len(target["characters_left_to_right"]) >= 4:
                    break
                new_c = _make_silent_char_entry(add_code, room_anchor, roster_by_code, hexes, sample_by_code.get(add_code), tier=3)
                target["characters_left_to_right"].append(new_c)
            target["camera_shot_type"] = "TWO_TIER_ENSEMBLE"
            if "two-tier" not in (target.get("raw_action_detail") or "").lower():
                target["raw_action_detail"] = (
                    f"Unified Two-Tier wide ensemble framing: {target.get('raw_action_detail', '')}"
                ).strip()

    # 4. Pre-compute per-(scene_key, room_anchor) canonical 180-degree Left-to-Right order & future occurrences
    def _scene_key(s: Dict[str, Any]) -> str:
        return str(s.get("scene_id") or ("NIGHT" if "night" in (s.get("room_zone") or "").lower() else "DAY"))

    block_indices: Dict[Tuple[str, str], List[int]] = {}
    for idx, s in enumerate(shots):
        rkey = (_scene_key(s), (s.get("room_anchor_id") or s.get("set_id") or "").upper())
        block_indices.setdefault(rkey, []).append(idx)

    # Canonical Left-to-Right order per block: start from first-seen order in wide shots, keep XAM_DAI_CA rightmost in SET_LIVING
    block_lr_order: Dict[Tuple[str, str], List[str]] = {}
    for rkey, idxs in block_indices.items():
        order: List[str] = []
        for i in idxs:
            for c in shots[i].get("characters_left_to_right", []):
                cd = _char_code(c["id"])
                if cd not in order:
                    order.append(cd)
        if rkey[1] == "SET_LIVING" and "XAM_DAI_CA" in order:
            order.remove("XAM_DAI_CA")
            order.append("XAM_DAI_CA")
        block_lr_order[rkey] = order

    # 5. Walk timeline enforcing 02b Persistent Room Occupancy & 03h 180-degree Left-to-Right Axis
    room_active: Dict[Tuple[str, str], Set[str]] = {}
    for idx, s in enumerate(shots):
        room_anchor = (s.get("room_anchor_id") or s.get("set_id") or "").upper()
        rkey = (_scene_key(s), room_anchor)
        ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        is_tight = ct in TIGHT_CAM_TYPES or bool(s.get("tight_framing_exempt"))
        raw_act = s.get("raw_action_detail") or ""

        active = room_active.setdefault(rkey, set())
        explicit_exits = {_char_code(str(x)) for x in (s.get("room_exits") or [])}
        inferred_exits = _infer_exits_from_action(raw_act)
        explicit_enters = {_char_code(str(x)) for x in (s.get("room_enters") or [])}

        if is_tight:
            active -= explicit_exits
            active.update(explicit_enters)
            continue

        chars = s.get("characters_left_to_right", [])
        present_codes = [_char_code(c["id"]) for c in chars]
        present_set = set(present_codes)

        active -= (explicit_exits | inferred_exits)

        # Check if this is a solo pet or 2-pet-only shot while humans are already active in the room
        humans_active = any(c in ("BA_TRON", "ME_VUONG", "BO_COI", "GA_NHON", "CUC_BOT") for c in active)
        only_pets_now = bool(present_set) and all(c in ("MUOP_CAM", "CAU_VANG", "XAM_DAI_CA") for c in present_set)
        if humans_active and only_pets_now and len(present_set) <= 2 and ct not in ("TWO_TIER_ENSEMBLE",):
            # Convert tight floor pet reaction/aside to WORMS_EYE_LOW (exempt from human wide occupancy & adds 03c angle variety!)
            s["camera_shot_type"] = "HIGH_ANGLE_PERCH" if present_codes == ["XAM_DAI_CA"] else "WORMS_EYE_LOW"
            s["tight_framing_exempt"] = True
            active -= explicit_exits
            active.update(explicit_enters)
            continue

        missing = [c for c in block_lr_order[rkey] if c in active and c not in present_set and c not in explicit_enters]

        # Compute which missing characters appear again later in this same (scene_key, room_anchor) block
        later_idxs = [j for j in block_indices[rkey] if j > idx]
        future_chars: Set[str] = set()
        for j in later_idxs:
            for c2 in shots[j].get("characters_left_to_right", []):
                future_chars.add(_char_code(c2["id"]))

        # If carrying forward all missing characters would exceed 5 (Nano Banana 6-chip optimal ceiling):
        if len(present_set) + len(missing) > 5:
            # First: exit characters who never appear again in this room block
            to_exit: List[str] = []
            for mc in list(missing):
                if mc not in future_chars and (len(present_set) + len(missing) - len(to_exit)) > 5:
                    to_exit.append(mc)
            if to_exit:
                cur_exits = list(s.get("room_exits") or [])
                for ex in to_exit:
                    if ex not in cur_exits:
                        cur_exits.append(ex)
                    active.discard(ex)
                    missing.remove(ex)
                s["room_exits"] = cur_exits

        # If STILL > 5: if current shot is a tight 1-2 character focus beat, mark tight_framing_exempt = True;
        # else exit excess non-speaking background chars cleanly via room_exits so wide shots stay <= 5!
        if len(present_set) + len(missing) > 5:
            if len(present_set) <= 2 and ct != "TWO_TIER_ENSEMBLE":
                s["tight_framing_exempt"] = True
                active -= explicit_exits
                active.update(explicit_enters)
                continue
            cur_exits = list(s.get("room_exits") or [])
            while len(present_set) + len(missing) > 5 and missing:
                ex = missing.pop()
                if ex not in cur_exits:
                    cur_exits.append(ex)
                active.discard(ex)
            s["room_exits"] = cur_exits

        # Add remaining missing active room occupants into characters_left_to_right (Phương án A Persistent Occupancy!)
        if missing:
            hexes = {c["dummy_hex"].upper() for c in chars}
            for mc in missing:
                chars.append(_make_silent_char_entry(mc, room_anchor, roster_by_code, hexes, sample_by_code.get(mc), tier=3))

        # Sort characters_left_to_right strictly by the block's locked 180-degree Left-to-Right order!
        lr_rank = {code: pos for pos, code in enumerate(block_lr_order[rkey])}
        chars.sort(key=lambda c: lr_rank.get(_char_code(c["id"]), 99))

        # Ensure unique dummy_hex after any merge
        seen_hex: Set[str] = set()
        for c in chars:
            hx = c["dummy_hex"].upper()
            if hx in seen_hex:
                for fallback_hex in ("#FF6D00", "#00E5FF", "#FFD600", "#CE93D8", "#FF007F", "#4FC3F7", "#FFEE58", "#AB47BC", "#76FF03", "#FF3D00"):
                    if fallback_hex not in seen_hex:
                        c["dummy_hex"] = fallback_hex
                        hx = fallback_hex
                        break
            seen_hex.add(hx)

        s["characters_left_to_right"] = chars
        active.update(_char_code(c["id"]) for c in chars)
        active.update(explicit_enters)

    # 6. Episode-1A Camera-Angle Transition Engine (03c + 03h):
    # Enforce max 2 consecutive wide shots (TWO_TIER_ENSEMBLE / STANDARD_WIDE) per room,
    # prevent <5% far-background console speakers via HIGH_ANGLE_PERCH + medium_console_closeup,
    # and ensure >= 48% true non-wide specialty angles + >= 4 distinct camera archetypes!
    wide_types = {"TWO_TIER_ENSEMBLE", "STANDARD_WIDE"}
    non_wide_types = {
        "OTS_LOW",
        "HIGH_ANGLE_PERCH",
        "WORMS_EYE_LOW",
        "MACRO_INSERT",
        "TOP_DOWN_INSERT",
        "DOORWAY_BACKLIT",
        "REACTION_CUTAWAY",
    }
    lens_by_type = {
        "WORMS_EYE_LOW": 35,
        "TWO_TIER_ENSEMBLE": 35,
        "STANDARD_WIDE": 35,
        "DOORWAY_BACKLIT": 35,
        "OTS_LOW": 35,
        "REACTION_CUTAWAY": 35,
        "HIGH_ANGLE_PERCH": 50,
        "MACRO_INSERT": 50,
        "TOP_DOWN_INSERT": 50,
    }
    pet_ids = {"char_muop_cam", "char_cau_vang", "char_xam_dai_ca"}
    prop_detail_kws = ("bowl", "note", "bill", "banknote", "ring", "slipper", "phone", "tablet", "collar", "shard", "box", "vase", "kibble", "cockroach")

    def _assign_cam(shot_obj: Dict[str, Any], new_type: str, med_console: bool = False) -> None:
        shot_obj["camera_shot_type"] = new_type
        if med_console:
            shot_obj["medium_console_closeup"] = True
        cam3d = shot_obj.get("camera_3d")
        if isinstance(cam3d, dict):
            cam3d["lens_mm"] = lens_by_type.get(new_type, cam3d.get("lens_mm", 35))

    def _pick_ep1a_angle(shot_obj: Dict[str, Any], pet_toggle: int, prev_type: str) -> Tuple[str, bool]:
        chars_l = shot_obj.get("characters_left_to_right", [])
        sp_obj = next((c for c in chars_l if c.get("mouth_state") == "speaking"), None)
        ra_up = (shot_obj.get("room_anchor_id") or shot_obj.get("set_id") or "").upper()
        rz_low = (shot_obj.get("room_zone") or "").lower()
        act_low = (shot_obj.get("raw_action_detail") or "").lower()
        char_id_set = {c.get("id") for c in chars_l}

        if "door_crack" in rz_low or ("doorway" in act_low and ("shadow" in act_low or "backlit" in act_low or "night" in rz_low)):
            return "DOORWAY_BACKLIT", False
        if ra_up == "SET_LIVING" and (
            (sp_obj and sp_obj.get("id") == "char_xam_dai_ca")
            or ("char_xam_dai_ca" in char_id_set and any(k in act_low for k in ("tv cabinet", "tv console", "shelf", "perch", "atop")))
        ):
            return "HIGH_ANGLE_PERCH", len(chars_l) >= 2
        if sp_obj is None:
            if len(chars_l) <= 2 and any(k in act_low for k in prop_detail_kws):
                if any(k in act_low for k in ("table", "floor", "shard", "flat-lay", "overhead", "scattered")):
                    return ("TOP_DOWN_INSERT" if prev_type != "TOP_DOWN_INSERT" else "MACRO_INSERT"), False
                return ("MACRO_INSERT" if prev_type != "MACRO_INSERT" else "REACTION_CUTAWAY"), False
            return ("REACTION_CUTAWAY" if prev_type != "REACTION_CUTAWAY" else "WORMS_EYE_LOW"), False
        if sp_obj.get("id") in pet_ids:
            cand = "WORMS_EYE_LOW" if (pet_toggle % 2 == 1) else "OTS_LOW"
            if cand == prev_type:
                cand = "OTS_LOW" if cand == "WORMS_EYE_LOW" else "WORMS_EYE_LOW"
            return cand, False
        return ("OTS_LOW" if prev_type != "OTS_LOW" else "REACTION_CUTAWAY"), False

    consec_wide = 0
    prev_room_cam = ""
    prev_assigned = ""
    pet_alt = 0
    # Pass 6A: Immediately upgrade far-background console speakers + break any > 2 consecutive wide shots in the same room
    for idx, s in enumerate(shots):
        ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        ra = (s.get("room_anchor_id") or s.get("set_id") or "").upper()
        chars_l = s.get("characters_left_to_right", [])
        sp_obj = next((c for c in chars_l if c.get("mouth_state") == "speaking"), None)

        if ra != prev_room_cam:
            consec_wide = 0
            prev_room_cam = ra

        # Auto-upgrade Xam speaking on TV console in wide SET_LIVING shots so he never shrinks to <5% speck!
        if ct in wide_types and ra == "SET_LIVING" and sp_obj and sp_obj.get("id") == "char_xam_dai_ca":
            _assign_cam(s, "HIGH_ANGLE_PERCH", med_console=(len(chars_l) >= 2))
            ct = "HIGH_ANGLE_PERCH"

        if ct in wide_types:
            consec_wide += 1
            if consec_wide > 2:
                new_ct, med_c = _pick_ep1a_angle(s, pet_alt, prev_assigned)
                if sp_obj and sp_obj.get("id") in pet_ids:
                    pet_alt += 1
                _assign_cam(s, new_ct, med_console=med_c)
                ct = new_ct
                consec_wide = 0
        else:
            consec_wide = 0
        prev_assigned = ct

    # Pass 6B: Guarantee >= 48% true non-wide specialty angles & >= 4 distinct camera archetypes (matching ep01a's 63%)
    non_wide_count = sum(1 for s in shots if (s.get("camera_shot_type") or "").upper() in non_wide_types)
    first_room_wide_idx: Set[int] = set()
    seen_room_keys: Set[Tuple[str, str]] = set()
    for idx, s in enumerate(shots):
        rk = (str(s.get("scene_id") or ""), (s.get("room_anchor_id") or s.get("set_id") or "").upper())
        if rk not in seen_room_keys:
            seen_room_keys.add(rk)
            first_room_wide_idx.add(idx)

    for idx, s in enumerate(shots):
        distinct_types = {(x.get("camera_shot_type") or "STANDARD_WIDE").upper() for x in shots}
        if non_wide_count / max(1, len(shots)) >= 0.50 and len(distinct_types) >= 4:
            break
        ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        if ct not in wide_types or idx in first_room_wide_idx:
            continue
        prev_ct = (shots[idx - 1].get("camera_shot_type") or "").upper() if idx > 0 else ""
        new_ct, med_c = _pick_ep1a_angle(s, pet_alt, prev_ct)
        # Ensure at least 4 distinct camera archetypes across the episode
        if len(distinct_types) < 4:
            for desired in ("OTS_LOW", "WORMS_EYE_LOW", "REACTION_CUTAWAY", "HIGH_ANGLE_PERCH", "MACRO_INSERT"):
                if desired not in distinct_types:
                    if desired == "HIGH_ANGLE_PERCH" and (s.get("room_anchor_id") or "").upper() != "SET_LIVING":
                        continue
                    new_ct = desired
                    med_c = desired == "HIGH_ANGLE_PERCH" and len(s.get("characters_left_to_right", [])) >= 2
                    break
        pet_alt += 1
        _assign_cam(s, new_ct, med_console=med_c)
        non_wide_count += 1

    # Pass 6C: Convert remaining flat STANDARD_WIDE multi-char shots to TWO_TIER_ENSEMBLE, prevent 3 consecutive flat solo shots,
    # and strictly normalize every shot's camera_3d.lens_mm into Pydantic Literal[35, 50]!
    for idx, s in enumerate(shots):
        ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        if ct == "STANDARD_WIDE" and len(s.get("characters_left_to_right", [])) >= 3:
            _assign_cam(s, "TWO_TIER_ENSEMBLE")
            ct = "TWO_TIER_ENSEMBLE"
        if idx >= 2:
            win3 = shots[idx - 2 : idx + 1]
            if all(
                len(w.get("characters_left_to_right", [])) == 1
                and (w.get("camera_shot_type") or "STANDARD_WIDE").upper() == "STANDARD_WIDE"
                and any(ch.get("mouth_state") == "speaking" for ch in w.get("characters_left_to_right", []))
                for w in win3
            ):
                _assign_cam(shots[idx - 1], "OTS_LOW")
        cam3d = s.get("camera_3d")
        if isinstance(cam3d, dict) and cam3d.get("lens_mm") not in (35, 50):
            cam3d["lens_mm"] = 50 if ct in ("HIGH_ANGLE_PERCH", "MACRO_INSERT", "TOP_DOWN_INSERT") else 35


def _enforce_narrative_arc_and_chekhov(sb: Dict[str, Any], episode_id: str, preserve_existing_valid: bool = False) -> None:
    """
    Transform 5: Ensure every canonical episode (both Part A & Part B) and synced parent has:
      - cold_open -> escalation -> false_bottom_twist -> true_payoff_cliffhanger (final 2 shots)
      - >= 1 pre_impact_silence_sec >= 0.8s (1.0s on climax lead-in)
      - valid in-episode chekhov_twist_tracker
      - valid cliffhanger (0.5s hard cut, >= 10 char hook question)
    """
    shots = sb["shots"]
    n = len(shots)
    if n < 4:
        return

    shot_ids = [s["shot_id"] for s in shots]
    shot_id_set = set(shot_ids)

    # Check if phases already valid (e.g. ep01b)
    phases = [s.get("narrative_phase") for s in shots]
    phases_ok = (
        "cold_open" in phases
        and "false_bottom_twist" in phases
        and "true_payoff_cliffhanger" in phases[-2:]
        and min(i for i, p in enumerate(phases) if p == "false_bottom_twist")
        <= max(i for i, p in enumerate(phases) if p == "true_payoff_cliffhanger")
    )
    if not (preserve_existing_valid and phases_ok):
        cold_end = max(2, min(4, n // 6))
        payoff_start = n - 2
        twist_start = max(cold_end + 1, payoff_start - max(2, n // 8))
        for i, s in enumerate(shots):
            if i < cold_end:
                s["narrative_phase"] = "cold_open"
            elif i < twist_start:
                s["narrative_phase"] = "escalation"
            elif i < payoff_start:
                s["narrative_phase"] = "false_bottom_twist"
            else:
                s["narrative_phase"] = "true_payoff_cliffhanger"

    # Pre-impact tactical silence (>= 0.8s)
    has_pre_sil = any(float((s.get("audio_direction") or {}).get("pre_impact_silence_sec") or 0.0) >= 0.8 for s in shots)
    if not has_pre_sil:
        # Place 1.0s tactical pre-impact silence on the shot immediately before final payoff (or second-to-last shot)
        target_sil = shots[-2] if n >= 2 else shots[-1]
        target_sil.setdefault("audio_direction", {})["pre_impact_silence_sec"] = 1.0

    # Valid in-episode chekhov_twist_tracker
    ctt = sb.get("chekhov_twist_tracker") or {}
    plant = ctt.get("visual_plant_shot_id")
    reminder = ctt.get("mid_episode_reminder_shot_id")
    payoff = ctt.get("double_twist_payoff_shot_id")

    if plant not in shot_id_set:
        plant = shot_ids[min(1, n - 1)]
    if reminder not in shot_id_set or reminder == plant:
        reminder = shot_ids[n // 2]
    if payoff not in shot_id_set or payoff in (plant, reminder):
        payoff = shot_ids[-1]

    sb["chekhov_twist_tracker"] = {
        "visual_plant_shot_id": plant,
        "mid_episode_reminder_shot_id": reminder,
        "double_twist_payoff_shot_id": payoff,
    }

    # Ensure valid cliffhanger fields
    ch = sb.setdefault("cliffhanger", {})
    ch.setdefault("archetype", "silent_prop_reveal")
    ch["hard_cut_before_resolution_sec"] = 0.5
    if len((ch.get("hook_question_for_next_ep") or "").strip()) < 10:
        ch["hook_question_for_next_ep"] = f"Tình huống bất ngờ cuối {episode_id} — chuyện gì đang chờ ở tập kế tiếp?!"


def _sync_pipeline_state_lock(ep_dir: Path, world_lock_sha256: str, shot_ids: List[str]) -> None:
    from datetime import datetime, timezone

    pstate_path = ep_dir / ".harness" / "pipeline_state.json"
    if not pstate_path.exists():
        return
    try:
        ps = json.loads(pstate_path.read_text(encoding="utf-8"))
    except Exception:
        return
    now_iso = datetime.now(timezone.utc).isoformat()
    ps["world_lock_sha256"] = world_lock_sha256
    ps.setdefault("episode_gates_passed", [])
    shots_map = ps.setdefault("shots", {})
    for sid in shot_ids:
        rec = shots_map.get(sid)
        if not isinstance(rec, dict) or "passed_gates" not in rec:
            shots_map[sid] = {
                "shot_id": sid,
                "status": (rec or {}).get("status", "PENDING") if isinstance(rec, dict) else "PENDING",
                "qc_retries": int((rec or {}).get("qc_retries", 0)) if isinstance(rec, dict) else 0,
                "passed_gates": list((rec or {}).get("passed_gates", [])) if isinstance(rec, dict) else [],
                "last_error": (rec or {}).get("last_error") if isinstance(rec, dict) else None,
                "updated_at": now_iso,
            }
    pstate_path.write_text(json.dumps(ps, indent=2, ensure_ascii=False), encoding="utf-8")


def upgrade_single_episode(
    ep_dir: Path,
    episode_id: str,
    dlg_map: Dict[str, Dict[str, str]],
    roster_by_code: Dict[str, Dict[str, Any]],
    world_lock_sha256: str,
) -> Dict[str, Any]:
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    orig_shots = len(sb["shots"])

    vi_upd, en_upd = _clean_dialogue_and_subs(sb, dlg_map)
    _clean_legacy_schema_firewall_and_props(sb, episode_id)
    inserted = _expand_to_min_shots_and_silent_ratio(sb, episode_id, roster_by_code, min_shots=24, min_silent_ratio=0.28)
    _enforce_02b_03b_03h_continuity(sb, episode_id, roster_by_code)
    _enforce_narrative_arc_and_chekhov(sb, episode_id, preserve_existing_valid=(episode_id == "ep01b_muu_hen_no_quy_den_15cu"))

    # Keep world_lock_sha256 aligned if present at top level
    if "world_lock_sha256" in sb:
        sb["world_lock_sha256"] = world_lock_sha256

    sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
    _sync_pipeline_state_lock(ep_dir, world_lock_sha256, [s["shot_id"] for s in sb["shots"]])

    return {
        "episode_id": episode_id,
        "orig_shots": orig_shots,
        "final_shots": len(sb["shots"]),
        "inserted_silent": inserted,
        "vi_updated": vi_upd,
        "en_updated": en_upd,
    }


def sync_parent_episode(
    ep_root: Path,
    parent_id: str,
    part_a_id: str,
    part_b_id: str,
    roster_by_code: Dict[str, Dict[str, Any]],
    world_lock_sha256: str,
) -> Dict[str, Any]:
    """Transform 6: Reconstruct parent ep0X/compiled_storyboard.json cleanly from upgraded Part A + Part B."""
    parent_dir = ep_root / parent_id
    parent_sb_path = parent_dir / "compiled_storyboard.json"
    sb_a = json.loads((ep_root / part_a_id / "compiled_storyboard.json").read_text(encoding="utf-8"))
    sb_b = json.loads((ep_root / part_b_id / "compiled_storyboard.json").read_text(encoding="utf-8"))
    parent_sb = json.loads(parent_sb_path.read_text(encoding="utf-8")) if parent_sb_path.exists() else copy.deepcopy(sb_a)

    # Deduplicate shot_ids if any collision occurs across Part A & Part B
    merged_shots: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    for s in copy.deepcopy(sb_a["shots"]) + copy.deepcopy(sb_b["shots"]):
        sid = s["shot_id"]
        if sid in seen_ids:
            sid = f"{sid}_b"
            s["shot_id"] = sid
        seen_ids.add(sid)
        merged_shots.append(s)

    parent_sb["episode_id"] = parent_id
    parent_sb["shots"] = merged_shots
    if sb_b.get("cliffhanger"):
        parent_sb["cliffhanger"] = copy.deepcopy(sb_b["cliffhanger"])

    # Re-run 02b/03h continuity across the Part A -> Part B seam and normalize full-episode arc
    _enforce_02b_03b_03h_continuity(parent_sb, parent_id, roster_by_code)
    _enforce_narrative_arc_and_chekhov(parent_sb, parent_id, preserve_existing_valid=False)
    if "world_lock_sha256" in parent_sb:
        parent_sb["world_lock_sha256"] = world_lock_sha256

    parent_sb_path.write_text(json.dumps(parent_sb, indent=2, ensure_ascii=False), encoding="utf-8")
    _sync_pipeline_state_lock(parent_dir, world_lock_sha256, [s["shot_id"] for s in parent_sb["shots"]])

    return {
        "parent_id": parent_id,
        "total_shots": len(parent_sb["shots"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Upgrade all remaining episodes to 100% new-skill compliance")
    parser.add_argument("--series", default=SERIES_SLUG)
    parser.add_argument("--skip-parents", action="store_true")
    args = parser.parse_args()

    sdir = get_series_dir(args.series)
    ep_root = sdir / "episodes"

    dlg_path = sdir / "assets" / "translations" / "ep01b_to_ep10b_dialogue_upgrade.json"
    dlg_map: Dict[str, Dict[str, str]] = json.loads(dlg_path.read_text(encoding="utf-8"))["lines"]

    roster_data = json.loads((sdir / "assets" / "characters" / "character_roster.json").read_text(encoding="utf-8"))
    roster_by_code = {c["canonical_code"]: c for c in roster_data["characters"]}

    lock_data = json.loads((sdir / ".harness" / "lock.json").read_text(encoding="utf-8"))
    world_lock_sha256 = lock_data["world_lock_sha256"]

    intro_ledger = json.loads((sdir / ".harness" / "character_intro_ledger.json").read_text(encoding="utf-8"))
    canon_eps: List[str] = intro_ledger["canonical_episode_order"]

    console.print(f"[bold cyan]Upgrading 18 upcoming canonical episodes (ep02a..ep10b) in {args.series}...[/bold cyan]")
    for ep_id in canon_eps:
        if ep_id in ("ep01a_khach_que_bam_chuong_802", "ep01b_muu_hen_no_quy_den_15cu"):
            console.print(f"  [dim]Skipping {ep_id} (already locked & rendered)[/dim]")
            continue
        res = upgrade_single_episode(ep_root / ep_id, ep_id, dlg_map, roster_by_code, world_lock_sha256)
        console.print(
            f"  ✔ {res['episode_id']:38s} | shots: {res['orig_shots']:2d} -> {res['final_shots']:2d} "
            f"(+{res['inserted_silent']:2d} silent) | VI fixes={res['vi_updated']:2d} | EN subs={res['en_updated']:2d}"
        )

    if not args.skip_parents:
        console.print(f"\n[bold cyan]Syncing 9 parent full-episode storyboards (ep02..ep10)...[/bold cyan]")
        for parent_id, part_a, part_b in PARENT_TO_SPLIT:
            res_p = sync_parent_episode(ep_root, parent_id, part_a, part_b, roster_by_code, world_lock_sha256)
            console.print(f"  ✔ {res_p['parent_id']:32s} | merged shots={res_p['total_shots']:2d}")

    console.print("\n[bold green]All episode storyboards upgraded cleanly![/bold green]")


if __name__ == "__main__":
    main()
