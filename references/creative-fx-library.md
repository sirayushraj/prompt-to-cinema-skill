# Creative-Coding FX Suite Reference (v17.0)

Zero-dependency, offline-ready, frame-deterministic implementations of 6 iconic creative-coding visual engines built into `assets/creative-fx-suite.js` and integrated into `assets/remocn-cinema-stage.html` + `scripts/remocn_renderer.py`:

| Engine | Inspiration | Visual Capability | Scene / Filter Key |
| :--- | :--- | :--- | :--- |
| **2D Rigid-Body Physics** | Matter.js | Gravity, wall/floor bounce, card collisions, falling & stacking word cards | `remocn_component: "physics_words"` |
| **Hand-Drawn Sketch & Hatch** | Rough.js | Double-stroke sketchy outlines, jittered arrows, diagonal hachure fills | `remocn_component: "rough_diagram"` |
| **Post-Processing Filters** | PixiJS · filters | RGB chromatic glitch bands, ASCII matrix field, engraved crosshatch | `--fx-filter glitch \| ascii_matrix \| crosshatch` |
| **Staggered Choreography** | Anime.js | Center-out staggered letter waves, elastic rotations, coordinated timelines | `remocn_component: "anime_choreo"` |
| **Watercolor & Charcoal** | p5.brush | Multi-layer translucent pigment bleed washes + multi-bristle charcoal strokes | `remocn_component: "watercolor_brush"` |
| **AI Activity Dotted Orbs** | thinking-orbs | 6 animated dotted orb states: `working`, `searching`, `solving`, `listening`, `composing`, `shaping` | `remocn_component: "thinking_orb"` |

## Quick Usage (Works for 5B+ Models)

Set `"remocn_component"` on any beat inside `brief.json` (or pass `--template creative_fx` to `scripts/remocn_renderer.py`) to showcase all 6 creative-coding engines deterministically at 24–60 fps:

```bash
python3 scripts/remocn_renderer.py --film film.json --outdir build_fx --template creative_fx --fps 24
```
