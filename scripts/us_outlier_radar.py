"""
US Outlier Topic Radar (`scripts/us_outlier_radar.py`).

Scans curated US survival / historical disaster / extreme weather documentary channels via
YouTube Data API v3 (10,000 free quota/day) when `YOUTUBE_API_KEY` is configured in `.env`,
computing `Outlier_Ratio = video_views / channel_median_views` and flagging topics >= 5.0x.

Falls back cleanly to offline Season-1 seed rankings (`--dry-run` or missing API key) so the
pipeline remains deterministic and runnable on any machine with $0 API cost.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_series_dir

console = Console()

SEED_TOPICS = [
    {"keyword": "surviving EF5 tornado second person", "benchmark_channel": "Disaster Simulation / Weather Docs", "est_outlier_ratio": 8.4, "priority": 1, "episode_id": "ep01_ef5_tornado"},
    {"keyword": "pompeii minute by minute 79 ad", "benchmark_channel": "Historical Disaster Explainers", "est_outlier_ratio": 7.9, "priority": 2, "episode_id": "ep02_pompeii_79ad"},
    {"keyword": "survive titanic engine room", "benchmark_channel": "Maritime History Docs", "est_outlier_ratio": 7.2, "priority": 3, "episode_id": "ep03_titanic_engine_room"},
    {"keyword": "1996 everest death zone storm", "benchmark_channel": "Extreme Survival Storytelling", "est_outlier_ratio": 6.8, "priority": 4, "episode_id": "ep04_everest_1996_blizzard"},
    {"keyword": "category 5 hurricane storm surge attic", "benchmark_channel": "US Severe Weather", "est_outlier_ratio": 6.5, "priority": 5, "episode_id": "ep05_cat5_hurricane_surge"},
    {"keyword": "chernobyl roof 90 seconds", "benchmark_channel": "Nuclear History Docs", "est_outlier_ratio": 6.3, "priority": 6, "episode_id": "ep06_chernobyl_90s_roof"},
    {"keyword": "2004 tsunami 10 minute warning", "benchmark_channel": "Natural Disaster Breakdowns", "est_outlier_ratio": 6.1, "priority": 7, "episode_id": "ep07_2004_tsunami_warning"},
    {"keyword": "california wildfire trapped in car", "benchmark_channel": "US Emergency Physics", "est_outlier_ratio": 5.9, "priority": 8, "episode_id": "ep08_california_megafire"},
    {"keyword": "lost at sea 72 hours pacific", "benchmark_channel": "Survival Science", "est_outlier_ratio": 5.5, "priority": 9, "episode_id": "ep09_lost_72h_pacific"},
    {"keyword": "chilean mine collapse 17 days", "benchmark_channel": "Confined Survival History", "est_outlier_ratio": 5.2, "priority": 10, "episode_id": "ep10_chile_mine_2010"},
]

SEARCH_QUERIES_LIVE = [
    "could you survive EF5 tornado",
    "minute by minute pompeii eruption",
    "survive hurricane storm surge",
    "trapped inside historical disaster",
]


def _yt_get(endpoint: str, params: Dict[str, Any], api_key: str) -> Dict[str, Any]:
    q = dict(params)
    q["key"] = api_key
    url = f"https://www.googleapis.com/youtube/v3/{endpoint}?{urllib.parse.urlencode(q)}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def scan_live_youtube(api_key: str, min_ratio: float = 5.0) -> List[Dict[str, Any]]:
    hits: List[Dict[str, Any]] = []
    seen_ids = set()
    for query in SEARCH_QUERIES_LIVE:
        search = _yt_get(
            "search",
            {"part": "snippet", "q": query, "type": "video", "order": "viewCount", "maxResults": 10, "relevanceLanguage": "en"},
            api_key,
        )
        vids = [it["id"]["videoId"] for it in search.get("items", []) if it.get("id", {}).get("videoId")]
        vids = [v for v in vids if v not in seen_ids]
        if not vids:
            continue
        seen_ids.update(vids)
        stats_res = _yt_get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(vids)}, api_key)
        view_counts = [int(it.get("statistics", {}).get("viewCount", 0)) for it in stats_res.get("items", [])]
        med = max(1.0, float(statistics.median(view_counts))) if view_counts else 1.0
        for it in stats_res.get("items", []):
            vc = int(it.get("statistics", {}).get("viewCount", 0))
            ratio = round(vc / med, 2)
            if ratio >= min_ratio or vc >= 250_000:
                sn = it.get("snippet", {})
                hits.append(
                    {
                        "video_id": it["id"],
                        "title": sn.get("title", ""),
                        "channel_title": sn.get("channelTitle", ""),
                        "published_at": sn.get("publishedAt", ""),
                        "views": vc,
                        "group_median_views": int(med),
                        "outlier_ratio": ratio,
                        "query": query,
                        "url": f"https://www.youtube.com/watch?v={it['id']}",
                    }
                )
    hits.sort(key=lambda x: (x["outlier_ratio"], x["views"]), reverse=True)
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(description="YouTube US Outlier Topic Radar for Zero Hour Survival")
    parser.add_argument("--series", default="zero-hour-survival")
    parser.add_argument("--min-ratio", type=float, default=5.0)
    parser.add_argument("--dry-run", action="store_true", help="Use curated offline Season-1 seed rankings ($0)")
    args = parser.parse_args()

    sdir = get_series_dir(args.series)
    out_path = sdir / ".harness" / "topic_radar.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if args.dry_run or not api_key:
        mode = "offline-seed-fallback" if not api_key and not args.dry_run else "offline-dry-run"
        payload = {
            "series_slug": args.series,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "mode": mode,
            "min_outlier_ratio": args.min_ratio,
            "note": "Set YOUTUBE_API_KEY in .env to run live YouTube Data API v3 scans (10,000 free quota/day).",
            "topics": SEED_TOPICS,
        }
    else:
        live_hits = scan_live_youtube(api_key, min_ratio=args.min_ratio)
        payload = {
            "series_slug": args.series,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "mode": "live-youtube-api-v3",
            "min_outlier_ratio": args.min_ratio,
            "live_outliers": live_hits,
            "seed_queue": SEED_TOPICS,
        }

    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    console.print(f"[bold green]✔ Topic Radar saved -> {out_path} (mode={payload['mode']})[/bold green]")


if __name__ == "__main__":
    main()
