"""
Imports canonical 10-episode 'Đại Chiến Chung Cư: Khi Chó Quê Lên Phố' master data
and all pre-rendered Character Sheets, Set Plates, Hero Props, Voice Samples, and SFX WAVs
from `F:\\VCB\\ck\\doi-thuong-veo-studio` into `series/dai-chien-chung-cu/`.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

SRC_ROOT = Path(r"F:\VCB\ck\doi-thuong-veo-studio")
DST_SERIES = Path(__file__).resolve().parent.parent / "series" / "dai-chien-chung-cu"


def main() -> None:
    skill_md = (SRC_ROOT / ".agents" / "skills" / "cartoon-series-master" / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r'```json\s*(\{\s*"project_id":\s*"dai_chien_chung_cu_s1".*?\})\s*```', skill_md, re.S)
    if not m:
        raise RuntimeError("Could not locate MASTER_SERIES_JSON inside cartoon-series-master/SKILL.md")

    master_data = json.loads(m.group(1))
    DST_SERIES.mkdir(parents=True, exist_ok=True)
    out_src_json = DST_SERIES / "master_series_original_v2.json"
    out_src_json.write_text(json.dumps(master_data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"✔ Imported MASTER_SERIES_JSON: {len(master_data['episodes'])} episodes, "
        f"{len(master_data['characters'])} canonical characters, {len(master_data['sets'])} sets"
    )

    copy_map = [
        ("assets/chars", "assets/characters/sheets"),
        ("assets/sets", "assets/room_anchors"),
        ("assets/props", "assets/props"),
        ("assets/voice_samples", "assets/voice_samples"),
        ("remotion-cartoon/public/sfx", "assets/audio_bank"),
    ]
    for rel_src, rel_dst in copy_map:
        s_dir = SRC_ROOT / rel_src
        d_dir = DST_SERIES / rel_dst
        d_dir.mkdir(parents=True, exist_ok=True)
        copied = 0
        if s_dir.exists():
            for f in s_dir.iterdir():
                if f.is_file() and "backup" not in f.name.lower():
                    shutil.copy2(f, d_dir / f.name)
                    copied += 1
        print(f"  • Copied {copied} canonical assets -> series/dai-chien-chung-cu/{rel_dst}")


if __name__ == "__main__":
    main()
