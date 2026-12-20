---
name: 04c-omni-credit-optimizer
description: Cuts Google Flow / Omni 1.2 / Veo 3.1 video & image credit burn by 50%-65% across all series. Enforces 4-Tier Video Routing (0-credit Remotion Motion-Still for eligible silent inserts/freeze-reactions, 0-credit Selective Video Cache Reuse, Veo 3.1 Fast for motion silent shots, Omni Fast/Flash minimum duration bucket 4s/6s/8s for dialogue), Hard Pre-Flight Credit Shield (blocks Quality/Pro/x2/x4/wrong-chip/morph-word burn before clicking Generate), and 2x2 Grid Phase-1 compression.
---

# 04c — Omni & Google Flow Credit Optimizer (Shared Core — All Series)

Activate this skill BEFORE running Phase 1 Images or Phase 2 Omni/Veo Videos on any episode. Its goal is **maximum Disney+ visual/audio impact at 35%–50% of normal Google Flow credit cost**, while preserving **100% untouched raw Google Veo color** and the **4-Layer `@VOICE_*` Lock**.

---

## 1. The 4-Tier Video Credit Routing Table

Every shot in `compiled_storyboard.json` is automatically assigned a `video_render_tier` by `scripts/export_flow_dom_macros.py` (which can also be explicitly set per shot):

| Tier (`video_render_tier`) | Flow Credit Cost | When to Use | Execution Engine |
| :--- | :---: | :--- | :--- |
| **`REMOTION_MOTION_STILL_0CREDIT`** | **0 credits** | Static/prop/graphic inserts (`TOP_DOWN_INSERT`, doorbell/food macro inserts with no lip-sync, deadpan blink/freeze `REACTION_CUTAWAY` holds <= 2.8s). | Remotion `<MotionStillShot/>` (`ken_burns_push_in`, `deadpan_freeze_zoom`, `top_down_slow_drift`, `snap_zoom_punch`) + `<ImpactShakeWrapper>` + `<FloatingDustMotes>` + 8-Layer Foley SFX. **Zero CSS color filters!** |
| **`REUSE_CACHED_VIDEO_0CREDIT`** | **0 credits** | Rebuilding/upgrading an episode when specific wide/establishing shots already passed QC (voice, silhouette, raw color) in an archived version. | Copy approved `*_start.png` + `*_raw.mp4` via `uv run python scripts/reuse_approved_video_cache.py`. Skipped automatically by `flow_browser_zero_token.mjs`. |
| **`VEO_FAST_SILENT`** | **Low (Fast · 4s)** | Silent shots that genuinely require physical locomotion or dynamic creature motion (e.g., walking down hallway, paw tapping glossy wood, cockroach leaping). | Google Flow `Khung hình` (`Frames to Video`) · **`Veo 3.1 - Fast`** · `9:16` · `x1` · `4s` bucket (`1` chip: `[KF_<SID>]`). |
| **`OMNI_FLASH_DIALOGUE`** | **Optimized (360p · 1 cr/s · Exact 1s Slider)** | Speaking shots requiring native Vietnamese lip-sync & cast timbre lock. | **Default `Khung hình` (`frames`, 1-Chip `[KF_<SID>]` Start-Frame Lock + Local `BS-RoFormer + RVC v2 40kHz` Cast Timbre Lock; optional `--video-mode ingredients` override for 2-Chip `[KF_<SID>, VOICE_<SPEAKER>]`)** · Google Flow **`Omni 1.2 Flash`** · `9:16` · `x1` · **default `360p` + Free `1080p/720p` Upscale** (`-66.7%` credits; selective `--only <4-5ch_wide_shot> --gen-res 720p --force` ONLY for 4–5 char wide ensembles) · **Exact 1-second duration slider (`3s..15s`, `1 credit/sec` at `360p`)**: `<= 6` syllables -> `4s` (4 cr), `7–9` syllables -> `5s` (5 cr), `10–12` syllables -> `6s` (6 cr), `13–15` syllables -> `7s` (7 cr), `>= 16` syllables / `pre_impact_silence_sec >= 0.6` / cliffhanger -> `8s` (8 cr). |

---

## 2. Hard Pre-Flight Omni Credit Shield (Zero Wasted Re-Rolls)

Before `scripts/flow_browser_zero_token.mjs` clicks `Bắt đầu tạo` on any video job, it MUST pass all 5 automated shield assertions (hard aborting before spending 1 credit if any check fails):

1. **Fast/Flash Model Lock (`NO_QUALITY_PRO_BURN`)**: Inspects the Flow Settings trigger label (`button[aria-label="Điều kiện kích hoạt cài đặt"]`) and active model selector; explicitly chooses `Fast` / `Flash` and **ABORTS** if `Quality` or `Pro` (which burns 4x–5x credits!) remains active.
2. **Strict `x1` Output Lock (`NO_MULTI_GEN`)**: Verifies `x1` is active (never `x2` or `x4`).
3. **Exact Chip-Count & Name Verification**:
   - **Default `Khung hình` (`frames` mode)**: **strictly 1 chip** (`[KF_<SID>]`) for both dialogue & silent shots (`[KF_<prev>, KF_<curr>]` for `VEO_BRIDGE_FIRST_LAST`). Never attaches 16:9 `REF_*` in Phase 2!
   - Optional `--video-mode ingredients` override on `OMNI_FLASH_DIALOGUE`: **strictly 2 chips** (`[KF_<SID>, VOICE_<SPEAKER>]`).
