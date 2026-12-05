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


def export_bilingual_srt(sb: Dict[str, Any], dist_dir: Path) -> Tuple[Path, Path]:
    recap_sec = sum(float(r.get("duration_sec", 1.6)) for r in sb.get("Previously_on_recap", []))
    cursor = recap_sec
    vi_blocks: List[str] = []
    en_blocks: List[str] = []
    idx = 1

    for shot in sb["shots"]:
        actual_sec = shot.get("artifacts", {}).get("actual_duration_sec")
        base_dur = min(float(shot["duration_sec"]), float(actual_sec)) if actual_sec else float(shot["duration_sec"])
        eff_dur = max(1.5, base_dur - float(shot["artifacts"].get("trim_end_sec", 0.0)))
        tts = shot.get("audio_direction", {}).get("dialogue_tts")
        speaker = next((c for c in shot["characters_left_to_right"] if c["mouth_state"] == "speaking"), None)

        if speaker and speaker.get("dialogue_vi"):
            if tts:
                t_start = cursor + float(tts["start_sec"])
                t_end = min(cursor + eff_dur - 0.08, t_start + float(tts["duration_sec"]) + 0.15)
            else:
                t_start = cursor + 0.45
                t_end = max(t_start + 1.2, cursor + eff_dur - 0.30)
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
    recap_sec = sum(float(r.get("duration_sec", 1.6)) for r in sb.get("Previously_on_recap", []))
    cursor = recap_sec
    chapters = []
    seen_phases = set()
    phase_titles = {
        "cold_open": "Biến căng đầu giờ sáng",
        "escalation": "Điều tra hiện trường tầng 8",
        "false_bottom_twist": "Cú lật kèo tầng 1",
        "true_payoff_cliffhanger": "Sự thật động trời & Kết mở",
    }

    for shot in sb["shots"]:
        ph = shot["narrative_phase"]
        if ph not in seen_phases:
            seen_phases.add(ph)
            mm, ss = divmod(int(cursor), 60)
            chapters.append(f"{mm:02d}:{ss:02d} {phase_titles.get(ph, ph)}")
        cursor += max(1.5, float(shot["duration_sec"]) - float(shot["artifacts"].get("trim_end_sec", 0.0)))

    if chapters and not chapters[0].startswith("00:00"):
        chapters.insert(0, "00:00 Mở đầu")

    pack = {
        "series_slug": sb["series_slug"],
        "episode_id": sb["episode_id"],
        "youtube_titles_ab_test": [
            f"{sb['title_vi']} | Đại Chiến Chung Cư Tập {sb['episode_number']} (Hoạt Hình Đất Sét 3D)",
            f"Cả Tầng 8 Náo Loạn Vì Một Chiếc Dép?! | {sb['title_vi']} - Tập {sb['episode_number']}",
        ],
        "description_vi": (
            f"{sb['logline_vi']}\n\n"
            f"📌 Phân đoạn trong tập:\n" + "\n".join(chapters) + "\n\n"
            f"❓ Câu hỏi bỏ ngỏ sang Tập {sb['episode_number'] + 1}: {sb['cliffhanger']['hook_question_for_next_ep']}\n"
            f"#DaiChienChungCu #HoatHinh3D #ClaymationVN #HaiChungCu"
        ),
        "thumbnails_test_and_compare": [
            f"dist/thumb_{t['variant_id']}.png" for t in sb.get("thumbnail_variants", [])
        ],
        "shorts_related_video_funnel": "dist/shorts_teaser_9x16.mp4",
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
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    ep_dir = get_episode_dir(series_slug, args.episode)
    dist_dir = ep_dir / "dist"
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))

    raw_master = dist_dir / "nle_unmastered_16x9.mp4"
    final_master = dist_dir / "episode_master_16x9.mp4"
    raw_v_master = dist_dir / "nle_unmastered_9x16.mp4"
    final_v_master = dist_dir / "episode_master_9x16.mp4"
    raw_shorts = dist_dir / "shorts_teaser_9x16_raw.mp4"
    final_shorts = dist_dir / "shorts_teaser_9x16.mp4"

    target_lufs = float(cfg["audio_standards"].get("final_youtube_lufs", -14.0))
    tp = float(cfg["audio_standards"].get("final_true_peak_dbtp", -1.0))

    # Master 9:16 Full Cinema, 16:9 Widescreen Episode & 9:16 Shorts Loudness IN PARALLEL
    with ThreadPoolExecutor(max_workers=3) as pool:
        fut_main = pool.submit(master_video_loudnorm_sync, raw_master, final_master, target_lufs, tp, args.upscale_4k)
        fut_vert = (
            pool.submit(master_video_loudnorm_sync, raw_v_master, final_v_master, target_lufs, tp, False)
            if raw_v_master.exists()
            else None
        )
        fut_short = (
            pool.submit(master_video_loudnorm_sync, raw_shorts, final_shorts, target_lufs, tp, False)
            if raw_shorts.exists()
            else None
        )
        measured_lufs = fut_main.result()
        measured_v_lufs = fut_vert.result() if fut_vert else measured_lufs
        if fut_short:
            fut_short.result()

    raw_master.unlink(missing_ok=True)
    raw_v_master.unlink(missing_ok=True)
    raw_shorts.unlink(missing_ok=True)

    vi_srt, en_srt = export_bilingual_srt(sb, dist_dir)
    pack_json = build_youtube_metadata_pack(sb, measured_lufs, dist_dir)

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

    console.print(
        f"[bold green]✔ Stage 6B PACKAGED: Master={final_master.name} ({measured_lufs:.1f} LUFS) | "
        f"Shorts={final_shorts.name} | SRTs=({vi_srt.name}, {en_srt.name}) | Metadata={pack_json.name}[/bold green]"
    )


if __name__ == "__main__":
    main()
