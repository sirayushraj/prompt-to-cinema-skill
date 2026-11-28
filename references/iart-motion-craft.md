# Motion Design Craft, Liquid Glass, Data-Viz & Beat-Sync Guide (v19.0)

Inspired by [`iart-ai/motion-skills`](https://github.com/iart-ai/motion-skills), these five rules elevate every `/cinema`, `/reel`, `/edit`, `/factory`, and `/stickman` output from "generic motion" to deliberate studio craft:

1. **Asymmetric Timing**: Entrances arrive gracefully (`ease-out`, `cubic-bezier(0.16, 1, 0.3, 1)` ~400ms); exits leave promptly (`ease-in` ~220ms). Never use slow symmetric linear fades.
2. **GPU-Composited Motion Only**: Animate `transform`, `opacity`, `filter`, and `clip-path` — never animate layout properties (`width`, `height`, `top`, `left`).
3. **Liquid Glass Material (`liquid_glass` component)**: Frosted translucent cards over rich shader backdrops, rimmed with a bright specular border and a moving diagonal refraction sheen sweep.
4. **Frame-Accurate Data-Viz & Math Curves (`data_chart` component)**: Plot real numbers or mathematical curves with animated axes, SVG stroke draw-on, a glowing tracer dot riding the curve, shaded gradient area, and live value badge.
5. **Beat-Sync Editing & The Retention Contract (`scripts/beat_sync.py`)**:
   - Run `python3 scripts/beat_sync.py <audio_or_video>` to lock zoom punches and cuts onto exact musical transients.
   - **One idea per short**. Open an intriguing loop in the first 3 seconds, close it at the end, and eliminate every second of dead air.
