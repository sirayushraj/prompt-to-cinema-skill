---
name: story-to-html-cinema
description: >
  Direct, animate, score, and package any story script, narrative beat, or short film idea into a standalone, self-contained single-file HTML cinema experience with embedded H.264/AAC video, instant poster fade, procedural film grain, and cinema controls. Use whenever the user provides a story, script, scene outline, or film concept and asks to turn it into an HTML video, animated short film, self-contained cinema HTML file, or director-led video production. Works across both frontier models and compact open-source models via deterministic blueprints and bundled rendering, audio, and packaging scripts.
license: MIT
compatibility: Requires Python 3.9+ (Pillow, optional numpy) and FFmpeg on PATH.
metadata:
  author: sirayushraj
  version: "1.0.0"
---

# Story to HTML Cinema Director

Transform any user-provided story script into a finished, single-file HTML cinema experience. You act as the full creative and technical crew: director, cinematographer, character designer, lighting artist, composer, and mastering engineer.

This workflow uses deterministic templates and bundled Python scripts so every model, from compact open-source models to frontier models, can produce cohesive, cinema-grade results without guessing codecs, player code, or camera math.

## Architecture of the Output File

The final deliverable is one self-contained `.html` file with zero external network dependencies:

- **Inert Base64 Reel Container**: The H.264/AAC MP4 is stored inside `<script type="text/plain" id="reel">` instead of a `data:` URI on `<video>`. At runtime, JavaScript decodes it into a `Uint8Array`, creates a `Blob` URL (`URL.createObjectURL`), and immediately clears `el.textContent = ''` to free RAM. This preserves hardware decoding and smooth seeking.
- **Instant Poster Masking**: A lightweight Base64 JPEG hero frame paints immediately while the browser decodes the reel on a 30ms deferred tick, then crossfades out (`opacity` over 0.9s) once `playing` fires.
- **Procedural Film Grain Overlay**: Instead of baking high-frequency grain into the video stream (which ruins H.264 compression and bloats file size), a `256x139` `<canvas>` pre-generates 6 grayscale noise frames and cycles them randomly at ~12 fps with `mix-blend-mode: overlay` and `opacity: 0.055`.
- **Autoplay and Audio-Unlock UX**: The player tries unmuted playback first, falls back to muted autoplay with a floating "Turn sound on" pill (which rewinds to `0:00` if clicked within the first 14 seconds so the viewer never misses the opening score), and falls back to a frosted-glass title veil if blocked or if `prefers-reduced-motion` is active.
- **Theatrical 1.85:1 Framing**: Locked to `1920x1040` (or `1280x692` for fast/lightweight builds) with obsidian letterboxing, subtle warm ambient glow, auto-hiding scrub bar, pointer-capture seeking, and keyboard shortcuts (`Space`/`k`, `ArrowLeft`/`ArrowRight`, `m`, `f`).

## Bundled Resources

Read and use these bundled files at the exact stages below:

- `references/cinematography-bible.md`: Shot scales, the 7-shot short-film arc, camera movement easing math, parallax depth multipliers, lighting color palettes, and transition grammar.
- `references/character-and-world-craft.md`: Silhouette-first articulated character rigs, 3-tone cel shading, rim lighting, 4-layer parallax environments, and particle/weather systems.
- `assets/cinema-player-template.html`: Production HTML cinema player shell with placeholders for title, description, theme colors, poster, and reel.
- `scripts/cinema_engine.py`: Ready-to-import Python 2D cinema rendering engine (Camera, ScenePainter, CharacterRig, ParticleSystem, FilmAssembler with direct `ffmpeg` piping).
- `scripts/sound_engine.py`: Zero-dependency Python procedural soundtrack and foley synthesizer (stereo 44.1 kHz WAV, chord pads, melodic plucks, wind/ambience, risers, -1.1 dB peak limiter).
- `scripts/package_html_cinema.py`: CLI packager that probes the MP4, extracts a hero poster if needed, Base64-encodes media, and writes the standalone `.html` file.

## 6-Phase Director Workflow

Follow these phases strictly in order. Do not skip directly to writing raw code before completing the Beat Sheet and Design Bible.

