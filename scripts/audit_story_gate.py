"""
Gate 1: Deterministic Story, Syllable Discipline, Slang Guardrail & Clue Ledger Auditor.
Validates compiled_storyboard.json + clue_ledger.json before any TTS or 3D work starts.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from schemas.python_models import ClueLedger, CompiledStoryboard
from scripts.media_utils import (
    get_episode_dir,
    get_series_dir,
    load_or_init_pipeline_state,
    load_studio_config,
    update_pipeline_gate,
)

console = Console()

BANNED_TRANSLATIONESE = [
    r"ôi chúa ơi",
    r"anh đang đùa tôi đấy à",
    r"chết tiệt thật",
    r"bình tĩnh nào anh bạn",
    r"không thể tin nổi",
    r"chúng ta cần nói chuyện",
]


def count_vietnamese_syllables(text: str) -> int:
    """Count spoken Vietnamese syllables (whitespace-delimited tokens stripped of punctuation)."""
    cleaned = re.sub(r"[^\w\sÀ-ỹà-ỹ]", " ", text, flags=re.UNICODE)
    tokens = [t for t in cleaned.split() if t.strip()]
    return len(tokens)


def audit_episode_story(series_slug: str, episode_id: str) -> list[str]:
    sdir = get_series_dir(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    ledger_path = sdir / ".harness" / "clue_ledger.json"

    errors: list[str] = []
    if not sb_path.exists():
        return [f"Missing compiled_storyboard.json at {sb_path}"]
    if not ledger_path.exists():
        return [f"Missing clue_ledger.json at {ledger_path}"]

    raw_sb = json.loads(sb_path.read_text(encoding="utf-8"))
    raw_ledger = json.loads(ledger_path.read_text(encoding="utf-8"))

    try:
        sb = CompiledStoryboard.model_validate(raw_sb)
    except Exception as exc:
        return [f"Storyboard Schema Validation Failed: {exc}"]

    try:
        ledger = ClueLedger.model_validate(raw_ledger)
    except Exception as exc:
        return [f"ClueLedger Schema Validation Failed: {exc}"]

    load_or_init_pipeline_state(series_slug, episode_id, [s.shot_id for s in sb.shots])

    # Load optional series-specific banned phrases
    series_slang_json = sdir / "assets" / "characters" / "vn_slang_guardrails.json"
    banned_patterns = list(BANNED_TRANSLATIONESE)
    if series_slang_json.exists():
        sdata = json.loads(series_slang_json.read_text(encoding="utf-8"))
        banned_patterns.extend(sdata.get("banned_phrases", []))

    phases_seen = set()
    silent_shots = 0
    for shot in sb.shots:
        phases_seen.add(shot.narrative_phase)
        has_speech = any(bool(ch.dialogue_vi) for ch in shot.characters_left_to_right)
        if not has_speech:
            silent_shots += 1
        for ch in shot.characters_left_to_right:
            if ch.dialogue_vi:
                syl = count_vietnamese_syllables(ch.dialogue_vi)
                if syl > 20:
                    errors.append(
                        f"[{shot.shot_id}] {ch.handle_pascal} line has {syl} syllables (max 20 for 8s Veo/Omni Native Audio): '{ch.dialogue_vi}'"
                    )
                lower_line = ch.dialogue_vi.lower()
                for pat in banned_patterns:
                    if re.search(pat, lower_line):
                        errors.append(
                            f"[{shot.shot_id}] {ch.handle_pascal} contains banned translationese '{pat}': '{ch.dialogue_vi}'"
                        )

    # Anti-Rush Real-Life Cinema Pacing Audit
    cfg = load_studio_config(series_slug)
    pacing_cfg = cfg.get("pacing_standards", {})
    min_shots = int(pacing_cfg.get("min_episode_shots", 12))
    min_silent_ratio = float(pacing_cfg.get("min_silent_breathing_shot_ratio", 0.15))

    if len(sb.shots) < min_shots:
        errors.append(
            f"Rushed Episode Pacing: Episode only has {len(sb.shots)} shots (minimum {min_shots} required for unhurried back-and-forth sparring)"
        )
    silent_ratio = silent_shots / max(1, len(sb.shots))
    if silent_ratio < min_silent_ratio:
        errors.append(
            f"Lack of Cinematic Breathing Room: Only {silent_shots}/{len(sb.shots)} ({silent_ratio:.0%}) silent reaction/establishing shots (min {min_silent_ratio:.0%})"
        )

    # Check narrative structure
    for required_phase in ("cold_open", "false_bottom_twist", "true_payoff_cliffhanger"):
        if required_phase not in phases_seen:
            errors.append(f"Episode missing mandatory narrative_phase '{required_phase}' (Double-Bottom Twist rule)")

    # Check Clue Ledger touch linkage
    clue_map = {c.clue_id: c for c in ledger.clues}
    if sb.cliffhanger.payoff_clue_id not in clue_map:
        errors.append(
            f"Cliffhanger payoff_clue_id '{sb.cliffhanger.payoff_clue_id}' is not registered in clue_ledger.json"
        )
    else:
        payoff_clue = clue_map[sb.cliffhanger.payoff_clue_id]
        if len(payoff_clue.touches) < 1:
            errors.append(f"Clue '{payoff_clue.clue_id}' has 0 recorded touches in clue_ledger.json")

    # Check 0.5s Hard-Cut Cliffhanger
    if not (0.3 <= sb.cliffhanger.hard_cut_before_resolution_sec <= 0.8):
        errors.append("Cliffhanger hard_cut_before_resolution_sec must be around 0.5s (0.3s–0.8s)")

    if not errors:
        for shot in sb.shots:
            update_pipeline_gate(
                series_slug,
                episode_id,
                shot_id=shot.shot_id,
                shot_gate="STORY_AUDIT_PASS",
                new_status="STORY_AUDIT_PASS",
            )
        update_pipeline_gate(series_slug, episode_id, episode_gate="STORY_AUDIT_PASS")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Gate 1: Story & Twist Auditor")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    errors = audit_episode_story(series_slug, args.episode)
    if errors:
        console.print(f"[bold red]✘ GATE 1 FAILED ({len(errors)} violation(s)):[/bold red]")
        for err in errors:
            console.print(f"  - {err}")
        sys.exit(1)

    console.print(
        f"[bold green]✔ GATE 1 PASSED (STORY_AUDIT_PASS) for {series_slug}/{args.episode}[/bold green]"
    )


if __name__ == "__main__":
    main()
