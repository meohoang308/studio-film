"""
Exports Zero-Token & Omni-Credit-Optimized Google Flow Batch Manifests (`flow_batches/`):
- Implements `04c-omni-credit-optimizer` 4-Tier Video Routing:
  1. `REMOTION_MOTION_STILL_0CREDIT` (0 Flow video credits): eligible static/prop/graphic inserts & deadpan freeze cutaways
  2. `REUSE_CACHED_VIDEO_0CREDIT` (0 Flow video credits): verified cached clips copied from archive
  3. `VEO_FAST_SILENT` (Low cost): `Khung hình` (`Veo 3.1 - Fast`, 4s bucket, 1 chip `[KF_<SID>]`)
  4. `OMNI_FLASH_DIALOGUE` (Optimized): `Thành phần` (`Fast/Flash`, strict 2-Chip Lock `[KF_<SID>, VOICE_<SPEAKER>]`, min safe duration bucket)
- Syncs resolved `video_render_tier` & `motion_still_preset` back to `compiled_storyboard.json` so Remotion & audio scorer stay 100% aligned.
- Prints & exports `credit_budget_report` inside `flow_zero_token_manifest.json`.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, load_studio_config
from scripts.sync_and_audit_skills import compute_skills_catalog_snapshot

console = Console()


_ABSENT_CAST_SUBORDINATE_TERMS: Dict[str, str] = {
    "char_cau_vang": r"(?:puppy|golden\s+puppy)",
    "char_muop_cam": r"(?:eager\s+orange\s+cat|smug\s+orange\s+cat|orange\s+(?:striped\s+)?(?:tabby\s+)?cat)",
    "char_xam_dai_ca": r"(?:grey\s+brick\s+cat|boxy\s+grey\s+cat)",
    "char_bo_coi": r"(?:wet-sleeved\s+lanky\s+dad|lanky\s+dad|\bdad\b)",
    "char_me_vuong": r"(?:\bmom\b|mother)",
    "char_ba_tron": r"(?:grandmother|grandma)",
    "char_ga_nhon": r"(?:bandaged\s+villain|pointy-chinned\s+villain|villain)",
    "char_cuc_bot": r"(?:giant-headed\s+toddler|toddler)",
}


def _sanitize_p1_absent_cast_and_repoussoir(p1_prompt: str, shot: Dict[str, Any], guide_chip: str) -> str:
    """Prevents absent scene-summary characters and stray wooden-chair repoussoir from hallucinating extra cast/props in Phase 1."""
    out = p1_prompt
    set_id = (shot.get("set_id") or "").upper()
    if set_id != "SET_KITCHEN":
        out = re.sub(r"Foreground\s+repoussoir:\s*[^.]*\.\s*", "", out, flags=re.I)
        out = re.sub(
            r"(?:foreground\s+(?:left|right)\s+corner\s+framed\s+by\s+)?blurred\s+(?:dark\s+)?(?:warm-oak|wooden)\s+(?:chair|table)(?:\s+or\s+table)?\s+(?:back|leg)\s*,?\s*",
            "",
            out,
            flags=re.I,
        )
        out = re.sub(r"warm-oak\s+chair\s+back\s*,?\s*", "", out, flags=re.I)

    hallway_lock = ""
    raw_act_for_lock = (shot.get("raw_action_detail") or "").lower()
    if "HALLWAY" in set_id:
        out = re.sub(r"CRITICAL\s+VASE\s+CONTINUITY:[^.]*\.\s*", "", out, flags=re.I)
        out = re.sub(r"keeping\s+nearby\s+furniture\s+legs\s+as\s+clear\s+scale\s+reference,?\s*", "", out, flags=re.I)
        out = re.sub(r"on\s+the\s+honey-oak\s+floor\s+beside\s+sturdy\s+wooden\s+furniture\s+legs,?\s*", "", out, flags=re.I)
        out = re.sub(r"\s+behind\s+furniture\b", "", out, flags=re.I)
        for pat in (
            r"medium-rich\s+sunlit\s+honey-oak\s+planks",
            r"medium-rich\s+honey-oak\s+floor\s+planks",
            r"honey-oak\s+wooden\s+floor\s+planks",
            r"honey-oak\s+floor\s+planks",
            r"honey-oak\s+planks",
            r"floor-plank\s+grain",
        ):
            out = re.sub(pat, "warm-beige porcelain corridor floor tiles", out, flags=re.I)
        hallway_lock = (
            "STRICT EMPTY HALLWAY FOREGROUND LOCK: 100% clean unobstructed open beige porcelain corridor floor tiles "
            "across the entire bottom foreground — STRICTLY ZERO wooden chair, ZERO stool, ZERO bench, ZERO table, "
            "and ZERO furniture anywhere in the hallway or bottom corners! "
        )
    elif set_id == "SET_BALCONY" and "tv console" not in raw_act_for_lock:
        out = re.sub(r"CRITICAL\s+VASE\s+CONTINUITY:[^.]*\.\s*", "", out, flags=re.I)
        hallway_lock = (
            "STRICT EMPTY BALCONY FLOOR LOCK: clean unobstructed outdoor grey balcony tiles and black iron railing — "
            "STRICTLY ZERO coffee table, ZERO low table, ZERO sofa, ZERO wooden table, ZERO chair, ZERO pillow, and ZERO cushion! "
        )
    elif set_id == "SET_BATHROOM":
        out = re.sub(r"CRITICAL\s+VASE\s+CONTINUITY:[^.]*\.\s*", "", out, flags=re.I)
        hallway_lock = (
            "STRICT TILED BATHROOM LOCK: clean pastel-mint and cream tiled apartment bathroom with white porcelain toilet and sink — "
            "STRICTLY ZERO wooden dining table, ZERO wooden chairs, ZERO kitchen cabinets, and ZERO living-room furniture! "
        )
    elif set_id == "SET_LIVING":
        hallway_lock = (
            "STRICT BARE LIVING-ROOM FLOOR LOCK: 100% clean unobstructed bare warm honey-oak floor planks across center and foreground "
            "matching @REF_SET_LIVING_V2 — STRICTLY ZERO coffee table, ZERO low table, ZERO tea table, ZERO round stool, ZERO pillow, "
            "ZERO cushion, ZERO rug, ZERO baby crib, and ZERO stray wooden dining table or chair legs! "
        )

    chars = shot.get("characters_left_to_right") or []
    present_ids = {c["id"] for c in chars}
    char_handles = ", ".join(c.get("handle_pascal", "") for c in chars)

    if "char_cau_vang" not in present_ids:
        out = re.sub(r"puppy'?s\s+beige\s+cloth\s+neck\s+pouch", "a small beige drawstring cloth amulet pouch", out, flags=re.I)
        out = re.sub(r"puppy'?s\s+neck\s+pouch", "a small beige drawstring cloth amulet pouch", out, flags=re.I)

    absent_pat_parts = [pat for cid, pat in _ABSENT_CAST_SUBORDINATE_TERMS.items() if cid not in present_ids]
    if absent_pat_parts:
        combined_absent = "|".join(absent_pat_parts)
        out = re.sub(
            rf"\s+(?:right\s+as|while|as|before)\s+[^.;!]*?(?:{combined_absent})[^.;!]*",
            "",
            out,
            flags=re.I,
        )

    out = re.sub(r"\s{2,}", " ", out).strip()

    if len(present_ids) == 0:
        cast_lock = (
            "STRICT ZERO-CHARACTER INSERT: render ZERO characters, ZERO pets, and ZERO humans in frame "
            "(props and architecture ONLY)! "
        )
    elif len(present_ids) == 1:
        cast_lock = (
            f"STRICT SOLO 1-CHARACTER FRAME: render ONLY {char_handles} matching @{guide_chip} — "
            "STRICTLY ZERO other pets, ZERO dog/puppy, ZERO other cats, and ZERO humans anywhere in frame! "
        )
    elif len(present_ids) <= 3:
        cast_lock = (
            f"STRICT {len(present_ids)}-CHARACTER SUB-GROUP LOCK: render ONLY {char_handles} matching @{guide_chip} — "
            "STRICTLY ZERO extra unreferenced pets or humans! "
        )
    else:
        cast_lock = ""

    return hallway_lock + cast_lock + out

DYNAMIC_SILENT_KWS = (
    "cockroach",
    "roach",
    "insect",
    "pounce",
    "lunge",
    "leap",
    "walk",
    "stride",
    "step",
    "paw",
    "tap",
    "scurries",
    "scurry",
    "shatter",
    "run",
    "chase",
    "flying",
    "airborne",
)


def count_vn_syllables(text: str) -> int:
    cleaned = re.sub(r"[^\w\sÀ-ỹ]", " ", text or "")
    return len([w for w in cleaned.split() if w.strip()])


def classify_video_tier(
    shot: Dict[str, Any],
    speaker: Optional[Dict[str, Any]],
    opt_cfg: Dict[str, Any],
) -> Tuple[str, Optional[str], Optional[float], int]:
    """Return (video_render_tier, motion_still_preset, motion_still_duration_sec, min_safe_duration_bucket)."""
    explicit_tier = shot.get("video_render_tier")
    shot_type = (shot.get("camera_shot_type") or "").upper()
    raw_action = (shot.get("raw_action_detail") or "").lower()
    enable_stills = bool(opt_cfg.get("enable_zero_credit_motion_stills", True))
    auto_min_dur = bool(opt_cfg.get("auto_min_duration_bucket", True))

    if explicit_tier == "REUSE_CACHED_VIDEO_0CREDIT":
        return "REUSE_CACHED_VIDEO_0CREDIT", shot.get("motion_still_preset"), shot.get("motion_still_duration_sec"), int(shot["duration_sec"])

    if explicit_tier == "REMOTION_MOTION_STILL_0CREDIT":
        preset = shot.get("motion_still_preset") or (
            "top_down_slow_drift" if shot_type == "TOP_DOWN_INSERT" else "deadpan_freeze_zoom"
        )
        dur = float(shot.get("motion_still_duration_sec") or 2.4)
        return "REMOTION_MOTION_STILL_0CREDIT", preset, dur, 4

    # Silent shot routing
    if speaker is None:
        has_dynamic_motion = any(kw in raw_action for kw in DYNAMIC_SILENT_KWS)
        if enable_stills:
            if shot_type == "TOP_DOWN_INSERT":
                return "REMOTION_MOTION_STILL_0CREDIT", shot.get("motion_still_preset") or "top_down_slow_drift", float(shot.get("motion_still_duration_sec") or 2.4), 4
            if shot_type == "REACTION_CUTAWAY" and not has_dynamic_motion:
                return "REMOTION_MOTION_STILL_0CREDIT", shot.get("motion_still_preset") or "deadpan_freeze_zoom", float(shot.get("motion_still_duration_sec") or 2.3), 4
            if shot_type == "MACRO_INSERT" and ("doorbell" in raw_action or "jar" in raw_action) and not has_dynamic_motion:
                return "REMOTION_MOTION_STILL_0CREDIT", shot.get("motion_still_preset") or "ken_burns_push_in", float(shot.get("motion_still_duration_sec") or 2.0), 4
        return "VEO_FAST_SILENT", None, None, 4 if auto_min_dur else int(shot["duration_sec"])

    # Speaking shot routing -> OMNI_FLASH_DIALOGUE with exact 1s Omni 1.2 Flash slider (4s/5s/6s/7s/8s -> 1 credit/sec at 360p)
    dur_bucket = int(shot["duration_sec"])
    if auto_min_dur:
        syl = count_vn_syllables(speaker.get("dialogue_vi") or "")
        pre_sil = float((shot.get("audio_direction") or {}).get("pre_impact_silence_sec") or 0.0)
        is_climax = shot.get("narrative_phase") == "true_payoff_cliffhanger"
        max_4s = int(opt_cfg.get("short_dialogue_max_syllables_for_4s", 6))
        max_5s = int(opt_cfg.get("medium_short_max_syllables_for_5s", 9))
        max_6s = int(opt_cfg.get("medium_dialogue_max_syllables_for_6s", 12))
        max_7s = int(opt_cfg.get("medium_long_max_syllables_for_7s", 15))
        if pre_sil >= 0.6 or is_climax or syl > max_7s:
            dur_bucket = 8
        elif syl <= max_4s:
            dur_bucket = 4
        elif syl <= max_5s:
            dur_bucket = 5
        elif syl <= max_6s:
            dur_bucket = 6
        else:
            dur_bucket = 7
    return "OMNI_FLASH_DIALOGUE", None, None, dur_bucket


def select_cinematic_bridge_transitions(
    shots: List[Dict[str, Any]],
    bridge_cfg: Dict[str, Any],
    opt_cfg: Optional[Dict[str, Any]] = None,
) -> Dict[str, Dict[str, Any]]:
    """
    Skill 03i: Auto-selects up to `max_bridges_per_episode` high-impact continuous camera glides
    (`Veo 3.1 First & Last Frame`, `[Start=KF_prev, End=KF_curr]`, 0 extra Phase 1 credits).
    """
    if not bridge_cfg or not bridge_cfg.get("enabled", True):
        return {}
    max_bridges = max(0, int(bridge_cfg.get("max_bridges_per_episode", 4)))
    if max_bridges == 0 or len(shots) < 2:
        return {}
    trim_dur = float(bridge_cfg.get("trimmed_bridge_duration_sec", 2.1))
    opt_cfg = opt_cfg or {}

    def _is_night(s: Dict[str, Any]) -> bool:
        return ("night" in (s.get("room_zone") or "").lower()) or ("MIDNIGHT" in (s.get("color_script_lighting") or "").upper())

    def _is_zero_credit(s: Dict[str, Any]) -> bool:
        sp = next((c for c in s.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"), None)
        tier, _, _, _ = classify_video_tier(s, sp, opt_cfg)
        return tier in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT")

    open_interior_pairs = {
        ("SET_LIVING", "SET_KITCHEN"),
        ("SET_KITCHEN", "SET_LIVING"),
        ("SET_FOYER", "SET_LIVING"),
        ("SET_LIVING", "SET_FOYER"),
        ("SET_FOYER_ENTRANCE", "SET_LIVING"),
        ("SET_LIVING", "SET_FOYER_ENTRANCE"),
    }

    candidates: List[Tuple[int, int, str, Dict[str, Any]]] = []
    for idx in range(1, len(shots)):
        prev_s = shots[idx - 1]
        cur_s = shots[idx]
        sid = cur_s["shot_id"]
        prev_sid = prev_s["shot_id"]

        explicit_flag = cur_s.get("bridge_from_prev")
        if explicit_flag is False:
            continue
        is_final_cliffhanger = (idx == len(shots) - 1) and (cur_s.get("narrative_phase") == "true_payoff_cliffhanger")
        if is_final_cliffhanger and explicit_flag is not True:
            continue
        if _is_night(prev_s) != _is_night(cur_s) and explicit_flag is not True:
            continue
        if (_is_zero_credit(prev_s) or _is_zero_credit(cur_s)) and explicit_flag is not True:
            continue

        prev_room = str(prev_s.get("room_anchor_id") or prev_s.get("set_id") or "").upper()
        cur_room = str(cur_s.get("room_anchor_id") or cur_s.get("set_id") or "").upper()
        prev_type = str(prev_s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        cur_type = str(cur_s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        prev_act_low = (prev_s.get("raw_action_detail") or "").lower()

        if ("HALLWAY" in prev_room or "HALLWAY" in cur_room) and ("open" not in prev_act_low) and explicit_flag is not True:
            continue

        prio = 0
        btype = ""
        motion_desc = ""

        if explicit_flag is True:
            prio = 100
            btype = "EXPLICIT_ONE_TAKE_BRIDGE"
            motion_desc = (
                "camera glides smoothly in one continuous 3D miniature tabletop move across the apartment diorama "
                "from the starting composition into the ending composition with crisp 3-layer foreground-midground-background parallax"
            )
        elif (prev_room, cur_room) in open_interior_pairs:
            prio = 90
            btype = "CROSS_ZONE_DIORAMA_GLIDE"
            motion_desc = (
                "camera glides laterally in one continuous 3D tabletop dolly move across the honey-oak apartment floor "
                "past the terracotta breeze-block partition from the starting room zone into the ending room zone "
                "with rich 3-layer foreground-midground-background parallax"
            )
        elif (
            prev_room == cur_room
            and (prev_type == "HIGH_ANGLE_PERCH") != (cur_type == "HIGH_ANGLE_PERCH")
            and len(prev_s.get("characters_left_to_right", [])) <= len(cur_s.get("characters_left_to_right", []))
        ):
            prio = 85
            btype = "ELEVATION_CRANE_BRIDGE"
            motion_desc = (
                "camera cranes and tilts smoothly in one continuous 3D miniature jib move between the elevated perch "
                "and the main room floor arena with natural 3D perspective parallax"
            )
        elif prev_room == cur_room and (
            (prev_type in ("MACRO_INSERT", "TOP_DOWN_INSERT") or bool(prev_s.get("medium_table_closeup")))
            != (cur_type in ("MACRO_INSERT", "TOP_DOWN_INSERT") or bool(cur_s.get("medium_table_closeup")))
        ):
            prio = 75
            btype = "DRAMATIC_PUSH_PULL_BRIDGE"
            motion_desc = (
                "camera glides smoothly in one continuous 3D miniature dolly push/pull transition between the wide room staging "
                "and the focused hero detail with natural shallow-to-deep miniature depth-of-field parallax"
            )
        elif (
            prev_room == cur_room
            and (prev_type in ("TWO_TIER_ENSEMBLE", "STANDARD_WIDE")) != (cur_type in ("TWO_TIER_ENSEMBLE", "STANDARD_WIDE"))
            and (prev_type in ("OTS_LOW", "WORMS_EYE_LOW") or cur_type in ("OTS_LOW", "WORMS_EYE_LOW"))
        ):
            prio = 70
            btype = "DIAGONAL_DOLLY_BRIDGE"
            motion_desc = (
                "camera glides smoothly in one continuous 3D miniature diagonal dolly move across the room floor "
                "between the wide ensemble framing and the 30-degree conversational angle with rich 3-layer miniature parallax"
            )

        if prio > 0:
            # Universal 03i Anti-Character-Drop Guard: never auto-bridge same-room shots if an active foreground character
            # disappears in cur_s (except 0-character pure prop MACRO/TOP_DOWN inserts), preventing Veo First-Last-Frame from walking/running them off-screen!
            if prio < 100 and prev_room == cur_room and cur_type not in ("MACRO_INSERT", "TOP_DOWN_INSERT"):
                prev_char_ids = {c["id"] for c in prev_s.get("characters_left_to_right", [])}
                cur_char_ids = {c["id"] for c in cur_s.get("characters_left_to_right", [])}
                if prev_char_ids and not prev_char_ids.issubset(cur_char_ids):
                    continue
                if bool(prev_s.get("subgroup_cam_mode") or prev_s.get("subgroup_shot")) != bool(cur_s.get("subgroup_cam_mode") or cur_s.get("subgroup_shot")):
                    continue
            candidates.append(
                (
                    prio,
                    idx,
                    sid,
                    {
                        "enabled": True,
                        "from_shot_id": prev_sid,
                        "bridge_type": btype,
                        "duration_sec": trim_dur,
                        "motion_desc": motion_desc,
                    },
                )
            )

    # Sort by priority descending, then timeline index; prefer non-adjacent glides first
    candidates.sort(key=lambda x: (-x[0], x[1]))
    chosen: List[Tuple[int, str, Dict[str, Any]]] = []
    used_indices: set[int] = set()
    for prio, idx, sid, info in candidates:
        if len(chosen) >= max_bridges:
            break
        if prio < 100 and any(abs(idx - u) <= 1 for u in used_indices):
            continue
        chosen.append((idx, sid, info))
        used_indices.add(idx)

    # Backfill if spacing rule left unused slots and high-priority candidates remain
    if len(chosen) < max_bridges:
        chosen_sids = {c[1] for c in chosen}
        for prio, idx, sid, info in candidates:
            if len(chosen) >= max_bridges:
                break
            if sid in chosen_sids:
                continue
            chosen.append((idx, sid, info))
            chosen_sids.add(sid)

    chosen.sort(key=lambda x: x[0])
    return {sid: info for _, sid, info in chosen}


def export_macros(
    series_slug: str,
    episode_id: str,
    use_3d_layout_guide: bool = False,
    dry_run: bool = False,
    video_mode: Optional[str] = None,
) -> Optional[Path]:
    cfg = load_studio_config(series_slug)
    opt_cfg = cfg.get("omni_credit_optimizer", {})
    flow_opts = cfg.get("providers", {}).get("video_image", {}).get("options", {}).get("google-flow-cdp", {})
    resolved_video_mode = str(video_mode or flow_opts.get("default_video_mode") or "frames").strip().lower()
    bridge_cfg = cfg.get("director_and_grid_defaults", {}).get("bridge_ai_continuous_camera", {})
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    lot_size = int(cfg.get("low_token_browser_rules", {}).get("shots_per_subagent_lot", 8))

    # Mandatory Series-Wide 3D Standee Blockout Pre-Flight Gate
    if use_3d_layout_guide:
        guides_dir = ep_dir / "guides_3d"
        missing_guides = [
            s["shot_id"]
            for s in sb.get("shots", [])
            if not (guides_dir / f"{s['shot_id']}_start_guide.png").exists()
        ]
        if missing_guides:
            raise RuntimeError(
                f"[3D-BLOCKOUT-GATE FAIL] Episode '{episode_id}' is missing {len(missing_guides)} mandatory 9:16 3D Standee guide(s): "
                f"{missing_guides[:6]}{'...' if len(missing_guides) > 6 else ''}. "
                f"Run: node scripts/render_3d_layout.mjs --series {series_slug} --episode {episode_id} --mode standee --preview-sheet"
            )
        if sb.get("shots"):
            first_guide = guides_dir / f"{sb['shots'][0]['shot_id']}_start_guide.png"
            from PIL import Image

            with Image.open(first_guide) as im:
                gw, gh = im.size
            if gw >= gh:
                raise RuntimeError(
                    f"[3D-BLOCKOUT-GATE FAIL] Episode '{episode_id}' 3D guide '{first_guide.name}' is landscape ({gw}x{gh}) instead of 9:16 portrait! "
                    f"Re-run: node scripts/render_3d_layout.mjs --series {series_slug} --episode {episode_id} --mode standee --preview-sheet"
                )

    out_dir = ep_dir / "flow_batches"
    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)

    p1_jobs: List[Dict[str, Any]] = []
    p2_jobs: List[Dict[str, Any]] = []
    tier_counts: Dict[str, int] = {
        "OMNI_FLASH_DIALOGUE": 0,
        "VEO_FAST_SILENT": 0,
        "VEO_BRIDGE_FIRST_LAST": 0,
        "REMOTION_MOTION_STILL_0CREDIT": 0,
        "REUSE_CACHED_VIDEO_0CREDIT": 0,
    }
    motion_still_ids: List[str] = []
    cached_reuse_ids: List[str] = []
    sb_mutated = False
    # Skill 03h Law 4: Automatic Room-Master Occupied Plate Chaining per (scene_key, room_anchor_id)
    room_master_by_block: Dict[Tuple[str, str], Tuple[str, int]] = {}
    shot_by_id: Dict[str, Dict[str, Any]] = {s["shot_id"]: s for s in sb["shots"]}
    tight_cam_set = {"MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH", "WORMS_EYE_LOW"}
    # Skill 03i: Selective Cross-Shot BRIDGE AI (Veo 3.1 First & Last Frame) glides
    bridge_map = select_cinematic_bridge_transitions(sb["shots"], bridge_cfg, opt_cfg=opt_cfg)
    bridge_bucket_sec = int(bridge_cfg.get("bridge_duration_bucket_sec", 4))

    for idx, shot in enumerate(sb["shots"]):
        sid = shot["shot_id"]
        kf_name = f"KF_{sid}"
        speaker = next((c for c in shot["characters_left_to_right"] if c["mouth_state"] == "speaking"), None)

        tier, still_preset, still_dur, dur_bucket = classify_video_tier(shot, speaker, opt_cfg)
        tier_counts[tier] = tier_counts.get(tier, 0) + 1
        if tier == "REMOTION_MOTION_STILL_0CREDIT":
            motion_still_ids.append(sid)
        elif tier == "REUSE_CACHED_VIDEO_0CREDIT":
            cached_reuse_ids.append(sid)

        if shot.get("video_render_tier") != tier:
            shot["video_render_tier"] = tier
            sb_mutated = True
        if still_preset and shot.get("motion_still_preset") != still_preset:
            shot["motion_still_preset"] = still_preset
            sb_mutated = True
        if still_dur is not None and shot.get("motion_still_duration_sec") != still_dur:
            shot["motion_still_duration_sec"] = still_dur
            sb_mutated = True

        # Detect safe tail-chaining candidate: consecutive shot with identical single character, room_zone & camera
        chain_tail = False
        if idx > 0:
            prev = sb["shots"][idx - 1]
            prev_chars = [c["id"] for c in prev["characters_left_to_right"]]
            cur_chars = [c["id"] for c in shot["characters_left_to_right"]]
            if (
                len(cur_chars) == 1
                and cur_chars == prev_chars
                and shot["room_zone"] == prev["room_zone"]
                and shot["camera_3d"]["lens_mm"] == prev["camera_3d"]["lens_mm"]
            ):
                chain_tail = True

        char_only_chips = [
            f"REF_{c['id'].replace('char_', '').upper()}" for c in shot["characters_left_to_right"]
        ]
        prop_chips: List[str] = []
        raw_act_low = (shot.get("raw_action_detail") or "").lower()
        is_shattered_vase_shot = any(
            kw in raw_act_low
            for kw in ("shattered", "shards", "broken ceramic", "vỡ tan", "completely shattered", "completely smashed")
        )
        for pid in shot.get("active_prop_ids", []):
            if pid == "prop_dep_to_ong_hong":
                prop_chips.append("REF_PROP_DEP_TO_ONG_HONG")
            elif pid == "prop_binh_gom_quy_den_15cu":
                if not is_shattered_vase_shot:
                    prop_chips.append("REF_BINH_GOM_THAP")
            elif not is_shattered_vase_shot and any(kw in raw_act_low for kw in ("bracelet", "jewelry", "banknotes", "duck ring", "vàng", "vòng vịt")):
                prop_chips.append("REF_HERO_PROPS")
        if "banknotes" in raw_act_low and not is_shattered_vase_shot and "REF_HERO_PROPS" not in prop_chips:
            prop_chips.append("REF_HERO_PROPS")

        room_chip: Optional[str] = f"REF_{shot['room_anchor_id'].upper()}"
        if room_chip == "REF_SET_LIVING" and (ep_dir.parent.parent / "flow_upload_refs" / "REF_SET_LIVING_V2.png").exists():
            room_chip = "REF_SET_LIVING_V2"
        shot_set_up = (shot.get("set_id") or "").upper()
        if shot_set_up == "SET_BATHROOM" and room_chip == "REF_SET_KITCHEN":
            room_chip = None
        elif shot_set_up == "SET_BALCONY" and room_chip == "REF_SET_LIVING_V2" and "tv console" not in raw_act_low:
            room_chip = None
        char_chips = ([room_chip] if room_chip else []) + char_only_chips + prop_chips
        anchor_chips = shot.get("anchor_chips")
        anchor_kf_sid = shot.get("anchor_keyframe_shot_id")
        shot_type_up_pre = (shot.get("camera_shot_type") or "STANDARD_WIDE").upper()
        scene_block_key = (
            str(shot.get("scene_id") or ("NIGHT" if "night" in (shot.get("room_zone") or "").lower() else "DAY")),
            shot["room_anchor_id"].upper(),
        )
        is_subgroup_shot = bool(shot.get("subgroup_shot"))
        is_room_wide = (
            (
                shot_type_up_pre not in tight_cam_set
                or (len(shot["characters_left_to_right"]) >= 3 and shot_type_up_pre not in ("HIGH_ANGLE_PERCH", "TOP_DOWN_INSERT"))
            )
            and not bool(shot.get("tight_framing_exempt"))
            and not is_subgroup_shot
        )
        cur_cast_len = len(shot["characters_left_to_right"])
        existing_master = room_master_by_block.get(scene_block_key)

        auto_master_sid: Optional[str] = None
        if is_room_wide:
            if existing_master is None:
                room_master_by_block[scene_block_key] = (sid, cur_cast_len)
            else:
                auto_master_sid = existing_master[0]
                # Upgrade block master if this shot introduces a fuller ensemble cast (>= 3 chars)
                if cur_cast_len > existing_master[1] and cur_cast_len >= 3:
                    room_master_by_block[scene_block_key] = (sid, cur_cast_len)

        # Smart 6-chip priority: NEVER drop newly entering characters or distinctive pets (REF_CAU_VANG/REF_MUOP_CAM/REF_XAM_DAI_CA)!
        master_char_ids = (
            {c["id"] for c in shot_by_id.get(auto_master_sid, {}).get("characters_left_to_right", [])}
            if (auto_master_sid and auto_master_sid != sid)
            else set()
        )
        pet_char_ids = {"char_cau_vang", "char_muop_cam", "char_xam_dai_ca"}
        prioritized_chars = sorted(
            enumerate(shot["characters_left_to_right"]),
            key=lambda pair: (
                0 if (master_char_ids and pair[1]["id"] not in master_char_ids) else 1,
                0 if (speaker and pair[1]["id"] == speaker["id"]) else 1,
                0 if pair[1]["id"] in pet_char_ids else 1,
                pair[0],
            ),
        )
        prioritized_char_chips = [
            f"REF_{c['id'].replace('char_', '').upper()}" for _, c in prioritized_chars
        ]
        pet_first_char_chips = [
            f"REF_{c['id'].replace('char_', '').upper()}"
            for _, c in sorted(
                enumerate(shot["characters_left_to_right"]),
                key=lambda pair: (0 if pair[1]["id"] in pet_char_ids else 1, pair[0]),
            )
        ]

        base_plate_chip = str(shot.get("base_plate_chip") or "").strip()
        if anchor_chips:
            p1_chips = list(anchor_chips)[:6]
            p1_prompt = shot.get("anchor_edit_prompt") or shot["prompts"]["nano_banana_start_prompt"]
        elif anchor_kf_sid:
            # 1-Chip Master Ensemble Anchor: preserves 100% identical 3D sculpted faces & room lighting across multi-character shots!
            p1_chips = [f"V3KF_{anchor_kf_sid}"]
            p1_prompt = shot.get("anchor_edit_prompt") or shot["prompts"]["nano_banana_start_prompt"]
        elif base_plate_chip:
            # Base-Plate Multi-Cast Anchor (for 5-6 character full-occupancy wide shots): pairs GUIDE + verified room plate + 4 prioritized REFs (all 3 pets first!)
            p1_chips = [base_plate_chip] + [
                c for c in (pet_first_char_chips + prop_chips) if c != base_plate_chip
            ]
            p1_prompt = (
                shot["prompts"]["nano_banana_start_prompt"]
                + f" BASE-PLATE FULL-CAST CONTINUITY LOCK: preserve the exact Unit 802 room architecture, lighting warmth, furniture scale, and existing character models from @{base_plate_chip} while staging ALL listed characters in their exact @{('GUIDE_' + sid)} 3D Standee positions."
            )
        elif auto_master_sid and auto_master_sid != sid:
            # Skill 03h Law 4: Chain Room-Master Occupied Plate (`KF_<master_sid>`) alongside prioritized character/prop REFs (slice AFTER GUIDE/room_chip dedup!)
            master_chip = f"KF_{auto_master_sid}"
            lead_chips = ([room_chip] if room_chip else []) + [master_chip]
            p1_chips = lead_chips + [
                c for c in (prioritized_char_chips + prop_chips) if c not in lead_chips
            ]
            xam_anchor_02d = (
                f" STRICT FURNITURE-ANCHOR LOCK [02d]: keep the single low oak TV console and @XamDaiCa in the EXACT SAME deep back-right corner position as @{master_chip} "
                f"(strictly BEHIND the red terracotta breeze-block column between the balcony glass door and the terracotta divider — NEVER move the TV console forward in front of the terracotta column!)."
                if ((shot.get("set_id") or "").upper() == "SET_LIVING" and any(c["id"] == "char_xam_dai_ca" for c in shot["characters_left_to_right"]))
                else ""
            )
            p1_prompt = (
                shot["prompts"]["nano_banana_start_prompt"]
                + f" ROOM-MASTER CONTINUITY LOCK: preserve the exact room architecture, lighting warmth, furniture scale, and character height proportions established in @{master_chip}.{xam_anchor_02d}"
            )
        else:
            p1_chips = ([room_chip] if room_chip else []) + [c for c in (prioritized_char_chips + prop_chips) if c != room_chip]
            p1_prompt = shot["prompts"]["nano_banana_start_prompt"]

        has_3d_start = use_3d_layout_guide and (ep_dir / "guides_3d" / f"{sid}_start_guide.png").exists()
        is_bridge_b = use_3d_layout_guide and (shot.get("combo_3d_mode") == "B_BRIDGE_FIRST_LAST") and tier not in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT")
        shot_type_up = (shot.get("camera_shot_type") or "").upper()
        has_pets = any(c["id"] in ("char_muop_cam", "char_cau_vang", "char_xam_dai_ca") for c in shot["characters_left_to_right"])
        has_humans = any(c["id"] in ("char_ba_tron", "char_me_vuong", "char_bo_coi", "char_cuc_bot", "char_ga_nhon") for c in shot["characters_left_to_right"])
        has_vase_prop = any("binh_gom" in str(p).lower() for p in shot.get("active_prop_ids", []))
        is_post_vase_break_ep = bool(re.match(r"^ep0[2-9]|^ep1\d", episode_id, re.I))
        has_cau_vang = any(c["id"] == "char_cau_vang" for c in shot["characters_left_to_right"])
        expects_lying_dog = bool(re.search(r"pancake|belly-down|sprawling|lying\s+flat|sleeping|curled\s+up|asleep|nằm\s+bẹp", f"{raw_act_low} {p1_prompt}", re.I))
        set_id_up_cur = (shot.get("set_id") or "").upper()
        expects_tub_dog = (
            set_id_up_cur == "SET_SPA"
            and has_cau_vang
            and (
                any(c["id"] == "char_cau_vang" and float((c.get("pos_3d") or [0, 0, 0])[1]) > 0.15 for c in shot["characters_left_to_right"])
                or bool(re.search(r"bubble\s*bath|foam\s*tub|stainless\s*(?:herbal\s*)?(?:bubble\s*)?tub|bồn\s*tắm", f"{raw_act_low} {p1_prompt}", re.I))
            )
        )

        sg_mode_up = str(shot.get("subgroup_cam_mode") or "").upper()
        if not sg_mode_up and is_subgroup_shot:
            if has_pets and not has_humans:
                sg_mode_up = "PET_FLOOR_CLOSEUP"
            elif (shot.get("set_id") or "").upper() == "SET_KITCHEN" and has_humans:
                sg_mode_up = "TABLETOP_WAIST_UP"
            elif has_humans:
                sg_mode_up = "HUMAN_WAIST_UP"

        if has_humans and not has_pets:
            p1_prompt = re.sub(r"while tiny bipedal clay pets[^.]*\.", ".", p1_prompt, flags=re.I)
            p1_prompt = re.sub(r"Accompanying house-pet[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt = re.sub(r"CANONICAL PET SCALE LOCK[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt = re.sub(r"UNIFIED LIVING-ROOM RUG LOCK[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt += " STRICT CAST LOCK: ONLY the listed human character(s) appear — strictly ZERO cats, ZERO dogs, ZERO pets anywhere on the floor or in the frame!"
        elif has_pets and not has_humans:
            p1_prompt = re.sub(r"staging compact chair-fit humans[^,]*while\s*", "", p1_prompt, flags=re.I)
            if shot_type_up in ("HIGH_ANGLE_PERCH", "MACRO_INSERT"):
                p1_prompt = re.sub(r"AUTO SCALE-CAGE \[CHAIR-FIT[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt += " STRICT CAST LOCK: ONLY the listed clay pet character(s) appear — strictly ZERO humans in frame!"
        elif not has_humans and not has_pets:
            p1_prompt += " STRICT PROP-ONLY MACRO LOCK: strictly ZERO characters, ZERO humans, ZERO cats, ZERO dogs anywhere in frame!"

        if has_cau_vang and expects_tub_dog:
            p1_prompt = (
                "STRICT SPA BUBBLE-TUB PUPPY LOCK: @CauVang sits CHEST-DEEP INSIDE the brushed stainless-steel herbal bubble bath tub on the RIGHT "
                "(legs and lower belly 100% hidden/submerged beneath the opaque white clay foam bubbles and solid stainless metal tub rim — "
                "ONLY his square cube-shaped yellow head matching @REF_CAU_VANG, ONE floppy ear + ONE tall pointed upright ear, thick black eyebrows, "
                "single white lower snaggletooth, red knitted vest chest, beige neck pouch, and paws rise above the foam bubbles; "
                "STRICTLY NEVER standing on the floor, NEVER floating in front of the tub, NEVER standing on top of the pink grooming table, "
                "and his head stays compact and clearly LOWER than @MuopCam standing on the elevated pink table!). "
            ) + p1_prompt
        elif has_cau_vang and not expects_lying_dog:
            p1_prompt = (
                "STRICT BIPEDAL PUPPY POSTURE & MODEL LOCK: @CauVang MUST stand upright anthropomorphically on TWO short hind legs "
                "like a standing teddy-bear doll strictly matching @REF_CAU_VANG's square cube-shaped yellow head, ONE floppy ear + "
                "ONE tall pointed upright ear, thick black eyebrows, single white lower snaggletooth, red knitted vest, and small beige "
                "neck charm pouch hanging straight on chest (both front arms hanging/gesturing freely at his sides — STRICTLY NEVER on "
                "four legs, NO round plush head, NO two symmetrical floppy ears, and NO crossbody shoulder bag!). "
            ) + p1_prompt
            if "leash" in raw_act_low or "tether" in raw_act_low:
                p1_prompt = re.sub(r",?\s*and\s+STRICTLY\s+NO\s+leash\s+or\s+cord!?", "", p1_prompt, flags=re.I)
                p1_prompt = re.sub(r",?\s*STRICTLY\s+NO\s+leash\s+or\s+cord!?", "", p1_prompt, flags=re.I)

        if is_post_vase_break_ep and not has_vase_prop:
            p1_prompt = re.sub(r"beside the compact short-necked celadon vase,?", "on the completely empty oak TV cabinet top,", p1_prompt, flags=re.I)
            p1_prompt = re.sub(r"with the celadon vase", "with the cabinet top completely empty (NO vase)", p1_prompt, flags=re.I)
            p1_prompt += " CRITICAL VASE CONTINUITY: the oak TV cabinet top is COMPLETELY EMPTY — strictly ZERO celadon vase or pot on the TV cabinet (it already shattered in Episode 1B)."
        if is_shattered_vase_shot:
            p1_prompt += (
                " STRICT SHATTERED CERAMIC LOCK: the celadon vase has smashed 100% into flat and curved jagged broken pale-green ceramic shards scattered on the wooden floor — "
                "STRICTLY ZERO intact whole vase, ZERO unshattered round pot or jar body remaining anywhere on the floor or cabinet!"
            )

        if has_3d_start and bool(shot.get("anchor_edit_prompt")):
            if bool(shot.get("attach_3d_guide_with_anchor")):
                guide_chip = f"GUIDE_{sid}"
                p1_chips = ([guide_chip] + [c for c in p1_chips if c != guide_chip])[:6]
                p1_prompt = (
                    f"3D SPATIAL LAYOUT LOCK: strictly follow the camera framing, single-cabinet room architecture, "
                    f"and character scale/positions of @{guide_chip}! "
                ) + p1_prompt
        elif has_3d_start:
            guide_chip = f"GUIDE_{sid}"
            if shot_type_up == "HIGH_ANGLE_PERCH":
                is_living_perch = (shot.get("set_id") or "").upper() == "SET_LIVING"
                is_spa_perch = (shot.get("set_id") or "").upper() == "SET_SPA"
                base_chips = [c for c in p1_chips if not c.startswith("REF_SET_") and c != guide_chip]
                if is_living_perch:
                    p1_chips = ([guide_chip, "REF_SET_LIVING_V2"] + base_chips)[:6]
                elif is_spa_perch:
                    p1_chips = ([guide_chip, "REF_SET_SPA"] + base_chips)[:6]
                else:
                    p1_chips = ([guide_chip] + base_chips)[:6]
                if is_spa_perch:
                    p1_prompt = re.sub(
                        r"CINEMATIC ELEVATED HIGH-ANGLE PERCH[^.]*\.",
                        (
                            f"BOUTIQUE PET SPA TOWEL-SHELF PERCH CLOSE-UP: camera framed directly onto the open cream wooden spa towel shelf of @REF_SET_SPA "
                            f"with boxy blue-grey @XamDaiCa (clearly displaying his TWO SHORT CHUBBY BLUE-GREY CLAY ARMS AND 3-TOED PAWS matching @REF_XAM_DAI_CA, wearing round black sunglasses on his forehead) "
                            f"sitting squarely INSIDE/ON the open cream wooden shelf cubby right beside neatly rolled fluffy white clay spa towels, pastel shampoo bottles, pastel-pink & cream ceramic tiles, and the deep crimson velvet VIP curtain."
                        ),
                        p1_prompt,
                        flags=re.I,
                    )
                    perch_prefix = (
                        "SPA TOWEL-SHELF PERCH LOCK [02d]: strictly match @REF_SET_SPA's open cream wooden towel shelf stacked with rolled white clay spa towels, "
                        "pastel-pink & cream ceramic-tiled walls, and deep crimson velvet VIP curtain — @XamDaiCa sits squarely ON the cream wooden towel shelf (NOT on the floor! "
                        "STRICTLY ZERO oak TV console, ZERO honey-oak hardwood floor planks, ZERO living-room sofa, ZERO terracotta breeze-block wall!). "
                    )
                else:
                    p1_prompt = re.sub(
                        r"CINEMATIC ELEVATED HIGH-ANGLE PERCH[^.]*\.",
                        (
                            f"LOW KNEE-HIGH OAK TV CONSOLE SHOT: camera at low eye-level matching @{guide_chip} "
                            f"showing the LOW knee-high 3-bay open-center-shelf oak TV cabinet with its short tapered wooden legs resting directly "
                            f"on the honey-oak floor planks visible at the bottom of the frame (strictly a LOW knee-high TV console — "
                            f"NEVER a tall counter, NEVER waist-high, NEVER a wooden railing!), with boxy blue-grey @XamDaiCa (clearly showing his TWO SHORT CHUBBY BLUE-GREY CLAY ARMS AND 3-TOED PAWS on his chest matching Episode 1B!) sitting "
                            f"on the empty oak TV cabinet top beside the terracotta breeze-block column."
                        ),
                        p1_prompt,
                        flags=re.I,
                    )
                    p1_prompt = re.sub(r"\bhigh atop\b", "sitting cleanly on top of", p1_prompt, flags=re.I)
                    p1_prompt = re.sub(r"looking diagonally downward across", "looking cleanly across", p1_prompt, flags=re.I)
                    perch_living_ref = (
                        "LIVING-ROOM TV CONSOLE PERCH LOCK [02d]: strictly match @REF_SET_LIVING_V2's 3-bay open-center-shelf 4-legged warm-oak TV console "
                        "flush between the balcony glass door (left) and red terracotta breeze-block partition (right) with open smooth honey-oak floor planks below "
                        "(STRICTLY NO wooden chair armrest or chair back jutting across the bottom foreground!), and ensure @XamDaiCa (~50%-55% of console height) "
                        "clearly displays his TWO SHORT CHUBBY BLUE-GREY CLAY ARMS AND 3-TOED PAWS on his boxy chest matching Episode 1B! "
                        if is_living_perch
                        else ""
                    )
                    perch_prefix = (
                        perch_living_ref
                        + f"SINGLE-CABINET SHELF LOCK: strictly ONLY ONE LOW knee-high oak TV cabinet (with visible short wooden legs on floor) "
                        f"matching @{guide_chip} (NEVER make the cabinet tall/waist-high and NEVER draw a second TV cabinet!). "
                        f"STRICT UNIT 802 HONEY-OAK HARDWOOD FLOOR LOCK: the floor visible beneath the low oak TV cabinet's short tapered wooden legs "
                        f"MUST be continuous smooth elongated warm golden honey-oak hardwood floor planks with natural longitudinal woodgrain matching Unit 802 "
                        f"(STRICTLY ZERO square ceramic tiles, ZERO red terracotta floor tiles, ZERO cement grout grid, ZERO brick/stone pavers, and ZERO dark blocky grooves!). "
                    )
            else:
                base_chips = [c for c in p1_chips if c != guide_chip]
                if len(base_chips) + 1 > 6 and any(c.startswith("KF_") or c.startswith("V3KF_") for c in base_chips):
                    base_chips = [c for c in base_chips if not c.startswith("REF_SET_")]
                # Fix 4: Dense 4-6 char 6-chip packing via 1-chip REF_PETS_TRIO composite sheet
                trio_ref_path = ep_dir.parent.parent / "flow_upload_refs" / "REF_PETS_TRIO.png"
                pet_ref_set = {"REF_MUOP_CAM", "REF_CAU_VANG", "REF_XAM_DAI_CA"}
                present_pet_refs = [c for c in base_chips if c in pet_ref_set]
                if trio_ref_path.exists() and len(present_pet_refs) >= 2 and (len(base_chips) + 1 > 6):
                    non_pet_chips = [c for c in base_chips if c not in pet_ref_set]
                    room_or_kf = [c for c in non_pet_chips if c.startswith("REF_SET_") or re.match(r"^(?:V\d+)?KF_", c)]
                    other_refs = [c for c in non_pet_chips if c not in room_or_kf]
                    base_chips = room_or_kf + ["REF_PETS_TRIO"] + other_refs
                    p1_prompt = (
                        f"TRIO PET REFERENCE SHEET LOCK (@REF_PETS_TRIO): match exact pet models and relative heights from @REF_PETS_TRIO "
                        f"(left = upright 1:3 pear-bellied orange tabby cat @MuopCam in lime-green bib; "
                        f"center = slightly taller upright bipedal golden puppy @CauVang in red wool vest; "
                        f"right = upright boxy brick-shaped blue-grey cat @XamDaiCa with round black sunglasses on forehead and two chubby arms) "
                        f"— render ONLY the specific pet(s) listed in this shot at their exact @{guide_chip} positions! "
                    ) + p1_prompt
                p1_chips = ([guide_chip] + base_chips)[:6]
                perch_prefix = ""

            # Secondary Cast Auto-Chip Guard (prevents off-model Grandma/Grey Cat whenever referenced in raw_action_detail!)
            if ("grandma" in raw_act_low or "bà nội" in raw_act_low or "@batron" in raw_act_low) and "REF_BA_TRON" not in p1_chips:
                if len(p1_chips) < 6:
                    p1_chips.append("REF_BA_TRON")
                p1_prompt += " SECONDARY CAST MODEL LOCK: grandma shown in frame MUST strictly match compact plump gourd-shaped hand-sculpted matte plasticine clay @BaTron from @REF_BA_TRON (visible handmade clay facets, black velvet hair coil, lavender traditional shirt, black beauty mole — NEVER a realistic human grandma!)."
            if ("grey cat" in raw_act_low or "gray cat" in raw_act_low or "@xamdaica" in raw_act_low) and "REF_XAM_DAI_CA" not in p1_chips and "REF_PETS_TRIO" not in p1_chips:
                if len(p1_chips) < 6:
                    p1_chips.append("REF_XAM_DAI_CA")
                p1_prompt += " SECONDARY CAST MODEL LOCK: the grey cat on the TV shelf MUST strictly match boxy rectangular brick-shaped @XamDaiCa from @REF_XAM_DAI_CA wearing round black sunglasses on forehead (NEVER a realistic curled-up furry cat!)."

            kitchen_prefix = ""
            if (shot.get("set_id") or "").upper() == "SET_KITCHEN":
                kf_anchor_in_chips = next((c for c in p1_chips if re.match(r"^(?:V\d+)?KF_", c)), None)
                kitchen_ref_tag = f"@{kf_anchor_in_chips}" if kf_anchor_in_chips else "@REF_SET_KITCHEN"
                is_med_close = shot_type_up == "MACRO_INSERT" or bool(shot.get("medium_table_closeup"))
                has_cuc_bot = any(c["id"] == "char_cuc_bot" for c in shot["characters_left_to_right"])
                if sg_mode_up == "TABLETOP_WAIST_UP":
                    kitchen_prefix = (
                        f"TIGHT DIRECT TABLETOP WAIST-UP ZOOM LOCK: strictly follow @{guide_chip}'s zoomed-in waist-up camera framing cropped strictly from the warm honey-oak dining tabletop / highchair tray upward "
                        f"(ZERO floor planks visible below the tabletop, ZERO floor pets, ZERO left living-room TV console!), preserving the warm golden morning lighting, cream kitchen cabinets, and tiled backsplash of {kitchen_ref_tag}. "
                        f"SINGLE DINING TABLE LOCK [02d]: the zoomed foreground honey-oak tabletop at the bottom edge of the frame is the ONLY dining table in the kitchen (STRICTLY NO second empty wooden dining table behind the characters!). "
                    )
                elif sg_mode_up == "HUMAN_WAIST_UP":
                    kitchen_prefix = (
                        f"TIGHT DIRECT KITCHEN WAIST-UP TWO-SHOT ZOOM LOCK: strictly follow @{guide_chip}'s zoomed-in waist-up portrait framing cropped cleanly from human waist/hip upward "
                        f"against the sunlit cream upper kitchen cabinets, tiled backsplash, and warm pendant lighting of {kitchen_ref_tag} "
                        f"(STRICTLY ZERO floor planks, ZERO pets, ZERO baby highchair, and ZERO second table visible in frame!). "
                    )
                elif sg_mode_up == "MACRO_TABLETOP_SCREW":
                    kitchen_prefix = (
                        f"TIGHT MACRO TABLETOP EVIDENCE CLOSE-UP LOCK: strictly follow @{guide_chip}'s tight overhead-angled tabletop macro framing on the warm honey-oak wood grain / white baby porridge smear "
                        f"revealing the tiny gleaming gold-plated skull-shaped screw right beside boxy blue-grey @XamDaiCa's short chubby 3-toed blue-grey clay paw "
                        f"(STRICTLY ZERO distant humans, ZERO wide room walls, ZERO second table in frame!). "
                    )
                elif sg_mode_up == "PET_TABLE_EDGE_PUSH":
                    has_xam_only = any(c["id"] == "char_xam_dai_ca" for c in shot["characters_left_to_right"]) and not any(c["id"] == "char_muop_cam" for c in shot["characters_left_to_right"])
                    if has_xam_only:
                        kitchen_prefix = (
                            f"TIGHT DIRECT TABLETOP INSPECTION ZOOM LOCK: strictly follow @{guide_chip}'s zoomed-in tabletop close-up showing ONLY boxy blue-grey clay cat @XamDaiCa "
                            f"(with TWO distinct short chubby blue-grey 3-toed clay arms/paws matching @REF_XAM_DAI_CA!) standing right beside the white ceramic baby porridge bowl extending one short chubby grey clay paw "
                            f"to push white porridge aside exposing a tiny gleaming gold-plated skull-shaped screw on the warm honey-oak tabletop "
                            f"(STRICTLY ZERO humans, ZERO yellow baby highchair, and ZERO second table in frame!). "
                        )
                    else:
                        kitchen_prefix = (
                            f"TIGHT DIRECT TABLETOP-EDGE ACTION ZOOM LOCK: strictly follow @{guide_chip}'s zoomed-in right-tabletop close-up showing ONLY @MuopCam standing upright on the 45cm wooden dining chair seat "
                            f"leaning both short orange clay paws forward across the 75cm warm honey-oak dining tabletop to physically push the small dark ceramic bowl of dark-brown braised beef out from behind the cream ceramic teapot toward the white baby porridge bowl, "
                            f"while upright @CauVang stands on the honey-oak floor planks right beside the wooden dining chair looking up at @MuopCam and waving his paws in panic "
                            f"(STRICTLY ZERO humans, ZERO yellow baby highchair, and ZERO second table in frame!). "
                        )
                elif sg_mode_up == "PET_FLOOR_CLOSEUP":
                    pet_handles_k = " and ".join(c.get("handle_pascal", "") for c in shot["characters_left_to_right"]) or "@MuopCam and @CauVang"
                    kitchen_prefix = (
                        f"TIGHT DIRECT FLOOR-LEVEL PET ZOOM LOCK: strictly follow @{guide_chip}'s floor close-up zoomed directly onto ONLY {pet_handles_k} (~48%-58% vertical frame height) "
                        f"standing upright on continuous smooth warm golden honey-oak hardwood floor planks beside the wooden dining chair and oak dining table leg — "
                        f"PROPORTIONAL PET-TO-CHAIR & TABLE HEIGHT LOCK (MATCHING WIDE KITCHEN): compact cats reach right up to the wooden dining chair seat height (~60% of table height) "
                        f"and upright @CauVang's tall pointed ear rises clearly ABOVE the chair seat reaching ~80% up right near the underside apron of the oak dining table "
                        f"(STRICTLY NEVER shrink the pets tiny below the chair legs, NEVER draw a giant towering table or giant chair, and STRICTLY ZERO humans, ZERO yellow baby highchair, and ZERO refrigerator in frame!). "
                    )
                else:
                    framing_clause = (
                        f"FOLLOW @{guide_chip}'s closer medium-table framing and shallow miniature depth-of-field while strictly keeping the warm golden lighting, honey-oak table props, and cast fidelity of {kitchen_ref_tag}! "
                        if is_med_close
                        else f"strictly match the warm golden indoor layout of {kitchen_ref_tag} (terracotta breeze-block column and brushed-silver refrigerator strictly on the LEFT, oak dining table and solid cream upper kitchen cabinets + tiled backsplash on the CENTER-RIGHT, warm ceiling pendant light, strictly NO bright window behind characters, NO extra window cut into the kitchen wall, NO stray wooden cabinet in the bottom-right foreground, and NO mirrored fridge on the right!). "
                    )
                    highchair_clause = (
                        "Make sure the pastel-yellow baby highchair is a distinct 4-legged splayed chair with open honey-oak floor planks "
                        "clearly visible between its four slender legs — strictly NEVER fuse it into a solid yellow panel attached to the dining table. "
                        if has_cuc_bot
                        else ""
                    )
                    kitchen_prefix = (
                        "KITCHEN ORIENTATION & LIGHTING LOCK: "
                        + framing_clause
                        + highchair_clause
                    )
            elif (shot.get("set_id") or "").upper() == "SET_SPA":
                kf_anchor_in_chips = next((c for c in p1_chips if re.match(r"^(?:V\d+)?KF_", c)), None)
                spa_ref_tag = f"@{kf_anchor_in_chips}" if kf_anchor_in_chips else "@REF_SET_SPA"
                pet_handles_spa = ", ".join(c.get("handle_pascal", "") for c in shot["characters_left_to_right"])
                if sg_mode_up == "SPA_TUB_CLOSEUP":
                    kitchen_prefix = (
                        f"TIGHT DIRECT BOUTIQUE PET SPA BUBBLE-TUB & GROOMING-TABLE ZOOM LOCK: strictly follow @{guide_chip}'s zoomed-in framing on the pastel-pink & honey-oak grooming table and brushed stainless-steel herbal bubble bath tub "
                        f"(filled with soft matte-white clay foam bubbles and green herbal leaves) against the pastel-pink and cream ceramic-tiled walls of {spa_ref_tag} "
                        f"(STRICTLY match {spa_ref_tag}'s warm pastel clay diorama style — ZERO living-room sofa, ZERO kitchen fridge!). "
                    )
                elif sg_mode_up == "SPA_GROOMING_TABLE":
                    if expects_tub_dog:
                        kitchen_prefix = (
                            f"TIGHT DIRECT BOUTIQUE PET SPA GROOMING-TABLE & BUBBLE-TUB ZOOM LOCK: strictly follow @{guide_chip}'s framing showing BOTH "
                            f"the elevated pastel-pink & honey-oak grooming table (LEFT, with @MuopCam standing on top) AND the lower brushed stainless-steel "
                            f"herbal bubble bath tub (RIGHT, with @CauVang sitting CHEST-DEEP INSIDE beneath opaque white clay foam bubbles, head compact and visibly LOWER than @MuopCam!) "
                            f"against the pastel-pink & cream ceramic-tiled walls and clean matte cream square ceramic spa floor tiles (STRICTLY ZERO wooden floor planks!) "
                            f"of {spa_ref_tag} (STRICTLY match {spa_ref_tag}'s warm pastel clay diorama palette — ZERO living-room sofa, ZERO kitchen fridge!). "
                        )
                    else:
                        kitchen_prefix = (
                            f"TIGHT DIRECT BOUTIQUE PET SPA GROOMING-TABLE ZOOM LOCK: strictly follow @{guide_chip}'s close-up framing centered on the pastel-pink & honey-oak pet grooming table against the pastel-pink and cream ceramic-tiled walls of {spa_ref_tag} "
                            f"(STRICTLY match {spa_ref_tag}'s warm pastel clay diorama palette — ZERO living-room sofa, ZERO kitchen fridge!). "
                        )
                elif sg_mode_up == "PET_FLOOR_CLOSEUP":
                    kitchen_prefix = (
                        f"TIGHT DIRECT BOUTIQUE PET SPA FLOOR-LEVEL ZOOM LOCK: strictly follow @{guide_chip}'s low floor close-up zoomed directly onto ONLY {pet_handles_spa} (~48%-58% vertical frame height) "
                        f"standing upright on the clean matte cream tiled floor right beside the open cream spa towel shelf stacked with fluffy rolled white clay towels and the parted deep crimson velvet VIP storage curtain of {spa_ref_tag} "
                        f"(STRICTLY ZERO living-room sofa, ZERO sheepskin rug, ZERO kitchen cabinets, ZERO unreferenced humans!). "
                    )
                elif sg_mode_up == "HUMAN_WAIST_UP":
                    kitchen_prefix = (
                        f"TIGHT DIRECT BOUTIQUE PET SPA WAIST-UP PORTRAIT ZOOM LOCK: strictly follow @{guide_chip}'s zoomed-in waist-up portrait framing inside {spa_ref_tag} "
                        f"against the pastel-pink & cream ceramic tiled walls and warm-oak back service doorway (cropped cleanly from waist upward — STRICTLY ZERO floor pets, ZERO living-room sofa, ZERO kitchen fridge!). "
                    )
                elif shot_type_up == "HIGH_ANGLE_PERCH":
                    kitchen_prefix = (
                        f"TIGHT DIRECT BOUTIQUE PET SPA SHELF-PERCH ZOOM LOCK: strictly follow @{guide_chip}'s high perch close-up on boxy blue-grey @XamDaiCa "
                        f"(with TWO distinct short chubby blue-grey 3-toed clay arms/paws matching @REF_XAM_DAI_CA!) sitting calmly on the open cream spa towel shelf beside stacked rolled fluffy white towels and the deep crimson velvet curtain of {spa_ref_tag} "
                        f"(STRICTLY ZERO living-room TV console or sofa!). "
                    )
                else:
                    kitchen_prefix = (
                        f"BOUTIQUE PET SPA ORIENTATION & ARCHITECTURE LOCK [02d]: strictly match the exact room layout, pastel-pink & cream ceramic-tiled walls, matte cream tiled floor, 3200K glowing round pendant lamp, "
                        f"back-left cream towel shelf stacked with fluffy rolled white towels, parted deep crimson velvet VIP storage curtain, center-front pastel-pink & honey-oak grooming table, center-right stainless-steel herbal bubble bath tub, and back-right slightly ajar warm-oak service doorway of {spa_ref_tag} "
                        f"(STRICTLY ZERO living-room sofa, ZERO kitchen fridge, ZERO terracotta breeze-block partition!). "
                    )
            elif sg_mode_up == "HUMAN_WAIST_UP":
                kitchen_prefix = (
                    f"TIGHT DIRECT WAIST-UP TWO-SHOT ZOOM LOCK: strictly follow @{guide_chip}'s zoomed-in waist-up portrait framing "
                    f"cropping strictly at human waist/hip level (STRICTLY ZERO floor planks, ZERO sheepskin rug, ZERO pets, and ZERO low oak TV console visible below the frame!). "
                )
            elif sg_mode_up == "PET_FLOOR_CLOSEUP":
                set_up_cur = (shot.get("set_id") or "").upper()
                pet_handles_cur = " and ".join(c.get("handle_pascal", "") for c in shot["characters_left_to_right"]) or "@MuopCam and @CauVang"
                if set_up_cur == "SET_HALLWAY":
                    kitchen_prefix = (
                        f"TIGHT DIRECT HALLWAY FLOOR-LEVEL PET ZOOM LOCK: strictly follow @{guide_chip}'s low floor close-up zoomed directly onto ONLY {pet_handles_cur} (~48%-56% vertical frame height) "
                        f"on the clean matte beige square ceramic apartment corridor floor tiles right outside warm-oak Door 802 of @REF_SET_HALLWAY_802 "
                        f"(STRICTLY ZERO living-room sofa, ZERO fluffy sheepskin rug, ZERO oak TV console, ZERO kitchen cabinets!). "
                    )
                elif set_up_cur == "SET_FOYER":
                    kitchen_prefix = (
                        f"TIGHT DIRECT FOYER FLOOR-LEVEL PET ZOOM LOCK: strictly follow @{guide_chip}'s low floor close-up zoomed directly onto ONLY {pet_handles_cur} (~48%-56% vertical frame height) "
                        f"on warm honey-oak entrance foyer floor planks beside the white louvered shoe cabinet and front entrance door of @REF_SET_FOYER_ENTRANCE "
                        f"(STRICTLY ZERO living-room sofa, ZERO fluffy sheepskin rug, ZERO oak TV console!). "
                    )
                else:
                    kitchen_prefix = (
                        f"TIGHT DIRECT FLOOR-LEVEL PET ZOOM LOCK: strictly follow @{guide_chip}'s low floor close-up zoomed directly onto ONLY {pet_handles_cur} (~48%-55% vertical frame height) "
                        f"on the clean bare smooth warm honey-oak hardwood floor planks running front-to-back (STRICTLY ZERO white sheepskin rug or floor mat; STRICTLY ZERO standing humans, ZERO oak TV console top, and ZERO ceiling visible in frame!). "
                    )
            elif sg_mode_up == "MACRO_FLOOR_SHARDS":
                kitchen_prefix = (
                    f"TIGHT DIRECT MACRO FLOOR INSERT LOCK: strictly follow @{guide_chip}'s downward macro close-up zoomed directly onto the jagged broken pale-green celadon ceramic vase shards and scattered green-blue 500,000 VND banknotes "
                    f"on the clean bare smooth warm honey-oak hardwood floor planks running front-to-back (STRICTLY ZERO white sheepskin rug or floor mat; STRICTLY tight macro close-up — ZERO wide living-room walls, ZERO ceiling, ZERO full sofa, ZERO intact vase!). "
                )

            tabletop_lock = (shot.get("tabletop_continuity_lock") or "").strip()
            if tabletop_lock:
                tabletop_lock += " "
            floor_lock = (shot.get("floor_prop_continuity_lock") or "").strip()
            if floor_lock:
                floor_lock += " "

            char_handles = ", ".join(c.get("handle_pascal", "") for c in shot["characters_left_to_right"])
            p1_prompt = (
                kitchen_prefix
                + tabletop_lock
                + floor_lock
                + perch_prefix
                + f"3D METRIC STANDEE SCALE-LOCK: follow the exact 3D placement, camera framing, furniture scale, "
                f"and exact character height ratios shown in @{guide_chip}; re-render cleanly as a real physical stop-motion "
                f"real hand-sculpted Aardman-style matte plasticine clay puppets with visible thumbprints and uneven matte clay facets on a physical miniature tabletop diorama set, solid matte-black bead eyes on pets; {char_handles}) with grounded contact shadows. "
            ) + p1_prompt
            p1_prompt = _sanitize_p1_absent_cast_and_repoussoir(p1_prompt, shot, guide_chip)

        if not has_3d_start:
            p1_chips = p1_chips[:6]

        p1_jobs.append(
            {
                "shotId": sid,
                "isGridJob": False,
                "combo3dMode": shot.get("combo_3d_mode") if use_3d_layout_guide else None,
                "outputKeyframeName": kf_name,
                "targetDownloadResolution": "2K",
                "videoRenderTier": tier,
                "skip_due_to_cached_reuse": tier == "REUSE_CACHED_VIDEO_0CREDIT",
                "skip_due_to_tail_chain": False,
                "chainSourceShotId": sb["shots"][idx - 1]["shot_id"] if chain_tail else None,
                "chips": p1_chips,
                "prompt": p1_prompt,
            }
        )

        # Skill 03i: Prepend Cross-Shot BRIDGE AI (Veo 3.1 First & Last Frame) job connecting [KF_prev -> KF_curr]
        if sid in bridge_map:
            binfo = bridge_map[sid]
            prev_sid_b = binfo["from_shot_id"]
            bt_clean = {k: v for k, v in binfo.items() if k != "motion_desc"}
            if shot.get("bridge_transition") != bt_clean:
                shot["bridge_transition"] = bt_clean
                sb_mutated = True
            bridge_prompt = (
                f"SMOOTH CONTINUOUS ONE-TAKE 3D DIORAMA CAMERA BRIDGE (12fps stop-motion animation filmed on twos, "
                f"hand-sculpted chalky matte plasticine clay miniature set, zero specular highlights, zero CGI sheen, zero morphing): "
                f"{binfo['motion_desc']}, seamlessly connecting exact Frame 0 (@KF_{prev_sid_b}) into the exact final frame (@KF_{sid}) "
                f"while all clay characters hold natural resting closed-mouth postures. Clean quiet room tone, strictly NO speech, NO background music, NO text, NO subtitles."
            )
            p2_jobs.append(
                {
                    "shotId": f"{sid}_bridge",
                    "isCrossShotBridge": True,
                    "bridgeType": binfo["bridge_type"],
                    "bridgeFromShotId": prev_sid_b,
                    "bridgeToShotId": sid,
                    "bridgeStartKeyframe": f"{prev_sid_b}_start.png",
                    "bridgeEndKeyframe": f"{sid}_start.png",
                    "videoRenderTier": "VEO_BRIDGE_FIRST_LAST",
                    "combo3dMode": "I_CROSS_SHOT_BRIDGE",
                    "forceFramesMode": True,
                    "skipFlowVideo": False,
                    "motionStillPreset": None,
                    "motionStillDurationSec": None,
                    "preferredModel": "veo-fast",
                    "durationBucketSec": bridge_bucket_sec,
                    "chips": [f"KF_{prev_sid_b}", f"KF_{sid}"],
                    "prompt": bridge_prompt,
                }
            )
            tier_counts["VEO_BRIDGE_FIRST_LAST"] = tier_counts.get("VEO_BRIDGE_FIRST_LAST", 0) + 1

        # Method B Bridge AI End-Frame + Veo First-Last-Frame Video
        has_3d_end = is_bridge_b and (ep_dir / "guides_3d" / f"{sid}_end_guide.png").exists()
        if is_bridge_b and has_3d_end:
            end_kf_name = f"KF_{sid}_END"
            end_guide_chip = f"GUIDE_{sid}_END"
            if shot.get("anchor_chips"):
                end_p1_chips = ([end_guide_chip, kf_name] + [c for c in shot["anchor_chips"] if not re.match(r"^(?:V\d+)?KF_", c)])[:6]
            else:
                end_p1_chips = ([end_guide_chip, kf_name] + pet_first_char_chips)[:6]
            end_prompt = (
                f"3D BRIDGE END-FRAME SCALE-LOCK: match the exact room lighting, upper cabinets, tiled backsplash, fridge, honey-oak floor, clay style, and texture of @{kf_name}, "
                f"re-framing character/camera positions strictly to match the 3D blueprint @{end_guide_chip} (all humans keep feet firmly on the floor or sit naturally in chairs — strictly NO standing on chair seats and NO blank missing cabinets!). "
                + (shot["prompts"].get("nano_banana_end_prompt") or shot["prompts"]["nano_banana_start_prompt"])
            )
            p1_jobs.append(
                {
                    "shotId": f"{sid}_end",
                    "isGridJob": False,
                    "isBridgeEndJob": True,
                    "combo3dMode": "B_BRIDGE_FIRST_LAST",
                    "outputKeyframeName": end_kf_name,
                    "outputRelPath": f"renders/{sid}_end.png",
                    "targetDownloadResolution": "2K",
                    "videoRenderTier": "VEO_BRIDGE_FIRST_LAST",
                    "skip_due_to_cached_reuse": False,
                    "skip_due_to_tail_chain": False,
                    "chainSourceShotId": sid,
                    "chips": end_p1_chips,
                    "prompt": end_prompt,
                }
            )
            p2_jobs.append(
                {
                    "shotId": sid,
                    "videoRenderTier": "VEO_BRIDGE_FIRST_LAST",
                    "combo3dMode": "B_BRIDGE_FIRST_LAST",
                    "forceFramesMode": True,
                    "skipFlowVideo": False,
                    "motionStillPreset": None,
                    "motionStillDurationSec": None,
                    "preferredModel": "veo-fast",
                    "durationBucketSec": dur_bucket,
                    "chips": [kf_name, end_kf_name],
                    "prompt": shot["prompts"]["veo_movement_prompt"],
                }
            )
            continue

        # Phase 2 Video Routing: Default `frames` (Khung hình 1-Chip [KF_*] + Local RVC v2 Timbre Lock) or `ingredients` override
        voice_chip = f"VOICE_{speaker['id'].replace('char_', '').upper()}" if speaker else None
        raw_p2_prompt = shot["prompts"]["veo_movement_prompt"]
        use_frames_default = resolved_video_mode == "frames"
        if use_frames_default:
            video_chips = [kf_name]
            p2_prompt = re.sub(r"\s{2,}", " ", re.sub(r"@VOICE_[A-Z0-9_]+\s*", "", raw_p2_prompt)).strip()
            force_frames = True
        else:
            video_chips = [kf_name, voice_chip] if voice_chip else [kf_name]
            p2_prompt = raw_p2_prompt
            force_frames = tier == "VEO_FAST_SILENT"
        skip_flow_video = tier in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT")
        dense_min_chars = int(opt_cfg.get("dense_wide_720p_min_chars", 4))
        max_head_px = float(opt_cfg.get("small_speaker_head_720p_max_px", 60))
        max_body_pct = float(opt_cfg.get("small_speaker_body_720p_max_pct", 12.0))
        head_box = (speaker.get("projected_head_bbox_start") or {}) if speaker else {}
        sp_head_w = float(head_box.get("width") or 999.0)
        sp_head_h = float(head_box.get("height") or 999.0)
        sp_body_pct = float(speaker.get("projected_body_height_pct_start") or 999.0) if speaker else 999.0
        is_small_mouth_speaker = (
            not skip_flow_video
            and speaker is not None
            and shot_type_up not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH")
            and (min(sp_head_w, sp_head_h) < max_head_px or sp_body_pct <= max_body_pct)
        )
        is_dense_wide = (
            not skip_flow_video
            and len(shot.get("characters_left_to_right", [])) >= dense_min_chars
            and shot_type_up not in ("MACRO_INSERT", "TOP_DOWN_INSERT", "HIGH_ANGLE_PERCH", "WORMS_EYE_LOW")
        )
        rec_res = "720p" if (is_small_mouth_speaker or is_dense_wide) else "360p"
        rec_reason = (
            "small_speaker_mouth"
            if is_small_mouth_speaker
            else ("dense_wide_ensemble" if is_dense_wide else "default_360p")
        )
        p2_jobs.append(
            {
                "shotId": sid,
                "videoRenderTier": tier,
                "useFramesMode": force_frames,
                "forceFramesMode": force_frames,
                "voiceChip": voice_chip,
                "affinitySpeaker": voice_chip,
                "skipFlowVideo": skip_flow_video,
                "motionStillPreset": still_preset,
                "motionStillDurationSec": still_dur,
                "preferredModel": "veo-fast" if tier == "VEO_FAST_SILENT" else "omni-flash",
                "durationBucketSec": dur_bucket,
                "recommendedGenRes": rec_res,
                "recommendedGenResReason": rec_reason,
                "chips": video_chips,
                "prompt": p2_prompt,
                "rawIngredientsPrompt": raw_p2_prompt,
            }
        )

    if sb_mutated and not dry_run:
        sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    total_shots = len(sb["shots"])
    flow_video_calls = (
        tier_counts["OMNI_FLASH_DIALOGUE"]
        + tier_counts["VEO_FAST_SILENT"]
        + tier_counts.get("VEO_BRIDGE_FIRST_LAST", 0)
    )
    zero_credit_saved = tier_counts["REMOTION_MOTION_STILL_0CREDIT"] + tier_counts["REUSE_CACHED_VIDEO_0CREDIT"]
    savings_pct = round((zero_credit_saved / max(1, total_shots)) * 100.0, 1)

    # Exact Omni 1.2 Flash credit model: 1 credit/sec at 360p (+ Free 1080p/720p Upscale), 3 credits/sec at 720p
    baseline_720p_8s_credits = total_shots * 24
    est_credits_default_360p = 0
    est_credits_hybrid_720p_wide = 0
    recommended_720p_wide_shots: List[str] = []
    small_mouth_720p_shots: List[str] = []
    for j in p2_jobs:
        if j.get("skipFlowVideo"):
            continue
        d = int(j.get("durationBucketSec") or 6)
        est_credits_default_360p += d
        if j.get("recommendedGenRes") == "720p":
            recommended_720p_wide_shots.append(j["shotId"])
            if j.get("recommendedGenResReason") == "small_speaker_mouth":
                small_mouth_720p_shots.append(j["shotId"])
            est_credits_hybrid_720p_wide += d * 3
        else:
            est_credits_hybrid_720p_wide += d
    weighted_savings_pct = round(
        (1.0 - (est_credits_default_360p / max(1.0, float(baseline_720p_8s_credits)))) * 100.0,
        1,
    )

    # Build Smart Hybrid 2x2 Master Grid Phase 1 Plan (2x2 2K grids + crisp 2K solo exceptions for Motion-Stills & >=4-char ensembles)
    from scripts.ai_director_continuity_engine import plan_hybrid_2x2_grids

    series_dir = ep_dir.parent.parent
    grid_manifest_path = out_dir / "master_grids_manifest.json"
    hybrid_plan = plan_hybrid_2x2_grids(sb, cfg, series_dir=series_dir)
    prev_status = "AUTO_PLANNED_BY_MACRO_EXPORTER"
    if grid_manifest_path.exists():
        try:
            existing_gm = json.loads(grid_manifest_path.read_text(encoding="utf-8"))
            if existing_gm.get("continuity_status"):
                prev_status = existing_gm["continuity_status"]
        except Exception:
            pass
    if not dry_run:
        grid_manifest_path.write_text(
            json.dumps(
                {
                    "series_slug": series_slug,
                    "episode_id": episode_id,
                    "continuity_status": prev_status,
                    **hybrid_plan,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    p1_by_id = {j["shotId"]: j for j in p1_jobs}
    p1_grid_jobs: List[Dict[str, Any]] = []
    grid_member_ids: set[str] = set()
    for g in hybrid_plan.get("grids", []):
        gid = g["grid_id"]
        sids = list(g.get("shot_ids", []))
        grid_member_ids.update(sids)
        p1_grid_jobs.append(
            {
                "shotId": gid,
                "isGridJob": True,
                "gridId": gid,
                "layout": g.get("layout", "2x2"),
                "shotIds": sids,
                "roomAnchors": g.get("room_anchors", []),
                "outputKeyframeName": gid,
                "outputGridRelPath": f"renders/grids/{gid}.png",
                "targetDownloadResolution": str(g.get("resolution") or "2K").upper(),
                "videoRenderTier": "PHASE1_HYBRID_GRID_2X2",
                "skip_due_to_cached_reuse": False,
                "chips": list(g.get("chips", []))[:6],
                "prompt": g["prompt"],
            }
        )

    solo_reasons = hybrid_plan.get("solo_reasons", {})
    p1_hybrid_solo_jobs: List[Dict[str, Any]] = []
    for sid in hybrid_plan.get("solo_shot_ids", []):
        if sid in p1_by_id and sid not in grid_member_ids:
            sj = dict(p1_by_id[sid])
            sj["soloReason"] = solo_reasons.get(sid, "solo_2k")
            p1_hybrid_solo_jobs.append(sj)

    p1_hybrid_jobs = p1_grid_jobs + p1_hybrid_solo_jobs
    p1_hybrid_summary = {
        "planning_mode": hybrid_plan.get("planning_mode", "hybrid-2x2"),
        "total_shots": total_shots,
        "grid_count": len(p1_grid_jobs),
        "grid_covered_shots": sum(len(g["shotIds"]) for g in p1_grid_jobs),
        "solo_count": len(p1_hybrid_solo_jobs),
        "cached_skipped_count": len(hybrid_plan.get("cached_reuse_shot_ids", [])),
        "total_phase1_calls": len(p1_hybrid_jobs),
        "phase1_call_reduction_pct": round((1.0 - (len(p1_hybrid_jobs) / max(1, total_shots))) * 100.0, 1),
        "solo_reasons": solo_reasons,
    }

    skills_snap = compute_skills_catalog_snapshot(series_slug)
    manifest = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "skills_catalog_sha256": skills_snap["skills_catalog_sha256"],
        "shared_skills_applied": [s["name"] for s in skills_snap["shared_skills"]],
        "series_skills_applied": [s["name"] for s in skills_snap["series_skills"]],
        "default_video_mode": resolved_video_mode,
        "total_shots": total_shots,
        "use_3d_layout_guide": use_3d_layout_guide,
        "tail_chained_image_savings": sum(1 for j in p1_jobs if j["skip_due_to_tail_chain"]),
        "phase1_hybrid_summary": p1_hybrid_summary,
        "credit_budget_report": {
            "total_shots": total_shots,
            "flow_video_calls_needed": flow_video_calls,
            "zero_credit_video_shots_saved": zero_credit_saved,
            "direct_call_reduction_pct": savings_pct,
            "weighted_credit_savings_pct": weighted_savings_pct,
            "est_credits_default_360p": est_credits_default_360p,
            "est_credits_hybrid_720p_wide": est_credits_hybrid_720p_wide,
            "baseline_720p_8s_credits": baseline_720p_8s_credits,
            "recommended_720p_wide_shots": recommended_720p_wide_shots,
            "small_mouth_720p_shots": small_mouth_720p_shots,
            "tier_breakdown": tier_counts,
            "zero_credit_motion_still_ids": motion_still_ids,
            "zero_credit_cached_reuse_ids": cached_reuse_ids,
            "combo_ab_guides_attached": sum(1 for j in p1_jobs if any(c.startswith("GUIDE_") for c in j["chips"])),
            "combo_b_bridge_shots": [j["shotId"] for j in p2_jobs if j.get("videoRenderTier") == "VEO_BRIDGE_FIRST_LAST"],
        },
        "phase1_grid_jobs": p1_grid_jobs,
        "phase1_hybrid_image_jobs": p1_hybrid_jobs,
        "phase1_image_jobs": p1_jobs,
        "phase2_video_jobs": p2_jobs,
    }
    if dry_run:
        rep = manifest["credit_budget_report"]
        console.print(
            f"[bold cyan]🔍 [DRY-RUN] Flow Export Summary ({episode_id}, video_mode={resolved_video_mode}, use_3d_layout_guide={use_3d_layout_guide})[/bold cyan]\n"
            f"  • Phase 1 jobs={len(p1_jobs)} | 3D Guide chips attached={rep['combo_ab_guides_attached']}\n"
            f"  • Combo B Bridge AI shots={len(rep['combo_b_bridge_shots'])} {rep['combo_b_bridge_shots']}\n"
            f"  • Sample P1 chips: {[(j['shotId'], j['chips']) for j in p1_jobs[:4]]}\n"
            f"  • Sample P2 jobs: {[(j['shotId'], j['videoRenderTier'], 'frames' if j.get('useFramesMode') else 'ingredients', j.get('recommendedGenRes', '360p'), j.get('recommendedGenResReason', 'default_360p'), j['chips']) for j in p2_jobs[:6]]}\n"
            f"  • Auto-720p Shots ({len(rep['recommended_720p_wide_shots'])} total | {len(rep.get('small_mouth_720p_shots', []))} small-mouth <60px): {rep['recommended_720p_wide_shots']}\n"
            f"  • Sample P2 Bridge: {[(j['shotId'], j['videoRenderTier'], j['chips']) for j in p2_jobs if j.get('videoRenderTier') == 'VEO_BRIDGE_FIRST_LAST'][:3]}"
        )
        return None

    manifest_path = out_dir / "flow_zero_token_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also split into <= 8-shot micro-lots for ultra-low-token `browser` (`Model="flash"`) fallback
    num_lots = math.ceil(len(sb["shots"]) / lot_size)
    for l_idx in range(num_lots):
        s0, s1 = l_idx * lot_size, min(len(sb["shots"]), (l_idx + 1) * lot_size)
        lot_payload = {
            "lot_index": l_idx + 1,
            "shot_range": f"{sb['shots'][s0]['shot_id']}..{sb['shots'][s1 - 1]['shot_id']}",
            "subagent_instruction": (
                "Invoke with Model='flash', open 1 Flow tab, execute via single evaluate_script(waitForStableDom=false), "
                "NEVER call take_screenshot, SKIP any job with skipFlowVideo=true."
            ),
            "phase1_images": p1_jobs[s0:s1],
            "phase2_videos": [j for j in p2_jobs[s0:s1] if not j["skipFlowVideo"]],
        }
        (out_dir / f"lot_{l_idx + 1:02d}.json").write_text(
            json.dumps(lot_payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Zero-Token & Omni-Credit-Optimized Google Flow Batch Manifests")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--use-3d-layout-guide", action="store_true", default=None, help="Attach 3D Metric Standee guides (Combo A+B) to Phase 1/2 jobs (ON by default via studio.config.json)")
    parser.add_argument("--no-3d-layout-guide", action="store_true", help="Disable default 3D Metric Standee guide attachment")
    parser.add_argument("--video-mode", choices=["frames", "ingredients", "auto"], default=None, help="Override Phase 2 Flow video mode (default from studio.config.json: frames)")
    parser.add_argument("--dry-run", action="store_true", help="Print export plan without modifying episode JSON files")
    args = parser.parse_args()
    cfg = load_studio_config(args.series)
    default_3d = bool(cfg.get("director_and_grid_defaults", {}).get("enforce_3d_layout_guides_all_episodes", True))
    resolved_3d = False if args.no_3d_layout_guide else (True if args.use_3d_layout_guide else default_3d)
    mp = export_macros(
        cfg["active_series"],
        args.episode,
        use_3d_layout_guide=resolved_3d,
        dry_run=args.dry_run,
        video_mode=args.video_mode,
    )
    if mp is None:
        return
    mdata = json.loads(mp.read_text(encoding="utf-8"))
    rep = mdata["credit_budget_report"]
    tb = rep["tier_breakdown"]
    p1h = mdata.get("phase1_hybrid_summary", {})
    console.print(
        f"[bold green]✔ Exported Zero-Token & Credit-Optimized Flow Manifest -> {mp.parent}[/bold green]\n"
        f"  • Phase 1 Hybrid 2x2: {p1h.get('grid_count', 0)} Grid(s) ({p1h.get('grid_covered_shots', 0)} shots) + {p1h.get('solo_count', 0)} Solo 2K "
        f"= {p1h.get('total_phase1_calls', rep['total_shots'])}/{rep['total_shots']} image calls ({p1h.get('phase1_call_reduction_pct', 0.0)}% Phase 1 call reduction)\n"
        f"  • Phase 2 Videos: Total Shots={rep['total_shots']} | Flow Video Calls Needed={rep['flow_video_calls_needed']} | 0-Credit Video Saved={rep['zero_credit_video_shots_saved']} ({rep['direct_call_reduction_pct']}% calls)\n"
        f"  • Omni 360p+FreeUpscale Credits: ~{rep.get('est_credits_default_360p', 0)} cr (all-360p) | ~{rep.get('est_credits_hybrid_720p_wide', 0)} cr (auto-720p on {len(rep.get('recommended_720p_wide_shots', []))} shots incl. {len(rep.get('small_mouth_720p_shots', []))} small-mouth <60px) vs {rep.get('baseline_720p_8s_credits', 0)} cr baseline 720p/8s (-{rep['weighted_credit_savings_pct']}%)\n"
        f"  • Tiers: OMNI_FLASH_DIALOGUE={tb['OMNI_FLASH_DIALOGUE']} | VEO_FAST_SILENT={tb['VEO_FAST_SILENT']} | VEO_BRIDGE_FIRST_LAST={tb.get('VEO_BRIDGE_FIRST_LAST', 0)} {rep.get('combo_b_bridge_shots', [])} | REMOTION_MOTION_STILL_0CREDIT={tb['REMOTION_MOTION_STILL_0CREDIT']} {rep['zero_credit_motion_still_ids']} | REUSE_CACHED_VIDEO_0CREDIT={tb['REUSE_CACHED_VIDEO_0CREDIT']}"
    )


if __name__ == "__main__":
    main()
