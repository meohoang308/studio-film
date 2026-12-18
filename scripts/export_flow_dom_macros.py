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

        room_chip = f"REF_{shot['room_anchor_id'].upper()}"
        if room_chip == "REF_SET_LIVING" and (ep_dir.parent.parent / "flow_upload_refs" / "REF_SET_LIVING_V2.png").exists():
            room_chip = "REF_SET_LIVING_V2"
        char_chips = [room_chip] + char_only_chips + prop_chips
        anchor_chips = shot.get("anchor_chips")
        anchor_kf_sid = shot.get("anchor_keyframe_shot_id")
        shot_type_up_pre = (shot.get("camera_shot_type") or "STANDARD_WIDE").upper()
        scene_block_key = (
            str(shot.get("scene_id") or ("NIGHT" if "night" in (shot.get("room_zone") or "").lower() else "DAY")),
            shot["room_anchor_id"].upper(),
        )
        is_room_wide = shot_type_up_pre not in tight_cam_set and not bool(shot.get("tight_framing_exempt"))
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

        if anchor_chips:
            p1_chips = list(anchor_chips)[:6]
            p1_prompt = shot.get("anchor_edit_prompt") or shot["prompts"]["nano_banana_start_prompt"]
        elif anchor_kf_sid:
            # 1-Chip Master Ensemble Anchor: preserves 100% identical 3D sculpted faces & room lighting across multi-character shots!
            p1_chips = [f"V3KF_{anchor_kf_sid}"]
            p1_prompt = shot.get("anchor_edit_prompt") or shot["prompts"]["nano_banana_start_prompt"]
        elif auto_master_sid and auto_master_sid != sid:
            # Skill 03h Law 4: Chain Room-Master Occupied Plate (`KF_<master_sid>`) alongside canonical character/set REFs (<= 6 chips)
            master_chip = f"KF_{auto_master_sid}"
            merged_chips = [room_chip, master_chip] + [c for c in (char_only_chips + prop_chips) if c not in (room_chip, master_chip)]
            p1_chips = merged_chips[:6]
            p1_prompt = (
                shot["prompts"]["nano_banana_start_prompt"]
                + f" ROOM-MASTER CONTINUITY LOCK: preserve the exact room architecture, lighting warmth, furniture scale, and character height proportions established in @{master_chip}."
            )
        else:
            p1_chips = char_chips[:6]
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

        if has_humans and not has_pets:
            p1_prompt = re.sub(r"while tiny bipedal clay pets[^.]*\.", ".", p1_prompt, flags=re.I)
            p1_prompt = re.sub(r"Accompanying house-pet[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt = re.sub(r"CANONICAL PET SCALE LOCK[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt = re.sub(r"UNIFIED LIVING-ROOM RUG LOCK[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt += " STRICT CAST LOCK: ONLY the listed human character(s) appear — strictly ZERO cats, ZERO dogs, ZERO pets anywhere on the floor or in the frame!"
        elif not has_humans:
            p1_prompt = re.sub(r"staging compact chair-fit humans[^,]*while\s*", "", p1_prompt, flags=re.I)
            if shot_type_up in ("HIGH_ANGLE_PERCH", "MACRO_INSERT"):
                p1_prompt = re.sub(r"AUTO SCALE-CAGE \[CHAIR-FIT[^.]*\.", "", p1_prompt, flags=re.I)
            p1_prompt += " STRICT CAST LOCK: ONLY the listed clay pet character(s) appear — strictly ZERO humans in frame!"

        if has_cau_vang and not expects_lying_dog:
            p1_prompt = (
                "STRICT BIPEDAL PUPPY POSTURE LOCK: @CauVang MUST stand upright anthropomorphically on TWO short hind legs "
                "like a standing teddy-bear doll matching @REF_CAU_VANG (both front arms hanging/gesturing freely at his sides, "
                "belly button visible below short red knitted vest — STRICTLY NEVER standing or sitting on four legs like a real quadruped dog!). "
            ) + p1_prompt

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
                # Sole spatial anchor for TV shelf perch shots: exclude wide REF_SET_* to avoid conflicting room/duplicate cabinet!
                base_chips = [c for c in p1_chips if not c.startswith("REF_SET_") and c != guide_chip]
                p1_chips = ([guide_chip] + base_chips)[:6]
                p1_prompt = re.sub(
                    r"CINEMATIC ELEVATED HIGH-ANGLE PERCH[^.]*\.",
                    (
                        f"LOW KNEE-HIGH OAK TV CONSOLE SHOT: camera at low eye-level matching @{guide_chip} "
                        f"showing the LOW knee-high oak TV cabinet with its short tapered wooden legs resting directly "
                        f"on the honey-oak floor planks visible at the bottom of the frame (strictly a LOW knee-high TV console — "
                        f"NEVER a tall counter, NEVER waist-high, NEVER a wooden railing!), with boxy blue-grey @XamDaiCa sitting "
                        f"on the empty oak TV cabinet top beside the terracotta breeze-block column."
                    ),
                    p1_prompt,
                    flags=re.I,
                )
                p1_prompt = re.sub(r"\bhigh atop\b", "sitting cleanly on top of", p1_prompt, flags=re.I)
                p1_prompt = re.sub(r"looking diagonally downward across", "looking cleanly across", p1_prompt, flags=re.I)
                perch_prefix = (
                    f"SINGLE-CABINET SHELF LOCK: strictly ONLY ONE LOW knee-high oak TV cabinet (with visible short wooden legs on floor) "
                    f"matching @{guide_chip} (NEVER make the cabinet tall/waist-high and NEVER draw a second TV cabinet!). "
                )
            else:
                base_chips = [c for c in p1_chips if c != guide_chip]
                if len(base_chips) >= 6 and any(c.startswith("KF_") or c.startswith("V3KF_") for c in base_chips):
                    base_chips = [c for c in base_chips if not c.startswith("REF_SET_")]
                p1_chips = ([guide_chip] + base_chips)[:6]
                perch_prefix = ""

            # Secondary Cast Auto-Chip Guard (prevents off-model Grandma/Grey Cat whenever referenced in raw_action_detail!)
            if ("grandma" in raw_act_low or "bà nội" in raw_act_low or "@batron" in raw_act_low) and "REF_BA_TRON" not in p1_chips:
                if len(p1_chips) < 6:
                    p1_chips.append("REF_BA_TRON")
                p1_prompt += " SECONDARY CAST MODEL LOCK: grandma shown in frame MUST strictly match compact plump gourd-shaped hand-sculpted matte plasticine clay @BaTron from @REF_BA_TRON (visible handmade clay facets, black velvet hair coil, lavender traditional shirt, black beauty mole — NEVER a realistic human grandma!)."
            if ("grey cat" in raw_act_low or "gray cat" in raw_act_low or "@xamdaica" in raw_act_low) and "REF_XAM_DAI_CA" not in p1_chips:
                if len(p1_chips) < 6:
                    p1_chips.append("REF_XAM_DAI_CA")
                p1_prompt += " SECONDARY CAST MODEL LOCK: the grey cat on the TV shelf MUST strictly match boxy rectangular brick-shaped @XamDaiCa from @REF_XAM_DAI_CA wearing round black sunglasses on forehead (NEVER a realistic curled-up furry cat!)."

            kitchen_prefix = ""
            if (shot.get("set_id") or "").upper() == "SET_KITCHEN":
                kf_anchor_in_chips = next((c for c in p1_chips if re.match(r"^(?:V\d+)?KF_", c)), None)
                kitchen_ref_tag = f"@{kf_anchor_in_chips}" if kf_anchor_in_chips else "@REF_SET_KITCHEN"
                is_med_close = shot_type_up == "MACRO_INSERT" or bool(shot.get("medium_table_closeup"))
                framing_clause = (
                    f"FOLLOW @{guide_chip}'s closer medium-table framing and shallow miniature depth-of-field while strictly keeping the warm golden lighting, honey-oak table props, and cast fidelity of {kitchen_ref_tag}! "
                    if is_med_close
                    else f"strictly match the warm golden indoor layout of {kitchen_ref_tag} (terracotta breeze-block column and brushed-silver refrigerator strictly on the LEFT, oak dining table and solid cream upper kitchen cabinets + tiled backsplash on the CENTER-RIGHT, warm ceiling pendant light, strictly NO bright window behind characters, NO extra window cut into the kitchen wall, NO stray wooden cabinet in the bottom-right foreground, and NO mirrored fridge on the right!). "
                )
                kitchen_prefix = (
                    "KITCHEN ORIENTATION & LIGHTING LOCK: "
                    + framing_clause
                    + "Make sure the pastel-yellow baby highchair (whenever present) is a distinct 4-legged splayed chair with open honey-oak floor planks "
                    "clearly visible between its four slender legs — strictly NEVER fuse it into a solid yellow panel attached to the dining table. "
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
                end_p1_chips = ([end_guide_chip, kf_name] + char_only_chips)[:6]
            end_prompt = (
                f"3D BRIDGE END-FRAME SCALE-LOCK: match the exact room lighting, clay style, and texture of @{kf_name}, "
                f"re-framing character/camera positions strictly to match the 3D blueprint @{end_guide_chip}. "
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
