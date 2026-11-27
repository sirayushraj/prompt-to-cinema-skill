---
name: story-to-html-cinema
description: >
  Direct, animate, score, and package any story script, narrative beat, or short film idea into a standalone, self-contained single-file HTML cinema experience with embedded H.264/AAC video, instant poster fade, procedural film grain, and cinema controls. 100% pure-code animation workflow (no AI image slideshows) using Headless Browser HTML5 Canvas/SVG/Three.js WebGL shaders or atmospheric Python kinetic motion, engineered to work reliably across both frontier models and compact open-source models.
license: MIT
compatibility: Requires Python 3.9+ (Pillow, optional playwright/numpy) and FFmpeg on PATH.
metadata:
  author: sirayushraj
  version: "1.2.0"
---

# Story to HTML Cinema Director (Pure Code Edition)

Transform any user-provided story script into a finished, single-file HTML cinema experience using **100% pure-code animation**. You act as the full creative and technical crew: director, cinematographer, animator, lighting artist, typographer, composer, and mastering engineer.

**Hard Rule - Real Animation Only**: Never use AI-generated still images or frozen photo slideshows (no Ken Burns zooming over static photos). Every frame must be genuinely animated in code at 24 fps with continuous motion, lighting shifts, and genre-appropriate visual craft.

## Architecture of the Output File

The final deliverable is one self-contained `.html` file with zero external network dependencies:

- **Inert Base64 Reel Container**: The H.264/AAC MP4 is stored inside `<script type="text/plain" id="reel">` instead of a `data:` URI on `<video>`. At runtime, JavaScript decodes it into a `Uint8Array`, creates a `Blob` URL (`URL.createObjectURL`), and immediately clears `el.textContent = ''` to free RAM.
- **Instant Poster Masking**: A lightweight Base64 JPEG hero frame paints immediately while the browser decodes the reel on a 30ms deferred tick, then crossfades out (`opacity` over 0.9s) once `playing` fires.
- **Procedural Film Grain Overlay**: A `256x139` `<canvas>` pre-generates 6 grayscale noise frames and cycles them randomly at ~12 fps (`opacity: 0.055`, `mix-blend-mode: overlay`), adding 35mm texture without hurting H.264 compression.
- **Autoplay and Audio-Unlock UX**: Tries unmuted playback first, falls back to muted autoplay with a floating "Turn sound on" pill (auto-rewinding to `0:00` if clicked within the first 14 seconds), and falls back to a frosted-glass title veil if blocked or if `prefers-reduced-motion` is active.
- **Theatrical 1.85:1 Framing**: Always render in widescreen `1920x1040` or `1280x692` (never vertical `9:16` unless explicitly requested).

## Bundled Resources

Read and use these bundled files at the exact stages below:

- `references/cinematography-bible.md`: Flexible 5-to-9 shot arc, emotional pacing, genre-fit visual storytelling, shot-scale anti-repetition, camera easing math, parallax depth multipliers, lighting palettes, and A24-style typography rules.
- `references/animation-and-canvas-craft.md`: Pure-code animation guide for Headless Browser (HTML5 Canvas 2D / SVG / Three.js WebGL) and atmospheric Python kinetic motion, including the deterministic `window.renderFrame()` contract, character consistency, and grounded props.
- `assets/cinema-player-template.html`: Production HTML cinema player shell.
- `scripts/render_canvas_film.py`: Deterministic Headless Browser (Playwright/Chromium) frame capturer that steps `window.renderFrame(frame, totalFrames, timeSec)` at 24 fps and pipes straight into FFmpeg while saving `poster.jpg`.
- `scripts/cinema_engine.py`: Clean no-browser Python fallback engine (Camera, ScenePainter with Gaussian bloom and environment-matched framing, safe-margin theatrical captions, particles, and FFmpeg piping).
- `scripts/sound_engine.py`: Zero-dependency Python stereo soundtrack and foley synthesizer (chord pads, plucks, wind, risers, impact booms, silence drops, -1.1 dB peak limiter).
- `scripts/package_html_cinema.py`: CLI packager that probes the MP4, embeds poster + reel, and writes the standalone `.html` file.

## 6-Phase Pure-Code Director Workflow

Follow these phases strictly in order. Never jump straight to code before completing the Beat Sheet and visual design.

### Phase 1: Script Breakdown and Director's Treatment

Read `references/cinematography-bible.md` before planning shots. Break the user's story script into 5 to 9 distinct shots totaling 30 to 75 seconds at 24 fps.

Direct for emotional impact and genre honesty:

- **Hook in the First 3 Seconds**: Open with atmospheric motion, lighting contrast, or visual tension rather than a blank title card.
- **Strict Genre Fit**: Only use visual effects that naturally belong to the story's world (rain streaks, warm lamp glow, and rising steam for a human drama; mist, sunbeams, and drifting leaves for nature/fantasy; neon reflections for cyberpunk). Never inject random anime shockwaves or fantasy VFX into grounded stories.
- **Vary Shot Scales**: Never repeat the same centered medium shot twice in a row. Alternate across `EWS`, `WS`, `MS`, `CU`, `Insert`, and bold angles.
- **Emotional Bookend**: Plant one recurring visual motif or framing in Act 1 and return to it transformed in the final shot.

