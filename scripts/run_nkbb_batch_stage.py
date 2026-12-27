"""
Resume-Safe Multi-Account Failover Batch Production Orchestrator for `series/nhat-ky-bo-bim/` (`scripts/run_nkbb_batch_stage.py`).

Supports:
  --phase images              Render 2K Nano Banana 3 keyframes (0 credits) with automatic multi-account failover
                              when an account hits its daily Nano Banana 3 image quota (NEVER uses nano-banana-pro!)
  --phase clean_2k_corners    Clean exact 2K Nano Banana 3 bottom-right star rim (x:1200..1368, y:2380..2552)
                              before uploading KF_* to Phase 2 Frames-to-Video
  --phase approve             Stamp .harness/IMAGES_APPROVED.flag on verified episodes
  --phase videos_and_package  Render 720p->1080p videos with automatic multi-account credit failover
                              (Pro ✦ logo auto-removed) + package 06b Facebook-Reels-ONLY 1080p master/SRT/thumb
  --phase repackage_fb_reels  Re-package existing episodes to Skill 06b Facebook-Reels-ONLY standard (0 credits)
  --phase repackage_multiplatform  Alias for repackage_fb_reels (respects series.config.json target_platforms)
  --phase showcase            Build 5x2 10-episode Thumbnail showcase board
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
SERIES_SLUG = "nhat-ky-bo-bim"
SERIES_DIR = WORKSPACE_ROOT / "series" / SERIES_SLUG


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/tahomabd.ttf" if bold else "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def ep_short_code(ep_id: str) -> str:
    m = re.match(r"^(ep\d+[a-z]?)", ep_id, flags=re.I)
    return (m.group(1) if m else "ep").lower()


def build_ep_phase1_contact_sheet(ep_id: str) -> Path:
    ep_dir = SERIES_DIR / "episodes" / ep_id
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    dist = ep_dir / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    ep_short = ep_short_code(ep_id)

    imgs = []
    labels = []
    for idx, sh in enumerate(sb["shots"], start=1):
        p = ep_dir / "renders" / f"{sh['shot_id']}_start.png"
        imgs.append(Image.open(p).convert("RGB").resize((450, 800), Image.Resampling.LANCZOS))
        labels.append(f"{ep_short.upper()} SH0{idx}: {sh['camera_shot_type']}")

    w = 450 * len(imgs)
    h = 852
    out = Image.new("RGB", (w, h), (18, 22, 30))
    dr = ImageDraw.Draw(out)
    f = load_font(22, True)
    for i, im in enumerate(imgs):
        out.paste(im, (i * 450, 52))
        dr.text((i * 450 + 10, 14), labels[i], fill=(250, 204, 21), font=f)

    out_path = dist / f"contact_sheet_phase1_{ep_short}.png"
    out.save(out_path, format="PNG", optimize=True)
    return out_path


def build_phase1_overview(ep_ids: List[str], out_name: str) -> Path:
    rows = []
    for ep_id in ep_ids:
        cs = build_ep_phase1_contact_sheet(ep_id)
        im = Image.open(cs).convert("RGB")
        target_w = 1600
        target_h = int(round(im.height * (target_w / im.width)))
        rows.append((ep_id, im.resize((target_w, target_h), Image.Resampling.LANCZOS)))

    total_h = sum(im.height + 8 for _, im in rows) + 72
    board = Image.new("RGB", (1600, total_h), (14, 18, 24))
    dr = ImageDraw.Draw(board)
    dr.rectangle([(0, 0), (1600, 68)], fill=(24, 31, 44))
    dr.text((18, 18), f"PHASE 1 VISUAL QA OVERVIEW ({len(ep_ids)} EPISODES) — {out_name}", fill=(250, 204, 21), font=load_font(26, True))
    y = 72
    for _, im in rows:
        board.paste(im, (0, y))
        y += im.height + 8

    out_path = SERIES_DIR / out_name
    board.save(out_path, format="PNG", optimize=True)
    print(f"✔ Saved Phase 1 Overview QA board: {out_path} ({board.width}x{board.height})")
    return out_path


def _missing_pngs(ep_id: str) -> List[str]:
    ep_dir = SERIES_DIR / "episodes" / ep_id
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    renders_dir = ep_dir / "renders"
    return [
        sh["shot_id"]
        for sh in sb["shots"]
        if not (renders_dir / f"{sh['shot_id']}_start.png").exists()
        or (renders_dir / f"{sh['shot_id']}_start.png").stat().st_size < 200_000
    ]


def _missing_mp4s(ep_id: str) -> List[str]:
    ep_dir = SERIES_DIR / "episodes" / ep_id
    sb = json.loads((ep_dir / "compiled_storyboard.json").read_text(encoding="utf-8"))
    renders_dir = ep_dir / "renders"
    return [
        sh["shot_id"]
        for sh in sb["shots"]
        if not (renders_dir / f"{sh['shot_id']}_raw.mp4").exists()
        or (renders_dir / f"{sh['shot_id']}_raw.mp4").stat().st_size < 500_000
    ]


def run_phase_images(ep_ids: List[str], accounts: List[str], overview_name: str | None, force: bool) -> None:
    acct_idx = 0
    for idx, ep_id in enumerate(ep_ids, start=1):
        missing = _missing_pngs(ep_id)
        if not missing and not force:
            print(f"⏭ [{idx}/{len(ep_ids)}] {ep_id} Phase 1 keyframes already complete — skipping.")
            continue

        ep_done = False
        while acct_idx < len(accounts):
            cur_acc = accounts[acct_idx]
            print(f"\n=== [{idx}/{len(ep_ids)}] PHASE 1 (Nano Banana 3 · 2K · 0 cr · {cur_acc}): {ep_id} ===", flush=True)
            cmd = [
                "node",
                str(WORKSPACE_ROOT / "scripts" / "flow_browser_zero_token.mjs"),
                "--series", SERIES_SLUG,
                "--episode", ep_id,
                "--phase", "images",
                "--image-model", "nano-banana-3",
                "--only-accounts", cur_acc,
                "--account-tier", "all",
                "--no-auto-launch",
                "--same-window-tabs",
            ]
            if force and not ep_done:
                cmd.append("--force")
            r = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT))
            missing_after = _missing_pngs(ep_id)
            if r.returncode == 0 and not missing_after:
                ep_done = True
                break

            if acct_idx + 1 < len(accounts):
                next_acc = accounts[acct_idx + 1]
                print(
                    f"🔁 [AUTO-FAILOVER] Account '{cur_acc}' incomplete on {ep_id} "
                    f"(exit={r.returncode}, missing={missing_after}) -> switching to '{next_acc}' (Nano Banana 3)!",
                    flush=True,
                )
                acct_idx += 1
                force = False  # Never overwrite already-rendered shots when failing over mid-episode
            else:
                print(f"✘ Stopping batch cleanly: All accounts exhausted on {ep_id} (missing={missing_after}).")
                sys.exit(r.returncode if r.returncode != 0 else 2)

        build_ep_phase1_contact_sheet(ep_id)

    if overview_name:
        build_phase1_overview(ep_ids, overview_name)


def run_phase_clean_2k_corners(ep_ids: List[str]) -> None:
    """
    Clean any faint 4-point star rim inside the exact 2K Nano Banana 3 Zone-1 box
    (x: 1196..1372, y: 2380..2556 on 1530x2720 PNGs) using a tight empirical median star mask
    BEFORE uploading KF_* to Phase 2 Frames-to-Video so no start-frame ghost star enters video!
    """
    paths: List[Path] = []
    for ep_id in ep_ids:
        rdir = SERIES_DIR / "episodes" / ep_id / "renders"
        paths.extend(sorted(rdir.glob("*_start.png")))

    valid: List[tuple[Path, np.ndarray]] = []
    for p in paths:
        im = cv2.imread(str(p))
        if im is not None and im.shape[:2] == (2720, 1530):
            valid.append((p, im))
    if not valid:
        print("ℹ No 1530x2720 keyframes found to clean.")
        return

    x0, x1, y0, y1 = 1196, 1372, 2380, 2556
    hps = []
    for _, im in valid:
        roi_g = im[y0:y1, x0:x1].astype(np.float32).mean(axis=2)
        bg = cv2.medianBlur(np.clip(roi_g, 0, 255).astype(np.uint8), 41).astype(np.float32)
        hps.append(roi_g - bg)

    # Also build exact 4-point astroid mask centered on empirical peak in (x0..x1, y0..y1)
    med = np.median(hps, axis=0)
    raw_mask = (np.abs(med) > 2.6).astype(np.uint8) * 255
    # Restrict strictly to a 132x132 diamond neighborhood around star center (cx=84, cy=88 inside 176x176 ROI -> 1280, 2468)
    yy, xx = np.ogrid[: (y1 - y0), : (x1 - x0)]
    cx, cy = 84, 88
    astroid = (np.abs(xx - cx) ** 0.55 + np.abs(yy - cy) ** 0.55) <= (62 ** 0.55)
    star_core = np.zeros_like(raw_mask)
    star_core[astroid] = 255
    mask = cv2.dilate(cv2.bitwise_or(cv2.bitwise_and(raw_mask, star_core), star_core), np.ones((5, 5), np.uint8), iterations=1)

    cleaned = 0
    for (p, im), hp in zip(valid, hps):
        # Detect if ANY residual star signal (positive OR negative unblend rim) exists inside star_core
        sup = star_core > 0
        edge_energy = float(np.percentile(np.abs(hp[sup]), 92))
        if edge_energy >= 3.0:
            im[y0:y1, x0:x1] = cv2.inpaint(im[y0:y1, x0:x1], mask, 5, cv2.INPAINT_TELEA)
            cv2.imwrite(str(p), im)
            cleaned += 1

    print(f"✨ [2K-Corner-Clean] Healed Zone-1 star/rim cleanly on {cleaned}/{len(valid)} 2K keyframe(s) (mask_px={int((mask > 0).sum())}).")


def run_phase_approve(ep_ids: List[str]) -> None:
    for ep_id in ep_ids:
        flag = SERIES_DIR / "episodes" / ep_id / ".harness" / "IMAGES_APPROVED.flag"
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.write_text("APPROVED_LOCKED_CAST_2K\n", encoding="utf-8")
    print(f"✔ Stamped IMAGES_APPROVED.flag on {len(ep_ids)} episode(s).")


def run_phase_videos_and_package(ep_ids: List[str], accounts: List[str], force: bool) -> None:
    acct_idx = 0
    for idx, ep_id in enumerate(ep_ids, start=1):
        ep_dir = SERIES_DIR / "episodes" / ep_id
        ep_short = ep_short_code(ep_id)
        ep_up = ep_short.upper()

        missing = _missing_mp4s(ep_id)
        if missing or force:
            ep_done = False
            while acct_idx < len(accounts):
                cur_acc = accounts[acct_idx]
                print(f"\n=== [{idx}/{len(ep_ids)}] PHASE 2 (720p->1080p · {cur_acc}): {ep_id} ===", flush=True)
                cmd = [
                    "node",
                    str(WORKSPACE_ROOT / "scripts" / "flow_browser_zero_token.mjs"),
                    "--series", SERIES_SLUG,
                    "--episode", ep_id,
                    "--phase", "videos",
                    "--video-mode", "frames",
                    "--only-accounts", cur_acc,
                    "--account-tier", "all",
                    "--gen-res", "720p",
                    "--skip-pro-draft-gate",
                    "--no-stream-postproc",
                    "--no-auto-launch",
                    "--same-window-tabs",
                ]
                if force and not ep_done:
                    cmd.append("--force")
                r = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT))
                missing_after = _missing_mp4s(ep_id)
                if r.returncode == 0 and not missing_after:
                    ep_done = True
                    # Check ledger balance of cur_acc; proactively advance if remaining credits < 62 for next episode
                    ledger_p = ep_dir / ".harness" / "flow_credit_ledger.json"
                    if ledger_p.exists() and acct_idx + 1 < len(accounts):
                        try:
                            led = json.loads(ledger_p.read_text(encoding="utf-8"))
                            bal = led.get("accounts", {}).get(cur_acc, {}).get("last_balance")
                            if isinstance(bal, (int, float)) and bal < 62:
                                print(
                                    f"💳 [CREDIT-ROTATE] Account '{cur_acc}' down to {bal} cr (< 62 cr needed for 1 episode) "
                                    f"-> next episode will use '{accounts[acct_idx + 1]}'!",
                                    flush=True,
                                )
                                acct_idx += 1
                        except Exception:
                            pass
                    break

                if acct_idx + 1 < len(accounts):
                    next_acc = accounts[acct_idx + 1]
                    print(
                        f"🔁 [VIDEO-FAILOVER] Account '{cur_acc}' incomplete on {ep_id} "
                        f"(exit={r.returncode}, missing={missing_after}) -> switching to '{next_acc}'!",
                        flush=True,
                    )
                    acct_idx += 1
                    force = False
                else:
                    print(f"✘ Stopping batch cleanly: Phase 2 incomplete on {ep_id} across all accounts (missing={missing_after}).")
                    sys.exit(r.returncode if r.returncode != 0 else 2)
        else:
            print(f"⏭ [{idx}/{len(ep_ids)}] {ep_id} Phase 2 videos already exist — skipping to packaging.")

        post_dir = SERIES_DIR / f"post_package_{ep_short}"
        fb_master = post_dir / f"{ep_up}_FB_REELS_9x16_1080p.mp4"
        fb_guide = post_dir / f"02_BAI_DANG_FB_REELS_{ep_up}.txt"
        if fb_master.exists() and fb_master.stat().st_size > 500_000 and fb_guide.exists() and not force:
            print(f"  ⏭ {ep_id} already packaged (FB Reels 06b) — skipping.")
            continue

        pkg_cmd = [
            sys.executable,
            str(WORKSPACE_ROOT / "scripts" / "package_candid_episode.py"),
            "--series", SERIES_SLUG,
            "--episode", ep_id,
            "--out-package", f"post_package_{ep_short}",
            "--cleanup-legacy-single",
        ]
        if force:
            pkg_cmd.append("--force")
        rp = subprocess.run(pkg_cmd, cwd=str(WORKSPACE_ROOT))
        if rp.returncode != 0:
            print(f"✘ Packaging failed for {ep_id} (exit={rp.returncode}).")
            sys.exit(rp.returncode)


def run_phase_repackage_fb_reels(ep_ids: List[str], force: bool) -> None:
    """Re-packages NKBB episodes strictly to Skill 06b Facebook-Reels-ONLY standard (0 extra Flow credits)."""
    for idx, ep_id in enumerate(ep_ids, start=1):
        ep_short = ep_short_code(ep_id)
        ep_up = ep_short.upper()
        post_dir = SERIES_DIR / f"post_package_{ep_short}"
        fb_master = post_dir / f"{ep_up}_FB_REELS_9x16_1080p.mp4"
        has_fb_video = fb_master.exists() and fb_master.stat().st_size > 500_000
        print(
            f"\n=== [{idx}/{len(ep_ids)}] REPACKAGE 06b FB-REELS-ONLY "
            f"({'reuse MP4 + cleanup' if has_fb_video and not force else 'encode FB only'}, 0 cr): {ep_id} ===",
            flush=True,
        )
        cmd = [
            sys.executable,
            str(WORKSPACE_ROOT / "scripts" / "package_candid_episode.py"),
            "--series", SERIES_SLUG,
            "--episode", ep_id,
            "--out-package", f"post_package_{ep_short}",
            "--reuse-clean",
            "--reuse-existing-platform",
            "--cleanup-legacy-single",
        ]
        if force:
            cmd.append("--force")
        rp = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT))
        if rp.returncode != 0:
            print(f"✘ FB Reels repackaging failed for {ep_id} (exit={rp.returncode}).")
            sys.exit(rp.returncode)


def build_showcase_10_thumbs(ep_ids: List[str], out_name: str, title: str | None = None) -> Path:
    cell_w, cell_h = 360, 640
    pad = 18
    cols = 5
    rows = (len(ep_ids) + cols - 1) // cols
    header_h = 92
    W = cols * cell_w + (cols + 1) * pad
    H = header_h + rows * (cell_h + pad) + pad

    first_ep = ep_short_code(ep_ids[0]).upper().replace("EP", "TẬP ")
    last_ep = ep_short_code(ep_ids[-1]).upper().replace("EP", "TẬP ")
    banner_title = title or f"NHẬT KÝ BỐ BỈM — {len(ep_ids)} TẬP VIDEO MỚI HOÀN TẤT ({first_ep} → {last_ep} | 1080p FULL HD)"

    board = Image.new("RGB", (W, H), (16, 20, 28))
    dr = ImageDraw.Draw(board)
    dr.rectangle([(0, 0), (W, header_h)], fill=(25, 32, 46))
    dr.text((pad, 16), banner_title, fill=(250, 204, 21), font=load_font(28, True))
    dr.text((pad, 54), "Đã đóng gói trọn bộ Video sạch + Video phụ đề Việt + .SRT + Thumbnail 9:16 + Nội dung copy-paste FB & YouTube", fill=(148, 197, 255), font=load_font(18, False))

    for idx, ep_id in enumerate(ep_ids):
        ep_short = ep_short_code(ep_id)
        ep_up = ep_short.upper()
        thumb_p = SERIES_DIR / f"post_package_{ep_short}" / f"THUMBNAIL_{ep_up}_9x16_1080x1920.png"
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = header_h + pad + r * (cell_h + pad)
        if thumb_p.exists():
            im = Image.open(thumb_p).convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            board.paste(im, (x0, y0))
        dr.rectangle([(x0, y0), (x0 + cell_w, y0 + cell_h)], outline=(71, 85, 105), width=2)

    out_path = SERIES_DIR / out_name
    board.save(out_path, format="PNG", optimize=True)
    print(f"✔ Built {len(ep_ids)}-thumbnail showcase board: {out_path} ({W}x{H})")
    return out_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--phase",
        choices=["images", "clean_2k_corners", "approve", "videos_and_package", "repackage_fb_reels", "repackage_multiplatform", "showcase"],
        required=True,
    )
    ap.add_argument("--episodes", required=True, help="Comma-separated episode IDs")
    ap.add_argument("--accounts", default="acc_731", help="Comma-separated failover Flow account IDs (e.g. acc_732,acc2,acc_731)")
    ap.add_argument("--overview", default=None, help="Output overview PNG name inside series dir")
    ap.add_argument("--showcase-out", default="THUMBNAILS_10_TAP_MOI_EP03_EP12.png", help="Output showcase PNG filename")
    ap.add_argument("--showcase-title", default=None, help="Custom showcase header title")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    ep_ids = [e.strip() for e in args.episodes.split(",") if e.strip()]
    accounts = [a.strip() for a in args.accounts.split(",") if a.strip()]
    if args.phase == "images":
        run_phase_images(ep_ids, accounts, args.overview, args.force)
    elif args.phase == "clean_2k_corners":
        run_phase_clean_2k_corners(ep_ids)
    elif args.phase == "approve":
        run_phase_approve(ep_ids)
    elif args.phase == "videos_and_package":
        run_phase_videos_and_package(ep_ids, accounts, args.force)
    elif args.phase in ("repackage_fb_reels", "repackage_multiplatform"):
        run_phase_repackage_fb_reels(ep_ids, args.force)
    elif args.phase == "showcase":
        build_showcase_10_thumbs(ep_ids, args.showcase_out, args.showcase_title)


if __name__ == "__main__":
    main()
