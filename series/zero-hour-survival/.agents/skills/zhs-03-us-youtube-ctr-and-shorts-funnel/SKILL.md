---
name: zhs-03-us-youtube-ctr-and-shorts-funnel
description: US-market YouTube packaging, CTR thumbnail rules (T1-T6 120px mobile readability audit), and Shorts->Long dual-funnel exporter distilled from adityaarsharma/youtube-marketing-skills (thumbnail.md) and Studio Skill 06b.
---

# ZHS-03 — US YouTube CTR Thumbnails & Shorts→Long Dual Funnel

Distilled from `adityaarsharma/youtube-marketing-skills` (`thumbnail.md`) and studio `06b`.

## 1. Thumbnail Engineering Rules (`T1–T6` Mandatory Audit)
- **T1 (Zero Title Dependency)**: Core danger/stakes understood in `< 0.5s` without reading the video title.
- **T2 (Single Hero Subject)**: Clear disaster geometry or shelter cross-section (no cluttered 5-panel collage).
- **T3 (Max 4 Bold Words)**: `<= 4` ultra-bold uppercase words (`47 SECONDS LEFT`, `NEVER HIDE HERE`, `200 MPH INSIDE`). **Zero verbatim duplication** with the paired title.
- **T4 (Urgency Signal)**: Single high-contrast accent (`#DC2626` lethal crimson or `#F59E0B` emergency amber) on dark `#0B111A` storm backdrop.
- **T5 (Honest Visual Payoff)**: Matches the actual opening 35s Cold Open or core Decision Fork diagram.
- **T6 (120px Mobile Test)**: Every episode exports `dist/thumb_120px_audit.png` displaying all 3 A/B/C variants downscaled to exact **120px width** to guarantee mobile-feed legibility.

## 2. Dual-Funnel Release Cadence (US EST)
- Upload **`16:9` Long Master** first (`@ZeroHourSurvivalSim`, `burnSubtitles: false`) with 3 A/B/C thumbnails enabled in **YouTube Test & Compare** + `subtitles_en.srt` + exact synthesized Chapters.
- Schedule **`2` `9:16` Shorts (`<= 58.0s` contiguous)** auto-cut from Decision Forks #1 & #2, **opening at `0.0s` on full-motion video (`flow_motion`/`wan_local`)**, stopping cleanly on the reveal cliffhanger, and pointing **`Related Video`** straight back to the `16:9` Long episode.
- **Mandatory `9:16` Short Covers & Per-Short Metadata**: Render `dist/short1_cover_9x16.png` & `dist/short2_cover_9x16.png` (`1080x1920`, `0` extra credits via `SurvivalShortCoverCard`) and populate `cover_badge`, `cover_line1`, `cover_line2`, `cover_accent_hex`, `description` (2 lines + 3 hashtags), `tags`, and `pinned_comment` inside `shorts_slices` so `youtube_release_pack.txt` ships complete copy-paste packs for every Short.
- Populate episode-specific `release_metadata` (`description_hook`, `sources`, `tags`, `hashtags`, `pinned_comment`, `cta_question`, `next_episode_teaser`) in `episode_plan.json` so `export_survival_release_pack.py` generates zero cross-episode leakage.
- **US Peak Windows**: Tuesday & Friday **`11:00–13:00 EST`** (`23:00–01:00 ICT`). Never include `#shorts` in YouTube titles; never run paid Promote ads on launch.