### Phase 1: Script Breakdown and Director's Treatment

Read `references/cinematography-bible.md` before planning shots. Break the user's story script into 5 to 9 distinct shots totaling 30 to 90 seconds (use 30 to 50 seconds for faster renders on modest hardware, or 60 to 90 seconds for full short films).

Write a structured **Director's Beat Sheet** before coding. Every shot must specify all 9 fields:

1. **Shot ID and Duration**: Example: `Shot 01 (8.0s)` at 24 fps (`192 frames`).
2. **Narrative Beat**: One concrete sentence describing what happens on screen.
3. **Shot Scale and Angle**: Pick from `EWS`, `WS`, `MS`, `CU`, `ECU`, `Worms-Eye`, `Birds-Eye`, `Low-Angle Tracking`.
4. **Camera Movement**: Pick a concrete move (`slow push-in`, `pan right`, `tilt up`, `parallax orbit`, `locked frame`, `handheld drift`, `impact shake`).
5. **Foreground / Midground / Background**: Explicitly name what occupies each depth layer so no frame looks flat.
6. **Lighting Key and Color Palette**: Choose one palette from `references/cinematography-bible.md` (or define exact hex values for Sky Top, Sky Horizon, Mist, Shadow, Rim Light, Accent Glow).
7. **Character Pose and Motion**: Start pose -> end pose, plus secondary motion (breathing, cape sway, dust falling, glowing eyes/core).
8. **Transition In / Out**: `fade_from_black`, `hard_cut`, `cross_dissolve (0.8s)`, `dip_to_gold (0.6s)`, or `fade_to_black`.
9. **Audio Cue**: Exact musical mood, chord root, foley layer, and dynamic swell.

Keep visual continuity tight: if a hero character or landmark appears in Shot 1, reuse the exact same silhouette, proportions, and accent colors in Shots 2 through N. End with an emotional bookend shot that echoes the opening framing or palette.

### Phase 2: Character and World Design Bible

Read `references/character-and-world-craft.md`. Before writing render code, lock down every recurring visual asset as reusable Python functions or classes:

- **Characters**: Build each character as an articulated rig (pelvis root, torso, head, limbs, signature silhouette detail such as cloak, horns, lantern, moss, or backpack). Always render with 3 tones: base fill, directional shadow side, and warm/cool rim-light highlight opposite the shadow, wrapped in a dark inked outline (`#1c1f26` or `#24201c`).
- **Companion / Scale Elements**: Include at least one small living anchor (a bird, firefly, falling leaf, cat, or lantern spark) to communicate scale and emotional warmth.
- **4-Layer Environment Stack**: Every exterior or interior scene must draw back-to-front in 4 distinct depth passes: (1) Sky gradient and soft cloud deck, (2) Far silhouetted horizon/mountains with atmospheric haze, (3) Midground stage with ground mist and hero subjects, (4) Dark high-contrast foreground framing elements (tree trunks, overhanging vines, archways, grass blades) that create a natural cinema vignette.

### Phase 3: Render Video Frames

Choose the rendering resolution based on target runtime and environment speed:

- **Cinema Standard**: `1920x1040` at `24 fps` (1.85:1 flat widescreen, matches the reference film).
- **Fast / Compact Mode**: `1280x692` at `24 fps` (same 1.8497 cinema aspect ratio, 2.25x faster to render and ~50% smaller final HTML file). Prefer this when generating long films (>45s) or running on CPU-only sandboxes.

Write a single self-contained Python director script (for example, `render_film.py`) that imports `scripts/cinema_engine.py`:

- Define each shot as a pure function `render_shot_N(frame_idx, total_frames, progress, width, height) -> PIL.Image`.
- Drive all animation from normalized `progress` (`0.0` to `1.0`) using easing functions (`ease_in_out_cubic`, `smoothstep`) so motion feels weighted and cinematic rather than robotic.
- Use `FilmAssembler` from `scripts/cinema_engine.py` to apply transitions (cross-dissolves, dip-to-black, dip-to-gold), subtle filmic color grading, and pipe raw RGB frames directly into `ffmpeg` to produce `video_silent.mp4`.
- Save one iconic, well-composed mid-film frame (never a black fade frame) as `poster.jpg` (JPEG quality 86) for the HTML poster mask.

