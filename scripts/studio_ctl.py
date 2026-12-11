"""
Central Studio Control CLI (`studio_ctl.py`):
- Manage multiple isolated series folders (`series/<slug>/`)
- Switch active series & sync `.agents/skills.json` so series-specific skills load automatically
- Lock canonical 3D world & character SHA-256 (`lock-world`)
- Crystallize bug fixes into shared or series-specific skills (`crystallize-skill`)
- Inspect studio provider defaults, concurrency settings, and episode gate status (`status`)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.table import Table

from scripts.local_video_driver import check_local_wan22_setup
from scripts.media_utils import (
    WORKSPACE_ROOT,
    compute_world_lock_hash,
    get_ffmpeg_bin,
    get_series_dir,
    load_studio_config,
)

console = Console()


def sync_skills_json(active_series: str) -> None:
    """Ensure .agents/skills.json mounts shared skills + active series's dedicated skills."""
    skills_json_path = WORKSPACE_ROOT / ".agents" / "skills.json"
    entries = [{"path": ".agents/skills"}]
    series_skills_rel = f"series/{active_series}/.agents/skills"
    if (WORKSPACE_ROOT / series_skills_rel).exists():
        entries.append({"path": series_skills_rel})
    skills_json_path.write_text(json.dumps({"entries": entries}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_status(args: argparse.Namespace) -> None:
    cfg = load_studio_config(args.series)
    active = cfg["active_series"]
    sdir = get_series_dir(active)

    table = Table(title=f"🎬 Studio Status — Active Series: [bold cyan]{active}[/bold cyan]")
    table.add_column("Component", style="bold")
    table.add_column("Active Setting / Value", style="green")
    table.add_column("Fallback / Details", style="dim")

    provs = cfg["providers"]
    table.add_row(
        "Video & Image Engine",
        provs["video_image"]["default"],
        " -> ".join(provs["video_image"]["fallback_chain"]),
    )
    flow_opts = provs["video_image"].get("options", {}).get("google-flow-cdp", {})
    table.add_row(
        "Keyframe Image Model",
        str(flow_opts.get("keyframe_model", "nano-banana-pro")),
        f"fallback: {flow_opts.get('keyframe_model_fallback', 'nano-banana-pro')} | allowed: {', '.join(flow_opts.get('allowed_keyframe_models', ['nano-banana-3', 'nano-banana-pro', 'nano-banana-2']))}",
    )
    dl_ord = flow_opts.get("video_download_resolution_order", ["1080p", "720p"])
    dl_pair = "/".join(dl_ord[:2]) if len(dl_ord) >= 2 else "/".join(dl_ord)
    table.add_row(
        "Omni Video Pipeline",
        f"{flow_opts.get('video_generation_resolution', '360p')} -> {dl_pair}",
        f"forbid_paid_upscale={flow_opts.get('forbid_paid_upscale', True)} | timeout={int(flow_opts.get('video_upscale_download_timeout_ms', 150000))//1000}s",
    )
    wan_opts = provs["video_image"].get("options", {}).get("local-comfy-wan22")
    if wan_opts:
        wrep = check_local_wan22_setup(wan_opts)
        srv_lbl = "ONLINE" if wrep["comfy_online"] else "OFFLINE"
        table.add_row(
            "Local Wan 2.2 (PA1)",
            f"{srv_lbl} ({wrep['models_present']}/{wrep['models_total']} models)",
            f"Root={wrep['comfy_root']} | Available: google-flow-cdp, local-comfy-wan22, hybrid-local-omni, animatic-3d",
        )
    table.add_row(
        "Voice TTS Engine",
        provs["tts"]["default"],
        " -> ".join(provs["tts"]["fallback_chain"]),
    )
    table.add_row(
        "Music & Foley Engine",
        provs["music_sfx"]["default"],
        " -> ".join(provs["music_sfx"]["fallback_chain"]),
    )
    table.add_row(
        "Vision QC Engine",
        provs["vision_qc"]["default"],
        " -> ".join(provs["vision_qc"]["fallback_chain"]),
    )
    conc = cfg["concurrency"]
    table.add_row(
        "Multi-Threading Pool",
        f"TTS={conc['tts_async_workers']} | 3D={conc['threejs_browser_tabs']} tabs | CDP={conc['flow_cdp_parallel_tabs']} tabs | CV={conc['cv_process_pool_workers']}",
        f"Remotion={conc['remotion_concurrency']} | Parallel YT Pack={conc['parallel_youtube_deliverables']}",
    )
    table.add_row("Portable FFmpeg", Path(get_ffmpeg_bin()).name, get_ffmpeg_bin())

    shared_skills = sorted(p.name for p in (WORKSPACE_ROOT / ".agents" / "skills").iterdir() if p.is_dir())
    series_skills_dir = sdir / ".agents" / "skills"
    series_skills = (
        sorted(p.name for p in series_skills_dir.iterdir() if p.is_dir()) if series_skills_dir.exists() else []
    )
    table.add_row("Shared Core Skills", f"{len(shared_skills)} skills", ", ".join(shared_skills))
    table.add_row(f"Series Skills ({active})", f"{len(series_skills)} skills", ", ".join(series_skills) or "(none)")

    lock_path = sdir / ".harness" / "lock.json"
    if lock_path.exists():
        ldata = json.loads(lock_path.read_text(encoding="utf-8"))
        cur_hash = compute_world_lock_hash(active)
        match_str = "LOCKED & VERIFIED" if ldata.get("world_lock_sha256") == cur_hash else "DRIFT DETECTED!"
        table.add_row("3D World Hash Lock", match_str, cur_hash[:16] + "...")

    console.print(table)

    ep_root = sdir / "episodes"
    if ep_root.exists():
        for ep_dir in sorted(p for p in ep_root.iterdir() if p.is_dir()):
            st_file = ep_dir / ".harness" / "pipeline_state.json"
            if st_file.exists():
                st = json.loads(st_file.read_text(encoding="utf-8"))
                shots = st.get("shots", {})
                statuses: dict[str, int] = {}
                for s in shots.values():
                    statuses[s["status"]] = statuses.get(s["status"], 0) + 1
                console.print(
                    f"  📁 Episode [bold]{ep_dir.name}[/bold]: Gates={st.get('episode_gates_passed', [])} | Shots={statuses}"
                )


def cmd_lock_world(args: argparse.Namespace) -> None:
    cfg = load_studio_config(args.series)
    active = cfg["active_series"]
    sdir = get_series_dir(active)
    hdir = sdir / ".harness"
    hdir.mkdir(parents=True, exist_ok=True)
    digest = compute_world_lock_hash(active)
    lock_payload = {
        "series_slug": active,
        "world_lock_sha256": digest,
        "locked_at": datetime.now(timezone.utc).isoformat(),
    }
    (hdir / "lock.json").write_text(json.dumps(lock_payload, indent=2), encoding="utf-8")
    console.print(f"[green]✔ Locked 3D World & Character Roster for '{active}': {digest}[/green]")


def cmd_switch_series(args: argparse.Namespace) -> None:
    slug = args.slug.strip().lower()
    sdir = get_series_dir(slug)
    if not sdir.exists():
        console.print(f"[red]✘ Series folder not found: {sdir}. Create it first with 'new-series'.[/red]")
        sys.exit(1)
    cfg_path = WORKSPACE_ROOT / "config" / "studio.config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["active_series"] = slug
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    sync_skills_json(slug)
    console.print(f"[green]✔ Switched active series to '{slug}' and synced .agents/skills.json[/green]")


def cmd_new_series(args: argparse.Namespace) -> None:
    slug = re.sub(r"[^a-z0-9-]+", "-", args.slug.strip().lower()).strip("-")
    sdir = get_series_dir(slug)
    if sdir.exists():
        console.print(f"[yellow]Series '{slug}' already exists at {sdir}[/yellow]")
        return

    for sub in [
        ".agents/skills",
        ".harness",
        "assets/world_3d",
        "assets/characters",
        "assets/props",
        "assets/room_anchors",
        "assets/audio_bank",
        "episodes",
    ]:
        (sdir / sub).mkdir(parents=True, exist_ok=True)

    series_cfg = {
        "series_slug": slug,
        "title_vi": args.title,
        "visual_style": "3D Matte-Clay Stop-Motion Miniature",
        "target_episode_duration_sec": [180, 240],
        "providers_override": {},
    }
    (sdir / "series.config.json").write_text(json.dumps(series_cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    (sdir / ".harness" / "clue_ledger.json").write_text(
        json.dumps({"series_slug": slug, "clues": []}, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (sdir / ".harness" / "lessons.md").write_text(f"# Series Lessons — {args.title} (`{slug}`)\n\n", encoding="utf-8")
    (sdir / "AGENTS.md").write_text(
        f"# Series Rules — {args.title} (`{slug}`)\n\n"
        f"- Dedicated skills for this series live in `series/{slug}/.agents/skills/`.\n"
        f"- Canonical 3D world and character roster live in `series/{slug}/assets/`.\n"
        f"- Series-specific bug fixes MUST be crystallized with `--scope series --series {slug}`.\n",
        encoding="utf-8",
    )
    console.print(f"[green]✔ Initialized isolated series workspace at {sdir}[/green]")


def cmd_crystallize_skill(args: argparse.Namespace) -> None:
    """Requirement #7: Deterministically package a solved bug into a reusable Shared or Series skill."""
    cfg = load_studio_config(args.series)
    active = cfg["active_series"]
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", args.name.strip().lower()).strip("-")

    if args.scope == "shared":
        prefix = "" if clean_slug.startswith("learned-") else "learned-"
        skill_name = f"{prefix}{clean_slug}"
        target_dir = WORKSPACE_ROOT / ".agents" / "skills" / skill_name
        lessons_path = WORKSPACE_ROOT / ".harness" / "lessons.md"
    else:
        prefix = "" if clean_slug.startswith(f"{active}-") or clean_slug.startswith("series-learned-") else "series-learned-"
        skill_name = f"{prefix}{clean_slug}"
        target_dir = get_series_dir(active) / ".agents" / "skills" / skill_name
        lessons_path = get_series_dir(active) / ".harness" / "lessons.md"

    target_dir.mkdir(parents=True, exist_ok=True)
    steps_formatted = "\n".join(f"- {s.strip()}" for s in args.fix_steps.split("||") if s.strip())
    verify_block = f"\n## Verification Command\n```powershell\n{args.verify_cmd}\n```\n" if args.verify_cmd else ""

    skill_md = (
        f"---\n"
        f"name: {skill_name}\n"
        f"description: >-\n"
        f"  {args.description.strip()}\n"
        f"---\n\n"
        f"# Kaizen Prevention Skill: `{skill_name}`\n\n"
        f"## Observed Symptom\n{args.symptom.strip()}\n\n"
        f"## Verified Root Cause\n{args.root_cause.strip()}\n\n"
        f"## Mandatory Prevention & Fix Rules\n{steps_formatted}\n"
        f"{verify_block}"
    )
    (target_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lesson_entry = (
        f"\n- **[{now_str} | {skill_name}]** ({args.scope})\n"
        f"  - *Symptom*: {args.symptom.strip()}\n"
        f"  - *Root Cause*: {args.root_cause.strip()}\n"
        f"  - *Crystallized Skill*: `{target_dir.relative_to(WORKSPACE_ROOT).as_posix()}/SKILL.md`\n"
    )
    lessons_path.parent.mkdir(parents=True, exist_ok=True)
    with lessons_path.open("a", encoding="utf-8") as f:
        f.write(lesson_entry)

    sync_skills_json(active)
    console.print(f"[bold green]✔ Crystallized '{skill_name}' ({args.scope}) -> {target_dir / 'SKILL.md'}[/bold green]")


def cmd_switch_provider(args: argparse.Namespace) -> None:
    """Switch active video_image provider globally or per-series while leaving all provider option blocks intact."""
    provider = args.provider
    if args.scope == "series":
        cfg = load_studio_config(args.series)
        slug = cfg["active_series"]
        scfg_path = get_series_dir(slug) / "series.config.json"
        if not scfg_path.exists():
            console.print(f"[red]✘ Series config not found: {scfg_path}[/red]")
            sys.exit(1)
        scfg = json.loads(scfg_path.read_text(encoding="utf-8"))
        overrides = scfg.setdefault("providers_override", {})
        if args.clear_series_override:
            overrides.pop("video_image", None)
            scfg_path.write_text(json.dumps(scfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            console.print(f"[green]✔ Cleared series '{slug}' video_image override (inherits studio.config.json)[/green]")
            return
        overrides["video_image"] = {"default": provider}
        scfg_path.write_text(json.dumps(scfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        console.print(f"[green]✔ Series '{slug}' video_image provider set to '{provider}'[/green]")
        return

    cfg_path = WORKSPACE_ROOT / "config" / "studio.config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["providers"]["video_image"]["default"] = provider
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    console.print(f"[green]✔ Global studio video_image default switched to '{provider}' (Omni config untouched)[/green]")


def cmd_switch_image_model(args: argparse.Namespace) -> None:
    """Switch active Google Flow Phase 1 keyframe_model in studio.config.json."""
    cfg_path = WORKSPACE_ROOT / "config" / "studio.config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    flow_opts = cfg["providers"]["video_image"]["options"]["google-flow-cdp"]
    flow_opts["keyframe_model"] = args.model
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    console.print(
        f"[green]✔ Google Flow keyframe_model switched to '{args.model}' "
        f"(fallback: {flow_opts.get('keyframe_model_fallback', 'nano-banana-pro')})[/green]"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="3D Claymation Studio Control CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_status = sub.add_parser("status", help="Show active config, skills, concurrency, and episode gates")
    p_status.add_argument("--series", default=None)
    p_status.set_defaults(func=cmd_status)

    p_lock = sub.add_parser("lock-world", help="Compute and save SHA-256 lock for 3D room & character roster")
    p_lock.add_argument("--series", default=None)
    p_lock.add_argument("--force", action="store_true", help="Confirm intentional world/roster update")
    p_lock.set_defaults(func=cmd_lock_world)

    p_switch = sub.add_parser("switch-series", help="Switch active series and update .agents/skills.json")
    p_switch.add_argument("slug")
    p_switch.set_defaults(func=cmd_switch_series)

    p_new = sub.add_parser("new-series", help="Create a new isolated series directory structure")
    p_new.add_argument("slug")
    p_new.add_argument("--title", required=True)
    p_new.set_defaults(func=cmd_new_series)

    p_crys = sub.add_parser("crystallize-skill", help="Package a solved bug into a shared or series skill")
    p_crys.add_argument("--scope", choices=["shared", "series"], required=True)
    p_crys.add_argument("--series", default=None)
    p_crys.add_argument("--name", required=True)
    p_crys.add_argument("--description", required=True)
    p_crys.add_argument("--symptom", required=True)
    p_crys.add_argument("--root-cause", required=True)
    p_crys.add_argument("--fix-steps", required=True, help="Steps separated by '||'")
    p_crys.add_argument("--verify-cmd", default="")
    p_crys.set_defaults(func=cmd_crystallize_skill)

    p_switch_prov = sub.add_parser("switch-provider", help="Toggle video_image default between Omni, Local Wan 2.2, and Hybrid")
    p_switch_prov.add_argument(
        "provider",
        choices=["google-flow-cdp", "local-comfy-wan22", "hybrid-local-omni", "animatic-3d"],
    )
    p_switch_prov.add_argument("--scope", choices=["global", "series"], default="global")
    p_switch_prov.add_argument("--series", default=None)
    p_switch_prov.add_argument("--clear-series-override", action="store_true")
    p_switch_prov.set_defaults(func=cmd_switch_provider)

    p_switch_img = sub.add_parser("switch-image-model", help="Switch Google Flow keyframe_model (nano-banana-3 / nano-banana-pro / nano-banana-2)")
    p_switch_img.add_argument(
        "model",
        choices=["nano-banana-3", "nano-banana-pro", "nano-banana-2"],
    )
    p_switch_img.set_defaults(func=cmd_switch_image_model)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
