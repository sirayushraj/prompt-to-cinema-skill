# Character and World Craft Guide

Use this reference during Phase 2 (Design Bible) and Phase 3 (Scene Rendering) to build original, expressive characters and atmospheric worlds purely in code without relying on external sprite sheets.

## 1. Silhouette-First Character Design

A character reads as iconic even at 5% screen height when its silhouette has unmistakable shape contrast. Before drawing details, define 3 silhouette traits:

1. **Primary Mass Ratio**: Example: broad rounded shoulders + narrow waist (giant/guardian), tall triangular cloak + wide hat (traveler), compact round body + long scarf (child/explorer), sleek angular frame + trailing wings (aerial mech/creature).
2. **Signature Secondary Appendage**: Something that responds to wind, gravity, or motion with a 0.2s phase lag (a scarf, cloak hem, moss-covered shoulder tree, lantern on a staff, flowing hair, glowing thruster rings).
3. **Focal Core / Eyes**: One luminous high-contrast accent point (`accent_glow`) that draws the viewer's eye immediately in every shot.

## 2. Articulated Joint Rigging (No Stick Figures)

Represent every character with a hierarchical joint skeleton anchored at the `pelvis` or `root (x, y)` in world coordinates:

- `pelvis` -> `spine_mid` -> `chest` -> `neck` -> `head`
- `chest` -> `shoulder_L/R` -> `elbow_L/R` -> `hand_L/R`
- `pelvis` -> `hip_L/R` -> `knee_L/R` -> `foot_L/R`

Drive poses with clean keyframe dictionaries (joint angles in degrees) and interpolate between `pose_start` and `pose_end` using `ease_in_out_cubic(progress)`. Always layer subtle continuous life on top:

- **Breathing Cycle**: `chest_y += 2.5 * sin(time_sec * 1.8)`, `shoulder_angle += 1.5 * sin(time_sec * 1.8)`.
- **Wind / Cloth Sway**: For scarves, hair, or hanging vines, chain 4 to 6 control points where point `i` offsets by `amp * (i / N) * sin(time_sec * 3.2 - i * 0.7)`.

## 3. The 3-Tone Cel-Shading Recipe

Flat single-color polygons look like clip art. Give every limb, torso, head, and prop a painted anime/cel finish using 4 quick passes (implemented in `scripts/cinema_engine.py`):

1. **Base Fill**: Draw the tapered capsule or polygon in the object's midtone color.
2. **Shadow Pass**: Offset a clipped or inner-edge polygon away from the key light direction (typically lower-left or lower-right) filled with a cooler, darker shade (`mix(base, palette.shadow, 0.45)`).
3. **Rim-Light Pass**: Draw a thin (`2-4 px`) crisp highlight stroke along the edge facing the key light using `palette.rim_light`. This separates characters cleanly from dark or misty backgrounds.
4. **Ink Outline**: Wrap the silhouette in a dark, warm-charcoal ink contour (`#23201e` or `#1a2029`, width `2-3 px` at 1080p, never harsh pure `#000000`).

## 4. Organic Texture Overlays

To make procedural art feel hand-crafted rather than geometric:

- **Moss, Foliage, and Clouds**: Never draw a single circle. Cluster 5 to 12 overlapping ellipses of varying radii with seeded jitter, shaded darker on the bottom cluster and brighter (`rim_light`) on the top edge.
- **Weathering and Cracks**: Add 3 to 6 short tapered dark-brown/rust strokes across armor, stone, or wood using a deterministic random seed per object so textures never flicker frame-to-frame.
- **Additive Glow / Bloom**: For lanterns, eyes, sun cores, or magic sparks, draw 3 concentric translucent ellipses on an RGBA overlay layer (`alpha = 28`, `alpha = 65`, `alpha = 180` core) and alpha-composite onto the scene.

## 5. The 4-Layer Environment Stack

Compose every scene strictly back-to-front so atmospheric depth emerges automatically:

1. **Layer 1 - Sky and Celestial Light**: Vertical multi-stop gradient (`sky_top` -> `sky_horizon`), soft radial sun/moon bloom, and 2 tiers of drifting clouds (lit top edge in `rim_light`, soft shadow underside).
2. **Layer 2 - Far Horizon Silhouettes**: Distant mountain ridges, forest canopies, or city skylines generated with layered sine/Perlin-like ridge curves. Tint 40% to 65% toward `palette.mist` so they recede naturally (aerial perspective).
3. **Layer 3 - Midground Stage, Mist, and Hero**: The ground plane, hero architecture/trees, ground-hugging translucent mist bands, cast shadows, and all articulated characters + companion creatures.
4. **Layer 4 - Foreground Framing and Atmosphere**: Dark silhouetted tree trunks, overhanging leaves/vines, grass blades at the bottom edge, volumetric sunbeams (diagonal translucent light shafts), and drifting particles (leaves, dust motes, embers, rain).

## 6. Deterministic Seeding Rule (Anti-Flicker)

Every procedural cloud, tree, wildflower, star, crack, or moss tuft MUST use a fixed deterministic seed (`random.Random(seed_id)`). Never call unseeded `random.random()` inside a per-frame drawing function, or foliage and textures will strobe violently at 24 fps.
