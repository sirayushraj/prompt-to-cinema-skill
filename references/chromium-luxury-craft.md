# Chromium Luxury Commercial & Zero-Clutter Taste Laws (v26.0)

Whenever creating a **product ad, brand launch, flagship commercial, or SaaS explainer**, follow these mandatory root-cause rules:

## 1. Renderer Law — Headless Chromium First, PIL Only for Illustration/Ink
- **Use Headless Chromium (`scripts/chromium_studio.py` or `scripts/remocn_renderer.py`)** for all product commercials, SaaS UI explainers, and luxury brand reels.
- Always inject HTML via CDP **`Page.setDocumentContent`** so rendering works 100% offline and never fails on `file://` or `localhost` sandbox policies.
- Use Python PIL only for hand-inked line art (`ink_line_art`), whiteboard sketches, or documentary evidence boards.

## 2. Typography Law — Ban Generic `DejaVu`
- In Chromium stages: use **`"Inter Display", "Inter", -apple-system, sans-serif`** with `-webkit-font-smoothing: antialiased`, tight negative display tracking (`-0.04em`), wide luxury wordmark tracking (`0.24em`), and masked baseline wipe-up reveals (`overflow: hidden`).
- In Python PIL fallbacks: always import **`load_premium_font()` from `scripts/font_resolver.py`** (prioritizes `InterDisplay-Bold.otf` / `InterDisplay-Regular.otf` / `Inter-Bold.otf` before ever falling back to `DejaVu`).

## 3. Background & Studio Lighting Law — Ban Visual Mud
- **BANNED on commercials**: muddy brown-black gradients, random confetti/ember dots over products, decorative vertical gridlines behind hardware, top progress bars, footer watermarks, and yellow CTA buttons.
- **REQUIRED**: Pure `#000000` obsidian void with a subtle sculpted keylight, high-contrast `#FAF9F6` gallery-white architectural flash-cuts with soft floor shadows, and mirrored obsidian glass floor reflections.

## 4. Composition Law — Cinema Framing Over PowerPoint Slides
- Never trap a macro product detail inside a rounded-rectangle picture box; zoom the actual full product off-bleed (`200%–220%`) with a smooth obsidian bottom scrim so typography sits at `>15:1` WCAG contrast.
- Never paste bordered spec pills around a luxury product; use hairline typographic hierarchy with generous negative space.
