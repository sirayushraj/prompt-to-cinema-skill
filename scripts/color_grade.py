#!/usr/bin/env python3
"""
color_grade.py — Unified Cinema Color Grading, Film Halation & .cube 3D LUT Engine (v27.0)
Unifies mismatched user photos, screen recordings, and B-roll so every shot looks filmed on one cinema camera.
Includes 6 pro grades:
  - kodak_2383      (theatrical warm highlights, deep cool shadows, subtle film S-curve)
  - apple_studio    (clean neutral whites, crisp micro-contrast, luxury skin fidelity)
  - warm_editorial  (golden editorial warmth, creamy highlights, soft matte blacks)
  - silver_mono     (Leica high-contrast monochrome with rich midtone separation)
  - midnight_teal   (cinematic thriller teal shadows + amber-gold skin/practical highlights)
  - luxury_gold     (champagne gold specular lift + pure obsidian blacks)
Supports pure NumPy/Pillow frame grading, optical film halation, and standard Adobe/DaVinci .cube 3D LUT export.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
from PIL import Image, ImageFilter

GRADES: Dict[str, dict] = {
    "kodak_2383": {
        "contrast": 1.12,
        "saturation": 1.06,
        "shadow_tint": (-0.025, 0.005, 0.035),
        "highlight_tint": (0.032, 0.014, -0.022),
        "lift": 0.015,
        "halation": 0.16,
        "mono": False,
    },
    "apple_studio": {
        "contrast": 1.07,
        "saturation": 1.02,
        "shadow_tint": (0.0, 0.0, 0.006),
        "highlight_tint": (0.006, 0.005, 0.0),
        "lift": 0.0,
        "halation": 0.04,
        "mono": False,
    },
    "warm_editorial": {
        "contrast": 1.08,
        "saturation": 0.96,
        "shadow_tint": (0.012, 0.005, -0.012),
        "highlight_tint": (0.042, 0.022, -0.018),
        "lift": 0.025,
        "halation": 0.14,
        "mono": False,
    },
    "silver_mono": {
        "contrast": 1.22,
        "saturation": 0.0,
        "shadow_tint": (0.0, 0.0, 0.0),
        "highlight_tint": (0.01, 0.008, 0.004),
        "lift": 0.005,
        "halation": 0.08,
        "mono": True,
    },
    "midnight_teal": {
        "contrast": 1.16,
        "saturation": 1.04,
        "shadow_tint": (-0.045, 0.018, 0.048),
        "highlight_tint": (0.045, 0.016, -0.028),
        "lift": 0.01,
        "halation": 0.18,
        "mono": False,
    },
    "luxury_gold": {
        "contrast": 1.14,
        "saturation": 1.05,
        "shadow_tint": (-0.01, -0.01, -0.005),
        "highlight_tint": (0.048, 0.030, -0.018),
        "lift": 0.0,
        "halation": 0.15,
        "mono": False,
    },
}


def _apply_grade_array(rgb_f: np.ndarray, grade_name: str = "kodak_2383") -> np.ndarray:
    """Apply cinema S-curve, split-toning, saturation, and lift to float32 [0..1] RGB array."""
    g = GRADES.get(grade_name, GRADES["kodak_2383"])
    x = np.clip(rgb_f, 0.0, 1.0)

    # Luminance for saturation & shadow/highlight split-toning
    lum = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
    lum3 = lum[..., None]

    if g["mono"]:
        x = np.repeat(lum3, 3, axis=-1)
    else:
        sat = float(g["saturation"])
        x = np.clip(lum3 + (x - lum3) * sat, 0.0, 1.0)

    # Filmic S-curve contrast around mid-grey 0.5
    c = float(g["contrast"])
    x = np.clip((x - 0.5) * c + 0.5, 0.0, 1.0)

    # Split-toning (shadows vs highlights)
    sh_w = (1.0 - lum3) ** 2
    hi_w = lum3 ** 2
    st = np.array(g["shadow_tint"], dtype=np.float32)
    ht = np.array(g["highlight_tint"], dtype=np.float32)
    x = x + sh_w * st + hi_w * ht

    # Matte shadow lift
    lift = float(g["lift"])
    if lift > 0:
        x = x * (1.0 - lift) + lift

    return np.clip(x, 0.0, 1.0)


def grade_frame(img: Image.Image, grade_name: str = "kodak_2383", halation: bool = True) -> Image.Image:
    """Apply unified cinema color grade + optional red-amber optical film halation to a PIL image."""
    mode = img.mode
    rgba = img.convert("RGBA")
    arr = np.array(rgba, dtype=np.float32) / 255.0
    rgb = _apply_grade_array(arr[..., :3], grade_name)

    g = GRADES.get(grade_name, GRADES["kodak_2383"])
    hal_amt = float(g.get("halation", 0.0)) if halation else 0.0
    if hal_amt > 0.01:
        # Optical film halation: bloom brightest highlights slightly in warm red-amber
        hi_mask = np.clip((rgb.max(axis=2) - 0.78) / 0.22, 0.0, 1.0)
        hi_img = Image.fromarray((hi_mask * 255.0).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(radius=9))
        bloom = (np.array(hi_img, dtype=np.float32) / 255.0)[..., None] * hal_amt
        rgb = np.clip(rgb + bloom * np.array([1.0, 0.42, 0.18], dtype=np.float32), 0.0, 1.0)

    out = np.empty_like(arr)
    out[..., :3] = rgb
    out[..., 3] = arr[..., 3]
    res = Image.fromarray((out * 255.0).astype(np.uint8), mode="RGBA")
    return res if mode == "RGBA" else res.convert(mode)


def export_cube_lut(grade_name: str, out_path: str, size: int = 17) -> str:
    """Export a real industry-standard Adobe/DaVinci/FFmpeg .cube 3D LUT file."""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    grid = np.linspace(0.0, 1.0, size, dtype=np.float32)
    lines = [
        f"TITLE \"PTC_{grade_name}\"",
        f"LUT_3D_SIZE {size}",
        "DOMAIN_MIN 0.0 0.0 0.0",
        "DOMAIN_MAX 1.0 1.0 1.0",
    ]
    # Standard .cube order: R fastest, then G, then B
    pts = np.array([[r, g, b] for b in grid for g in grid for r in grid], dtype=np.float32)
    graded = _apply_grade_array(pts, grade_name)
    for row in graded:
        lines.append(f"{row[0]:.5f} {row[1]:.5f} {row[2]:.5f}")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(p)


def ffmpeg_lut_filter(grade_name: str, cache_dir: str = "/tmp/ptc_luts") -> str:
    """Return an FFmpeg `lut3d='...'` filter string for real-time video color grading."""
    lut_file = Path(cache_dir) / f"{grade_name}.cube"
    if not lut_file.is_file():
        export_cube_lut(grade_name, str(lut_file), size=17)
    esc = str(lut_file).replace("\\", "/").replace(":", "\\:")
    return f"lut3d='{esc}'"


def main() -> int:
    ap = argparse.ArgumentParser(description="Unified Cinema Color Grading & .cube 3D LUT Engine (v27.0).")
    ap.add_argument("--grade", default="kodak_2383", choices=list(GRADES.keys()))
    ap.add_argument("--export-cube", default="", help="Export a .cube 3D LUT to this path")
    ap.add_argument("--input-image", default="", help="Optional image to grade")
    ap.add_argument("--output-image", default="", help="Destination graded image")
    args = ap.parse_args()

    if args.export_cube:
        out = export_cube_lut(args.grade, args.export_cube)
        print(f"Exported 3D LUT: {out} (grade={args.grade})")
    if args.input_image and args.output_image:
        im = Image.open(args.input_image)
        grade_frame(im, args.grade).save(args.output_image)
        print(f"Graded image saved: {args.output_image} (grade={args.grade})")
    if not args.export_cube and not args.input_image:
        print("Available cinema grades:", ", ".join(GRADES.keys()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
