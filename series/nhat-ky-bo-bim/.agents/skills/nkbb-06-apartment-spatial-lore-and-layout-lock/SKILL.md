---
name: nkbb-06-apartment-spatial-lore-and-layout-lock
description: >-
  Canonical 4-zone 360-degree apartment architecture, fixed furniture-sandwich anchoring,
  metric human/baby/Pomeranian scale-horizon cage, and 3-setup sitcom smartphone camera
  layout lock for CAN_HO_GIA_DINH_MINH_LINH in series/nhat-ky-bo-bim.
---

# Apartment Spatial Lore & 360° Layout Lock (`nkbb-06-apartment-spatial-lore-and-layout-lock`)

*Locks the real-world Vietnamese young-family apartment **`CAN_HO_GIA_DINH_MINH_LINH`** (`78m²`, continuous warm natural-oak wood-laminate flooring, matte warm off-white walls, ceiling height `275cm`) across every episode and shot of `series/nhat-ky-bo-bim/` so furniture never teleports, duplicates, or breaks human/infant/Pomeranian scale.*

## 1. Canonical 4-Zone Apartment Map (`REF_SET_*` Empty Master Plates)
Every episode shot MUST reference its lighting-matched empty master room plate from `series/nhat-ky-bo-bim/flow_upload_refs/`:

1. **`SET_LIVING_PLAYMAT` (`REF_SET_LIVING_PLAYMAT.png` — Daylight Living Room Master)**:
   - **Back-Left Architectural Anchor**: Sliding aluminum-frame balcony glass door with slightly gathered off-white sheer curtains admitting soft natural daylight from left-back.
   - **Left-Center Back Anchor**: Light-beige fabric L-sofa (`seat height 43cm, armrest 60cm, backrest 82cm`) with soft cream throw pillows and a crumpled white cotton muslin baby burp cloth draped casually over the left armrest.
   - **Center Floor Zone**: Interlocking cream-and-light-grey EVA foam puzzle baby playmat (`1.8m × 2.0m`, `1.5cm` thick) laid flat over warm natural-oak wood-laminate flooring; pastel-blue baby wet-wipes pack, clear straw sippy cup, and two soft pastel stacking rings resting near the front-left mat edge.
   - **Right Wall (Architectural Sandwich Lock)**: Low warm-walnut veneer TV console (`height 48cm, length 1.6m`) strictly sandwiched between the back-right wall corner and the front-right open dining/kitchen walkway, holding a baby diaper pack, TV remote, and coiled white USB-C charging cord; matte off-state wall-mounted TV (`bottom edge 105cm`) centered above.

2. **`SET_LIVING_NIGHT` (`REF_SET_LIVING_NIGHT.png` — Nighttime Living Room Master)**:
   - **100% Identical Furniture & Playmat Coordinates** to `SET_LIVING_PLAYMAT` (balcony glass dark outside behind sheer curtains; identical beige L-sofa on left-center back, identical EVA foam playmat on center floor, identical walnut TV console on right wall).
   - **Lighting Shift Only**: Warm `3000K` corner floor lamp on left-back mixing unevenly with `4500K` cool-white hallway/kitchen LED spill from front-right (`ISO 640` natural smartphone shadow grain).

3. **`SET_KITCHEN_HIGHCHAIR` (`REF_SET_KITCHEN_HIGHCHAIR.png` — Open Kitchen & Dining Zone)**:
   - **Left Background Anchor**: White double-door family refrigerator (`height 178cm`) beside matte-white lower kitchen cabinets (`countertop 86cm`), light-grey subway-tile backsplash, stainless electric kettle, and white baby-bottle steam sterilizer + drying rack.
   - **Center-Right Foreground Anchor**: Warm natural-oak rectangular dining table (`height 75cm, 1.4m × 0.8m`) with tissue box and condiment caddy, 3 matching oak dining chairs (`seat 45cm, back 82cm`), and a **white-and-beechwood splayed 4-legged baby feeding highchair (`seat 54cm, plastic tray 72cm`)** anchored at the left-front head of the table with a pastel silicone catch-pocket bib draped on its backrest.

4. **`SET_BEDROOM_CRIB` (`REF_SET_BEDROOM_CRIB.png` — Master Bedroom & Baby Crib Zone)**:
   - **Left Anchor**: Compact natural-oak bedside nightstand (`height 50cm`) holding an insulated warm-water thermos flask, baby formula tin, wet-wipes packet, and a warm `2800K` plug-in wall nightlight.
   - **Center Anchor**: Low modern wooden queen bed (`mattress top 52cm, upholstered cream headboard 98cm`) with rumpled light-grey/oat cotton duvet and mismatched pillows.
   - **Right of Bed (Architectural Sandwich Lock)**: Natural beechwood slatted baby crib (`rail top 88cm, mattress 42cm`) pressed flush beside the right side of the queen bed, strictly sandwiched between the bed's right edge and the curtained bedroom window on the far right, with breathable mesh liner and a small soft bear plush tucked in the corner.