Write a structured **Director's Beat Sheet** before coding specifying for every shot: `Shot ID & Duration`, `Narrative Beat & Emotion`, `Shot Scale & Angle`, `Camera Motion`, `Environment Type`, `Lighting Palette`, `Animated Elements`, `Transition`, and `Audio Cue`.

### Phase 2: Visual Style and Consistency Lock

Read `references/animation-and-canvas-craft.md`. Choose the strongest pure-code visual approach that fits your environment and the script:

- **Primary (Headless Browser: HTML5 Canvas 2D / SVG / Three.js WebGL)**: Whenever Playwright/Chromium is available, build a deterministic `scene.html` exposing `window.renderFrame(frame, totalFrames, timeSec)`. Use rich Bézier curves, multi-stop `createRadialGradient` optical blooms, `ctx.shadowBlur`, layered parallax, animated silhouettes/characters, Three.js toon-shaded 3D worlds, or kinetic A24-style typography over living atmospheric backdrops.
- **Fallback (No Browser Available - Python Atmospheric & Kinetic Motion)**: Use `scripts/cinema_engine.py` for atmospheric 4-layer landscapes, smooth Gaussian blooms, environment-matched foreground framing (`forest`, `urban`, `interior`, `none`), drifting particles, and crisp A24-style kinetic typography. **Never** draw crude geometric PIL human faces or handless stick-men; when portraying human stories without a browser, use evocative atmospheric silhouettes, grounded environmental close-ups (rainy windows, glowing lamps, horizons), and clean editorial typography.

Lock one consistent color palette progression and prop/character silhouette across all shots, and ground every prop onto a visible surface with cast shadows.

### Phase 3: Render Video Frames at 24 fps

Use `1280x692` (fast/compact 1.85:1 cinema) or `1920x1040` (full HD 1.85:1 cinema) at `24 fps`:

- **With Headless Browser (`scene.html`)**: Run `scripts/render_canvas_film.py`:

```bash
python3 scripts/render_canvas_film.py \
  --scene scene.html \
  --width 1280 --height 692 --fps 24 --duration 40 \
  --output video_silent.mp4 --poster poster.jpg
```

- **Without Headless Browser (`render_film.py`)**: Import `scripts/cinema_engine.py`, pipe frames through `FilmAssembler` to `video_silent.mp4`, and save a bright mid-film frame as `poster.jpg` (JPEG quality 86).

Always render 1 preview frame per shot first to verify framing, motion, lighting, and zero clipped text before encoding the full film.

### Phase 4: Synthesize Procedural Soundtrack and Foley

Use `scripts/sound_engine.py` to generate a stereo `44100 Hz` WAV track (`score.wav`) matching the exact duration of `video_silent.mp4`:

- Map each shot's timestamp window to an emotional musical arc (quiet ambient intro, harmonic motif, rising tension, optional `0.4s` pre-climax `add_silence_drop()`, climax swell/impact, quiet resonant outro).
- Layer `add_wind_bed`, `add_pad_chord`, `add_pluck`, and `add_riser` / `add_impact_boom`, exporting through the `-1.1 dB` soft limiter.

### Phase 5: Master Final MP4 with FFmpeg

Mux `video_silent.mp4` and `score.wav` into `master.mp4` with exact browser-compatible mastering flags:

```bash
ffmpeg -y -i video_silent.mp4 -i score.wav \
  -c:v libx264 -profile:v high -level 4.1 -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -crf 21 -preset medium -r 24 \
  -c:a aac -b:a 160k -ar 44100 -ac 2 \
  -movflags +faststart -shortest master.mp4
```

### Phase 6: Package into Standalone HTML Cinema File

Run `scripts/package_html_cinema.py` to embed `master.mp4` and `poster.jpg` into `assets/cinema-player-template.html`:

```bash
python3 scripts/package_html_cinema.py \
  --video master.mp4 \
  --poster poster.jpg \
  --title "Your Film Title" \
  --description "One-sentence poetic logline of the film." \
  --poster-alt "Visual description of the hero poster frame." \
  --accent "#f2c879" \
  --bg "#07060a" \
  --ink "#f3ead8" \
  --output film_title.html
```

## Pre-Delivery Audit

Verify before delivering the final `.html` file:

- **100% Real Animated Motion**: Zero AI still-image slideshows; every shot moves continuously at 24 fps.
- **No Crude PIL Humans or Clashing VFX**: Characters and VFX match the genre naturally; no forest trees in city scenes and no floating props.
- **Clean Safe-Margin Typography**: Zero edge-to-edge gray bars; any text stays inside 12% horizontal safe margins and fades cleanly before cuts.
- **Valid Master & Packaging**: Confirmed H.264 `yuv420p` + AAC stereo streams and zero leftover `{{PLACEHOLDER}}` tokens in the output HTML.
