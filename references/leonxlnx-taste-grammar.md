# Taste Dials, Anti-Slop Grammar & The Variance Mandate (v23.0)

Infuses [`Leonxlnx/taste-skill`](https://github.com/Leonxlnx/taste-skill) directly into `/reel`, `/cinema`, `/edit`, and `/factory` so no video ever looks like generic AI template slop.

---

## 1. The Three Tunable Taste Dials (1–10 Scale)

Configure these in `brief.json` (`"taste_dials": {"design_variance": 8, "motion_intensity": 7, "visual_density": 4}`) or via `scripts/taste_director.py`:

| Dial | Low (`1–3`) | Balanced (`4–7`) | High (`8–10`) |
| :--- | :--- | :--- | :--- |
| **`DESIGN_VARIANCE`** | Clean centered symmetry | Crisp split-hierarchy | Asymmetric editorial grids, Swiss off-axis typography, Z-axis cascades |
| **`MOTION_INTENSITY`** | Calm minimal ease-out | Snappy asymmetric springs | Kinetic overshoot choreography, physics drops, dolly pushes |
| **`VISUAL_DENSITY`** | Luxury whitespace (magazine) | Balanced focal hero + clean caption | Rich telemetry, bento metrics, spectral heatmaps |

---

## 2. The Variance Mandate (Never Repeat a Template Twice)

Run `python3 scripts/taste_director.py --roll --title "<title>"` (or let `reel_director.py --reel-template auto` call `roll_design_plan()` automatically). Using a deterministic prompt-hash seed, it selects a fresh combination of:
- **Vibe Archetype**: `editorial_luxury` (warm ivory paper + serif display + terracotta), `industrial_brutalist` (Swiss sharp grid + oversized black/white type + vermilion `#FF3B30`), `ethereal_glass` (obsidian + double-bezel frosted glass), or `soft_structuralism` (warm charcoal + muted sage/champagne).
- **Layout Archetype**: `asymmetric_split`, `swiss_editorial_grid`, `z_axis_cascade`, or `double_bezel_bento`.

---

## 3. Non-Negotiable Anti-Slop Directives

1. **Zero Cheap Meta-Labels**: NEVER print `"SCENE 01"`, `"STAGE 1"`, `"BEAT 3"`, or `"SECTION 02"` on screen. Every visible word must earn its place in the story.
2. **No Nested-Box Clutter**: Never trap cards inside cards or stack fake micro-UI pills over the hero frame.
3. **Double-Bezel Precision**: When using cards, pair a subtle outer hairline rim with a crisp inner surface and generous padding.
4. **Zero Emojis in Rendered Copy**: Keep typography clean, editorial, and timeless.
