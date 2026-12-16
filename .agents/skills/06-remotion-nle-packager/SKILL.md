---
name: 06-remotion-nle-packager
description: Parallel code-driven Remotion NLE and YouTube growth packager. Renders 9:16 Full Master and 16:9 Master with 100% untouched raw Google Veo color (0 CSS filters, 0 grain/unsharp, -c:v copy), zero-drift J-Cut/L-Cut, BouncingCaptions, -14 LUFS loudness, 3x A/B/C Thumbnails, and VI/EN SRT subtitles.
---

# 06 — Code-Driven Remotion NLE & YouTube Growth Packager (Shared Core)

Turns verified shot clips (`.harness/VIDEO_QC_PASS.flag` required) and scored audio into a theatrical-grade YouTube release package while preserving **100% Untouched Raw Google Veo Video Colors**.

## Core Post-Production Invariants
1. **Zero-Drift Conversational J-Cut & L-Cut (`j_cut_lead_sec` + `0.12s` L-Cut Tail)**: Smoothly bridges consecutive same-scene dialogue cuts (`5–7` frame visual overhang / Foley pre-lap + episode-level `<Sequence>` audio release) while keeping `playbackRate: 1.0` and `0.00ms` Frame-0 lip-sync (`0` speed-warping!).
2. **100% Raw Veo Color & Bitstream Preservation**:
   - **STRICTLY ZERO** CSS `contrast()`, `saturate()`, film-grain overlay, or FFmpeg `eq` / `colorbalance` / `unsharp` / LAB color grading on foreground video.
   - Final `-14 LUFS (±1.0)` / `< -1.0 dBTP` EBU R128 mastering MUST mux video with **`-c:v copy`** (`yuv420p + bt709` verified by `04d` Gate 4).
3. **Series-First-Appearance-Only Character Bio Cards (`character_intro_ledger.json`)**:
   - `CharacterIntroCard9x16` MUST appear **ONLY ONCE per character across the ENTIRE series** (on their first featured appearance in canonical episode order `ep01a -> ep01b -> ep02a -> ...`). `render_episode_nle.mjs` automatically computes `alreadyIntroducedCharIds` from earlier canonical episodes and records debuts in `series/<slug>/.harness/character_intro_ledger.json` — never re-introduce returning cast members in later episodes!
4. **TypeScript Entrypoint Hygiene (`TS1110` Guard)**: Keep `remotion/index.ts` strictly pure TypeScript (`registerRoot(RemotionRoot)`) and place all JSX `<Composition>` trees inside `remotion/Root.tsx` (`npx.cmd tsc --noEmit` must pass cleanly).
5. **Dual Social + Clean Concatenation Masters & Full-Series Lossless Merger**:
   - `episode_master_9x16.mp4` (`1080x1920`, `word_timings`-aligned `BouncingCaptions`, Series-First-Only `CharacterIntroCard9x16`, `@XomDatSet` watermark).
   - `episode_clean_9x16.mp4` & `episode_clean_16x9.mp4` (`cleanFeed: true` — **100% clean overlay-free picture**, `0` burned-in captions, `0` bio cards, `0` watermark, smooth seam without mid-movie cliffhanger slams, `-c:v copy` `-14 LUFS`, ready for lossless full-movie concatenation!).
   - `episode_master_16x9.mp4` (centered untouched `9:16` foreground over isolated blurred ambient background + `-14 LUFS` master).
   - `shorts_teaser_9x16.mp4`, `thumb_A_closeup_shock.png`, `thumb_B_versus_split.png`, `thumb_C_cctv_evidence.png`, `subtitles_vi.srt`, `subtitles_en.srt`, and `youtube_metadata.json`.
   - **Full-Episode / Full-Series Compilation**: Run `uv run python scripts/merge_episodes_full.py --episode-number <N>` (Part A + Part B) or `--all-available` (full season) to stitch clean masters losslessly (`-f concat -c copy`) with merged cumulative `.srt` subtitles and YouTube Chapters.

## Execution
```powershell
node scripts/render_episode_nle.mjs --series <slug> --episode <ep_id>
uv run python scripts/master_and_package_yt.py --series <slug> --episode <ep_id>
```
Stamps `PACKAGED` in `pipeline_state.json` once `-14 LUFS` loudness and all YouTube deliverables pass verification.
