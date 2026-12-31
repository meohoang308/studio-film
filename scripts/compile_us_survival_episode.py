"""
US Survival Documentary Gate 1 Compiler & Hybrid 16:9 Manifest Exporter
(`scripts/compile_us_survival_episode.py`).

Validates `episode_plan.json` against `zhs-01` & `zhs-02` laws:
  - Total US English narration words: 1,900 - 2,800 (~13-18 min at 150 WPM)
  - 6 Acts + Cold Open present
  - >= 2 Decision Forks (`decision_fork` object)
  - Zero Wikipedia dry openers & zero banned AI slop words
  - Hybrid motion budget: flow_motion <= 20%, wan_local <= 15%, total AI motion <= 30%, remotion_hud >= 20%
  - All `fact_ids` verified against `series/<slug>/.harness/fact_ledger.json`

Exports:
  - `flow_batches/master_grids_manifest.json` (`16:9` `2x2` Nano Banana Master Grids for `grid_parallax`)
  - `flow_batches/flow_zero_token_manifest.json` (`16:9` Hero Motion + Master Grids for `flow_browser_zero_token.mjs`)
  - `flow_batches/wan_local_queue.json` (`16:9` atmospheric weather B-roll queue for local ComfyUI Wan 2.2)
  - Stamps `STORY_AUDIT_PASS` in `.harness/pipeline_state.json`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, get_series_dir
from scripts.sync_and_audit_skills import compute_skills_catalog_snapshot

console = Console()

BANNED_OPENERS_RE = re.compile(r"(?i)(according to wikipedia|wikipedia states|in this video we will discuss|today we are going to talk about)")
BANNED_AI_WORDS_RE = re.compile(r"(?i)\b(delve|tapestry|testament|embark|ever-evolving|realm of|symphony of)\b")

STYLE_LOCK_SUFFIX = (
    "Dark graphic-novel tactical 3D diorama illustration, 16:9 widescreen, matte charcoal #0B111A shadows, "
    "steel storm blue #1E3A5F atmosphere, crisp rim lighting, emergency amber #F59E0B practical accents, "
    "inked architectural clarity, zero text, zero captions, zero watermarks, zero photoreal human faces."
)


def audit_episode_plan(ep_plan: Dict[str, Any], fact_ledger_ids: set[str]) -> Dict[str, Any]:
    beats: List[Dict[str, Any]] = ep_plan.get("beats") or []
    errors: List[str] = []
    warnings: List[str] = []

    if len(beats) < 40:
        errors.append(f"Too few visual beats ({len(beats)} < 40)")

    full_text = " ".join(str(b.get("narration_en") or "").strip() for b in beats)
    words = [w for w in re.split(r"\s+", full_text.strip()) if w]
    total_words = len(words)
    if not (1900 <= total_words <= 2800):
        errors.append(f"Narration word count {total_words} outside [1900..2800]")

    first_nar = " ".join(str(b.get("narration_en") or "") for b in beats[:3])
    if BANNED_OPENERS_RE.search(first_nar):
        errors.append("Cold open contains banned Wikipedia/dry explainer opener")

    slop_hits = sorted(set(m.group(0).lower() for m in BANNED_AI_WORDS_RE.finditer(full_text)))
    if slop_hits:
        errors.append(f"Banned AI buzzwords found in script: {slop_hits}")

    acts = sorted(set(int(b.get("act_number", -1)) for b in beats))
    expected_acts = [0, 1, 2, 3, 4, 5, 6]
    missing_acts = [a for a in expected_acts if a not in acts]
    if missing_acts:
        errors.append(f"Missing required acts (0=Cold Open, 1-6=Acts): {missing_acts}")

    forks = [b["beat_id"] for b in beats if isinstance(b.get("decision_fork"), dict)]
    if len(forks) < 2:
        errors.append(f"Need >= 2 Decision Forks, found {len(forks)}")

    tier_counts: Dict[str, int] = {"flow_motion": 0, "wan_local": 0, "grid_parallax": 0, "remotion_hud": 0}
    unknown_facts: List[str] = []
    for b in beats:
        tier = str(b.get("visual_tier") or "grid_parallax")
        if tier not in tier_counts:
            errors.append(f"Beat {b.get('beat_id')} has invalid visual_tier '{tier}'")
        else:
            tier_counts[tier] += 1
        for fid in b.get("fact_ids") or []:
            if fid not in fact_ledger_ids:
                unknown_facts.append(f"{b.get('beat_id')}:{fid}")

    if unknown_facts:
        errors.append(f"Unverified fact_ids missing from fact_ledger.json: {unknown_facts}")

    n = max(1, len(beats))
    flow_pct = tier_counts["flow_motion"] / n
    wan_pct = tier_counts["wan_local"] / n
    motion_pct = flow_pct + wan_pct
    hud_pct = tier_counts["remotion_hud"] / n

    if flow_pct > 0.205:
        errors.append(f"flow_motion ratio {flow_pct:.1%} exceeds 20% credit ceiling")
    if wan_pct > 0.155:
        errors.append(f"wan_local ratio {wan_pct:.1%} exceeds 15% ceiling")
    if motion_pct > 0.305:
        errors.append(f"Total AI motion ratio {motion_pct:.1%} exceeds 30% hybrid cap")
    if hud_pct < 0.20:
        errors.append(f"remotion_hud ratio {hud_pct:.1%} below 20% YPP transformative floor")

    # Permanent structural checks:
    # 1) Non-decreasing act_number (0=Cold Open, 1..6=Acts)
    # 2) Overnight/multi-day monotonic clock across Act 1..6
    # 3) Decision Fork prompt->reveal adjacency, pre-reveal silence, anti-SAFE-before-Fork
    # 4) Contiguous short_clip_tag slices with Frame-0 full-motion video & duration estimate
    prev_act = -1
    prev_act_bid = None
    day_offset = 0
    prev_abs_sec = None
    prev_sec_of_day = None
    prev_clock_label = None
    prev_clock_bid = None
    day_re = re.compile(r"\bDAY\s*(\d+)\b", re.IGNORECASE)
    clock_re = re.compile(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(AM|PM)\b", re.IGNORECASE)
    short_indices: Dict[str, List[int]] = {}
    for idx, b in enumerate(beats):
        bid = str(b.get("beat_id") or f"idx_{idx}")
        act_num = int(b.get("act_number", 0))
        if act_num < prev_act:
            errors.append(f"Non-monotonic act_number: {bid} (Act {act_num}) follows {prev_act_bid} (Act {prev_act})")
        else:
            prev_act = act_num
            prev_act_bid = bid

        if act_num >= 1:
            clabel = str((b.get("hud") or {}).get("clock_label") or "")
            m_clk = clock_re.search(clabel)
            if m_clk:
                hh = int(m_clk.group(1))
                mm = int(m_clk.group(2))
                ss = int(m_clk.group(3) or 0)
                ampm = m_clk.group(4).upper()
                if ampm == "AM":
                    hh = 0 if hh == 12 else hh
                else:
                    hh = 12 if hh == 12 else hh + 12
                sec_of_day = hh * 3600 + mm * 60 + ss
                m_day = day_re.search(clabel)
                if m_day:
                    day_offset = max(0, int(m_day.group(1)) - 1)
                elif prev_sec_of_day is not None and prev_sec_of_day >= 20 * 3600 and sec_of_day <= 6 * 3600:
                    day_offset += 1
                abs_sec = day_offset * 86400 + sec_of_day
                if prev_abs_sec is not None and abs_sec < prev_abs_sec:
                    errors.append(
                        f"Clock moved backward: {bid} ('{clabel}') follows {prev_clock_bid} ('{prev_clock_label}')"
                    )
                prev_abs_sec = abs_sec
                prev_sec_of_day = sec_of_day
                prev_clock_label = clabel
                prev_clock_bid = bid

        dfork = b.get("decision_fork")
        if isinstance(dfork, dict) and str(dfork.get("reveal_phase") or "").lower() == "prompt":
            ps = float(b.get("pause_after_sec", 0.0))
            if ps < 0.75:
                errors.append(f"Decision Fork prompt {bid} pause_after_sec={ps:.2f}s < 0.75s pre-reveal silence")
            nxt = beats[idx + 1] if idx + 1 < len(beats) else None
            nxt_fork = nxt.get("decision_fork") if isinstance(nxt, dict) else None
            if not isinstance(nxt_fork, dict) or str(nxt_fork.get("reveal_phase") or "").lower() != "reveal":
                errors.append(
                    f"Decision Fork prompt {bid} is not immediately followed by a 'reveal' beat (got {nxt.get('beat_id') if nxt else 'EOF'})"
                )
            for j in range(max(0, idx - 3), idx):
                prev_b = beats[j]
                if int(prev_b.get("act_number", -1)) == act_num:
                    dlvl = str((prev_b.get("hud") or {}).get("danger_level") or "").upper()
                    if dlvl == "SAFE":
                        errors.append(
                            f"Spoiler leak before Decision Fork prompt {bid}: preceding beat {prev_b.get('beat_id')} in Act {act_num} already has danger_level=SAFE"
                        )

        stag = b.get("short_clip_tag")
        if stag:
            short_indices.setdefault(str(stag), []).append(idx)

    for stag, idxs in short_indices.items():
        if max(idxs) - min(idxs) + 1 != len(idxs):
            errors.append(f"Non-contiguous short_clip_tag '{stag}' indices: {idxs}")
        first_b = beats[idxs[0]]
        if str(first_b.get("visual_tier") or "") not in ("flow_motion", "wan_local"):
            errors.append(
                f"Short '{stag}' starts on {first_b.get('beat_id')} ({first_b.get('visual_tier')}), expected 'flow_motion' or 'wan_local' for Frame-0 full motion"
            )
        sl_words = sum(len(re.findall(r"\S+", str(beats[k].get("narration_en") or ""))) for k in idxs)
        sl_pauses = sum(float(beats[k].get("pause_after_sec", 0.22)) for k in idxs)
        est_short_sec = (sl_words / 162.0) * 60.0 + sl_pauses
        if est_short_sec > 66.0:
            errors.append(f"Short '{stag}' estimated duration {est_short_sec:.1f}s > 66.0s hard cap")
        elif est_short_sec > 58.0:
            warnings.append(f"Short '{stag}' estimated duration {est_short_sec:.1f}s > 58.0s target (verify exact WAV duration)")

    est_sec_at_150wpm = (total_words / 150.0) * 60.0
    avg_beat_sec = est_sec_at_150wpm / n
    if avg_beat_sec > 12.0:
        warnings.append(f"Average beat length {avg_beat_sec:.1f}s > 12.0s (consider tighter visual splits)")

    return {
        "pass": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "total_beats": len(beats),
            "total_words": total_words,
            "est_duration_sec": round(est_sec_at_150wpm, 1),
            "avg_beat_sec_est": round(avg_beat_sec, 2),
            "acts_present": acts,
            "decision_forks": forks,
            "tier_counts": tier_counts,
            "tier_pct": {k: round(v * 100.0 / n, 1) for k, v in tier_counts.items()},
        },
    }


BANNED_VOICE_WORDS_MAP = {
    "screaming": "urgent",
    "shrieking": "piercing",
    "raspy": "rough",
    "hoarse": "muted",
    "gravelly": "textured",
    "high-pitched": "sharp",
    "squeaky": "thin",
    "frantic": "urgent",
    "panicked": "alarmed",
    "hyped": "intense",
    "hysterical": "intense",
    "yelling": "calling",
    "shouting": "calling",
}


def _sanitize_flow_prompt(text: str) -> str:
    """Strips terms blocked by flow_browser_zero_token.mjs assertPreFlightCreditShield."""
    out = str(text or "")
    for bad, rep in BANNED_VOICE_WORDS_MAP.items():
        out = re.sub(rf"\b{re.escape(bad)}\b", rep, out, flags=re.IGNORECASE)
    # Remove bare metric tokens like "10 cm" or "1:3" that could render on floors
    out = re.sub(r"\b\d+\s*cm\b", "compact", out, flags=re.IGNORECASE)
    out = re.sub(r"\b1:3\b", "compact", out)
    # Replace internal placeholder token with clean silhouette visual description for Nano Banana
    out = out.replace(
        "REF_SURVIVOR_YOU",
        "a stylized silhouette survivor in a charcoal tactical rain jacket with subtle amber hood trim and matte backpack (faceless rim-lit profile)",
    )
    return re.sub(r"\s{2,}", " ", out).strip()


def _build_thumb_bg_specs(ep_plan: Dict[str, Any]) -> List[Dict[str, str]]:
    """Returns 3 bespoke 16:9 Dark Graphic-Novel background plate specs for A/B/C thumbnails."""
    custom = ep_plan.get("thumb_bg_prompts")
    if isinstance(custom, list) and len(custom) >= 1:
        return [
            {
                "variant": str(item.get("variant") or chr(65 + i)),
                "shotId": str(item.get("shotId") or f"thumb_bg_{item.get('variant') or chr(65 + i)}"),
                "prompt": f"{str(item.get('prompt') or '').strip()} {STYLE_LOCK_SUFFIX}",
            }
            for i, item in enumerate(custom)
        ]
    ep_id = str(ep_plan.get("episode_id") or "")
    if "ef5_tornado" in ep_id:
        return [
            {
                "variant": "A",
                "shotId": "thumb_bg_A",
                "prompt": (
                    "Wide cinematic 16:9 thumbnail composition with dark clean negative space on the LEFT 42% of the frame for typography, "
                    "and on the RIGHT 58% a colossal rain-wrapped EF5 wedge tornado descending violently beside a flooded Midwestern road, "
                    "stark blinding turquoise-white lightning fork splitting charcoal clouds, tiny glowing amber streetlights and lone sedan silhouette at bottom right. "
                    + STYLE_LOCK_SUFFIX
                ),
            },
            {
                "variant": "B",
                "shotId": "thumb_bg_B",
                "prompt": (
                    "Wide cinematic 16:9 thumbnail composition with dark clean negative space on the LEFT 42% of the frame for typography, "
                    "and on the RIGHT 58% a stark graphic-novel cutaway beneath a concrete highway overpass as raging crimson-and-amber horizontal wind streaks "
                    "and shattered gravel blast violently through the narrow girder gap beneath dark steel bridge beams during a raging storm. "
                    + STYLE_LOCK_SUFFIX
                ),
            },
            {
                "variant": "C",
                "shotId": "thumb_bg_C",
                "prompt": (
                    "Wide cinematic 16:9 thumbnail composition with dark clean negative space on the LEFT 42% of the frame for typography, "
                    "and on the RIGHT 58% a dramatic architectural diorama cutaway of a Midwestern frame house whose outer walls are torn open by swirling storm clouds, "
                    "revealing one glowing emerald-lit small interior bathroom core centered around a porcelain bathtub shielding a lone silhouette survivor in an amber helmet. "
                    + STYLE_LOCK_SUFFIX
                ),
            },
        ]
    return [
        {
            "variant": str(v.get("variant") or chr(65 + i)),
            "shotId": f"thumb_bg_{v.get('variant') or chr(65 + i)}",
            "prompt": (
                f"Wide cinematic 16:9 thumbnail composition with clean dark negative space on LEFT 42% for typography, "
                f"RIGHT 58% showing dramatic hero scene for '{v.get('title', ep_id)}'. " + STYLE_LOCK_SUFFIX
            ),
        }
        for i, v in enumerate(ep_plan.get("titles_ab_test") or [])
    ]


def export_visual_manifests(
    series_slug: str,
    ep_dir: Path,
    ep_plan: Dict[str, Any],
    snapshot: Dict[str, Any],
) -> None:
    beats: List[Dict[str, Any]] = ep_plan.get("beats") or []
    batches_dir = ep_dir / "flow_batches"
    batches_dir.mkdir(parents=True, exist_ok=True)

    grid_beats = [b for b in beats if b.get("visual_tier") == "grid_parallax"]
    flow_beats = [b for b in beats if b.get("visual_tier") == "flow_motion"]
    wan_beats = [b for b in beats if b.get("visual_tier") == "wan_local"]
    thumb_specs = _build_thumb_bg_specs(ep_plan)

    # 1. Build ALL individual solo 16:9 image jobs (fallback & surgical reroll source)
    phase1_image_jobs: List[Dict[str, Any]] = []
    for bt in grid_beats + flow_beats + wan_beats:
        sid = bt["beat_id"]
        phase1_image_jobs.append(
            {
                "shotId": sid,
                "isGridJob": False,
                "aspectRatio": "16:9",
                "outputKeyframeName": f"KF_{sid}",
                "outputRelPath": f"renders/{sid}_start.png",
                "targetDownloadResolution": "2K",
                "videoRenderTier": "VEO_FAST_SILENT" if bt.get("visual_tier") == "flow_motion" else "SOLO_PLATE_16X9",
                "chips": [],
                "prompt": _sanitize_flow_prompt(f"{bt['visual_prompt']}. {STYLE_LOCK_SUFFIX}"),
            }
        )
    for ts in thumb_specs:
        phase1_image_jobs.append(
            {
                "shotId": ts["shotId"],
                "isGridJob": False,
                "aspectRatio": "16:9",
                "outputKeyframeName": f"KF_{ts['shotId']}",
                "outputRelPath": f"renders/{ts['shotId']}.png",
                "targetDownloadResolution": "2K",
                "videoRenderTier": "THUMBNAIL_HERO_16X9",
                "chips": [],
                "prompt": _sanitize_flow_prompt(ts["prompt"]),
            }
        )

    # 2. Pack grid_parallax beats into 2x2 (4-panel) 16:9 Master Grids
    grids: List[Dict[str, Any]] = []
    phase1_grid_jobs: List[Dict[str, Any]] = []
    solo_grid_remainders: List[Dict[str, Any]] = []
    for g_idx in range(0, len(grid_beats), 4):
        chunk = grid_beats[g_idx : g_idx + 4]
        gid = f"GRID_{g_idx // 4 + 1:02d}"
        if len(chunk) == 4:
            p0 = _sanitize_flow_prompt(chunk[0]["visual_prompt"])
            p1 = _sanitize_flow_prompt(chunk[1]["visual_prompt"])
            p2 = _sanitize_flow_prompt(chunk[2]["visual_prompt"])
            p3 = _sanitize_flow_prompt(chunk[3]["visual_prompt"])
            prompt = (
                f"16:9 widescreen 2x2 Master Storyboard Contact Sheet split into 4 equal-sized 16:9 panels "
                f"(2 rows x 2 columns, full-bleed to outer canvas edges) separated ONLY by straight solid black 8px "
                f"grid lines along the exact 50% horizontal and 50% vertical centerlines (STRICTLY ZERO panel numbers, "
                f"ZERO letters, ZERO text, ZERO speech bubbles, ZERO white outer border!). "
                f"UNIFIED ART DIRECTION ACROSS ALL 4 PANELS: {STYLE_LOCK_SUFFIX} "
                f"[PANEL 1 (TOP-LEFT)]: {p0} | "
                f"[PANEL 2 (TOP-RIGHT)]: {p1} | "
                f"[PANEL 3 (BOTTOM-LEFT)]: {p2} | "
                f"[PANEL 4 (BOTTOM-RIGHT)]: {p3}"
            )
            shot_ids = [c["beat_id"] for c in chunk]
            grids.append(
                {
                    "grid_id": gid,
                    "layout": "2x2",
                    "aspect_ratio": "16:9",
                    "shot_ids": shot_ids,
                    "prompt": prompt,
                }
            )
            phase1_grid_jobs.append(
                {
                    "shotId": gid,
                    "isGridJob": True,
                    "gridId": gid,
                    "layout": "2x2",
                    "aspectRatio": "16:9",
                    "shotIds": shot_ids,
                    "outputKeyframeName": gid,
                    "outputGridRelPath": f"renders/grids/{gid}.png",
                    "targetDownloadResolution": "2K",
                    "videoRenderTier": "PHASE1_HYBRID_GRID_2X2",
                    "skip_due_to_cached_reuse": False,
                    "chips": [],
                    "prompt": prompt,
                }
            )
        else:
            for c in chunk:
                sid = c["beat_id"]
                solo_grid_remainders.append(
                    {
                        "shotId": sid,
                        "isGridJob": False,
                        "aspectRatio": "16:9",
                        "outputKeyframeName": f"KF_{sid}",
                        "outputRelPath": f"renders/{sid}_start.png",
                        "targetDownloadResolution": "2K",
                        "soloReason": "grid_remainder",
                        "chips": [],
                        "prompt": _sanitize_flow_prompt(f"{c['visual_prompt']}. {STYLE_LOCK_SUFFIX}"),
                    }
                )

    solo_hero_and_wan = [
        {
            "shotId": bt["beat_id"],
            "isGridJob": False,
            "aspectRatio": "16:9",
            "outputKeyframeName": f"KF_{bt['beat_id']}",
            "outputRelPath": f"renders/{bt['beat_id']}_start.png",
            "targetDownloadResolution": "2K",
            "soloReason": "hero_flow_motion" if bt.get("visual_tier") == "flow_motion" else "wan_local_start",
            "chips": [],
            "prompt": _sanitize_flow_prompt(f"{bt['visual_prompt']}. {STYLE_LOCK_SUFFIX}"),
        }
        for bt in flow_beats + wan_beats
    ]
    solo_thumbs = [
        {
            "shotId": ts["shotId"],
            "isGridJob": False,
            "aspectRatio": "16:9",
            "outputKeyframeName": f"KF_{ts['shotId']}",
            "outputRelPath": f"renders/{ts['shotId']}.png",
            "targetDownloadResolution": "2K",
            "soloReason": "thumbnail_hero_16x9",
            "chips": [],
            "prompt": _sanitize_flow_prompt(ts["prompt"]),
        }
        for ts in thumb_specs
    ]
    phase1_hybrid_image_jobs = phase1_grid_jobs + solo_grid_remainders + solo_hero_and_wan + solo_thumbs

    # 3. Build Phase 2 Hero Motion Video jobs (strict 1-chip Frame-0 Pixel-Lock `VEO_FAST_SILENT`)
    phase2_video_jobs: List[Dict[str, Any]] = []
    for fb in flow_beats:
        sid = fb["beat_id"]
        v_prompt = _sanitize_flow_prompt(
            f"STRICT FRAME-0 OBJECT LOCK: preserve exact existing architecture, walls, and fixtures from the start frame; "
            f"strictly NO spawning new lamps, props, doors, or floating objects. "
            f"Slow tense cinematic documentary camera movement over 5 seconds: {fb['visual_prompt']}. "
            f"Subtle natural wind debris motion and gentle flicker on existing practical lights only, dark graphic-novel tactical diorama style, "
            f"16:9 widescreen, zero speech, zero subtitles, zero watermarks."
        )
        phase2_video_jobs.append(
            {
                "shotId": sid,
                "phase": "videos",
                "aspectRatio": "16:9",
                "durationBucketSec": 5,
                "useFramesMode": True,
                "skipFlowVideo": False,
                "videoRenderTier": "VEO_FAST_SILENT",
                "preferredModel": "veo-fast",
                "recommendedGenRes": "720p",
                "chips": [f"KF_{sid}"],
                "prompt": v_prompt,
                "outputRelPath": f"renders/{sid}_raw.mp4",
            }
        )

    master_grids_payload = {
        "series_slug": series_slug,
        "episode_id": ep_plan["episode_id"],
        "aspect_ratio": "16:9",
        "grid_count": len(grids),
        "grids": grids,
    }
    (batches_dir / "master_grids_manifest.json").write_text(
        json.dumps(master_grids_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    flow_manifest = {
        "series_slug": series_slug,
        "episode_id": ep_plan["episode_id"],
        "format": "us-documentary-survival-16x9",
        "aspect_ratio": "16:9",
        "default_video_mode": "frames",
        "total_shots": len(phase1_image_jobs),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "skills_catalog_sha256": snapshot["skills_catalog_sha256"],
        "shared_skills_applied": [s["name"] for s in snapshot["shared_skills"]],
        "series_skills_applied": [s["name"] for s in snapshot["series_skills"]],
        "phase1_hybrid_summary": {
            "planning_mode": "hybrid-2x2",
            "total_visual_targets": len(phase1_image_jobs),
            "grid_count": len(phase1_grid_jobs),
            "grid_covered_shots": sum(len(g["shotIds"]) for g in phase1_grid_jobs),
            "solo_count": len(phase1_hybrid_image_jobs) - len(phase1_grid_jobs),
            "total_phase1_calls": len(phase1_hybrid_image_jobs),
        },
        "credit_budget_report": {
            "total_shots": len(phase2_video_jobs),
            "flow_video_calls_needed": len(phase2_video_jobs),
            "tier_breakdown": {
                "OMNI_FLASH_DIALOGUE": 0,
                "VEO_FAST_SILENT": len(phase2_video_jobs),
                "REMOTION_MOTION_STILL_0CREDIT": len(grid_beats),
                "REUSE_CACHED_VIDEO_0CREDIT": 0,
            },
            "wan_local_broll_count": len(wan_beats),
        },
        "phase1_grid_jobs": phase1_grid_jobs,
        "phase1_image_jobs": phase1_image_jobs,
        "phase1_hybrid_image_jobs": phase1_hybrid_image_jobs,
        "phase2_video_jobs": phase2_video_jobs,
    }
    (batches_dir / "flow_zero_token_manifest.json").write_text(
        json.dumps(flow_manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    wan_queue = {
        "series_slug": series_slug,
        "episode_id": ep_plan["episode_id"],
        "aspect_ratio": "16:9",
        "resolution": [832, 480],
        "upscale_target": [1920, 1080],
        "engine": "comfy-motion-studio (Wan 2.2 I2V-A14B Q4_K_M + LightX2V 4-step)",
        "estimated_api_cost_usd": 0.0,
        "jobs": [
            {
                "beat_id": wb["beat_id"],
                "keyframe_path": f"renders/{wb['beat_id']}_start.png",
                "keyframe_prompt": _sanitize_flow_prompt(f"{wb['visual_prompt']}. {STYLE_LOCK_SUFFIX}"),
                "motion_prompt": _sanitize_flow_prompt(
                    f"STRICT FRAME-0 OBJECT LOCK: preserve exact existing structures and fixtures, strictly NO spawning new objects or floating props. "
                    f"Subtle atmospheric looping disaster motion: {wb['visual_prompt']}, swirling rain and dark clouds, 16:9 cinematic documentary."
                ),
                "duration_sec": 5,
                "output_file": f"renders/{wb['beat_id']}_wan.mp4",
            }
            for wb in wan_beats
        ],
    }
    (batches_dir / "wan_local_queue.json").write_text(
        json.dumps(wan_queue, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def update_pipeline_state(ep_dir: Path, ep_plan: Dict[str, Any], passed: bool) -> None:
    ps_path = ep_dir / ".harness" / "pipeline_state.json"
    ps_path.parent.mkdir(parents=True, exist_ok=True)
    ps: Dict[str, Any] = {}
    if ps_path.exists():
        try:
            ps = json.loads(ps_path.read_text(encoding="utf-8"))
        except Exception:
            ps = {}
    gates = list(ps.get("episode_gates_passed") or [])
    if passed and "STORY_AUDIT_PASS" not in gates:
        gates.append("STORY_AUDIT_PASS")
    ps.update(
        {
            "series_slug": ep_plan["series_slug"],
            "episode_id": ep_plan["episode_id"],
            "format": "us-documentary-survival-16x9",
            "total_beats": len(ep_plan.get("beats") or []),
            "episode_gates_passed": gates,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    ps_path.write_text(json.dumps(ps, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile & Audit US Survival Documentary Episode (Gate 1 + 16:9 Manifests)")
    parser.add_argument("--series", default="zero-hour-survival")
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()

    sdir = get_series_dir(args.series)
    ep_dir = get_episode_dir(args.series, args.episode)
    plan_path = ep_dir / "episode_plan.json"
    if not plan_path.exists():
        raise FileNotFoundError(f"Missing {plan_path}")

    ep_plan = json.loads(plan_path.read_text(encoding="utf-8"))
    ledger_path = sdir / ".harness" / "fact_ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {"verified_facts": []}
    fact_ids = {f["fact_id"] for f in ledger.get("verified_facts", [])}

    audit = audit_episode_plan(ep_plan, fact_ids)
    snapshot = compute_skills_catalog_snapshot(args.series)
    ep_plan["skills_catalog_sha256"] = snapshot["skills_catalog_sha256"]
    ep_plan["audit_summary"] = audit
    plan_path.write_text(json.dumps(ep_plan, indent=2, ensure_ascii=False), encoding="utf-8")

    console.print(f"[bold cyan]📋 Gate 1 Audit — {args.series}/{args.episode}[/bold cyan]")
    m = audit["metrics"]
    console.print(
        f"  • Beats={m['total_beats']} | Words={m['total_words']} (~{m['est_duration_sec']}s / {m['est_duration_sec']/60:.1f}m) | "
        f"AvgBeat={m['avg_beat_sec_est']}s | Forks={len(m['decision_forks'])}"
    )
    console.print(f"  • Hybrid Tiers: {m['tier_counts']} ({m['tier_pct']})")
    for w in audit["warnings"]:
        console.print(f"  [yellow]⚠ {w}[/yellow]")
    if not audit["pass"]:
        for e in audit["errors"]:
            console.print(f"  [bold red]✘ {e}[/bold red]")
        update_pipeline_state(ep_dir, ep_plan, False)
        sys.exit(1)

    export_visual_manifests(args.series, ep_dir, ep_plan, snapshot)
    update_pipeline_state(ep_dir, ep_plan, True)
    console.print("[bold green]✔ GATE 1 PASSED (STORY_AUDIT_PASS) & Flow 16:9 / Wan 2.2 manifests exported![/bold green]")


if __name__ == "__main__":
    main()
