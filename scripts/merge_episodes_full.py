"""
Lossless Full-Episode & Full-Series Compilation Merger (`scripts/merge_episodes_full.py`).

Stitches clean per-episode masters (`dist/episode_clean_9x16.mp4` and/or `dist/episode_clean_16x9.mp4`)
into a single seamless Full Episode (Part A + Part B) or Full Season Compilation Movie using FFmpeg
`-f concat -c copy` (ZERO video re-encoding, 100% untouched raw Google Veo color), while merging
bilingual `.srt` subtitles with exact cumulative timestamp offsets and generating YouTube Chapters!

Usage:
  uv run python scripts/merge_episodes_full.py --episode-number 1
  uv run python scripts/merge_episodes_full.py --all-available --aspect both
  uv run python scripts/merge_episodes_full.py --episodes ep01a_...,ep01b_... --output-name ep01_full
  uv run python scripts/merge_episodes_full.py --all-available --allow-master-fallback --dry-run
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.master_and_package_yt import export_bilingual_srt, format_srt_timestamp
from scripts.media_utils import get_ffmpeg_bin, get_series_dir, load_studio_config

console = Console()

SRT_TS_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
)


def _parse_ep_order(ep_name: str) -> Optional[Tuple[int, str, bool]]:
    if not ep_name or ep_name.startswith("_archive") or "full_theatrical_feature" in ep_name.lower():
        return None
    m = re.match(r"^ep(\d+)([ab])?(?:_|$)", ep_name, re.I)
    if not m:
        return None
    return int(m.group(1)), (m.group(2) or "").lower(), bool(m.group(2))


def _probe_mp4_duration_sec(mp4_path: Path) -> float:
    """Probes exact media duration in seconds via FFmpeg container metadata (falling back to OpenCV)."""
    ffmpeg = get_ffmpeg_bin()
    proc = subprocess.run([ffmpeg, "-hide_banner", "-i", str(mp4_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d{2}):(\d{2}):(\d{2})\.(\d{2,3})", proc.stderr or "")
    if m:
        hh, mm, ss, frac = m.groups()
        frac_sec = int(frac) / (1000.0 if len(frac) == 3 else 100.0)
        return int(hh) * 3600 + int(mm) * 60 + int(ss) + frac_sec
    cap = cv2.VideoCapture(str(mp4_path))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    frames = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
    cap.release()
    return (frames / fps) if (fps > 1.0 and frames > 1.0) else 0.0


def _ts_to_sec(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def _shift_srt_blocks(srt_text: str, offset_sec: float, start_idx: int) -> Tuple[List[str], int]:
    blocks = re.split(r"\r?\n\r?\n+", srt_text.strip())
    out: List[str] = []
    cur_idx = start_idx
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        ts_idx = 1 if SRT_TS_RE.search(lines[1]) else (0 if SRT_TS_RE.search(lines[0]) else -1)
        if ts_idx < 0:
            continue
        m = SRT_TS_RE.search(lines[ts_idx])
        if not m:
            continue
        t0 = _ts_to_sec(m.group(1), m.group(2), m.group(3), m.group(4)) + offset_sec
        t1 = _ts_to_sec(m.group(5), m.group(6), m.group(7), m.group(8)) + offset_sec
        body = "\n".join(lines[ts_idx + 1 :])
        if not body:
            continue
        out.append(f"{cur_idx}\n{format_srt_timestamp(t0)} --> {format_srt_timestamp(t1)}\n{body}\n")
        cur_idx += 1
    return out, cur_idx


def _format_chapter_ts(sec: float) -> str:
    total_s = max(0, int(sec))
    hh, rem = divmod(total_s, 3600)
    mm, ss = divmod(rem, 60)
    return f"{hh:02d}:{mm:02d}:{ss:02d}" if hh > 0 else f"{mm:02d}:{ss:02d}"


CHAPTER_LINE_RE = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2})\s+(.+)$")


def _parse_chapter_line(line: str) -> Optional[Tuple[float, str]]:
    m = CHAPTER_LINE_RE.match((line or "").strip())
    if not m:
        return None
    hh = int(m.group(1) or 0)
    mm = int(m.group(2))
    ss = int(m.group(3))
    label = m.group(4).strip()
    return float(hh * 3600 + mm * 60 + ss), label


def _build_merged_youtube_release_pack(
    series_slug: str,
    output_name: str,
    episode_number: Optional[int],
    primary_entries: List[Tuple[Path, Path, float, bool]],
    chapters: List[str],
    total_dur_sec: float,
    out_dir: Path,
) -> Tuple[Dict[str, Any], str]:
    """Builds YouTube Long-Form release metadata JSON & human-readable copy-paste TXT for merged episodes."""
    pkg_meta_path = out_dir / f"{output_name}_packaging_meta.json"
    pkg: Dict[str, Any] = {}
    if pkg_meta_path.exists():
        try:
            pkg = json.loads(pkg_meta_path.read_text(encoding="utf-8"))
        except Exception:
            pkg = {}

    ep_ids = [ep_dir.name for ep_dir, _, _, _ in primary_entries]
    part_titles: List[str] = []
    part_loglines: List[str] = []
    last_cliff_q = ""
    for ep_dir, _, _, _ in primary_entries:
        sb_p = ep_dir / "compiled_storyboard.json"
        if sb_p.exists():
            try:
                sb = json.loads(sb_p.read_text(encoding="utf-8"))
                if sb.get("title_vi"):
                    part_titles.append(str(sb["title_vi"]).strip())
                if sb.get("logline_vi"):
                    part_loglines.append(str(sb["logline_vi"]).strip())
                cq = str((sb.get("cliffhanger") or {}).get("hook_question_for_next_ep") or "").strip()
                if cq:
                    last_cliff_q = cq
            except Exception:
                pass

    ep_tag = f"Tập {episode_number} Full" if episode_number is not None else "Trọn Bộ Series"
    default_ab = [
        {
            "variant": "A",
            "title": f"Đại Chiến Chung Cư {ep_tag} (1A+1B) | Hoạt Hình Đất Sét 3D",
            "thumbnail_text_max_4_words": "TOANG CẢ CĂN 802!",
            "rule_check": "PASS (auto full-episode long title)",
        },
        {
            "variant": "B",
            "title": f"Trọn Bộ {ep_tag}: Khi Chó Quê Lên Phố Đụng Thái Tử Mèo",
            "thumbnail_text_max_4_words": "MÈO PHỐ VS CHÓ QUÊ!",
            "rule_check": "PASS (complementary curiosity contrast)",
        },
    ]
    ab_pairs = pkg.get("yt_ab_pairs") if isinstance(pkg.get("yt_ab_pairs"), list) and pkg["yt_ab_pairs"] else default_ab
    final_chapters = (
        [str(c).strip() for c in pkg["chapters"] if str(c).strip()]
        if isinstance(pkg.get("chapters"), list) and pkg["chapters"]
        else chapters
    )
    intro_vi = str(pkg.get("description_intro_vi") or " ".join(part_loglines)).strip()
    cliff_q = str(pkg.get("cliffhanger_question_vi") or last_cliff_q or "Bình luận dự đoán diễn biến tập sau nhé!").strip()
    cta_line = str(
        pkg.get("yt_subscribe_cta")
        or "🔔 Đăng ký kênh Xóm Đất Sét (@XomDatSet) và bật chuông để theo dõi trọn bộ Đại Chiến Chung Cư!"
    ).strip()
    yt_hashtags = (
        [str(t).strip() for t in pkg["yt_hashtags"] if str(t).strip()]
        if isinstance(pkg.get("yt_hashtags"), list) and pkg["yt_hashtags"]
        else ["#DaiChienChungCu", "#KhiChoQueLenPho", "#HoatHinhDatSet", "#XomDatSet", "#PhimHoatHinhHai"]
    )
    tags = (
        [str(t).strip() for t in pkg["tags"] if str(t).strip()]
        if isinstance(pkg.get("tags"), list) and pkg["tags"]
        else ["đại chiến chung cư full", "khi chó quê lên phố", "hoạt hình đất sét 3d việt nam", "xóm đất sét"]
    )
    pinned_comment = str(
        pkg.get("yt_pinned_comment") or f"💬 {cliff_q} Ai đoán trúng diễn biến tập kế tiếp bình luận bên dưới nhé!"
    ).strip()
    shorts_funnel_note = str(
        pkg.get("shorts_funnel_note")
        or "Gắn Video này vào mục 'Video liên quan (Related Video)' của cả 2 YouTube Shorts Tập 1A và Tập 1B để kéo view chéo sang Long Video 16:9."
    ).strip()

    desc_lines = [
        intro_vi,
        "",
        "⏱️ MỤC LỤC PHÂN ĐOẠN (CHAPTERS):",
        *final_chapters,
        "",
        f"💬 {cliff_q}",
        cta_line,
        "",
        " ".join(yt_hashtags),
    ]
    desc_4_tier = "\n".join(desc_lines)
    dur_mm, dur_ss = divmod(int(round(total_dur_sec)), 60)

    pack_json: Dict[str, Any] = {
        "series_slug": series_slug,
        "output_name": output_name,
        "episode_number": episode_number,
        "included_episodes": ep_ids,
        "included_part_titles": part_titles,
        "total_duration_sec": round(total_dur_sec, 2),
        "total_duration_display": f"{dur_mm:02d}:{dur_ss:02d}",
        "recommended_primary_video": f"dist_full_series/{output_name}_master_9x16.mp4",
        "youtube_format": "Cách 1: YouTube Long-Form Video Dọc 9:16 (>3:00 vượt trần Shorts, có sẵn phụ đề nhảy màu BouncingCaptions trong video)",
        "midroll_note": (
            "Đủ chuẩn Mid-roll (>= 08:00)"
            if total_dur_sec >= 480.0
            else "Đạt chuẩn YouTube Long Video (pre-roll/post-roll ads, >03:00 tự xếp Long-form & bung full dọc trên điện thoại). Ghép thêm Tập 2 (1A+1B+2A+2B ≈ 9-10p) để vượt mốc 08:00 bật Mid-roll."
        ),
        "subtitle_upload_note": (
            f"Video {output_name}_master_9x16.mp4 ĐÃ có sẵn phụ đề Tiếng Việt nhảy màu trong hình (người xem không cần bật CC). "
            f"Trên YouTube Studio chỉ nên tải thêm file phụ đề Tiếng Anh ({output_name}_en.srt) cho khán giả quốc tế; "
            f"không cần gắn {output_name}_vi.srt lên CC để tránh đè 2 lớp chữ Tiếng Việt."
        ),
        "youtube_titles_ab_test": [str(p.get("title") or "").strip() for p in ab_pairs],
        "youtube_thumbnails_16x9": [
            f"dist_full_series/{output_name}_thumb_A_16x9.png",
            f"dist_full_series/{output_name}_thumb_B_16x9.png",
            f"dist_full_series/{output_name}_thumb_C_16x9.png",
        ],
        "social_cover_9x16": f"dist_full_series/{output_name}_cover_9x16.png",
        "youtube_long_16x9": {
            "ab_test_title_thumbnail_pairs": ab_pairs,
            "description_4_tier": desc_4_tier,
            "chapters": final_chapters,
            "tags": tags,
            "hashtags": yt_hashtags,
            "pinned_comment": pinned_comment,
            "shorts_related_video_funnel_note": shorts_funnel_note,
        },
        "subtitles": [f"dist_full_series/{output_name}_en.srt", f"dist_full_series/{output_name}_vi.srt"],
        "chapters_file": f"dist_full_series/{output_name}_chapters.txt",
    }

    txt_lines = [
        f"=== YOUTUBE LONG-FORM RELEASE PACK (CÁCH 1 — DỌC 9:16 >3 PHÚT CÓ SẴN PHỤ ĐỀ) — {output_name} ({series_slug}) ===",
        f"File Video chính    : dist_full_series/{output_name}_master_9x16.mp4 (1080x1920, có sẵn chữ nhảy BouncingCaptions như 1A & 1B)",
        f"Thumbnail 16:9 YT   : {output_name}_thumb_A_16x9.png | _thumb_B_16x9.png | _thumb_C_16x9.png (bắt buộc up ảnh 16:9 trên YouTube Studio cho video Long >3p)",
        f"Phụ đề CC khuyên up : Chỉ up {output_name}_en.srt (Tiếng Anh quốc tế); không cần up _vi.srt để khỏi đè 2 lớp chữ Việt",
        f"Gồm các phần        : {' + '.join(ep_ids)}",
        f"Tổng thời lượng     : {round(total_dur_sec, 2)}s ({dur_mm:02d}:{dur_ss:02d}) — YouTube tự xếp Video Dài Long-Form (>03:00)",
        f"Ghi chú Mid-roll    : {pack_json['midroll_note']}",
        f"Phễu kéo view       : {shorts_funnel_note}",
        "",
        "--- 1. TIÊU ĐỀ A/B/C TEST (YOUTUBE LONG-FORM) ---",
    ]
    for p in ab_pairs:
        txt_lines.append(
            f"  • Phương án {p.get('variant', '?')}: {p.get('title', '')}  [Chữ Thumb: \"{p.get('thumbnail_text_max_4_words', '')}\"]"
        )
    txt_lines.extend(
        [
            "",
            "--- 2. MÔ TẢ YOUTUBE 4 TẦNG + CHAPTERS CỘNG DỒN ---",
            desc_4_tier,
            "",
            "--- 3. TỪ KHÓA / TAGS YOUTUBE ---",
            ", ".join(tags),
            "",
            "--- 4. BÌNH LUẬN GHIM (PINNED COMMENT) ---",
            pinned_comment,
            "",
        ]
    )
    return pack_json, "\n".join(txt_lines)


def _resolve_episode_video(ep_dir: Path, aspect: str, allow_fallback: bool) -> Tuple[Optional[Path], bool]:
    """Returns `(path, used_fallback)` preferring `episode_clean_<aspect>.mp4`."""
    dist_dir = ep_dir / "dist"
    clean_p = dist_dir / f"episode_clean_{aspect}.mp4"
    if clean_p.exists() and clean_p.stat().st_size > 100_000:
        return clean_p, False
    if allow_fallback:
        master_p = dist_dir / f"episode_master_{aspect}.mp4"
        if master_p.exists() and master_p.stat().st_size > 100_000:
            return master_p, True
    return None, False


def _discover_target_episodes(
    sdir: Path,
    explicit_eps: Optional[str],
    episode_number: Optional[int],
    all_available: bool,
) -> List[Path]:
    ep_root = sdir / "episodes"
    if explicit_eps:
        result: List[Path] = []
        for raw_id in [x.strip() for x in explicit_eps.split(",") if x.strip()]:
            p = ep_root / raw_id
            if not p.is_dir():
                raise FileNotFoundError(f"Episode folder not found: {p}")
            result.append(p)
        return result

    all_dirs = []
    for p in ep_root.iterdir():
        if not p.is_dir():
            continue
        parsed = _parse_ep_order(p.name)
        if parsed is not None:
            all_dirs.append((parsed, p))

    has_split = any(parsed[2] for parsed, _ in all_dirs)
    canonical = [(parsed, p) for parsed, p in all_dirs if (parsed[2] if has_split else not parsed[2])]
    canonical.sort(key=lambda item: (item[0][0], item[0][1]))

    if episode_number is not None:
        return [p for parsed, p in canonical if parsed[0] == episode_number]
    if all_available:
        return [p for _, p in canonical]
    raise ValueError("Provide --episodes, --episode-number <N>, or --all-available")


def _concat_mp4s_lossless(mp4_files: List[Path], out_mp4: Path) -> None:
    ffmpeg = get_ffmpeg_bin()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
        list_path = Path(tf.name)
        for f in mp4_files:
            escaped = f.resolve().as_posix().replace("'", "'\\''")
            tf.write(f"file '{escaped}'\n")
    try:
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-v",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_path),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(out_mp4),
            ],
            check=True,
            capture_output=True,
        )
    finally:
        list_path.unlink(missing_ok=True)


def merge_episodes(
    series_slug: str,
    explicit_eps: Optional[str] = None,
    episode_number: Optional[int] = None,
    all_available: bool = False,
    aspect: str = "both",
    output_name: Optional[str] = None,
    allow_master_fallback: bool = False,
    dry_run: bool = False,
    metadata_only: bool = False,
) -> Dict[str, Any]:
    sdir = get_series_dir(series_slug)
    candidates = _discover_target_episodes(sdir, explicit_eps, episode_number, all_available)
    aspects = ["9x16", "16x9"] if aspect == "both" else [aspect]

    if not output_name:
        if episode_number is not None:
            output_name = f"full_ep{episode_number:02d}"
        elif all_available:
            output_name = "full_series_compilation"
        else:
            output_name = f"merged_{len(candidates)}eps"

    out_dir = sdir / "dist_full_series"
    summary: Dict[str, Any] = {"output_dir": str(out_dir), "aspects": {}}

    # Choose primary episode sequence from first aspect that has rendered files
    primary_entries: List[Tuple[Path, Path, float, bool]] = []
    for asp in aspects:
        entries: List[Tuple[Path, Path, float, bool]] = []
        skipped: List[str] = []
        for ep_dir in candidates:
            mp4_p, used_fb = _resolve_episode_video(ep_dir, asp, allow_master_fallback)
            if mp4_p is None:
                skipped.append(ep_dir.name)
                continue
            dur = _probe_mp4_duration_sec(mp4_p)
            entries.append((ep_dir, mp4_p, dur, used_fb))

        total_dur = sum(x[2] for x in entries)
        fallback_eps = [x[0].name for x in entries if x[3]]
        out_mp4 = out_dir / f"{output_name}_clean_{asp}.mp4"
        summary["aspects"][asp] = {
            "included_episodes": [x[0].name for x in entries],
            "skipped_missing": skipped,
            "fallback_to_social_master": fallback_eps,
            "total_duration_sec": round(total_dur, 2),
            "output_mp4": str(out_mp4),
        }
        if len(entries) > len(primary_entries):
            primary_entries = entries

        if entries and not dry_run and not metadata_only:
            _concat_mp4s_lossless([x[1] for x in entries], out_mp4)

        # Cách 1 (Primary Full-Episode Delivery): also losslessly concatenate burned-caption social masters (`episode_master_<asp>.mp4`)
        master_files: List[Path] = []
        for ep_dir, _, _, _ in entries:
            mp = ep_dir / "dist" / f"episode_master_{asp}.mp4"
            if mp.exists() and mp.stat().st_size > 100_000:
                master_files.append(mp)
        if len(master_files) == len(entries) and master_files:
            out_master_mp4 = out_dir / f"{output_name}_master_{asp}.mp4"
            summary["aspects"][asp]["master_output_mp4"] = str(out_master_mp4)
            if not dry_run and not metadata_only:
                _concat_mp4s_lossless(master_files, out_master_mp4)

    # Build merged bilingual SRTs + cumulative YouTube Chapter timestamps from exact probed MP4 durations
    chapters: List[str] = []
    vi_blocks_all: List[str] = []
    en_blocks_all: List[str] = []
    vi_idx, en_idx = 1, 1
    offset_sec = 0.0

    for ep_dir, mp4_p, dur, _ in primary_entries:
        sb_path = ep_dir / "compiled_storyboard.json"
        title_vi = ep_dir.name
        if sb_path.exists():
            try:
                sb = json.loads(sb_path.read_text(encoding="utf-8"))
                title_vi = sb.get("title_vi") or ep_dir.name
            except Exception:
                sb = None
        else:
            sb = None

        parsed = _parse_ep_order(ep_dir.name)
        ep_label = f"Phần {parsed[0]}{parsed[1].upper()}" if parsed else ep_dir.name

        # Prefer detailed scene chapters from per-episode packaging_meta.json shifted by exact offset_sec
        sub_chapters: List[str] = []
        ep_pkg_p = ep_dir / "packaging_meta.json"
        if ep_pkg_p.exists():
            try:
                ep_pkg = json.loads(ep_pkg_p.read_text(encoding="utf-8"))
                raw_ch = ep_pkg.get("chapters")
                if isinstance(raw_ch, list) and raw_ch:
                    for ch_idx, ch_line in enumerate(raw_ch):
                        parsed_ch = _parse_chapter_line(str(ch_line))
                        if not parsed_ch:
                            continue
                        rel_s, lbl = parsed_ch
                        if ch_idx == 0 and not lbl.lower().startswith("phần "):
                            lbl = f"{ep_label} — {lbl}"
                        sub_chapters.append(f"{_format_chapter_ts(offset_sec + rel_s)} {lbl}")
            except Exception:
                sub_chapters = []

        if sub_chapters:
            chapters.extend(sub_chapters)
        else:
            chapters.append(f"{_format_chapter_ts(offset_sec)} {ep_label} — {title_vi}")

        vi_srt_p = ep_dir / "dist" / "subtitles_vi.srt"
        en_srt_p = ep_dir / "dist" / "subtitles_en.srt"
        if (not vi_srt_p.exists() or not en_srt_p.exists()) and sb is not None:
            with tempfile.TemporaryDirectory() as td:
                tmp_vi, tmp_en = export_bilingual_srt(sb, Path(td))
                vi_txt = tmp_vi.read_text(encoding="utf-8")
                en_txt = tmp_en.read_text(encoding="utf-8")
        else:
            vi_txt = vi_srt_p.read_text(encoding="utf-8") if vi_srt_p.exists() else ""
            en_txt = en_srt_p.read_text(encoding="utf-8") if en_srt_p.exists() else ""

        if vi_txt:
            shifted_vi, vi_idx = _shift_srt_blocks(vi_txt, offset_sec, vi_idx)
            vi_blocks_all.extend(shifted_vi)
        if en_txt:
            shifted_en, en_idx = _shift_srt_blocks(en_txt, offset_sec, en_idx)
            en_blocks_all.extend(shifted_en)
        offset_sec += dur

    summary["chapters"] = chapters
    summary["total_duration_sec"] = round(offset_sec, 2)
    summary["merged_vi_srt_blocks"] = len(vi_blocks_all)
    summary["merged_en_srt_blocks"] = len(en_blocks_all)

    if primary_entries and not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{output_name}_vi.srt").write_text("\n".join(vi_blocks_all), encoding="utf-8")
        (out_dir / f"{output_name}_en.srt").write_text("\n".join(en_blocks_all), encoding="utf-8")
        (out_dir / f"{output_name}_chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")
        yt_pack_json, yt_pack_txt = _build_merged_youtube_release_pack(
            series_slug=series_slug,
            output_name=output_name,
            episode_number=episode_number,
            primary_entries=primary_entries,
            chapters=chapters,
            total_dur_sec=offset_sec,
            out_dir=out_dir,
        )
        yt_json_p = out_dir / f"{output_name}_youtube_release_pack.json"
        yt_txt_p = out_dir / f"{output_name}_youtube_release_pack.txt"
        yt_json_p.write_text(json.dumps(yt_pack_json, indent=2, ensure_ascii=False), encoding="utf-8")
        yt_txt_p.write_text(yt_pack_txt, encoding="utf-8")
        summary["youtube_release_pack_json"] = str(yt_json_p)
        summary["youtube_release_pack_txt"] = str(yt_txt_p)

        # Export ready-to-upload 16:9 YouTube Long-Form thumbnails & 9:16 social cover into dist_full_series/
        part_a_dir = primary_entries[0][0]
        part_b_dir = primary_entries[-1][0]
        thumb_sources = [
            (f"{output_name}_thumb_A_16x9.png", [part_b_dir / "dist" / "thumb_A_closeup_shock.png", part_a_dir / "dist" / "thumb_A_closeup_shock.png"]),
            (f"{output_name}_thumb_B_16x9.png", [part_a_dir / "dist" / "thumb_B_versus_split.png", part_b_dir / "dist" / "thumb_B_versus_split.png"]),
            (f"{output_name}_thumb_C_16x9.png", [part_b_dir / "dist" / "thumb_C_cctv_evidence.png", part_a_dir / "dist" / "thumb_C_cctv_evidence.png"]),
            (f"{output_name}_cover_9x16.png", [part_b_dir / "dist" / "cover_9x16.png", part_a_dir / "dist" / "cover_9x16.png"]),
        ]
        exported_thumbs: List[str] = []
        for dst_name, cands in thumb_sources:
            src_p = next((p for p in cands if p.exists() and p.stat().st_size > 10_000), None)
            if src_p is not None:
                dst_p = out_dir / dst_name
                shutil.copy2(src_p, dst_p)
                exported_thumbs.append(str(dst_p))
        summary["exported_thumbnails"] = exported_thumbs

        # Export Facebook & TikTok Full-Episode (>3m) ready-to-paste copy pack for Cách 1 (`full_epXX_master_9x16.mp4`)
        ep_tag = f"Tập {episode_number} Full" if episode_number is not None else "Trọn Bộ Series"
        dur_mm_f, dur_ss_f = divmod(int(round(offset_sec)), 60)
        fb_tt_txt = "\n".join(
            [
                f"=== FACEBOOK VIDEO & TIKTOK FULL EPISODE (>3 PHÚT) PACK — {output_name} ({series_slug}) ===",
                f"File Video up       : dist_full_series/{output_name}_master_9x16.mp4 (1080x1920, {dur_mm_f:02d}:{dur_ss_f:02d}, có sẵn chữ nhảy BouncingCaptions)",
                f"Ảnh bìa 9:16        : dist_full_series/{output_name}_cover_9x16.png",
                "",
                "--- 1. CAPTION FACEBOOK (VIDEO DÀI / WATCH — NGẮN GỌN KHÔNG SPOIL) ---",
                f"😂 Trọn bộ {ep_tag} (1A + 1B) không cắt ghép: Chó quê lên chung cư đụng thái tử mèo phố — xem tới phút cuối nổ quỹ đen 15 củ!",
                "",
                "#DaiChienChungCu #HoatHinhDatSet #XomDatSet",
                "",
                "--- 2. BÌNH LUẬN GHIM FACEBOOK ---",
                yt_pack_json["youtube_long_16x9"]["pinned_comment"],
                "",
                "--- 3. CAPTION TIKTOK FULL EPISODE (CHUẨN TIKTOK SEARCH SEO) ---",
                f"Hoạt hình đất sét 3D Đại Chiến Chung Cư {ep_tag} (1A+1B): Khi chó quê Cậu Vàng lên phố đụng thái tử mèo Mướp Cam và pha đập bình nổ 15 củ quỹ đen của Bố Còi!",
                "Lưu lại xem dần trọn bộ 10 tập trên kênh Xóm Đất Sét nhé — bạn về phe Cậu Vàng hay Mướp Cam? 😂👇",
                "",
                "#DaiChienChungCu #HoatHinhDatSet #ChoQueLenPho #XomDatSet #PhimNganHai",
                "",
            ]
        )
        fb_tt_p = out_dir / f"{output_name}_facebook_tiktok_full_pack.txt"
        fb_tt_p.write_text(fb_tt_txt, encoding="utf-8")
        summary["facebook_tiktok_full_pack_txt"] = str(fb_tt_p)

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Lossless Full-Episode & Full-Series Compilation Merger (-c copy)")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episodes", default=None, help="Comma-separated episode IDs to concatenate in order")
    parser.add_argument("--episode-number", type=int, default=None, help="Merge Part A + Part B for episode N")
    parser.add_argument("--all-available", action="store_true", help="Merge all available canonical episodes in order")
    parser.add_argument("--aspect", choices=["9x16", "16x9", "both"], default="both")
    parser.add_argument("--output-name", default=None)
    parser.add_argument(
        "--allow-master-fallback",
        action="store_true",
        help="Fall back to episode_master_*.mp4 for older episodes that lack episode_clean_*.mp4",
    )
    parser.add_argument("--dry-run", action="store_true", help="Inspect merge plan, durations, chapters & SRT blocks only")
    parser.add_argument(
        "--metadata-only",
        action="store_true",
        help="Generate merged YouTube release pack, cumulative chapters & bilingual SRTs without writing concatenated MP4s",
    )
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    res = merge_episodes(
        series_slug=series_slug,
        explicit_eps=args.episodes,
        episode_number=args.episode_number,
        all_available=args.all_available,
        aspect=args.aspect,
        output_name=args.output_name,
        allow_master_fallback=args.allow_master_fallback,
        dry_run=args.dry_run,
        metadata_only=args.metadata_only,
    )

    tag = "[DRY-RUN] " if args.dry_run else ("[METADATA-ONLY] " if args.metadata_only else "")
    console.print(f"[bold cyan]🎬 {tag}Full-Series Lossless Merger ({series_slug}) -> {res['output_dir']}[/bold cyan]")
    for asp, info in res["aspects"].items():
        console.print(
            f"  • [{asp}] Included={len(info['included_episodes'])} ({info['total_duration_sec']}s) "
            f"{info['included_episodes']} | Fallback={info['fallback_to_social_master']} | Missing={len(info['skipped_missing'])}"
        )
    console.print(
        f"  • Chapters ({len(res['chapters'])}): {res['chapters']}\n"
        f"  • Merged SRT blocks: VI={res['merged_vi_srt_blocks']} | EN={res['merged_en_srt_blocks']}"
    )
    if res.get("youtube_release_pack_txt"):
        console.print(f"  • YouTube Release Pack: {res['youtube_release_pack_txt']}")


if __name__ == "__main__":
    main()
