# Prompt-to-Cinema v2.0 + `/edit` Pro Reel Editor

A **universal, model-agnostic AI filmmaking & reel-editing skill** engineered to work reliably on **every AI model**—from compact 7B open-weight local models to frontier models—with **zero AI image generation**.

Turn even a single-sentence idea into a **60 fps standalone HTML cinema short** with male/female/age-cast character voices, lip-sync, plot twists, camera control, vectorized Foley/score, and automated visual QA—or type **`/edit`** on any uploaded video to turn it into a post-ready **60 fps Reel / Short** with viral hooks, curated typography, safe-zone captions, zoom punches, and `-14 LUFS` vocal polish.

## Install

### Option 1: One-Line CLI (`npx skills`)

Works with Claude Code, Cursor, Codex, Gemini CLI, Windsurf, GitHub Copilot, and any [Agent Skills](https://agentskills.io/home)-compatible tool (requires Node.js 22+):

```bash
npx skills add sirayushraj/prompt-to-cinema-skill
```

To install globally across all projects:

```bash
npx skills add sirayushraj/prompt-to-cinema-skill -g
```

### Option 2: Paste Directly Into Any AI Assistant

Copy and paste this prompt into your AI assistant so it installs the skill and starts automatically:

> Install the skill from `https://github.com/sirayushraj/prompt-to-cinema-skill`

### Option 3: Manual / Local Open-Source Models

Clone the repo into your agent's skills directory (for example `.agents/skills/story-to-html-cinema/` or `.claude/skills/story-to-html-cinema/`):

```bash
git clone https://github.com/sirayushraj/prompt-to-cinema-skill.git
```

For local LLMs without native skill discovery, load `SKILL.md` (or `reel-editor/SKILL.md` for `/edit` only) into your system prompt and make the `schemas/`, `references/`, `assets/`, and `scripts/` folders available in the working directory.

## Example Prompts

### Cinema Mode (1-Sentence Idea -> 60fps Voiced HTML Short Film)

> Use `story-to-html-cinema` to turn this short idea into a 60fps standalone HTML short film with male and female character voices, emotions, and a twist: A young woman follows a glowing lantern through a rainy forest looking for her grandfather, only to discover who really left the light for her.

### `/edit` Mode (Uploaded Video -> Post-Ready 60fps Reel)

Upload your raw clip and type:

> `/edit` Analyze this video and my script, add a strong 0–3s hook, tasteful bold kinetic captions inside Instagram Reels safe zones, subtle 60fps zoom punches on key lines, warm film color grading, and crisp vocal audio.

## What's New in v2.0

1. **Universal Declarative JSON Contract (`schemas/film.schema.json`)**: Models never hand-code 500 lines of raw Pillow geometry. Any model emits a strict `film.json` validated by `scripts/validate_storyboard.py` (enforcing shot-scale variety, hard-cut rhythm, camera angles, emotional arcs, and twists).
2. **Script-Driven Character Voices & 60fps Lip-Sync (`scripts/voice_engine.py`)**: Cast every character by `gender` (`male`/`female`/`neutral`), `age` (`child`/`young_adult`/`adult`/`elder`), and `emotion`. Auto-detects `edge-tts`, `piper`, macOS `say`, or `espeak-ng` with a built-in NumPy formant vocal fallback—automatically generating 60fps mouth-openness envelopes and `-7.5 dB` music sidechain ducking.
3. **60fps Supersampled Cinema Engine (`scripts/cinema_engine.py`)**: Full articulated `CharacterRig` (6 facings, 9 poses, 9 facial emotions, natural blinking, cloth sway, lip-sync), 2× SSAA anti-aliasing, 7 painterly environments, volumetric god rays, Gaussian bloom, and foreground bokeh. Includes a WebGL2 toon shader template (`assets/webgl-toon-renderer.html`) for headless Chromium hosts.
4. **Vectorized NumPy Audio & Foley (`scripts/sound_engine.py`)**: 50–100× faster soundtrack generation with Schroeder stereo hall reverb, felt-piano/orchestral pads, procedural Foley (`rain`, `footsteps`, `heartbeat`, `thunder`, `wind`, `water_ripple`, `whoosh`, `impact_boom`), and sidechain voice ducking.
5. **Automated Visual & Audio QA Gate (`scripts/qa_audit.py`)**: Generates a 3×3 contact sheet and checks motion delta, inter-shot diversity, contrast, `yuv420p` compatibility, and A/V duration parity before delivery.
6. **Built-In `/edit` Pro Reel Editor (`reel-editor/SKILL.md` + `scripts/analyze_video.py` + `scripts/reel_editor.py`)**: Analyzes uploaded videos and scripts first, plots `edit_plan.json`, and exports a 60fps post-ready reel with viral hooks, curated designer typography, safe-zone word-highlighted captions, zoom punches, and `-14 LUFS` vocal polish.

## Requirements

- **Python 3.9+** with `Pillow`, `numpy`, and `jsonschema` (`pip install pillow numpy jsonschema`)
- **FFmpeg & FFprobe** on `PATH` (with `libass` for `/edit` kinetic typography)
- **Optional Neural Voices**: `pip install edge-tts` (recommended for realistic male/female/elder/child voices) or local `piper` / `espeak-ng`

## CLI Quick Reference (For Testing Locally)

```bash
# Cinema Mode
python3 scripts/validate_storyboard.py examples/sample_film.json
python3 scripts/render_from_json.py --film examples/sample_film.json --outdir build_demo --fps 60 --ssaa 2

# /edit Reel Mode
python3 scripts/analyze_video.py my_raw_reel.mp4 --outdir edit_work
python3 scripts/reel_editor.py --plan edit_plan.json --output edited_reel_60fps.mp4
```

## Repository Structure

```text
prompt-to-cinema-skill/
├── SKILL.md                                # Unified v2.0 entry point (Cinema + /edit routing)
├── README.md                               # Install commands, prompts & documentation
├── LICENSE                                 # MIT License
├── reel-editor/
│   └── SKILL.md                            # Standalone /edit Pro Reel Editor skill
├── schemas/
│   ├── film.schema.json                    # Declarative 60fps cinema storyboard contract
│   └── edit_plan.schema.json               # Declarative /edit reel plan contract
├── references/
│   ├── story-and-emotion-bible.md          # Short-script expansion, twists & voice casting
│   ├── cinematography-bible.md             # Shot scales, camera easing, palettes & rhythm
│   ├── character-and-world-craft.md        # Articulated rigs, cel shading & 4-layer depth
│   └── reel-editing-taste-bible.md         # /edit hooks, typography presets & safe zones
├── assets/
│   ├── cinema-player-template.html         # Single-file HTML cinema player with film grain
│   └── webgl-toon-renderer.html            # Zero-AI-image WebGL2 toon shader template
├── examples/
│   └── sample_film.json                    # Verified 60fps voiced short film example
└── scripts/
    ├── validate_storyboard.py              # Schema + cinema-grammar linter
    ├── voice_engine.py                     # Male/female/age/emotion TTS + 60fps lip-sync
    ├── sound_engine.py                     # Vectorized score, Foley, reverb & ducking
    ├── cinema_engine.py                    # 60fps SSAA renderer + CharacterRig
    ├── render_from_json.py                 # End-to-end deterministic cinema runner
    ├── qa_audit.py                         # Automated contact-sheet & A/V QA gate
    ├── package_html_cinema.py              # Standalone HTML packager CLI
    ├── analyze_video.py                    # /edit pre-edit video, silence & cut analyzer
    └── reel_editor.py                      # /edit 60fps kinetic typography & reel renderer
```

## License

MIT — see [LICENSE](https://www.google.com/search?q=LICENSE).
