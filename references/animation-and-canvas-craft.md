# Pure-Code Animation and Canvas Craft Guide

Use this reference in Phase 2 and Phase 3 to render genuine, cinema-grade 24 fps animation entirely in code — with zero AI image slideshows and zero crude PIL stick-men.

## 1. Primary Engine: Headless Browser (`scene.html` + `render_canvas_film.py`)

Whenever Playwright/Chromium is available, author a single self-contained `scene.html` that uses **HTML5 Canvas 2D**, **animated SVG**, or **Three.js WebGL** and exposes one deterministic global function:

```html
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>html,body{margin:0;padding:0;overflow:hidden;background:#000}canvas{display:block}</style>
</head>
<body>
<canvas id="c"></canvas>
<script>
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
window.renderFrame = function(frame, totalFrames, timeSec, width, height) {
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width; canvas.height = height;
  }
  // Deterministically draw frame using timeSec (NEVER Date.now() or requestAnimationFrame)
};
</script>
</body>
</html>
```

Why this beats Python `PIL` for animation:

- **Silky Optical Lighting**: Native `ctx.createRadialGradient()`, `ctx.shadowBlur`, and `ctx.globalCompositeOperation = 'lighter'` / `'screen'` produce lush volumetric glows, backlit windows, wet street reflections, and atmospheric haze in 3 lines of code.
- **Expressive Bézier Art**: Smooth `bezierCurveTo()` silhouettes for hair, coats, rolling hills, billowing clouds, coffee steam, and stylized characters — never blocky triangles or jagged ellipses.
- **True 3D Consistency (Three.js)**: For multi-angle scenes, build ONE 3D toon-shaded scene (`MeshToonMaterial` + directional rim light) and move the virtual camera between wide, close-up, and aerial shots for 100% consistent proportions.
- **A24-Style Kinetic Typography**: Native browser font rendering with crisp kerning, `letter-spacing`, smooth opacity/blur transitions, and exact baseline alignment.

## 2. Deterministic Animation Rules (Zero Flicker)

- **Never use `Date.now()`, `performance.now()`, or `Math.random()` inside `renderFrame`**: Always drive motion from `timeSec` and use a deterministic PRNG (`mulberry32(seed)`) for stars, rain streaks, dust motes, clouds, and window lights.
- **Continuous Micro-Life in Every Shot**: Even in quiet emotional shots, animate at least 3 subtle elements simultaneously: (1) eased camera push-in/drift (`easeInOutCubic`), (2) environmental motion (falling rain streaks, rising steam curls, drifting clouds, swaying trees, flickering warm lamp), and (3) subject life (breathing shoulder rise, blinking eyes, pen moving across paper, head turning toward dawn light).

## 3. Two Proven Pure-Code Visual Styles

Choose the style that fits the user's script best:

### Style A: Atmospheric Stylized 2D / 3D Cinema (Ghibli / Makoto Shinkai / Indie Animation)

- Best for stories with characters, journeys, nature, sci-fi, or emotional arcs.
- Compose back-to-front in 4 parallax layers: (1) Multi-stop sky gradient + soft radial sun/moon bloom + drifting Bézier clouds, (2) Hazy distant horizon/skyline (`0.25x` parallax), (3) Midground stage with grounded props, cast shadows, and stylized backlit silhouette/cel-shaded character (`1.0x`), (4) Environment-matched dark foreground framing (`1.35x` — tree trunks in forests, building edges in cities, window mullions indoors).
- Keep character faces stylized and cohesive (backlit silhouettes, side-profile Bézier contours, expressive eyes/brows, natural sloped shoulders and hands) rather than geometric primitives.

### Style B: A24 Editorial & Kinetic Motion Cinema

- Best for personal monologues, founder stories, essays, poetry, or when running without a headless browser.
- Pair rich living atmospheric backdrops (rain-streaked night glass with warm city bokeh, glowing desk lamp over a sketchbook, dawn light breaking across a misty skyline) with restrained theatrical serif/sans typography placed cleanly in negative space (`>=12%` horizontal margins, max 2 short lines, zero gray subtitle bars).

## 4. Fallback Mode (No Headless Browser Available)

If `scripts/render_canvas_film.py` reports that Playwright/Chromium is unavailable, fall back to `scripts/cinema_engine.py`:

- Focus on **Style B (Atmospheric Worlds + Grounded Environmental Shots + A24 Kinetic Typography)** and clean backlit silhouettes.
- **Never** draw crude geometric PIL human faces or handless stick figures.
- Always match `ScenePainter.draw_foreground_framing(env_type="forest" | "urban" | "interior" | "none")` to the actual setting, use Gaussian `draw_glow()`, and ground all props on real surfaces with cast shadows.
