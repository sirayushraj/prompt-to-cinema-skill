# Prompt to Cinema Skill (`story-to-html-cinema`)

Turn any story script, narrative beat, or short film idea into a **standalone, self-contained single-file HTML cinema experience** — complete with automated AI direction, original character rigs, 4-layer parallax environments, camera motion, lighting palettes, procedural stereo soundtrack, H.264/AAC mastering, and a theatrical film-grain web player.

Designed to work reliably across both **frontier models** and **compact open-source models** via deterministic cinematography blueprints and bundled Python scripts.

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

### Option 2: Paste into Any AI Assistant

Give your AI assistant this link and prompt:

> Install the skill from `https://github.com/sirayushraj/prompt-to-cinema-skill`

### Option 3: Manual / Local Open-Source Models

Clone the repo into your agent's skills directory (for example `.agents/skills/story-to-html-cinema/` or `.claude/skills/story-to-html-cinema/`):

```bash
git clone https://github.com/sirayushraj/prompt-to-cinema-skill.git
```

For local LLMs without native skill discovery, load `SKILL.md` into your system prompt and make the `references/`, `assets/`, and `scripts/` folders available in the working directory.

## Requirements

- **Python 3.9+** with `Pillow` (`pip install pillow`; optional `numpy` for faster gradients and vignetting)
- **FFmpeg** (`ffmpeg` and `ffprobe` on `PATH`) for H.264/AAC cinema mastering

## Example Prompt

Once installed, trigger it with any story or script:

> Use `story-to-html-cinema` to turn this script into a 40-second standalone HTML short film: At twilight, a lone lantern-keeper on a stormy sea cliff lights an ancient brass beacon; the beam cuts through the fog and awakens a glowing whale beneath the waves, which breaches into the starlit sky before diving back into calm water.

## Repository Structure

```text
prompt-to-cinema-skill/
├── SKILL.md                                # Skill entry point & 6-phase director pipeline
├── README.md                               # Documentation & install instructions
├── LICENSE                                 # MIT License
├── references/
│   ├── director-psychology-and-storycraft.md # Nolan/Ghibli pacing, hooks, metaphors, emotion
│   ├── typography-and-premium-polish.md      # Theatrical typography, safe margins, anti-slop audit
│   ├── cinematography-bible.md               # 12-shot arc, camera easing, palettes, transitions
│   └── character-and-world-craft.md          # Identity lock, Tier 1 WebGL / Tier 2 painterly rigs
├── assets/
│   └── cinema-player-template.html         # Single-file HTML cinema player with film grain
└── scripts/
    ├── cinema_engine.py                    # 2D animation, parallax, lighting & FFmpeg pipe
    ├── sound_engine.py                     # Zero-dependency stereo soundtrack & foley synth
    └── package_html_cinema.py              # Standalone HTML packager CLI
```

## License

MIT — see [LICENSE](LICENSE).
