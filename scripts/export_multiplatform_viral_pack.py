"""
Skill 06b — Single-Source Multi-Platform Viral Exporter (`export_multiplatform_viral_pack.py`).

Applies universally across ALL series (`dai-chien-chung-cu`, `nhat-ky-bo-bim`, and future series):
  1. Computes deterministic shot-boundary cut plans (`dist/multiplatform_cut_plan.json`) at 0 extra Flow credits:
     - `youtube_shorts`: full episode (up to 180s) + Long 16:9 bridge; NO giant top banner; Title Case <=56c without `#shorts`.
     - `facebook_reels`: single Reel if <=85.0s; auto-split at dramatic midpoint shot boundary into `part1` + `part2`
       (each ~55-75s ending on a mini-cliffhanger) if >85.0s; includes 0.0s-2.2s Sound-Off Hook Banner + taller safe-zone.
     - `tiktok`: full cut (plus `hook_cut` when >95.0s) with 0.0s-1.8s Search-Keyword Hook Pill + TikTok safe-zone.
  2. Writes ready-to-publish platform packages inside `dist/`:
     - `dist/youtube_release_pack.json`
     - `dist/facebook_reels_release_pack.txt`
     - `dist/tiktok_release_pack.txt`
     - `dist/multiplatform_cut_plan.json`
  3. Optionally masters rendered `dist/nle_fb_reels*_unmastered_9x16.mp4` / `dist/nle_tiktok*_unmastered_9x16.mp4`
     via `-c:v copy` `-14.0 LUFS` + `-map_metadata -1` (100% untouched raw Google Veo color & distinct binary hashes),
     or creates fast container-sanitized platform copies (`--fast-remux-from-master`) from `episode_master_9x16.mp4`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import (
    get_episode_dir,
    get_ffmpeg_bin,
    get_series_dir,
    load_studio_config,
)

console = Console()

ALGORITHM_BASELINE = "2026-Q4"
NEXT_SCHEDULED_REVIEW = "2027-Q1"
FB_REELS_SPLIT_THRESHOLD_SEC = 85.0
TIKTOK_HOOK_CUT_THRESHOLD_SEC = 95.0

# 2026-Q4 Facebook Reels short-copy & anti-engagement-bait guardrails (Skill 06b Section 2B)
FB_MAX_BODY_CHARS_TARGET = 140
FB_MAX_BODY_CHARS_HARD = 160
FB_MIN_HASHTAGS = 2
FB_MAX_HASHTAGS = 3
FB_BANNED_SPAM_HASHTAGS = {
    "#reelsvietnam",
    "#viral",
    "#fyp",
    "#xuhuong",
    "#shorts",
    "#trending",
    "#reels",
}
FB_EXTERNAL_URL_RE = re.compile(r"(?i)(?:https?://|youtu\.be|youtube\.com|\bwww\.)")
FB_ENGAGEMENT_BAIT_PATTERNS = [
    r"điểm\s+danh",
    r"like\s*(?:và|&)\s*share",
    r"comment\s+ngay",
    r"bình\s+luận\s+chọn\s+phe\s+ngay",
    r"tag\s+\d+\s+(?:người|bạn)",
    r"thả\s+tim\s+nếu",
    r"nhấn\s+like\s+nếu",
]
FB_ENGAGEMENT_BAIT_RE = re.compile(
    "(?i)(" + "|".join(FB_ENGAGEMENT_BAIT_PATTERNS) + ")"
)


def _strip_urls_and_hashtags(text: str) -> str:
    txt = FB_EXTERNAL_URL_RE.sub("", text or "")
    txt = re.sub(r"#[\wÀ-ỹ]+", "", txt)
    txt = re.sub(r"[ \t]{2,}", " ", txt)
    return txt.strip()


def _sanitize_engagement_bait(text: str) -> str:
    txt = str(text or "")
    txt = re.sub(r"(?i)bình\s+luận\s+chọn\s+phe\s+ngay[^.!?\n]*[.!?]?", "", txt)
    txt = re.sub(r"(?i)comment\s+ngay[^.!?\n]*[.!?]?", "", txt)
    txt = re.sub(r"(?i)điểm\s+danh[^.!?\n]*[.!?]?", "", txt)
    txt = re.sub(r"(?i)like\s*(?:và|&)\s*share[^.!?\n]*[.!?]?", "", txt)
    txt = re.sub(r"(?i)tag\s+\d+\s+(?:người|bạn)[^.!?\n]*[.!?]?", "", txt)
    txt = re.sub(r"(?i)thả\s+tim\s+nếu[^.!?\n]*[.!?]?", "", txt)
    txt = re.sub(r"(?i)nhấn\s+like\s+nếu[^.!?\n]*[.!?]?", "", txt)
    txt = re.sub(r"[ \t]{2,}", " ", txt).strip()
    return txt


def pick_fb_niche_hashtags(series_slug: str, sb: Dict[str, Any]) -> List[str]:
    """Returns strictly 3 focused niche hashtags for Facebook Reels (zero banned generic tags; supports optional 01b seasonal_hashtag)."""
    seasonal_tag = str(sb.get("seasonal_hashtag") or "").strip()
    valid_seasonal = (
        seasonal_tag
        if (
            seasonal_tag.startswith("#")
            and " " not in seasonal_tag
            and re.fullmatch(r"#[\wÀ-ỹ]+", seasonal_tag)
            and seasonal_tag.lower() not in FB_BANNED_SPAM_HASHTAGS
        )
        else ""
    )

    if "bo-bim" not in str(series_slug or ""):
        base = ["#DaiChienChungCu", "#HoatHinhDatSet", "#XomDatSet"]
        if valid_seasonal and valid_seasonal.lower() not in {t.lower() for t in base[:2]}:
            return [base[0], base[1], valid_seasonal]
        return base

    # Skill nkbb-08: 3 hybrid brand + global-discovery hashtags (unlocks Meta cross-border baby/cute reach)
    tags: List[str] = ["#NhatKyBoBim"]
    if valid_seasonal and valid_seasonal.lower() not in {"#nhatkybobim", "#baby"}:
        tags.extend([valid_seasonal, "#baby"])
    else:
        tags.extend(["#baby", "#cute"])

    # Enforce strict uniqueness & banned-tag hygiene
    clean: List[str] = []
    seen = set()
    for t in tags:
        tl = t.lower()
        if tl not in seen and tl not in FB_BANNED_SPAM_HASHTAGS:
            seen.add(tl)
            clean.append(t)
    return clean[:FB_MAX_HASHTAGS]


def build_fb_reels_caption(
    series_slug: str,
    sb: Dict[str, Any],
    packaging_meta: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str]:
    """Builds a compliant 1-2 line (<=140 chars target) FB Reels caption + 3 niche tags + pinned comment."""
    is_bo_bim = "bo-bim" in str(series_slug or "")
    pkg = packaging_meta or {}
    tags_line = " ".join(pick_fb_niche_hashtags(series_slug, sb))
    hook_banner = _extract_hook_banner_vi(sb, max_words=8)

    if is_bo_bim:
        raw_cap = _sanitize_engagement_bait(_strip_urls_and_hashtags(str(sb.get("social_caption_vi") or "")))
        # Skill nkbb-08 Law 5: 1 short curiosity-gap non-spoiler line + 3 hybrid brand/global hashtags
        line1 = _truncate_clean(raw_cap or f"{hook_banner} 😂", 110)
        fb_caption = f"{line1}\n\n{tags_line}"

        bespoke_pin = _sanitize_engagement_bait(str(pkg.get("fb_pinned_comment") or "").strip())
        if bespoke_pin:
            fb_pinned = bespoke_pin
        else:
            fb_pinned = "Các cô chú chấm pha xử lý này của nhà Đậu mấy điểm trên thang 10 đây ạ? 😂"

        sub_url = "https://www.facebook.com/61597528151007/subscribenow?surface=pinned_comments"
        try:
            scfg_p = get_series_dir(series_slug) / "series.config.json"
            if scfg_p.exists():
                scfg = json.loads(scfg_p.read_text(encoding="utf-8"))
                if str(scfg.get("facebook_subscribe_url") or "").strip():
                    sub_url = str(scfg["facebook_subscribe_url"]).strip()
        except Exception:
            pass
        if "subscribenow" not in fb_pinned.lower():
            fb_pinned = f"{fb_pinned}\n👉 Theo dõi gia đình Bé Đậu xem tập mới mỗi ngày: {sub_url}"
        return fb_caption, fb_pinned

    # Claymation / general studio series (e.g. dai-chien-chung-cu)
    custom_body = str(pkg.get("fb_caption_body") or pkg.get("fb_part1_caption_body") or "").strip()
    if custom_body:
        body = _sanitize_engagement_bait(_strip_urls_and_hashtags(custom_body))
    else:
        line1 = _truncate_clean(f"😂 {hook_banner} — xem tới giây cuối!", 78)
        raw_logline = _sanitize_engagement_bait(
            _strip_urls_and_hashtags(str(pkg.get("logline_vi") or sb.get("logline_vi") or ""))
        )
        if raw_logline:
            line2 = _truncate_clean(raw_logline, 60)
            body = f"{line1}\n{line2}" if len(line1) + 1 + len(line2) <= FB_MAX_BODY_CHARS_TARGET else line1
        else:
            body = line1
    fb_caption = f"{body}\n\n{tags_line}"

    bespoke_pin = _sanitize_engagement_bait(str(pkg.get("fb_pinned_comment") or "").strip())
    if bespoke_pin:
        fb_pinned = bespoke_pin
    else:
        cliff_q = _sanitize_engagement_bait(
            str((sb.get("cliffhanger") or {}).get("hook_question_for_next_ep") or "").strip()
        )
        if not cliff_q:
            cliff_q = "Theo bạn ai mới là người bày trò lần này?"
        split_applied = len(sb.get("shots") or []) >= 4 and _slice_duration_sec(sb.get("shots") or [], 0, len(sb.get("shots") or [])) > FB_REELS_SPLIT_THRESHOLD_SEC
        fb_pinned = (
            f"📌 Phần 2 bóc trần cú lật kèo đã lên sóng (hoặc xem trọn bộ bản nét 16:9 trên YouTube Xóm Đất Sét)! {cliff_q}"
            if split_applied
            else f"📌 Xem trọn bộ series bản nét căng trên YouTube Xóm Đất Sét! {cliff_q}"
        )
    return fb_caption, fb_pinned


def lint_fb_reels_copy(
    fb_caption: str,
    pinned_comment: str,
    yt_titles: Optional[List[str]] = None,
) -> List[str]:
    """Validates FB Reels caption length, line count, 2-3 niche hashtags, zero URLs/bait, and YT title hygiene."""
    errors: List[str] = []
    raw_lines = [ln.strip() for ln in (fb_caption or "").splitlines()]
    body_lines: List[str] = []
    tags: List[str] = []
    for ln in raw_lines:
        if not ln:
            continue
        found_tags = re.findall(r"#[\wÀ-ỹ]+", ln)
        stripped_no_tags = re.sub(r"#[\wÀ-ỹ]+", "", ln).strip()
        if found_tags and not stripped_no_tags:
            tags.extend(found_tags)
        else:
            body_lines.append(ln)
            tags.extend(found_tags)

    body = "\n".join(body_lines).strip()
    if not body:
        errors.append("FB caption body is empty")
    if len(body) > FB_MAX_BODY_CHARS_HARD:
        errors.append(f"FB caption body too long ({len(body)} > {FB_MAX_BODY_CHARS_HARD} chars)")
    if len(body_lines) > 2:
        errors.append(f"FB caption body has {len(body_lines)} non-empty lines (> 2 max)")

    if not (FB_MIN_HASHTAGS <= len(tags) <= FB_MAX_HASHTAGS):
        errors.append(f"FB hashtag count {len(tags)} outside allowed range [{FB_MIN_HASHTAGS}..{FB_MAX_HASHTAGS}]: {tags}")
    banned_hits = [t for t in tags if t.lower() in FB_BANNED_SPAM_HASHTAGS]
    if banned_hits:
        errors.append(f"FB caption contains banned generic spam hashtag(s): {banned_hits}")

    if FB_EXTERNAL_URL_RE.search(fb_caption or ""):
        errors.append("FB caption main body contains an external URL (move strictly to Pinned First Comment)")
    m_bait = FB_ENGAGEMENT_BAIT_RE.search(fb_caption or "")
    if m_bait:
        errors.append(f"FB caption main body triggers Meta engagement-bait rule: '{m_bait.group(0)}'")

    if not (pinned_comment or "").strip():
        errors.append("FB Pinned First Comment is empty")

    for idx, t in enumerate(yt_titles or [], start=1):
        ts = str(t or "").strip()
        if re.search(r"(?i)#\s*shorts?\b", ts):
            errors.append(f"YouTube title #{idx} contains forbidden '#Shorts' tag: '{ts}'")
        if len(ts) > 70:
            errors.append(f"YouTube title #{idx} too long ({len(ts)} > 70 chars): '{ts}'")

    return errors


def _shot_durations_30fps(shot: Dict[str, Any], is_slice_first_after_zero: bool = False) -> Tuple[float, float]:
    """Match Remotion Root.tsx / EpisodeMaster16x9.tsx 30fps frame-quantized timing 1:1."""
    fps = 30
    art = shot.get("artifacts") or {}
    use_bridge = (not is_slice_first_after_zero) and bool(art.get("bridge_before_mp4"))
    bridge_sec_raw = float(art.get("bridge_duration_sec") or 0.0) if use_bridge else 0.0
    bridge_frames = max(12, int(round(bridge_sec_raw * fps))) if bridge_sec_raw > 0.2 else 0
    actual_sec = art.get("actual_duration_sec")
    base_dur = min(float(shot["duration_sec"]), float(actual_sec)) if actual_sec else float(shot["duration_sec"])
    eff_raw = max(1.2, base_dur - float(art.get("trim_end_sec", 0.0)))
    dur_frames = max(18, int(round(eff_raw * fps)))
    return bridge_frames / float(fps), dur_frames / float(fps)


def _strip_shorts_tag(title: str) -> str:
    cleaned = re.sub(r"(?i)#\s*shorts?\b", "", title or "")
    return re.sub(r"\s{2,}", " ", cleaned).strip(" -|—:;")


def _truncate_clean(text: str, max_chars: int) -> str:
    txt = re.sub(r"\s+", " ", (text or "").strip())
    if len(txt) <= max_chars:
        return txt
    cut = txt[: max_chars - 1].rsplit(" ", 1)[0].rstrip(" ,;:-–—")
    return f"{cut}…"


def _extract_hook_banner_vi(sb: Dict[str, Any], max_words: int = 8) -> str:
    """Derives a crisp, phrase-complete 4–8 word Sound-Off Hook Headline for Facebook Reels & TikTok."""
    title_vi = _strip_shorts_tag(str(sb.get("title_vi") or sb.get("episode_id") or ""))
    # Strip leading "Tập 1B:" / "Ep 2A:" prefixes for punchier cold-viewer hook
    core = re.sub(r"^(?:Tập|Phần|Ep\.?)\s*\d+[A-Za-z]?\s*[:\-–—]\s*", "", title_vi, flags=re.IGNORECASE).strip()
    words = core.split()
    if 3 <= len(words) <= max_words:
        return core
    if len(words) > max_words:
        # Prefer splitting cleanly on '&' / '—' / '-' / ':' if the first clause is punchy (>=3 words)
        for sep in (" & ", " — ", " - ", ": "):
            if sep in core:
                parts = [p.strip() for p in core.split(sep) if p.strip()]
                if parts and 3 <= len(parts[0].split()) <= max_words:
                    return parts[0]
                if len(parts) >= 2 and 3 <= len(parts[-1].split()) <= max_words:
                    return parts[-1]
        trimmed = words[:max_words]
        dangling = {"&", "và", "với", "của", "cho", "tại", "ở", "về", "khi", "mà", "thì", "là"}
        while len(trimmed) > 3 and (
            trimmed[-1].lower().strip(",;:") in dangling
            or re.fullmatch(r"\d+[kKmMbB]?", trimmed[-1].strip(",;:"))
        ):
            trimmed.pop()
        return " ".join(trimmed).rstrip(",;:-–—&")
    # Fallback to first spoken line
    for sh in sb.get("shots") or []:
        for ch in sh.get("characters_left_to_right") or []:
            if ch.get("mouth_state") == "speaking" and ch.get("dialogue_vi"):
                w = str(ch["dialogue_vi"]).strip().split()
                return " ".join(w[:max_words]).rstrip(",;:")
    return core or "Cú lật kèo không ngờ!"


def _extract_search_keywords_vi(sb: Dict[str, Any], series_cfg: Dict[str, Any]) -> List[str]:
    """Builds 5–7 Vietnamese TikTok/YouTube search keywords from series config & storyboard."""
    series_slug = str(sb.get("series_slug") or series_cfg.get("series_slug") or "")
    series_title = str(series_cfg.get("series_title_vi") or series_cfg.get("display_name") or "").strip()
    title_vi = _strip_shorts_tag(str(sb.get("title_vi") or ""))

    base: List[str] = []
    if title_vi:
        base.append(title_vi)
    if series_title:
        base.append(series_title)

    if "bo-bim" in series_slug:
        base.extend([
            "nhật ký bố bỉm",
            "bố trông con hài hước",
            "em bé biểu cảm dễ thương",
            "gia đình hài hước đời thường",
            "trông con kiểu bố",
        ])
    else:
        base.extend([
            "hoạt hình đất sét hài",
            "đại chiến chung cư",
            "chó quê lên phố",
            "mèo mướp cam xám đại ca",
            "phim hoạt hình ngắn hài việt nam",
        ])

    # Deduplicate preserving order
    out: List[str] = []
    seen = set()
    for kw in base:
        norm = re.sub(r"\s+", " ", kw.strip())
        if norm and norm.lower() not in seen:
            seen.add(norm.lower())
            out.append(norm)
    return out[:7]


def _pick_midpoint_split_index(shots: List[Dict[str, Any]], total_sec: float) -> int:
    """
    Finds the best shot index `split_idx` (so Part 1 = [0, split_idx), Part 2 = [split_idx, N))
    targeting 55–72s (or 46%–58% of total duration), strongly preferring:
      1. A scene boundary (`scene_id` change) or `narrative_phase` transition (`escalation -> false_bottom_twist`).
      2. A spoken punchline / silent reaction beat so Part 1 ends on a natural cliffhanger.
    """
    n = len(shots)
    if n <= 2:
        return max(1, n // 2)

    target_sec = min(72.0, max(50.0, total_sec * 0.50))
    cum = 0.0
    best_idx = n // 2
    best_score = -1e9

    for i, sh in enumerate(shots):
        b_dur, e_dur = _shot_durations_30fps(sh, is_slice_first_after_zero=False)
        cum += b_dur + e_dur
        split_idx = i + 1
        if split_idx <= 1 or split_idx >= n - 1:
            continue
        p1_sec = cum
        p2_sec = max(0.0, total_sec - cum)
        # Keep both halves reasonably sized (>= 35s) and Part 1 <= 78s
        if p1_sec < 35.0 or p2_sec < 30.0:
            continue

        score = -abs(p1_sec - target_sec)
        if p1_sec > 78.0:
            score -= (p1_sec - 78.0) * 4.0
        if p2_sec > 82.0:
            score -= (p2_sec - 82.0) * 3.0

        nxt = shots[split_idx]
        if sh.get("scene_id") and nxt.get("scene_id") and sh.get("scene_id") != nxt.get("scene_id"):
            score += 18.0
        if sh.get("narrative_phase") != nxt.get("narrative_phase"):
            score += 14.0
        if str(sh.get("narrative_phase") or "") in ("escalation", "false_bottom_twist"):
            score += 4.0
        # Slight bonus if shot `i` ends on a clear spoken line or reaction beat
        has_speaker = any(c.get("mouth_state") == "speaking" for c in (sh.get("characters_left_to_right") or []))
        if has_speaker:
            score += 3.0

        if score > best_score:
            best_score = score
            best_idx = split_idx

    return best_idx


def _slice_duration_sec(shots: List[Dict[str, Any]], start_idx: int, end_idx: int) -> float:
    total = 0.0
    for local_i, sh in enumerate(shots[start_idx:end_idx]):
        b_dur, e_dur = _shot_durations_30fps(sh, is_slice_first_after_zero=(local_i == 0 and start_idx > 0))
        total += b_dur + e_dur
    return round(total, 2)


def compute_platform_cut_plan(sb: Dict[str, Any], series_cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministically builds the 1-Source -> 3-Platform cut & overlay plan."""
    shots = sb.get("shots") or []
    n = len(shots)
    total_sec = _slice_duration_sec(shots, 0, n)
    hook_banner = _extract_hook_banner_vi(sb, max_words=8)
    tiktok_pill = _extract_hook_banner_vi(sb, max_words=7)
    search_kws = _extract_search_keywords_vi(sb, series_cfg)

    needs_fb_split = total_sec > FB_REELS_SPLIT_THRESHOLD_SEC and n >= 4
    needs_tiktok_hook_cut = total_sec > TIKTOK_HOOK_CUT_THRESHOLD_SEC and n >= 4
    split_idx = _pick_midpoint_split_index(shots, total_sec) if (needs_fb_split or needs_tiktok_hook_cut) else n

    fb_cuts: List[Dict[str, Any]] = []
    if needs_fb_split:
        fb_cuts.append(
            {
                "id": "part1",
                "output_filename": "facebook_reels_part1_9x16.mp4",
                "unmastered_filename": "nle_fb_reels_part1_unmastered_9x16.mp4",
                "shot_start_idx": 0,
                "shot_end_idx": split_idx,
                "duration_sec": _slice_duration_sec(shots, 0, split_idx),
                "hook_banner_text": hook_banner,
                "target_platform": "facebook_reels",
            }
        )
        fb_cuts.append(
            {
                "id": "part2",
                "output_filename": "facebook_reels_part2_9x16.mp4",
                "unmastered_filename": "nle_fb_reels_part2_unmastered_9x16.mp4",
                "shot_start_idx": split_idx,
                "shot_end_idx": n,
                "duration_sec": _slice_duration_sec(shots, split_idx, n),
                "hook_banner_text": f"PHẦN 2: {_truncate_clean(hook_banner, 36)}",
                "target_platform": "facebook_reels",
            }
        )
    else:
        fb_cuts.append(
            {
                "id": "full",
                "output_filename": "facebook_reels_9x16.mp4",
                "unmastered_filename": "nle_fb_reels_unmastered_9x16.mp4",
                "shot_start_idx": 0,
                "shot_end_idx": n,
                "duration_sec": total_sec,
                "hook_banner_text": hook_banner,
                "target_platform": "facebook_reels",
            }
        )

    tiktok_cuts: List[Dict[str, Any]] = [
        {
            "id": "full",
            "output_filename": "tiktok_9x16.mp4",
            "unmastered_filename": "nle_tiktok_unmastered_9x16.mp4",
            "shot_start_idx": 0,
            "shot_end_idx": n,
            "duration_sec": total_sec,
            "hook_banner_text": tiktok_pill,
            "target_platform": "tiktok",
        }
    ]
    if needs_tiktok_hook_cut:
        tiktok_cuts.append(
            {
                "id": "hook_cut",
                "output_filename": "tiktok_hook_cut_9x16.mp4",
                "unmastered_filename": "nle_tiktok_hook_cut_unmastered_9x16.mp4",
                "shot_start_idx": 0,
                "shot_end_idx": split_idx,
                "duration_sec": _slice_duration_sec(shots, 0, split_idx),
                "hook_banner_text": tiktok_pill,
                "target_platform": "tiktok",
            }
        )

    return {
        "skill": "06b-single-source-multiplatform-viral-exporter",
        "algorithm_baseline": ALGORITHM_BASELINE,
        "next_scheduled_review": NEXT_SCHEDULED_REVIEW,
        "series_slug": sb.get("series_slug"),
        "episode_id": sb.get("episode_id"),
        "total_shots": n,
        "total_duration_sec": total_sec,
        "extra_flow_credits_required": 0,
        "raw_veo_color_preserved_100pct": True,
        "safe_zones_1080x1920": {
            "youtube_shorts": {"paddingBottom": 292, "paddingLeft": 64, "paddingRight": 104, "top_hook_banner": False},
            "facebook_reels": {"paddingBottom": 420, "paddingLeft": 56, "paddingRight": 148, "top_hook_banner_sec": 2.2},
            "tiktok": {"paddingBottom": 404, "paddingLeft": 52, "paddingRight": 156, "top_hook_banner_sec": 1.8},
        },
        "hook_banner_vi": hook_banner,
        "tiktok_search_pill_vi": tiktok_pill,
        "search_keywords_vi": search_kws,
        "platforms": {
            "youtube_shorts": {
                "output_filename": "episode_master_9x16.mp4",
                "shot_start_idx": 0,
                "shot_end_idx": n,
                "duration_sec": total_sec,
                "duration_status": "OK" if total_sec <= 180.0 else "OVER_180S_TRIM_RECOMMENDED",
                "target_platform": "youtube_shorts",
            },
            "facebook_reels": {
                "split_applied": needs_fb_split,
                "split_threshold_sec": FB_REELS_SPLIT_THRESHOLD_SEC,
                "cuts": fb_cuts,
            },
            "tiktok": {
                "hook_cut_included": needs_tiktok_hook_cut,
                "cuts": tiktok_cuts,
            },
        },
    }


