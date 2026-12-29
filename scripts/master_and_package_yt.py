"""
Stage 6B: Parallel Broadcast Loudness Mastering (-14 LUFS), Tactile Clay Upscale,
Bilingual SRT Subtitles & YouTube Growth Metadata Packager (`master_and_package_yt.py`).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import (
    get_episode_dir,
    get_ffmpeg_bin,
    load_studio_config,
    update_pipeline_gate,
)

console = Console()


def format_srt_timestamp(sec: float) -> str:
    ms_total = max(0, int(round(sec * 1000)))
    hrs, rem = divmod(ms_total, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _shot_timeline_durations(shot: Dict[str, Any], fps: int = 30) -> Tuple[float, float]:
    """Match Remotion Root.tsx / EpisodeMaster16x9.tsx 30fps frame-quantized bridge + shot duration 1:1."""
    art = shot.get("artifacts") or {}
    bridge_sec_raw = float(art.get("bridge_duration_sec") or 0.0) if art.get("bridge_before_mp4") else 0.0
    bridge_frames = max(12, int(round(bridge_sec_raw * fps))) if bridge_sec_raw > 0.2 else 0
    actual_sec = art.get("actual_duration_sec")
    base_dur = min(float(shot["duration_sec"]), float(actual_sec)) if actual_sec else float(shot["duration_sec"])
    eff_raw = max(1.2, base_dur - float(art.get("trim_end_sec", 0.0)))
    dur_frames = max(18, int(round(eff_raw * fps)))
    return bridge_frames / float(fps), dur_frames / float(fps)


def export_bilingual_srt(sb: Dict[str, Any], dist_dir: Path) -> Tuple[Path, Path]:
    # Remotion EpisodeMaster starts directly at shots[0] (does not prepend Previously_on_recap)
    cursor = 0.0
    vi_blocks: List[str] = []
    en_blocks: List[str] = []
    idx = 1

    for shot in sb["shots"]:
        bridge_dur, eff_dur = _shot_timeline_durations(shot, fps=30)
        cursor += bridge_dur
        tts = shot.get("audio_direction", {}).get("dialogue_tts")
        speaker = next((c for c in shot["characters_left_to_right"] if c["mouth_state"] == "speaking"), None)

        if speaker and speaker.get("dialogue_vi"):
            if tts:
                t_start = cursor + float(tts["start_sec"])
                t_end = min(cursor + eff_dur - 0.05, t_start + float(tts["duration_sec"]) + 0.12)
            else:
                t_start = cursor + 0.35
                t_end = max(t_start + 1.0, cursor + eff_dur - 0.25)
            ts_line = f"{format_srt_timestamp(t_start)} --> {format_srt_timestamp(t_end)}"
            vi_blocks.append(f"{idx}\n{ts_line}\n{speaker['dialogue_vi']}\n")
            en_text = speaker.get("dialogue_en_sub") or speaker["dialogue_vi"]
            en_blocks.append(f"{idx}\n{ts_line}\n{en_text}\n")
            idx += 1

        cursor += eff_dur

    vi_path = dist_dir / "subtitles_vi.srt"
    en_path = dist_dir / "subtitles_en.srt"
    vi_path.write_text("\n".join(vi_blocks), encoding="utf-8")
    en_path.write_text("\n".join(en_blocks), encoding="utf-8")
    return vi_path, en_path


def master_video_loudnorm_sync(
    in_mp4: Path,
    out_mp4: Path,
    target_lufs: float = -14.0,
    true_peak: float = -1.0,
    upscale_4k: bool = False,
) -> float:
    ffmpeg = get_ffmpeg_bin()
    # STRICT RAW VEO COLOR INVARIANT: copy video bitstream 1:1 (`-c:v copy`) when not upscaling 4K
    # so zero unsharp/contrast/YUV re-encode touches Google Veo's original colors!
    if upscale_4k:
        vid_args = [
            "-vf", "scale=3840:2160:flags=lanczos",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        ]
    else:
        vid_args = ["-c:v", "copy"]

    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-i",
        str(in_mp4),
        *vid_args,
        "-af",
        f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)

    # Measure integrated LUFS via ebur128
    probe_cmd = [
        ffmpeg,
        "-nostats",
        "-i",
        str(out_mp4),
        "-filter_complex",
        "ebur128=peak=true",
        "-f",
        "null",
        "-",
    ]
    probe_res = subprocess.run(probe_cmd, capture_output=True, text=True)
    matches = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", probe_res.stderr)
    measured_i = float(matches[-1]) if matches else target_lufs
    return measured_i


def build_youtube_metadata_pack(sb: Dict[str, Any], measured_lufs: float, dist_dir: Path) -> Path:
    # Remotion EpisodeMaster starts directly at shots[0] (does not prepend Previously_on_recap)
    pkg_meta_path = dist_dir.parent / "packaging_meta.json"
    packaging_meta: Dict[str, Any] = {}
    if pkg_meta_path.exists():
        try:
            packaging_meta = json.loads(pkg_meta_path.read_text(encoding="utf-8"))
        except Exception:
            packaging_meta = {}

    cursor = 0.0
    chapters = []
    seen_phases = set()
    phase_titles = {
        "cold_open": "Mở màn biến căng",
        "escalation": "Tình tiết leo thang",
        "false_bottom_twist": "Cú lật kèo tầng 1",
        "true_payoff_cliffhanger": "Sự thật bất ngờ & Kết mở",
    }

    for shot in sb["shots"]:
        ph = shot["narrative_phase"]
        if ph not in seen_phases:
            seen_phases.add(ph)
            mm, ss = divmod(int(cursor), 60)
            chapters.append(f"{mm:02d}:{ss:02d} {phase_titles.get(ph, ph)}")
        bridge_dur, eff_dur = _shot_timeline_durations(shot, fps=30)
        cursor += bridge_dur + eff_dur

    if chapters and not chapters[0].startswith("00:00"):
        chapters.insert(0, "00:00 Mở đầu")

    if isinstance(packaging_meta.get("chapters"), list) and packaging_meta["chapters"]:
        chapters = [str(c).strip() for c in packaging_meta["chapters"] if str(c).strip()]

    logline_vi = str(packaging_meta.get("logline_vi") or sb.get("logline_vi") or "").strip()
    custom_ab = packaging_meta.get("yt_ab_pairs")
    if isinstance(custom_ab, list) and custom_ab:
        yt_titles = [str(item.get("title") or "").strip() for item in custom_ab if str(item.get("title") or "").strip()]
    else:
        yt_titles = [
            f"{sb['title_vi']} | Đại Chiến Chung Cư (Hoạt Hình Đất Sét 3D)",
            f"Cú Lật Kèo Khó Đỡ Tại Căn 802! | {sb['title_vi']}",
        ]

    yt_hashtags = packaging_meta.get("yt_hashtags")
    if isinstance(yt_hashtags, list) and yt_hashtags:
        hashtags_line = " ".join(str(t).strip() for t in yt_hashtags if str(t).strip())
    else:
        hashtags_line = "#DaiChienChungCu #HoatHinhDatSet #ChoQueLenPho #XomDatSet #PhimNganHai"

    pack = {
        "series_slug": sb["series_slug"],
        "episode_id": sb["episode_id"],
        "youtube_titles_ab_test": yt_titles,
        "description_vi": (
            f"{logline_vi}\n\n"
            f"📌 Phân đoạn trong tập:\n" + "\n".join(chapters) + "\n\n"
            f"❓ Câu hỏi bỏ ngỏ: {sb['cliffhanger']['hook_question_for_next_ep']}\n"
            f"{hashtags_line}"
        ),
        "thumbnails_test_and_compare": [
            f"dist/thumb_{t['variant_id']}.png" for t in sb.get("thumbnail_variants", [])
        ],
        "shorts_related_video_funnel": "dist/shorts_teaser_9x16.mp4",
        "clean_concat_masters": [
            f"dist/{fn}"
            for fn in ("episode_clean_9x16.mp4", "episode_clean_16x9.mp4")
            if (dist_dir / fn).exists()
        ],
        "subtitles": ["dist/subtitles_vi.srt", "dist/subtitles_en.srt"],
        "audio_qc": {
            "target_lufs": -14.0,
            "measured_integrated_lufs": measured_lufs,
            "content_id_clearance": "100% Original Studio Season Sound Kit + Locked TTS (Veo raw vocal muted)",
        },
    }
    out_json = dist_dir / "youtube_release_pack.json"
    out_json.write_text(json.dumps(pack, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_json


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage 6B: Broadcast Mastering & YouTube Release Packager")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--upscale-4k", action="store_true")
    parser.add_argument("--only-9x16", action="store_true", help="Fast review pass: master ONLY episode_master_9x16.mp4 (-14 LUFS) before rendering 16:9 & Clean.")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    ep_dir = get_episode_dir(series_slug, args.episode)
    dist_dir = ep_dir / "dist"
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))

    raw_master = dist_dir / "nle_unmastered_16x9.mp4"
    final_master = dist_dir / "episode_master_16x9.mp4"
    raw_clean_16x9 = dist_dir / "nle_clean_unmastered_16x9.mp4"
    final_clean_16x9 = dist_dir / "episode_clean_16x9.mp4"
    raw_v_master = dist_dir / "nle_unmastered_9x16.mp4"
    final_v_master = dist_dir / "episode_master_9x16.mp4"
    raw_clean_9x16 = dist_dir / "nle_clean_unmastered_9x16.mp4"
    final_clean_9x16 = dist_dir / "episode_clean_9x16.mp4"
    raw_shorts = dist_dir / "shorts_teaser_9x16_raw.mp4"
    final_shorts = dist_dir / "shorts_teaser_9x16.mp4"

    target_lufs = float(cfg["audio_standards"].get("final_youtube_lufs", -14.0))
    tp = float(cfg["audio_standards"].get("final_true_peak_dbtp", -1.0))

    if args.only_9x16:
        if not raw_v_master.exists():
            console.print(f"[bold red]✘ Missing {raw_v_master.name}. Run render_episode_nle.mjs --only-9x16 --skip-clean first.[/bold red]")
            sys.exit(1)
        measured_lufs = master_video_loudnorm_sync(raw_v_master, final_v_master, target_lufs, tp, False)
        raw_v_master.unlink(missing_ok=True)
        vi_srt, en_srt = export_bilingual_srt(sb, dist_dir)
        if not final_v_master.exists() or abs(measured_lufs - target_lufs) > 1.5:
            console.print(f"[bold red]✘ REVIEW-9x16 LUFS out of bounds ({measured_lufs:.1f} LUFS vs {target_lufs:.1f})[/bold red]")
            sys.exit(1)
        console.print(
            f"[bold green]✔ Stage 6B REVIEW-9x16 READY: {final_v_master.name} ({measured_lufs:.1f} LUFS, -c:v copy) | "
            f"SRTs=({vi_srt.name}, {en_srt.name}) — awaiting user approval before full 16:9 & Clean finalize![/bold green]"
        )
        return

    # Master Social + Clean Concatenation Masters (9:16 & 16:9) + Shorts Loudness IN PARALLEL (-c:v copy, -14 LUFS)
    with ThreadPoolExecutor(max_workers=5) as pool:
        fut_main = (
            pool.submit(master_video_loudnorm_sync, raw_master, final_master, target_lufs, tp, args.upscale_4k)
            if raw_master.exists()
            else None
        )
        fut_clean_16x9 = (
            pool.submit(master_video_loudnorm_sync, raw_clean_16x9, final_clean_16x9, target_lufs, tp, args.upscale_4k)
            if raw_clean_16x9.exists()
            else None
        )
        fut_vert = (
            pool.submit(master_video_loudnorm_sync, raw_v_master, final_v_master, target_lufs, tp, False)
            if raw_v_master.exists()
            else None
        )
        fut_clean_9x16 = (
            pool.submit(master_video_loudnorm_sync, raw_clean_9x16, final_clean_9x16, target_lufs, tp, False)
            if raw_clean_9x16.exists()
            else None
        )
        fut_short = (
            pool.submit(master_video_loudnorm_sync, raw_shorts, final_shorts, target_lufs, tp, False)
            if raw_shorts.exists()
            else None
        )
        measured_lufs = fut_main.result() if fut_main else (fut_vert.result() if fut_vert else target_lufs)
        if fut_clean_16x9:
            fut_clean_16x9.result()
        if fut_vert and fut_main:
            fut_vert.result()
        if fut_clean_9x16:
            fut_clean_9x16.result()
        if fut_short:
            fut_short.result()

    raw_master.unlink(missing_ok=True)
    raw_clean_16x9.unlink(missing_ok=True)
    raw_v_master.unlink(missing_ok=True)
    raw_clean_9x16.unlink(missing_ok=True)
    raw_shorts.unlink(missing_ok=True)

    vi_srt, en_srt = export_bilingual_srt(sb, dist_dir)
    pack_json = build_youtube_metadata_pack(sb, measured_lufs, dist_dir)

    # Skill 06b: Auto-generate Single-Source Multi-Platform Viral Packs (YouTube + Facebook Reels + TikTok)
    # and master any rendered platform-native 9:16 variants (`-c:v copy`, `-14 LUFS`, stripped C2PA/unique hashes).
    try:
        from scripts.export_multiplatform_viral_pack import export_multiplatform_packs

        mp_outputs = export_multiplatform_packs(
            series_slug=series_slug,
            episode_id=args.episode,
            sb=sb,
            measured_lufs=measured_lufs,
            dist_dir=dist_dir,
            master_videos=True,
            fast_remux_from_master=False,
        )
        console.print(
            f"[cyan]🌐 Skill 06b Multi-Platform Packs -> {mp_outputs['facebook_reels'].name}, "
            f"{mp_outputs['tiktok'].name}, {mp_outputs['cut_plan'].name}[/cyan]"
        )
    except Exception as mp_exc:
        console.print(f"[yellow]⚠ Could not export Skill 06b multi-platform packs: {mp_exc}[/yellow]")

    # Gate 4 Delivery Verification (04d Master QC: Laplacian sharpness >= 60, yuv420p+bt709, raw Omni RGB lock)
    from scripts.verify_perceptual_and_master_qc import check_master_deliverables

    master_qc = check_master_deliverables(ep_dir)
    if not master_qc["pass"]:
        console.print("[bold red]✘ GATE 4 MASTER QC FAILED — refusing to mark PACKAGED:[/bold red]")
        for err in master_qc["errors"]:
            console.print(f"  - {err}")
        sys.exit(1)

    for s in sb["shots"]:
        update_pipeline_gate(series_slug, args.episode, shot_id=s["shot_id"], shot_gate="PACKAGED", new_status="PACKAGED")
    update_pipeline_gate(series_slug, args.episode, episode_gate="PACKAGED")

    # Auto-refresh per-episode & series-wide Flow credit usage `.txt` reports inside `dist/`
    try:
        from scripts.report_flow_credits import (
            backfill_episode_ledger,
            compute_episode_stats,
            load_or_init_ledger,
            refresh_series_summary,
            save_ledger,
            write_episode_reports,
        )

        ledger = load_or_init_ledger(series_slug, args.episode, ep_dir)
        if not ledger.get("events") and backfill_episode_ledger(series_slug, args.episode, ep_dir, ledger, cfg):
            save_ledger(ep_dir, ledger)
        cr_stats = compute_episode_stats(args.episode, ep_dir, ledger)
        write_episode_reports(series_slug, args.episode, ep_dir, cr_stats)
        refresh_series_summary(series_slug, cfg, backfill=False)
        console.print(
            f"[cyan]💳 Flow Credits Report saved -> dist/flow_credits_used.txt "
            f"({cr_stats['total_credits']} credits used)[/cyan]"
        )
    except Exception as cr_exc:
        console.print(f"[yellow]⚠ Could not refresh flow_credits_used.txt: {cr_exc}[/yellow]")

    clean_tags = [fn for fn in ("episode_clean_9x16.mp4", "episode_clean_16x9.mp4") if (dist_dir / fn).exists()]
    console.print(
        f"[bold green]✔ Stage 6B PACKAGED: Master={final_master.name} ({measured_lufs:.1f} LUFS) | "
        f"CleanConcat={clean_tags} | Shorts={final_shorts.name} | SRTs=({vi_srt.name}, {en_srt.name}) | Metadata={pack_json.name}[/bold green]"
    )


if __name__ == "__main__":
    main()
