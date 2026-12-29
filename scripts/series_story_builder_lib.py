"""
Shared Deterministic Series Bible, Asset, Storyboard & Gate 1/1B Builder Library
(`scripts/series_story_builder_lib.py`).

Used by series-specific bootstrapper scripts (`bootstrap_series_*.py`) to emit 100%
Pydantic-validated, Gate-1 (`audit_story_gate.py`), Gate-1B (`01d` anti-spoiler),
and Gate-0 camera-parity compliant 3D Matte-Clay series workspaces WITHOUT generic
placeholder dialogue. All plot beats, characters, props, and Hanoi Northern dialogue
are supplied verbatim by each series bootstrapper.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE_ROOT))

from schemas.python_models import ClueLedger, CompiledStoryboard

WIDE_SHOT_TYPES = {"TWO_TIER_ENSEMBLE", "STANDARD_WIDE"}
DYNAMIC_CAMERA_TYPES = {
    "OTS_LOW",
    "HIGH_ANGLE_PERCH",
    "WORMS_EYE_LOW",
    "MACRO_INSERT",
    "TOP_DOWN_INSERT",
    "DOORWAY_BACKLIT",
    "TWO_TIER_ENSEMBLE",
    "REACTION_CUTAWAY",
}

BANNED_TRANSLATIONESE = [
    "ôi chúa ơi",
    "anh đang đùa tôi đấy à",
    "chết tiệt thật",
    "bình tĩnh nào anh bạn",
    "không thể tin nổi",
    "chúng ta cần nói chuyện",
]

BANNED_SOUTHERN_TRIGGERS = [
    r"\bmá ơi\b",
    r"\btía ơi\b",
    r"\bủa\b",
    r"\bnghen\b",
    r"\bhông\b",
    r"\bdữ vậy\b",
    r"\bdữ thần\b",
    r"\bbả\b",
    r"\bổng\b",
    r"\btui\b",
    r"\btụi bây\b",
    r"\bchời ơi\b",
    r"\bbộ tưởng\b",
    r"\bmập địch\b",
    r"\bcoi kìa\b",
    r"\bcho mà coi\b",
]

VI_STOPWORDS = {
    "là", "và", "của", "có", "không", "đi", "đến", "cho", "với", "từ", "trong",
    "ngoài", "trên", "dưới", "này", "kia", "đó", "đây", "thì", "mà", "như", "rồi",
    "đã", "đang", "sẽ", "cũng", "vẫn", "còn", "lại", "nữa", "thế", "nào", "sao",
    "gì", "ai", "đâu", "ơi", "nhé", "nhá", "nhỉ", "chứ", "đấy", "kìa", "à", "ừ",
    "ờ", "ôi", "úi", "ối", "ơ", "nào", "hết", "cả", "một", "hai", "ba", "bốn",
    "năm", "anh", "em", "chị", "bà", "ông", "bố", "mẹ", "con", "cháu", "bác",
    "cô", "thầy", "bạn", "tôi", "tao", "mày", "mình", "ta", "nó", "hắn", "nhà",
    "làm", "nói", "xem", "nhìn", "ra", "vào", "lên", "xuống", "qua", "về", "bị",
    "được", "phải", "nên", "chỉ", "rất", "quá", "lắm", "hơi", "ngay", "luôn",
    "tự", "vừa", "mới", "chưa", "đừng", "hãy", "cứ", "thôi", "nhưng", "vì", "nếu",
}

DEFAULT_CAMERA_BY_TYPE: Dict[str, Dict[str, Any]] = {
    "TWO_TIER_ENSEMBLE": {
        "pos": [0.0, 1.15, 2.55],
        "lookAt": [0.0, 0.72, -0.65],
        "fov": 40.0,
        "lens_mm": 35,
        "camera_motion": "locked_static_wes_anderson",
    },
    "STANDARD_WIDE": {
        "pos": [0.15, 1.05, 2.40],
        "lookAt": [0.0, 0.68, -0.60],
        "fov": 38.0,
        "lens_mm": 35,
        "camera_motion": "locked_static_wes_anderson",
    },
    "OTS_LOW": {
        "pos": [-0.85, 0.55, 1.35],
        "lookAt": [0.35, 0.48, -0.55],
        "fov": 36.0,
        "lens_mm": 50,
        "camera_motion": "locked_static_wes_anderson",
    },
    "HIGH_ANGLE_PERCH": {
        "pos": [0.95, 1.48, 1.25],
        "lookAt": [-0.15, 0.42, -0.45],
        "fov": 36.0,
        "lens_mm": 50,
        "camera_motion": "imperceptibly_slow_dolly_in",
    },
    "WORMS_EYE_LOW": {
        "pos": [-0.25, 0.24, 1.25],
        "lookAt": [0.05, 0.58, -0.50],
        "fov": 38.0,
        "lens_mm": 35,
        "camera_motion": "locked_static_wes_anderson",
    },
    "MACRO_INSERT": {
        "pos": [0.0, 0.36, 0.65],
        "lookAt": [0.0, 0.28, -0.25],
        "fov": 30.0,
        "lens_mm": 50,
        "camera_motion": "imperceptibly_slow_dolly_in",
    },
    "TOP_DOWN_INSERT": {
        "pos": [0.0, 1.75, 0.10],
        "lookAt": [0.0, 0.45, -0.15],
        "fov": 34.0,
        "lens_mm": 50,
        "camera_motion": "locked_static_wes_anderson",
    },
    "DOORWAY_BACKLIT": {
        "pos": [0.0, 0.52, 1.85],
        "lookAt": [0.0, 0.72, -1.10],
        "fov": 38.0,
        "lens_mm": 35,
        "camera_motion": "smooth_rack_focus_fg_to_bg",
    },
    "REACTION_CUTAWAY": {
        "pos": [0.22, 0.68, 1.10],
        "lookAt": [0.0, 0.62, -0.40],
        "fov": 34.0,
        "lens_mm": 50,
        "camera_motion": "locked_static_wes_anderson",
    },
}


def count_vietnamese_syllables(text: str) -> int:
    cleaned = re.sub(r"[^\w\sÀ-ỹà-ỹ]", " ", text, flags=re.UNICODE)
    return len([t for t in cleaned.split() if t.strip()])


def extract_content_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[^\w\sÀ-ỹà-ỹ]", " ", text.lower(), flags=re.UNICODE)
    return {
        tok
        for tok in cleaned.split()
        if len(tok) >= 2 and tok not in VI_STOPWORDS
    }


def validate_dialogue_line(shot_id: str, speaker_code: str, line_vi: str, line_en: str) -> None:
    syl = count_vietnamese_syllables(line_vi)
    if syl > 20:
        raise ValueError(f"[{shot_id}] {speaker_code} exceeds 20 syllables ({syl}): {line_vi}")
    if syl < 2:
        raise ValueError(f"[{shot_id}] {speaker_code} line too short ({syl}): {line_vi}")
    if not line_en or line_en.strip() == line_vi.strip():
        raise ValueError(f"[{shot_id}] {speaker_code} missing distinct English subtitle: {line_en!r}")

    low = line_vi.lower()
    for pat in BANNED_TRANSLATIONESE:
        if re.search(pat, low):
            raise ValueError(f"[{shot_id}] Banned translationese '{pat}' in: {line_vi}")
    for dpat in BANNED_SOUTHERN_TRIGGERS:
        if re.search(dpat, low) or re.search(dpat, line_en.lower()):
            raise ValueError(f"[{shot_id}] Banned Southern dialect '{dpat}' in: {line_vi}")
    if re.search(r"\bbà cháu\b", low):
        raise ValueError(f"[{shot_id}] Forbidden phrase 'bà cháu' triggers global kinship check: {line_vi}")

    caps_words = [
        w
        for w in line_vi.split()
        if len(re.sub(r"[^\wÀ-ỹ]", "", w, flags=re.UNICODE)) >= 2 and w.isupper()
    ]
    if len(caps_words) >= 4:
        raise ValueError(f"[{shot_id}] Too many ALL-CAPS words ({len(caps_words)}) in: {line_vi}")


def audit_gate1b_and_camera_parity(sb_dict: Dict[str, Any]) -> List[str]:
    """Deterministic Gate 1B ([01d-SPOILER-REDUNDANCY]) + Gate 0 camera parity verifier."""
    errors: List[str] = []
    shots = sb_dict.get("shots", [])
    n_shots = len(shots)

    # 1. Gate 1B anti-spoiler scan per scene
    by_scene: Dict[str, List[Tuple[str, str, set[str]]]] = {}
    for s in shots:
        spoken = [c for c in s.get("characters_left_to_right", []) if c.get("dialogue_vi")]
        if spoken:
            txt = spoken[0]["dialogue_vi"]
            by_scene.setdefault(s["scene_id"], []).append(
                (s["shot_id"], txt, extract_content_tokens(txt))
            )

    for sc_id, turns in by_scene.items():
        for i in range(len(turns)):
            for j in range(i + 1, min(len(turns), i + 6)):
                sid_i, txt_i, tok_i = turns[i]
                sid_j, txt_j, tok_j = turns[j]
                shared = tok_i & tok_j
                denom = max(1, min(len(tok_i), len(tok_j)))
                ratio = len(shared) / denom
                if len(shared) >= 5 and ratio >= 0.35:
                    errors.append(
                        f"[01d-SPOILER-REDUNDANCY] {sc_id} {sid_i} vs {sid_j} share {len(shared)} tokens "
                        f"({ratio:.2f}): {sorted(shared)} | '{txt_i}' <-> '{txt_j}'"
                    )

    # 2. Gate 0 camera parity (max_consec_wide <= 2, non_wide_pct >= 35%, <= 6 chars/shot)
    max_cw, cw, prev_ra = 0, 0, ""
    non_wide = 0
    for s in shots:
        if len(s.get("characters_left_to_right", [])) > 6:
            errors.append(f"[03j] {s['shot_id']} exceeds 6 characters")
        ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        ra = (s.get("room_anchor_id") or "").upper()
        if ra != prev_ra:
            cw = 0
            prev_ra = ra
        if ct in WIDE_SHOT_TYPES:
            cw += 1
            max_cw = max(max_cw, cw)
        else:
            non_wide += 1
            cw = 0

    non_wide_pct = (non_wide / max(1, n_shots)) * 100.0
    if max_cw > 2:
        errors.append(f"[Gate0-Parity] max_consec_wide={max_cw} (> 2)")
    if non_wide_pct < 35.0:
        errors.append(f"[Gate0-Parity] non_wide_pct={non_wide_pct:.1f}% (< 35%)")

    return errors


def _make_placeholder_anchor_png(path: Path, warm_bias: float, cool_bias: float, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 1280, 720
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    b = 142.0 * (1.0 - 0.25 * yy) + 38.0 * cool_bias * xx - 18.0 * warm_bias * (1.0 - xx)
    g = 160.0 * (1.0 - 0.20 * yy) + 12.0 * cool_bias * xx + 12.0 * warm_bias * (1.0 - xx)
    r = 184.0 * (1.0 - 0.18 * yy) - 12.0 * cool_bias * xx + 34.0 * warm_bias * (1.0 - xx)
    img = np.clip(np.stack([b, g, r], axis=-1), 20, 240).astype(np.uint8)
    cv2.putText(img, f"SET ANCHOR: {label}", (36, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (42, 38, 34), 2, cv2.LINE_AA)
    cv2.imwrite(str(path), img)


def _bootstrap_placeholder_cards(
    sdir: Path,
    sets_meta: Dict[str, Dict[str, Any]],
    characters: List[Dict[str, Any]],
    props: List[Dict[str, Any]],
) -> None:
    anchors_dir = sdir / "assets" / "room_anchors"
    for idx, (set_id, smeta) in enumerate(sets_meta.items()):
        warm = 1.05 + 0.08 * (idx % 2)
        cool = 0.80 - 0.10 * (idx % 2)
        _make_placeholder_anchor_png(
            anchors_dir / f"anchor_{set_id.lower()}.png",
            warm,
            cool,
            smeta.get("label_en", set_id),
        )

    chars_dir = sdir / "assets" / "characters"
    for ch in characters:
        hex_c = ch["default_dummy_hex"].lstrip("#")
        rgb = tuple(int(hex_c[i : i + 2], 16) for i in (0, 2, 4))
        bgr = (rgb[2], rgb[1], rgb[0])
        for expr in ch.get("expression_atlas", []):
            p = chars_dir / f"{ch['id']}_{expr}.png"
            if not p.exists():
                card = np.full((512, 512, 3), (236, 231, 223), dtype=np.uint8)
                cv2.circle(card, (256, 236), 126, bgr, -1, cv2.LINE_AA)
                cv2.putText(card, ch["handle_pascal"], (70, 425), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (30, 30, 35), 2)
                cv2.putText(card, expr, (110, 468), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (70, 70, 80), 2)
                cv2.imwrite(str(p), card)

    props_dir = sdir / "assets" / "props"
    for pr in props:
        p = props_dir / f"{pr['prop_id']}.png"
        if not p.exists():
            card = np.full((512, 512, 3), (242, 240, 236), dtype=np.uint8)
            cv2.rectangle(card, (116, 156), (396, 356), (102, 255, 0), -1)
            cv2.putText(card, pr["prop_id"][:26], (40, 430), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (30, 30, 35), 2)
            cv2.imwrite(str(p), card)


def build_compiled_storyboard(
    series_slug: str,
    ep_spec: Dict[str, Any],
    char_by_code: Dict[str, Dict[str, Any]],
    sets_meta: Dict[str, Dict[str, Any]],
    stillness_signatures: Dict[str, str],
) -> Dict[str, Any]:
    """Assemble a full Pydantic-valid CompiledStoryboard dict from a bespoke 24-shot episode spec."""
    ep_num = int(ep_spec["episode_number"])
    ep_id = ep_spec["episode_id"]
    raw_shots = ep_spec["shots"]
    if len(raw_shots) < 24:
        raise ValueError(f"{ep_id} has only {len(raw_shots)} shots (need >= 24)")

    compiled_shots: List[Dict[str, Any]] = []
    for idx, sh in enumerate(raw_shots, start=1):
        shot_id = sh["shot_id"]
        set_id = sh["set_id"]
        smeta = sets_meta[set_id]
        cam_type = sh["camera_shot_type"].upper()
        cam_base = dict(DEFAULT_CAMERA_BY_TYPE.get(cam_type, DEFAULT_CAMERA_BY_TYPE["STANDARD_WIDE"]))
        if "camera_3d" in sh:
            cam_base.update(sh["camera_3d"])

        speaker_code: Optional[str] = sh.get("speaker")
        line_vi: Optional[str] = sh.get("line_vi")
        line_en: Optional[str] = sh.get("line_en")

        if speaker_code and line_vi:
            validate_dialogue_line(shot_id, speaker_code, line_vi, line_en or "")
        elif speaker_code or line_vi:
            raise ValueError(f"[{shot_id}] Both speaker and line_vi must be set together (or both None)")

        char_codes: List[str] = list(sh["chars"])
        if speaker_code and speaker_code not in char_codes:
            raise ValueError(f"[{shot_id}] speaker {speaker_code} not in chars {char_codes}")
        if not char_codes or len(char_codes) > 5:
            raise ValueError(f"[{shot_id}] chars must have 1..5 members, got {len(char_codes)}")

        # Compute clean left-to-right 3D placements
        n_ch = len(char_codes)
        staged_chars: List[Dict[str, Any]] = []
        used_hex = set()
        for ci, code in enumerate(char_codes):
            cinfo = char_by_code[code]
            dhex = cinfo["default_dummy_hex"].upper()
            if dhex in used_hex:
                raise ValueError(f"[{shot_id}] Duplicate dummy_hex {dhex} for {code}")
            used_hex.add(dhex)

            x_pos = round((-0.75 + (1.50 * ci / max(1, n_ch - 1))) if n_ch > 1 else 0.0, 2)
            height_cm = int(cinfo.get("height_cm", 150))
            y_pos = 0.0 if height_cm >= 60 else (0.48 if "PERCH" in cam_type else 0.0)
            z_pos = -0.55 if height_cm < 60 else -1.15

            is_speaker = (speaker_code == code)
            tier = 1 if is_speaker else (2 if ci < 2 else (3 if ci < 4 else 4))
            expr_default = sh.get("expr_map", {}).get(code) or (
                sh.get("speaker_expr", "smug_side_eye") if is_speaker else sh.get("listener_expr", "frozen_stone")
            )
            end_expr_default = sh.get("end_expr_map", {}).get(code) or expr_default

            staged_chars.append(
                {
                    "id": cinfo["id"],
                    "handle_pascal": cinfo["handle_pascal"],
                    "dummy_hex": dhex,
                    "pos_3d": [x_pos, y_pos, z_pos],
                    "ensemble_tier": tier,
                    "start_expr": expr_default,
                    "end_expr": end_expr_default,
                    "mouth_state": "speaking" if is_speaker else "closed_silent",
                    "dialogue_vi": line_vi if is_speaker else None,
                    "dialogue_en_sub": line_en if is_speaker else None,
                    "prosody_tagged_vi": line_vi if is_speaker else None,
                    "reaction_beat_sec": 0.65 if is_speaker else 0.95,
                    "physical_acting_beat": sh.get("acting_by_char", {}).get(
                        code,
                        stillness_signatures.get(
                            code,
                            "eyes dart 0.5s before head turn with double micro-blink and weighted clay shift",
                        ),
                    ),
                }
            )

        is_spoken = bool(speaker_code and line_vi)
        default_tier = (
            "OMNI_FLASH_DIALOGUE"
            if is_spoken
            else ("REMOTION_MOTION_STILL_0CREDIT" if cam_type in ("MACRO_INSERT", "TOP_DOWN_INSERT") else "VEO_FAST_SILENT")
        )
        video_tier = sh.get("video_render_tier", default_tier)
        duration_sec = int(sh.get("duration_sec", 6 if is_spoken else 4))
        if duration_sec not in (4, 6, 8):
            duration_sec = 6

        lighting_mode = sh.get("lighting", "DAY").upper()
        lighting_spec = smeta["lighting_night"] if lighting_mode == "NIGHT" else smeta["lighting_day"]
        color_preset = sh.get(
            "color_script_lighting",
            smeta.get("color_script_night" if lighting_mode == "NIGHT" else "color_script_day", "WARM_CLAY_DAYLIGHT_3800K"),
        )

        action_detail = sh["action_detail"].strip()
        motion_detail = sh["motion_detail"].strip()
        gaze_anchor = sh.get("object_gaze_anchor") or (
            f"eye-line locked across {smeta['label_en']} landmark"
        )
        env_pressure = sh.get("env_pressure") or smeta["env_pressure_night" if lighting_mode == "NIGHT" else "env_pressure_day"]

        pre_silence = float(sh.get("pre_impact_silence_sec", 0.0))
        impact_shake = sh.get("impact_shake_at_sec")
        sfx_list = []
        if sh.get("sfx"):
            sfx_list.append({"file": sh["sfx"], "at_sec": float(sh.get("sfx_at_sec", 0.4)), "gain_db": -16.0})

        shot_obj: Dict[str, Any] = {
            "shot_id": shot_id,
            "scene_id": sh["scene_id"],
            "cinematic_beat_type": sh.get(
                "cinematic_beat_type",
                "dialogue_sparring" if is_spoken else "silent_eye_trace",
            ),
            "value_polarity_shift": sh.get("value_polarity_shift", "0 -> +" if idx % 2 else "+ -> -"),
            "three_physical_details": {
                "env_pressure": env_pressure,
                "body_micro_action": motion_detail,
                "object_gaze_anchor": gaze_anchor,
            },
            "narrative_phase": sh["phase"],
            "set_id": set_id,
            "room_zone": f"{set_id.lower()}_{lighting_mode.lower()}",
            "room_anchor_id": set_id,
            "raw_action_detail": action_detail,
            "raw_motion_detail": motion_detail,
            "camera_shot_type": cam_type,
            "color_script_lighting": color_preset,
            "video_render_tier": video_tier,
            "motion_still_preset": (
                sh.get("motion_still_preset", "ken_burns_push_in")
                if video_tier == "REMOTION_MOTION_STILL_0CREDIT"
                else None
            ),
            "motion_still_duration_sec": (
                float(sh.get("motion_still_duration_sec", 3.2))
                if video_tier == "REMOTION_MOTION_STILL_0CREDIT"
                else None
            ),
            "disney_acting_3beat": {
                "anticipation": sh.get("anticipation", f"0.5s tactile eye-dart and weighted clay shift before beat ({cam_type})"),
                "action_overlap": motion_detail,
                "settle": sh.get("settle", "crisp 12fps dry matte clay settle with sealed listener lips and micro-blink"),
                "living_bg": smeta.get("living_bg", "gentle background breeze stirring subtle miniature set details"),
            },
            "visual_polish": {
                "impact_shake_at_sec": impact_shake,
                "impact_shake_intensity": 6.0 if impact_shake is not None else 4.0,
                "dust_motes": lighting_mode == "DAY",
            },
            "duration_sec": duration_sec,
            "visual_cut_offset_sec": float(sh.get("cut_offset", 0.0)),
            "camera_3d": cam_base,
            "lighting": lighting_spec,
            "characters_left_to_right": staged_chars,
            "active_prop_ids": list(sh.get("props", [])),
            "audio_direction": {
                "veo_original_audio": "mute",
                "room_ambience_file": smeta["ambience_night" if lighting_mode == "NIGHT" else "ambience_day"],
                "room_ambience_gain_db": -33.0,
                "pre_impact_silence_sec": pre_silence,
                "j_cut_lead_sec": 0.25 if is_spoken else 0.0,
                "music_bed": (
                    None
                    if pre_silence >= 0.8
                    else {
                        "track_id": sh.get("music_bed_id", "bed_playful_clay"),
                        "file": sh.get("music_bed_file", "bed_morning_quirky.wav"),
                        "base_gain_db": -19.0,
                        "speech_duck_db": -27.0,
                    }
                ),
                "sfx_cues": sfx_list,
            },
        }
        compiled_shots.append(shot_obj)

    # Thumbnail variants
    t_chars = ep_spec["thumb_chars"]
    t_heads = ep_spec["thumb_headlines"]
    thumbs = [
        {
            "variant_id": "A_closeup_shock",
            "headline_vi": t_heads[0],
            "focus_character_id": char_by_code[t_chars[0]]["id"],
            "expression_id": "shock_meme",
            "camera_3d": DEFAULT_CAMERA_BY_TYPE["REACTION_CUTAWAY"],
        },
        {
            "variant_id": "B_versus_split",
            "headline_vi": t_heads[1],
            "focus_character_id": char_by_code[t_chars[1]]["id"],
            "expression_id": "smug_side_eye",
            "camera_3d": DEFAULT_CAMERA_BY_TYPE["OTS_LOW"],
        },
        {
            "variant_id": "C_cctv_evidence",
            "headline_vi": t_heads[2],
            "focus_character_id": char_by_code[t_chars[2]]["id"],
            "expression_id": "panic_sweat",
            "camera_3d": DEFAULT_CAMERA_BY_TYPE["HIGH_ANGLE_PERCH"],
        },
    ]

    sb_dict: Dict[str, Any] = {
        "series_slug": series_slug,
        "episode_id": ep_id,
        "episode_number": ep_num,
        "title_vi": ep_spec["title_vi"],
        "title_en": ep_spec["title_en"],
        "logline_vi": ep_spec["logline_vi"],
        "Previously_on_recap": ep_spec.get("recap", []),
        "cliffhanger": {
            "archetype": ep_spec.get("cliffhanger_archetype", "victory_to_trap"),
            "hard_cut_before_resolution_sec": 0.5,
            "payoff_clue_id": ep_spec["payoff_clue_id"],
            "hook_question_for_next_ep": ep_spec["hook_question_for_next_ep"],
        },
        "chekhov_twist_tracker": {
            "visual_plant_shot_id": ep_spec["chekhov_plant_shot_id"],
            "mid_episode_reminder_shot_id": ep_spec["chekhov_mid_shot_id"],
            "double_twist_payoff_shot_id": ep_spec["chekhov_payoff_shot_id"],
        },
        "thumbnail_variants": thumbs,
        "shorts_hook_shot_ids": [
            compiled_shots[0]["shot_id"],
            compiled_shots[11]["shot_id"],
            compiled_shots[-2]["shot_id"],
            compiled_shots[-1]["shot_id"],
        ],
        "shots": compiled_shots,
    }

    # Immediate strict Pydantic + Gate 1B + Gate 0 camera parity validation
    CompiledStoryboard.model_validate(sb_dict)
    g1b_errs = audit_gate1b_and_camera_parity(sb_dict)
    if g1b_errs:
        raise ValueError(f"Gate 1B / Parity failed for {ep_id}:\n  - " + "\n  - ".join(g1b_errs))

    return sb_dict


def render_script_book_markdown(
    series_cfg: Dict[str, Any],
    bible_meta: Dict[str, Any],
    characters: List[Dict[str, Any]],
    sets_meta: Dict[str, Dict[str, Any]],
    clues: List[Dict[str, Any]],
    relationships: List[Dict[str, Any]],
    episodes_compiled: List[Tuple[Dict[str, Any], Dict[str, Any]]],
) -> str:
    """Render a rich human-readable Vietnamese Master Script Book (`KICH_BAN_10_TAP_DAY_DU.md`)."""
    lines: List[str] = [
        f"# {series_cfg['title_vi']} (`{series_cfg['series_slug']}`)",
        "",
        f"> **English Title:** {series_cfg['title_en']}  ",
        f"> **Thể loại:** {series_cfg['genre']}  ",
        f"> **Phong cách:** {series_cfg['visual_style']}  ",
        f"> **Cấu trúc mùa 1:** 10 Tập × 24 Cú máy điện ảnh = 240 Cú máy (~2.2–2.5 phút/tập, hỗ trợ tách Part 1/Part 2 tại Shot 12 cho Reels/Shorts/TikTok qua skill `06b`).",
        "",
        "---",
        "",
        "## 1. Động Cơ Series (Franchise Engine — Skill `01e`)",
        f"- **Xung đột lõi (Core Friction):** {bible_meta['core_friction_vi']}",
        f"- **Đấu trường không gian (Pressure-Cooker Arena):** {bible_meta['arena_summary_vi']}",
        f"- **Bí ẩn xuyên mùa (Season Mystery):** {bible_meta['season_mystery_vi']}",
        f"- **Móc nối thương hiệu `@XomDatSet`:** {bible_meta['channel_hook_vi']}",
        "",
        "## 2. Dàn Nhân Vật Đất Sét (Character Bible & Giọng Hà Nội Lock)",
        "",
        "| Mã | Nhân vật | Cao | Hình khối & Chất liệu Đất Sét | Mâu thuẫn / Thói xấu hài | Voice Lock |",
        "|---|---|---:|---|---|---|",
    ]
    for ch in characters:
        lines.append(
            f"| `{ch['canonical_code']}` | **{ch['name_vi']}** ({ch['handle_pascal']}) | {ch['height_cm']}cm | "
            f"{ch.get('short_silhouette_vi', ch['clay_surface_brief'][:85])} | "
            f"{ch.get('comic_flaw_vi', '')} | `{ch['flow_voice_ingredient']}` ({ch['gemini_voice_name']}) |"
        )

    lines.extend([
        "",
        "## 3. Bốn Bối Cảnh 3D Khóa Tỉ Lệ (Locked 3D Sets & Furniture-Horizon Cage)",
        "",
        "| Mã Set | Tên Bối Cảnh | Mốc Khóa Tỉ Lệ (Metric Landmarks) | Không khí & Ánh sáng |",
        "|---|---|---|---|",
    ])
    for sid, sm in sets_meta.items():
        lines.append(f"| `{sid}` | **{sm['label_vi']}** | {sm['scale_landmarks_vi']} | {sm['lighting_note_vi']} |")

    lines.extend([
        "",
        "## 4. Sổ Tay Manh Mối Chekhov 3 Chạm (`clue_ledger.json`)",
        "",
        "| Clue ID | Đạo cụ | Mô tả & 3 Chạm (Plant -> Reminder -> Payoff) |",
        "|---|---|---|",
    ])
    for cl in clues:
        t_summary = " → ".join(
            f"T{t['touch_number']} (`{t['episode_id'].split('_')[0]}`/`{t['shot_id']}`): {t['visual_or_line_note']}"
            for t in cl["touches"]
        )
        lines.append(f"| `{cl['clue_id']}` | `{cl['prop_id']}` | {cl['description']} — {t_summary} |")

    lines.extend([
        "",
        "## 5. Tiến Trình Quan Hệ Xuyên 10 Tập (`relationship_ledger.json`)",
        "",
    ])
    for arc in relationships:
        pair_lbl = " × ".join(arc["pair"])
        lines.append(f"### Cặp {pair_lbl}")
        for step in arc["progression"]:
            lines.append(f"- **{step['episode']}** (Score `{step['score']}`): {step['state']}")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## 6. Kịch Bản Chi Tiết 10 Tập (240 Cú Máy — Chuẩn Gate 1 & Gate 1B)",
        "",
    ])

    for ep_spec, sb in episodes_compiled:
        lines.extend([
            f"### Tập {sb['episode_number']:02d}: {sb['title_vi']} (`{sb['episode_id']}`)",
            f"- **Tình huống cốt lõi (`sw-sitcom-comedy`):** `{ep_spec['predicament']}`",
            f"- **Tóm tắt:** {sb['logline_vi']}",
            f"- **Chekhov Tracker:** Plant `{sb['chekhov_twist_tracker']['visual_plant_shot_id']}` → Mid `{sb['chekhov_twist_tracker']['mid_episode_reminder_shot_id']}` → Payoff `{sb['chekhov_twist_tracker']['double_twist_payoff_shot_id']}`",
            f"- **Cliffhanger 0.5s cuối (`{sb['cliffhanger']['archetype']}`):** {sb['cliffhanger']['hook_question_for_next_ep']}",
            "",
            "| Shot | Scene / Phase | Góc máy & Set | Nhân vật | Hành động & Thoại Hà Nội (≤16 âm tiết) |",
            "|---|---|---|---|---|",
        ])
        for idx, sh in enumerate(sb["shots"], start=1):
            chars_str = ", ".join(c["handle_pascal"] for c in sh["characters_left_to_right"])
            spoken = [c for c in sh["characters_left_to_right"] if c.get("dialogue_vi")]
            if spoken:
                sp = spoken[0]
                body = f"**{sp['handle_pascal']}:** \"{sp['dialogue_vi']}\" *(EN: {sp['dialogue_en_sub']})* — _{sh['raw_motion_detail']}_"
            else:
                sil_tag = " **[IM LẶNG TIỀN CAO TRÀO 1.1s]**" if sh["audio_direction"]["pre_impact_silence_sec"] >= 0.8 else ""
                body = f"*(Cú máy câm điện ảnh{sil_tag})* {sh['raw_action_detail']}"
            mid_tag = " **[MỐC TÁCH PART 1/2]**" if idx == 12 else ""
            lines.append(
                f"| `{sh['shot_id']}` | `{sh['scene_id']}` / `{sh['narrative_phase']}`{mid_tag} | "
                f"`{sh['camera_shot_type']}` @ `{sh['room_anchor_id']}` | {chars_str} | {body} |"
            )
        lines.append("")

    return "\n".join(lines) + "\n"


def bootstrap_full_clay_series(
    series_cfg: Dict[str, Any],
    bible_meta: Dict[str, Any],
    agents_md_content: str,
    characters: List[Dict[str, Any]],
    sets_meta: Dict[str, Dict[str, Any]],
    world_3d_spec: Dict[str, Any],
    hero_props: List[Dict[str, Any]],
    clues: List[Dict[str, Any]],
    stillness_signatures: Dict[str, str],
    relationship_arcs: List[Dict[str, Any]],
    extra_slang_guardrails: Optional[Dict[str, Any]],
    episodes_specs: List[Dict[str, Any]],
) -> Path:
    """Write every canonical file for a new 3D claymation series and return series directory."""
    slug = series_cfg["series_slug"]
    sdir = WORKSPACE_ROOT / "series" / slug

    for sub in [
        ".agents/skills",
        ".harness",
        "assets/world_3d",
        "assets/characters",
        "assets/props",
        "assets/room_anchors",
        "assets/audio_bank",
        "episodes",
    ]:
        (sdir / sub).mkdir(parents=True, exist_ok=True)

    # 1. Core series metadata & AGENTS.md
    (sdir / "series.config.json").write_text(
        json.dumps(series_cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (sdir / "AGENTS.md").write_text(agents_md_content.strip() + "\n", encoding="utf-8")

    # 2. World 3D, Characters, Guardrails, Hero Props
    (sdir / "assets" / "world_3d" / "apartment_unit_spec.json").write_text(
        json.dumps(world_3d_spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (sdir / "assets" / "characters" / "character_roster.json").write_text(
        json.dumps({"series_slug": slug, "characters": characters}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    slang_payload = {
        "banned_phrases": BANNED_TRANSLATIONESE,
        "banned_southern_dialect_triggers": BANNED_SOUTHERN_TRIGGERS,
        "banned_logic_and_kinship_antipatterns": [
            {
                "pattern": "cãi nhau chơi",
                "reason": "Aimless prank anti-pattern: every scheme MUST state a concrete character want/gain.",
            }
        ],
    }
    if extra_slang_guardrails:
        for k, v in extra_slang_guardrails.items():
            if isinstance(v, list):
                slang_payload.setdefault(k, []).extend(v)
    (sdir / "assets" / "characters" / "vn_slang_guardrails.json").write_text(
        json.dumps(slang_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (sdir / "assets" / "props" / "hero_props.json").write_text(
        json.dumps(
            {
                "series_slug": slug,
                "hero_props_sheet": "assets/props/HERO_PROPS.png",
                "props": hero_props,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    # 3. Validate & write Clue Ledger, Relationship Ledger, Intro Ledger, Lessons
    clue_ledger_obj = {"series_slug": slug, "clues": clues}
    ClueLedger.model_validate(clue_ledger_obj)
    (sdir / ".harness" / "clue_ledger.json").write_text(
        json.dumps(clue_ledger_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (sdir / ".harness" / "relationship_ledger.json").write_text(
        json.dumps(
            {
                "series_slug": slug,
                "stillness_signatures": stillness_signatures,
                "relationship_arcs": relationship_arcs,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    (sdir / ".harness" / "character_intro_ledger.json").write_text(
        json.dumps(
            {
                "series_slug": slug,
                "canonical_episode_order": [e["episode_id"] for e in episodes_specs],
                "introduced_characters": {},
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    lessons_path = sdir / ".harness" / "lessons.md"
    if not lessons_path.exists():
        lessons_path.write_text(
            f"# Series Lessons — {series_cfg['title_vi']} (`{slug}`)\n\n"
            f"- Created {datetime.now(timezone.utc).strftime('%Y-%m-%d')} under Skill `01e-multi-series-bible-and-world-engine`.\n"
            f"- All 10 episodes (240 shots) follow 24-shot Dual-Cut architecture (Shot 12 Reels Part 1/2 split + Shot 24 0.5s cliffhanger).\n",
            encoding="utf-8",
        )

    # 4. Placeholder anchor/expression/prop cards
    _bootstrap_placeholder_cards(sdir, sets_meta, characters, hero_props)

    # 5. Build & validate all 10 episodes
    char_by_code = {c["canonical_code"]: c for c in characters}
    episodes_compiled: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    for ep_spec in episodes_specs:
        sb_dict = build_compiled_storyboard(slug, ep_spec, char_by_code, sets_meta, stillness_signatures)
        ep_dir = sdir / "episodes" / sb_dict["episode_id"]
        (ep_dir / ".harness").mkdir(parents=True, exist_ok=True)
        (ep_dir / "compiled_storyboard.json").write_text(
            json.dumps(sb_dict, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        episodes_compiled.append((ep_spec, sb_dict))

    # 6. Write master_series_bible.json & KICH_BAN_10_TAP_DAY_DU.md
    master_bible = {
        "series_config": series_cfg,
        "franchise_engine": bible_meta,
        "characters": characters,
        "sets": sets_meta,
        "hero_props": hero_props,
        "clues": clues,
        "relationship_arcs": relationship_arcs,
        "episodes_index": [
            {
                "episode_number": sb["episode_number"],
                "episode_id": sb["episode_id"],
                "predicament": ep_spec["predicament"],
                "title_vi": sb["title_vi"],
                "title_en": sb["title_en"],
                "logline_vi": sb["logline_vi"],
                "shot_count": len(sb["shots"]),
                "midpoint_split_shot_id": sb["shots"][11]["shot_id"],
                "cliffhanger_hook_vi": sb["cliffhanger"]["hook_question_for_next_ep"],
            }
            for ep_spec, sb in episodes_compiled
        ],
    }
    (sdir / "master_series_bible.json").write_text(
        json.dumps(master_bible, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    script_book_md = render_script_book_markdown(
        series_cfg,
        bible_meta,
        characters,
        sets_meta,
        clues,
        relationship_arcs,
        episodes_compiled,
    )
    (sdir / "KICH_BAN_10_TAP_DAY_DU.md").write_text(script_book_md, encoding="utf-8")

    return sdir