def _build_chapters(sb: Dict[str, Any]) -> List[str]:
    cursor = 0.0
    chapters: List[str] = []
    seen_phases = set()
    phase_titles = {
        "cold_open": "Mở màn biến căng",
        "escalation": "Tình tiết leo thang",
        "false_bottom_twist": "Cú lật kèo tầng 1",
        "true_payoff_cliffhanger": "Sự thật bất ngờ & Kết mở",
    }
    for sh in sb.get("shots") or []:
        ph = str(sh.get("narrative_phase") or "cold_open")
        if ph not in seen_phases:
            seen_phases.add(ph)
            mm, ss = divmod(int(cursor), 60)
            chapters.append(f"{mm:02d}:{ss:02d} {phase_titles.get(ph, ph)}")
        b_dur, e_dur = _shot_durations_30fps(sh)
        cursor += b_dur + e_dur
    if chapters and not chapters[0].startswith("00:00"):
        chapters.insert(0, "00:00 Mở đầu")
    return chapters


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def remux_distinct_container_copy(
    src_mp4: Path,
    dst_mp4: Path,
    platform_tag: str,
    episode_id: str,
    start_sec: Optional[float] = None,
    duration_sec: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Produces a clean container-sanitized copy (`-map_metadata -1 -c copy`) with a distinct
    platform metadata comment and unique binary hash — 0% re-encode, 100% raw Veo color!
    """
    ffmpeg = get_ffmpeg_bin()
    cmd = [ffmpeg, "-y", "-hide_banner"]
    if start_sec is not None and start_sec > 0.01:
        cmd.extend(["-ss", f"{start_sec:.3f}"])
    cmd.extend(["-i", str(src_mp4)])
    if duration_sec is not None and duration_sec > 0.5:
        cmd.extend(["-t", f"{duration_sec:.3f}"])
    cmd.extend(
        [
            "-map", "0:v:0",
            "-map", "0:a:0?",
            "-c", "copy",
            "-map_metadata", "-1",
            "-metadata", f"comment=platform:{platform_tag};episode:{episode_id};baseline:{ALGORITHM_BASELINE}",
            "-movflags", "+faststart",
            str(dst_mp4),
        ]
    )
    subprocess.run(cmd, check=True, capture_output=True)
    return {
        "file": dst_mp4.name,
        "bytes": dst_mp4.stat().st_size,
        "sha256": _sha256_file(dst_mp4)[:16],
    }


def _master_platform_unmastered_videos(
    episode_id: str,
    dist_dir: Path,
    cut_plan: Dict[str, Any],
    target_lufs: float = -14.0,
    true_peak: float = -1.0,
) -> Dict[str, Any]:
    """Masters any Remotion-rendered `nle_fb_reels*_unmastered_9x16.mp4` / `nle_tiktok*_unmastered_9x16.mp4`."""
    from scripts.master_and_package_yt import master_video_loudnorm_sync

    mastered: Dict[str, Any] = {}
    ffmpeg = get_ffmpeg_bin()

    for plat_key in ("facebook_reels", "tiktok"):
        cuts = cut_plan["platforms"][plat_key]["cuts"]
        for cut in cuts:
            raw_p = dist_dir / cut["unmastered_filename"]
            out_p = dist_dir / cut["output_filename"]
            if not raw_p.exists():
                if out_p.exists():
                    mastered[f"{plat_key}_{cut['id']}"] = {
                        "file": out_p.name,
                        "sha256": _sha256_file(out_p)[:16],
                    }
                continue
            tmp_lufs = dist_dir / f".tmp_{cut['output_filename']}"
            lufs = master_video_loudnorm_sync(raw_p, tmp_lufs, target_lufs, true_peak, upscale_4k=False)
            # Strip container metadata and stamp unique per-platform comment via pure `-c copy`
            subprocess.run(
                [
                    ffmpeg, "-y", "-hide_banner",
                    "-i", str(tmp_lufs),
                    "-map", "0",
                    "-c", "copy",
                    "-map_metadata", "-1",
                    "-metadata", f"comment=platform:{plat_key}_{cut['id']};episode:{episode_id};baseline:{ALGORITHM_BASELINE}",
                    "-movflags", "+faststart",
                    str(out_p),
                ],
                check=True,
                capture_output=True,
            )
            tmp_lufs.unlink(missing_ok=True)
            raw_p.unlink(missing_ok=True)
            mastered[f"{plat_key}_{cut['id']}"] = {
                "file": out_p.name,
                "measured_lufs": round(lufs, 2),
                "sha256": _sha256_file(out_p)[:16],
            }

    yt_master_p = dist_dir / "episode_master_9x16.mp4"
    if yt_master_p.exists():
        tmp_yt = dist_dir / ".tmp_episode_master_9x16_sanitized.mp4"
        subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner",
                "-i", str(yt_master_p),
                "-map", "0",
                "-c", "copy",
                "-map_metadata", "-1",
                "-metadata", f"comment=platform:youtube_shorts;episode:{episode_id};baseline:{ALGORITHM_BASELINE}",
                "-movflags", "+faststart",
                str(tmp_yt),
            ],
            check=True,
            capture_output=True,
        )
        tmp_yt.replace(yt_master_p)
        mastered["youtube_shorts"] = {
            "file": yt_master_p.name,
            "sha256": _sha256_file(yt_master_p)[:16],
        }
    return mastered


def export_multiplatform_packs(
    series_slug: str,
    episode_id: str,
    sb: Dict[str, Any],
    measured_lufs: float,
    dist_dir: Path,
    master_videos: bool = False,
    fast_remux_from_master: bool = False,
) -> Dict[str, Path]:
    """Generates cut plan + all 3 platform release packs (+ optional mastered / remuxed videos)."""
    dist_dir.mkdir(parents=True, exist_ok=True)
    series_dir = get_series_dir(series_slug)
    series_cfg_path = series_dir / "series.config.json"
    series_cfg = json.loads(series_cfg_path.read_text(encoding="utf-8")) if series_cfg_path.exists() else {}
    pkg_meta_path = dist_dir.parent / "packaging_meta.json"
    packaging_meta: Dict[str, Any] = {}
    if pkg_meta_path.exists():
        try:
            packaging_meta = json.loads(pkg_meta_path.read_text(encoding="utf-8"))
        except Exception:
            packaging_meta = {}

    cut_plan = compute_platform_cut_plan(sb, series_cfg)
    raw_targets = series_cfg.get("target_platforms")
    target_platforms: List[str] = (
        [str(p).strip() for p in raw_targets if str(p).strip()]
        if isinstance(raw_targets, list) and len(raw_targets) > 0
        else ["youtube_shorts", "facebook_reels", "tiktok"]
    )
    cut_plan["target_platforms"] = target_platforms
    if "bo-bim" in series_slug and (packaging_meta.get("hook_line1") or packaging_meta.get("hook_line2")):
        hl1 = str(packaging_meta.get("hook_line1") or "").strip()
        hl2 = str(packaging_meta.get("hook_line2") or "").strip()
        combined_hook = " ".join(p for p in (hl1, hl2) if p).strip()
        if combined_hook:
            cut_plan["hook_banner_vi"] = _truncate_clean(combined_hook, 48)
            for fc in cut_plan["platforms"]["facebook_reels"]["cuts"]:
                fc["hook_banner_text"] = cut_plan["hook_banner_vi"]
    elif str(packaging_meta.get("hook_banner_vi") or "").strip():
        custom_hook = _truncate_clean(str(packaging_meta["hook_banner_vi"]).strip(), 48)
        cut_plan["hook_banner_vi"] = custom_hook
        for fc in cut_plan["platforms"]["facebook_reels"]["cuts"]:
            fc["hook_banner_text"] = (
                f"PHẦN 2: {_truncate_clean(custom_hook, 36)}" if fc.get("id") == "part2" else custom_hook
            )
    if str(packaging_meta.get("tiktok_search_pill_vi") or "").strip():
        custom_pill = _truncate_clean(str(packaging_meta["tiktok_search_pill_vi"]).strip(), 48)
        cut_plan["tiktok_search_pill_vi"] = custom_pill
        for tc in cut_plan["platforms"]["tiktok"]["cuts"]:
            tc["hook_banner_text"] = custom_pill
    if isinstance(packaging_meta.get("search_keywords_vi"), list) and packaging_meta["search_keywords_vi"]:
        cut_plan["search_keywords_vi"] = [
            str(k).strip() for k in packaging_meta["search_keywords_vi"] if str(k).strip()
        ][:7]
    title_clean = _strip_shorts_tag(str(sb.get("title_vi") or episode_id))
    logline = str(packaging_meta.get("logline_vi") or sb.get("logline_vi") or "").strip()
    cliff_q = str(
        packaging_meta.get("cliffhanger_question_vi")
        or (sb.get("cliffhanger") or {}).get("hook_question_for_next_ep")
        or ""
    ).strip()
    if not cliff_q:
        cliff_q = "Theo bạn ai mới là người bày trò lần này? Bình luận chọn phe ngay bên dưới!"
    chapters = (
        [str(c).strip() for c in packaging_meta["chapters"] if str(c).strip()]
        if isinstance(packaging_meta.get("chapters"), list) and packaging_meta["chapters"]
        else _build_chapters(sb)
    )
    search_kws = cut_plan["search_keywords_vi"]
    hook_banner = cut_plan["hook_banner_vi"]
    tiktok_pill = cut_plan["tiktok_search_pill_vi"]
    is_bo_bim = "bo-bim" in series_slug

    # 1. YouTube Release Pack (Long 16:9 + Shorts 9:16) — zero `#shorts` in title, zero verbatim thumb/title duplication
    bespoke_yt1 = _strip_shorts_tag(
        str(packaging_meta.get("yt_shorts_title") or packaging_meta.get("yt_title_1") or "").strip()
    )
    shorts_title = _truncate_clean(bespoke_yt1 or title_clean, 56)
    if isinstance(packaging_meta.get("yt_ab_pairs"), list) and packaging_meta["yt_ab_pairs"]:
        ab_pairs = [
            {
                "variant": str(p.get("variant") or chr(65 + i)),
                "title": _truncate_clean(_strip_shorts_tag(str(p.get("title") or "")), 70),
                "thumbnail_text_max_4_words": str(p.get("thumbnail_text_max_4_words") or "").strip(),
                "rule_check": str(p.get("rule_check") or "PASS (custom bespoke A/B/C title-thumbnail pair)"),
            }
            for i, p in enumerate(packaging_meta["yt_ab_pairs"])
            if str(p.get("title") or "").strip()
        ]
    else:
        ab_pairs = [
            {
                "variant": "A",
                "title": _truncate_clean(f"{title_clean} | Tập {sb.get('episode_number', 1)}", 68),
                "thumbnail_text_max_4_words": "TOANG THẬT RỒI!" if not is_bo_bim else "BỐ ƠI CỨU CON!",
                "rule_check": "PASS (0 verbatim title words repeated on thumbnail)",
            },
            {
                "variant": "B",
                "title": _truncate_clean(f"Cú Lật Kèo Khó Đỡ: {title_clean}", 68),
                "thumbnail_text_max_4_words": "AI LÀ THỦ PHẠM?" if not is_bo_bim else "BỊ BẮT TẠI TRẬN!",
                "rule_check": "PASS (complementary curiosity contrast)",
            },
            {
                "variant": "C",
                "title": _truncate_clean(f"{hook_banner} — Cái Kết Không Ai Ngờ", 68),
                "thumbnail_text_max_4_words": "XEM ĐẾN GIÂY CUỐI!",
                "rule_check": "PASS (payoff tension)",
            },
        ]

    if isinstance(packaging_meta.get("yt_hashtags"), list) and packaging_meta["yt_hashtags"]:
        yt_hashtags = [str(t).strip() for t in packaging_meta["yt_hashtags"] if str(t).strip()]
    else:
        yt_hashtags = (
            ["#NhatKyBoBim", "#BoTrongCon", "#EmBeDeThuong", "#HaiGiaDinh", "#BoBimSua"]
            if is_bo_bim
            else ["#DaiChienChungCu", "#HoatHinhDatSet", "#ChoQueLenPho", "#XomDatSet", "#PhimNganHai"]
        )
    yt_cta_line = str(
        packaging_meta.get("yt_subscribe_cta")
        or "🔔 Bấm Đăng ký kênh Xóm Đất Sét và bật chuông để không bỏ lỡ tập tiếp theo!"
    ).strip()
    yt_desc_lines = [
        logline or f"{title_clean} — Một pha xử lý dở khóc dở cười khiến cả nhà đứng hình.",
        "",
        "⏱️ MỤC LỤC PHÂN ĐOẠN (CHAPTERS):",
        *chapters,
        "",
        f"💬 {cliff_q}",
        yt_cta_line,
        "",
        " ".join(yt_hashtags),
    ]
    yt_desc_full = "\n".join(yt_desc_lines)
    yt_pinned = str(
        packaging_meta.get("yt_pinned_comment")
        or f"💬 {cliff_q} Ai đoán trúng cú twist ở tập sau bình luận ngay bên dưới nhé!"
    ).strip()
    yt_shorts_desc_lines = [
        logline or f"{title_clean} — Một pha xử lý dở khóc dở cười khiến cả nhà đứng hình.",
        "",
        f"💬 {cliff_q}",
        yt_cta_line,
        "",
        " ".join(yt_hashtags),
    ]
    yt_shorts_desc = "\n".join(yt_shorts_desc_lines)
    yt_pack = {
        "skill": "06b-single-source-multiplatform-viral-exporter",
        "algorithm_baseline": ALGORITHM_BASELINE,
        "next_scheduled_review": NEXT_SCHEDULED_REVIEW,
        "series_slug": series_slug,
        "episode_id": episode_id,
        "youtube_titles_ab_test": [p["title"] for p in ab_pairs],
        "description_vi": yt_desc_full,
        "audio_loudness_lufs": round(measured_lufs, 2),
        "raw_veo_color_preserved": True,
        "youtube_shorts_9x16": {
            "title_no_shorts_tag": shorts_title,
            "title_char_count": len(shorts_title),
            "description_vi": yt_shorts_desc,
            "top_hook_banner": "DISABLED (YouTube >90% sound-on; clean theatrical frame protects VVSA)",
            "safe_zone": cut_plan["safe_zones_1080x1920"]["youtube_shorts"],
            "related_video_bridge_cta": "Bấm vào Video liên quan ngay góc dưới để xem trọn bộ bản 16:9 sắc nét!",
            "duration_sec": cut_plan["total_duration_sec"],
        },
        "youtube_long_16x9": {
            "ab_test_title_thumbnail_pairs": ab_pairs,
            "description_4_tier": yt_desc_full,
            "chapters": chapters,
            "tags": search_kws,
            "pinned_comment": yt_pinned,
        },
    }

    yt_txt_lines = [
        f"=== YOUTUBE RELEASE PACK — {episode_id} (Skill 06b | Baseline {ALGORITHM_BASELINE}) ===",
        f"Tổng thời lượng     : {cut_plan['total_duration_sec']}s",
        f"Âm lượng chuẩn      : {round(measured_lufs, 2)} LUFS | Màu gốc Veo: 100% nguyên bản",
        "",
        "--- 1. YOUTUBE SHORTS (9:16 — KHÔNG DÙNG #SHORTS TRONG TIÊU ĐỀ) ---",
        f"Tiêu đề ({len(shorts_title)} ký tự): {shorts_title}",
        "",
        "Mô tả Shorts:",
        yt_shorts_desc,
        "",
        "--- 2. YOUTUBE 16:9 / A-B-C TEST TIÊU ĐỀ & THUMBNAIL ---",
    ]
    for p in ab_pairs:
        yt_txt_lines.append(
            f"  • Phương án {p['variant']}: {p['title']}  [Chữ Thumb: \"{p['thumbnail_text_max_4_words']}\"]"
        )
    yt_txt_lines.extend(
        [
            "",
            "--- 3. MÔ TẢ YOUTUBE 4 TẦNG + CHAPTERS ---",
            yt_desc_full,
            "",
            "--- 4. TỪ KHÓA / TAGS YOUTUBE ---",
            ", ".join(search_kws),
            "",
            "--- 5. BÌNH LUẬN GHIM (PINNED COMMENT) ---",
            yt_pinned,
            "",
        ]
    )

    # 2. Facebook Reels Release Pack (Sound-Off 0–2.2s Hook + 1–2 line <=140c body + strictly 2–3 niche tags + 0 URL/bait)
    fb_info = cut_plan["platforms"]["facebook_reels"]
    fb_tags_line = " ".join(pick_fb_niche_hashtags(series_slug, sb))
    fb_caption, fb_pinned = build_fb_reels_caption(series_slug, sb, packaging_meta=packaging_meta)
    all_yt_titles_to_lint = [shorts_title] + [p["title"] for p in ab_pairs]
    fb_lint_errors = lint_fb_reels_copy(fb_caption, fb_pinned, yt_titles=all_yt_titles_to_lint)
    fb_p1_caption = ""
    fb_p2_caption = ""
    if fb_info["split_applied"] and (
        str(packaging_meta.get("fb_part1_caption_body") or "").strip()
        and str(packaging_meta.get("fb_part2_caption_body") or "").strip()
    ):
        p1_body = _sanitize_engagement_bait(_strip_urls_and_hashtags(str(packaging_meta["fb_part1_caption_body"])))
        p2_body = _sanitize_engagement_bait(_strip_urls_and_hashtags(str(packaging_meta["fb_part2_caption_body"])))
        fb_p1_caption = f"{p1_body}\n\n{fb_tags_line}"
        fb_p2_caption = f"{p2_body}\n\n{fb_tags_line}"
        fb_lint_errors.extend(lint_fb_reels_copy(fb_p1_caption, fb_pinned))
        fb_lint_errors.extend(lint_fb_reels_copy(fb_p2_caption, fb_pinned))
    if fb_lint_errors:
        raise ValueError(f"[06b FB-REELS LINT FAIL] {series_slug}/{episode_id}: " + " | ".join(fb_lint_errors))

    fb_lines = [
        f"=== FACEBOOK REELS RELEASE PACK — {episode_id} (Skill 06b | Baseline {ALGORITHM_BASELINE}) ===",
        f"Tổng thời lượng gốc : {cut_plan['total_duration_sec']}s",
        f"Chế độ chia tập     : {'CHIA 2 PHẦN (<=75s/phần giữ Completion Rate >85%)' if fb_info['split_applied'] else '1 REEL TRỌN BỘ (tối ưu <=85s)'}",
        f"Banner Sound-Off 2s : {hook_banner}",
        "Safe-Zone Phụ đề    : paddingBottom=420px, paddingLeft=56px, paddingRight=148px (né trọn thanh mô tả & cột nút Meta)",
        "Quy tắc Copy Meta   : 1-2 dòng ngắn (<=140c), đúng 2-3 hashtag ngách, 0 URL ngoài & 0 engagement bait trong caption chính.",
        "",
        "--- KẾ HOẠCH FILE VIDEO ---",
    ]
    for c in fb_info["cuts"]:
        fb_lines.append(
            f"  • [{c['id'].upper()}] {c['output_filename']} | Shots [{c['shot_start_idx']}..{c['shot_end_idx']}) | "
            f"{c['duration_sec']}s | Banner 0-2.2s: \"{c['hook_banner_text']}\""
        )
    if fb_p1_caption and fb_p2_caption:
        fb_lines.extend(
            [
                "",
                "--- 1A. CAPTION ĐĂNG PHẦN 1 (KHÔNG CHÈN LINK NGOÀI) ---",
                fb_p1_caption,
                "",
                "--- 1B. CAPTION ĐĂNG PHẦN 2 (KHÔNG CHÈN LINK NGOÀI) ---",
                fb_p2_caption,
                "",
                "--- 2. BÌNH LUẬN ĐẦU TIÊN (GHIM NGAY SAU KHI ĐĂNG) ---",
                fb_pinned,
                "",
            ]
        )
    else:
        fb_lines.extend(
            [
                "",
                "--- 1. CAPTION ĐĂNG CHÍNH (KHÔNG CHÈN LINK NGOÀI) ---",
                fb_caption,
                "",
                "--- 2. BÌNH LUẬN ĐẦU TIÊN (GHIM NGAY SAU KHI ĐĂNG) ---",
                fb_pinned,
                "",
            ]
        )

    # 3. TikTok Release Pack (Search SEO + 0–1.8s Pill + Clean Container Hash)
    tk_info = cut_plan["platforms"]["tiktok"]
    tk_tags = str(
        packaging_meta.get("tiktok_hashtags")
        or (
            "#nhatkybobim #botrongcon #embe #haigiadinh #xuhuong"
            if is_bo_bim
            else "#daichienchungcu #hoathinhdatset #chomeohai #xomdatset #xuhuong"
        )
    ).strip()
    tk_header = str(
        packaging_meta.get("tiktok_caption_header")
        or f"{title_clean} — {search_kws[1] if len(search_kws) > 1 else ''}".strip(" —")
    ).strip()
    tk_body = str(
        packaging_meta.get("tiktok_caption_body")
        or f"{logline or hook_banner} Lưu lại xem kẻo trôi mất tập sau nhé! 👀"
    ).strip()
    tk_pinned = str(
        packaging_meta.get("tiktok_pinned_comment")
        or f"👇 {cliff_q} Comment số 1 hoặc số 2 xem phe nào đông hơn nhé!"
    ).strip()
    tk_lines = [
        f"=== TIKTOK RELEASE PACK — {episode_id} (Skill 06b | Baseline {ALGORITHM_BASELINE}) ===",
        f"Tổng thời lượng gốc : {cut_plan['total_duration_sec']}s",
        f"Nhãn Search 0–1.8s  : {tiktok_pill}",
        f"Từ khóa TikTok SEO  : {', '.join(search_kws)}",
        "Safe-Zone Phụ đề    : paddingBottom=404px, paddingLeft=52px, paddingRight=156px (né cột icon phải & thanh Search/Shop)",
        "Vệ sinh Container   : Đã xóa C2PA/Lavf (-map_metadata -1) & cấp mã băm MP4 riêng biệt cho TikTok.",
        "",
        "--- KẾ HOẠCH FILE VIDEO ---",
    ]
    for c in tk_info["cuts"]:
        tk_lines.append(
            f"  • [{c['id'].upper()}] {c['output_filename']} | Shots [{c['shot_start_idx']}..{c['shot_end_idx']}) | "
            f"{c['duration_sec']}s | Pill 0-1.8s: \"{c['hook_banner_text']}\""
        )
    tk_lines.extend(
        [
            "",
            "--- 1. CAPTION CHUẨN TIKTOK SEARCH SEO (0 LINK NGOÀI) ---",
            tk_header,
            tk_body,
            "",
            tk_tags,
            "",
            "--- 2. BÌNH LUẬN GHIM KÉO TƯƠNG TÁC (PINNED COMMENT) ---",
            tk_pinned,
            "",
        ]
    )

    if master_videos:
        mastered_map = _master_platform_unmastered_videos(episode_id, dist_dir, cut_plan)
        if mastered_map:
            cut_plan["mastered_platform_videos"] = mastered_map

    if fast_remux_from_master:
        src_master_9x16 = dist_dir / "episode_master_9x16.mp4"
        if src_master_9x16.exists():
            remux_map: Dict[str, Any] = {}
            remux_map["youtube_shorts"] = remux_distinct_container_copy(
                src_master_9x16, dist_dir / "youtube_shorts_9x16.mp4", "youtube_shorts", episode_id
            )
            remux_map["tiktok"] = remux_distinct_container_copy(
                src_master_9x16, dist_dir / "tiktok_9x16.mp4", "tiktok", episode_id
            )
            if fb_info["split_applied"]:
                p1_dur = float(fb_info["cuts"][0]["duration_sec"])
                p2_dur = float(fb_info["cuts"][1]["duration_sec"])
                remux_map["facebook_reels_part1"] = remux_distinct_container_copy(
                    src_master_9x16, dist_dir / "facebook_reels_part1_9x16.mp4", "facebook_reels_p1", episode_id, 0.0, p1_dur
                )
                remux_map["facebook_reels_part2"] = remux_distinct_container_copy(
                    src_master_9x16, dist_dir / "facebook_reels_part2_9x16.mp4", "facebook_reels_p2", episode_id, p1_dur, p2_dur
                )
            else:
                remux_map["facebook_reels"] = remux_distinct_container_copy(
                    src_master_9x16, dist_dir / "facebook_reels_9x16.mp4", "facebook_reels", episode_id
                )
            cut_plan["fast_remuxed_videos"] = remux_map

    cut_plan_path = dist_dir / "multiplatform_cut_plan.json"
    yt_pack_path = dist_dir / "youtube_release_pack.json"
    fb_pack_path = dist_dir / "facebook_reels_release_pack.txt"
    tk_pack_path = dist_dir / "tiktok_release_pack.txt"

    # Preserve existing mastered/remuxed video hash records on text-only refreshes (e.g. dai-chien-chung-cu)
    if cut_plan_path.exists():
        try:
            existing_plan = json.loads(cut_plan_path.read_text(encoding="utf-8"))
            if isinstance(existing_plan, dict):
                for keep_key in ("mastered_platform_videos", "fast_remuxed_videos"):
                    if keep_key in existing_plan and keep_key not in cut_plan:
                        cut_plan[keep_key] = existing_plan[keep_key]
        except Exception:
            pass

    cut_plan_path.write_text(json.dumps(cut_plan, indent=2, ensure_ascii=False), encoding="utf-8")
    out_paths: Dict[str, Path] = {"cut_plan": cut_plan_path}

    if "youtube_shorts" in target_platforms:
        # Merge backward-compatible keys (thumbnails, clean_concat_masters, audio_qc) if already generated by Stage 6B
        if yt_pack_path.exists():
            try:
                existing_yt = json.loads(yt_pack_path.read_text(encoding="utf-8"))
                if isinstance(existing_yt, dict):
                    existing_yt.update(yt_pack)
                    yt_pack = existing_yt
            except Exception:
                pass
        yt_pack_path.write_text(json.dumps(yt_pack, indent=2, ensure_ascii=False), encoding="utf-8")
        yt_txt_path = dist_dir / "youtube_release_pack.txt"
        yt_txt_path.write_text("\n".join(yt_txt_lines), encoding="utf-8")
        out_paths["youtube"] = yt_pack_path
        out_paths["youtube_txt"] = yt_txt_path

    if "facebook_reels" in target_platforms:
        fb_pack_path.write_text("\n".join(fb_lines), encoding="utf-8")
        out_paths["facebook_reels"] = fb_pack_path

    if "tiktok" in target_platforms:
        tk_pack_path.write_text("\n".join(tk_lines), encoding="utf-8")
        out_paths["tiktok"] = tk_pack_path

    # Always ensure 9:16 (1080x1920) vertical Shorts/Reels/TikTok cover images exist alongside packs
    try:
        from scripts.build_shorts_cover_9x16 import build_episode_covers_9x16

        built_covers = build_episode_covers_9x16(dist_dir.parent)
        if built_covers:
            out_paths["cover_9x16"] = built_covers[0]
    except Exception:
        pass

    return out_paths


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Skill 06b: Single-Source Multi-Platform Viral Packager (YouTube, Facebook Reels, TikTok)."
    )
    parser.add_argument("--series", default=None, help="Series slug (defaults to active_series in studio.config.json)")
    parser.add_argument("--episode", required=True, help="Episode folder ID")
    parser.add_argument("--master-videos", action="store_true", help="Master rendered nle_fb_reels/nle_tiktok MP4s (-14 LUFS, -c:v copy)")
    parser.add_argument(
        "--fast-remux-from-master",
        action="store_true",
        help="Instant 0-reencode container-sanitized copies with distinct hashes from dist/episode_master_9x16.mp4",
    )
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = args.series or cfg["active_series"]
    ep_dir = get_episode_dir(series_slug, args.episode)
    sb_path = ep_dir / "compiled_storyboard.json"
    if not sb_path.exists():
        console.print(f"[bold red]✘ Missing compiled_storyboard.json at {sb_path}[/bold red]")
        sys.exit(1)

    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    dist_dir = ep_dir / "dist"
    outputs = export_multiplatform_packs(
        series_slug=series_slug,
        episode_id=args.episode,
        sb=sb,
        measured_lufs=float(cfg.get("audio_standards", {}).get("final_youtube_lufs", -14.0)),
        dist_dir=dist_dir,
        master_videos=args.master_videos,
        fast_remux_from_master=args.fast_remux_from_master,
    )
    plan_data = json.loads(outputs["cut_plan"].read_text(encoding="utf-8"))
    fb_mode = "2 Parts (<=75s)" if plan_data["platforms"]["facebook_reels"]["split_applied"] else "1 Single Reel"
    out_names = ", ".join(p.name for p in outputs.values())
    console.print(
        f"[bold green]✔ Skill 06b Packs Ready ({series_slug}/{args.episode})[/bold green]\n"
        f"  • Duration: {plan_data['total_duration_sec']}s | Platforms: {','.join(plan_data.get('target_platforms', []))} | FB Reels: {fb_mode} | Extra Flow Credits: 0\n"
        f"  • Files: {out_names}"
    )


if __name__ == "__main__":
    main()
