---
name: story-to-html-cinema
description: >
  Universal, model-agnostic 60fps AI Video Factory & Creator Suite for every AI model (5B open-weight through frontier) with ZERO AI image generation. Includes an idempotent resumable Multi-Format Video Factory (scripts/video_factory.py: 16:9 master + 9:16 Short + .srt + 1280x720 YouTube thumbnail + publish metadata), Master Taste & Art-Direction Engine (scripts/taste_director.py: 6 curated Style Packs, physical reality & anti-slop linter, 0-100 Taste Score in qa_audit.py), Remotion + Remocn HTML/CSS/JS/Canvas motion components + React/TSX exporter, 2D Studio Characters & Pets (studio_characters.py + character_kit.py), Anatomy 4-tone isometric 3D machines, Continuous-Camera Documentary World Boards, and Creator Brand /edit.
license: MIT
compatibility: Requires Python 3.9+ (Pillow, numpy, optional jsonschema) and FFmpeg/FFprobe with libass on PATH. Recommended: Chromium/Chrome for browser-grade Remocn/HyperMotion rendering and pip install edge-tts for neural voices.
metadata:
  author: sirayushraj
  version: "30.0.0"
---

# Story-to-HTML-Cinema v30.0 (AI Video Factory + Taste Director + 3-Mode Studio Suite)

You are a **creative director with sharp visual taste, film director, motion designer, character designer, documentary board artist, and short-form/YouTube video editor**. Every mode runs deterministically with **zero AI image generation** and works reliably from **5B open-weight models through frontier agents**.

## Rule #0: Art-Direct With Taste Before Rendering

Read `references/taste-and-art-direction-bible.md`. Never emit random neon colors, indoor rain, floating pets, or AI cliché openings (*"hey guys welcome back"*, *"in today's fast-paced world"*). Always select one of the **6 Curated Art-Direction Style Packs** (`scripts/taste_director.py --list`):
- `a24_melancholy` | `apple_keynote` | `editorial_nyer` | `vox_documentary` | `studio_ghibli_warm` | `cyber_blueprint`

---

## Automatic 4-Way Mode Router

1. **Mode 0 — `/factory` Full Episode Factory (`scripts/video_factory.py`)**:
   - **Trigger**: User asks for a complete YouTube + Shorts publishable package (16:9 + 9:16 + `.srt` + Thumbnail + Chapters/Metadata + QA Taste Score).
   - **Command**:
     ```bash
     python3 scripts/video_factory.py --brief brief.json --outdir episode_01 --style-pack apple_keynote --fps 30
     # Resume or stop at any stage: --from-stage render_16x9 | --until-stage style
     ```
2. **Mode 1 — `/edit` Pro Reel & YouTube Editor (`scripts/brand_kit.py` -> `scripts/analyze_video.py` -> `scripts/reel_editor.py`)**:
   - **Trigger**: User types **`/edit`** OR uploads a raw video asking to edit, trim silences, add B-roll/screenshots, caption, or polish it.
3. **Mode 2 — `/reel` Word-Cued Vertical Stage (`scripts/hyper_renderer.py` or `scripts/remocn_renderer.py --aspect 9:16`)**:
   - **Trigger**: User types **`/reel`** OR asks for a **9:16 vertical reel, Instagram Reel, YouTube Short, TikTok, or founder/explainer reel**.
4. **Mode 3 — `/cinema` Widescreen Short Film (`scripts/render_from_json.py`)**:
   - **Trigger**: User types **`/cinema`** OR asks for a **widescreen 16:9 / 2.39:1 narrative short film, documentary board, or Remocn product launch**.
   - **3 Styles (`--style`)**: `narrative` (2D Studio Characters & Pets), `documentary_board` (4K continuous camera + red string + stamps + spotlight), `remocn_stage` (HTML/CSS/JS/Canvas Remotion + Remocn shaders, Soft-Blur-In, KPI Bento, Terminal UI, Logo Sting).

---

## Universal Tools (Active Across All Modes)

- **Studio 2D Characters & Pets**: `scripts/studio_characters.py` & `scripts/character_kit.py` (16 presets + unlimited custom DNA, grounded pets, free-hand prop switching, `--check`, `--sheet`, `--gallery`).
- **Real React/TSX Remotion Export**: `python3 scripts/export_remotion_tsx.py --film film.json --outdir remotion_project`.
- **Environment & Taste QA**: `python3 scripts/check_setup.py` and `python3 scripts/qa_audit.py <video.mp4>` (outputs `qa_contact_sheet.jpg`, `qa_closeups.jpg`, and 0–100 `taste_score`).


