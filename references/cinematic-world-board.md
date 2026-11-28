# `/cinema` Continuous-Camera Documentary World Craft (v12.0)

Inspired by [`Moh4696/cinematic-skill`](https://github.com/Moh4696/cinematic-skill), `/cinema` now supports **two widescreen film styles** from the exact same 15-line `brief.json` fast-path (so every AI model — 5B local through frontier — gets deterministic cinema with zero AI image generation and zero `skia-python` dependency):

1. **`narrative` (Default)**: Animated Cubic Bézier characters, lived-in environments, multi-camera blocking (`desk` + `window`), overlapping cross-dissolves, and golden light-leaks (`scripts/cinema_engine.py`).
2. **`documentary_board`**: **One continuous camera move over a single 3840×2160 designed world canvas** (`scripts/documentary_board.py`) ending in a sweeping full-board pull-back reveal.

---

## 1. Choose the Right World Look (`--look` or `meta.look`)

| Look | Best For | Visual Identity |
|---|---|---|
| `cork_evidence` | Documentaries, history, true crime, investigative essays | Warm corkboard grain, parchment evidence cards, crimson pushpins & catenary red string, yellow highlighter swipes, slamming red stamps |
| `studio_charcoal` | Product launches, founder stories, brand case studies | Matte charcoal studio desk, dark slate cards, editorial gold accents & rolling KPI counters |
| `blueprint_paper` | Science, engineering, architecture, how-it-works explainers | Technical blueprint drafting grid, crisp white spec cards, vermilion annotations & route diagrams |
| `night_slate` | Tech deep-dives, space, trailers, cybersecurity | Deep obsidian slate, electric cyan accents, high-contrast spotlight vignette |

---

## 2. Word-Cued Tactile Mechanics (Zero Hand-Written Python Required)

Every beat in `film.json` automatically drives:
- **Continuous Camera Glide**: Smooth `ease_in_out_cubic` diagonal sweeps with slight crane pull-out mid-move and organic breathing on hold.
- **Moving Camera Spotlight**: Soft radial vignette keeps one unmistakable hero card lit per narration line.
- **Slamming Stamps**: Spring-overshoot rubber stamps (`DEPLETED`, `CONFIRMED`, `EVIDENCE`, `LOCKED IN`, or custom `board_card.stamp`) timed to `voice_engine.py` word timestamps + impact SFX.
- **Highlighter Swipes & Rolling Counters**: Yellow/accent highlighter sweeps across the lead line while numeric figures roll up dynamically and get circled in ink.
- **Final Pull-Back Reveal**: The last 2.2 seconds smoothly zoom out across the entire 3840×2160 board showing all pinned cards, red strings, and route map connected as one story.

---

## 3. Universal 5B-Model Invocation

Any AI model only writes a tiny 10–15 line `brief.json` with `"cinema_style": "documentary_board"` and `"look": "cork_evidence"` (or passes `--style documentary_board --look cork_evidence` to `render_from_json.py`):

```bash
python3 scripts/expand_brief.py brief.json --output film.json
python3 scripts/render_from_json.py --film film.json --outdir build_doc --style documentary_board --look cork_evidence --fps 30
```
