"""
Bootstraps canonical Room Anchor reference PNGs (calibrated 3200K warm / 5600K cool matte-clay palette)
and Expression Atlas reference cards for a series so Gate 3 LAB Histogram Matching & Flow Ingredients
work immediately out-of-the-box.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_series_dir, load_studio_config

console = Console()


def make_room_anchor_png(path: Path, warm_bias: float, cool_bias: float, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 1280, 720
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    # Crafted warm tungsten left + cool daylight right matte-clay interior reference palette
    b = 145.0 * (1.0 - 0.25 * yy) + 38.0 * cool_bias * xx - 18.0 * warm_bias * (1.0 - xx)
    g = 162.0 * (1.0 - 0.20 * yy) + 12.0 * cool_bias * xx + 10.0 * warm_bias * (1.0 - xx)
    r = 182.0 * (1.0 - 0.18 * yy) - 14.0 * cool_bias * xx + 34.0 * warm_bias * (1.0 - xx)

    img = np.clip(np.stack([b, g, r], axis=-1), 20, 240).astype(np.uint8)
    cv2.putText(img, f"ROOM ANCHOR: {label}", (36, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (45, 42, 38), 2, cv2.LINE_AA)
    cv2.imwrite(str(path), img)


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap Room Anchors & Character Expression Cards")
    parser.add_argument("--series", default=None)
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    sdir = get_series_dir(series_slug)

    anchors_dir = sdir / "assets" / "room_anchors"
    make_room_anchor_png(anchors_dir / "anchor_kitchen_to_sofa_wide.png", 1.0, 0.9, "Kitchen 3200K to Sofa 5600K Wide")
    make_room_anchor_png(anchors_dir / "anchor_entrance_shoe_rack.png", 1.1, 0.6, "Entrance Hallway & Shoe Rack")
    make_room_anchor_png(anchors_dir / "anchor_sofa_closeup_warm.png", 1.15, 0.75, "Grey Sofa Warm Close-up")

    roster = json.loads((sdir / "assets" / "characters" / "character_roster.json").read_text(encoding="utf-8"))
    chars_dir = sdir / "assets" / "characters"
    for ch in roster.get("characters", []):
        hex_c = ch["default_dummy_hex"].lstrip("#")
        rgb = tuple(int(hex_c[i : i + 2], 16) for i in (0, 2, 4))
        bgr = (rgb[2], rgb[1], rgb[0])
        for expr in ch.get("expression_atlas", []):
            p = chars_dir / f"{ch['id']}_{expr}.png"
            if not p.exists():
                card = np.full((512, 512, 3), (235, 230, 222), dtype=np.uint8)
                cv2.circle(card, (256, 240), 130, bgr, -1, cv2.LINE_AA)
                cv2.putText(card, f"{ch['handle_pascal']}", (90, 430), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (30, 30, 35), 2)
                cv2.putText(card, expr, (120, 472), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (70, 70, 80), 2)
                cv2.imwrite(str(p), card)

    props = json.loads((sdir / "assets" / "props" / "hero_props.json").read_text(encoding="utf-8"))
    props_dir = sdir / "assets" / "props"
    for pr in props.get("props", []):
        p = props_dir / f"{pr['prop_id']}.png"
        if not p.exists():
            card = np.full((512, 512, 3), (242, 240, 236), dtype=np.uint8)
            cv2.rectangle(card, (116, 156), (396, 356), (102, 255, 0), -1)
            cv2.putText(card, pr["prop_id"], (48, 430), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (30, 30, 35), 2)
            cv2.imwrite(str(p), card)

    console.print(f"[bold green]✔ Bootstrapped Room Anchors, Expression Atlas & Hero Prop Sheets for '{series_slug}'[/bold green]")


if __name__ == "__main__":
    main()
