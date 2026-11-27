# Prompt-to-Cinema v2.0 + `/edit` Pro Reel Editor

A **universal, model-agnostic AI filmmaking & reel-editing skill** engineered to work reliably on **every AI model**—from compact 7B open-weight local models to frontier models—with **zero AI image generation**.

## What's New in v2.0

1. **Universal Declarative JSON Contract (`schemas/film.schema.json`)**: Models never hand-code 500 lines of raw Pillow geometry. Any model emits a strict `film.json` validated by `scripts/validate_storyboard.py` (enforcing shot-scale variety, hard-cut rhythm, camera angles, emotional arcs, and twists).
2. **Script-Driven Character Voices & 60fps Lip-Sync (`scripts/voice_engine.py`)**: Cast every character by `gender` (`male`/`female`/`neutral`), `age` (`child`/`young_adult`/`adult`/`elder`), and `emotion`. Auto-detects `edge-tts`, `piper`, macOS `say`, or `espeak-ng` with a built-in NumPy formant vocal fallback—automatically generating 60fps mouth-openness envelopes and `-7.5 dB` music sidechain ducking.
3. **60fps Supersampled Cinema Engine (`scripts/cinema_engine.py`)**: Implements the full articulated `CharacterRig` (6 facings, 9 poses, 9 facial emotions, natural blinking, cloth sway, lip-sync), 2× SSAA anti-aliasing, 7 painterly environments, volumetric god rays, Gaussian bloom, and foreground bokeh. Includes a WebGL2 toon shader template (`assets/webgl-toon-renderer.html`) for headless Chromium hosts.
4. **Vectorized NumPy Audio & Foley (`scripts/sound_engine.py`)**: 50–100× faster soundtrack generation with Schroeder stereo hall reverb, felt-piano/orchestral pads, procedural Foley (`rain`, `footsteps`, `heartbeat`, `thunder`, `wind`, `water_ripple`, `whoosh`, `impact_boom`), and sidechain voice ducking.
5. **Automated Visual & Audio QA Gate (`scripts/qa_audit.py`)**: Generates a 3×3 contact sheet and checks motion delta, inter-shot diversity, contrast, `yuv420p` compatibility, and A/V duration parity before delivery.
6. **NEW `/edit` Pro Reel Editor (`reel-editor/SKILL.md` + `scripts/analyze_video.py` + `scripts/reel_editor.py`)**: Upload any raw video and type `/edit` to analyze the script/silences first, plot a tasteful `edit_plan.json`, and render a 60fps post-ready reel with a 0–3s viral hook, curated designer typography, word-highlighted safe-zone captions, micro zoom-punches, filmic color grading, and `-14 LUFS` vocal polish.

## Quick Start

### Cinema Mode (Prompt -> 60fps HTML Short Film)
```bash
python3 scripts/validate_storyboard.py examples/sample_film.json
python3 scripts/render_from_json.py --film examples/sample_film.json --outdir build_demo --fps 60 --ssaa 2
```

### `/edit` Mode (Uploaded Video -> 60fps Post-Ready Reel)
```bash
python3 scripts/analyze_video.py my_raw_reel.mp4 --outdir edit_work
# Plot edit_plan.json from video_analysis.json, then render:
python3 scripts/reel_editor.py --plan edit_plan.json --output edited_reel_60fps.mp4
```

## Requirements
- **Python 3.9+** with `Pillow` and `numpy` (`pip install pillow numpy jsonschema`)
- **FFmpeg & FFprobe** (with `libass` for `/edit` kinetic typography)
- **Optional Neural Voices**: `pip install edge-tts` (recommended for ultra-realistic male/female/elder/child voices) or local `piper` / `espeak-ng`.
