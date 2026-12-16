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
        if not primary_entries and entries:
            primary_entries = entries

        if entries and not dry_run:
            _concat_mp4s_lossless([x[1] for x in entries], out_mp4)

    # Build merged bilingual SRTs + YouTube Chapter timestamps from exact probed MP4 durations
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
        ep_label = f"Tập {parsed[0]}{parsed[1].upper()}" if parsed else ep_dir.name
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
    summary["merged_vi_srt_blocks"] = len(vi_blocks_all)
    summary["merged_en_srt_blocks"] = len(en_blocks_all)

    if primary_entries and not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{output_name}_vi.srt").write_text("\n".join(vi_blocks_all), encoding="utf-8")
        (out_dir / f"{output_name}_en.srt").write_text("\n".join(en_blocks_all), encoding="utf-8")
        (out_dir / f"{output_name}_chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")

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
    )

    tag = "[DRY-RUN] " if args.dry_run else ""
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


if __name__ == "__main__":
    main()
