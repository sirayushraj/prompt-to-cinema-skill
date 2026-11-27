# Premium Cinema Typography and Polish Guide

Typography can elevate a short film into a festival piece or instantly ruin it like a cheap template. Follow these strict rules whenever titles, chapter cards, or optional captions appear on screen.

## 1. The Default Rule: Visuals First, Text Minimal

- **Pure Cinema Default**: If the story can be understood through visual action, lighting, and music (like a Ghibli or Pixar short), use **zero on-screen subtitles**. Reserve typography strictly for an opening title (or player veil) and an optional closing epigraph.
- **When Captions / Narration Are Requested**: Treat each line like a theatrical A24/Criterion title card, never like an auto-generated social-media caption box.

## 2. Theatrical Typography System

- **Font Pairing**:
  - *Film Titles & Poetic Epigraphs*: Classic high-contrast serif (`Iowan Old Style`, `Georgia`, `Palatino`, `DejaVu Serif`), regular weight (`400`), uppercase or title case with wide letter-spacing (`tracking: +12% to +25%`).
  - *Sparse Narration Captions*: Clean humanist/geometric sans (`Inter`, `DejaVu Sans`, `Helvetica Neue`), medium weight (`400-500`), sentence case, never bold neon or comic fonts.
- **Color Restraint**:
  - Primary text: Warm ivory (`#f3ead8`) or crisp off-white (`#f5f6f8`), never harsh pure `#ffffff` on bright scenes.
  - Accent highlight (use sparingly on 1 key word or title): Match the film's `palette.accent_glow` (`#f2c879`, `#6ef3d6`, etc.).
- **Safe-Area Margins (Zero Clipping Guarantee)**:
  - Horizontal safe zone: Keep ALL text strictly inside the central **76% of frame width** (at least **12% padding** on both left and right edges).
  - Vertical safe zone: Place lower captions at **84% to 90% of frame height** (never higher over a character's chest or face, and never touching the bottom border).
  - Line length: Maximum **38 to 44 characters per line** and maximum **2 lines** on screen at once. Auto-wrap cleanly; never let text run near the frame edge.

## 3. Legibility Without Ugly Gray Bars

- **NEVER draw an opaque or full-width dark gray rectangle** spanning edge-to-edge across the video (it breaks immersion and looks broken during fade transitions).
- Instead, use one of two theatrical treatments:
  1. **Soft Bottom Gradient Scrim**: A subtle transparent-to-dark vertical feather along the bottom 18% of the frame (only while text is visible, fading out completely to `alpha = 0` during scene cuts and blank transitions).
  2. **Soft Multi-Pass Text Shadow**: Render the text with a soft Gaussian-blurred dark shadow (`offset +2px`, `blur radius 6px`, `opacity 65%`) directly over clean negative space.

## 4. Motion and Breath Timing for Text

- Fade text in smoothly over `0.35s` (`ease_out_expo`) and fade out cleanly over `0.30s` **at least `0.25s` before a scene cut** so text never lingers awkwardly across transitions.
- Leave `0.4s` of quiet visual breathing room between consecutive caption beats so the viewer can absorb the imagery.

## 5. What Makes a Video Look "Premium" vs. "AI Slop"

Run this visual polish audit before rendering the full film:

- **Aspect Ratio**: Theatrical `1.85:1` widescreen (`1920x1040` or `1280x692`) unless vertical format was explicitly requested.
- **Color Discipline**: Maximum 1 dominant atmospheric hue + 1 warm/cool accent glow per scene. Never mix clashing rainbow primaries.
- **Smooth Optical Bloom**: Always use Gaussian-blurred glow layers (`ScenePainter.draw_glow` v2). Stepped concentric rings immediately look broken.
- **Organic Silhouettes**: Foliage, clouds, dust, and mist must use multi-tone painterly clusters, never raw single ellipses or solid flat boxes.
- **Weighted Motion**: Every camera move, character gesture, and fade uses smooth easing curves — zero mechanical linear snaps and zero frozen slideshow frames.
