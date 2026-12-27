---
name: 06b-single-source-multiplatform-viral-exporter
description: Single-Source (0 Extra Flow Credits) -> Multi-Platform Native Viral Exporter & Metadata Packager for YouTube (16:9 Long + 9:16 Shorts), Facebook Reels, and TikTok across all series. Enforces platform-exact UI Safe Zones, 0-2.2s Sound-Off Hook Banner on Facebook Reels, <=75s shot-boundary Part 1/Part 2 auto-splitting for >85s episodes, TikTok Search SEO & clean container hashes, -14 LUFS loudness, and 100% untouched raw Google Veo color.
---

# 06b — Single-Source Multi-Platform Viral Exporter (`YouTube · Facebook Reels · TikTok`)

**Metadata & Governance**
- `scope`: **Universal Shared Core Skill** (auto-applied to ALL series: `dai-chien-chung-cu`, `nhat-ky-bo-bim`, and every future series via Gate 0 `scripts/sync_and_audit_skills.py`).
- `algorithm_baseline`: **`2026-Q4`**
- `review_cadence`: **Quarterly (`3–4 months`)** + **Event-Driven** on major UI/policy shifts or 2 consecutive weeks of abnormal metric drop.
- `next_scheduled_review`: **`2027-Q1`**
- `distilled_from`: `vyralcontent/content-skills` (`viral-captions-and-ctas`, `viral-instagram-reels`), `Ootto-AI/claude-content-skills` (`caption-and-hashtags`), `Jakeschincariol/youtube-agent-skill`, `AgriciDaniel/claude-youtube`, `rediumvex/viral-hooks-skill`, `tenfoldmarc/video-edit-skill`.

---

## 1. Core Architectural Law — `1 Nguồn Gốc (0 Extra Credits) → 3 Nền Tảng Chuẩn Bản Địa`

1. **Zero Duplicate AI Generation Spend**:
   - Generate Phase-1 keyframes (`Nano Banana`), Phase-2 motion clips (`Veo / Omni`), RVC v2 `-14.5 LUFS` vocals, and 8-layer SFX/BGM mix **ONCE** per episode.
   - All platform-native cuts, UI safe-zone caption positions, transient hook overlays, container hashes, and copy/SEO packs are derived deterministically in Stage 6 (`Remotion NLE + FFmpeg -c:v copy`) at **`$0` / `0` extra Google Flow credits**.
2. **100% Untouched Raw Google Veo Color Invariant (Inherited from `06`)**:
   - Strictly **ZERO** CSS `contrast()`, `saturate()`, `brightness()`, or film-grain filters on foreground video layers across ALL platform compositions.
   - Strictly **ZERO** FFmpeg color/eq/curves/unsharp filters; final loudness mastering (`-14.0 LUFS ±1.0`, `True Peak <= -1.0 dBTP`) and container metadata stripping (`-map_metadata -1`) MUST use **`-c:v copy`** (`yuv420p + bt709`).
3. **Independent Binary Fingerprints Per Platform**:
   - Never cross-post a raw TikTok/CapCut/Reels watermarked export or an identical raw container file across platforms.
   - Strip C2PA/Lavf/encoder tags (`-map_metadata -1`) and stamp distinct clean platform container comments (`platform:youtube_shorts`, `platform:facebook_reels`, `platform:tiktok`) so each upload carries a clean, independent binary hash.

---

## 2. Three-Platform Native Adaptation Matrix (`1080×1920 @ 30fps` + `1920×1080` Long)

