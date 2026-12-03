---
name: 06-remotion-nle-packager
description: Parallel code-driven Remotion NLE and YouTube growth packager. Renders 16:9 4K grain master with J-Cut/L-Cut and -14 LUFS loudness, 9:16 Smart-Pan Shorts, 3x A/B/C Test & Compare Thumbnails, 5s Recap, and VI/EN SRT subtitles.
---

# 06 — Code-Driven Remotion NLE & YouTube Growth Packager (Shared Core)

Turns verified shot clips and scored audio into a theatrical-grade YouTube release package with parallel rendering.

## Core Post-Production Capabilities
1. **Conversational J-Cut & L-Cut (`visual_cut_offset_sec`)**: Overlaps audio/video transitions (`-0.35s` J-Cut where next shot's sound leads; `+0.40s` L-Cut where reactor's face appears while speaker finishes).
2. **Lip-Sync Micro-Warping**: Aligns TTS `.wav` onset with character mouth opening within safe `0.92x–1.0x` playback speed.
3. **4K Tactile Clay Preservation + 35mm Film Grain**: Uses crisp Lanczos/unsharp scaling (never plastic anime denoiser) + `3.5%` animated 35mm film grain overlay unifying all cuts.
4. **Parallel YouTube Growth Deliverables**:
   - `episode_master_16x9.mp4` (with 5s `"Tập trước..."` recap from `OPEN_CLUES` + `-14 LUFS` EBU R128 master).
   - `shorts_teaser_9x16.mp4` (auto-reframed 9:16 panning dynamically toward the active speaker's 3D `screen_center_x` + kinetic Vietnamese captions).
   - `thumb_A_closeup_shock.png`, `thumb_B_versus_split.png`, `thumb_C_cctv_evidence.png` (for YouTube *Test & Compare*).
   - `subtitles_vi.srt`, `subtitles_en.srt`, and `youtube_metadata.json` (SEO title variants, chapters, Content ID clearance log). See [nle_j_l_cut_and_youtube.md](./references/nle_j_l_cut_and_youtube.md).

## Execution
```powershell
node scripts/render_episode_nle.mjs --series <slug> --episode <ep_id>
uv run python scripts/master_and_package_yt.py --series <slug> --episode <ep_id>
```
Stamps `PACKAGED` in `pipeline_state.json` once `-14 LUFS` loudness and all YouTube deliverables pass verification.