## 1B. Four Canonical Outdoor Outing Zones (`SET_OUTDOOR_*` — Weekends & Holidays)
To keep the feed visually fresh on weekends (`Cuối tuần`) and holidays (`2/9`, `30/4`, `1/6`, `Trung Thu`, `Noel`, `Tết Du xuân`) without breaking identity or metric scale, use these 4 official outdoor zones defined in `apartment_unit_spec.json` (chaining Shots 2–4 to `KF_<master_sid>` and using `IPHONE_ISP_OUTDOOR_DAY/NIGHT` + `RAW_PHONE_OUTDOOR_AUDIO_LOCK`):
1. **`SET_OUTDOOR_PARK_LAWN`**: Urban Hanoi lakeside park lawn — slatted wooden park bench (`seat 45cm, back 80cm`), checkered cotton picnic mat (`2cm`), compact beige-grey baby stroller (`seat 52cm, canopy 96cm, handlebar 100cm`), leafy shade trees legible in deep `24mm` focus.
2. **`SET_OUTDOOR_CAFE_GARDEN`**: Morning Vietnamese garden/sidewalk cafe patio — woven-rattan chairs (`seat 42cm, back 78cm`), low cafe table (`height 68cm`) with condensation-beaded iced milk-coffee glasses, baby stroller (`52/100cm`) parked flush beside table.
3. **`SET_OUTDOOR_SUPERMARKET_CART`**: Vietnamese family supermarket aisle — metal grocery shelves (`165cm`), standard family shopping cart (`child seat 68cm, basket rim 88cm, handle 98cm`), flat `4500K` commercial fluorescent overhead lighting.
4. **`SET_OUTDOOR_FESTIVE_PROMENADE`**: Evening pedestrian street (`phố đi bộ`) — low granite planter ledge (`46cm`), baby stroller (`52/100cm`), decorative street lamp (`230cm`), warm `3000K` festive string lights mixing with `4800K` storefront LED spill (`ISO 640`).

## 2. Strict Metric Scale-Horizon Cage (Zero Size Drift Across Shots)
Every Phase 1 prompt and `guides_3d/<shot_id>_start_guide.png` framing blueprint MUST obey this physical height ladder (`cm` above floor):
- **`@ThuCungMochi` (Cream Pomeranian `26cm`)** < Sofa seat (`43cm`) & Walnut TV console (`48cm`) — ALWAYS real 4-legged small fluffy dog, NEVER inflated to Corgi/Husky size!
- **`@BeDau` (9-month baby seated `44cm` / standing length `71cm`)** ≈ Sofa seat (`43cm`), strictly below Walnut TV console (`48cm`) when seated on the EVA playmat — NEVER aged into a toddler!
- **Low furniture horizon**: Sofa seat (`43cm`) < TV console (`48cm`) < Nightstand (`50cm`) < Queen bed mattress (`52cm`).
- **Mid furniture horizon**: Highchair tray (`72cm`) < Dining table (`75cm`) < Sofa backrest (`82cm`) < Kitchen counter (`86cm`) < Crib rail (`88cm`).
- **`@ChiKem` (4yo big sister standing `102cm`)** — head ~27cm above dining tabletop (`75cm`), shoulder ~58% of dad's height.
- **Adult height hierarchy**: **`@BaMai` (`156cm`)** < **`@MeLinh` (`162cm`)** < **`@BoMinh` (`176cm`)** < White double-door refrigerator (`178cm`) < Door frame (`210cm`) < Ceiling (`275cm`).

## 3. Sitcom Smartphone 3-Setup Camera & Axis Law
- **Max 3 Locked Camera Setups Per Room**:
  1. `CAM_A_WIDE_24MM`: Master establishing handheld `24mm` doorway/corridor POV capturing Left-to-Right occupancy and room landmarks.
  2. `CAM_B_LEFT_SUBGROUP`: Stepped-in `3/4` medium shot favoring the Left-side subject (`@BoMinh` / `@MeLinh` / `@BaMai`) while keeping the background wall strictly consistent with the master plate.
  3. `CAM_C_RIGHT_CLOSE`: Stepped-in medium-close / reaction insert favoring the Right-side subject (`@BeDau` / `@ChiKem` / `@ThuCungMochi`) with only the edge of the Left-side companion's sleeve/prop visible on far left.
- **180° Left-to-Right Axis Lock**: Once character A is positioned Left and character B is positioned Right in Shot 1 (`characters_left_to_right`), maintain that Left-to-Right screen side across all reverse/reaction cuts in the same scene.
- **Zero Duplicate or Floating Furniture**: Never spawn a second sofa, second crib, or stray foreground chair blocking subjects. Every Phase 1 shot chains `[REF_SET_<ROOM>, KF_<MASTER_SID> (shots 2+), REF_<CHAR>...]` (<= 6 photographic chips) while generating `guides_3d/<shot_id>_start_guide.png` on disk for metric layout verification.
