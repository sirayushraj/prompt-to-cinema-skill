---
name: story-to-html-cinema
description: >
  Direct, animate, score, and package any story script, narrative beat, or short film idea into a standalone, self-contained single-file HTML cinema experience with embedded H.264/AAC video, instant poster fade, procedural film grain, and cinema controls. Use whenever the user provides a story, script, scene outline, or film concept and asks to turn it into an HTML video, animated short film, self-contained cinema HTML file, or director-led video production. Works across both frontier models and compact open-source models via deterministic blueprints and bundled rendering, audio, and packaging scripts.
license: MIT
compatibility: Requires Python 3.9+ (Pillow, optional numpy) and FFmpeg on PATH.
metadata:
  author: sirayushraj
  version: "1.1.0"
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
- **Theatrical 1.85:1 Framing**: Always render in widescreen `1920x1040` or `1280x692` (never vertical `9:16` unless the user explicitly asks for Reels/Shorts), with obsidian letterboxing, auto-hiding scrub bar, pointer-capture seeking, and keyboard shortcuts (`Space`/`k`, `ArrowLeft`/`ArrowRight`, `m`, `f`).

## Bundled Resources

Read and use these bundled files at the exact stages below:

- `references/cinematography-bible.md`: Flexible shot arc, emotional pacing, shot-scale variety, camera easing math, parallax depth multipliers, lighting color palettes, and transition grammar.
- `references/character-and-world-craft.md`: Character identity lock, articulated silhouettes, 3-tone cel shading, grounded props, and environment-matched 4-layer depth stacks.
- `assets/cinema-player-template.html`: Production HTML cinema player shell with placeholders for title, description, theme colors, poster, and reel.
- `scripts/cinema_engine.py`: Ready-to-import Python cinema engine (Camera, ScenePainter with smooth Gaussian bloom and environment-matched framing, `animate_still_ken_burns` for image-based workflows, cel-shaded limbs, safe-margin captions, particles, and direct `ffmpeg` piping).
- `scripts/sound_engine.py`: Zero-dependency Python procedural soundtrack and foley synthesizer (stereo 44.1 kHz WAV, chord pads, melodic plucks, wind/ambience, risers, impact booms, silence drops, -1.1 dB peak limiter).
- `scripts/package_html_cinema.py`: CLI packager that probes the MP4, extracts a hero poster if needed, Base64-encodes media, and writes the standalone `.html` file.

## 6-Phase Director Workflow

Follow these phases strictly in order. Do not skip directly to writing raw code before completing the Beat Sheet and Design Bible.

### Phase 1: Script Breakdown and Director's Treatment

Read `references/cinematography-bible.md` before planning shots. Break the user's story script into 5 to 9 distinct shots totaling 30 to 80 seconds at 24 fps.

Direct for genuine emotional connection and genre fit:

- **Hook in the First 3 Seconds**: Open with visual atmosphere, tension, or a sensory contrast rather than a generic title card or frozen talking head.
- **Match Visuals to the Genre**: Every visual effect, prop, and environment must belong naturally to the story's world (for example, rain on a window or warm dawn light for a founder drama; mist and sunbeams for a fantasy fable). Never inject out-of-place fantasy VFX into realistic stories.
- **Vary Shot Scales**: Never repeat the exact same centered medium shot back-to-back. Alternate across `EWS`, `WS`, `MS`, `CU`, `Insert`, and bold angles.
- **Emotional Bookend**: Plant one visual motif or framing in Act 1 and return to it transformed in the final shot.

Write a structured **Director's Beat Sheet** before coding. Every shot must specify: `Shot ID & Duration`, `Narrative Beat & Emotion`, `Shot Scale & Angle`, `Camera Movement`, `Environment Type (forest/urban/interior/none)`, `Lighting Palette`, `Character Pose & Motion`, `Transition In/Out`, and `Audio Cue`.

### Phase 2: Character and World Design Bible

Read `references/character-and-world-craft.md`. Lock down every recurring visual asset before rendering:

