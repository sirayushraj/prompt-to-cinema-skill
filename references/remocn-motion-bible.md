# Remotion + Remocn Motion Component Bible (v15.0)

Infuses [`remotion-dev/remotion`](https://github.com/remotion-dev/remotion) deterministic frame math and [`Remocn/remocn`](https://github.com/Remocn/remocn) production motion components across **`/cinema`**, **`/reel`**, and **`/edit`** — with **zero npm build required at runtime** AND optional real **React/TypeScript Remotion project export**.

---

## 1. Zero-Build-Step Browser Motion Engine (`assets/remocn-motion-kit.js`)

Runs deterministically inside local headless Chromium via `scripts/remocn_renderer.py`:
- **Remotion Math Primitives**: `spring({ frame, fps, config })`, `interpolate()`, `Easing`, `noise2D()` (deterministic Perlin/value noise), and SVG `stroke-dashoffset` draw-on.
- **Procedural Shader Backgrounds**: `aurora_mesh` (flowing multi-orb gradient + bokeh), `blueprint_cad` (sweeping CAD scanline grid), `noir_spotlight` (volumetric warm cinema spotlight), `risograph_grain` (warm print-paper halftone).
- **Remocn Components**:
  - `soft_blur_in` per-word kinetic typography with automatic numeric accent highlighting
  - `kpi_bento` 3-card glassmorphic rolling odometer + SVG sparkline draw-on + progress bar grid
  - `terminal` macOS-chrome CLI/AI typing simulation with blinking caret & green checkmarks
  - `hero` story cards featuring embedded v14 2D Studio Characters (`studio_characters.py`)
  - `logo_sting` orbital ring SVG draw-on + metallic light-sheen wordmark finale
  - **Transitions**: `soft_blur_dissolve`, `curtain_slide`, `zoom_whip`, `iris_wipe`

---

## 2. Usage Across All 3 Studio Modes

- **`/cinema` (16:9 Widescreen Remocn Motion Film)**:
  ```bash
  python3 scripts/render_from_json.py --film film.json --outdir build_remocn --style remocn_stage --template product_launch --fps 30
  ```
- **`/reel` (9:16 Vertical Remocn Social Reel)**:
  ```bash
  python3 scripts/remocn_renderer.py --film film.json --outdir build_reel --aspect 9:16 --template social_reel --fps 30
  ```
- **Real React / TypeScript Remotion Studio Export** (for adding any of Remocn's 935 components via `npx shadcn@latest add @remocn/<name>` or the hosted MCP at `https://remocn.dev/mcp`):
  ```bash
  python3 scripts/export_remotion_tsx.py --film film.json --outdir remotion_project
  ```
