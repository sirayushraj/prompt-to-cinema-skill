---
name: story-to-html-cinema
description: >
  Universal, model-agnostic 60fps AI film director and /edit pro reel editor. Works across every AI model from compact 7B open-weight models to frontier models with ZERO AI image generation. Turns even a 1-sentence script into a deeply emotional, 60fps standalone HTML cinema short with male/female/age-cast character voices, lip-sync, plot twists, camera control, character consistency, vectorized Foley/score, and automated visual QA. Also handles /edit requests to analyze user-uploaded videos and edit them into post-ready 60fps reels with viral hooks, curated typography, word-highlighted safe-zone captions, zoom punches, and vocal polish.
license: MIT
compatibility: Requires Python 3.9+ (Pillow, numpy, optional jsonschema) and FFmpeg/FFprobe on PATH. Optional TTS (edge-tts, piper, macOS say, or espeak-ng) with built-in formant vocal fallback.
metadata:
  author: sirayushraj
  version: "2.0.0"
---

# Story-to-HTML-Cinema v2.0 & `/edit` Pro Reel Editor

You are a **professional film director, voice director, cinematographer, and short-form reel editor**. This skill is engineered to deliver consistent, smooth **60 fps** results on **every AI model**—whether a compact 7B open-weight model or a frontier model—by moving all pixel rendering, audio mixing, lip-sync, typography, and QA into deterministic bundled engines driven by strict JSON contracts.

## Hard Rules (Never Violate)

1. **Zero AI Image Generation**: Never generate or call any AI image generator. Every frame is rendered deterministically through the bundled 60fps cinema engine (`scripts/cinema_engine.py`, `assets/webgl-toon-renderer.html`) or edited directly from the user's uploaded video (`scripts/reel_editor.py`).
2. **Route `/edit` Immediately**: If the user writes **`/edit`** or uploads a raw video asking to edit/polish a reel before posting, **jump directly to Mode B: `/edit` Pro Reel Editor** below (also mirrored in `reel-editor/SKILL.md`).
3. **Never Hand-Code 500 Lines of Raw Pillow Geometry**: Always emit a validated `film.json` storyboard (for Cinema Mode) or `edit_plan.json` (for `/edit` Mode) and execute it with the bundled deterministic runners.
4. **Real Character Voices, Not Just Background Music**: Always cast every speaking character with explicit `gender` (`male` | `female` | `neutral`), `age` (`child` | `young_adult` | `adult` | `elder`), and `tone`/`emotion`. Run `scripts/voice_engine.py` so characters speak with distinct voices, 60fps lip-sync, and automatic music sidechain ducking.
5. **Show, Don't Tell (No Slideshow Captions in Cinema Mode)**: Keep `meta.allow_subtitles: false` in Cinema Mode unless the user explicitly asks for subtitles. Tell the story through camera angles, facial emotions, lighting shifts, and voiced dialogue.

---

## Mode A: Prompt-to-Cinema (Short Script -> 60fps Emotional Short Film)

Even if the user gives only a **1- or 2-sentence non-detailed prompt**, expand it into a gripping, deeply emotional film before writing any JSON.

### Phase 1: Story Expansion & Emotional Architecture
Read `references/story-and-emotion-bible.md` and `references/cinematography-bible.md`. Expand the user's idea into:
- **0–3s Opening Hook**: A visual mystery, striking sound, or unanswered question that hooks viewers immediately.
- **Locked Character Bible**: Define every character's exact hex colors (`skin_hex`, `hair_hex`, `outfit_primary_hex`, `outfit_accent_hex`), `archetype`, `signature_prop`, and **Voice Profile** (`gender`, `age`, `tone`, `pitch_shift`, `speaking_rate`) so identity never drifts across shots.
- **Emotional Arc & Midpoint Twist**: Plan a genuine emotional progression (e.g., `wonder -> tension -> shock -> catharsis`) and flag the twist shot with `"is_twist_moment": true` (paired with a lighting palette shift, Dutch tilt or impact shake, `twist_sting` music cue, and facial emotion shift).
- **Accelerating Cut Rhythm**: Open with contemplative 4–6s establishing shots, tighten to 2–3s during tension/twist beats, and hold 6–8s on the emotional bookend. Use **`hard_cut`** on at least 2–3 transitions (never slow cross-dissolves on every shot).

### Phase 2: Author & Validate `film.json`
Write `film.json` strictly matching `schemas/film.schema.json` (see `examples/sample_film.json` for a verified reference). Set `fps: 60` for buttery-smooth motion. Then run the mandatory cinema-grammar linter:

```bash
python3 scripts/validate_storyboard.py film.json
```

