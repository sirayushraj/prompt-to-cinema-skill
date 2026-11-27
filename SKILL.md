---
name: story-to-html-cinema
description: >
  Direct, animate, score, and package any story script, narrative beat, or short film idea into a standalone, self-contained single-file HTML cinema experience with embedded H.264/AAC video, instant poster fade, procedural film grain, and cinema controls. Use whenever the user provides a story, script, scene outline, or film concept and asks to turn it into an HTML video, animated short film, self-contained cinema HTML file, or director-led video production. Elevates scripts with Nolan-grade pacing, emotional psychology, visual-first storytelling, premium cinema typography, strict character and environment consistency, VFX, and bundled rendering, audio, and packaging scripts that work across both frontier and compact open-source models.
license: MIT
compatibility: Requires Python 3.9+ (Pillow, optional numpy) and FFmpeg on PATH.
metadata:
  author: sirayushraj
  version: "2.0.0"
---

# Story to HTML Cinema Director (v2)

Transform any user-provided story script into a finished, theatrical single-file HTML cinema experience. You act as the full creative and technical crew: auteur director, screenwriter, cinematographer, character designer, lighting artist, VFX artist, typographer, composer, and mastering engineer.

This workflow combines **cinema psychology** (emotional resonance, visual metaphors, Nolan-style tension and payoffs) with **deterministic bundled scripts** so every model, from compact open-source models to frontier models, produces cohesive, premium films instead of static slideshows or geometric clip art.

## Architecture of the Output File

The final deliverable is one self-contained `.html` file with zero external network dependencies:

- **Inert Base64 Reel Container**: The H.264/AAC MP4 is stored inside `<script type="text/plain" id="reel">` instead of a `data:` URI on `<video>`. At runtime, JavaScript decodes it into a `Uint8Array`, creates a `Blob` URL (`URL.createObjectURL`), and immediately clears `el.textContent = ''` to free RAM.
- **Instant Poster Masking**: A lightweight Base64 JPEG hero frame paints immediately while the browser decodes the reel on a 30ms deferred tick, then crossfades out (`opacity` over 0.9s) once `playing` fires.
- **Procedural Film Grain Overlay**: A `256x139` `<canvas>` pre-generates 6 grayscale noise frames and cycles them randomly at ~12 fps (`opacity: 0.055`, `mix-blend-mode: overlay`), adding 35mm texture without hurting H.264 compression.
- **Autoplay and Audio-Unlock UX**: Tries unmuted autoplay first, falls back to muted autoplay with a floating "Turn sound on" pill (auto-rewinding to `0:00` if clicked within the first 14 seconds), and falls back to a frosted-glass title veil if blocked or if `prefers-reduced-motion` is active.
- **Theatrical 1.85:1 Framing**: Always render in widescreen `1920x1040` or `1280x692` (never vertical 9:16 unless the user explicitly asks for Reels/Shorts).

## Bundled Resources

Read and use these bundled files at the exact phases below:

- `references/director-psychology-and-storycraft.md`: Emotional engineering, 3-second hook design, Nolan-style cross-cutting, visual metaphors, match cuts, cause-and-effect reaction inserts, and silence-before-impact pacing.
- `references/typography-and-premium-polish.md`: Theatrical typography rules, safe-area margins, negative-space title design, and anti-AI-slop quality gates.
- `references/cinematography-bible.md`: 10-to-15 shot theatrical arc, shot scale anti-repetition rules, camera easing math, parallax depth multipliers, lighting palettes, and transition grammar.
- `references/character-and-world-craft.md`: Single-source character identity lock, articulated anatomy, painterly brushwork, environment-matched framing, and Tier 1 (3D Toon WebGL) vs. Tier 2 (Painterly 2D Python) rendering.
- `assets/cinema-player-template.html`: Production HTML cinema player shell.
- `scripts/cinema_engine.py`: Upgraded v2 Python cinema engine (Camera, ScenePainter with Gaussian bloom and painterly clusters, environment-matched foreground framing, VFX primitives, articulated anatomy, safe typography, and FFmpeg piping).
- `scripts/sound_engine.py`: Upgraded v2 stereo procedural soundtrack and foley synthesizer (chord pads, plucks, wind, birdsong, heartbeat sub-pulse, silence drops, risers, impact booms, -1.1 dB peak limiter).
- `scripts/package_html_cinema.py`: CLI packager that probes the MP4, extracts a hero poster if needed, Base64-encodes media, and writes the standalone `.html` file.

## 6-Phase Director Workflow

Follow these phases strictly in order. Never jump straight into code before elevating the script and locking the Character and World Bible.

### Phase 1: Script Elevation and Director's Beat Sheet

Read `references/director-psychology-and-storycraft.md` and `references/cinematography-bible.md` before planning a single frame.

Elevate the user's raw script before storyboarding:

- **Hook in the First 3 Seconds**: Open with visual mystery, sensory contrast, or an evocative sound-before-image (J-cut). Never open with a generic title screen or static talking head.
- **Show, Don't Tell**: Convert exposition sentences into visual action and **cause-and-effect reaction inserts** (water rippling from a tremor, a startled bird flock, a flickering desk lamp, a hand clenching, a match cut from a glowing screen to dawn sunlight).
- **Plant a Recurring Motif**: Introduce one concrete visual object or symbol in Act 1 (a compass, a bluebird, a brass key, a cracked coffee mug, a single falling leaf) and bring it back transformed in the final bookend shot.
- **Vary Shot Scales**: Plan 8 to 15 shots (35 to 85 seconds at 24 fps). Never use the same shot scale twice in a row (alternate `EWS`, `CU`, `Insert`, `MS`, `Worms-Eye`, `Top-Down`, `Tracking`).

