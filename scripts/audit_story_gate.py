"""
Gate 1: Deterministic Story, Syllable Discipline, Slang Guardrail, Clue Ledger & Universal Content-Skills Auditor.
Validates compiled_storyboard.json + clue_ledger.json across ALL 6 Content Skills:
  - 01a-series-twist-writer + series writer skill (<=20 syllables, zero translationese, double-bottom twist, 0.5s cliffhanger, chekhov_twist_tracker)
  - 01c-cinematic-scene-expander (>=25% silent cinema shots, three_physical_details, cinematic_beat_type, >=1 pre_impact_silence_sec >= 0.8s)
  - 03c-visual-comedy-cinematography (camera_shot_type, >=40% dynamic camera archetypes, max 2 consecutive flat single talking shots)
  - 03d-disney-acting-and-color-script (disney_acting_3beat + color_script_lighting on 100% of shots)
  - 04c-omni-credit-optimizer (video_render_tier routing on 100% of shots)
  - 05b-disney-8layer-sound-and-polish (room_ambience_file + visual_polish on 100% of shots)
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

DYNAMIC_CAMERA_TYPES = {
    "OTS_LOW",
    "HIGH_ANGLE_PERCH",
    "WORMS_EYE_LOW",
    "MACRO_INSERT",
    "TOP_DOWN_INSERT",
    "DOORWAY_BACKLIT",
    "TWO_TIER_ENSEMBLE",
    "REACTION_CUTAWAY",
}

FLAT_RUN_BREAKER_TYPES = {
    "OTS_LOW",
    "HIGH_ANGLE_PERCH",
    "MACRO_INSERT",
    "TOP_DOWN_INSERT",
    "TWO_TIER_ENSEMBLE",
    "REACTION_CUTAWAY",
    "DOORWAY_BACKLIT",
}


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

    # Load optional series-specific banned phrases & Northern dialect triggers
    series_slang_json = sdir / "assets" / "characters" / "vn_slang_guardrails.json"
    banned_patterns = list(BANNED_TRANSLATIONESE)
    banned_southern_patterns: list[str] = []
    banned_logic_antipatterns: list[dict[str, str]] = []
    if series_slang_json.exists():
        sdata = json.loads(series_slang_json.read_text(encoding="utf-8"))
        banned_patterns.extend(sdata.get("banned_phrases", []))
        banned_southern_patterns.extend(sdata.get("banned_southern_dialect_triggers", []))
        banned_logic_antipatterns.extend(sdata.get("banned_logic_and_kinship_antipatterns", []))

    shot_id_set = {s.shot_id for s in sb.shots}
    phases_seen = set()
    silent_shots = 0
    dynamic_cam_shots = 0
    pre_silence_hits = 0
    consec_flat_single = 0
    max_consec_flat_single = 0
    untranslated_en_sub_count = 0

    for shot in sb.shots:
        phases_seen.add(shot.narrative_phase)
        has_speech = any(bool(ch.dialogue_vi) for ch in shot.characters_left_to_right)
        if not has_speech:
            silent_shots += 1

        # 01a & 01b: Dialogue syllable, zero-translationese, pure Northern dialect & anti-caps lock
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
                for dpat in banned_southern_patterns:
                    if re.search(dpat, lower_line):
                        errors.append(
                            f"[{shot.shot_id}] [Dialect-Lock] {ch.handle_pascal} contains Southern dialect trigger '{dpat}' (hijacks Omni accent): '{ch.dialogue_vi}'"
                        )
                for lrule in banned_logic_antipatterns:
                    lpat = lrule.get("pattern", "")
                    if lpat and re.search(lpat, lower_line):
                        errors.append(
                            f"[{shot.shot_id}] [Story-Logic] {ch.handle_pascal}: {lrule.get('reason', lpat)} — '{ch.dialogue_vi}'"
                        )
                if re.search(r"\bbà cháu\b", lower_line):
                    present_ids = {c.id for c in shot.characters_left_to_right}
                    if ("char_ba_tron" in present_ids and "char_me_vuong" in present_ids) or (
                        "char_cuc_bot" not in present_ids
                    ):
                        errors.append(
                            f"[{shot.shot_id}] [Kinship-Logic] {ch.handle_pascal} uses 'bà cháu' when Mom+Grandma are paired (use 'mẹ chồng nàng dâu' unless strictly Grandma+Toddler): '{ch.dialogue_vi}'"
                        )
                if ch.dialogue_en_sub:
                    lower_en_sub = ch.dialogue_en_sub.lower()
                    for dpat in banned_southern_patterns:
                        if re.search(dpat, lower_en_sub):
                            errors.append(
                                f"[{shot.shot_id}] [Sub-Dialect-Lock] {ch.handle_pascal} dialogue_en_sub contains leaked Southern word '{dpat}': '{ch.dialogue_en_sub}'"
                            )
                    if ch.dialogue_en_sub.strip() == ch.dialogue_vi.strip():
                        untranslated_en_sub_count += 1
                caps_words = [
                    w for w in ch.dialogue_vi.split()
                    if len(re.sub(r"[^\wÀ-ỹ]", "", w, flags=re.UNICODE)) >= 2 and w.isupper()
                ]
                if len(caps_words) >= 4:
                    errors.append(
                        f"[{shot.shot_id}] [Caps-Voice-Lock] {ch.handle_pascal} line has {len(caps_words)} ALL-CAPS shouting words (breaks Omni @VOICE_* timbre): '{ch.dialogue_vi}'"
                    )

        # 01c: Three Physical Details & Pre-Impact Silence
        tpd = shot.three_physical_details
        if not tpd or not (tpd.env_pressure.strip() and tpd.body_micro_action.strip() and tpd.object_gaze_anchor.strip()):
            errors.append(f"[{shot.shot_id}] [01c] Missing complete three_physical_details (env_pressure, body_micro_action, object_gaze_anchor)")

        if float(shot.audio_direction.pre_impact_silence_sec or 0.0) >= 0.8:
            pre_silence_hits += 1

        # 03c: Visual Comedy Cinematography (Scale-Contrast Rig & anti-flat single streaks)
        cam_type = (shot.camera_shot_type or "").upper()
        if not cam_type:
            errors.append(f"[{shot.shot_id}] [03c] Missing camera_shot_type")
        elif cam_type in DYNAMIC_CAMERA_TYPES:
            dynamic_cam_shots += 1

        if has_speech and len(shot.characters_left_to_right) == 1 and cam_type not in FLAT_RUN_BREAKER_TYPES:
            consec_flat_single += 1
            max_consec_flat_single = max(max_consec_flat_single, consec_flat_single)
        else:
            consec_flat_single = 0

        # 03d: Disney 3-Beat Micro-Acting & Pixar Color Script
        d3 = shot.disney_acting_3beat
        if not d3 or not (d3.anticipation.strip() and d3.action_overlap.strip() and d3.settle.strip()):
            errors.append(f"[{shot.shot_id}] [03d] Missing complete disney_acting_3beat (anticipation, action_overlap, settle)")
        if not (shot.color_script_lighting or "").strip():
            errors.append(f"[{shot.shot_id}] [03d] Missing color_script_lighting preset")

        # 04c: 4-Tier Omni Credit Routing
        if not (shot.video_render_tier or "").strip():
            errors.append(f"[{shot.shot_id}] [04c] Missing video_render_tier routing")

        # 05b: 8-Layer Sound Bible & Zero-Color-Shift Polish
        if not (shot.audio_direction.room_ambience_file or "").strip():
            errors.append(f"[{shot.shot_id}] [05b] Missing audio_direction.room_ambience_file")
        if shot.visual_polish is None:
            errors.append(f"[{shot.shot_id}] [05b] Missing visual_polish spec")

    # Anti-Rush Real-Life Cinema Pacing Audit (01a + 01c)
    cfg = load_studio_config(series_slug)
    pacing_cfg = cfg.get("pacing_standards", {})
    min_shots = int(pacing_cfg.get("min_episode_shots", 20))
    min_silent_ratio = float(pacing_cfg.get("min_silent_breathing_shot_ratio", 0.25))

    if len(sb.shots) < min_shots:
        errors.append(
            f"[01c] Rushed Episode Pacing: Episode only has {len(sb.shots)} shots (minimum {min_shots} required)"
        )
    silent_bridge_count = sum(
        1
        for rs in raw_sb.get("shots", [])
        if isinstance(rs.get("bridge_transition"), dict) and rs["bridge_transition"].get("enabled")
    )
    silent_ratio = (silent_shots + silent_bridge_count) / max(1, len(sb.shots) + silent_bridge_count)
    if silent_ratio < min_silent_ratio:
        errors.append(
            f"[01c] Lack of Cinematic Breathing Room: Only {silent_shots}+{silent_bridge_count} bridges/{len(sb.shots)+silent_bridge_count} ({silent_ratio:.0%}) silent shots (min {min_silent_ratio:.0%})"
        )
    if pre_silence_hits < 1:
        errors.append("[01c/05b] Missing mandatory Tactical Pre-Impact Dead Silence (>= 0.8s) before climax/impact beat")

    # 03c Episode-Level Cinematography Ratio & Flat Streak Guard
    dyn_ratio = dynamic_cam_shots / max(1, len(sb.shots))
    if dyn_ratio < 0.40:
        errors.append(
            f"[03c] Flat Cinematography: Only {dynamic_cam_shots}/{len(sb.shots)} ({dyn_ratio:.0%}) dynamic camera shots (min 40%)"
        )
    if max_consec_flat_single > 2:
        errors.append(
            f"[03c] Flat Talking-Head Streak: {max_consec_flat_single} consecutive flat single-character talking shots (max 2 allowed)"
        )

    # 03c/01a Chekhov 3-Touch Visual Twist Tracker
    ctt = sb.chekhov_twist_tracker
    if ctt is None:
        errors.append("[01a/03c] Missing chekhov_twist_tracker (visual_plant_shot_id, mid_episode_reminder_shot_id, double_twist_payoff_shot_id)")
    else:
        for fld, val in (
            ("visual_plant_shot_id", ctt.visual_plant_shot_id),
            ("mid_episode_reminder_shot_id", ctt.mid_episode_reminder_shot_id),
            ("double_twist_payoff_shot_id", ctt.double_twist_payoff_shot_id),
        ):
            if val not in shot_id_set:
                errors.append(f"[03c] chekhov_twist_tracker.{fld}='{val}' not found in episode shots")

    # Check narrative structure & Mandatory End-of-Episode Twist / Cliffhanger Placement (ALL Episodes, Part A & Part B!)
    for required_phase in ("cold_open", "false_bottom_twist", "true_payoff_cliffhanger"):
        if required_phase not in phases_seen:
            errors.append(f"[01a-END-TWIST-REQUIRED] Episode missing mandatory narrative_phase '{required_phase}' (Double-Bottom Twist rule)")

    if sb.shots:
        last_two = sb.shots[-2:] if len(sb.shots) >= 2 else sb.shots[-1:]
        if not any(s.narrative_phase == "true_payoff_cliffhanger" for s in last_two):
            errors.append(
                f"[01a-END-TWIST-REQUIRED] Episode ends flat ({[s.narrative_phase for s in last_two]}): "
                f"at least one of the final 2 shots MUST be 'true_payoff_cliffhanger' (applies to BOTH Part A and Part B)!"
            )
        twist_indices = [i for i, s in enumerate(sb.shots) if s.narrative_phase == "false_bottom_twist"]
        payoff_indices = [i for i, s in enumerate(sb.shots) if s.narrative_phase == "true_payoff_cliffhanger"]
        if twist_indices and payoff_indices and min(twist_indices) > max(payoff_indices):
            errors.append(
                "[01a-END-TWIST-REQUIRED] 'false_bottom_twist' must appear before 'true_payoff_cliffhanger' in the episode arc!"
            )

    # Check Clue Ledger touch linkage
    clue_map = {c.clue_id: c for c in ledger.clues}
    if sb.cliffhanger.payoff_clue_id not in clue_map:
        errors.append(
            f"[01a] Cliffhanger payoff_clue_id '{sb.cliffhanger.payoff_clue_id}' is not registered in clue_ledger.json"
        )
    else:
        payoff_clue = clue_map[sb.cliffhanger.payoff_clue_id]
        if len(payoff_clue.touches) < 1:
            errors.append(f"[01a] Clue '{payoff_clue.clue_id}' has 0 recorded touches in clue_ledger.json")

    # Check 0.5s Hard-Cut Cliffhanger & Hook Question
    if not (0.3 <= sb.cliffhanger.hard_cut_before_resolution_sec <= 0.8):
        errors.append("[01a-END-TWIST-REQUIRED] Cliffhanger hard_cut_before_resolution_sec must be around 0.5s (0.3s–0.8s)")
    if len((sb.cliffhanger.hook_question_for_next_ep or "").strip()) < 10:
        errors.append("[01a-END-TWIST-REQUIRED] Missing or too-short cliffhanger.hook_question_for_next_ep (min 10 chars)")

    if untranslated_en_sub_count > 0:
        console.print(
            f"[yellow]⚠ [{episode_id}] {untranslated_en_sub_count} spoken line(s) have dialogue_en_sub == dialogue_vi (translate EN subs before final YT pack).[/yellow]"
        )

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
    parser = argparse.ArgumentParser(description="Gate 1: Universal Story & All-Content-Skills Auditor")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None)
    parser.add_argument("--all", action="store_true", help="Audit all active (non-archive) episodes in the series")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]

    if args.all:
        ep_root = get_series_dir(series_slug) / "episodes"
        ep_ids = [
            p.name
            for p in sorted(ep_root.iterdir())
            if p.is_dir() and not p.name.startswith("_archive") and (p / "compiled_storyboard.json").exists()
        ]
    elif args.episode:
        ep_ids = [args.episode]
    else:
        parser.error("Provide --episode <id> or --all")

    failed = 0
    for eid in ep_ids:
        errors = audit_episode_story(series_slug, eid)
        if errors:
            failed += 1
            console.print(f"[bold red]✘ GATE 1 FAILED ({len(errors)} violation(s)) for {series_slug}/{eid}:[/bold red]")
            for err in errors[:15]:
                console.print(f"  - {err}")
            if len(errors) > 15:
                console.print(f"  ... (+{len(errors) - 15} more)")
        else:
            console.print(f"[bold green]✔ GATE 1 PASSED (STORY_AUDIT_PASS) for {series_slug}/{eid}[/bold green]")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
