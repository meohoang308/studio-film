"""
Stage 6C: Vertical 9:16 (1080x1920) Shorts / Facebook Reels / TikTok Cover Generator
(`scripts/build_shorts_cover_9x16.py`).

Generates high-CTR 9:16 vertical covers (`dist/cover_9x16.png`, `dist/cover_B_9x16.png`,
`dist/cover_C_9x16.png`) directly from 100% untouched raw 2K episode keyframes with:
  - Grid-safe 3:4 (TikTok) & 4:5 (Facebook Reels) center typography (`y = 285..600`)
    so profile grids never crop a single letter while keeping character faces 100% unobstructed.
  - Bold Vietnamese-capable Windows fonts (`arialbd.ttf` / `segoeuib.ttf` / `tahomabd.ttf`)
    with thick dark outline + drop shadow + localized top readability scrim only (`y = 0..640`).
  - Automatic metadata registration inside `dist/youtube_release_pack.json` and
    `dist/multiplatform_cut_plan.json`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.media_utils import get_episode_dir, load_studio_config


CURATED_COVERS_9X16: Dict[str, List[Dict[str, Any]]] = {
    "ep01a_khach_que_bam_chuong_802": [
        {
            "filename": "cover_9x16.png",
            "shot_id": "ep01_sc04_sh26b",
            "badge": "TẬP 1A • ĐẠI CHIẾN CHUNG CƯ",
            "line1": "CHÓ QUÊ LÊN PHỐ",
            "line2": "ĐỤNG THÁI TỬ MÈO!",
            "accent": (255, 214, 0),
        },
        {
            "filename": "cover_B_9x16.png",
            "shot_id": "ep01_sc02_sh09",
            "badge": "TẬP 1A • ĐẠI CHIẾN CHUNG CƯ",
            "line1": "KHÁCH QUÊ BẤM CHUÔNG",
            "line2": "CẢ NHÀ 802 NÁO LOẠN!",
            "accent": (255, 82, 130),
        },
        {
            "filename": "cover_C_9x16.png",
            "shot_id": "ep01_sc03_sh14",
            "badge": "TẬP 1A • ĐẠI CHIẾN CHUNG CƯ",
            "line1": "MÈO PHỐ KHEN ĐỂU",
            "line2": "CHÓ QUÊ PHẢN ĐAM!",
            "accent": (0, 229, 255),
        },
    ],
    "ep01b_muu_hen_no_quy_den_15cu": [
        {
            "filename": "cover_9x16.png",
            "shot_id": "ep02_sc05_sh24",
            "badge": "TẬP 1B • ĐẠI CHIẾN CHUNG CƯ",
            "line1": "MƯU HÈN ĐẬP BÌNH",
            "line2": "NỔ QUỸ ĐEN 15 CỦ!",
            "accent": (255, 214, 0),
        },
        {
            "filename": "cover_B_9x16.png",
            "shot_id": "ep02_sc04_sh20b",
            "badge": "TẬP 1B • ĐẠI CHIẾN CHUNG CƯ",
            "line1": "GÀI BẪY ĐUỔI CHÓ QUÊ",
            "line2": "AI NGỜ LỘ QUỸ ĐEN!",
            "accent": (255, 82, 130),
        },
        {
            "filename": "cover_C_9x16.png",
            "shot_id": "ep02_sc05_sh23",
            "badge": "TẬP 1B • ĐẠI CHIẾN CHUNG CƯ",
            "line1": "BÌNH VỠ NỬA ĐÊM",
            "line2": "AI CỨU BỐ CÒI?!",
            "accent": (0, 229, 255),
        },
    ],
}


def load_vn_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\tahomabd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\tahoma.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size=size)
    return ImageFont.load_default()


def _infer_ep_badge(ep_id: str, sb: Dict[str, Any]) -> str:
    m = re.match(r"^ep0*(\d+)([ab])?(?:_|$)", ep_id, re.I)
    ep_code = f"{m.group(1)}{(m.group(2) or '').upper()}" if m else str(sb.get("episode_number", "1"))
    series_name = "NHẬT KÝ BỐ BỈM" if "bo-bim" in str(sb.get("series_slug", "")) else "ĐẠI CHIẾN CHUNG CƯ"
    return f"TẬP {ep_code} • {series_name}"


def _split_two_lines(headline: str) -> Tuple[str, str]:
    clean = re.sub(r"\s+", " ", (headline or "").strip()).upper()
    if "!" in clean and not clean.endswith("!"):
        p1, p2 = clean.split("!", 1)
        return f"{p1.strip()}!", p2.strip()
    words = clean.split()
    if len(words) <= 3:
        return clean, ""
    mid = (len(words) + 1) // 2
    return " ".join(words[:mid]), " ".join(words[mid:])


def _fit_center_crop_9x16(src_path: Path, target_w: int = 1080, target_h: int = 1920) -> Image.Image:
    with Image.open(src_path) as raw:
        im = raw.convert("RGB")
    w, h = im.size
    scale = max(target_w / float(w), target_h / float(h))
    nw, nh = int(round(w * scale)), int(round(h * scale))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = max(0, (nw - target_w) // 2)
    y0 = max(0, (nh - target_h) // 2)
    return resized.crop((x0, y0, x0 + target_w, y0 + target_h))


def render_cover_9x16(
    src_png: Path,
    out_png: Path,
    badge_text: str,
    line1: str,
    line2: str,
    accent_rgb: Tuple[int, int, int] = (255, 214, 0),
    handle_tag: str = "@XomDatSet",
) -> Path:
    """Renders a 1080x1920 9:16 cover keeping 100% raw keyframe colors on characters."""
    W, H = 1080, 1920
    base = _fit_center_crop_9x16(src_png, W, H).convert("RGBA")

    # 1. Localized subtle top scrim strictly behind the upper title area (y = 0..660 -> fades cleanly to 0!)
    # Keeps mid/lower characters and props 100% untouched raw keyframe color.
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(0, 680):
        if y < 220:
            a = int(105 + (y / 220.0) * 65)
        elif y < 500:
            a = 170
        else:
            a = int(170 * max(0.0, 1.0 - (y - 500) / 180.0))
        sd.line([(0, y), (W, y)], fill=(10, 14, 22, a))
    base.alpha_composite(scrim)

    # 2. Shadow layer for crisp floating badge & headline inside 3:4 & 4:5 profile grid safe zone (y = 285..610)
    shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(shadow_layer)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Episode pill badge centered at y = 288 (safe inside 4:5 [285..1635] & 3:4 [240..1680])
    badge_size = 38
    f_badge = load_vn_font(badge_size, bold=True)
    while badge_size >= 28:
        f_badge = load_vn_font(badge_size, bold=True)
        bb = draw.textbbox((0, 0), badge_text, font=f_badge)
        if (bb[2] - bb[0]) <= 840:
            break
        badge_size -= 2
    bb = draw.textbbox((0, 0), badge_text, font=f_badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 36, 16
    rx0 = (W - (bw + pad_x * 2)) // 2
    ry0 = 288
    rx1 = rx0 + bw + pad_x * 2
    ry1 = ry0 + bh + pad_y * 2

    sh_draw.rounded_rectangle([(rx0 + 4, ry0 + 8), (rx1 + 4, ry1 + 8)], radius=22, fill=(0, 0, 0, 185))
    draw.rounded_rectangle(
        [(rx0, ry0), (rx1, ry1)],
        radius=22,
        fill=(*accent_rgb, 250),
        outline=(16, 18, 26, 255),
        width=4,
    )
    badge_fg = (18, 20, 26, 255) if (accent_rgb[0] * 0.299 + accent_rgb[1] * 0.587 + accent_rgb[2] * 0.114) > 145 else (255, 255, 255, 255)
    draw.text((rx0 + pad_x - bb[0], ry0 + pad_y - bb[1]), badge_text, fill=badge_fg, font=f_badge)

    # 3. Bold 2-line Vietnamese Hook Title (y = ry1 + 26 .. ~585)
    lines = [(line1.strip(), (255, 255, 255))]
    if line2.strip():
        lines.append((line2.strip(), (255, 214, 0)))

    hl_size = 78
    f_hl = load_vn_font(hl_size, bold=True)
    while hl_size >= 44:
        f_hl = load_vn_font(hl_size, bold=True)
        max_w = max(draw.textbbox((0, 0), t, font=f_hl, stroke_width=8)[2] - draw.textbbox((0, 0), t, font=f_hl, stroke_width=8)[0] for t, _ in lines)
        if max_w <= 936:
            break
        hl_size -= 2

    cur_y = ry1 + 26
    for txt, col in lines:
        tb = draw.textbbox((0, 0), txt, font=f_hl, stroke_width=8)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        tx = (W - tw) // 2 - tb[0]
        ty = cur_y - tb[1]
        sh_draw.text((tx + 5, ty + 10), txt, fill=(0, 0, 0, 210), font=f_hl, stroke_width=8, stroke_fill=(0, 0, 0, 210))
        draw.text((tx, ty), txt, fill=(*col, 255), font=f_hl, stroke_width=8, stroke_fill=(14, 18, 26, 255))
        cur_y += th + 20

    # Subtle channel pill at top-right safe area (matches EpisodeMaster9x16 @XomDatSet badge)
    if handle_tag:
        f_tag = load_vn_font(26, bold=True)
        tb_t = draw.textbbox((0, 0), handle_tag, font=f_tag)
        tw_t, th_t = tb_t[2] - tb_t[0], tb_t[3] - tb_t[1]
        tx0 = W - tw_t - 72
        ty0 = 104
        draw.rounded_rectangle([(tx0 - 18, ty0 - 8), (tx0 + tw_t + 18, ty0 + th_t + 12)], radius=16, fill=(14, 18, 26, 145))
        draw.text((tx0 - tb_t[0], ty0 - tb_t[1]), handle_tag, fill=(245, 240, 230, 235), font=f_tag)

    shadow_blur = shadow_layer.filter(ImageFilter.GaussianBlur(radius=10))
    base.alpha_composite(shadow_blur)
    base.alpha_composite(overlay)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(out_png, format="PNG", optimize=True)
    return out_png


def build_episode_covers_9x16(ep_dir: Path) -> List[Path]:
    """Builds `dist/cover_9x16.png` (+ B/C variants) for any episode using curated or storyboard-driven specs."""
    sb_path = ep_dir / "compiled_storyboard.json"
    if not sb_path.exists():
        return []
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    ep_id = sb.get("episode_id") or ep_dir.name
    renders_dir = ep_dir / "renders"
    dist_dir = ep_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)

    handle_tag = "@NhatKyBoBim" if "bo-bim" in str(sb.get("series_slug", "")) else "@XomDatSet"
    specs = CURATED_COVERS_9X16.get(ep_id)

    if not specs:
        shots = sb.get("shots") or []
        badge = _infer_ep_badge(ep_id, sb)
        tvs = sb.get("thumbnail_variants") or []
        hook_ids = sb.get("shorts_hook_shot_ids") or []
        cand_sids = list(dict.fromkeys([
            *(hook_ids[-1:] if hook_ids else []),
            *(hook_ids[:2] if hook_ids else []),
            *([shots[-1]["shot_id"]] if shots else []),
            *([shots[len(shots) // 2]["shot_id"]] if shots else []),
            *([shots[0]["shot_id"]] if shots else []),
        ]))
        accents = [(255, 214, 0), (255, 82, 130), (0, 229, 255)]
        fnames = ["cover_9x16.png", "cover_B_9x16.png", "cover_C_9x16.png"]
        specs = []
        for idx, fname in enumerate(fnames):
            hl = (tvs[idx].get("headline_vi") if idx < len(tvs) else sb.get("title_vi", "")) or sb.get("title_vi", "")
            l1, l2 = _split_two_lines(hl)
            sid = cand_sids[idx] if idx < len(cand_sids) else (cand_sids[0] if cand_sids else "")
            specs.append({
                "filename": fname,
                "shot_id": sid,
                "badge": badge,
                "line1": l1,
                "line2": l2,
                "accent": accents[idx % len(accents)],
            })

    generated: List[Path] = []
    available_pngs = sorted(renders_dir.glob("*_start.png")) if renders_dir.exists() else []
    for sp in specs:
        src = renders_dir / f"{sp['shot_id']}_start.png"
        if not src.exists():
            if not available_pngs:
                continue
            src = available_pngs[-1]
        out_p = dist_dir / sp["filename"]
        render_cover_9x16(
            src_png=src,
            out_png=out_p,
            badge_text=sp["badge"],
            line1=sp["line1"],
            line2=sp["line2"],
            accent_rgb=tuple(sp["accent"]),
            handle_tag=handle_tag,
        )
        generated.append(out_p)
        print(f"✔ Built 9:16 Cover ({out_p.stat().st_size // 1024} KB): {out_p}  [src={src.name}]")

    if generated:
        rel_covers = [f"dist/{p.name}" for p in generated]
        for meta_name in ("youtube_release_pack.json", "multiplatform_cut_plan.json"):
            mp = dist_dir / meta_name
            if mp.exists():
                try:
                    data = json.loads(mp.read_text(encoding="utf-8"))
                    data["shorts_covers_9x16"] = rel_covers
                    data["primary_cover_9x16"] = rel_covers[0]
                    mp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass

    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 9:16 (1080x1920) Shorts / Reels / TikTok Cover Images")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    ep_dir = get_episode_dir(cfg["active_series"], args.episode)
    built = build_episode_covers_9x16(ep_dir)
    if not built:
        print(f"✘ No *_start.png keyframes found in {ep_dir / 'renders'}")
        sys.exit(1)


if __name__ == "__main__":
    main()