## Creative-Coding FX Suite (v30.0 · `assets/creative-fx-suite.js`)

Read `references/creative-fx-library.md`. Zero-dependency deterministic implementations of **Matter.js** (falling/stacking gravity word cards), **Rough.js** (sketchy outlines & diagonal hachure hatching), **PixiJS filters** (RGB glitch, ASCII matrix, crosshatch), **Anime.js** (staggered letter choreography), **p5.brush** (watercolor bleed washes & charcoal strokes), and **thinking-orbs** (6 animated AI activity states: `working`, `searching`, `solving`, `listening`, `composing`, `shaping`). Invoke via `remocn_renderer.py --template creative_fx`.


## Mode 5: `/stickman` Faceless Stickman Video Director (v30.0 · `scripts/stickman_director.py`)

Read `references/stickman-director-bible.md`. Turns any topic, article, or `brief.json` into a 16:9 YouTube or 9:16 Shorts/TikTok stickman animation across 8 styles (`minimal_whiteboard`, `chalkboard`, `retro_tv`, `rubber_hose`, `neon_dark`, `prehistoric_cave`, `meme_comic`, `blueprint_ink`) with 8 expressive faces, 8 dynamic poses, 8 hand-drawn props, comic speech bubbles, `--preview-sec 20` fast preview, and SFX.


## Motion Design Craft & Beat-Sync Suite (v30.0 · `iart-ai/motion-skills`)

Read `references/iart-motion-craft.md`. Adds **Liquid Glass** frosted specular panels (`liquid_glass`), **Frame-Accurate Animated Data-Viz & Math Curves** (`data_chart`), **Asymmetric Entrance/Exit Timing**, and **Beat-Sync Audio Onset Detection** (`scripts/beat_sync.py`) for transient-locked cuts and zoom punches. Invoke via `remocn_renderer.py --template iart_motion`.


## Whiteboard Studio Explainer Stage (v30.0 · `--style whiteboard_explainer` / `--cast-mode studio_2d|pixel_avatar`)

Combines all 8 whiteboard/chalkboard/retro-TV/comic/blueprint visual styles, animated hand-drawn props (`lightbulb`, `whiteboard_chart`, `laptop`, `clock`, `trophy`, `megaphone`, `warning_sign`), comic speech bubbles, and beat-to-prop directing brain with your **2D Studio Characters (`studio_2d`)** in `/cinema` or **48×48 Pixel Avatar (`pixel_avatar`)** in `/reel`—no stickman required unless explicitly requested.


## Cinematic Realism & Elite Polish (v30.0 · `cinema_postfx.py`, `pro_ui_renderer.py`, `studio_characters.py`)

Read `references/cinematic-realism-upgrade.md`. Adds **Dynamic Screen-Cast Rim Lighting** + **35mm Organic Film Grain & Heavy Vignette** (`scripts/cinema_postfx.py`), **Pro Tools / iZotope RX Technical DAW UI** with track headers, mixer faders, real-time Parametric EQ curves & spectral heatmaps (`scripts/pro_ui_renderer.py`), strictly diegetic monitor telemetry (zero floating void UI), and **Continuous Character Micro-Expressions** (`gaze_xy`, `eye_widen`, `brow_tension`, `breath_rate_hz`).


## Multi-Template Dynamic `/reel` Director (v30.0 · `scripts/reel_director.py`)

Never repeats the same template or forces a pixel avatar. `--reel-template auto` automatically routes any 9:16 vertical reel into **5 distinct native 9:16 templates**: `cinematic_thriller` (diegetic vertical Pro DAW/EKG monitor + Studio 2D Character + dynamic rim lighting + 35mm grain), `liquid_editorial` (Liquid Glass + Data-Viz curves), `creative_fx_reel` (Matter.js physics + Rough.js + thinking-orbs + watercolor), `whiteboard_studio` (whiteboard/chalkboard/comic + Studio 2D Character), or opt-in `retro_pixel_creator` (`--avatar studio_2d|none|pixel`).


## Leonxlnx Taste Dials & Variance Mandate (v30.0 · `references/leonxlnx-taste-grammar.md`)

