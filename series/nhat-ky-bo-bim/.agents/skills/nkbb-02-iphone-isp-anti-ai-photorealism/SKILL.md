---
name: nkbb-02-iphone-isp-anti-ai-photorealism
description: >-
  Anti-AI-sheen consumer smartphone ISP & lens provenance skill distilled from GitHub
  realistic-video-prompting, realistic-ugc-video, and smixs/visual-skills. Eliminates the synthetic
  "AI stock-photo / showroom" look in Nano Banana 3 and Google Flow Omni/Veo by banning paradoxical
  tokens (photorealistic, 8K, cozy, minimalist, bokeh) and enforcing 24mm f/1.8 deep small-sensor DoF,
  uncorrected household white balance, ISO 640 shadow grain, human skin/hair imperfections, and
  lived-in baby-apartment micro-clutter.
---

# iPhone ISP & Anti-AI Photorealism Lock (`nkbb-02-iphone-isp-anti-ai-photorealism`)

*Distilled from GitHub `realistic-video-prompting`, `realistic-ugc-video`, `smixs/visual-skills`, and empirical audit of our `saodoingoi731@gmail.com` Flow baby test (`lessons.md`).*

## 1. The Paradoxical Token Ban-List (HARD LINTER FIREWALL)
Never include any of the following tokens in `nhat-ky-bo-bim` Nano Banana or Omni/Veo prompts — they actively push Google's image/video diffusion models into glossy commercial CGI, airbrushed skin, or clay animation:
- **BANNED AI-Sheen Tokens**: `photorealistic`, `hyperrealistic`, `hyperdetailed`, `8k`, `4k`, `uhd`, `ultra sharp`, `cinematic lighting`, `studio lighting`, `cozy evening light`, `warm cozy`, `minimalist modern`, `dreamy bokeh`, `creamy bokeh`, `shallow depth of field`, `portrait mode`, `perfect skin`, `flawless`, `flawless skin`, `glamorous`, `airbrushed`, `beauty filter`, `editorial`, `commercial`, `stock photo`, `unreal engine`, `masterpiece`, `porcelain skin`, `doll-like`, `bug-eyed`, `unhinged jaw`, `wailing meltdown`.
- **BANNED Cross-Series Clay Contamination Tokens**: `clay`, `claymation`, `plasticine`, `aardman`, `laika`, `stop-motion`, `stopmotion`, `12fps`, `filmed on twos`, `matte-clay`, `vinyl miniature`, `puppet`, `diorama`, `bead eyes`.

## 2. Consumer Smartphone ISP & Optics Provenance (Required in Every Phase 1 & Phase 2 Prompt)
Replace vague realism adjectives with concrete consumer phone-camera physics:
1. **Lens & Deep Small-Sensor Focus**:
   - `"Raw unedited vertical 9:16 smartphone home video still captured on a consumer iPhone main 24mm f/1.8 wide-angle camera: deep small-sensor hyperfocal sharpness keeping BOTH foreground subjects and the lived-in apartment background ~85%-90% legible in focus (strictly ZERO fake DSLR creamy background blur / ZERO portrait bokeh!)."`
2. **Uncorrected Mixed Domestic Lighting & Auto-Exposure**:
   - Real homes NEVER have balanced three-point softboxes. Always describe **uneven, slightly imperfect everyday household light**:
     - *Night/Late Evening*: `"Mixed uncorrected indoor household light: slightly harsh 4500K cool-white kitchen hallway LED spilling from one side against a dim 3000K corner table lamp, slight auto-exposure highlight clipping on bright plastic and wall edges, faint authentic ISO 640 smartphone CMOS shadow luminance grain in darker corners, natural neutral-cool smartphone auto white balance (NO warm golden-orange movie filter)."`
     - *Daytime*: `"Uneven natural apartment window daylight slightly overexposing the sheer curtain edge while indoor corners stay in flat everyday shadow, uncorrected Rec.709 phone auto white balance, faint natural sensor grain in shadows (NEVER prompt 'bright cheerful', 'lively catchlights', or 'vibrant colors' — proven in ep25 A/B audit to trigger glossy commercial AI sheen)."`
3. **Zero Symmetry / Casual Framing**:
   - Frame subjects slightly off-center (`1°–1.5°` subtle imperfect handheld horizon tilt), with normal ceiling/floor headroom as a real parent quickly pulls out their phone.

## 3. Authentic Human Skin, Hair & Fabric Imperfection Lock
- **Dad (`@BoMinh`)**: Messy flattened bedhead hair with stray strands, faint dark under-eye fatigue rings, natural facial pores & slight nose T-zone oil shine, light jawline stubble, slightly wrinkled washed heather-grey cotton T-shirt with a mildly stretched neckline, natural posture slump.
- **9-Month Baby (`@BeDau`)**: Fine wispy black baby hair with a few damp stray strands stuck to forehead, authentic slightly uneven chubby cheek creases and tiny wrist/ankle baby skin rolls, natural faint moisture/drool sheen on lower chin, slightly rumpled snap-button oat-cream cotton romper bunched over a real bulky diaper, zero airbrushed porcelain doll skin.
- **Mom (`@MeLinh`)**: Loose everyday hair pinned in a matte claw clip with flyaway hairs around temples, bare real everyday skin without studio makeup, oversized faded home cotton tee.

## 4. Lived-In Baby-Apartment Micro-Clutter Law (Anti-IKEA-Showroom Rule)
AI models default to sterile spotless showrooms. Every room wide or medium shot in `nhat-ky-bo-bim` MUST explicitly embed **at least 3 everyday lived-in baby-home clutter anchors** from `apartment_unit_spec.json`:
- Half-open pastel-blue baby wet-wipes pack (`gói khăn ướt mở nắp`) lying on the EVA playmat edge.
- Toppled clear plastic sippy cup with straw half-full of water.
- Crumpled white muslin burp cloth tossed casually over the beige sofa armrest.
- Interlocking cream-grey EVA foam puzzle playmat with visible seams and one corner slightly lifted.
- Tangled white USB-C phone charging cord or stray silicone teething toy / stacking rings on the floor.
- Slightly crooked sheer window curtain or misaligned dining chair.
