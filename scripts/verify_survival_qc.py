"""
Reusable Multi-Mode QC Verifier for Zero Hour Survival (`scripts/verify_survival_qc.py`).

Modes:
  --mode phase1 : Validates all 16:9 beat plates (`renders/b*_start.png`) & `thumb_bg_*.png`
                  (existence, 16:9 aspect ratio, >=1280px width, Laplacian >=60, non-black,
                  zero bright white border bleed / thick dark pillarboxes).
  --mode phase2 : Validates all Flow (`*_raw.mp4`) & Wan 2.2 (`*_wan.mp4`) 16:9 clips
                  (>=1280x720, 16:9, dur>=3.5s, 3-frame brightness>10, min Laplacian>=60,
                  motion delta>0.35). Stamps VIDEO_QC_PASS on 100% pass.
  --mode master : Validates final `dist/<ep>_long_16x9.mp4`, `short1_9x16.mp4`, `short2_9x16.mp4`
                  (resolutions, yuv420p, Shorts <=59.0s, FFmpeg ebur128 LUFS in [-15.5, -13.0],
                  non-black frames at 10%/50%/90%). Stamps SCORED & PACKAGED on 100% pass.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

from scripts.media_utils import get_episode_dir, get_ffmpeg_bin

console = Console()


def stamp_gates(ep_dir: Path, new_gates: List[str]) -> None:
    ps_path = ep_dir / ".harness" / "pipeline_state.json"
    ps_path.parent.mkdir(parents=True, exist_ok=True)
    ps: Dict[str, Any] = {}
    if ps_path.exists():
        try:
            ps = json.loads(ps_path.read_text(encoding="utf-8"))
        except Exception:
            ps = {}
    gates = list(ps.get("episode_gates_passed") or [])
    for g in new_gates:
        if g not in gates:
            gates.append(g)
    ps["episode_gates_passed"] = gates
    ps["updated_at"] = datetime.now(timezone.utc).isoformat()
    ps_path.write_text(json.dumps(ps, indent=2, ensure_ascii=False), encoding="utf-8")


def run_phase1_qc(ep_dir: Path, plan: Dict[str, Any]) -> bool:
    renders_dir = ep_dir / "renders"
    beats = plan.get("beats") or []
    targets: List[Path] = []
    for bt in beats:
        if str(bt.get("visual_tier") or "") in ("flow_motion", "wan_local", "grid_parallax"):
            targets.append(renders_dir / f"{bt['beat_id']}_start.png")
    for tv in plan.get("titles_ab_test") or []:
        targets.append(renders_dir / f"thumb_bg_{tv['variant']}.png")

    failed: List[Tuple[str, List[str]]] = []
    sharps: List[float] = []
    for p in targets:
        issues: List[str] = []
        if not p.exists():
            failed.append((p.name, ["missing"]))
            continue
        img = cv2.imread(str(p))
        if img is None:
            failed.append((p.name, ["unreadable"]))
            continue
        h, w = img.shape[:2]
        ar = w / float(max(1, h))
        if w < 1280:
            issues.append(f"narrow:{w}")
        if not (1.74 <= ar <= 1.82):
            issues.append(f"bad_ar:{ar:.3f}")

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        mean_b = float(gray.mean())
        lap = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        sharps.append(lap)
        if mean_b <= 10.0:
            issues.append(f"dark:{mean_b:.1f}")
        if lap < 60.0:
            issues.append(f"soft:{lap:.1f}")

        # Outer 2px border-bleed detector (catches white 2x2 gutter lines & thick dark pillarboxes)
        strips = {
            "top": gray[:2, :],
            "bottom": gray[-2:, :],
            "left": gray[:, :2],
            "right": gray[:, -2:],
        }
        for side, strip in strips.items():
            sm, ss = float(strip.mean()), float(strip.std())
            if sm > 235.0 and ss < 12.0:
                issues.append(f"white_border_{side}:{sm:.0f}")
        # Thick dark pillarbox check (>= 8% width on left or right)
        pw = max(4, int(round(w * 0.08)))
        for side, blk in (("left", gray[:, :pw]), ("right", gray[:, -pw:])):
            if float(blk.mean()) < 14.0 and float(blk.std()) < 10.0:
                issues.append(f"dark_pillarbox_{side}")

        if issues:
            failed.append((p.name, issues))

    passed = len(targets) - len(failed)
    s_min = min(sharps) if sharps else 0.0
    s_med = statistics.median(sharps) if sharps else 0.0
    console.print(f"[bold cyan]Phase 1 Image QC:[/bold cyan] {passed}/{len(targets)} PASSED | Laplacian min={s_min:.1f}, med={s_med:.1f}")
    if failed:
        for fn, iss in failed:
            console.print(f"  [bold red]✘ {fn}: {iss}[/bold red]")
        return False
    console.print("[bold green]✔ PHASE 1 QC PASS (zero missing, zero border bleed, crisp 16:9 plates)[/bold green]")
    return True


def run_phase2_qc(ep_dir: Path, plan: Dict[str, Any]) -> bool:
    renders_dir = ep_dir / "renders"
    beats = plan.get("beats") or []
    targets: List[Tuple[str, str, Path]] = []
    for bt in beats:
        tier = str(bt.get("visual_tier") or "")
        if tier == "flow_motion":
            targets.append((bt["beat_id"], "flow", renders_dir / f"{bt['beat_id']}_raw.mp4"))
        elif tier == "wan_local":
            targets.append((bt["beat_id"], "wan", renders_dir / f"{bt['beat_id']}_wan.mp4"))

    failed: List[Tuple[str, List[str]]] = []
    sharps: List[float] = []
    motions: List[float] = []
    for bid, src, p in targets:
        issues: List[str] = []
        if not p.exists():
            failed.append((p.name, ["missing"]))
            continue
        cap = cv2.VideoCapture(str(p))
        if not cap.isOpened():
            failed.append((p.name, ["unopenable"]))
            continue
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        dur = (nf / fps) if fps > 0 else 0.0
        ar = (w / float(h)) if h > 0 else 0.0

        if w < 1280 or h < 720:
            issues.append(f"low_res:{w}x{h}")
        if not (1.75 <= ar <= 1.80):
            issues.append(f"bad_ar:{ar:.3f}")
        if dur < 3.5:
            issues.append(f"short_dur:{dur:.2f}s")

        grays = []
        for frac in (0.10, 0.50, 0.90):
            idx = min(max(0, nf - 1), max(0, int(nf * frac)))
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok or frame is None:
                issues.append(f"read_fail@{idx}")
                continue
            grays.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        cap.release()

        if len(grays) == 3:
            b_min = min(float(g.mean()) for g in grays)
            sh_list = [float(cv2.Laplacian(g, cv2.CV_64F).var()) for g in grays]
            s_min = min(sh_list)
            s_med = statistics.median(sh_list)
            motion = max(
                float(np.mean(cv2.absdiff(grays[1], grays[0]))),
                float(np.mean(cv2.absdiff(grays[2], grays[0]))),
            )
            sharps.append(s_med)
            motions.append(motion)
            if b_min <= 10.0:
                issues.append(f"dark:{b_min:.1f}")
            if s_min < 60.0:
                issues.append(f"soft:{s_min:.1f}")
            if motion <= 0.35:
                issues.append(f"frozen:{motion:.2f}")

        if issues:
            failed.append((p.name, issues))

    passed = len(targets) - len(failed)
    console.print(
        f"[bold cyan]Phase 2 Video QC:[/bold cyan] {passed}/{len(targets)} PASSED | "
        f"Sharp med={statistics.median(sharps) if sharps else 0:.1f} (min={min(sharps) if sharps else 0:.1f}) | "
        f"Motion min={min(motions) if motions else 0:.2f}"
    )
    if failed:
        for fn, iss in failed:
            console.print(f"  [bold red]✘ {fn}: {iss}[/bold red]")
        return False
    stamp_gates(ep_dir, ["VIDEO_QC_PASS"])
    console.print("[bold green]✔ PHASE 2 VIDEO_QC_PASS stamped into .harness/pipeline_state.json[/bold green]")
    return True


def _measure_lufs(ffmpeg: str, mp4_path: Path) -> float | None:
    res = subprocess.run(
        [ffmpeg, "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "ebur128=framelog=verbose", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    txt = (res.stderr or "") + "\n" + (res.stdout or "")
    matches = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", txt)
    return float(matches[-1]) if matches else None


def _probe_stream_info(ffmpeg: str, mp4_path: Path) -> Dict[str, Any]:
    res = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(mp4_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    txt = (res.stderr or "") + "\n" + (res.stdout or "")
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
    dur = (int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))) if m_dur else 0.0
    m_vid = re.search(r"Video:.*?\b(yuv420p|yuvj420p|yuv444p|yuv422p)\b.*?\b(\d{3,4})x(\d{3,4})\b", txt)
    if not m_vid:
        m_wh = re.search(r"Video:.*?\b(\d{3,4})x(\d{3,4})\b", txt)
        pix_fmt = "yuvj420p" if "yuvj420p" in txt else ("yuv420p" if "yuv420p" in txt else "unknown")
        w, h = (int(m_wh.group(1)), int(m_wh.group(2))) if m_wh else (0, 0)
    else:
        pix_fmt, w, h = m_vid.group(1), int(m_vid.group(2)), int(m_vid.group(3))
    return {"dur_sec": dur, "pix_fmt": pix_fmt, "w": w, "h": h}


def run_master_qc(ep_dir: Path, ep_id: str) -> bool:
    ffmpeg = get_ffmpeg_bin()
    dist_dir = ep_dir / "dist"
    failed: List[Tuple[str, List[str]]] = []

    # Static anti-debug-text guard on production 16:9 Remotion composition
    doc_tsx = Path(__file__).resolve().parent.parent / "remotion" / "compositions" / "SurvivalDocMaster16x9.tsx"
    if doc_tsx.exists():
        tsx_src = doc_tsx.read_text(encoding="utf-8")
        debug_hits = [tok for tok in (".visual_prompt", ".visual_tier.toUpperCase()") if tok in tsx_src]
        if debug_hits:
            console.print(f"  [bold red]✘ Debug text leak detected in {doc_tsx.name}: {debug_hits}[/bold red]")
            failed.append((doc_tsx.name, [f"debug_leak:{','.join(debug_hits)}"]))

    specs = [
        (dist_dir / f"{ep_id}_long_16x9.mp4", 1920, 1080, None),
        (dist_dir / f"{ep_id}_short1_9x16.mp4", 1080, 1920, 59.0),
        (dist_dir / f"{ep_id}_short2_9x16.mp4", 1080, 1920, 59.0),
    ]
    for p, exp_w, exp_h, max_dur in specs:
        issues: List[str] = []
        if not p.exists():
            failed.append((p.name, ["missing"]))
            continue
        info = _probe_stream_info(ffmpeg, p)
        if info["w"] != exp_w or info["h"] != exp_h:
            issues.append(f"res:{info['w']}x{info['h']}!={exp_w}x{exp_h}")
        if info["pix_fmt"] not in ("yuv420p", "yuvj420p"):
            issues.append(f"pix_fmt:{info['pix_fmt']}")
        if max_dur is not None and info["dur_sec"] > max_dur:
            issues.append(f"dur:{info['dur_sec']:.2f}s>{max_dur}s")
        if info["dur_sec"] < 5.0:
            issues.append(f"too_short:{info['dur_sec']:.2f}s")

        lufs = _measure_lufs(ffmpeg, p)
        if lufs is None or not (-15.5 <= lufs <= -13.0):
            issues.append(f"lufs:{lufs}")

        cap = cv2.VideoCapture(str(p))
        nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        b_mins = []
        for frac in (0.10, 0.50, 0.90):
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(max(0, nf - 1), int(nf * frac)))
            ok, fr = cap.read()
            if not ok or fr is None:
                issues.append(f"frame_fail@{frac}")
            else:
                b_mins.append(float(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).mean()))
        cap.release()
        if b_mins and min(b_mins) <= 8.0:
            issues.append(f"black_frame:{min(b_mins):.1f}")

        mb = p.stat().st_size / (1024 * 1024)
        status = "PASS" if not issues else f"FAIL({issues})"
        console.print(
            f"  • {p.name}: {info['w']}x{info['h']} | {info['pix_fmt']} | {info['dur_sec']:.2f}s | "
            f"{mb:.1f} MB | LUFS={lufs} | min_bright={min(b_mins) if b_mins else 0:.1f} -> {status}"
        )
        if issues:
            failed.append((p.name, issues))

    if failed:
        console.print("[bold red]✘ MASTER QC FAILED[/bold red]")
        return False
    stamp_gates(ep_dir, ["VIDEO_QC_PASS", "SCORED", "PACKAGED"])
    console.print("[bold green]✔ MASTER QC PASS — SCORED & PACKAGED stamped into .harness/pipeline_state.json[/bold green]")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-mode QC verifier for Zero Hour Survival episodes")
    parser.add_argument("--series", default="zero-hour-survival")
    parser.add_argument("--episode", required=True)
    parser.add_argument("--mode", choices=["phase1", "phase2", "master"], required=True)
    args = parser.parse_args()

    ep_dir = get_episode_dir(args.series, args.episode)
    plan = json.loads((ep_dir / "episode_plan.json").read_text(encoding="utf-8"))
    if args.mode == "phase1":
        ok = run_phase1_qc(ep_dir, plan)
    elif args.mode == "phase2":
        ok = run_phase2_qc(ep_dir, plan)
    else:
        ok = run_master_qc(ep_dir, args.episode)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
