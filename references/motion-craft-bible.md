# Motion Craft Bible & 18-Engine Architecture (v24.0)

This reference unifies the motion design principles, film-directing craft, and open-source animation engine patterns integrated into `prompt-to-cinema-skill` v24.0.

## 1. Universal Motion Design Craft (LottieFiles + iart-ai)
- **Three Pillars**: Every shot must satisfy **Emotional Intent** (easing/timing/amplitude), **Visual Narrative** (Setup -> Action -> Resolution), and **Motion Craft** (physics, secondary motion, curved arcs).
- **Three Motion Layers (Mandatory)**: Never render flat single-layer motion. Always pair:
  1. **Primary** — Hero subject or headline action.
  2. **Secondary** — Follow-through shadows, accent bars, swinging scarves/pendulums, icon reactions.
  3. **Ambient** — Background life (`ProtonEmitter` dust motes/embers/bokeh, subtle camera drift, warm lamp glow).
- **Four Motion Personalities** (`scripts/motion_engine.py`):
  - `playful` (150-300ms, `ease-out-back`, 10-20% overshoot)
  - `premium` (350-600ms, `cubic-bezier(0.4,0,0.2,1)`, 0% overshoot)
  - `corporate` (200-400ms, `cubic-bezier(0.2,0,0,1)`, 0-3% overshoot)
  - `energetic` (100-250ms, `ease-out-expo`, 15-30% overshoot)
- **1/3 Choreography Rules & Stagger Budgets**:
  - Never move linearly for spatial movement (use cubic-bezier, spring, or `min_jerk`).
  - Entrances are **30-50% longer** than exits (`ease-out` enter, `ease-in` exit).
  - Total stagger across a group must stay **under 500ms** (`stagger_delays()`).
  - With 3+ elements, keep at most 1/3 actively moving simultaneously.

## 2. Film Directing & Pacing Craft (Lemo-Opuscar)
- **Judgment Order**: Sound -> Rhythm -> Camera -> Directing. Pretty frames alone are not a film.
- **Readability Hold Formula** (`readability_hold_sec()`):
  - Hold every subtitle >= `1.8s` and never shorter than `spoken_sec + 0.6s`.
  - After text finishes animating in, hold for `(letters / 15 + 1.5)s` in English (`characters / 4.5 + 1.5s` in CJK).
  - Hold title cards >= `4.0s`.
- **Sound & Silence**: Target `-14 LUFS`, include at least **two real silences / near-silences** before the emotional turn, and use **J-cuts / L-cuts** at least twice.
- **Burned-In Subtitle Naming**: When subtitles are burned into the video, name the sidecar `subtitles_<lang>.srt` (not `<video>.srt`) so media players do not double-render captions.
- **Code-Rig Continuity**: Blend poses smoothly via keyframes/easing—never snap poses inside an `if`.

## 3. Thin Ink-on-Paper Line-Art Craft (JDhruv14/line-art-animation)
- **Open-Stroke Limbs** (`scripts/line_art_engine.py`): Draw limbs as two bowed pen lines filled with paper tone, never ruler-straight closed tubes.
- **Planted-Foot Gait Solver (`GaitSolver`)**: Advance characters by `gait.speed * scale` per second so stance feet stay planted on the ground—never animate walking with free sine waves.
- **Continuous Day/Night Cycle (`daynight_palette(tau)`)**: Smoothly transition paper, ink, accent, and warm window/lamp glow from warm archival day -> golden sunset -> indigo night.

## 4. The 18-Engine Motion Matrix (Integrated Mapping)
| Engine / Skill | Core Strength | Where It Lives in `prompt-to-cinema-skill` v24.0 |
|---|---|---|
| **Remotion Skills** (`remotion-dev/skills`) | Declarative React video rules | `scripts/remocn_renderer.py`, `scripts/export_remotion_tsx.py` |
| **Motion Canvas** (`motion-canvas/motion-canvas`) | Generator-style `chain`/`parallel`/`stagger` timelines | `MotionTimeline` in `scripts/motion_engine.py` |
| **Motion** (`motiondivision/motion`) | Spring physics, FLIP layout transitions, `reducedMotion` | `spring_eval()`, `flip_rect()` in `motion_engine.py` & `motion-primitives.js` |
| **Ola** (`franciscop/ola`) | Velocity-preserving smooth interpolation (zero mid-flight snap) | `OlaValue` in `motion_engine.py` & `motion-primitives.js` |
| **Anime.js / Shifty / TweenJS** | Stagger budgets, cubic-bezier & material easing | `cubic_bezier()`, `stagger_delays()`, `MATERIAL_PHYSICS` |
| **Manim** (`ManimCommunity/manim`) | Progressive vector stroke draw-on & path morphing | `trim_polyline()`, `morph_polyline()` in `motion_engine.py` |
| **Two.js / Lottie Web / Konva** | 2D vector scenes, line-art rigs, interactive canvas | `scripts/line_art_engine.py`, `assets/creative-fx-suite.js` |
| **Proton** (`drawcall/Proton`) | Particle emitters & behaviors (embers, dust, snow, bokeh) | `ProtonEmitter` in `scripts/motion_engine.py` |
| **gifenc** (`mattdesl/gifenc`) | Palette-quantized compact animated GIF encoding | `scripts/gif_exporter.py` + `--export-gif` in `reel_director.py` & `video_factory.py` |
| **Three.js / LUME / Babylon.js / Blender / Godot** | 3D camera, isometric staging, rigged character depth | `assets/webgl-toon-renderer.html`, `assets/hypermotion-stage.html`, `scripts/studio_characters.py` |
