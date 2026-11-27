# Character and World Craft Guide

Use this reference during Phase 2 (Design Bible) and Phase 3 (Scene Rendering) to build cohesive, recognizable characters and grounded atmospheric worlds.

## 1. Character Identity Lock

Whether rendering procedurally in code or compositing AI-generated artwork, lock a **Character DNA** before Shot 1 so the protagonist never drifts between scenes:

1. **Primary Silhouette**: Clear head-to-body ratio, sloped shoulders, neck, tapered torso, and visible hands (never floating oval heads on boxes or handless arm stumps).
2. **Locked Color Tokens**: Exact hex values for skin/armor base, hair/hood, outfit, and one recurring accent motif.
3. **Signature Secondary Detail**: One recognizable detail that reacts gently to wind or breathing (a scarf, hoodie drawstrings, cloak hem, mossy shoulder tree, lantern, or notebook).
4. **Hybrid Image Consistency**: If using image generation tools, reuse the exact same character reference image and lighting descriptors in every prompt, generate in `1.85:1` widescreen, and always animate each frame with `animate_still_ken_burns()` so no shot is static.

## 2. Articulated Joint Rigging and Soft Cel-Shading

Represent animated 2D characters with a hierarchical skeleton anchored at `pelvis` or `root (x, y)` and interpolate poses with `ease_in_out_cubic(progress)`:

- Layer subtle **breathing** (`chest_y += 2.0 * sin(time_sec * 1.8)`) and **cloth/foliage sway** so characters feel alive.
- Use **soft directional shading + crisp rim light + dark charcoal ink outline** (`#1e1c22`) instead of harsh 50/50 split oval faces or flat single-color fills.

## 3. Grounded Props and Organic Details

- **Ground Every Prop**: Laptops, notebooks, mugs, chairs, and lanterns must rest on a visible desk, table, floor, or hand with a subtle cast shadow underneath. Never float props in empty space.
- **Smooth Optical Glow**: Always use `ScenePainter.draw_glow()` (which applies Gaussian blur) for lamps, eyes, sun blooms, and screens so light falls off smoothly with zero concentric ring banding.
- **Organic Clusters**: Build clouds, foliage, and moss from overlapping multi-tone ellipses with seeded jitter rather than single flat circles.

## 4. Environment-Matched 4-Layer World Stack

Compose every scene strictly back-to-front:

1. **Layer 1 - Sky and Celestial Light**: Vertical gradient (`sky_top -> sky_horizon`), Gaussian sun/moon bloom, and drifting clouds.
2. **Layer 2 - Distant Horizon**: Mountains, treeline, or city skyline blended 40% to 65% into `palette.mist` for aerial perspective.
3. **Layer 3 - Midground Stage, Mist, and Characters**: Ground/floor plane, cast shadows, soft mist bands, grounded props, and characters.
4. **Layer 4 - Environment-Matched Foreground**: Call `ScenePainter.draw_foreground_framing(env_type=...)` matching the actual world (`"forest"` for woods, `"urban"` for city streets, `"interior"` for rooms/windows, `"none"` for open framing). Never overlay forest trees onto a city or indoor room.

## 5. Deterministic Seeding Rule

Every procedural cloud, tree, window light, star, or particle MUST use a fixed deterministic seed (`random.Random(seed_id)`) so nothing flickers at 24 fps.
