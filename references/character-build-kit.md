# Universal Shared-Skeleton Character Kit (v13.0)

Inspired by [`tinhthanh/character-skill-build`](https://github.com/tinhthanh/character-skill-build), **every character across `/cinema`, `/reel`, and `/edit`** is built declaratively on a single shared skeleton (`scripts/character_kit.py`) so **any AI model (5B open-weight through frontier)** creates consistent, mistake-free characters without freehand drawing.

---

## 1. Pick Presets — Never Guess Proportions or Limbs

In `brief.json` (or `film.json` / `brand/character.json`), define each character with compact preset keys:

```json
{
  "name": "Maya",
  "gender": "female",
  "age": "young_adult",
  "body_preset": "adult",
  "hairstyle": "ponytail",
  "outfit": "hoodie",
  "glasses": true,
  "held_item_r": "phone",
  "skin_hex": "#e2b898",
  "hair_hex": "#1d1b24",
  "outfit_primary_hex": "#2a3b4d",
  "outfit_accent_hex": "#f5b700"
}
```

- **6 Body Presets**: `child`, `teen`, `adult`, `tall`, `stocky`, `elder` (locks head-to-body ratio, `torso_width`, and `stoop`).
- **11 Hairstyles**: `short_crop`, `swept`, `bob`, `ponytail`, `curly`, `spiky`, `long_wave`, `bun`, `buzz`, `bald`, `side_part`.
- **9 Outfits**: `hoodie`, `suit`, `tee`, `shirt`, `coat`, `dress`, `scrubs`, `apron`, `tunic`.
- **Held Items + Smart Free-Hand Auto-Switch**: Set `held_item_l` or `held_item_r` (`phone`, `cup`, `clipboard`, `book`, `briefcase`, `mic`). One-handed gestures (`wave`, `point_up`, `open_palm`, `chin_think`, `peace_sign`) automatically route to the **free hand** so characters never clip through their own props.
- **Companion Pets**: Set `"species": "dog"` or `"cat"` for species-appropriate poses (`wag`, `bark`, `beg`, `meow`, `stretch`).
- **9 Mood Expressions**: `neutral`, `calm`, `happy`, `laughing`, `worried`, `sad`, `angry`, `surprised`, `determined`.

---

## 2. Verify Every Character Before Full Render (`--check` & `--sheet`)

Before rendering a full film or reel, run the automated character × action audit and generate a 2×4 visual turnaround & cross-mode pose sheet (showing both `/cinema` Cubic Bézier poses and `/reel` 48×48 pixel-avatar twins side by side):

```bash
python3 scripts/character_kit.py --film film.json --check --sheet build/character_sheet.png
```

`scripts/validate_storyboard.py` also runs `audit_film_characters()` automatically on every render so broken IDs, invalid hex colors, or held-item conflicts are caught before a single frame renders.
