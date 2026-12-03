# Google Flow CDP Multi-Tab Protocol & Gate 3 Vision/Color Algorithms

## 1. Chrome DevTools Protocol (`google-flow-cdp` Port 9222)
- Connect Playwright `connectOverCDP("http://127.0.0.1:9222")` to reuse the user's authenticated Google AI Ultra session without re-login.
- Maintain a bounded tab pool (`flow_cdp_parallel_tabs: 2` in `config/studio.config.json`) with a 750ms submission stagger.
- Dismiss Angular Material overlays (`.cdk-overlay-backdrop`) via Escape/backdrop check before injecting prompts into ProseMirror editors.
- Always upload `Start Frame` + `End Frame` in **First and Last Frame** mode for Veo 3.1 rather than raw character ingredients when `>= 3` characters appear.

## 2. LAB Histogram Color Lock & Mid-Clip Check
- Convert both `Room Anchor` and every frame of the rendered Veo `.mp4` clip into CIE-LAB color space (`skimage.exposure.match_histograms` blended at `65%` strength on `L` and `85%` on `A/B` channels) to eliminate gamma/white-balance jumps between wide and close-up cuts.
- Compute frame-to-frame dense optical flow / SSIM inside silent characters' `projected_head_bbox` at `2 fps`; if anomalous distortion spikes in the final `0.5s`, auto-set `artifacts.trim_end_sec = 0.5` instead of wasting Veo credits.
