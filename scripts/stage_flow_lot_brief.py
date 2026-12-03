"""
Stages canonical REF_*.png files into `series/dai-chien-chung-cu/flow_upload_refs/`
and outputs compact, token-minimized Lot briefs for Google Flow Phase-1 Image Generation.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", default="ep01a_khach_que_bam_chuong_802")
    parser.add_argument("--lot", type=int, default=1)
    args = parser.parse_args()

    sdir = WORKSPACE_ROOT / "series" / "dai-chien-chung-cu"
    ref_dir = sdir / "flow_upload_refs"
    ref_dir.mkdir(parents=True, exist_ok=True)

    mapping = {
        "REF_SET_LIVING.png": sdir / "assets/room_anchors/SET_LIVING.png",
        "REF_SET_KITCHEN.png": sdir / "assets/room_anchors/SET_KITCHEN.png",
        "REF_SET_FOYER_ENTRANCE.png": sdir / "assets/room_anchors/SET_FOYER_ENTRANCE.png",
        "REF_SET_HALLWAY_802.png": sdir / "assets/room_anchors/SET_HALLWAY_802.png",
        "REF_MASTER_APT_802.png": sdir / "assets/room_anchors/MASTER_APT_802.png",
        "REF_MUOP_CAM.png": sdir / "assets/characters/sheets/MUOP_CAM.png",
        "REF_XAM_DAI_CA.png": sdir / "assets/characters/sheets/XAM_DAI_CA.png",
        "REF_CAU_VANG.png": sdir / "assets/characters/sheets/CAU_VANG.png",
        "REF_BA_TRON.png": sdir / "assets/characters/sheets/BA_TRON.png",
        "REF_ME_VUONG.png": sdir / "assets/characters/sheets/ME_VUONG.png",
        "REF_HERO_PROPS.png": sdir / "assets/props/HERO_PROPS.png",
    }
    staged = []
    for name, src in mapping.items():
        if src.exists():
            dst = ref_dir / name
            shutil.copy2(src, dst)
            staged.append(str(dst))

    ep_dir = sdir / "episodes" / args.episode
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    shots = sb["shots"]
    lot_size = 9
    s0 = (args.lot - 1) * lot_size
    s1 = min(len(shots), s0 + lot_size)

    print(f"STAGED_REFS ({len(staged)}): {ref_dir}")
    for sh in shots[s0:s1]:
        sid = sh["shot_id"]
        anchor_ref = f"REF_{sh['room_anchor_id'].upper()}"
        char_refs = [f"REF_{c['id'].replace('char_', '').upper()}" for c in sh["characters_left_to_right"]]
        guide_abs = str((ep_dir / sh["artifacts"]["guide_start_png"]).resolve())
        print(f"\n--- {sid} ---")
        print(f"CHIPS: {[anchor_ref] + char_refs}")
        print(f"GUIDE_3D: {guide_abs}")
        print(f"PROMPT: {sh['prompts']['nano_banana_start_prompt']}")


if __name__ == "__main__":
    main()