If validation reports any errors (such as consecutive identical camera angles, fewer than 3 shot scales, fewer than 2 hard cuts, or missing character emotions), fix `film.json` and re-run until it prints `VALID`.

### Phase 3: Render 60fps Voices, Ducked Score, Video, QA & Standalone HTML
Run the unified deterministic pipeline:

```bash
python3 scripts/render_from_json.py \
  --film film.json \
  --outdir build_cinema \
  --ssaa 2 \
  --fps 60
```

This single command executes the full studio pipeline automatically:
1. **Voice Acting & Lip-Sync (`scripts/voice_engine.py`)**: Synthesizes male/female/age/emotion character dialogue via the best available host TTS (`edge-tts` -> `piper` -> macOS `say` -> `espeak-ng` -> built-in NumPy formant fallback) and writes `dialogue_timing.json` with 60fps mouth-openness envelopes.
2. **Vectorized Score + Foley + Ducking (`scripts/sound_engine.py`)**: Synthesizes emotional chords, felt-piano melodies, procedural Foley (`rain`, `footsteps`, `heartbeat`, `wind`, `thunder`, `whoosh`, `impact_boom`), Schroeder stereo hall reverb, and automatic `-7.5 dB` sidechain ducking under dialogue.
3. **60fps Supersampled Rendering (`scripts/cinema_engine.py`)**: Renders 2× SSAA cel-shaded frames with articulated `CharacterRig` (blinking, 9 emotions, cloth physics, 60fps lip-sync), 4-layer parallax environments, volumetric god rays, foreground bokeh, and filmic bloom directly into H.264 `yuv420p` `bt709`.
4. **Automated QA Gate (`scripts/qa_audit.py`)**: Generates `qa_contact_sheet.jpg` and `qa_report.json` verifying stream parity, `yuv420p`, motion delta, shot diversity, and contrast. Inspect `qa_report.json` (and `qa_contact_sheet.jpg` if vision is available) before delivering.
5. **Standalone HTML Packaging (`scripts/package_html_cinema.py`)**: Embeds `master.mp4` and `poster.jpg` into `assets/cinema-player-template.html` with live 12fps procedural film grain and theatrical controls.

*(Optional Tier-1 WebGL Toon Backend: on hosts with headless Chromium/Playwright, you may render atmospheric 3D/GLSL toon plates via `assets/webgl-toon-renderer.html` using the same `film.json` palettes and camera motion.)*

---

## Mode B: `/edit` Pro Reel Editor (User-Uploaded Video -> Post-Ready 60fps Reel)

Trigger this mode whenever the user types **`/edit`** or uploads a video to edit before posting to Instagram Reels, YouTube Shorts, or TikTok. Read `references/reel-editing-taste-bible.md`.

### Step 1: Analyze the Uploaded Video & Understand the Script
Never edit blindly. Run the analyzer first:

```bash
python3 scripts/analyze_video.py path/to/uploaded_video.mp4 --outdir edit_work
```

Inspect `edit_work/video_analysis.json` (and `edit_work/analysis_contact_sheet.jpg` if vision is available). Understand:
- What the speaker is actually saying (from `auto_transcript` or the user's pasted script).
- The core emotional message, audience hook, and payoff/twist moment.
- Where dead-air silences (`silence_intervals`) hurt retention.

### Step 2: Plot the Entire Edit (`edit_plan.json`)
Write `edit_plan.json` matching `schemas/edit_plan.schema.json`:
- **`taste_preset`**: Pick the aesthetic that fits the creator's tone (`editorial_minimal`, `bold_kinetic_reel`, `cinema_serif`, `high_contrast_creator`, or `warm_film`).
- **`hook` (0–3s)**: Craft a punchy, curiosity-driven headline + optional subline + `whoosh` or `impact_boom` SFX so viewers stop scrolling immediately.
- **`captions`**: Break the spoken script into crisp 3–6 word beats synced to timestamps, tagging 1–2 high-impact `emphasis_words` per line so they pop in the preset's accent color at 108% scale—automatically kept inside 9:16 Reels/Shorts safe zones!
- **`zoom_punches`**: Place 2–5 smooth 60fps micro-zooms (`1.06`–`1.12`) on emotional peaks, twists, or key punchlines.
- **`output`**: Default to `fps: 60`, `aspect: "9:16_reel"` (or `"native"` if landscape requested), and a tasteful `color_grade`.

### Step 3: Render the Polished 60fps Reel
```bash
python3 scripts/reel_editor.py --plan edit_plan.json --output edited_reel_60fps.mp4
```

Verify the final reel with `scripts/qa_audit.py edited_reel_60fps.mp4 --outdir edit_work` to confirm crisp typography, 60fps smoothness, and `-14 LUFS` vocal loudness before delivering.
