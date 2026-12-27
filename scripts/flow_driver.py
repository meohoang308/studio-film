"""
Stage 4: Multi-Tab / Multi-Threaded Generative Video & Keyframe Driver (`flow_driver.py`).
Supports all 3 configurable engines in `config/studio.config.json`:
1. `google-flow-cdp` (Default): Connects over Chrome DevTools Protocol (`http://127.0.0.1:9222`)
   using a bounded parallel tab pool (`flow_cdp_parallel_tabs`) for Nano Banana Pro & Veo 3.1 First/Last Frame.
2. `gemini-api`: Calls official Google GenAI Imagen / Veo 3.1 endpoints asynchronously.
3. `animatic-3d` (Zero-credit fallback / Leica Reel): Multi-threaded OpenCV + FFmpeg miniature clay-shaded
   dolly/pan clip synthesizer from 3D start/end guides so full episodes render locally in seconds.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console
from rich.table import Table

from scripts.local_video_driver import (
    classify_hybrid_shot,
    run_local_comfy_wan22_stage,
)

from scripts.media_utils import (
    get_episode_dir,
    get_ffmpeg_bin,
    get_series_dir,
    load_studio_config,
)

console = Console()


async def is_cdp_reachable(cdp_url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            resp = await client.get(f"{cdp_url.rstrip('/')}/json/version")
            return resp.status_code == 200
    except Exception:
        return False


def stylize_animatic_keyframe_sync(
    guide_png: Path,
    room_anchor_png: Path,
    out_png: Path,
    shot: Dict[str, Any],
    frame_label: str,
) -> None:
    """
    Create a warm/cool clay-graded Animatic Keyframe from the 3D guide blended subtly with Room Anchor palette,
    preserving exact 3D Euclidean geometry and character dummy positions for zero-credit Leica Reels.
    """
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img = cv2.imread(str(guide_png))
    if img is None:
        raise RuntimeError(f"Missing 3D guide image: {guide_png}")

    h, w = img.shape[:2]
    # Apply subtle tactile clay bilateral smoothing + warm 3200K left / cool 5600K right practical lighting gradient
    clay = cv2.bilateralFilter(img, d=7, sigmaColor=35, sigmaSpace=35)
    x_norm = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    warm_tint = np.array([0.88, 0.98, 1.12], dtype=np.float32)  # BGR warm tungsten
    cool_tint = np.array([1.10, 1.01, 0.90], dtype=np.float32)  # BGR cool balcony daylight
    grad = warm_tint * (1.0 - x_norm) + cool_tint * x_norm

    # Vignette for 50mm / 35mm miniature lens feel
    yy, xx = np.ogrid[:h, :w]
    dist_sq = ((xx - w * 0.5) / (w * 0.65)) ** 2 + ((yy - h * 0.5) / (h * 0.65)) ** 2
    vignette = np.clip(1.0 - 0.22 * dist_sq, 0.72, 1.0)[:, :, None].astype(np.float32)

    styled = np.clip(clay.astype(np.float32) * grad * vignette, 0, 255).astype(np.uint8)

    # Stamp clean miniature slate badge in upper-left safe margin for animatic review
    badge = f"{shot['shot_id']} [{frame_label}] | {shot['camera_3d']['lens_mm']}mm | {shot['room_zone']}"
    cv2.rectangle(styled, (18, 16), (620, 54), (24, 24, 28), -1)
    cv2.putText(styled, badge, (28, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (235, 225, 205), 1, cv2.LINE_AA)

    cv2.imwrite(str(out_png), styled)


def render_animatic_clip_sync(
    start_png: Path,
    end_png: Path,
    out_mp4: Path,
    duration_sec: int,
    fps: int = 24,
) -> None:
    """
    Interpolate smoothly at 24fps from Start Keyframe to End Keyframe (simulating Veo 3.1 First & Last Frame)
    and encode clean H.264 MP4 via portable FFmpeg.
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    img_a = cv2.imread(str(start_png)).astype(np.float32)
    img_b = cv2.imread(str(end_png)).astype(np.float32)
    h, w = img_a.shape[:2]
    total_frames = duration_sec * fps

    ffmpeg = get_ffmpeg_bin()
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{w}x{h}",
        "-pix_fmt",
        "bgr24",
        "-r",
        str(fps),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    for f_idx in range(total_frames):
        alpha = f_idx / max(1, total_frames - 1)
        # Smoothstep easing matching stop-motion anticipation & settle
        smooth_a = alpha * alpha * (3.0 - 2.0 * alpha)
        frame = (img_a * (1.0 - smooth_a) + img_b * smooth_a).astype(np.uint8)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg animatic clip encode failed for {out_mp4}")


