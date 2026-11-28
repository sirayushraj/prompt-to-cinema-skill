---
name: reel-editor
description: >
  Pro /edit Reel & Short-Form Video Editor. Triggered when the user types /edit or uploads a raw video to polish before posting to Instagram Reels, YouTube Shorts, or TikTok. Analyzes the video and script first, plots a tasteful edit_plan.json with a 0-3s viral hook, curated designer typography, word-highlighted safe-zone captions, 60fps emphasis zoom punches, filmic color grading, and -14 LUFS vocal audio polish—with zero AI image generation.
license: MIT
compatibility: Requires Python 3.9+ (numpy) and FFmpeg/FFprobe with libass on PATH.
metadata:
  author: sirayushraj
  version: "2.0.0"
---

# `/edit` Pro Reel & Short-Form Video Editor

Use this skill whenever the user invokes **`/edit`** or uploads a video they want polished before posting. Think like an elite short-form editor with sharp visual taste: understand the script and emotion first, plot the entire edit before touching a single frame, and export a buttery-smooth **60 fps** reel with zero AI image generation.

## 4-Step `/edit` Workflow

1. **Analyze First (`../scripts/analyze_video.py`)**:
   ```bash
   python3 ../scripts/analyze_video.py <uploaded_video.mp4> --outdir edit_work
   ```
   Read `edit_work/video_analysis.json` (resolution, FPS, loudness, dead-air silences, scene cuts, and auto-transcript). If no transcript was extracted and the user hasn't pasted the script yet, ask them for the script/caption text or summarize from audio/visuals if supported.

2. **Understand the Script & Plot `edit_plan.json`**:
   Consult `../references/reel-editing-taste-bible.md` and `../schemas/edit_plan.schema.json`. Before rendering, explicitly plot:
   - `script_understanding`: core message, target emotion, hook strategy, and payoff/twist timestamp.
   - `taste_preset`: choose `bold_kinetic_reel`, `editorial_minimal`, `cinema_serif`, `high_contrast_creator`, or `warm_film` to match the speaker's vibe.
   - `hook`: 0–3s scroll-stopping headline (max 6–8 words) + optional subline + `whoosh` or `impact_boom` SFX.
   - `captions`: 3–6 words per beat, zero typos, 1–2 `emphasis_words` highlighted per line, automatically placed in 9:16 Reels/Shorts safe zones.
   - `zoom_punches`: 2–5 smooth 60fps micro-zooms (`1.06x`–`1.12x`) on punchlines or emotional reveals.

3. **Render the 60fps Master Reel (`../scripts/reel_editor.py`)**:
   ```bash
   python3 ../scripts/reel_editor.py --plan edit_plan.json --output edited_reel_60fps.mp4
   ```

4. **Verify via QA Gate (`../scripts/qa_audit.py`)**:
   ```bash
   python3 ../scripts/qa_audit.py edited_reel_60fps.mp4 --outdir edit_work
   ```
   Confirm `PASS`, inspect `edit_work/qa_contact_sheet.jpg` (if vision is available) to verify typography never overlaps faces or UI edges, and deliver the final MP4.


## v30.0 Motion Craft & GIF Export
- Enforces Lemo-Opuscar readability hold floors (`readability_hold_sec`) on callout cards.
- Pass `--export-gif` to `scripts/reel_editor.py` to export a palette-quantized looping `.gif` preview alongside your 60fps MP4.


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


## v30.0 High-Retention 9-Beat Reel Architecture & Aligned Lead Magnet CTA
- **Mandatory 9-Beat Reel Scriptwriter (`scripts/script_architect.py` + `references/scriptwriter-blueprint.md`)**: Structures every reel script through `HOOK` -> `LOCK-IN ZONE` -> `BODY BLOCK 1` -> `RE-HOOK 1` (mandatory visual backdrop flip + impact shake) -> `BODY BLOCK 2` -> `RE-HOOK 2` (200% macro zoom + 0.4s audio vacuum) -> `BODY BLOCK 3` (optional) -> `CLOSING` (optional) -> `CTA + ALIGNED LEAD MAGNET` (`--lead-magnet`), with full retention goal, 3D camera direction, 9:16 safe-frame Inter Display typography, real studio MP3 SFX, transition, and `.cube` LUT grade per beat.
