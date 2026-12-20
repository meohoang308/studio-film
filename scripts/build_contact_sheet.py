"""
Builds a high-resolution aspect-preserving Contact Sheet PNG + interactive Zero-Token HTML Review Board
(`contact_sheet_phase1.png` & `contact_sheet_phase1.html`) for the Mandatory Phase-1 Image Approval Gate.
Auto-detects 9:16 portrait vs 16:9 landscape keyframes so heads, paws, stools, and floor planks are
NEVER squashed or cropped during proportion review!
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, load_studio_config

console = Console()


def fit_letterbox(im: np.ndarray, target_w: int, target_h: int) -> np.ndarray:
    h, w = im.shape[:2]
    scale = min(target_w / max(1, w), target_h / max(1, h))
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    resized = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA)
    canvas = np.full((target_h, target_w, 3), (18, 20, 26), dtype=np.uint8)
    y0 = (target_h - nh) // 2
    x0 = (target_w - nw) // 2
    canvas[y0 : y0 + nh, x0 : x0 + nw] = resized
    return canvas


def build_contact_sheet(series_slug: str, episode_id: str) -> tuple[Path, Path]:
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    shots = sb["shots"]

    # Detect aspect ratio from first available keyframe
    is_portrait = False
    for s in shots:
        sid0 = s["shot_id"]
        rel_k = s.get("artifacts", {}).get("keyframe_start_png") or f"renders/{sid0}_start.png"
        if rel_k and (ep_dir / rel_k).exists():
            sample = cv2.imread(str(ep_dir / rel_k))
            if sample is not None and sample.shape[0] > sample.shape[1]:
                is_portrait = True
            break

    if is_portrait:
        cols = 6
        thumb_w, thumb_h = 252, 448  # Exact 9:16!
        cell_w, cell_h = thumb_w + 16, thumb_h + 62
    else:
        cols = 5
        thumb_w, thumb_h = 352, 198  # Exact 16:9!
        cell_w, cell_h = thumb_w + 16, thumb_h + 56

    rows = math.ceil(len(shots) / cols)
    sheet = np.full((rows * cell_h, cols * cell_w, 3), (15, 17, 23), dtype=np.uint8)

    html_cards = []
    rendered_count = 0
    for idx, s in enumerate(shots):
        r, c = divmod(idx, cols)
        sid = s["shot_id"]
        kf_cand = s.get("artifacts", {}).get("keyframe_start_png") or f"renders/{sid}_start.png"
        has_kf_file = (ep_dir / kf_cand).exists()
        rel_img = (
            kf_cand if has_kf_file else (s.get("artifacts", {}).get("guide_start_png") or "")
        )
        img_path = ep_dir / rel_img if rel_img else None
        if img_path and img_path.exists():
            im = cv2.imread(str(img_path))
            if im is not None:
                thumb = fit_letterbox(im, thumb_w, thumb_h)
                if has_kf_file:
                    rendered_count += 1
            else:
                thumb = np.full((thumb_h, thumb_w, 3), (42, 46, 58), dtype=np.uint8)
        else:
            thumb = np.full((thumb_h, thumb_w, 3), (42, 46, 58), dtype=np.uint8)

        y0, x0 = r * cell_h + 8, c * cell_w + 8
        sheet[y0 : y0 + thumb_h, x0 : x0 + thumb_w] = thumb

        speaker = next((ch for ch in s["characters_left_to_right"] if ch["mouth_state"] == "speaking"), None)
        spk_txt = speaker["handle_pascal"] if speaker else "SILENT CINEMA"
        color_lbl = (110, 231, 183) if speaker else (0, 214, 255)
        label1 = f"#{idx+1:02d} {sid}"
        label2 = f"[{s['duration_sec']}s] {spk_txt} | {', '.join(ch['handle_pascal'] for ch in s['characters_left_to_right'])}"
        cv2.putText(sheet, label1[:34], (x0 + 2, y0 + thumb_h + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (255, 220, 100), 1, cv2.LINE_AA)
        cv2.putText(sheet, label2[:38], (x0 + 2, y0 + thumb_h + 40), cv2.FONT_HERSHEY_SIMPLEX, 0.40, color_lbl, 1, cv2.LINE_AA)

        line_vi = speaker["dialogue_vi"] if (speaker and speaker.get("dialogue_vi")) else "(Cảnh điện ảnh không lời — diễn xuất ánh mắt & hình thể)"
        badge_cls = "badge-talk" if speaker else "badge-silent"
        chars_str = ", ".join(ch["handle_pascal"] for ch in s["characters_left_to_right"])
        html_cards.append(
            f"<div class='card'>"
            f"<a href='../{html.escape(rel_img)}' target='_blank' title='Bấm để phóng to ảnh gốc 756x1344'>"
            f"<img src='../{html.escape(rel_img)}' loading='lazy'/>"
            f"</a>"
            f"<div class='meta'><b>#{idx+1:02d} · {html.escape(sid)}</b> "
            f"<span class='badge {badge_cls}'>{html.escape(spk_txt)}</span></div>"
            f"<div class='submeta'>{s['duration_sec']}s • {html.escape(s['room_zone'])} • Nhân vật: {html.escape(chars_str)}</div>"
            f"<div class='line'>{html.escape(line_vi)}</div>"
            f"</div>"
        )

    dist_dir = ep_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    out_png = dist_dir / "contact_sheet_phase1.png"
    out_html = dist_dir / "contact_sheet_phase1.html"
    cv2.imwrite(str(out_png), sheet)

    aspect_css = "aspect-ratio: 9 / 16; object-fit: contain;" if is_portrait else "aspect-ratio: 16 / 9; object-fit: contain;"
    grid_min = "240px" if is_portrait else "320px"

    html_doc = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><title>Contact Sheet Phase 1 - {html.escape(sb['title_vi'])}</title>
<style>
body {{ background:#0b0d12; color:#f3f4f6; font-family:system-ui,-apple-system,sans-serif; margin:24px; }}
h1 {{ color:#ffd600; margin-bottom:6px; font-size:24px; }}
.summary {{ background:#151924; border:1px solid #2b3245; border-radius:10px; padding:12px 16px; margin-bottom:20px; color:#cbd5e1; font-size:14px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax({grid_min},1fr)); gap:16px; }}
.card {{ background:#151924; border:1px solid #2b3245; border-radius:12px; overflow:hidden; display:flex; flex-direction:column; }}
.card img {{ width:100%; {aspect_css} background:#090b10; display:block; cursor:zoom-in; }}
.meta {{ padding:10px 12px 4px; font-size:13px; color:#f8fafc; display:flex; justify-content:space-between; align-items:center; gap:6px; }}
.submeta {{ padding:0 12px 6px; font-size:12px; color:#94a3b8; }}
.badge {{ padding:2px 7px; border-radius:999px; font-size:11px; font-weight:600; }}
.badge-talk {{ background:#1e3a8a; color:#bfdbfe; }}
.badge-silent {{ background:#78350f; color:#fde68a; }}
.line {{ padding:4px 12px 12px; font-size:13px; line-height:1.45; color:#e2e8f0; }}
</style></head><body>
<h1>🎬 Phase 1 Contact Sheet — {html.escape(sb['title_vi'])} ({rendered_count}/{len(shots)} Ảnh Nano Banana Pro)</h1>
<div class="summary">
  <b>Cổng kiểm duyệt tỷ lệ Giai đoạn 1 (0 Video Credits đã dùng):</b> Hiển thị nguyên khung gốc <b>9:16 (756×1344)</b> không cắt đầu/chân để bạn kiểm tra tỷ lệ thú cưng (<i>Mướp Cam, Cậu Vàng, Xám Đại Ca</i>), con người (<i>Bà Tròn, Mẹ Vuông</i>), ghế đẩu 42cm, bàn ăn 75cm và sàn gỗ sồi mật ong. Bấm vào bất kỳ tấm ảnh nào để phóng to 100%!
</div>
<div class="grid">{''.join(html_cards)}</div>
</body></html>"""
    out_html.write_text(html_doc, encoding="utf-8")
    return out_png, out_html


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Phase-1 Image Review Contact Sheet")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()
    cfg = load_studio_config(args.series)
    png_p, html_p = build_contact_sheet(cfg["active_series"], args.episode)
    console.print(f"[bold green]✔ Built Phase-1 Review Contact Sheet:[/bold green]\n  • {png_p}\n  • {html_p}")


if __name__ == "__main__":
    main()