async def run_google_flow_cdp_stage(
    cdp_url: str,
    parallel_tabs: int,
    shots: List[Dict[str, Any]],
    ep_dir: Path,
    sdir: Path,
    stage: str,
    only_shots: Optional[List[str]] = None,
    force: bool = False,
    grid_mode: str = "auto",
) -> None:
    """
    Delegates directly to `scripts/flow_browser_zero_token.mjs` over Chrome CDP port 9222
    using the dedicated isolated profile in `scripts\\open_chrome_flow.cmd`
    (`--remote-debugging-port=9222 --user-data-dir="%LOCALAPPDATA%\\Google\\Chrome-Flow-Studio"`),
    avoiding all Chrome 136+/140+ "Allow remote debugging" popups and consuming 0 LLM tokens.
    """
    phase = "images" if stage == "keyframes" else "videos"
    script_mjs = Path(__file__).resolve().parent / "flow_browser_zero_token.mjs"
    cmd = [
        "node",
        str(script_mjs),
        "--series",
        sdir.name,
        "--episode",
        ep_dir.name,
        "--phase",
        phase,
    ]
    if phase == "images" and grid_mode:
        cmd.extend(["--grid-mode", grid_mode])
    if only_shots:
        cmd.extend(["--only", ",".join(only_shots)])
    if force:
        cmd.append("--force")
    env = dict(os.environ)
    env["FLOW_CDP_URL"] = cdp_url
    res = await asyncio.to_thread(subprocess.run, cmd, env=env)
    if res.returncode != 0:
        raise RuntimeError(f"flow_browser_zero_token.mjs ({phase}) exited with code {res.returncode}")

    for shot in shots:
        sid = shot["shot_id"]
        if stage == "keyframes":
            kf = ep_dir / "renders" / f"{sid}_start.png"
            if kf.exists():
                shot.setdefault("artifacts", {})["keyframe_start_png"] = f"renders/{sid}_start.png"
                shot["artifacts"]["keyframe_end_png"] = f"renders/{sid}_start.png"
        else:
            mp4 = ep_dir / "renders" / f"{sid}_raw.mp4"
            if mp4.exists():
                shot.setdefault("artifacts", {})["raw_video_mp4"] = f"renders/{sid}_raw.mp4"


async def run_gemini_api_stage(
    api_opts: Dict[str, Any],
    workers: int,
    shots: List[Dict[str, Any]],
    ep_dir: Path,
    stage: str,
) -> None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError("GEMINI_API_KEY not configured for gemini-api fallback")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    sem = asyncio.Semaphore(workers)
    renders_dir = ep_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    async def process_one(shot: Dict[str, Any]) -> None:
        async with sem:
            shot_id = shot["shot_id"]
            if stage == "keyframes":
                for kind, pkey, out_name in [
                    ("start", "nano_banana_start_prompt", f"{shot_id}_start.png"),
                    ("end", "nano_banana_end_prompt", f"{shot_id}_end.png"),
                ]:
                    res = await asyncio.to_thread(
                        client.models.generate_images,
                        model=api_opts["image_model"],
                        prompt=shot["prompts"][pkey],
                        config=types.GenerateImagesConfig(number_of_images=1, aspect_ratio="16:9"),
                    )
                    out_p = renders_dir / out_name
                    out_p.write_bytes(res.generated_images[0].image.image_bytes)
                shot["artifacts"]["keyframe_start_png"] = f"renders/{shot_id}_start.png"
                shot["artifacts"]["keyframe_end_png"] = f"renders/{shot_id}_end.png"
            else:
                raise RuntimeError("Veo 3.1 API polling delegated or fallback to animatic-3d")

    await asyncio.gather(*(process_one(s) for s in shots))


