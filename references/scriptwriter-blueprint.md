# High-Retention 9-Beat Reel Scriptwriter & Lead-Magnet Blueprint (v30.0)

Every `/reel` script generated from a raw passage, topic, or voice recording MUST follow the **9-Beat Retention Architecture** (`scripts/script_architect.py`) with agency-level production detailing on every single beat.

## 1. The 9-Beat Viral Retention Structure
| # | Stage | Timing | Retention Psychology | Mandatory Visual / Audio Craft |
|---|---|---|---|---|
| **1** | **HOOK** | `0.0–2.5s` | Stop the scroll in `<1.5s` with immediate tension or visual shock. | Fast 3D whip push-in (180° motion blur) + `04 - Reverb Impact.mp3`. |
| **2** | **LOCK-IN ZONE** | `2.5–6.0s` | Confirm the promise & open a curiosity loop past the 5s drop-off. | Controlled 3D pull-back revealing the full system + `33 - Swoosh.mp3`. |
| **3** | **BODY BLOCK 1** | `~4–6s` | First concrete visual proof / real demo (zero abstract filler). | Layered 3D UI / real product macro + `02 - Camera click.mp3`. |
| **4** | **RE-HOOK 1** | `~2–3s` | **Attention reset** via contrast flip or counter-intuitive twist. | **Mandatory backdrop flip** (Obsidian ↔ Gallery White) + camera shake + `41 - CineStrike.mp3`. |
| **5** | **BODY BLOCK 2** | `~4–6s` | Escalate with live mechanism, split-screen proof, or transformation. | Dynamic 3D split-view dolly + synced keyframe ticks + `65 - Rising Sweep.mp3`. |
| **6** | **RE-HOOK 2** | `~2–3s` | Second tension spike right before the payoff to hold completion rate. | Tight 200% off-bleed macro zoom + **0.4s audio breath/silence** + `05 - Suspense riser.mp3`. |
| **7** | **BODY BLOCK 3** *(optional)* | `~4–5s` | Final real-world metric or clincher (for 30–60s reels). | Documentary-board sweep with golden halation + `08 - Success tap.mp3`. |
| **8** | **CLOSING** *(optional)* | `~2.5–3.5s` | Identity echo bookending the opening Hook with quiet authority. | Slow 3D pull-out onto pure obsidian + mirrored floor reflection + `62 - Soft Whoosh.mp3`. |
| **9** | **CTA + ALIGNED LEAD MAGNET** | `~3–4s` | Convert viewers with a specific keyword/asset solving the exact pain in the reel. | Hero lockup card showing the exact Lead Magnet (never generic "follow for more") + `75 - Product Reveal.mp3`. |

## 2. Production Detailing Required Per Beat
Every beat in `SCRIPT.md` MUST specify:
1. `[start - end | STAGE NAME]`
2. **Retention Goal**
3. **Visuals & Camera** (exact 3D move, framing inside 9:16 `safe_margins`, lighting/backdrop shift)
4. **On-Screen Text** (`Inter Display` Bold headline + clean sub-label)
5. **Voiceover** (tightened, zero fluff)
6. **Audio & SFX** (exact bundled MP3 from `sound-effects/`, sidechain ducking, transition, cinema `.cube` LUT grade)

## 3. CLI Usage
```bash
# Full 9-beat reel script from any raw passage + aligned Lead Magnet
python3 scripts/script_architect.py \
  --passage "Your topic or paragraph..." \
  --title "MY REEL" \
  --lead-magnet "Comment 'KIT' and I'll DM you the exact workflow template." \
  --include-block3 --include-closing --outdir build_reel_script --render

# Raw voice audio -> trim dead air (voice_tight.wav) -> retention SCRIPT.md -> synced video
python3 scripts/script_architect.py \
  --from-voice raw_voice.mp3 --title "MY STORY" --outdir build_voice --render
```
