"""
Reusable Candid Reels Episode Packager (`scripts/package_candid_episode.py`).

Produces ready-to-upload Facebook Reels & YouTube Shorts assets for any episode of
`series/nhat-ky-bo-bim` (or any `candid_live_action_smartphone` series):
  - `<PREFIX>_CLEAN_MASTER_9x16_1080p.mp4` + `dist/episode_clean_9x16.mp4`
    (`-c:v copy` 100% untouched raw Google Veo/Omni colors + `-14 LUFS` mastered audio)
  - `<PREFIX>_CO_PHU_DE_9x16_1080p.mp4`
    (crisp Vietnamese opening hook + spoken subtitles + payoff caption via RGBA PNG overlays,
     `bt709` color preservation, ZERO `eq`/`curves`/`unsharp` filters, `-c:a copy` `-14 LUFS` audio)
  - `<ep_short>_subtitles_vi.srt`
  - `THUMBNAIL_<PREFIX>_9x16_1080x1920.png` (54pt phone-safe horizontal margin)
  - `dist/video_qc_strip_<ep_short>.png` (4-shot frame strip + bottom-right 200x200 corner zooms)
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.media_utils import get_episode_dir, get_ffmpeg_bin, get_series_dir


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/tahomabd.ttf" if bold else "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def probe_video_info(ffmpeg: str, mp4: Path) -> Dict[str, Any]:
    p = subprocess.run([ffmpeg, "-i", str(mp4)], capture_output=True, text=True)
    err = p.stderr
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err)
    dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)) if m_dur else 5.0
    m_res = re.search(r"(\d{3,4})x(\d{3,4})", err)
    w, h = (int(m_res.group(1)), int(m_res.group(2))) if m_res else (0, 0)
    return {"duration": dur, "width": w, "height": h, "has_audio": "Audio:" in err}


def format_srt_ts(sec: float) -> str:
    ms_total = max(0, int(round(sec * 1000)))
    hrs, rem = divmod(ms_total, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def build_caption_png(
    out_path: Path,
    lines: List[Tuple[str, Tuple[int, int, int]]],
    y_center: int,
    font_size: int = 48,
) -> None:
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    # Auto-shrink font size slightly if any line exceeds 900px safe inner width
    eff_size = font_size
    while eff_size >= 30:
        f = load_font(eff_size, bold=True)
        bboxes = [draw.textbbox((0, 0), txt, font=f) for txt, _ in lines]
        widths = [b[2] - b[0] for b in bboxes]
        if max(widths) <= 900:
            break
        eff_size -= 2

    heights = [b[3] - b[1] for b in bboxes]
    line_gap = 14
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    max_w = max(widths)

    pad_x, pad_y = 36, 22
    box_w = min(980, max_w + pad_x * 2)
    box_h = total_h + pad_y * 2
    x0 = (1080 - box_w) // 2
    y0 = y_center - box_h // 2
    x1, y1 = x0 + box_w, y0 + box_h

    sh = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([(x0 + 3, y0 + 6), (x1 + 3, y1 + 6)], radius=28, fill=(0, 0, 0, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    im.alpha_composite(sh)

    pill = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle(
        [(x0, y0), (x1, y1)],
        radius=28,
        fill=(18, 22, 30, 212),
        outline=(250, 204, 21, 210),
        width=3,
    )
    im.alpha_composite(pill)

    draw = ImageDraw.Draw(im)
    cy = y0 + pad_y
    for (txt, col), b, tw, th in zip(lines, bboxes, widths, heights):
        tx = (1080 - tw) // 2 - b[0]
        ty = cy - b[1]
        draw.text((tx, ty), txt, fill=(*col, 255), font=f, stroke_width=2, stroke_fill=(10, 12, 16, 230))
        cy += th + line_gap

    im.save(out_path, format="PNG")


def build_thumbnail(src_png: Path, out_path: Path, ep_badge: str, line1: str, line2: str) -> None:
    im = Image.open(src_png).convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS).convert("RGBA")

    grad = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(1180, 1660):
        alpha = int(168 * (1.0 - abs(y - 1420) / 240.0))
        gd.line([(0, y), (1080, y)], fill=(12, 16, 24, max(0, alpha)))
    im.alpha_composite(grad)

    f_top = load_font(42, bold=True)
    draw = ImageDraw.Draw(im)

    tb = draw.textbbox((0, 0), ep_badge, font=f_top)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    px0, py0 = (1080 - tw - 60) // 2, 340
    draw.rounded_rectangle([(px0, py0), (px0 + tw + 60, py0 + th + 34)], radius=24, fill=(250, 204, 21, 242))
    draw.text((px0 + 30 - tb[0], py0 + 16 - tb[1]), ep_badge, fill=(28, 22, 16, 255), font=f_top)

    # Auto-fit headline cleanly inside 940px phone-safe width (starting at 54pt)
    hl_size = 54
    while hl_size >= 38:
        f_big = load_font(hl_size, bold=True)
        w1 = draw.textbbox((0, 0), line1, font=f_big)[2]
        w2 = draw.textbbox((0, 0), line2, font=f_big)[2]
        if max(w1, w2) <= 940:
            break
        hl_size -= 2

    cy = 1320
    for txt, col in [(line1, (255, 255, 255)), (line2, (250, 204, 21))]:
        b = draw.textbbox((0, 0), txt, font=f_big)
        w_t, h_t = b[2] - b[0], b[3] - b[1]
        draw.text(
            ((1080 - w_t) // 2 - b[0], cy - b[1]),
            txt,
            fill=(*col, 255),
            font=f_big,
            stroke_width=5,
            stroke_fill=(14, 18, 26, 255),
        )
        cy += h_t + 26

    im.convert("RGB").save(out_path, format="PNG", optimize=True)
    print(f"OK thumbnail ({hl_size}pt): {out_path.name} ({out_path.stat().st_size // 1024} KB)")


def build_video_qc_strip(ffmpeg: str, mp4s: List[Path], dist_dir: Path, out_path: Path) -> None:
    tmp_dir = dist_dir / "_qc_frames"
    tmp_dir.mkdir(exist_ok=True)
    tiles = []
    for idx, mp4 in enumerate(mp4s):
        frame_png = tmp_dir / f"f_{idx}.png"
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-ss", "2.0", "-i", str(mp4), "-frames:v", "1", str(frame_png)],
            check=True,
        )
        im = Image.open(frame_png).convert("RGB")
        br = im.crop((im.width - 200, im.height - 200, im.width, im.height)).resize((240, 240), Image.Resampling.NEAREST)
        main = im.resize((420, 746), Image.Resampling.LANCZOS)
        tile = Image.new("RGB", (440, 1050), (20, 24, 32))
        tile.paste(main, (10, 48))
        tile.paste(br, (100, 802))
        d = ImageDraw.Draw(tile)
        d.text((12, 12), f"SH0{idx + 1}: {mp4.stem} (1080p)", fill=(250, 204, 21), font=load_font(19, bold=True))
        d.rectangle([(100, 802), (340, 1042)], outline=(74, 222, 128), width=3)
        d.text((104, 806), "Corner 200x200", fill=(74, 222, 128), font=load_font(16, bold=True))
        tiles.append(tile)

    strip = Image.new("RGB", (440 * len(tiles), 1050), (14, 18, 24))
    for i, t in enumerate(tiles):
        strip.paste(t, (i * 440, 0))
    strip.save(out_path, format="PNG")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"OK QC strip: {out_path.name}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Package Candid Reels Episode (Clean + Captioned 1080p, SRT, Thumbnail, QC Strip)")
    ap.add_argument("--series", required=True)
    ap.add_argument("--episode", required=True)
    ap.add_argument("--out-package", default=None, help="Subfolder inside series/<slug>/ (e.g. post_package_ep02)")
    ap.add_argument("--ep-badge", default="NHẬT KÝ BỐ BỈM")
    ap.add_argument("--hook-line1", required=True)
    ap.add_argument("--hook-line2", required=True)
    ap.add_argument("--payoff-caption", default="")
    ap.add_argument("--thumb-line1", required=True)
    ap.add_argument("--thumb-line2", required=True)
    ap.add_argument("--thumb-shot", default=None, help="Shot ID for thumbnail keyframe")
    args = ap.parse_args()

    sdir = get_series_dir(args.series)
    ep_dir = get_episode_dir(args.series, args.episode)
    renders_dir = ep_dir / "renders"
    dist_dir = ep_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    m_ep = re.match(r"^(ep\d+[a-z]?)", args.episode, flags=re.I)
    ep_short = (m_ep.group(1) if m_ep else "ep").lower()
    ep_prefix = ep_short.upper()
    post_dir = sdir / (args.out_package or f"post_package_{ep_short}")
    post_dir.mkdir(parents=True, exist_ok=True)

    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    ffmpeg = get_ffmpeg_bin()

    mp4s: List[Path] = []
    infos: List[Dict[str, Any]] = []
    shot_lines: List[Tuple[str, str]] = []

    for sh in sb["shots"]:
        sid = sh["shot_id"]
        mp4 = renders_dir / f"{sid}_raw.mp4"
        if not mp4.exists():
            raise FileNotFoundError(f"Missing Phase 2 video: {mp4}")
        info = probe_video_info(ffmpeg, mp4)
        sp = next((c for c in sh.get("characters_left_to_right", []) if c.get("mouth_state") == "speaking"), None)
        line_vi = str(sp.get("dialogue_vi") or "").strip() if sp else ""
        print(f"  • {mp4.name}: {info['width']}x{info['height']} | {info['duration']:.2f}s | audio={info['has_audio']} | line='{line_vi}'")
        mp4s.append(mp4)
        infos.append(info)
        shot_lines.append((sid, line_vi))

    # 1. Lossless video bitstream concat (`-c:v copy` — 100% untouched raw Google Veo/Omni colors!)
    concat_txt = dist_dir / "_concat_list.txt"
    concat_txt.write_text("\n".join(f"file '{m.resolve().as_posix()}'" for m in mp4s) + "\n", encoding="utf-8")
    tmp_concat = dist_dir / "_tmp_concat_raw.mp4"
    r_cat = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(tmp_concat),
        ],
        capture_output=True,
        text=True,
    )
    if r_cat.returncode != 0:
        raise RuntimeError(f"FFmpeg concat failed: {r_cat.stderr}")

    # 2. Broadcast -14 LUFS loudness mastering STRICTLY with `-c:v copy` (Guardrail #3!)
    clean_name = f"{ep_prefix}_CLEAN_MASTER_9x16_1080p.mp4"
    clean_master = dist_dir / clean_name
    r_norm = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(tmp_concat),
            "-c:v", "copy",
            "-af", "loudnorm=I=-14.0:TP=-1.0:LRA=11",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            str(clean_master),
        ],
        capture_output=True,
        text=True,
    )
    if r_norm.returncode != 0:
        raise RuntimeError(f"Loudnorm mastering failed: {r_norm.stderr}")
    tmp_concat.unlink(missing_ok=True)
    concat_txt.unlink(missing_ok=True)
    shutil.copy2(clean_master, dist_dir / "episode_clean_9x16.mp4")
    shutil.copy2(clean_master, post_dir / clean_name)
    print(f"✔ Built clean 1080p master (-c:v copy, -14 LUFS): {clean_name} ({clean_master.stat().st_size // 1024} KB)")

    # 3. Export exact Vietnamese SRT + build transparent RGBA caption overlays
    cursor = 0.0
    srt_blocks: List[str] = []
    cap_overlays: List[Tuple[Path, float, float]] = []
    sub_idx = 1
    tmp_caps = dist_dir / "_tmp_caps"
    tmp_caps.mkdir(exist_ok=True)

    hook_png = tmp_caps / "cap_hook.png"
    build_caption_png(
        hook_png,
        [(args.hook_line1, (250, 204, 21)), (args.hook_line2, (255, 255, 255))],
        y_center=290,
        font_size=40,
    )
    cap_overlays.append((hook_png, 0.0, 3.6))

    for (sid, line_vi), info in zip(shot_lines, infos):
        dur = info["duration"]
        if line_vi:
            t0 = cursor + 0.30
            t1 = max(t0 + 1.2, cursor + dur - 0.30)
            srt_blocks.append(f"{sub_idx}\n{format_srt_ts(t0)} --> {format_srt_ts(t1)}\n{line_vi}\n")
            c_png = tmp_caps / f"cap_{sid}.png"
            build_caption_png(c_png, [(line_vi, (255, 255, 255))], y_center=1440, font_size=48)
            cap_overlays.append((c_png, t0, t1))
            sub_idx += 1
        cursor += dur

    if args.payoff_caption:
        payoff_png = tmp_caps / "cap_payoff.png"
        build_caption_png(payoff_png, [(args.payoff_caption, (250, 204, 21))], y_center=1440, font_size=44)
        cap_overlays.append((payoff_png, max(0.0, cursor - 2.6), cursor - 0.1))

    srt_name = f"{ep_short}_subtitles_vi.srt"
    srt_path = dist_dir / srt_name
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
    shutil.copy2(srt_path, post_dir / srt_name)
    print(f"✔ Exported Vietnamese SRT: {srt_name}")

    # 4. Captioned social 1080p master preserving raw bt709 colors (ZERO color/unsharp filters!) + `-c:a copy`
    cap_name = f"{ep_prefix}_CO_PHU_DE_9x16_1080p.mp4"
    cap_master = dist_dir / cap_name
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(clean_master)]
    for p, _, _ in cap_overlays:
        cmd.extend(["-i", str(p)])
    filter_parts = []
    prev_lbl = "[0:v]"
    for idx, (_, t0, t1) in enumerate(cap_overlays, start=1):
        out_lbl = f"[v{idx}]"
        filter_parts.append(f"{prev_lbl}[{idx}:v]overlay=0:0:enable='between(t,{t0:.2f},{t1:.2f})'{out_lbl}")
        prev_lbl = out_lbl
    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", prev_lbl, "-map", "0:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(cap_master),
    ])
    r_cap = subprocess.run(cmd, capture_output=True, text=True)
    if r_cap.returncode != 0:
        raise RuntimeError(f"Captioned master failed: {r_cap.stderr}")
    shutil.rmtree(tmp_caps, ignore_errors=True)
    shutil.copy2(cap_master, post_dir / cap_name)
    print(f"✔ Built captioned social 1080p master: {cap_name} ({cap_master.stat().st_size // 1024} KB)")

    # 5. Build 9:16 Thumbnail & Video QC strip
    thumb_sid = args.thumb_shot or sb["shots"][-1]["shot_id"]
    thumb_src = renders_dir / f"{thumb_sid}_start.png"
    if not thumb_src.exists():
        thumb_src = renders_dir / f"{sb['shots'][0]['shot_id']}_start.png"
    thumb_name = f"THUMBNAIL_{ep_prefix}_9x16_1080x1920.png"
    thumb_out = dist_dir / thumb_name
    build_thumbnail(thumb_src, thumb_out, args.ep_badge, args.thumb_line1, args.thumb_line2)
    shutil.copy2(thumb_out, post_dir / thumb_name)

    qc_strip_out = dist_dir / f"video_qc_strip_{ep_short}.png"
    build_video_qc_strip(ffmpeg, mp4s, dist_dir, qc_strip_out)

    summary = {
        "series_slug": args.series,
        "episode_id": args.episode,
        "total_duration_sec": round(cursor, 2),
        "resolution": "1080x1920",
        "loudness_target": "-14 LUFS",
        "files": {
            "clean_master": str(post_dir / clean_name),
            "captioned_master": str(post_dir / cap_name),
            "subtitles_srt": str(post_dir / srt_name),
            "thumbnail": str(post_dir / thumb_name),
            "qc_strip": str(qc_strip_out),
        },
    }
    (post_dir / f"_{ep_short}_package_manifest.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"✔ Packaged {args.episode} -> {post_dir}")


if __name__ == "__main__":
    main()
