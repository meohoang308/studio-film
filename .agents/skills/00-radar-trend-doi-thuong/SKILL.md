---
name: 00-radar-trend-doi-thuong
description: Stage 0 Vietnamese everyday social trend radar (adapted from doi-thuong-veo-studio). Scores real-time daily life topics (0.6*Rank + 0.3*Freq + 0.1*Hotness) and frames LangGPT Contrast-Gap character pairs before Stage 1 writing.
---

# 00 — Radar Quét & Chấm Điểm Chủ Đề Đời Thường Việt Nam (Shared Core)

Use this skill at **Stage 0** when brainstorming a new series or new standalone episode grounded in real Vietnamese everyday friction rather than stale LLM tropes.

## Procedure
1. Consult the 4 evergreen pillars of Vietnamese daily comedy/drama in [vn_everyday_pillars.md](./references/vn_everyday_pillars.md) (chung cư/hàng xóm, gia đình đa thế hệ, công sở lương thưởng, sĩ diện phông bạt vs. thực tế).
2. Score candidate topics by `0.60 * Rank + 0.30 * Frequency + 0.10 * Freshness` (`>= 65.0` threshold).
3. Translate any news/social topic into a **1-room physical situation** with a sharp **Contrast Gap (`Kẻ Tung Sĩ Diện` vs. `Người Hứng Thực Tế`)**, then hand off to `01a-series-twist-writer` + the active series's writer skill.
