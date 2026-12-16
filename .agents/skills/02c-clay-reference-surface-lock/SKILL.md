---
name: 02c-clay-reference-surface-lock
description: Reference-Sheet Physical Plasticine Surface Audit (inspired by smixs/visual-skills image art-direction). Ensures all character turnarounds (REF_*) and room plates match canonical matte clay texture (REF_XAM_DAI_CA) and enforces SHA1 versioned Flow upload chips.
---

# Clay Reference Surface Lock (`02c`)

## Purpose
In multi-chip Nano Banana Pro / Flow image-to-image generation, pixel surfaces in uploaded `REF_*.png` sheets dominate text adjectives 10:1. Smooth PVC/CGI shading or white specular eye highlights in any `REF_*` sheet pulls the opening scenes away from authentic stop-motion clay.

## Hard Rules
1. **Canonical Material Anchor (`REF_XAM_DAI_CA.png`):** All character turnaround sheets (`REF_BO_COI.png`, `REF_MUOP_CAM.png`, `REF_ME_VUONG.png`, `REF_BA_TRON.png`, `REF_CAU_VANG.png`, `REF_CUC_BOT.png`, `REF_GA_NHON.png`) MUST visibly exhibit hand-sculpted chalky matte plasticine facets and subtle thumbprints matching `REF_XAM_DAI_CA.png`, with ZERO glossy PVC/vinyl specular highlights.
2. **Mướp Cam Bead-Eye Lock:** `REF_MUOP_CAM.png` MUST have tiny solid matte-black clay bead eyes (strictly ZERO white sclera rings) and strict 1:3 compact head-to-belly pear proportions.
3. **Physical Diorama Set Plates:** `REF_SET_*.png` base plates (including `REF_SET_LIVING_V2.png`) MUST be rendered as miniature tabletop stop-motion film sets (matte plaster walls, matte balsa floor planks, matte fabric/wood props) with zero smooth architectural CGI polish.
4. **Universal Content-Hash Upload Versioning:** `scripts/flow_browser_zero_token.mjs` MUST SHA1-version **every** `REF_*` chip (`chipName.startsWith("REF_")`) in `resolveVersionedChip()` so updated clay references never collide with stale Flow gallery chips.
5. **Gate Check (`04d`):** Phase 1 `verify_perceptual_and_master_qc.py --mode keyframe` audits `[04d-SPECULAR-CLAY]` (`muop_specular_pct`) and `[04d-CAT-SCLERA]` on `MUOP_CAM` crops.
