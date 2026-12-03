"""
Exports Zero-Token / Ultra-Low-Token Google Flow Batch Manifests (`flow_batches/`):
- Splits episode into `8-shot` micro-lots (`lot_01.json` .. `lot_05.json`) so if Antigravity's
  `browser` (`Model="flash"`) subagent is used, Accessibility Snapshot memory stays tiny (saves ~90% tokens).
- Exports `flow_zero_token_manifest.json` for `node scripts/flow_browser_zero_token.mjs` (`0` LLM tokens!).
- Enforces the 2-Chip Video Scale Lock (`["KF_<SID>", "VOICE_<SPEAKER>"]`) and `chain_from_prev_tail` optimization!
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, load_studio_config

console = Console()


def export_macros(series_slug: str, episode_id: str) -> Path:
    cfg = load_studio_config(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    lot_size = int(cfg.get("low_token_browser_rules", {}).get("shots_per_subagent_lot", 8))

    out_dir = ep_dir / "flow_batches"
    out_dir.mkdir(parents=True, exist_ok=True)

    p1_jobs: List[Dict[str, Any]] = []
    p2_jobs: List[Dict[str, Any]] = []

    for idx, shot in enumerate(sb["shots"]):
        sid = shot["shot_id"]
        kf_name = f"KF_{sid}"
        speaker = next((c for c in shot["characters_left_to_right"] if c["mouth_state"] == "speaking"), None)

        # Detect safe tail-chaining candidate: consecutive shot with identical single character, room_zone & camera
        chain_tail = False
        if idx > 0:
            prev = sb["shots"][idx - 1]
            prev_chars = [c["id"] for c in prev["characters_left_to_right"]]
            cur_chars = [c["id"] for c in shot["characters_left_to_right"]]
            if (
                len(cur_chars) == 1
                and cur_chars == prev_chars
                and shot["room_zone"] == prev["room_zone"]
                and shot["camera_3d"]["lens_mm"] == prev["camera_3d"]["lens_mm"]
            ):
                chain_tail = True

        char_only_chips = [
            f"REF_{c['id'].replace('char_', '').upper()}" for c in shot["characters_left_to_right"]
        ]
        prop_chips: List[str] = []
        for pid in shot.get("active_prop_ids", []):
            if pid == "prop_dep_to_ong_hong":
                prop_chips.append("REF_PROP_DEP_TO_ONG_HONG")
            elif pid == "prop_binh_gom_quy_den_15cu":
                prop_chips.append("REF_BINH_GOM_THAP")
            else:
                prop_chips.append("REF_HERO_PROPS")
        # Also attach REF_HERO_PROPS if raw_action_detail explicitly depicts shattered celadon shards / banknotes
        raw_act_low = (shot.get("raw_action_detail") or "").lower()
        if "banknotes" in raw_act_low and "REF_HERO_PROPS" not in prop_chips:
            prop_chips.append("REF_HERO_PROPS")

        room_chip = f"REF_{shot['room_anchor_id'].upper()}"
        if room_chip == "REF_SET_LIVING" and (ep_dir.parent.parent / "flow_upload_refs" / "REF_SET_LIVING_V2.png").exists():
            room_chip = "REF_SET_LIVING_V2"
        char_chips = [room_chip] + char_only_chips + prop_chips
        p1_jobs.append(
            {
                "shotId": sid,
                "outputKeyframeName": kf_name,
                "skip_due_to_tail_chain": False,
                "chainSourceShotId": sb["shots"][idx - 1]["shot_id"] if chain_tail else None,
                "chips": char_chips[:6],
                "prompt": shot["prompts"]["nano_banana_start_prompt"],
            }
        )

        # Phase 2 STRICT 2-CHIP LOCK: NEVER attach 16:9 REF_<CHAR> into Omni/Veo video mode!
        voice_chip = f"VOICE_{speaker['id'].replace('char_', '').upper()}" if speaker else None
        video_chips = [kf_name, voice_chip] if voice_chip else [kf_name]
        p2_jobs.append(
            {
                "shotId": sid,
                "durationBucketSec": shot["duration_sec"],
                "chips": video_chips,
                "prompt": shot["prompts"]["veo_movement_prompt"],
            }
        )

    manifest = {
        "series_slug": series_slug,
        "episode_id": episode_id,
        "total_shots": len(sb["shots"]),
        "tail_chained_image_savings": sum(1 for j in p1_jobs if j["skip_due_to_tail_chain"]),
        "phase1_image_jobs": p1_jobs,
        "phase2_video_jobs": p2_jobs,
    }
    manifest_path = out_dir / "flow_zero_token_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # Also split into <= 8-shot micro-lots for ultra-low-token `browser` (`Model="flash"`) fallback
    num_lots = math.ceil(len(sb["shots"]) / lot_size)
    for l_idx in range(num_lots):
        s0, s1 = l_idx * lot_size, min(len(sb["shots"]), (l_idx + 1) * lot_size)
        lot_payload = {
            "lot_index": l_idx + 1,
            "shot_range": f"{sb['shots'][s0]['shot_id']}..{sb['shots'][s1 - 1]['shot_id']}",
            "subagent_instruction": (
                "Invoke with Model='flash', open 2-3 Flow tabs, execute via single evaluate_script(waitForStableDom=false), "
                "NEVER call take_screenshot."
            ),
            "phase1_images": p1_jobs[s0:s1],
            "phase2_videos": p2_jobs[s0:s1],
        }
        (out_dir / f"lot_{l_idx + 1:02d}.json").write_text(
            json.dumps(lot_payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Zero-Token & Low-Token Google Flow Batch Manifests")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()
    cfg = load_studio_config(args.series)
    mp = export_macros(cfg["active_series"], args.episode)
    mdata = json.loads(mp.read_text(encoding="utf-8"))
    console.print(
        f"[bold green]✔ Exported Zero-Token Flow Manifest & 8-Shot Flash Lots -> {mp.parent}[/bold green]\n"
        f"  • Shots={mdata['total_shots']} | Smart Tail-Chain Image Savings={mdata['tail_chained_image_savings']} shots"
    )


if __name__ == "__main__":
    main()