def run_animatic_3d_stage_parallel(
    workers: int,
    shots: List[Dict[str, Any]],
    ep_dir: Path,
    sdir: Path,
    stage: str,
    fps: int = 24,
) -> None:
    renders_dir = ep_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    def _job(shot: Dict[str, Any]) -> str:
        shot_id = shot["shot_id"]
        anchor_png = sdir / "assets" / "room_anchors" / f"{shot['room_anchor_id']}.png"
        if stage == "keyframes":
            s_out = renders_dir / f"{shot_id}_start.png"
            e_out = renders_dir / f"{shot_id}_end.png"
            stylize_animatic_keyframe_sync(
                ep_dir / shot["artifacts"]["guide_start_png"], anchor_png, s_out, shot, "START"
            )
            stylize_animatic_keyframe_sync(
                ep_dir / shot["artifacts"]["guide_end_png"], anchor_png, e_out, shot, "END"
            )
            shot["artifacts"]["keyframe_start_png"] = f"renders/{s_out.name}"
            shot["artifacts"]["keyframe_end_png"] = f"renders/{e_out.name}"
            return f"{shot_id}: keyframes ready"
        else:
            out_mp4 = renders_dir / f"{shot_id}_raw.mp4"
            render_animatic_clip_sync(
                ep_dir / shot["artifacts"]["keyframe_start_png"],
                ep_dir / shot["artifacts"]["keyframe_end_png"],
                out_mp4,
                int(shot["duration_sec"]),
                fps=fps,
            )
            shot["artifacts"]["raw_video_mp4"] = f"renders/{out_mp4.name}"
            return f"{shot_id}: {shot['duration_sec']}s clip ready"

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(_job, shots))