If the environment also has image generation or headless browser rendering (Canvas/Three.js), you may render PNG frames or layered matte backgrounds with those tools and composite/animate them through `FilmAssembler` into the exact same `video_silent.mp4` pipeline.

### Phase 4: Synthesize Procedural Soundtrack and Foley

Never deliver a silent film unless the script explicitly calls for silence. Use `scripts/sound_engine.py` to generate a stereo `44100 Hz` WAV track (`score.wav`) matching the exact duration of `video_silent.mp4`:

- Map each shot's timestamp window to a musical section (quiet atmospheric intro, motif introduction, rising tension/swell, climax peak, quiet resonant outro).
- Layer 3 elements: (1) low ambient environment bed (soft filtered wind, rain, or room tone), (2) warm detuned harmonic pad chords, and (3) sparse melodic plucks or foley accents synced to visual beats (footsteps, glowing ignition, whoosh on camera sweep).
- Always run the built-in soft peak limiter targeting `-1.1 dB` peak so audio is rich and clean without clipping.

### Phase 5: Master Final MP4 with FFmpeg

Mux `video_silent.mp4` and `score.wav` into `master.mp4` using these exact browser-compatible mastering flags (do not omit `-pix_fmt yuv420p` or Safari and Chrome will render a black screen):

```bash
ffmpeg -y -i video_silent.mp4 -i score.wav \
  -c:v libx264 -profile:v high -level 4.1 -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -crf 21 -preset medium -r 24 \
  -c:a aac -b:a 160k -ar 44100 -ac 2 \
  -movflags +faststart -shortest master.mp4
```

If `master.mp4` exceeds 25 MB and needs to stay portable for email/web sharing, re-encode with `-crf 24` or render at `1280x692`. Verify `master.mp4` with `ffprobe` to confirm 2 streams (H.264 `yuv420p` + AAC stereo) and matching durations.

### Phase 6: Package into Standalone HTML Cinema File

Run `scripts/package_html_cinema.py` to combine `master.mp4`, `poster.jpg`, and `assets/cinema-player-template.html` into the final standalone `.html` deliverable:

```bash
python3 scripts/package_html_cinema.py \
  --video master.mp4 \
  --poster poster.jpg \
  --title "Your Film Title" \
  --description "One-sentence poetic logline of the film." \
  --poster-alt "Visual description of the opening poster frame." \
  --accent "#f2c879" \
  --bg "#07060a" \
  --ink "#f3ead8" \
  --output film_title.html
```

Verify the final `.html` file before delivering:

- Confirm the file exists and is non-empty.
- Confirm zero leftover `{{PLACEHOLDER}}` tokens remain in the output HTML.
- Confirm the poster image visually (if image viewing is available) to ensure characters, lighting, and framing look crisp and intentional.

## Guardrails for Compact / Open-Source Models

When executing this skill on smaller models, enforce these strict rules to prevent common failures:

- **Never inline the HTML player from memory**: Always run `scripts/package_html_cinema.py` against `assets/cinema-player-template.html`.
- **Never skip the Beat Sheet**: Write all shot durations and frame counts first; confirm `sum(shot_frames)` matches `audio_duration * 24`.
- **Never use flat single-color backgrounds**: Every shot must call `ScenePainter.draw_sky()`, `ScenePainter.draw_mist()`, and foreground framing silhouettes.
- **Never draw stick figures**: Always use tapered polygon/capsule limbs with ink outlines, shadow fills, and rim highlights from `scripts/cinema_engine.py`.
- **Never pick frame 0 as the poster** if Shot 1 fades in from black: pick a bright, compositionally strong hero frame (for example, 35% into Shot 1 or Shot 4).
- **Test one preview frame first**: Before rendering all 1,000+ frames, render 1 keyframe per shot as PNGs (`preview_shot_01.png`, etc.) and verify there are no Python exceptions, clipped characters, or blank frames.