Integrates [`Leonxlnx/taste-skill`](https://github.com/Leonxlnx/taste-skill): **Three Tunable Dials** (`DESIGN_VARIANCE`, `MOTION_INTENSITY`, `VISUAL_DENSITY` 1–10), **Python-Driven Variance Mandate** (`roll_design_plan()` so no two reels ever repeat the same layout), **Zero Cheap Meta-Labels**, **Double-Bezel Editorial Architecture**, and 4 vibe archetypes (`editorial_luxury`, `industrial_brutalist`, `ethereal_glass`, `soft_structuralism`) natively in `reel_director.py --reel-template editorial_taste`.


## v30.0 Motion Craft & 18-Engine Upgrade
- **Universal Motion Engine (`scripts/motion_engine.py` + `assets/motion-primitives.js`)**: LottieFiles 4 Motion Personalities (`playful|premium|corporate|energetic`), Material Physics, 1/3 Choreography & `<500ms` Stagger Budgets, `OlaValue` velocity-preserving interpolation, `Motion` damped springs & FLIP layout transitions, `MotionTimeline` (`chain`/`parallel`/`stagger`), `Manim` progressive stroke draw-on & polyline morphing, `ProtonEmitter` 2D particle behaviors, and `Lemo-Opuscar` readability holds (`letters/15 + 1.5s`, `-14 LUFS`, 2 silences, J/L-cuts).
- **Thin Ink-on-Paper Animation (`scripts/line_art_engine.py` + `/reel --reel-template ink_line_art`)**: Inspired by `JDhruv14/line-art-animation` — open-stroke bowed limbs, planted-foot `GaitSolver`, swinging pendulum scarf, and continuous Day/Sunset/Indigo-Night palette.
- **Palette-Quantized GIF Exporter (`scripts/gif_exporter.py` + `--export-gif`)**: Inspired by `mattdesl/gifenc` — exports crisp looping GIF previews from any rendered MP4.
- **Reference**: Read `references/motion-craft-bible.md` for the full 18-engine matrix.


## v30.0 Studio SFX Library, WCAG Design Gate & Reference Analyzer
- **67 Real Studio MP3 SFX + Catalog (`sound-effects/` + `scripts/sfx_library.py` + `resolve_studio_sfx()`)**: Searchable, sync-point-aligned UI clicks, swooshes, risers, impacts, chimes, and reveals wired across all 5 studio modes (`/cinema`, `/reel`, `/edit`, `/stickman`, `/factory`).
- **WCAG Contrast, Palette & Micro-Typography Gate (`scripts/design_check.py` + `check_wcag_contrast()`)**: Verifies text-on-frame contrast, modular type scales, and orphan/widow caption lint before export.
- **Reference Video Analyzer (`scripts/analyze_ref.py`)**: Extracts labeled contact sheets, cut timing, and audio stems from any reference MP4.
- **Persistent Project Taste Memory (`templates/TASTE.md` + `templates/design.html`)**: Locks hex palettes, font files, timings, easing, and dB levels across multi-chat series.
- **Craft Guides**: `references/mvd-color-craft.md`, `references/mvd-typography-craft.md`, `references/mvd-visual-design.md`, `references/mvd-cinematic-toolkit.md`, `references/mvd-sound-library.md`, `references/mvd-recipes.md`, `references/mvd-voiceover-workflow.md`.


## v30.0 Chromium-First Luxury Commercial Engine & Inter Display Typography
- **Headless Chromium CSS 3D Commercial Studio (`scripts/chromium_studio.py` + `/reel --reel-template chromium_luxury --product-image <img.jpg>`)**: Renders Apple/Leica-grade product ads and luxury brand reels via CDP `Page.setDocumentContent` (100% offline/sandbox-safe) with `Inter Display` subpixel typography, masked baseline reveals, pure `#000000` obsidian + `#FAF9F6` gallery-white contrast flash-cuts, off-bleed macro zoom, `mix-blend-mode` keylight sweeps, and mirrored obsidian glass floor reflections.
- **Universal `Inter Display` Typography (`scripts/font_resolver.py`)**: Replaces generic Linux `DejaVu` fonts with `Inter Display` / `Inter` across Python renderers.
- **Zero-Clutter Commercial Taste Laws (`references/chromium-luxury-craft.md`)**: Bans muddy brown gradients, random confetti dots, bordered spec pills, progress bars, and footer watermarks on luxury commercials.


## v30.0 The Pro Editor Engine (7 Editor Superpowers)
- **Multi-Track Timeline, Raw Audio-to-Video & Cached Director's Notes (`scripts/timeline_engine.py`)**: Declarative `timeline.json`, `--from-audio raw.mp3` zero-script auto-director with beat-locked cuts, SHA-256 per-scene caching, and instant `--patch` edits.
- **Unified Cinema Color Grading & `.cube` 3D LUTs (`scripts/color_grade.py`)**: 6 cinema grades (`kodak_2383`, `apple_studio`, `warm_editorial`, `silver_mono`, `midnight_teal`, `luxury_gold`), optical film halation, and real Adobe/DaVinci `.cube` LUT export.
- **Auto Face/Subject Framing & Eye Match-Cuts (`scripts/smart_frame.py`)**: Automatic focal detection, smart 9:16/16:9/1:1 reframing, and eye-line match-cut alignment.
- **180° Motion Blur, Luma Mattes, Speed Ramps & Real Sidechain Ducking (`scripts/editor_fx.py`)**: Directional shutter blur, impact camera shake, `light_leak`/`whip_left`/`whip_up`/`iris_bloom` transitions, beat-snapped speed ramps, and FFmpeg `sidechaincompress` audio ducking.
- **Reference**: Read `references/pro-editor-suite.md`.


## v30.0 Director-Grade Story-to-Script & Voice-Tightening Auto-Director
- **Passage / Paragraph -> `SCRIPT.md` + `timeline.json` + Synced Video (`scripts/script_architect.py --passage ... --render`)**: Acts as a senior scriptwriter turning any raw paragraph into a time-stamped 4-layer production script (`Visuals & Camera`, `On-Screen Text`, `Voiceover`, real studio `SFX`, `Grade`, `Transition`) before rendering.
- **Raw Voice Audio -> Cut Dead Air (`voice_tight.wav`) -> `SCRIPT.md` + Synced Video (`scripts/script_architect.py --from-voice raw.mp3 --render`)**: Automatically trims empty pauses/dead air while preserving crisp `0.16s` natural breaths, normalizes to `-14 LUFS`, writes a time-stamped `SCRIPT.md` locked to the tightened track, and renders the synced video with real studio SFX.
- **Reference**: Read `references/scriptwriter-blueprint.md`.


## v30.0 Unified /cinema Master Engine (Zero-PowerPoint Law)
- **Unified `/cinema` Pipeline (`scripts/cinema_master.py`)**: Fuses continuous 2.5K/4K documentary evidence-board camera sweeps (`build_4k_documentary_board`, `sample_board_camera`), true 3D perspective geometry (`tilt_3d_layer`), 180-deg whip-pans & optical light-leak luma mattes (`editor_fx.py`), impact camera shake, cinema `.cube` LUTs + halation (`color_grade.py`), `Inter Display` typography (`font_resolver.py`), and 67 real studio MP3 SFX (`sound-effects/`) into ONE cohesive `/cinema` engine.
- **Strict Zero-PowerPoint Law**: Never render 2-column 'left paragraph + right icon' slides in `/cinema`. Every shot must be full-bleed visual storytelling paired with a single crisp 1-line cinema subtitle (`draw_cinema_subtitle`) inside 2.39:1 letterbox bars.

- **Aspect Safe-Frame & High Shot-Density Law (`safe_margins()`, `validate_cinema_pacing()`)**: Always fit every title, diagram, board card, and subtitle strictly inside `safe_margins(w, h)` (especially 9:16 vertical safe zones: `8%` side, `11%` top, `15%` bottom). Target **3.5–4.8s average shot length**: a 60s cinema video must have **>= 13 distinct shots/beats**, and a 2-minute (120s) video must have **>= 25 distinct shots/beats** (mixing establishing wides, macro close-ups, 3D geometry, documentary board sweeps, split comparisons, and impact reveals—never holding one shot for 10–15s).


## v30.0 High-Retention 9-Beat Reel Architecture & Aligned Lead Magnet CTA
- **Mandatory 9-Beat Reel Scriptwriter (`scripts/script_architect.py` + `references/scriptwriter-blueprint.md`)**: Structures every reel script through `HOOK` -> `LOCK-IN ZONE` -> `BODY BLOCK 1` -> `RE-HOOK 1` (mandatory visual backdrop flip + impact shake) -> `BODY BLOCK 2` -> `RE-HOOK 2` (200% macro zoom + 0.4s audio vacuum) -> `BODY BLOCK 3` (optional) -> `CLOSING` (optional) -> `CTA + ALIGNED LEAD MAGNET` (`--lead-magnet`), with full retention goal, 3D camera direction, 9:16 safe-frame Inter Display typography, real studio MP3 SFX, transition, and `.cube` LUT grade per beat.
