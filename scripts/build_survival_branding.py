"""
Zero Hour Survival — YouTube Channel Branding Asset Generator (`scripts/build_survival_branding.py`).

Generates:
  1. `series/zero-hour-survival/assets/branding/avatar_800x800.png` (800x800, < 4 MB, circular safe zone)
  2. `series/zero-hour-survival/assets/branding/banner_2560x1440.png` (2560x1440, < 6 MB, strictly inside
     YouTube's 1546x423 all-devices safe rectangle x=507..2053, y=508..931)
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

WORKSPACE = Path(__file__).resolve().parent.parent
RENDERS_DIR = WORKSPACE / "series" / "zero-hour-survival" / "episodes" / "ep01_ef5_tornado" / "renders"
OUT_DIR = WORKSPACE / "series" / "zero-hour-survival" / "assets" / "branding"


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for p in candidates:
        fp = Path(p)
        if fp.exists():
            return ImageFont.truetype(str(fp), size=size)
    return ImageFont.load_default()


BOLD_FONTS = [
    r"C:\Windows\Fonts\ariblk.ttf",
    r"C:\Windows\Fonts\seguibl.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
]
MONO_BOLD_FONTS = [
    r"C:\Windows\Fonts\consolab.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
]


def _text_center(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font: ImageFont.FreeTypeFont, fill: tuple) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]), text, font=font, fill=fill)


def build_avatar() -> Path:
    size = 800
    canvas = Image.new("RGBA", (size, size), (11, 17, 26, 255))

    # Soft storm vortex glow from thumb_bg_A.png (shifted so tornado sits behind center)
    bg_a = RENDERS_DIR / "thumb_bg_A.png"
    if bg_a.exists():
        im = Image.open(bg_a).convert("RGB")
        # Crop square focusing on the right tornado core
        w, h = im.size
        crop_side = h
        x0 = max(0, min(w - crop_side, int(w * 0.38)))
        sq = im.crop((x0, 0, x0 + crop_side, crop_side)).resize((size, size), Image.Resampling.LANCZOS)
        sq = ImageEnhance.Brightness(sq).enhance(0.55)
        sq = ImageEnhance.Contrast(sq).enhance(1.22)
        sq = sq.filter(ImageFilter.GaussianBlur(radius=1.5))
        canvas = Image.alpha_composite(canvas, sq.convert("RGBA"))

    # Deep radial vignette for ultra-sharp circular profile readability
    vig = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    cx, cy = size // 2, size // 2
    for r in range(size // 2, 0, -4):
        frac = r / (size / 2)
        if frac > 0.72:
            alpha = int(min(220, (frac - 0.72) / 0.28 * 210))
        else:
            alpha = 95
        vd.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(8, 12, 20, alpha))
    canvas = Image.alpha_composite(canvas, vig)

    draw = ImageDraw.Draw(canvas, "RGBA")

    # Outer tactical radar rings + crimson warning arc
    draw.ellipse((46, 46, size - 46, size - 46), outline=(245, 158, 11, 210), width=10)
    draw.ellipse((78, 78, size - 78, size - 78), outline=(56, 189, 248, 95), width=3)
    draw.arc((46, 46, size - 46, size - 46), start=210, end=330, fill=(220, 38, 38, 255), width=14)
    draw.arc((46, 46, size - 46, size - 46), start=30, end=95, fill=(220, 38, 38, 255), width=14)

    # Radar crosshair ticks
    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        r_in = 310 if deg % 90 == 0 else 326
        r_out = 352
        x1, y1 = cx + math.cos(rad) * r_in, cy + math.sin(rad) * r_in
        x2, y2 = cx + math.cos(rad) * r_out, cy + math.sin(rad) * r_out
        draw.line((x1, y1, x2, y2), fill=(245, 158, 11, 220), width=5 if deg % 90 == 0 else 2)

    # Crisp dark circular core behind monogram so it pops at 32x32px
    draw.ellipse((145, 145, size - 145, size - 145), fill=(9, 14, 22, 225), outline=(220, 38, 38, 175), width=5)

    # Monogram "ZH" (massive contrast: white + amber split)
    zh_font = _load_font(BOLD_FONTS, 265)
    sub_font = _load_font(MONO_BOLD_FONTS, 44)
    # Shadow
    _text_center(draw, cx + 6, cy - 28 + 8, "ZH", zh_font, (0, 0, 0, 220))
    # Draw "Z" white and "H" amber
    zb = draw.textbbox((0, 0), "Z", font=zh_font)
    hb = draw.textbbox((0, 0), "H", font=zh_font)
    gap = 12
    total_w = (zb[2] - zb[0]) + gap + (hb[2] - hb[0])
    start_x = cx - total_w / 2
    z_y = cy - 30 - (zb[3] - zb[1]) / 2 - zb[1]
    h_y = cy - 30 - (hb[3] - hb[1]) / 2 - hb[1]
    draw.text((start_x - zb[0], z_y), "Z", font=zh_font, fill=(248, 250, 252, 255))
    draw.text((start_x + (zb[2] - zb[0]) + gap - hb[0], h_y), "H", font=zh_font, fill=(245, 158, 11, 255))

    # Red pill label below monogram
    pw, ph = 330, 62
    py = cy + 124
    draw.rounded_rectangle((cx - pw // 2, py, cx + pw // 2, py + ph), radius=12, fill=(220, 38, 38, 255))
    _text_center(draw, cx, py + ph / 2, "ZERO HOUR", sub_font, (255, 255, 255, 255))

    out_path = OUT_DIR / "avatar_800x800.png"
    canvas.convert("RGB").save(out_path, optimize=True)
    return out_path


def _paste_feathered(base: Image.Image, patch: Image.Image, x: int, y: int, fade_left: int = 0, fade_right: int = 0, alpha_scale: float = 0.78) -> None:
    pw, ph = patch.size
    mask = Image.new("L", (pw, ph), int(255 * alpha_scale))
    md = ImageDraw.Draw(mask)
    if fade_left > 0:
        for i in range(fade_left):
            a = int(255 * alpha_scale * (i / fade_left))
            md.line((i, 0, i, ph), fill=a)
    if fade_right > 0:
        for i in range(fade_right):
            a = int(255 * alpha_scale * ((fade_right - i) / fade_right))
            md.line((pw - fade_right + i, 0, pw - fade_right + i, ph), fill=a)
    # Soft top/bottom fade to blend into charcoal TV wings
    tb = Image.new("L", (pw, ph), 255)
    tbd = ImageDraw.Draw(tb)
    fv = 240
    for j in range(fv):
        a = int(255 * (j / fv))
        tbd.line((0, j, pw, j), fill=a)
        tbd.line((0, ph - 1 - j, pw, ph - 1 - j), fill=a)
    combined = Image.new("L", (pw, ph))
    mpx, tpx, cpx = mask.load(), tb.load(), combined.load()
    for yy in range(ph):
        for xx in range(pw):
            cpx[xx, yy] = (mpx[xx, yy] * tpx[xx, yy]) // 255
    base.paste(patch, (x, y), combined)


def build_banner() -> Path:
    W, H = 2560, 1440
    canvas = Image.new("RGB", (W, H), (11, 17, 26))

    bg_a = RENDERS_DIR / "thumb_bg_A.png"
    bg_b = RENDERS_DIR / "thumb_bg_B.png"

    # Left wing: highway overpass crimson storm
    if bg_b.exists():
        ib = Image.open(bg_b).convert("RGB").resize((1560, 880), Image.Resampling.LANCZOS)
        ib = ImageEnhance.Brightness(ib).enhance(0.68)
        ib = ImageEnhance.Contrast(ib).enhance(1.18)
        _paste_feathered(canvas, ib, -160, 280, fade_left=0, fade_right=620, alpha_scale=0.85)

    # Right wing: colossal EF5 tornado + lightning
    if bg_a.exists():
        ia = Image.open(bg_a).convert("RGB").resize((1560, 880), Image.Resampling.LANCZOS)
        ia = ImageEnhance.Brightness(ia).enhance(0.75)
        ia = ImageEnhance.Contrast(ia).enhance(1.20)
        _paste_feathered(canvas, ia, 1180, 280, fade_left=620, fade_right=0, alpha_scale=0.90)

    # Deep center readability band across YouTube's official safe area (x=507..2053, y=508..931)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay, "RGBA")
    cx, cy = W // 2, H // 2
    for dx in range(0, 1100, 10):
        frac = dx / 1100.0
        alpha = int(218 * max(0.0, 1.0 - frac ** 1.7))
        od.rectangle((cx - dx - 10, 440, cx - dx, 1000), fill=(9, 14, 22, alpha))
        od.rectangle((cx + dx, 440, cx + dx + 10, 1000), fill=(9, 14, 22, alpha))
    # Subtle top & bottom framing accent lines strictly inside 1546x423 safe box
    od.line((620, 524, 1940, 524), fill=(245, 158, 11, 140), width=3)
    od.line((620, 916, 1940, 916), fill=(245, 158, 11, 140), width=3)
    # Corner ticks framing safe area
    for tx, sx in ((620, 1), (1940, -1)):
        for ty, sy in ((524, 1), (916, -1)):
            od.line((tx, ty, tx + sx * 36, ty), fill=(245, 158, 11, 255), width=6)
            od.line((tx, ty, tx, ty + sy * 36), fill=(245, 158, 11, 255), width=6)

    # Top crimson pill
    pill_font = _load_font(MONO_BOLD_FONTS, 30)
    pw, ph = 700, 54
    py = 562
    od.rounded_rectangle((cx - pw // 2, py, cx + pw // 2, py + ph), radius=10, fill=(220, 38, 38, 255))
    _text_center(od, cx, py + ph / 2, "REAL PHYSICS  •  HISTORICAL DISASTERS", pill_font, (255, 255, 255, 255))

    # Main Title strictly inside x=507..2053
    title_font = _load_font(BOLD_FONTS, 116)
    _text_center(od, cx + 5, cy - 2 + 7, "ZERO HOUR SURVIVAL", title_font, (0, 0, 0, 235))
    # Two-tone white + amber render
    p1 = "ZERO HOUR "
    p2 = "SURVIVAL"
    b1 = od.textbbox((0, 0), p1, font=title_font)
    b2 = od.textbbox((0, 0), p2, font=title_font)
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    tx0 = cx - (w1 + w2) / 2
    ty0 = cy - 2 - (b1[3] - b1[1]) / 2 - b1[1]
    od.text((tx0 - b1[0], ty0), p1, font=title_font, fill=(248, 250, 252, 255))
    od.text((tx0 + w1 - b2[0], ty0), p2, font=title_font, fill=(245, 158, 11, 255))

    # Bottom schedule line
    sub_font = _load_font(MONO_BOLD_FONTS, 31)
    _text_center(
        od,
        cx,
        838,
        "MINUTE-BY-MINUTE SIMULATIONS  •  NEW EPISODES TUE & FRI (EST)",
        sub_font,
        (203, 213, 225, 255),
    )

    final_img = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    out_path = OUT_DIR / "banner_2560x1440.png"
    final_img.save(out_path, optimize=True)
    # Guard YouTube's 6 MB banner cap
    if out_path.stat().st_size > 5_800_000:
        jpg_path = OUT_DIR / "banner_2560x1440.jpg"
        final_img.save(jpg_path, quality=92, optimize=True)
        return jpg_path
    return out_path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    av = build_avatar()
    bn = build_banner()
    print(f"AVATAR: {av} ({av.stat().st_size // 1024} KB)")
    print(f"BANNER: {bn} ({bn.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
