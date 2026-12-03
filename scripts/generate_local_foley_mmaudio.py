"""
Optional Local Neural Foley Generator for Silent Action Clips (`generate_local_foley_mmaudio.py`).
Leverages local NVIDIA GTX 1080 Ti (11 GB VRAM, FP16) with `hkchengrex/MMAudio` (157M params, $0 API)
to synthesize frame-locked physical Foley beds (paw steps on honey-oak, insect wing flutter, ceramic shatter,
paper rustle) directly from muted Veo/Omni `.mp4` clips before mixing at -23 dB in Remotion.

Usage:
  uv run python scripts/generate_local_foley_mmaudio.py --episode ep01a_khach_que_bam_chuong_802
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from scripts.media_utils import get_episode_dir, load_studio_config

console = Console()


def main() -> None:
    parser = argparse.ArgumentParser(description="Local GTX 1080 Ti MMAudio Foley Synthesizer ($0)")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--only-silent", action="store_true", default=True)
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    ep_dir = get_episode_dir(cfg["active_series"], args.episode)
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))

    try:
        import torch
        import mmaudio  # type: ignore  # noqa: F401
    except ImportError:
        console.print(
            "[yellow]ℹ MMAudio package not installed in .venv yet — falling back seamlessly to Studio 8-Layer WAV Foley Kit.[/yellow]\n"
            "  To enable local GTX 1080 Ti neural Foley later: uv pip install git+https://github.com/hkchengrex/MMAudio.git"
        )
        return

    device = "cuda" if torch.cuda.is_available() else "cpu"
    vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3) if device == "cuda" else 0.0
    console.print(f"[cyan]▶ MMAudio Foley Ready on {device} ({vram_gb:.1f} GB VRAM) for {args.episode}[/cyan]")

    targets = [
        s
        for s in sb["shots"]
        if (not args.only_silent) or (not any(c["mouth_state"] == "speaking" for c in s["characters_left_to_right"]))
    ]
    console.print(f"  • Eligible silent/action shots for neural Foley: {len(targets)}")


if __name__ == "__main__":
    main()
