"""
Gate 0: Live Series Skill-Catalog Scanner & Cross-Episode Quality Synchronizer
(`scripts/sync_and_audit_skills.py`).

Runs automatically before EVERY image/video generation (`flow_browser_zero_token.mjs`,
`auto_qc_and_reroll.py`, `run_episode_pipeline.py`) and whenever any skill is added or
updated via `07-kaizen-bug-to-skill`:
  1. Scans ALL shared skills in `.agents/skills/*/SKILL.md` AND ALL series-dedicated skills
     in `series/<series-slug>/.agents/skills/*/SKILL.md` plus `AGENTS.md`, series `AGENTS.md`,
     `.agents/rules/guardrails.md`, and `config/studio.config.json`.
  2. Computes deterministic `skills_catalog_sha256` and writes
     `series/<series-slug>/.harness/skills_sync_registry.json`.
  3. Verifies cross-episode quality parity (Gate 1, 9:16 3D Standee blockouts, Gate 2,
     AI-Director max-2-wide Episode-1A camera transitions, 4-layer voice lock) and,
     whenever any skill has changed (`manifest.skills_catalog_sha256 != live_sha256`),
     automatically refreshes stale manifests safely without overwriting already-rendered
     approved keyframes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image
from rich.console import Console

from scripts.media_utils import (
    WORKSPACE_ROOT,
    get_episode_dir,
    get_series_dir,
    load_studio_config,
)

console = Console()

WIDE_SHOT_TYPES = {"TWO_TIER_ENSEMBLE", "STANDARD_WIDE"}


def _sha256_text(text: str) -> str:
    norm = text.replace("\r\n", "\n").encode("utf-8")
    return hashlib.sha256(norm).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_text(path.read_text(encoding="utf-8", errors="replace"))


def compute_skills_catalog_snapshot(series_slug: str) -> Dict[str, Any]:
    """Scan all shared + series SKILL.md files, rules, and studio policy config into a live SHA256 snapshot."""
    shared_root = WORKSPACE_ROOT / ".agents" / "skills"
    series_dir = get_series_dir(series_slug)
    series_skills_root = series_dir / ".agents" / "skills"

    shared_skills: List[Dict[str, str]] = []
    if shared_root.exists():
        for skill_md in sorted(shared_root.glob("*/SKILL.md")):
            shared_skills.append(
                {
                    "name": skill_md.parent.name,
                    "rel_path": skill_md.relative_to(WORKSPACE_ROOT).as_posix(),
                    "sha256": _sha256_file(skill_md)[:16],
                }
            )

    series_skills: List[Dict[str, str]] = []
    if series_skills_root.exists():
        for skill_md in sorted(series_skills_root.glob("*/SKILL.md")):
            series_skills.append(
                {
                    "name": skill_md.parent.name,
                    "rel_path": skill_md.relative_to(WORKSPACE_ROOT).as_posix(),
                    "sha256": _sha256_file(skill_md)[:16],
                }
            )

    rule_files: List[Dict[str, str]] = []
    for rel in (
        "AGENTS.md",
        ".agents/rules/guardrails.md",
        f"series/{series_slug}/AGENTS.md",
    ):
        fp = WORKSPACE_ROOT / rel
        if fp.exists():
            rule_files.append({"rel_path": rel, "sha256": _sha256_file(fp)[:16]})

    cfg = load_studio_config(series_slug)
    policy_slice = {
        "director_and_grid_defaults": cfg.get("director_and_grid_defaults", {}),
        "omni_credit_optimizer": cfg.get("omni_credit_optimizer", {}),
    }
    policy_sha = _sha256_text(json.dumps(policy_slice, sort_keys=True, ensure_ascii=False))[:16]

    agg_payload = json.dumps(
        {
            "series_slug": series_slug,
            "shared_skills": shared_skills,
            "series_skills": series_skills,
            "rule_files": rule_files,
            "policy_sha": policy_sha,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    catalog_sha = _sha256_text(agg_payload)

    return {
        "series_slug": series_slug,
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "skills_catalog_sha256": catalog_sha,
        "shared_skills_count": len(shared_skills),
        "series_skills_count": len(series_skills),
        "total_skills_count": len(shared_skills) + len(series_skills),
        "shared_skills": shared_skills,
        "series_skills": series_skills,
        "rule_files": rule_files,
        "policy_sha": policy_sha,
    }


def _check_episode_parity(ep_dir: Path) -> Dict[str, Any]:
    sb_path = ep_dir / "compiled_storyboard.json"
    ep_plan_path = ep_dir / "episode_plan.json"
    ps_path = ep_dir / ".harness" / "pipeline_state.json"
    man_path = ep_dir / "flow_batches" / "flow_zero_token_manifest.json"
    guides_dir = ep_dir / "guides_3d"
    renders_dir = ep_dir / "renders"

    issues: List[str] = []
    if ep_plan_path.exists() and not sb_path.exists():
        ep_plan = json.loads(ep_plan_path.read_text(encoding="utf-8"))
        beats = ep_plan.get("beats") or []
        gates = set()
        if ps_path.exists():
            gates = set(json.loads(ps_path.read_text(encoding="utf-8")).get("episode_gates_passed") or [])
        if "STORY_AUDIT_PASS" not in gates:
            issues.append("Missing Gate 1 (STORY_AUDIT_PASS)")
        man_sha = None
        if man_path.exists():
            man_sha = json.loads(man_path.read_text(encoding="utf-8")).get("skills_catalog_sha256")
        else:
            issues.append("Missing flow_zero_token_manifest.json")
        hud_count = sum(1 for b in beats if b.get("visual_tier") == "remotion_hud")
        hud_pct = round((hud_count / max(1, len(beats))) * 100.0, 1)
        if beats and hud_pct < 20.0:
            issues.append(f"remotion_hud_pct={hud_pct}% (< 20% YPP transformative floor)")
        return {
            "ok": len(issues) == 0,
            "issues": issues,
            "shots": len(beats),
            "missing_guides": 0,
            "max_consec_wide": 0,
            "non_wide_pct": hud_pct,
            "manifest_skills_sha": man_sha,
            "has_renders": renders_dir.exists() and any(renders_dir.glob("*.png")),
            "is_released_archive": "PACKAGED" in gates,
            "format": "us-documentary-survival-16x9",
        }
    if not sb_path.exists():
        return {"ok": False, "issues": ["Missing compiled_storyboard.json"], "has_renders": False}

    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    shots = sb.get("shots", [])
    n_shots = len(shots)

    # 1. Check 9:16 3D Standee guides
    missing_guides = [s["shot_id"] for s in shots if not (guides_dir / f"{s['shot_id']}_start_guide.png").exists()]
    landscape_guide = False
    if not missing_guides and shots:
        with Image.open(guides_dir / f"{shots[0]['shot_id']}_start_guide.png") as im:
            if im.size[0] >= im.size[1]:
                landscape_guide = True
    if missing_guides:
        issues.append(f"Missing {len(missing_guides)}/{n_shots} 3D Standee guides")
    if landscape_guide:
        issues.append("3D Standee guide is landscape instead of 9:16 portrait")

    # 2. Check Episode-1A camera-angle transitions (max_consec_wide <= 2 & >= 35% non-wide)
    max_cw, cw, prev_ra = 0, 0, ""
    non_wide = 0
    for s in shots:
        ct = (s.get("camera_shot_type") or "STANDARD_WIDE").upper()
        ra = (s.get("room_anchor_id") or s.get("set_id") or "").upper()
        if ra != prev_ra:
            cw = 0
            prev_ra = ra
        if ct in WIDE_SHOT_TYPES:
            cw += 1
            max_cw = max(max_cw, cw)
        else:
            non_wide += 1
            cw = 0
    non_wide_pct = round((non_wide / max(1, n_shots)) * 100.0, 1)
    if max_cw > 2:
        issues.append(f"max_consec_wide={max_cw} (> 2 Episode-1A ceiling)")
    if n_shots >= 12 and non_wide_pct < 35.0:
        issues.append(f"non_wide_pct={non_wide_pct}% (< 35% floor)")

    # 3. Check pipeline gates & manifest
    gates = set()
    if ps_path.exists():
        ps = json.loads(ps_path.read_text(encoding="utf-8"))
        gates = set(ps.get("episode_gates_passed") or [])
    if "STORY_AUDIT_PASS" not in gates:
        issues.append("Missing Gate 1 (STORY_AUDIT_PASS)")
    if "DRAMATURGY_AUDIT_PASS" not in gates:
        issues.append("Missing Gate 2 (DRAMATURGY_AUDIT_PASS)")

    man_sha = None
    if man_path.exists():
        man = json.loads(man_path.read_text(encoding="utf-8"))
        man_sha = man.get("skills_catalog_sha256")
    else:
        issues.append("Missing flow_zero_token_manifest.json")

    has_renders = renders_dir.exists() and any(renders_dir.glob("*_start.png"))
    is_released_archive = ("PACKAGED" in gates) and (ep_dir / ".harness" / "VIDEO_QC_PASS.flag").exists()

    # 4. Skill 03j Full-Occupancy Wide (<= 6 chars) & True Direct-Zoom Sub-Group Hygiene (ep02a+, skipping released ep01a/ep01b archives)
    if not is_released_archive and not ep_dir.name.lower().startswith("ep01"):
        over6_sids: List[str] = []
        bad_sg_sids: List[str] = []
        for s in shots:
            n_ch = len(s.get("characters_left_to_right") or [])
            if n_ch > 6:
                over6_sids.append(s["shot_id"])
            if bool(s.get("subgroup_shot")) and (n_ch > 4 or not bool(s.get("tight_framing_exempt"))):
                bad_sg_sids.append(s["shot_id"])
        if over6_sids:
            issues.append(f"[03j] >6 chars in shots {over6_sids}")
        if bad_sg_sids:
            issues.append(f"[03j] Invalid subgroup_shot framing metadata in {bad_sg_sids}")

    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "shots": n_shots,
        "missing_guides": len(missing_guides),
        "max_consec_wide": max_cw,
        "non_wide_pct": non_wide_pct,
        "manifest_skills_sha": man_sha,
        "has_renders": has_renders,
        "is_released_archive": is_released_archive,
    }


def _run_cmd(cmd: List[str]) -> None:
    res = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        tail = ((res.stdout or "") + "\n" + (res.stderr or ""))[-1200:]
        raise RuntimeError(f"Command failed (rc={res.returncode}): {' '.join(cmd)}\n{tail}")


def _stamp_gate0(ep_dir: Path) -> None:
    ps_path = ep_dir / ".harness" / "pipeline_state.json"
    if not ps_path.exists():
        return
    ps = json.loads(ps_path.read_text(encoding="utf-8"))
    gates = list(ps.get("episode_gates_passed") or [])
    if "SKILLS_SYNC_PASS" not in gates:
        gates.insert(0, "SKILLS_SYNC_PASS")
        ps["episode_gates_passed"] = gates
        ps_path.write_text(json.dumps(ps, indent=2, ensure_ascii=False), encoding="utf-8")


def sync_episode_to_latest_skills(
    series_slug: str,
    episode_id: str,
    snapshot: Dict[str, Any],
    auto_refresh: bool = True,
    check_only: bool = False,
) -> Dict[str, Any]:
    ep_dir = get_episode_dir(series_slug, episode_id)
    live_sha = snapshot["skills_catalog_sha256"]
    pre = _check_episode_parity(ep_dir)
    needs_refresh = (pre["manifest_skills_sha"] != live_sha) or (not pre["ok"])
    refreshed = False

    if needs_refresh and auto_refresh and not check_only:
        py = sys.executable
        if (pre.get("is_released_archive") or pre.get("has_renders")) and pre["ok"]:
            # Already released or rendered episode (e.g. ep01a..ep06b): stamp live skill metadata cleanly without mutating locked renders/prompts
            man_path = ep_dir / "flow_batches" / "flow_zero_token_manifest.json"
            if man_path.exists():
                man = json.loads(man_path.read_text(encoding="utf-8"))
                man["skills_catalog_sha256"] = live_sha
                man["shared_skills_applied"] = [s["name"] for s in snapshot["shared_skills"]]
                man["series_skills_applied"] = [s["name"] for s in snapshot["series_skills"]]
                man_path.write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
                refreshed = True
        else:
            series_meta = load_studio_config(series_slug).get("series_meta") or {}
            custom_compiler = str(series_meta.get("custom_compiler_script") or "").strip()
            if custom_compiler:
                _run_cmd([py, custom_compiler, "--series", series_slug, "--episode", episode_id])
                refreshed = True
            else:
                if pre["missing_guides"] > 0:
                    _run_cmd(
                        [
                            "node",
                            "scripts/render_3d_layout.mjs",
                            "--series",
                            series_slug,
                            "--episode",
                            episode_id,
                            "--mode",
                            "standee",
                            "--preview-sheet",
                        ]
                    )
                if not pre["has_renders"]:
                    # Unrendered upcoming episode: audit story & recompile all latest prompt skills automatically!
                    _run_cmd([py, "scripts/audit_story_gate.py", "--series", series_slug, "--episode", episode_id])
                    _run_cmd([py, "scripts/compile_and_audit_prompts.py", "--series", series_slug, "--episode", episode_id])
                _run_cmd([py, "scripts/ai_director_continuity_engine.py", "--series", series_slug, "--episode", episode_id])
                _run_cmd([py, "scripts/export_flow_dom_macros.py", "--series", series_slug, "--episode", episode_id])
                refreshed = True

    post = _check_episode_parity(ep_dir)
    sha_matched = post["manifest_skills_sha"] == live_sha
    passed = post["ok"] and sha_matched
    if not sha_matched:
        post["issues"].append(
            f"Stale manifest skills_catalog_sha256 ({str(post['manifest_skills_sha'])[:12]} != live {live_sha[:12]})"
        )
    if passed and not check_only:
        _stamp_gate0(ep_dir)

    return {
        "episode_id": episode_id,
        "status": "SYNCED" if passed else "OUT_OF_SYNC",
        "refreshed": refreshed,
        "shots": post.get("shots", 0),
        "max_consec_wide": post.get("max_consec_wide", 0),
        "non_wide_pct": post.get("non_wide_pct", 0.0),
        "skills_catalog_sha256": post.get("manifest_skills_sha"),
        "issues": post.get("issues", []),
    }


def _update_registry(series_slug: str, snapshot: Dict[str, Any], ep_results: List[Dict[str, Any]]) -> Path:
    sdir = get_series_dir(series_slug)
    reg_path = sdir / ".harness" / "skills_sync_registry.json"
    existing_eps: Dict[str, Any] = {}
    if reg_path.exists():
        try:
            old = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(old.get("episodes"), dict):
                existing_eps = old["episodes"]
        except Exception:
            pass
    for r in ep_results:
        existing_eps[r["episode_id"]] = {
            "status": r["status"],
            "shots": r["shots"],
            "max_consec_wide": r["max_consec_wide"],
            "non_wide_pct": r["non_wide_pct"],
            "skills_catalog_sha256": r["skills_catalog_sha256"],
            "updated_at": snapshot["scanned_at"],
            "issues": r["issues"],
        }
    payload = {
        **snapshot,
        "episodes": existing_eps,
    }
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return reg_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Gate 0: Live Series Skill-Catalog Scanner & Cross-Episode Quality Synchronizer")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", default=None, help="Sync & verify a single episode")
    parser.add_argument("--all-episodes", action="store_true", help="Sync & verify all canonical episodes in the series")
    parser.add_argument("--auto-refresh", action="store_true", default=True, help="Automatically refresh stale manifests when skills changed (default ON)")
    parser.add_argument("--check-only", action="store_true", help="Read-only check without modifying manifests or registry")
    parser.add_argument("--quiet", action="store_true", help="Print compact one-line summary for Flow CDP pre-flight hook")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    series_slug = cfg["active_series"]
    snapshot = compute_skills_catalog_snapshot(series_slug)

    if args.all_episodes:
        ledger_path = get_series_dir(series_slug) / ".harness" / "character_intro_ledger.json"
        if ledger_path.exists():
            target_eps = json.loads(ledger_path.read_text(encoding="utf-8"))["canonical_episode_order"]
        else:
            eps_root = get_series_dir(series_slug) / "episodes"
            target_eps = sorted(p.name for p in eps_root.iterdir() if p.is_dir()) if eps_root.exists() else []
    elif args.episode:
        target_eps = [args.episode]
    else:
        parser.error("Pass either --episode <ep_id> or --all-episodes")
        return

    results: List[Dict[str, Any]] = []
    for ep in target_eps:
        res = sync_episode_to_latest_skills(
            series_slug,
            ep,
            snapshot,
            auto_refresh=args.auto_refresh and not args.check_only,
            check_only=args.check_only,
        )
        results.append(res)

    if not args.check_only:
        _update_registry(series_slug, snapshot, results)

    failed = [r for r in results if r["status"] != "SYNCED"]
    short_sha = snapshot["skills_catalog_sha256"][:12]

    if args.quiet:
        if failed:
            for f in failed:
                print(f"[SKILL-SYNC GATE FAIL] {f['episode_id']}: {'; '.join(f['issues'])}")
            sys.exit(1)
        refreshed_cnt = sum(1 for r in results if r["refreshed"])
        tag = f"auto-refreshed={refreshed_cnt}" if refreshed_cnt else "up-to-date"
        print(
            f"Scanned {snapshot['shared_skills_count']} shared + {snapshot['series_skills_count']} series skills "
            f"(sha256={short_sha}) -> {len(results)}/{len(results)} SYNCED ({tag})"
        )
        return

    console.print(
        f"[bold cyan]🔄 Gate 0 Live Skill-Catalog Scan ({series_slug})[/bold cyan] | "
        f"shared=[green]{snapshot['shared_skills_count']}[/green] + series=[green]{snapshot['series_skills_count']}[/green] "
        f"= [bold]{snapshot['total_skills_count']}[/bold] active skills | sha256=[yellow]{short_sha}[/yellow]"
    )
    for r in results:
        mark = "[green]✔ SYNCED[/green]" if r["status"] == "SYNCED" else "[red]✘ OUT_OF_SYNC[/red]"
        ref_tag = " [cyan](auto-refreshed)[/cyan]" if r["refreshed"] else ""
        extra = f" | issues={r['issues']}" if r["issues"] else ""
        console.print(
            f"  {mark} {r['episode_id']:38s} | shots={r['shots']:2d} | maxW={r['max_consec_wide']} | nonWide={r['non_wide_pct']:5.1f}%{ref_tag}{extra}"
        )

    if failed:
        console.print(f"[bold red]✘ Gate 0 SKILLS_SYNC FAILED on {len(failed)}/{len(results)} episode(s).[/bold red]")
        sys.exit(1)
    console.print(f"[bold green]✔ Gate 0 SKILLS_SYNC_PASS: {len(results)}/{len(results)} episode(s) 100% synced to latest studio & series skills![/bold green]")


if __name__ == "__main__":
    main()