async def orchestrate_flow_stage(
    series_slug: str,
    episode_id: str,
    stage: str,
    override_provider: str | None,
    strict_provider: bool,
    only_shots_arg: str | None = None,
    force: bool = False,
    dry_run: bool = False,
    grid_mode: str = "auto",
) -> None:
    cfg = load_studio_config(series_slug)
    sdir = get_series_dir(series_slug)
    ep_dir = get_episode_dir(series_slug, episode_id)
    sb_path = ep_dir / "compiled_storyboard.json"
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    only_set = {s.strip() for s in only_shots_arg.split(",") if s.strip()} if only_shots_arg else None
    only_list = [s["shot_id"] for s in sb["shots"] if s["shot_id"] in only_set] if only_set else None

    vid_cfg = cfg["providers"]["video_image"]
    chain = [override_provider] if override_provider else list(vid_cfg["fallback_chain"])
    default_p = vid_cfg["default"]
    if not override_provider and default_p in chain:
        chain.remove(default_p)
        chain.insert(0, default_p)
    if strict_provider and chain:
        chain = [chain[0]]

    conc = cfg["concurrency"]
    fps = int(cfg["video_standards"].get("fps", 24))
    chosen = None

    for prov in chain:
        try:
            if prov == "google-flow-cdp":
                flow_opts = vid_cfg["options"]["google-flow-cdp"]
                cdp_url = os.getenv("FLOW_CDP_URL") or flow_opts["cdp_url"]
                if dry_run:
                    console.print(f"[cyan]🧪 Dry-run google-flow-cdp ({stage}): {len(only_list or sb['shots'])} shots[/cyan]")
                    chosen = "google-flow-cdp"
                    break
                if not await is_cdp_reachable(cdp_url) and not flow_opts.get("auto_launch_isolated_chrome", True):
                    raise RuntimeError(f"Chrome CDP port not open at {cdp_url}; run scripts\\open_chrome_flow.cmd")
                await run_google_flow_cdp_stage(
                    cdp_url,
                    int(conc.get("flow_cdp_parallel_tabs", 2)),
                    sb["shots"],
                    ep_dir,
                    sdir,
                    stage,
                    only_shots=only_list,
                    force=force,
                    grid_mode=grid_mode,
                )
                chosen = "google-flow-cdp"
                break
            elif prov == "local-comfy-wan22":
                wan_opts = vid_cfg["options"]["local-comfy-wan22"]
                if stage == "keyframes":
                    renders_dir = ep_dir / "renders"
                    target_shots = [s for s in sb["shots"] if not only_set or s["shot_id"] in only_set]
                    missing = [s["shot_id"] for s in target_shots if not (renders_dir / f"{s['shot_id']}_start.png").exists()]
                    if missing and wan_opts.get("keyframes_delegate") == "google-flow-cdp" and not dry_run:
                        flow_opts = vid_cfg["options"]["google-flow-cdp"]
                        cdp_url = os.getenv("FLOW_CDP_URL") or flow_opts["cdp_url"]
                        await run_google_flow_cdp_stage(
                            cdp_url,
                            int(conc.get("flow_cdp_parallel_tabs", 2)),
                            sb["shots"],
                            ep_dir,
                            sdir,
                            stage,
                            only_shots=only_list,
                            force=force,
                            grid_mode=grid_mode,
                        )
                        chosen = "local-comfy-wan22 (keyframes via google-flow-cdp)"
                        break
                await asyncio.to_thread(
                    run_local_comfy_wan22_stage,
                    wan_opts,
                    sb["shots"],
                    ep_dir,
                    sdir,
                    stage,
                    only_shots=only_set,
                    force=force,
                    dry_run=dry_run,
                )
                chosen = "local-comfy-wan22"
                break
            elif prov == "hybrid-local-omni":
                hybrid_opts = vid_cfg["options"]["hybrid-local-omni"]
                if stage == "keyframes":
                    kf_prov = hybrid_opts.get("keyframes_provider", "google-flow-cdp")
                    if dry_run:
                        console.print(f"[cyan]🧪 Dry-run hybrid-local-omni keyframes -> {kf_prov}[/cyan]")
                        chosen = f"hybrid-local-omni ({kf_prov})"
                        break
                    flow_opts = vid_cfg["options"][kf_prov]
                    cdp_url = os.getenv("FLOW_CDP_URL") or flow_opts["cdp_url"]
                    await run_google_flow_cdp_stage(
                        cdp_url,
                        int(conc.get("flow_cdp_parallel_tabs", 2)),
                        sb["shots"],
                        ep_dir,
                        sdir,
                        stage,
                        only_shots=only_list,
                        force=force,
                        grid_mode=grid_mode,
                    )
                    chosen = "hybrid-local-omni"
                    break

                target_shots = [s for s in sb["shots"] if not only_set or s["shot_id"] in only_set]
                local_ids: List[str] = []
                omni_ids: List[str] = []
                route_tbl = Table(title=f"🔀 Hybrid Local + Omni Routing ({episode_id})")
                route_tbl.add_column("Shot", style="cyan")
                route_tbl.add_column("Provider", style="bold")
                route_tbl.add_column("Reason", style="dim")

                for shot in target_shots:
                    target_prov, reason = classify_hybrid_shot(shot, hybrid_opts)
                    sid = shot["shot_id"]
                    if target_prov == "local-comfy-wan22":
                        local_ids.append(sid)
                        route_tbl.add_row(sid, "[green]local-comfy-wan22 ($0)[/green]", reason)
                    else:
                        omni_ids.append(sid)
                        route_tbl.add_row(sid, "[magenta]google-flow-cdp (Omni)[/magenta]", reason)

                console.print(route_tbl)
                total_t = max(1, len(target_shots))
                saved_pct = (len(local_ids) / float(total_t)) * 100.0
                console.print(
                    f"[bold cyan]📊 Hybrid Split:[/bold cyan] {len(local_ids)}/{len(target_shots)} local Wan 2.2 ({saved_pct:.1f}% Omni credit saved) | "
                    f"{len(omni_ids)}/{len(target_shots)} Omni Hero shots"
                )

                if local_ids:
                    await asyncio.to_thread(
                        run_local_comfy_wan22_stage,
                        vid_cfg["options"]["local-comfy-wan22"],
                        sb["shots"],
                        ep_dir,
                        sdir,
                        stage,
                        only_shots=set(local_ids),
                        force=force,
                        dry_run=dry_run,
                    )
                if omni_ids:
                    if dry_run:
                        console.print(f"[magenta]🧪 Dry-run Omni subset (--only): {','.join(omni_ids)}[/magenta]")
                    else:
                        flow_opts = vid_cfg["options"]["google-flow-cdp"]
                        cdp_url = os.getenv("FLOW_CDP_URL") or flow_opts["cdp_url"]
                        await run_google_flow_cdp_stage(
                            cdp_url,
                            int(conc.get("flow_cdp_parallel_tabs", 2)),
                            sb["shots"],
                            ep_dir,
                            sdir,
                            stage,
                            only_shots=omni_ids,
                            force=force,
                        )
                chosen = "hybrid-local-omni"
                break
            elif prov == "gemini-api":
                await run_gemini_api_stage(
                    vid_cfg["options"]["gemini-api"],
                    int(conc.get("vision_qc_async_workers", 6)),
                    sb["shots"],
                    ep_dir,
                    stage,
                )
                chosen = "gemini-api"
                break
            elif prov == "animatic-3d":
                await asyncio.to_thread(
                    run_animatic_3d_stage_parallel,
                    int(conc.get("cv_process_pool_workers", 6)),
                    sb["shots"],
                    ep_dir,
                    sdir,
                    stage,
                    fps,
                )
                chosen = "animatic-3d"
                break
        except Exception as exc:
            if strict_provider:
                raise
            console.print(f"[yellow]⚠ Provider '{prov}' unavailable ({exc}); cascading to next fallback...[/yellow]")

    if not chosen:
        raise RuntimeError(f"All video/image providers failed for stage '{stage}'")

    if not dry_run:
        sb_path.write_text(json.dumps(sb, indent=2, ensure_ascii=False), encoding="utf-8")
    console.print(
        f"[bold green]✔ Stage 4 ({stage}) completed across {len(only_list or sb['shots'])} shots via provider '{chosen}'[/bold green]"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-threaded Google Flow CDP / Local Wan 2.2 / Hybrid / Gemini / 3D Animatic Driver")
    parser.add_argument("--series", default=None)
    parser.add_argument("--episode", required=True)
    parser.add_argument("--stage", choices=["keyframes", "veo"], required=True)
    parser.add_argument(
        "--provider",
        default=None,
        choices=["google-flow-cdp", "local-comfy-wan22", "hybrid-local-omni", "gemini-api", "animatic-3d"],
    )
    parser.add_argument("--only", default=None, help="Comma-separated shot IDs")
    parser.add_argument("--grid-mode", choices=["auto", "hybrid", "solo"], default="solo", help="Phase 1 image batching mode when using google-flow-cdp (default 'solo')")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--strict-provider", action="store_true")
    args = parser.parse_args()

    cfg = load_studio_config(args.series)
    asyncio.run(
        orchestrate_flow_stage(
            cfg["active_series"],
            args.episode,
            args.stage,
            args.provider,
            args.strict_provider,
            only_shots_arg=args.only,
            force=args.force,
            dry_run=args.dry_run,
            grid_mode=args.grid_mode,
        )
    )


if __name__ == "__main__":
    main()
