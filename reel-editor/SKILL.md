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