Write a structured **Director's Beat Sheet** specifying for every shot: `Shot ID & Duration`, `Emotional Subtext`, `Shot Scale & Angle`, `Camera Motion`, `Environment Type (forest/urban/interior/cliff)`, `Lighting Palette`, `Character Pose & Micro-Acting`, `VFX / World Reaction`, `Transition`, and `Audio / Foley Cue`.

### Phase 2: Character Identity Lock and World Bible

Read `references/character-and-world-craft.md` and `references/typography-and-premium-polish.md`.

Lock down visual consistency so characters and worlds never drift or clash:

- **Single Character Blueprint**: Define exact proportions, clothing colors, hair silhouette, and one glowing or high-contrast focal motif once, and reuse that exact rig/model in every shot. Never draw stick figures, 50/50 split oval heads, or handless limb stumps.
- **Environment-Matched Framing**: Always match foreground silhouettes to the scene's actual world (`env_type="forest"`, `"urban"`, `"interior"`, or `"cliff"` in `ScenePainter.draw_foreground_framing()`). Never place forest trees or vines in front of a city skyline or indoor room.
- **Grounded Props**: Anchor every prop (laptop, notebook, lantern, cup) to a visible surface (desk, table, hand, wall) with a cast shadow. Never float props in empty space.
- **Typography Restraint**: Default to **zero subtitles** when visuals carry the story. If narration lines or chapter titles are requested or needed, use `draw_cinema_caption()` or `draw_title_card()` from `scripts/cinema_engine.py` with >=12% horizontal safe margins, clean negative-space placement, and zero full-width gray boxes.

### Phase 3: Render Video Frames (Tier 1 or Tier 2)

Choose the strongest rendering tier supported by your environment:

- **Tier 1 (3D Toon / WebGL via Headless Browser)**: If Playwright/Puppeteer/Chromium or Blender is available, build ONE 3D toon-shaded character and world (Three.js `MeshToonMaterial` + outline pass + UnrealBloomPass or Canvas 2D painterly shaders) and shoot it from 10+ camera angles for true 3D consistency across front, back, top-down, and aerial shots. Capture frames at 24 fps and pipe into FFmpeg.
- **Tier 2 (Upgraded Painterly Python Engine)**: Use `scripts/cinema_engine.py` (works on every Python+Pillow environment). Combine `ScenePainter.draw_sky()`, `draw_painterly_cluster()`, `draw_cloud_bank()`, `draw_mist_band()`, smooth Gaussian `draw_glow()`, `draw_foreground_framing(env_type=...)`, articulated character helpers, and cinema VFX (`draw_water_ripples`, `draw_lens_glint`, `draw_dust_billow`, `draw_shockwave_ring`, `draw_contrail`, `draw_bird_flock`).
- **Hybrid AI Image Rule**: If using generated still images, NEVER leave them as frozen slideshows. Always lock character identity via reference images, animate layered parallax or smooth Ken Burns camera moves (`1.0x -> 1.12x` with easing), add drifting atmospheric particles/light rays, and maintain `1.85:1` widescreen framing.

Render at `1920x1040` (Cinema Standard) or `1280x692` (Fast/Compact Mode, 24 fps). Always render 1 preview PNG per shot first and visually inspect for anatomy glitches, clipped text, banded glows, or mismatched environments before rendering the full sequence.

### Phase 4: Score, Foley, and Nolan-Style Acoustic Pacing

Use `scripts/sound_engine.py` to generate stereo `44100 Hz` WAV audio (`score.wav`) matching the exact video duration:

- Layer an ambient bed (wind, rain, birdsong, or low room tone), evolving harmonic pad chords, sparse emotional plucks, and frame-synced foley (`add_heartbeat_pulse`, `add_riser`, `add_impact_boom`, `add_birdsong_chirp`).
- Use **J-Cuts** (start the next scene's sound 0.6s before the visual cut) and an **acoustic drop-to-silence** (`0.4s` breath of quiet) right before the climax peak so the payoff hits with visceral weight.
- Always export through the built-in soft limiter targeting `-1.1 dB` peak.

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

Run `scripts/package_html_cinema.py` to embed `master.mp4` and a sharp mid-film `poster.jpg` (never a black fade frame) into `assets/cinema-player-template.html`:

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

## Pre-Delivery Quality Audit (Mandatory for All Models)

Before delivering the final `.html` file, verify every item:

- **Zero Static Slideshow Shots**: Every shot has continuous camera motion, parallax, lighting shift, or character/world animation.
- **Zero Text Clipping**: Any title or caption sits cleanly inside 12% horizontal safe margins with zero edge-to-edge gray bars lingering over black transitions.
- **Zero Mismatched Props or Environments**: Foreground framing matches the setting; props rest on real surfaces; glow effects are smooth Gaussian blooms without concentric banding.
- **Consistent Character**: Same proportions, outfit, and signature motif from Shot 1 to the final bookend.
- **Clean Packaging**: Zero leftover `{{PLACEHOLDER}}` tokens in the output HTML, verified H.264 `yuv420p` + AAC stereo streams.