| Dimension | **YouTube (`Long 16:9` + `Shorts 9:16`)** | **Facebook Reels (`9:16`)** | **TikTok (`9:16`)** |
| :--- | :--- | :--- | :--- |
| **Primary Algorithm Signals** | **Long**: CTR + AVD + Binge Session Time.<br>**Shorts**: `Viewed vs Swiped Away` (`VVSA >= 75%`) + Rewatch + `Related Video` click-through. | **Completion Rate (`>= 85%`)** + Rewatch + **Messenger `Sends-per-Reach`** + `"chọn phe"` Debate Comments. | **`0–2s` Swipe-Hold (`>= 72%`)** + Visual Change every `3–4s` + **TikTok Search SEO** + Saves/Bookmarks & Shares. |
| **Optimal Duration Bucket** | **Long**: `>= 8:00` (Merged Full Ep).<br>**Shorts**: `16–58s` teaser or `< 150s` micro-ep (cap `180s`). | **`45s – 75s`** sweet spot (hard split threshold **`> 85.0s`** -> auto-split at midpoint shot boundary into **`Part 1` + `Part 2`**, each `55–75s` with mini-cliffhanger!). Episodes `<= 85s` export as 1 Reel. | **Bucket A (`18–38s`)**: High-Completion FYP Sprint (`nhat-ky-bo-bim`).<br>**Bucket B (`62–95s`)**: Storytelling Deep-Watch (`dai-chien-chung-cu` Hook Cut or Full). |
| **Top Hook Overlay (`0–2s`)** | **NONE** (YouTube is `>90%` sound-on; giant top banners look like recycled TikTok spam and depress `VVSA`). | **`0.0s – 2.2s` Sound-Off Hook Banner** (`top: 168px`, `4–8` punchy high-contrast words for ~45% muted Newsfeed autoplay; fades out cleanly at `2.2s`). | **`0.0s – 1.8s` TikTok Search Hook Pill** (`top: 172px`, aligns with spoken hook + first 2 lines of caption for TikTok Search indexing). |
| **Caption Safe Zone (`1080×1920`)** | `paddingBottom: 292px`, `paddingLeft: 64px`, `paddingRight: 104px` (clears YT title bar & keeps floor-level pets unobstructed). | `paddingBottom: 420px`, `paddingLeft: 56px`, `paddingRight: 148px` (clears Meta's tall caption/audio drawer & wider right icon stack). | `paddingBottom: 404px`, `paddingLeft: 52px`, `paddingRight: 156px` (clears TikTok's tall right Avatar/Like/Comment/Save/Share/Disc column + bottom Search/Shop bar). |
| **Title / Caption Rules** | **Shorts Title**: Title Case `45–56` chars (**strictly NO `#shorts` in title**).<br>**Long**: `3x` A/B/C Thumbnail + Title pairs with **zero verbatim word duplication**.<br>**Desc**: 4-tier retention (`0` external URLs in first 150 chars) + auto-Chapters. | **0 external URLs & 0 engagement bait in main body**.<br>**`1–2` short punchy lines (`<= 140` chars target, hard ceiling `<= 160` chars)** before `"... Xem thêm"` — zero multi-paragraph spoilers.<br>Strictly **`2–3` focused niche hashtags** (ban 4+ walls & spam tags like `#ReelsVietNam`, `#Viral`, `#FYP`, `#XuHuong`, `#Shorts`).<br>Open-ended conversation & any external/Part-2/YouTube link go **strictly in Pinned First Comment**. | **0 external URLs**.<br>First 2 lines pack target **TikTok Search SEO keywords** matching spoken audio & on-screen pill.<br>Include Save/Bookmark or `"chọn phe"` comment trigger + Pinned Comment + `4–5` niche+broad hashtags. |
| **Audio Loudness** | `-14.0 LUFS (±1.0)`, `True Peak <= -1.0 dBTP`. | `-14.0 LUFS (±1.0)`, `True Peak <= -1.0 dBTP`. | `-14.0 LUFS (±1.0)`, `True Peak <= -1.0 dBTP`. |

### 2B. Facebook Reels Short-Caption, `2–3` Hashtag & Anti-Engagement-Bait Law (2026-Q4)
*Distilled from `vyralcontent/content-skills/viral-captions-and-ctas`, `vyralcontent/content-skills/viral-instagram-reels`, `Ootto-AI/claude-content-skills/caption-and-hashtags`, and Meta 2025/2026 Reels originality & spam guidance.*
1. **Main Body Length**: Strictly **`1–2` short punchy lines**, target **`<= 140` chars** (hard linter ceiling **`<= 160` chars** excluding hashtags) so 100% of the hook displays cleanly before Facebook's `"... Xem thêm"` cut. Zero multi-paragraph plot recaps or joke spoilers.
2. **Focused Niche Hashtags (`2–3` Max)**: Strictly **`2–3`** topic-specific hashtags per Reel (hard linter range `2..3`). Ban `4+` hashtag walls and ban generic spam tags on Facebook Reels (`#ReelsVietNam`, `#Viral`, `#FYP`, `#XuHuong`, `#Shorts`, `#Trending`, `#Reels`).
3. **Zero External URLs & Zero Engagement Bait**: Strictly `0` external URLs (`http://`, `https://`, `youtu.be`, `youtube.com`, `www.`) and `0` explicit Meta engagement-bait phrases (`điểm danh`, `like và share`, `comment ngay`, `bình luận chọn phe ngay`, `tag 3 bạn`, `thả tim nếu`, `nhấn like nếu`) inside the main caption body. Drive **Messenger `Sends-per-Reach`** organically via relatable humor/situational truth.
4. **Pinned First Comment (`Bình luận đầu tiên tự ghim`)**: Place witty open-ended questions, series teasers, and any Part-2/YouTube cross-references strictly inside the Pinned First Comment.

---

## 3. Collision & Continuity Rules Inside Remotion (`EpisodeMaster16x9.tsx`)

1. **Zero Overlay Collision on Frame 0**:
   - Whenever `PlatformHookOverlay9x16` (`facebook_reels` `0.0–2.2s` or `tiktok` `0.0–1.8s`) is active on Frame `0`, any Frame-`0` `CharacterIntroCard9x16` automatically shifts vertically (`top: 288px`) or delays entry until after the hook fades so two cards NEVER overlap.
