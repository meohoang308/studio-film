"""
Google Flow Credit Usage Tracker & Reporter (`report_flow_credits.py`).

Maintains a persistent per-episode JSON credit ledger at:
  `series/<slug>/episodes/<ep>/.harness/flow_credit_ledger.json`

And automatically renders human-readable UTF-8 `.txt` reports at:
  1. `series/<slug>/episodes/<ep>/flow_credits_used.txt`
  2. `series/<slug>/episodes/<ep>/dist/flow_credits_used.txt`
  3. `series/<slug>/flow_credits_summary.txt` (series-wide summary across all episodes)

Usage:
  uv run python scripts/report_flow_credits.py --series dai-chien-chung-cu --episode ep01b_muu_hen_no_quy_den_15cu
  uv run python scripts/report_flow_credits.py --series dai-chien-chung-cu --all --backfill
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.media_utils import get_episode_dir, get_series_dir, load_studio_config

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _fmt_int(n: Optional[int]) -> str:
    if n is None:
        return "—"
    return f"{int(n):,}".replace(",", ".")


def _parse_episode_order(ep_dir_name: str) -> Optional[Tuple[int, str, bool]]:
    if not ep_dir_name or ep_dir_name.startswith("_archive") or "full_theatrical_feature" in ep_dir_name.lower():
        return None
    m = re.match(r"^ep(\d+)([ab])?(?:_|$)", ep_dir_name, re.IGNORECASE)
    if not m:
        return None
    return (int(m.group(1)), (m.group(2) or "").lower(), bool(m.group(2)))


def calc_flow_credits(
    phase: str,
    gen_res: str = "360p",
    duration_sec: int = 6,
    video_render_tier: str = "",
    ui_credits: Optional[int] = None,
    image_credit_cost: int = 0,
) -> Tuple[int, str]:
    """Return (credits_used, credit_source) matching live Google Flow Omni 1.2 / Veo 3.1 / Nano Banana tariffs."""
    tier_u = (video_render_tier or "").upper()
    if phase == "videos" and tier_u in ("REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT"):
        return 0, "zero_credit_tier"
    if ui_credits is not None and ui_credits >= 0:
        return int(ui_credits), "dom_ui"
    if phase == "images":
        return max(0, int(image_credit_cost)), "formula"
    dur = max(1, int(round(duration_sec or 6)))
    res_l = (gen_res or "360p").strip().lower()
    rate = 3 if res_l == "720p" else (5 if res_l in ("1080p", "4k") else 1)
    return dur * rate, "formula"


def _load_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def load_or_init_ledger(series_slug: str, ep_id: str, ep_dir: Path) -> Dict[str, Any]:
    ledger_path = ep_dir / ".harness" / "flow_credit_ledger.json"
    data = _load_json(ledger_path)
    if isinstance(data, dict):
        data.setdefault("series_slug", series_slug)
        data.setdefault("episode_id", ep_id)
        data.setdefault("updated_at", _now_iso())
        data.setdefault("accounts", {})
        data.setdefault("sessions", [])
        data.setdefault("events", [])
        return data
    return {
        "series_slug": series_slug,
        "episode_id": ep_id,
        "updated_at": _now_iso(),
        "accounts": {},
        "sessions": [],
        "events": [],
    }


def save_ledger(ep_dir: Path, ledger: Dict[str, Any]) -> Path:
    ledger["updated_at"] = _now_iso()
    ledger_path = ep_dir / ".harness" / "flow_credit_ledger.json"
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    return ledger_path


def _backfill_ep01b_actuals(ledger: Dict[str, Any], manifest: Optional[Dict[str, Any]]) -> bool:
    """Idempotent seed of verified V4.1 Episode 1B Flow generation & reroll events."""
    if ledger.get("events"):
        return False

    events: List[Dict[str, Any]] = []
    ts_phase1 = "2026-12-19T06:15:00+07:00"
    ts_batch1 = "2026-12-19T06:40:00+07:00"
    ts_batch2 = "2026-12-19T07:15:00+07:00"
    ts_batch3 = "2026-12-19T07:48:00+07:00"

    # 1. Phase 1 Images (29 2K keyframes on acc_qt ULTRA = 0 credits)
    p1_jobs = (manifest or {}).get("phase1_image_jobs") or []
    p1_ids = [j.get("shotId") for j in p1_jobs if j.get("shotId")]
    if len(p1_ids) != 29:
        p1_ids = [
            "ep02_sc01_sh01", "ep02_sc01_sh01b", "ep02_sc01_sh02", "ep02_sc01_sh03",
            "ep02_sc01_sh04", "ep02_sc01_sh04b", "ep02_sc01_sh05", "ep02_sc02_sh06",
            "ep02_sc02_sh07", "ep02_sc03_sh08", "ep02_sc03_sh08b", "ep02_sc03_sh09",
            "ep02_sc03_sh10", "ep02_sc03_sh11", "ep02_sc03_sh12", "ep02_sc03_sh13",
            "ep02_sc03_sh14", "ep02_sc03_sh15", "ep02_sc03_sh16", "ep02_sc04_sh17",
            "ep02_sc04_sh18", "ep02_sc04_sh19", "ep02_sc04_sh20", "ep02_sc04_sh20b",
            "ep02_sc05_sh21", "ep02_sc05_sh21b", "ep02_sc05_sh22", "ep02_sc05_sh23",
            "ep02_sc05_sh24",
        ]
    for idx, sid in enumerate(p1_ids, 1):
        events.append({
            "event_id": f"ep01b_p1_{idx:02d}_{sid}",
            "timestamp": ts_phase1,
            "phase": "images",
            "shot_id": sid,
            "account_id": "acc_qt",
            "email": "quytat.qt@gmail.com",
            "model": "Nano Banana Pro",
            "gen_res": "2K",
            "dl_res": "2K",
            "duration_sec": 0,
            "credits_used": 0,
            "credit_source": "backfill",
            "is_reroll": False,
            "attempt": 1,
            "note": "Phase 1 V4.1 keyframe (Ultra 0 cr)",
        })

    # 2. Phase 2 Videos — Batch 1 (14 approved V4.1 clips on acc_qt = 220 credits)
    batch1_qt = [
        ("ep02_sc01_sh01", "720p", 6, 18),
        ("ep02_sc01_sh01b", "720p", 6, 18),
        ("ep02_sc01_sh04", "720p", 7, 21),
        ("ep02_sc01_sh05", "720p", 7, 21),
        ("ep02_sc02_sh06", "720p", 6, 18),
        ("ep02_sc02_sh07", "360p", 7, 7),
        ("ep02_sc03_sh08", "360p", 6, 6),
        ("ep02_sc03_sh09", "720p", 8, 24),
        ("ep02_sc03_sh11", "360p", 7, 7),
        ("ep02_sc03_sh14", "360p", 7, 7),
        ("ep02_sc03_sh16", "720p", 8, 24),
        ("ep02_sc04_sh19", "720p", 7, 21),
        ("ep02_sc05_sh21", "360p", 7, 7),
        ("ep02_sc05_sh23", "720p", 7, 21),
    ]
    for idx, (sid, res, dur, cr) in enumerate(batch1_qt, 1):
        events.append({
            "event_id": f"ep01b_b1_{idx:02d}_{sid}",
            "timestamp": ts_batch1,
            "phase": "videos",
            "shot_id": sid,
            "account_id": "acc_qt",
            "email": "quytat.qt@gmail.com",
            "model": "Omni 1.2 Flash",
            "gen_res": res,
            "dl_res": "1080p",
            "duration_sec": dur,
            "credits_used": cr,
            "credit_source": "backfill",
            "is_reroll": False,
            "attempt": 1,
            "note": "Phase 2 Batch 1 (commit 6b5eb40)",
        })

    # 3. Phase 2 Videos — Batch 2 (task-616, 9 remaining clips on acc_735 = 132 credits)
    batch2_735 = [
        ("ep02_sc01_sh02", "720p", 7, 21),
        ("ep02_sc03_sh10", "360p", 7, 7),
        ("ep02_sc03_sh13", "720p", 7, 21),
        ("ep02_sc04_sh17", "360p", 7, 7),
        ("ep02_sc04_sh18", "720p", 7, 21),
        ("ep02_sc04_sh20", "720p", 8, 24),
        ("ep02_sc04_sh20b", "360p", 4, 4),
        ("ep02_sc05_sh22", "360p", 6, 6),
        ("ep02_sc05_sh24", "720p", 7, 21),
    ]
    for idx, (sid, res, dur, cr) in enumerate(batch2_735, 1):
        events.append({
            "event_id": f"ep01b_b2_{idx:02d}_{sid}",
            "timestamp": ts_batch2,
            "phase": "videos",
            "shot_id": sid,
            "account_id": "acc_735",
            "email": "saodoingoi735@gmail.com",
            "model": "Omni 1.2 Flash",
            "gen_res": res,
            "dl_res": "1080p" if res == "720p" else "720p",
            "duration_sec": dur,
            "credits_used": cr,
            "credit_source": "backfill",
            "is_reroll": False,
            "attempt": 1,
            "note": "Phase 2 Batch 2 (acc_735 3-project run)",
        })

    # 4. Phase 2 Videos — Batch 3 (task-645, 720p QC rerolls on acc_735 = 138 credits)
    batch3_rerolls = [
        ("ep02_sc04_sh17", "720p", 7, 21, 2, "Reroll 720p->1080p sharpness upgrade (PASS)"),
        ("ep02_sc05_sh22", "720p", 6, 18, 2, "Reroll 720p->1080p sharpness upgrade (PASS)"),
        ("ep02_sc04_sh20b", "720p", 4, 12, 2, "Reroll 720p->1080p attempt 1 (smooth 10.6 jump, kept)"),
        ("ep02_sc04_sh20b", "720p", 4, 12, 3, "STREAM-GPU auto-reroll attempt 2"),
        ("ep02_sc04_sh20b", "720p", 4, 12, 4, "STREAM-GPU auto-reroll attempt 3"),
        ("ep02_sc03_sh10", "720p", 7, 21, 2, "Reroll 720p->1080p attempt 1 (kept)"),
        ("ep02_sc03_sh10", "720p", 7, 21, 3, "STREAM-GPU auto-reroll attempt 2"),
        ("ep02_sc03_sh10", "720p", 7, 21, 4, "STREAM-GPU auto-reroll attempt 3"),
    ]
    for idx, (sid, res, dur, cr, att, note) in enumerate(batch3_rerolls, 1):
        events.append({
            "event_id": f"ep01b_b3_{idx:02d}_{sid}_a{att}",
            "timestamp": ts_batch3,
            "phase": "videos",
            "shot_id": sid,
            "account_id": "acc_735",
            "email": "saodoingoi735@gmail.com",
            "model": "Omni 1.2 Flash",
            "gen_res": res,
            "dl_res": "1080p",
            "duration_sec": dur,
            "credits_used": cr,
            "credit_source": "backfill",
            "is_reroll": True,
            "attempt": att,
            "note": note,
        })

    ledger["events"] = events
    ledger["accounts"].setdefault("acc_qt", {
        "email": "quytat.qt@gmail.com",
        "tier": "ULTRA",
        "last_seen_balance": None,
        "reset_info": "",
        "updated_at": ts_batch1,
    })
    ledger["accounts"].setdefault("acc_735", {
        "email": "saodoingoi735@gmail.com",
        "tier": "ULTRA",
        "last_seen_balance": 24165,
        "reset_info": "Đặt lại lúc 23:28 vào 17 thg 1",
        "updated_at": ts_batch3,
    })
    return True


def backfill_episode_ledger(
    series_slug: str,
    ep_id: str,
    ep_dir: Path,
    ledger: Dict[str, Any],
    studio_cfg: Dict[str, Any],
) -> bool:
    """Idempotently seed ledger from existing renders + manifest if ledger has no events yet."""
    if ledger.get("events"):
        return False

    manifest = _load_json(ep_dir / "flow_batches" / "flow_zero_token_manifest.json")
    if ep_id == "ep01b_muu_hen_no_quy_den_15cu":
        return _backfill_ep01b_actuals(ledger, manifest)

    renders_dir = ep_dir / "renders"
    if not renders_dir.exists():
        return False

    start_pngs = sorted(renders_dir.glob("*_start.png"))
    raw_mp4s = sorted(renders_dir.glob("*_raw.mp4"))
    if not start_pngs and not raw_mp4s:
        return False

    img_cost = int(studio_cfg.get("omni_credit_optimizer", {}).get("image_2k_credit_cost", 0))
    ts_now = _now_iso()
    events: List[Dict[str, Any]] = []

    rec_720 = set((manifest or {}).get("credit_budget_report", {}).get("recommended_720p_wide_shots") or [])
    p2_by_id: Dict[str, Dict[str, Any]] = {}
    for j in (manifest or {}).get("phase2_video_jobs") or []:
        if j.get("shotId"):
            p2_by_id[j["shotId"]] = j

    # Phase 1 images (respecting hybrid 2x2 grid call count if manifest recorded grids)
    p1_summary = (manifest or {}).get("phase1_hybrid_summary") or {}
    grid_count = int(p1_summary.get("grid_count") or 0)
    if start_pngs:
        if grid_count > 0:
            for gi in range(1, grid_count + 1):
                events.append({
                    "event_id": f"{ep_id}_bf_grid_{gi:02d}",
                    "timestamp": ts_now,
                    "phase": "images",
                    "shot_id": f"GRID_{gi:02d}",
                    "account_id": "historical_pool",
                    "email": "historical_flow_account",
                    "model": "Nano Banana Pro (2x2 Grid)",
                    "gen_res": "2K",
                    "dl_res": "2K",
                    "duration_sec": 0,
                    "credits_used": img_cost,
                    "credit_source": "backfill",
                    "is_reroll": False,
                    "attempt": 1,
                    "note": "Backfilled from manifest 2x2 grid",
                })
        solo_reasons = p1_summary.get("solo_reasons") or {}
        for idx, png in enumerate(start_pngs, 1):
            sid = png.name.replace("_start.png", "")
            if grid_count > 0 and solo_reasons and sid not in solo_reasons:
                continue
            events.append({
                "event_id": f"{ep_id}_bf_p1_{idx:02d}_{sid}",
                "timestamp": ts_now,
                "phase": "images",
                "shot_id": sid,
                "account_id": "historical_pool",
                "email": "historical_flow_account",
                "model": "Nano Banana Pro",
                "gen_res": "2K",
                "dl_res": "2K",
                "duration_sec": 0,
                "credits_used": img_cost,
                "credit_source": "backfill",
                "is_reroll": False,
                "attempt": 1,
                "note": "Backfilled from renders/*_start.png",
            })

    # Phase 2 videos present on disk (or packaged in dist/episode_master_9x16.mp4 when raw clips were archived/gitignored)
    has_packaged_master = (ep_dir / "dist" / "episode_master_9x16.mp4").exists()
    if raw_mp4s:
        p2_targets = [(mp4.name.replace("_raw.mp4", ""), "Backfilled from renders/*_raw.mp4 (baseline 1st pass)") for mp4 in raw_mp4s]
    elif has_packaged_master and p2_by_id:
        p2_targets = [
            (j["shotId"], "Backfilled from packaged dist/episode_master_9x16.mp4 + manifest (1st pass est)")
            for j in (manifest or {}).get("phase2_video_jobs") or []
            if j.get("shotId") and not j.get("skipFlowVideo")
        ]
    else:
        p2_targets = []

    for idx, (sid, note_txt) in enumerate(p2_targets, 1):
        job = p2_by_id.get(sid) or {}
        tier = job.get("videoRenderTier") or "OMNI_FLASH_DIALOGUE"
        dur = int(job.get("durationBucketSec") or 7)
        gen_res = "720p" if (sid in rec_720 or job.get("recommendedGenRes") == "720p") else "360p"
        cr, _ = calc_flow_credits("videos", gen_res=gen_res, duration_sec=dur, video_render_tier=tier)
        events.append({
            "event_id": f"{ep_id}_bf_p2_{idx:02d}_{sid}",
            "timestamp": ts_now,
            "phase": "videos",
            "shot_id": sid,
            "account_id": "historical_pool",
            "email": "historical_flow_account",
            "model": "Omni 1.2 Flash" if "OMNI" in tier else "Veo 3.1 - Fast",
            "gen_res": gen_res,
            "dl_res": "1080p",
            "duration_sec": dur,
            "credits_used": cr,
            "credit_source": "backfill",
            "is_reroll": False,
            "attempt": 1,
            "note": note_txt,
        })

    if events:
        ledger["events"] = events
        return True
    return False


def compute_episode_stats(ep_id: str, ep_dir: Path, ledger: Dict[str, Any]) -> Dict[str, Any]:
    manifest = _load_json(ep_dir / "flow_batches" / "flow_zero_token_manifest.json") or {}
    sb = _load_json(ep_dir / "compiled_storyboard.json") or {}
    title = sb.get("title_vi") or sb.get("episode_title") or sb.get("title") or ep_id
    shots = sb.get("shots") or []
    p2_jobs = manifest.get("phase2_video_jobs") or []
    budget = manifest.get("credit_budget_report") or {}

    total_shots = int(budget.get("total_shots") or len(shots) or manifest.get("total_shots") or 0)
    zero_still_ids = set(budget.get("zero_credit_motion_still_ids") or [])
    zero_reuse_ids = set(budget.get("zero_credit_cached_reuse_ids") or [])
    if not zero_still_ids and shots:
        for s in shots:
            if (s.get("video_render_tier") or "").upper() == "REMOTION_MOTION_STILL_0CREDIT":
                zero_still_ids.add(s.get("shot_id", ""))
    zero_shots_count = int(budget.get("zero_credit_video_shots_saved") or (len(zero_still_ids) + len(zero_reuse_ids)))
    baseline_720_8s = int(budget.get("baseline_720p_8s_credits") or (total_shots * 24))

    events = ledger.get("events") or []
    img_calls = 0
    img_credits = 0
    vid_init_calls = 0
    vid_init_credits = 0
    vid_reroll_calls = 0
    vid_reroll_credits = 0

    acct_agg: Dict[str, Dict[str, Any]] = {}
    shot_agg: Dict[str, Dict[str, Any]] = {}

    for ev in events:
        phase = ev.get("phase", "videos")
        cr = int(ev.get("credits_used") or 0)
        is_rr = bool(ev.get("is_reroll", False))
        aid = ev.get("account_id") or "unknown"
        email = ev.get("email") or aid
        sid = ev.get("shot_id") or "unknown"

        if aid not in acct_agg:
            ac_meta = (ledger.get("accounts") or {}).get(aid) or {}
            acct_agg[aid] = {
                "account_id": aid,
                "email": ac_meta.get("email") or email,
                "tier": ac_meta.get("tier") or "ULTRA",
                "img_calls": 0,
                "vid_calls": 0,
                "reroll_calls": 0,
                "credits_used": 0,
                "last_seen_balance": ac_meta.get("last_seen_balance"),
                "reset_info": ac_meta.get("reset_info") or "",
            }
        acct_agg[aid]["credits_used"] += cr

        if phase == "images":
            img_calls += 1
            img_credits += cr
            acct_agg[aid]["img_calls"] += 1
        else:
            if is_rr:
                vid_reroll_calls += 1
                vid_reroll_credits += cr
                acct_agg[aid]["reroll_calls"] += 1
            else:
                vid_init_calls += 1
                vid_init_credits += cr
                acct_agg[aid]["vid_calls"] += 1

        if sid not in shot_agg:
            shot_agg[sid] = {
                "shot_id": sid,
                "img_calls": 0,
                "img_credits": 0,
                "vid_init": 0,
                "vid_rerolls": 0,
                "vid_credits": 0,
                "last_gen_res": "-",
                "last_dl_res": "-",
                "last_dur": 0,
                "accounts": [],
                "model": "-",
            }
        sa = shot_agg[sid]
        if phase == "images":
            sa["img_calls"] += 1
            sa["img_credits"] += cr
        else:
            if is_rr:
                sa["vid_rerolls"] += 1
            else:
                sa["vid_init"] += 1
            sa["vid_credits"] += cr
            sa["last_gen_res"] = ev.get("gen_res") or sa["last_gen_res"]
            sa["last_dl_res"] = ev.get("dl_res") or sa["last_dl_res"]
            sa["last_dur"] = int(ev.get("duration_sec") or sa["last_dur"])
            sa["model"] = ev.get("model") or sa["model"]
        if aid not in sa["accounts"]:
            sa["accounts"].append(aid)

    # Also ensure known ledger accounts appear even if 0 events
    for aid, ac_meta in (ledger.get("accounts") or {}).items():
        if aid not in acct_agg:
            acct_agg[aid] = {
                "account_id": aid,
                "email": ac_meta.get("email") or aid,
                "tier": ac_meta.get("tier") or "ULTRA",
                "img_calls": 0,
                "vid_calls": 0,
                "reroll_calls": 0,
                "credits_used": 0,
                "last_seen_balance": ac_meta.get("last_seen_balance"),
                "reset_info": ac_meta.get("reset_info") or "",
            }

    total_credits = img_credits + vid_init_credits + vid_reroll_credits
    saved_zero_motion = zero_shots_count * 24
    net_saved_vs_baseline = max(0, baseline_720_8s - total_credits) if total_credits > 0 else 0
    init_saved_vs_baseline = max(0, baseline_720_8s - vid_init_credits) if vid_init_credits > 0 else 0

    # Ordered shot rows following storyboard / manifest order
    ordered_ids: List[str] = []
    if shots:
        ordered_ids = [s["shot_id"] for s in shots if s.get("shot_id")]
    elif p2_jobs:
        ordered_ids = [j["shotId"] for j in p2_jobs if j.get("shotId")]
    for sid in shot_agg:
        if sid not in ordered_ids:
            ordered_ids.append(sid)

    p2_map = {j["shotId"]: j for j in p2_jobs if j.get("shotId")}
    shot_rows: List[Dict[str, Any]] = []
    for idx, sid in enumerate(ordered_ids, 1):
        sa = shot_agg.get(sid)
        job = p2_map.get(sid) or {}
        if sid in zero_still_ids or (job.get("videoRenderTier") == "REMOTION_MOTION_STILL_0CREDIT"):
            tier_lbl = "0-CR MOTION STILL"
        elif sid in zero_reuse_ids or (job.get("videoRenderTier") == "REUSE_CACHED_VIDEO_0CREDIT"):
            tier_lbl = "0-CR CACHE REUSE"
        elif sid.startswith("GRID_"):
            tier_lbl = "PHASE1 2x2 GRID"
        else:
            tier_lbl = (job.get("videoRenderTier") or (sa["model"] if sa else "FLOW VIDEO")).replace("_", " ")
            if len(tier_lbl) > 19:
                tier_lbl = tier_lbl[:19]
        if sa:
            res_lbl = f"{sa['last_gen_res']}->{sa['last_dl_res']}" if sa["vid_init"] + sa["vid_rerolls"] > 0 else "2K (Img)"
            dur_lbl = f"{sa['last_dur']}s" if sa["last_dur"] > 0 else "—"
            calls_lbl = f"{sa['vid_init']}+{sa['vid_rerolls']}rr" if sa["vid_rerolls"] > 0 else (f"{sa['vid_init']}" if sa["vid_init"] > 0 else "0 (Img)")
            total_s_cr = sa["img_credits"] + sa["vid_credits"]
            accts_lbl = ",".join(sa["accounts"])
        else:
            res_lbl = "0-CR" if "0-CR" in tier_lbl else "chưa tạo"
            dur_lbl = "—"
            calls_lbl = "0"
            total_s_cr = 0
            accts_lbl = "—"
        shot_rows.append({
            "idx": idx,
            "shot_id": sid,
            "tier": tier_lbl,
            "res": res_lbl,
            "dur": dur_lbl,
            "calls": calls_lbl,
            "credits": total_s_cr,
            "accounts": accts_lbl,
        })

    return {
        "episode_id": ep_id,
        "title": title,
        "updated_at": ledger.get("updated_at") or _now_iso(),
        "total_shots": total_shots,
        "zero_shots_count": zero_shots_count,
        "active_video_shots": max(0, total_shots - zero_shots_count),
        "img_calls": img_calls,
        "img_credits": img_credits,
        "vid_init_calls": vid_init_calls,
        "vid_init_credits": vid_init_credits,
        "vid_reroll_calls": vid_reroll_calls,
        "vid_reroll_credits": vid_reroll_credits,
        "total_credits": total_credits,
        "baseline_720_8s": baseline_720_8s,
        "saved_zero_motion": saved_zero_motion,
        "init_saved_vs_baseline": init_saved_vs_baseline,
        "net_saved_vs_baseline": net_saved_vs_baseline,
        "accounts": list(acct_agg.values()),
        "sessions": ledger.get("sessions") or [],
        "shot_rows": shot_rows,
        "has_activity": (img_calls + vid_init_calls + vid_reroll_calls) > 0,
    }


def render_episode_txt(series_slug: str, stats: Dict[str, Any]) -> str:
    sep = "=" * 96
    sub = "-" * 96
    lines: List[str] = [
        sep,
        f"BÁO CÁO THỐNG KÊ TÍN DỤNG GOOGLE FLOW — TẬP: {stats['episode_id']}",
        sep,
        f"Series        : {series_slug}",
        f"Tên tập       : {stats['title']}",
        f"Cập nhật lúc  : {stats['updated_at']}",
        f"Tổng số shot  : {stats['total_shots']} shot ({stats['active_video_shots']} video Flow + {stats['zero_shots_count']} Motion-Still 0 tín dụng)",
        "",
        "1. TỔNG HỢP TÍN DỤNG GOOGLE FLOW ĐÃ DÙNG",
        sub,
        f"  ★ TỔNG TÍN DỤNG ĐÃ DÙNG          : {_fmt_int(stats['total_credits'])} tín dụng",
        f"    • Phase 1 (Tạo ảnh Keyframe)   : {stats['img_calls']:>3d} lượt tạo  — {_fmt_int(stats['img_credits']):>6s} tín dụng",
        f"    • Phase 2 (Tạo Video lần đầu)  : {stats['vid_init_calls']:>3d} lượt tạo  — {_fmt_int(stats['vid_init_credits']):>6s} tín dụng",
        f"    • Phase 2 (Reroll / Tạo lại)   : {stats['vid_reroll_calls']:>3d} lượt tạo  — {_fmt_int(stats['vid_reroll_credits']):>6s} tín dụng",
        "",
        "2. HIỆU QUẢ TIẾT KIỆM TÍN DỤNG (SKILL 04c OMNI CREDIT OPTIMIZER)",
        sub,
        f"  • Chuẩn gốc chưa tối ưu (720p 8s tất cả shot) : {_fmt_int(stats['baseline_720_8s'])} tín dụng",
        f"  • Tiết kiệm từ {stats['zero_shots_count']} shot Motion-Still (0 credit)  : {_fmt_int(stats['saved_zero_motion'])} tín dụng",
        f"  • Tiết kiệm thực tế (lần đầu vs chuẩn gốc)    : {_fmt_int(stats['init_saved_vs_baseline'])} tín dụng",
        f"  • Tiết kiệm ròng (đã tính cả reroll QC)       : {_fmt_int(stats['net_saved_vs_baseline'])} tín dụng",
        "  • Biểu phí chuẩn Google Flow: Video 360p = 1 cr/giây | Video 720p = 3 cr/giây | Upscale 1080p = 0 cr | Ảnh Ultra = 0 cr",
        "",
        "3. PHÂN BỔ THEO TÀI KHOẢN GOOGLE FLOW",
        sub,
        f"  {'Account ID':<14} {'Email':<28} {'Gói':<6} {'Ảnh':>4} {'Vid':>4} {'RR':>3} {'Đã dùng':>10} {'Số dư Flow':>14}",
        "  " + "-" * 92,
    ]
    if stats["accounts"]:
        for ac in stats["accounts"]:
            bal_str = f"{_fmt_int(ac['last_seen_balance'])} cr" if ac.get("last_seen_balance") is not None else "chưa đo"
            lines.append(
                f"  {ac['account_id']:<14} {ac['email']:<28} {ac['tier']:<6} "
                f"{ac['img_calls']:>4d} {ac['vid_calls']:>4d} {ac['reroll_calls']:>3d} "
                f"{_fmt_int(ac['credits_used']):>10} {bal_str:>14}"
            )
            if ac.get("reset_info"):
                lines.append(f"      ↳ Chu kỳ cấp lại: {ac['reset_info']}")
    else:
        lines.append("  (Chưa có dữ liệu tài khoản)")

    sec_no = 4
    if stats["sessions"]:
        lines.extend([
            "",
            f"{sec_no}. LỊCH SỬ PHIÊN CHẠY ĐO TRỰC TIẾP TỪ DOM FLOW",
            sub,
        ])
        for sess in stats["sessions"][-15:]:
            b_bef = _fmt_int(sess.get("balance_before"))
            b_aft = _fmt_int(sess.get("balance_after"))
            delta = _fmt_int(sess.get("dom_balance_delta"))
            lines.append(
                f"  [{sess.get('timestamp', '')}] {sess.get('account_id', '')} ({sess.get('email', '')}) "
                f"| phase={sess.get('phase', '')} | Trước={b_bef} -> Sau={b_aft} | Thực trừ DOM={delta} tín dụng"
            )
        sec_no += 1

    lines.extend([
        "",
        f"{sec_no}. CHI TIẾT TÍN DỤNG THEO TỪNG SHOT",
        sub,
        f"  {'STT':>3}  {'Shot ID':<20} {'Chế độ Render':<20} {'Gen->Tải':<12} {'Giây':>4} {'Lượt Vid':>9} {'Tín dụng':>9}  {'Tài khoản'}",
        "  " + "-" * 92,
    ])
    for r in stats["shot_rows"]:
        lines.append(
            f"  {r['idx']:>3d}  {r['shot_id']:<20} {r['tier']:<20} {r['res']:<12} "
            f"{r['dur']:>4} {r['calls']:>9} {_fmt_int(r['credits']):>9}  {r['accounts']}"
        )
    lines.append(sep)
    return "\n".join(lines) + "\n"


def render_series_summary_txt(series_slug: str, all_stats: List[Dict[str, Any]]) -> str:
    sep = "=" * 112
    sub = "-" * 112
    rendered = [s for s in all_stats if s["has_activity"]]
    unrendered = [s for s in all_stats if not s["has_activity"]]

    grand_img_calls = sum(s["img_calls"] for s in rendered)
    grand_vid_init = sum(s["vid_init_calls"] for s in rendered)
    grand_vid_rr = sum(s["vid_reroll_calls"] for s in rendered)
    grand_credits = sum(s["total_credits"] for s in rendered)
    grand_saved = sum(s["net_saved_vs_baseline"] for s in rendered)

    # Aggregate latest account balances across episodes
    acct_summary: Dict[str, Dict[str, Any]] = {}
    for s in rendered:
        for ac in s["accounts"]:
            aid = ac["account_id"]
            if aid not in acct_summary:
                acct_summary[aid] = {
                    "account_id": aid,
                    "email": ac["email"],
                    "tier": ac["tier"],
                    "credits_used": 0,
                    "last_seen_balance": ac.get("last_seen_balance"),
                    "reset_info": ac.get("reset_info") or "",
                }
            acct_summary[aid]["credits_used"] += ac["credits_used"]
            if ac.get("last_seen_balance") is not None:
                acct_summary[aid]["last_seen_balance"] = ac["last_seen_balance"]
            if ac.get("reset_info"):
                acct_summary[aid]["reset_info"] = ac["reset_info"]

    lines: List[str] = [
        sep,
        f"TỔNG HỢP THỐNG KÊ TÍN DỤNG GOOGLE FLOW TOÀN SERIES — {series_slug}",
        sep,
        f"Cập nhật lúc          : {_now_iso()}",
        f"Số tập đã có dữ liệu  : {len(rendered)} tập (chưa render: {len(unrendered)} tập)",
        f"★ TỔNG TÍN DỤNG ĐÃ DÙNG TOÀN SERIES : {_fmt_int(grand_credits)} tín dụng",
        f"★ TỔNG TIẾT KIỆM RÒNG (SKILL 04c)   : {_fmt_int(grand_saved)} tín dụng",
        "",
        "1. BẢNG THỐNG KÊ TÍN DỤNG TỪNG TẬP ĐÃ SẢN XUẤT",
        sub,
        f"  {'Episode ID':<38} {'Shot':>4} {'Ảnh':>4} {'Vid':>4} {'RR':>3} {'Đã dùng':>10} {'Tiết kiệm':>10}  {'Tài khoản'}",
        "  " + "-" * 108,
    ]
    for s in rendered:
        ac_list = ",".join(a["account_id"] for a in s["accounts"] if a["credits_used"] > 0 or a["img_calls"] > 0) or "—"
        lines.append(
            f"  {s['episode_id']:<38} {s['total_shots']:>4d} {s['img_calls']:>4d} "
            f"{s['vid_init_calls']:>4d} {s['vid_reroll_calls']:>3d} "
            f"{_fmt_int(s['total_credits']):>10} {_fmt_int(s['net_saved_vs_baseline']):>10}  {ac_list}"
        )
    lines.extend([
        "  " + "-" * 108,
        f"  {'TỔNG CỘNG':<38} {'':>4} {grand_img_calls:>4d} {grand_vid_init:>4d} {grand_vid_rr:>3d} "
        f"{_fmt_int(grand_credits):>10} {_fmt_int(grand_saved):>10}",
        "",
        "2. TỔNG HỢP THEO TÀI KHOẢN GOOGLE FLOW",
        sub,
        f"  {'Account ID':<16} {'Email':<30} {'Gói':<6} {'Tổng đã dùng':>14} {'Số dư hiện tại':>16}  {'Chu kỳ đặt lại'}",
        "  " + "-" * 108,
    ])
    for ac in acct_summary.values():
        bal_str = f"{_fmt_int(ac['last_seen_balance'])} cr" if ac.get("last_seen_balance") is not None else "chưa đo"
        lines.append(
            f"  {ac['account_id']:<16} {ac['email']:<30} {ac['tier']:<6} "
            f"{_fmt_int(ac['credits_used']):>14} {bal_str:>16}  {ac.get('reset_info', '')}"
        )

    if unrendered:
        lines.extend([
            "",
            f"3. CÁC TẬP CHƯA RENDER ({len(unrendered)} tập — 0 tín dụng đã dùng)",
            sub,
            "  " + ", ".join(s["episode_id"] for s in unrendered),
        ])

    lines.append(sep)
    return "\n".join(lines) + "\n"


def write_episode_reports(series_slug: str, ep_id: str, ep_dir: Path, stats: Dict[str, Any]) -> Tuple[Path, Path]:
    txt = render_episode_txt(series_slug, stats)
    root_txt = ep_dir / "flow_credits_used.txt"
    dist_txt = ep_dir / "dist" / "flow_credits_used.txt"
    root_txt.write_text(txt, encoding="utf-8")
    dist_txt.parent.mkdir(parents=True, exist_ok=True)
    dist_txt.write_text(txt, encoding="utf-8")
    return root_txt, dist_txt


def collect_canonical_episodes(series_dir: Path) -> List[str]:
    eps_root = series_dir / "episodes"
    if not eps_root.exists():
        return []
    parsed = []
    for d in eps_root.iterdir():
        if not d.is_dir():
            continue
        ord_info = _parse_episode_order(d.name)
        if ord_info is None:
            continue
        parsed.append((ord_info, d.name))
    has_split = any(p[0][2] for p in parsed)
    filtered = [p for p in parsed if (p[0][2] if has_split else True)]
    filtered.sort(key=lambda x: (x[0][0], x[0][1], x[1]))
    return [name for _, name in filtered]


def refresh_series_summary(series_slug: str, studio_cfg: Dict[str, Any], backfill: bool = False) -> Tuple[Path, List[Dict[str, Any]]]:
    sdir = get_series_dir(series_slug)
    ep_ids = collect_canonical_episodes(sdir)
    all_stats: List[Dict[str, Any]] = []
    for eid in ep_ids:
        ep_dir = sdir / "episodes" / eid
        ledger = load_or_init_ledger(series_slug, eid, ep_dir)
        if backfill and backfill_episode_ledger(series_slug, eid, ep_dir, ledger, studio_cfg):
            save_ledger(ep_dir, ledger)
        stats = compute_episode_stats(eid, ep_dir, ledger)
        if stats["has_activity"]:
            write_episode_reports(series_slug, eid, ep_dir, stats)
        all_stats.append(stats)

    summary_path = sdir / "flow_credits_summary.txt"
    summary_path.write_text(render_series_summary_txt(series_slug, all_stats), encoding="utf-8")
    return summary_path, all_stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate per-episode and series-wide Google Flow credit usage .txt reports")
    parser.add_argument("--series", default=None, help="Series slug (default: active_series from studio.config.json)")
    parser.add_argument("--episode", default=None, help="Specific episode ID to report")
    parser.add_argument("--all", action="store_true", help="Refresh reports across all canonical episodes in the series")
    parser.add_argument("--backfill", action="store_true", help="Idempotently backfill ledger for already-rendered episodes")
    args = parser.parse_args()

    studio_cfg = load_studio_config(args.series)
    series_slug = args.series or studio_cfg["active_series"]

    if args.episode and not args.all:
        ep_dir = get_episode_dir(series_slug, args.episode)
        ledger = load_or_init_ledger(series_slug, args.episode, ep_dir)
        if args.backfill and backfill_episode_ledger(series_slug, args.episode, ep_dir, ledger, studio_cfg):
            save_ledger(ep_dir, ledger)
        elif not (ep_dir / ".harness" / "flow_credit_ledger.json").exists():
            save_ledger(ep_dir, ledger)
        stats = compute_episode_stats(args.episode, ep_dir, ledger)
        root_txt, dist_txt = write_episode_reports(series_slug, args.episode, ep_dir, stats)
        summary_path, _ = refresh_series_summary(series_slug, studio_cfg, backfill=False)
        print(
            f"[FLOW CREDITS] {args.episode}: {stats['total_credits']} credits used "
            f"(img={stats['img_calls']}/{stats['img_credits']}cr, vid={stats['vid_init_calls']}/{stats['vid_init_credits']}cr, "
            f"reroll={stats['vid_reroll_calls']}/{stats['vid_reroll_credits']}cr) -> {root_txt.relative_to(WORKSPACE_ROOT)} & {summary_path.relative_to(WORKSPACE_ROOT)}"
        )
    else:
        summary_path, all_stats = refresh_series_summary(series_slug, studio_cfg, backfill=args.backfill)
        rendered = [s for s in all_stats if s["has_activity"]]
        grand = sum(s["total_credits"] for s in rendered)
        print(
            f"[FLOW CREDITS SUMMARY] {series_slug}: {len(rendered)} rendered episode(s), "
            f"{grand} total credits used -> {summary_path.relative_to(WORKSPACE_ROOT)}"
        )
        for s in rendered:
            print(
                f"  • {s['episode_id']}: {s['total_credits']} cr "
                f"(img={s['img_calls']}, vid={s['vid_init_calls']}, reroll={s['vid_reroll_calls']}, saved={s['net_saved_vs_baseline']} cr)"
            )


if __name__ == "__main__":
    main()