- **Strict Character Consistency**: Define exact proportions, clothing colors, hair/head silhouette, and one signature detail once and keep them identical across every shot. For articulated 2D rigs, always include proper neck, shoulders, hands, and soft directional shading (never harsh 50/50 split oval heads or handless stumps).
- **Environment-Matched Framing**: Match Layer 4 foreground silhouettes to the actual setting using `ScenePainter.draw_foreground_framing(env_type="forest" | "urban" | "interior" | "none")`. Never put forest tree trunks or vines in front of a city skyline or indoor room.
- **Grounded Props**: Place every prop (laptop, notebook, mug, lantern) firmly on a visible surface (desk, table, floor, hand) with a shadow. Never float props in empty space.
- **Clean Cinema Typography**: Default to zero subtitles when visuals tell the story cleanly. When captions or narration lines are needed, render them with `draw_cinema_caption()` so text stays inside `>=12%` horizontal safe margins, fades out cleanly before scene cuts, and never uses an ugly full-width gray bar.

### Phase 3: Render Video Frames

Choose the rendering resolution based on target runtime and environment speed:

- **Cinema Standard**: `1920x1040` at `24 fps` (1.85:1 flat widescreen).
- **Fast / Compact Mode**: `1280x692` at `24 fps` (same 1.85:1 cinema aspect ratio, 2.25x faster to render and ~50% smaller final HTML file).

Choose the best visual path available to your model:

- **Path A (Procedural 2D / WebGL Code Rendering)**: Write a self-contained script (`render_film.py`) importing `scripts/cinema_engine.py` (or Three.js/Canvas if a headless browser is available). Drive all motion from eased `progress` (`ease_in_out_cubic`, `smoothstep`), use `ScenePainter.draw_glow()` for smooth Gaussian bloom (never stepped concentric circles), and pipe raw frames directly into `FilmAssembler` to produce `video_silent.mp4`.
- **Path B (Hybrid AI-Generated Widescreen Artwork + Motion Compositor)**: If you have image generation tools, generate all keyframes in `1.85:1` widescreen while locking character identity via a consistent character reference/description. Never leave generated images as frozen slideshows: animate every shot with `animate_still_ken_burns()` (smooth eased push-in, pull-out, or pan), layer drifting atmospheric particles (`ParticleSystem`), and blend transitions cleanly through `FilmAssembler`.

Save one strong, bright mid-film frame (never a black fade frame) as `poster.jpg` (JPEG quality 86).

### Phase 4: Synthesize Procedural Soundtrack and Foley

Never deliver a silent film unless the script explicitly calls for silence. Use `scripts/sound_engine.py` to generate a stereo `44100 Hz` WAV track (`score.wav`) matching the exact duration of `video_silent.mp4`:

- Map each shot's timestamp window to a musical progression (quiet atmospheric intro, emotional motif, rising tension, optional `0.4s` pre-climax `add_silence_drop()`, peak swell/impact, quiet resonant outro).
- Layer ambient bed (`add_wind_bed`), warm detuned harmonic pad chords (`add_pad_chord`), and sparse melodic plucks (`add_pluck`) or risers (`add_riser`).
- Always export through the built-in soft peak limiter targeting `-1.1 dB` peak.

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

If `master.mp4` exceeds 25 MB and needs to stay portable, re-encode with `-crf 24` or render at `1280x692`. Verify `master.mp4` with `ffprobe` to confirm 2 streams (H.264 `yuv420p` + AAC stereo) and matching durations.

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

## Guardrails and Pre-Delivery Audit

Before delivering the final `.html` file, verify every check:

- **Never inline the HTML player from memory**: Always run `scripts/package_html_cinema.py` against `assets/cinema-player-template.html` and confirm zero leftover `{{PLACEHOLDER}}` tokens remain.
- **No static slideshows**: Every shot has smooth camera motion, parallax, lighting shift, or animated elements.
- **No clipped or lingering text**: Any caption fits strictly inside 12% horizontal safe margins and fades out before cuts.
- **No mismatched environments or floating props**: Foreground framing matches the setting (`forest`/`urban`/`interior`/`none`) and props rest on visible surfaces.
- **Test preview frames first**: Render 1 keyframe PNG per shot before encoding all frames to catch anatomy glitches, clipped text, or blank frames early.