4. **Anti-Morph & Voice-Lock Prompt Firewall**: Blocks submission if prompt contains banned voice-breaking or morph-trigger strings (`screaming`, `shrieking`, `raspy`, `hoarse`, `gravelly`, `high-pitched`, `squeaky`, `khàn`, `42cm`, `1:3`, or `wings` alongside `@MuopCam`/`@CauVang`).
5. **Zero-Credit Tier Auto-Skip & Budget Dry-Check**:
   - Shots with `video_render_tier` in `["REMOTION_MOTION_STILL_0CREDIT", "REUSE_CACHED_VIDEO_0CREDIT"]` are NEVER submitted to Flow Phase 2.
   - Always preview the exact credit budget before rendering:
     ```powershell
     node scripts/flow_browser_zero_token.mjs --episode <ep_id> --phase videos --dry-check
     ```

---

## 3. Additional Credit-Saving Techniques

- **2-in-1 Multi-Beat Tail Reuse**: When a speaking `6s/8s` Omni clip ends with `>= 1.8s` of clean silent reaction, slice that tail in Remotion instead of burning a separate reaction video call.
- **Smart Per-Shot `360p` / `720p` Auto-Routing (`auto_per_shot_recommended_gen_res: true`, `-60%..66.7%` credit burn)**: By default (when `--gen-res` is omitted), `scripts/export_flow_dom_macros.py` flags **small-mouth speaking shots** (`projected_head_bbox_start < 60px` or `body_height_pct <= 12%` outside `MACRO_INSERT`/`HIGH_ANGLE_PERCH`, e.g., floor-pet wide dialogue shots like `ep01_sc01_sh02`) and **`>= 4`-character dense wide ensembles** with `recommendedGenRes = "720p"`, while keeping human dialogue, `HIGH_ANGLE_PERCH` shelf close-ups, and standard shots on **`360p`** (`1 credit/sec`) + **highest FREE (`0-credit`) upscale download** (`1080p` -> `720p` -> `Gốc`/`Original` -> `360p`). `scripts/flow_browser_zero_token.mjs` switches Flow resolution per shot automatically in a single pass (explicit `--gen-res 360p` or `--gen-res 720p` still overrides all shots). `forbid_paid_upscale: true` hard-blocks `4K`/`2160p` or any paid credit badge before clicking Download.
- **Exact 1-Second Omni 1.2 Flash Slider (`4s | 5s | 6s | 7s | 8s`, extra `-25%..30%` savings)**: `scripts/export_flow_dom_macros.py` matches `durationBucketSec` tightly to Vietnamese syllable count (`<=6 syl -> 4s`, `7–9 -> 5s`, `10–12 -> 6s`, `13–15 -> 7s`, `>=16 / pre-impact pause / cliffhanger -> 8s`), and `scripts/flow_browser_zero_token.mjs` drives Omni's exact `3s..15s` range slider directly.
- **Phase 1 `2x2` Master Grid Compression (`slice_storyboard_grids.py`)**: Group up to 4 same-room shots into 1 `Nano Banana Pro 2K` `2x2` grid generation to cut Phase 1 image calls by up to **75%** while locking lighting & character scale identically across all 4 panels.
- **Selective Cache Reuse CLI**:
  ```powershell
  uv run python scripts/reuse_approved_video_cache.py --from-archive _archive_ep01a_v13 --to-episode ep01a_khach_que_bam_chuong_802 --shots ep01_sc01_sh02,ep01_sc02_sh06,ep01_sc02_sh07,ep01_sc02_sh09,ep01_sc02_sh13,ep01_sc03_sh16,ep01_sc03_sh18,ep01_sc04_sh20,ep01_sc04_sh21
  ```

---

## 4. Per-Episode Flow Credit Ledger, Live DOM Balance Probe & `.txt` Reports

- **Automatic Live Credit Logging (`scripts/flow_browser_zero_token.mjs`)**:
  - Reads exact live per-job credit cost from `.cdk-overlay-pane` (`Quá trình tạo sẽ tốn X tín dụng` / `will cost X credits`), probes live account credit balance before & after each batch via `[aria-label="Thông tin về tài khoản"]` (`24.165 tín dụng Google Flow`), appends every charged Phase 1 / Phase 2 / reroll call to `series/<slug>/episodes/<ep>/.harness/flow_credit_ledger.json`, and automatically updates `.txt` reports at the end of every run.
  - **Escalation-Stop MP4 Preservation**: When `STREAM-GPU` exceeds `maxStreamRerolls`, preserve the final downloaded `1080p` MP4 on disk instead of unlinking it so operators can visually audit or recover without burning extra Flow credits.
- **Persistent `.txt` Credit Reports (`scripts/report_flow_credits.py`)**:
  - Per-episode reports: `series/<slug>/episodes/<ep>/flow_credits_used.txt` and `series/<slug>/episodes/<ep>/dist/flow_credits_used.txt` (also refreshed automatically by Stage 6B `scripts/master_and_package_yt.py`).
  - Series-wide master table: `series/<slug>/flow_credits_summary.txt`.
  - Manual refresh / historical backfill CLI:
    ```powershell
    uv run python scripts/report_flow_credits.py --series <slug> --all --backfill
    ```
