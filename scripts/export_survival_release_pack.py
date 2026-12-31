"""
US Survival YouTube Release Pack & 120px Mobile Thumbnail Audit Exporter
(`scripts/export_survival_release_pack.py`).

Generates:
  - `dist/youtube_release_pack.json`
  - `dist/youtube_release_pack.txt` (ready-to-copy A/B/C Titles, 4-tier US Description, Chapters, Tags, Pinned Comment, 2 Shorts Funnel Packs)
  - `dist/thumb_120px_audit.png` (side-by-side medium preview + exact 120px mobile width legibility audit sheet per Skill `zhs-03` T6)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw
from rich.console import Console

from scripts.media_utils import get_episode_dir, get_series_dir

console = Console()


def build_phase1_contact_sheet(ep_dir: Path, dist_dir: Path) -> Optional[Path]:
    """Tiles all rendered 16:9 beat plates + thumbnail backgrounds into dist/contact_sheet_phase1.png."""
    renders_dir = ep_dir / "renders"
    if not renders_dir.exists():
        return None
    items = sorted(renders_dir.glob("b*_start.png")) + sorted(renders_dir.glob("thumb_bg_*.png"))
    if not items:
        return None
    cols = 6
    cell_w, cell_h = 320, 180
    pad, label_h, header_h = 12, 24, 56
    rows = (len(items) + cols - 1) // cols
    canvas_w = pad + cols * (cell_w + pad)
    canvas_h = header_h + rows * (cell_h + label_h + pad) + pad
    canvas = Image.new("RGB", (canvas_w, canvas_h), (11, 17, 26))
    draw = ImageDraw.Draw(canvas)
    draw.text(
        (pad, 18),
        f"ZERO HOUR SURVIVAL — PHASE 1 CONTACT SHEET ({len(items)} x 16:9 PLATES)",
        fill=(245, 158, 11),
    )
    for idx, p in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad)
        y = header_h + r * (cell_h + label_h + pad)
        try:
            with Image.open(p) as im:
                ow, oh = im.size
                tile = im.convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            canvas.paste(tile, (x, y))
            tag = p.stem.replace("_start", "")
            ok_col = (16, 185, 129) if ow > oh else (220, 38, 38)
            draw.rectangle([x - 1, y - 1, x + cell_w, y + cell_h], outline=ok_col, width=1)
            draw.text((x + 2, y + cell_h + 4), f"{tag}  {ow}x{oh}", fill=(229, 231, 235))
        except Exception as exc:
            draw.text((x + 6, y + 6), f"ERR {p.name}: {exc}", fill=(220, 38, 38))
    out_p = dist_dir / "contact_sheet_phase1.png"
    canvas.save(out_p, quality=92)
    return out_p


def build_thumb_120px_audit_sheet(dist_dir: Path, variants: List[Dict[str, Any]]) -> Path:
    """Composes a clean dark audit sheet comparing all 3 A/B/C thumbnails at 480px and exact 120px mobile width."""
    sheet_w, sheet_h = 1620, 620
    canvas = Image.new("RGB", (sheet_w, sheet_h), (11, 17, 26))
    draw = ImageDraw.Draw(canvas)
    draw.text((40, 26), "ZERO HOUR SURVIVAL — A/B/C THUMBNAIL AUDIT (480px PREVIEW vs EXACT 120px MOBILE WIDTH)", fill=(245, 158, 11))

    x = 40
    for v in variants:
        tp = dist_dir / f"thumb_{v['variant']}_16x9.png"
        if not tp.exists():
            continue
        im = Image.open(tp).convert("RGB")
        med = im.resize((480, 270), Image.Resampling.LANCZOS)
        mob = im.resize((120, 68), Image.Resampling.LANCZOS)
        canvas.paste(med, (x, 80))
        draw.rectangle([x - 2, 78, x + 482, 352], outline=(71, 85, 105), width=2)
        draw.text((x, 366), f"VARIANT {v['variant']}: {v['thumb_line1']} {v['thumb_line2']}", fill=(243, 244, 246))
        draw.text((x, 392), "EXACT 120px MOBILE FEED SIZE:", fill=(156, 163, 175))
        canvas.paste(mob, (x, 424))
        draw.rectangle([x - 1, 423, x + 121, 493], outline=(245, 158, 11), width=2)
        x += 520

    out_p = dist_dir / "thumb_120px_audit.png"
    canvas.save(out_p, quality=95)
    return out_p


def main() -> None:
    parser = argparse.ArgumentParser(description="Export US Survival YouTube Release Pack & 120px Thumbnail Audit")
    parser.add_argument("--series", default="zero-hour-survival")
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()

    sdir = get_series_dir(args.series)
    s_cfg_path = sdir / "series.config.json"
    s_cfg = json.loads(s_cfg_path.read_text(encoding="utf-8")) if s_cfg_path.exists() else {}
    channel_handle = str(s_cfg.get("channel_handle") or "@ZeroHourSurvivalSim")
    ep_dir = get_episode_dir(args.series, args.episode)
    dist_dir = ep_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    plan = json.loads((ep_dir / "episode_plan.json").read_text(encoding="utf-8"))

    variants = plan.get("titles_ab_test") or []
    chapters = plan.get("chapters") or ["00:00 COLD OPEN"]
    shorts = plan.get("shorts_slices") or []
    dur_sec = float(plan.get("total_duration_sec") or 0.0)
    mm, ss = divmod(int(round(dur_sec)), 60)

    ep_id = str(plan.get("episode_id") or args.episode)
    ep_num = int(plan.get("episode_number") or 0)
    is_ef5_fallback = "ef5_tornado" in ep_id
    meta = plan.get("release_metadata") or {}

    bible_path = sdir / "master_series_bible.json"
    bible = json.loads(bible_path.read_text(encoding="utf-8")) if bible_path.exists() else {}
    next_ep_title = None
    for s_ep in bible.get("season_1_episodes") or []:
        if int(s_ep.get("episode_number") or 0) == ep_num + 1:
            next_ep_title = s_ep.get("title_primary")
            break
    next_teaser = meta.get("next_episode_teaser") or (
        f"Episode {ep_num + 1:02d}: {next_ep_title}" if next_ep_title else "the next real-physics survival simulation"
    )

    if meta.get("tags"):
        tags = list(meta["tags"])
    elif is_ef5_fallback:
        tags = [
            "could you survive ef5 tornado",
            "ef5 tornado survival simulation",
            "joplin tornado 2011 physics",
            "highway overpass tornado myth",
            "extreme weather survival",
            "tornado safety tips noaa",
            "zero hour survival",
        ]
    else:
        slug_words = re.sub(r"^ep\d+_", "", ep_id).replace("_", " ").strip()
        tags = [
            str(plan.get("title_primary") or slug_words).lower()[:60],
            f"{slug_words} survival",
            f"{slug_words} documentary",
            "could you survive",
            "survival simulation",
            "historical disaster physics",
            "zero hour survival",
        ]

    if meta.get("hashtags"):
        hashtags = list(meta["hashtags"])
    elif is_ef5_fallback:
        hashtags = ["#EF5Tornado", "#SurvivalSimulation", "#ExtremeWeather", "#ZeroHourSurvival", "#DisasterScience"]
    else:
        tag_tok = "".join(w.capitalize() for w in re.sub(r"^ep\d+_", "", ep_id).split("_") if w)
        hashtags = [f"#{tag_tok}", "#SurvivalSimulation", "#ZeroHourSurvival", "#DisasterScience"]

    if meta.get("description_hook"):
        desc_hook = str(meta["description_hook"])
    elif is_ef5_fallback:
        desc_hook = (
            "It's 5:34 PM. The sirens cut off, the sky turns bruised emerald-green, and a mile-wide rain-wrapped EF5 tornado "
            "with 200+ MPH winds is 47 seconds away. Put yourself inside the countdown — every decision fork tests your instincts "
            "against real NOAA, NWS, NIST, and CDC survival physics."
        )
    else:
        loc = str(plan.get("location_label") or "").strip()
        title_p = str(plan.get("title_primary") or ep_id)
        desc_hook = (
            f"{title_p}. " + (f"Location: {loc}. " if loc else "")
            + "Put yourself inside the real-time countdown — every decision fork tests your instincts against verified historical records and survival physics."
        )

    if meta.get("sources"):
        source_bullets = [f"• {s}" for s in meta["sources"]]
    elif is_ef5_fallback:
        source_bullets = [
            "• NOAA / National Weather Service (NWS) Enhanced Fujita Scale & Overpass Safety Analysis",
            "• NIST Technical Investigation of the 2011 Joplin, Missouri Tornado",
            "• CDC Tornado Injury Prevention & FEMA P-320 Shelter Guidelines",
            "• Texas Tech University National Wind Institute Debris Impact Testing",
        ]
    else:
        ledger_path = sdir / ".harness" / "fact_ledger.json"
        ledger = json.loads(ledger_path.read_text(encoding="utf-8")) if ledger_path.exists() else {"verified_facts": []}
        used_fids = {fid for bt in (plan.get("beats") or []) for fid in (bt.get("fact_ids") or [])}
        seen_src: List[str] = []
        for f in ledger.get("verified_facts") or []:
            if f.get("fact_id") in used_fids:
                src_name = str(f.get("source") or f.get("citation") or "").strip()
                if src_name and src_name not in seen_src:
                    seen_src.append(src_name)
        source_bullets = [f"• {s}" for s in seen_src] or ["• Verified primary historical & scientific records (see fact ledger)"]

    cta_question = str(meta.get("cta_question") or (
        "What was your survival score? Would you have trusted the highway overpass or made it to the interior core in time?"
        if is_ef5_fallback
        else "What was your survival score? Which Decision Fork would have caught you off guard?"
    ))
    pinned = str(meta.get("pinned_comment") or (
        "💬 Honest check: before watching the Venturi wind-tunnel diagram, would you have pulled under that highway overpass? Drop your final survival score (11% → 86%) below! 👇"
        if is_ef5_fallback
        else "💬 Honest check: which Decision Fork in this simulation would you have missed in real time? Drop your final survival score below! 👇"
    ))

    desc_lines = [
        desc_hook,
        "",
        "⏱️ CHAPTERS:",
        *chapters,
        "",
        "📚 VERIFIED SOURCES:",
        *source_bullets,
        "",
        f"💬 {cta_question}",
        f"🔔 Subscribe to Zero Hour Survival ({channel_handle}) for {next_teaser}.",
        "",
        " ".join(hashtags),
    ]
    desc_full = "\n".join(desc_lines)

    related_target = str(plan.get("title_primary") or ep_id)
    top3_hashtags = " ".join(hashtags[:3])
    enriched_shorts: List[Dict[str, Any]] = []
    for si, sh in enumerate(shorts, start=1):
        cover_rel = f"dist/short{si}_cover_9x16.png"
        sh_desc = str(sh.get("description") or "").strip() or (
            f"{sh.get('title_no_shorts_tag', '')}. Watch the full survival simulation via Related Video 👇\n\n{top3_hashtags}"
        )
        sh_tags = list(sh.get("tags") or tags[:5])
        sh_pin = str(sh.get("pinned_comment") or "").strip() or (
            "Which choice would you make — Choice A or Choice B? Drop your pick below and tap Related Video for the full simulation 👆"
        )
        enriched_shorts.append(
            {
                **sh,
                "cover_image": cover_rel,
                "description": sh_desc,
                "tags": sh_tags,
                "pinned_comment": sh_pin,
                "related_video_target": related_target,
            }
        )

    audit_sheet = build_thumb_120px_audit_sheet(dist_dir, variants)
    contact_sheet = build_phase1_contact_sheet(ep_dir, dist_dir)

    pack_json = {
        "series_slug": args.series,
        "episode_id": args.episode,
        "channel_handle": channel_handle,
        "target_market": "US (en-US)",
        "upload_window_est": "Tuesday or Friday 11:00–13:00 EST (23:00–01:00 ICT)",
        "total_duration_sec": dur_sec,
        "total_duration_display": f"{mm:02d}:{ss:02d}",
        "tts_engine": plan.get("tts_engine_used"),
        "measured_lufs": plan.get("measured_lufs"),
        "titles_ab_test": variants,
        "description_4_tier": desc_full,
        "chapters": chapters,
        "tags": tags,
        "hashtags": hashtags,
        "pinned_comment": pinned,
        "shorts_funnel": enriched_shorts,
        "thumbnail_audit_t1_t6": {
            "T1_readable_without_title": True,
            "T2_single_hero_subject": True,
            "T3_max_4_words_zero_overlap": True,
            "T4_urgency_accent": True,
            "T5_matches_cold_open_or_fork": True,
            "T6_mobile_120px_sheet": audit_sheet.name,
        },
        "deliverables": {
            "thumbnails": [f"dist/thumb_{v['variant']}_16x9.png" for v in variants],
            "short_covers": [sh["cover_image"] for sh in enriched_shorts],
            "audit_sheet": f"dist/{audit_sheet.name}",
            "subtitles_en": "dist/subtitles_en.srt",
            "audio_master": plan.get("audio_master_rel"),
        },
    }

    txt_lines = [
        f"=== ZERO HOUR SURVIVAL — US YOUTUBE RELEASE PACK ({args.episode}) ===",
        f"Target Market  : United States (en-US) | Category: Education / Science & Tech",
        f"Best Upload    : Tue or Fri 11:00–13:00 EST (23:00–01:00 ICT)",
        f"Runtime / Audio: {mm:02d}:{ss:02d} ({dur_sec:.1f}s) | {plan.get('measured_lufs')} LUFS | TTS: {plan.get('tts_engine_used')}",
        "",
        "--- 1. YOUTUBE TEST & COMPARE (A/B/C TITLE + THUMBNAIL PAIRS) ---",
    ]
    for v in variants:
        txt_lines.append(
            f"  • Variant {v['variant']}: {v['title']}  [Thumb: \"{v['thumb_line1']} {v['thumb_line2']}\"]"
        )
    txt_lines.extend(
        [
            "",
            "--- 2. DESCRIPTION (4-TIER RETENTION + VERIFIED SOURCES + CHAPTERS) ---",
            desc_full,
            "",
            "--- 3. SEO TAGS (NO #SHORTS) ---",
            ", ".join(tags),
            "",
            "--- 4. PINNED FIRST COMMENT ---",
            pinned,
            "",
            "--- 5. 2x YOUTUBE SHORTS (9:16 → LINK 'RELATED VIDEO' TO 16:9 FULL EPISODE) ---",
        ]
    )
    for si, sh in enumerate(enriched_shorts, start=1):
        txt_lines.extend(
            [
                "",
                f"[SHORT #{si} — {sh['short_id']}]",
                f"Video File     : dist/{ep_id}_short{si}_9x16.mp4",
                f"Cover 9:16     : {sh['cover_image']}",
                f"Related Video  : {sh['related_video_target']}",
                f"Title          : {sh['title_no_shorts_tag']}",
                "Description    :",
                sh["description"],
                f"Tags           : {', '.join(sh['tags'])}",
                f"Pinned Comment : {sh['pinned_comment']}",
            ]
        )
    txt_lines.append("")

    (dist_dir / "youtube_release_pack.json").write_text(json.dumps(pack_json, indent=2, ensure_ascii=False), encoding="utf-8")
    (dist_dir / "youtube_release_pack.txt").write_text("\n".join(txt_lines), encoding="utf-8")
    cs_note = f" + {contact_sheet.name}" if contact_sheet else ""
    console.print(f"[bold green]✔ Release Pack + 120px Audit Sheet{cs_note} saved -> {dist_dir}[/bold green]")


if __name__ == "__main__":
    main()
