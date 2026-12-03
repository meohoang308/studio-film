---
name: 02-spatial-prop-blockout-3d
description: Multi-tab headless Three.js metric room blockout with Left-to-Right RGB Color-Coded Character Dummies, Hero Prop proxies, persistent scene_state_delta, Raycast occlusion checks, and 2D bounding-box projection.
---

# 02 — 3D Euclidean Spatial & Prop Continuity Blockout (Shared Core)

Eliminates spatial scale drift, kitchen-vs-sofa orientation errors, prop disappearance, and multi-character identity bleeding in `< 2` seconds at **0 AI credits**.

## Procedure
1. **Verify World Hash Lock**: Ensure `series/<slug>/assets/world_3d/apartment_unit_spec.json` matches `series/<slug>/.harness/lock.json`.
2. **Update Persistent Scene Delta (`scene_state_delta.json`)**:
   - Any prop introduced or moved in Shot $N$ (e.g., spilled cup, evidence box `#00FF66`, apron) MUST remain in `persistent_props` for Shot $N+1..M$ unless a cleanup beat is scripted.
3. **Assign Left-to-Right Color-Coded Dummies**:
   - Order `characters_left_to_right` strictly by screen-space X (`left -> right`) with distinct high-contrast dummy colors (`#FF007F` Magenta, `#00E5FF` Cyan, `#FFD600` Yellow, `#FF6D00` Orange). See [camera_frustum_and_dummies.md](./references/camera_frustum_and_dummies.md).
4. **Execute Parallel Multi-Tab Three.js Renderer**:
   ```powershell
   node scripts/render_3d_layout.mjs --series <slug> --episode <ep_id>
   ```
   - Spawns a shared Chromium instance with `threejs_browser_tabs` parallel WebGL pages.
   - Renders `guides_3d/<shot_id>_start_guide.png` and `<shot_id>_end_guide.png`.
   - Automatically validates: (a) camera not inside walls, (b) speaking character `visibility_ratio >= 0.60`, (c) Left-to-Right screen X order matches array order, and (d) writes exact `projected_head_bbox_start` / `projected_head_bbox_end` into `compiled_storyboard.json`.
5. **Verification**: Fix any camera coordinates flagged by the Raycast/Frustum check until all shots stamp `BLOCKOUT_3D_READY`.
