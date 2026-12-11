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

    # Speaking shot routing -> OMNI_FLASH_DIALOGUE with safe minimum duration bucket (never clips speech!)
    dur_bucket = int(shot["duration_sec"])
    if auto_min_dur:
        syl = count_vn_syllables(speaker.get("dialogue_vi") or "")
        pre_sil = float((shot.get("audio_direction") or {}).get("pre_impact_silence_sec") or 0.0)
        is_climax = shot.get("narrative_phase") == "true_payoff_cliffhanger"
        if pre_sil >= 0.6 or is_climax or syl >= 14:
            dur_bucket = 8
        elif syl <= 6:
            dur_bucket = 4
        else:
            dur_bucket = 6
    return "OMNI_FLASH_DIALOGUE", None, None, dur_bucket


def export_macros(series_slug: str, episode_id: str) -> Path:
    cfg = load_studio_config(series_slug)
    opt_cfg = cfg.get("omni_credit_optimizer", {})
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    lot_size = int(cfg.get("low_token_browser_rules", {}).get("shots_per_subagent_lot", 8))

    out_dir = ep_dir / "flow_batches"
    out_dir.mkdir(parents=True, exist_ok=True)

    p1_jobs: List[Dict[str, Any]] = []
    p2_jobs: List[Dict[str, Any]] = []
    tier_counts: Dict[str, int] = {
        "OMNI_FLASH_DIALOGUE": 0,
        "VEO_FAST_SILENT": 0,
        "REMOTION_MOTION_STILL_0CREDIT": 0,
        "REUSE_CACHED_VIDEO_0CREDIT": 0,
    }
    motion_still_ids: List[str] = []
    cached_reuse_ids: List[str] = []
    sb_mutated = False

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
        for pid in shot.get("active_prop_ids", []):
            if pid == "prop_dep_to_ong_hong":
                prop_chips.append("REF_PROP_DEP_TO_ONG_HONG")
            elif pid == "prop_binh_gom_quy_den_15cu":
                prop_chips.append("REF_BINH_GOM_THAP")
            elif any(kw in raw_act_low for kw in ("bracelet", "jewelry", "banknotes", "duck ring", "vàng", "vòng vịt")):
                prop_chips.append("REF_HERO_PROPS")
        if "banknotes" in raw_act_low and "REF_HERO_PROPS" not in prop_chips:
            prop_chips.append("REF_HERO_PROPS")

        room_chip = f"REF_{shot['room_anchor_id'].upper()}"
        if room_chip == "REF_SET_LIVING" and (ep_dir.parent.parent / "flow_upload_refs" / "REF_SET_LIVING_V2.png").exists():
            room_chip = "REF_SET_LIVING_V2"
        char_chips = [room_chip] + char_only_chips + prop_chips
        anchor_chips = shot.get("anchor_chips")
        anchor_kf_sid = shot.get("anchor_keyframe_shot_id")
        if anchor_chips:
            p1_chips = list(anchor_chips)[:6]
            p1_prompt = shot.get("anchor_edit_prompt") or shot["prompts"]["nano_banana_start_prompt"]
        elif anchor_kf_sid:
            # 1-Chip Master Ensemble Anchor: preserves 100% identical 3D sculpted faces & room lighting across multi-character shots!
            p1_chips = [f"V3KF_{anchor_kf_sid}"]
            p1_prompt = shot.get("anchor_edit_prompt") or shot["prompts"]["nano_banana_start_prompt"]
        else:
            p1_chips = char_chips[:6]
            p1_prompt = shot["prompts"]["nano_banana_start_prompt"]
        p1_jobs.append(
            {
                "shotId": sid,
                "isGridJob": False,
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

        # Phase 2 STRICT 2-CHIP LOCK + 4-Tier Credit Routing
        voice_chip = f"VOICE_{speaker['id'].replace('char_', '').upper()}" if speaker else None
        video_chips = [kf_name, voice_chip] if voice_chip else [kf_name]
        skip_flow_video = tier in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT")
        p2_jobs.append(
            {
                "shotId": sid,
                "videoRenderTier": tier,
                "skipFlowVideo": skip_flow_video,
                "motionStillPreset": still_preset,
                "motionStillDurationSec": still_dur,
                "preferredModel": "veo-fast" if tier == "VEO_FAST_SILENT" else "omni-flash",
                "durationBucketSec": dur_bucket,
                "chips": video_chips,
                "prompt": shot["prompts"]["veo_movement_prompt"],
            }
        )

    if sb_mutated:
        sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")

    total_shots = len(sb["shots"])
    flow_video_calls = tier_counts["OMNI_FLASH_DIALOGUE"] + tier_counts["VEO_FAST_SILENT"]
    zero_credit_saved = tier_counts["REMOTION_MOTION_STILL_0CREDIT"] + tier_counts["REUSE_CACHED_VIDEO_0CREDIT"]
    savings_pct = round((zero_credit_saved / max(1, total_shots)) * 100.0, 1)

    # Estimate relative credit units (baseline: every shot on 8s Omni = 100%; Fast silent 4s = 40%, 6s Omni = 75%, 4s Omni = 50%, 0-credit = 0%)
    baseline_units = total_shots * 1.0
    optimized_units = 0.0
    for j in p2_jobs:
        t = j["videoRenderTier"]
        if t in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT"):
            continue
        elif t == "VEO_FAST_SILENT":
            optimized_units += 0.40
        else:
            d = j["durationBucketSec"]
            optimized_units += 0.55 if d == 4 else (0.78 if d == 6 else 1.0)
    weighted_savings_pct = round((1.0 - (optimized_units / max(0.01, baseline_units))) * 100.0, 1)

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

    manifest = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "total_shots": total_shots,
        "tail_chained_image_savings": sum(1 for j in p1_jobs if j["skip_due_to_tail_chain"]),
        "phase1_hybrid_summary": p1_hybrid_summary,
        "credit_budget_report": {
            "total_shots": total_shots,
            "flow_video_calls_needed": flow_video_calls,
            "zero_credit_video_shots_saved": zero_credit_saved,
            "direct_call_reduction_pct": savings_pct,
            "weighted_credit_savings_pct": weighted_savings_pct,
            "tier_breakdown": tier_counts,
            "zero_credit_motion_still_ids": motion_still_ids,
            "zero_credit_cached_reuse_ids": cached_reuse_ids,
        },
        "phase1_grid_jobs": p1_grid_jobs,
        "phase1_hybrid_image_jobs": p1_hybrid_jobs,
        "phase1_image_jobs": p1_jobs,
        "phase2_video_jobs": p2_jobs,
    }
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
    args = parser.parse_args()
    cfg = load_studio_config(args.series)
    mp = export_macros(cfg["active_series"], args.episode)
    mdata = json.loads(mp.read_text(encoding="utf-8"))
    rep = mdata["credit_budget_report"]
    tb = rep["tier_breakdown"]
    p1h = mdata.get("phase1_hybrid_summary", {})
    console.print(
        f"[bold green]✔ Exported Zero-Token & Credit-Optimized Flow Manifest -> {mp.parent}[/bold green]\n"
        f"  • Phase 1 Hybrid 2x2: {p1h.get('grid_count', 0)} Grid(s) ({p1h.get('grid_covered_shots', 0)} shots) + {p1h.get('solo_count', 0)} Solo 2K "
        f"= {p1h.get('total_phase1_calls', rep['total_shots'])}/{rep['total_shots']} image calls ({p1h.get('phase1_call_reduction_pct', 0.0)}% Phase 1 call reduction)\n"
        f"  • Phase 2 Videos: Total Shots={rep['total_shots']} | Flow Video Calls Needed={rep['flow_video_calls_needed']} | 0-Credit Video Saved={rep['zero_credit_video_shots_saved']} ({rep['direct_call_reduction_pct']}% calls / ~{rep['weighted_credit_savings_pct']}% est. credit burn)\n"
        f"  • Tiers: OMNI_FLASH_DIALOGUE={tb['OMNI_FLASH_DIALOGUE']} | VEO_FAST_SILENT={tb['VEO_FAST_SILENT']} | REMOTION_MOTION_STILL_0CREDIT={tb['REMOTION_MOTION_STILL_0CREDIT']} {rep['zero_credit_motion_still_ids']} | REUSE_CACHED_VIDEO_0CREDIT={tb['REUSE_CACHED_VIDEO_0CREDIT']}"
    )


if __name__ == "__main__":
    main()
