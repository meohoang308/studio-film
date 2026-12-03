# 3D Metric Dummies, Prop Proxies & Camera Frustum Rules

## 1. Canonical Dummy Palette (Never Overlap With Room Walls/Floors)
- **Slot 1 (Leftmost)**: `#FF007F` (Neon Magenta)
- **Slot 2 (Center-Left / Center)**: `#00E5FF` (Electric Cyan)
- **Slot 3 (Center-Right)**: `#FFD600` (Vivid Amber Yellow)
- **Slot 4 (Rightmost)**: `#FF6D00` (Bright Tangerine)
- **Hero Clue Props**: `#00FF66` (Neon Spring Green BoxGeometry sized to exact `cm / 100` meters)

## 2. Floor & Furniture Anchoring
- Always render a `0.60m x 0.60m` checkerboard/grout grid on `y = 0` so Nano Banana Pro locks perspective vanishing lines across 180-degree reverse cuts.
- Character mannequins consist of a torso cylinder (`72%` total height) + head sphere (`28%` total height) + nose direction cone so head tilt and eye-line direction are unmistakable in the 2D guide image.
