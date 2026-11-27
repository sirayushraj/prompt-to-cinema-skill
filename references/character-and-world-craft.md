# Character Consistency and World Craft Guide (v2)

Use this reference in Phase 2 and Phase 3 to maintain rock-solid character identity, organic painterly detail, and grounded environments across every shot.

## 1. Single-Source Character Identity Lock

Character drift (faces, outfits, or proportions changing between shots) immediately breaks immersion. Before rendering Shot 1, lock a **Character DNA Sheet**:

1. **Silhouette Proportions**: Exact head-to-body ratio, shoulder width, torso taper, and limb lengths.
2. **Locked Color Tokens**: Exact RGB hex values for skin/armor base, shadow tone, hair/cloak, secondary trim, and glowing focal accent.
3. **Unmistakable Signature Detail**: One iconic silhouette element visible from every angle (mossy shoulder tree + spoked chest wheel, long trailing scarf, brass lantern, hooded parka with warm drawstring, glowing visor).
4. **Anatomical Completeness**: Every humanoid character MUST have a distinct neck, sloped shoulders, tapered torso, articulated upper/lower arms, and visible hands (never a floating oval head on a rectangle or a stump arm with no hand).

## 2. Choosing Your Rendering Tier

### Tier 1: 3D Toon / Cel-Shaded WebGL (Three.js) or Blender (Best Quality)

When a headless browser (Playwright/Puppeteer/Chromium) or Blender Python is available:

- Construct **ONE 3D articulated character rig** and **ONE 3D environment** using `THREE.MeshToonMaterial` (with a 3-band nearest-neighbor `DataTexture` gradient map) + inverted-hull ink outlines + soft `UnrealBloomPass`.
- Shoot all 10 to 15 shots simply by repositioning the `THREE.PerspectiveCamera` (wide valley, shoulder close-up, rear 3/4 thruster view, top-down aerial, cloud tracking). This guarantees **100% character and prop consistency** across every angle, just like *The Moss Keeper*.
- Advance animation deterministically by `frame / 24.0` (never `Date.now()`), capture each frame PNG, and pipe into FFmpeg.

### Tier 2: Painterly 2D Python Engine (`scripts/cinema_engine.py` v2)

When running in a pure Python + Pillow + FFmpeg environment:

- Use `draw_human_bust()` / `draw_cel_limb()` with soft directional shading and ink outlines — never draw harsh 50/50 split circles for faces.
- Use `ScenePainter.draw_painterly_cluster()` for organic foliage, moss, clouds, and smoke (multi-tone overlapping stippled clusters with sunlit top highlights and deep shadow bases).
- Always use `ScenePainter.draw_glow()` (which applies real Gaussian blur) instead of raw concentric circles.
- Ground every prop (desk, laptop, notebook, lamp, teacup) onto a perspective plane with a soft cast shadow.

### Hybrid AI-Image Safeguards (If Using Image Generation)

If an environment uses image generation tools for matte backgrounds or portraits:

- Pass the exact same character reference image to every shot generation so facial identity never drifts.
- Never output static slideshows: separate foreground/background or apply smooth eased Ken Burns camera motion (`1.0x -> 1.10x`), drifting dust/rain/light-ray overlays, and subtle film grading across every frame.

## 3. Environment-Matched 4-Layer World Stack

Draw every scene strictly back-to-front and match Layer 4 framing to the setting:

1. **Layer 1 - Sky & Celestial Bloom**: Multi-stop gradient (`sky_top -> sky_horizon`) + Gaussian sun/moon bloom + painterly cloud bank.
2. **Layer 2 - Distant Horizon (Aerial Perspective)**: Mountain ridges or city skyline silhouettes blended 40% to 65% into `palette.mist`.
3. **Layer 3 - Midground Stage, Mist & Characters**: Ground/floor plane, cast shadows, rolling mist bands, grounded props, articulated hero, and small companion creature.
4. **Layer 4 - Environment-Matched Foreground & VFX**:
   - `forest`: Dark flanking tree trunks, overhanging leafy boughs, swaying vines, foreground grass blades.
   - `urban`: Dark flanking building edges, rooftop railings, distant bokeh streetlamps, overhead power lines.
   - `interior`: Window mullions, desk lamp edge, blurred foreground book/cup silhouette.
   - `cliff`: Dark jagged rock ledges, sea spray mist, windswept grass.

## 4. Deterministic Seeding Rule

Always pass fixed integer seeds (`random.Random(seed)`) for clouds, foliage, stars, rust patches, and particles so nothing flickers at 24 fps.