2. **Clean Shot-Boundary Part-2 Entry**:
   - When rendering a Part-2 slice (`shotStartIdx > 0`) for episodes `> 85.0s`, Remotion suppresses `bridge_before_mp4` on the first shot of Part 2 (`idx === 0 && startIdx > 0`) so Part 2 opens directly on Frame `0` of the dramatic continuation shot rather than an orphaned camera glide from Part 1.
3. **Preview vs Full Finalize Hygiene**:
   - Fast user-review passes (`node scripts/render_episode_nle.mjs --episode <ep> --only-9x16` + `master_and_package_yt.py --only-9x16`) remain lightweight and produce only `episode_master_9x16.mp4` + `.srt` for fast human approval.
   - Full multi-platform rendering (`--multiplatform`) runs once the episode is approved, exporting platform-tailored MP4s + `youtube_release_pack.json`, `facebook_reels_release_pack.txt`, `tiktok_release_pack.txt`, and `multiplatform_cut_plan.json` into `dist/`.

---

## 4. Execution Commands (All Series)

```powershell
# 1. Generate cut plan & all 3 platform viral metadata/copy packs (0 render cost, instant):
uv run python scripts/export_multiplatform_viral_pack.py --series <series-slug> --episode <ep_id>

# 2. Render platform-native 9:16 cuts (YouTube Shorts + Facebook Reels Part 1/2 + TikTok) with 0 extra Flow credits:
node scripts/render_episode_nle.mjs --series <series-slug> --episode <ep_id> --multiplatform
# (Zero-waste incremental resume: skips already-compliant mastered MP4s/thumbs newer than compiled_storyboard.json!)
node scripts/render_episode_nle.mjs --series <series-slug> --episode <ep_id> --resume --multiplatform
# (Or render ONLY Facebook Reels & TikTok cuts without touching existing YouTube/Clean/Thumbs:)
node scripts/render_episode_nle.mjs --series <series-slug> --episode <ep_id> --resume --only-multiplatform

# 3. Master (-14 LUFS, -c:v copy, stripped C2PA/unique platform hashes) & run Gate 4 QC:
uv run python scripts/master_and_package_yt.py --series <series-slug> --episode <ep_id>

# 4. Optional instant container-sanitized platform copies from an already-approved episode_master_9x16.mp4:
uv run python scripts/export_multiplatform_viral_pack.py --series <series-slug> --episode <ep_id> --fast-remux-from-master

# 5. Candid Live-Action FFmpeg Multi-Platform Path (series/nhat-ky-bo-bim — 0 extra Flow credits, 0 Remotion overhead):
uv run python scripts/package_candid_episode.py --series nhat-ky-bo-bim --episode <ep_id>
uv run python scripts/run_nkbb_batch_stage.py --phase repackage_multiplatform --episodes <ep1,ep2,...>
```

---

## 5. Algorithm Review & Skill Maintenance Schedule (3-Tier Cadence)

Not everything in this skill ages at the same rate. Review and update on this deterministic 3-tier cadence:

1. **Tier 1 — Core Human Psychology & Storytelling Hooks (`Every 2–3+ Years`)**:
   - Curiosity gap, `0–2s` pattern interrupt, visual-before-verbal reveal, `"chọn phe"` emotional debate, and `0.5s` hard-cut cliffhangers are evergreen human psychology — rarely need rewriting.
2. **Tier 2 — Platform Algorithm Weights, Optimal Durations & Search SEO (`Every 3–4 Months / Quarterly`)**:
   - Scheduled quarterly audit (`Q1 / Q2 / Q3 / Q4`) of:
     - YouTube Shorts `VVSA` benchmark, `Related Video` CTR behavior, and optimal duration sweet-spots (`<= 60s` vs `60–180s`).
     - Facebook Reels maximum distribution length (`60–90s` vs `3m` push), Messenger share weight, and external-link reach penalty rules.
     - TikTok Creator Rewards (`>60s`) vs FYP sprint (`18–38s`) balance and TikTok Search SEO indexing rules.
3. **Tier 3 — UI Safe-Zone Pixel Overlays & Platform Policies (`Event-Driven Immediate Update`, typically `1–2x/Year`)**:
   - Trigger an **immediate** Kaizen update (`07-kaizen-bug-to-skill` + `sync_and_audit_skills.py --all-episodes --auto-refresh`) whenever:
     - YouTube, Meta, or TikTok shifts its mobile UI chrome (caption drawer height, right icon stack width, Shop/Search bar) or monetization/AI-disclosure policy; **OR**
     - Real channel analytics show **2 consecutive weeks** of abnormal drop: `YouTube Shorts VVSA < 70%`, `Facebook Reels Completion < 60%`, or `TikTok 2s Hold < 68%`.
