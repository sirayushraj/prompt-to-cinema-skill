# Anatomy-Infused Isometric Craft & Physical Metaphor Guide (v10.0)

Inspired by [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy), apply these five studio craft rules across both **`/reel` (HyperMotion)** and **`/cinema`**:

## 1. Invent a Working Physical Object (Not Flat Boxes & Arrows)
Never explain a concept with plain floating text boxes when a **physical mechanism** can embody the idea:
- **Bank balance / Startup runway** → A pressurized **isometric glass fuel tank** draining down to reserve while an analog pressure needle swings into the red zone (`$12.40`).
- **90-day commitment / Countdown** → An **isometric mechanical split-flap console** with a spinning brass gear and 5 extruded 3D LED milestone toggles lighting up.
- **Family pressure / Notifications** → A **3D isometric smartphone** physically vibrating on a desk slab with concentric signal rings.
- **Series hook / Finale** → An **isometric twin-reel cinema projector** casting a volumetric golden beam.
- **Tech / AI explainers** → A pin-tumbler lock (cache hit/miss), a gantry plotter (GPU batching), or a glass valve manifold (rate limiting).

## 2. Strict 4-Tone Isometric Shading & Painter's Depth Order
Every isometric solid (`isoBox`, `isoCyl` in `assets/hypermotion-stage.html`) uses four coordinated tones:
1. **Top face**: Brightest key-lit surface.
2. **Left face**: Clean midtone.
3. **Right face**: Cooler deep shadow.
4. **Edges**: Subtle white specular highlight on the front top ridge (`rgba(255,255,255,0.45)`) + crisp `#14161C` dark ink contour.
Always paint strictly back-to-front (pedestal -> liquid core -> translucent glass wall -> top cap -> readout badge) so zero parts clip or float in mid-air.

## 3. Single Shared Model Drives Both Mechanics & Readouts
Every number shown on the top-right readout badge (e.g., `$12.40`, `DAY 42/90`, `RESERVE: 12%`) is computed from the exact same `fuel` / `p` / `cueSpring` variable that drives the physical liquid level, needle angle, and LED keys.

## 4. Zoom-In Joint & Craft Verification (`qa_closeups.jpg`)
Just like Anatomy zooms into every joint before shipping, `scripts/qa_audit.py` automatically outputs `qa_closeups.jpg` (a 2×2 close-up grid of the HUD, Isometric Stage Machine, Caption Box, and Pixel Avatar) alongside `qa_contact_sheet.jpg` so you can verify crisp alignment and zero overlapping text.
