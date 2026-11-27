# `/edit` Pro Reel Editing & Typography Taste Bible

Use this guide whenever `/edit` is triggered on an uploaded video. Great short-form editing is **invisible taste**: clean hierarchy, breathable margins, disciplined color accents, and relentless respect for the viewer's first 3 seconds.

## 1. Understand the Script First (Before Plotting Any Effect)

Before choosing fonts or zoom punches, extract four things from the video/script:
1. **The Core Tension**: Why should a stranger stop scrolling?
2. **The Hook Phrase (max 6–8 words)**: Distill the opening premise into a punchy 0–3s headline (e.g., *"One mistake cost me 6 months"*, *"Watch what happens at 0:18"*).
3. **The Emotional Peaks**: Identify 2–5 exact timestamps where the speaker delivers a twist, statistic, or vulnerable admission—these get `zoom_punches` (`1.06`–`1.12`) and `emphasis_words`.
4. **Dead Air**: Note silence gaps > 0.55s from `video_analysis.json` that kill retention.

## 2. Choosing the Right Typography Taste Preset

| `taste_preset` | Best For | Visual Feel |
|---|---|---|
| `bold_kinetic_reel` | Storytelling, founder reels, hooks, commentary | Crisp bold uppercase hook, amber-gold active-word pop, high legibility |
| `editorial_minimal` | Design, tech explainers, thoughtful essays | Clean modern sans, restrained champagne-gold accent, quiet confidence |
| `cinema_serif` | Poetic narration, travel films, film essays | Warm parchment serif, golden-hour accent, theatrical documentary vibe |
| `high_contrast_creator` | High-energy tutorials, rapid tips, fitness | Punchy white type with mint-emerald accent pop and crisp black outline |
| `warm_film` | Lifestyle, nostalgic vlogs, personal stories | Soft warm serif + golden film contrast |

## 3. Non-Negotiable Visual Taste Rules

- **Respect 9:16 Platform Safe Zones**: Instagram Reels, TikTok, and YouTube Shorts cover the bottom 20% (caption/audio bar) and right 15% (like/comment/share stack). `reel_editor.py` automatically locks captions into the safe zone—never push text into the bottom edge.
- **3–6 Words Per Caption Beat**: Never put 2 full sentences on screen at once. Short rhythmic phrases keep eyes moving and comprehension effortless.
- **1–2 Emphasis Words Max Per Line**: Highlighting *every* word highlights *nothing*. Pop only the verb, number, or emotional twist word.
- **Smooth 60 fps Motion**: Always export at `60 fps` with sine-eased zoom punches (`1.06`–`1.12`) rather than jarring hard scale jumps.
- **Audio First**: Normalize dialogue to `-14 LUFS` with a subtle 3 kHz vocal presence lift so the reel sounds crisp on phone speakers.
