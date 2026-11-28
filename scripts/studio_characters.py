#!/usr/bin/env python3
"""
studio_characters.py - Studio-Grade 2D Illustrated Vector Character & Pet Renderer (v14.0).

Inspired by the crisp 2D illustrated character craft of tinhthanh/character-skill-build:
  - 2x supersampled anti-aliased rendering with clean dark-slate vector outlines (#232A36)
  - Charming stylized proportions (~3.3 heads tall), big glossy eyes with dual specular
    catchlights, soft rosy cheek blushes, expressive eyebrows, and synced talking mouths
  - 11 distinct hairstyles (bun, ponytail, pigtails, spiky, long_wave, bob, bald, side_part,
    short_crop, curly, swept) with back-hair & front-bang layering
  - 10 tailored outfits (tee, scrubs, coat, suit, apron, hoodie, cardigan, shirt, dress,
    blouse_skirt) + glasses, mustache/beard, surgical_cap, stethoscope, and held props
    (cup, clipboard, phone, book, briefcase, mic) with smart free-hand gesture switching
  - 3 companion pet rigs (dog, cat, shiba) in the exact same 2D illustrated style
  - 100% deterministic Python (Pillow), zero AI image generation, works for ALL AI models.
"""

import math
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

OUTLINE = (35, 42, 54, 255)


def _hex(h: str, fallback: Tuple[int, int, int] = (238, 198, 170)) -> Tuple[int, int, int]:
    if not isinstance(h, str):
        return fallback
    s = h.strip().lstrip("#")
    if len(s) != 6:
        return fallback
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return fallback


def _mix(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _rgba(c: Tuple[int, int, int], a: int = 255) -> Tuple[int, int, int, int]:
    return (c[0], c[1], c[2], a)


def _draw_capsule(
    d: ImageDraw.ImageDraw,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    r: float,
    fill: Tuple[int, int, int, int],
    ow: int,
) -> None:
    """Draw a smooth outlined rounded limb segment."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 1e-3:
        d.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=fill, outline=OUTLINE, width=ow)
        return
    nx, ny = -dy / L, dx / L
    # Outer stroke pass (clean silhouette)
    ro = r + ow * 0.55
    poly_o = [
        (p0[0] + nx * ro, p0[1] + ny * ro),
        (p1[0] + nx * ro, p1[1] + ny * ro),
        (p1[0] - nx * ro, p1[1] - ny * ro),
        (p0[0] - nx * ro, p0[1] - ny * ro),
    ]
    d.polygon(poly_o, fill=OUTLINE)
    d.ellipse([p0[0] - ro, p0[1] - ro, p0[0] + ro, p0[1] + ro], fill=OUTLINE)
    d.ellipse([p1[0] - ro, p1[1] - ro, p1[0] + ro, p1[1] + ro], fill=OUTLINE)
    # Inner fill pass
    ri = max(1.0, r - ow * 0.45)
    poly_i = [
        (p0[0] + nx * ri, p0[1] + ny * ri),
        (p1[0] + nx * ri, p1[1] + ny * ri),
        (p1[0] - nx * ri, p1[1] - ny * ri),
        (p0[0] - nx * ri, p0[1] - ny * ri),
    ]
    d.polygon(poly_i, fill=fill)
    d.ellipse([p0[0] - ri, p0[1] - ri, p0[0] + ri, p0[1] + ri], fill=fill)
    d.ellipse([p1[0] - ri, p1[1] - ri, p1[0] + ri, p1[1] + ri], fill=fill)


def _draw_pet(
    d: ImageDraw.ImageDraw,
    cx: float,
    foot_y: float,
    h: float,
    species: str,
    t: float,
    ow: int,
) -> None:
    """Draw adorable 2D illustrated dog, cat, or shiba matching tinhthanh/character-skill-build."""
    sp = species.lower()
    # Ground shadow
    d.ellipse([cx - h * 0.34, foot_y - h * 0.045, cx + h * 0.34, foot_y + h * 0.045], fill=(10, 16, 24, 95))

    wag = math.sin(t * 7.0) * h * 0.04

    if sp == "cat":
        fur = (158, 168, 178)
        fur_dark = (116, 126, 138)
        belly = (232, 236, 240)
        ear_in = (232, 168, 178)
        eye_iris = (124, 204, 118)
        # Curled tail on left
        tail_pts = [(cx - h * 0.14, foot_y - h * 0.14), (cx - h * 0.30, foot_y - h * 0.19 + wag * 0.5), (cx - h * 0.38, foot_y - h * 0.28 + wag)]
        _draw_capsule(d, tail_pts[0], tail_pts[1], h * 0.030, _rgba(fur), ow)
        _draw_capsule(d, tail_pts[1], tail_pts[2], h * 0.026, _rgba(fur), ow)
        # Seated pear body
        d.ellipse([cx - h * 0.16, foot_y - h * 0.36, cx + h * 0.14, foot_y - h * 0.03], fill=_rgba(fur), outline=OUTLINE, width=ow)
        d.ellipse([cx - h * 0.06, foot_y - h * 0.28, cx + h * 0.10, foot_y - h * 0.06], fill=_rgba(belly))
        # Cute front paws
        d.rounded_rectangle([cx - h * 0.02, foot_y - h * 0.11, cx + h * 0.09, foot_y - h * 0.01], radius=int(h * 0.04), fill=_rgba(belly), outline=OUTLINE, width=ow)
        d.rounded_rectangle([cx + h * 0.07, foot_y - h * 0.11, cx + h * 0.17, foot_y - h * 0.01], radius=int(h * 0.04), fill=_rgba(belly), outline=OUTLINE, width=ow)
        # Head
        hx, hy, hr = cx + h * 0.06, foot_y - h * 0.44, h * 0.14
        # Pointed ears
        for sign in (-1, 1):
            e_pts = [(hx + sign * hr * 0.88, hy - hr * 0.25), (hx + sign * hr * 0.65, hy - hr * 1.38), (hx + sign * hr * 0.12, hy - hr * 0.78)]
            d.polygon(e_pts, fill=_rgba(fur), outline=OUTLINE, width=ow)
            ei_pts = [(hx + sign * hr * 0.72, hy - hr * 0.40), (hx + sign * hr * 0.60, hy - hr * 1.10), (hx + sign * hr * 0.25, hy - hr * 0.72)]
            d.polygon(ei_pts, fill=_rgba(ear_in))
        d.ellipse([hx - hr * 1.08, hy - hr * 0.92, hx + hr * 1.08, hy + hr * 0.92], fill=_rgba(fur), outline=OUTLINE, width=ow)
        # Tabby forehead stripes
        for sx in (-0.25, 0.0, 0.25):
            d.line([(hx + sx * hr, hy - hr * 0.85), (hx + sx * hr, hy - hr * 0.56)], fill=_rgba(fur_dark), width=max(2, ow))
        # Glossy green cat eyes
        for sign in (-1, 1):
            ex, ey, er = hx + sign * hr * 0.44, hy - hr * 0.05, hr * 0.24
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=_rgba(eye_iris), outline=OUTLINE, width=max(1, ow - 1))
            d.ellipse([ex - er * 0.45, ey - er * 0.75, ex + er * 0.45, ey + er * 0.75], fill=(24, 28, 36, 255))
            d.ellipse([ex - er * 0.48, ey - er * 0.52, ex - er * 0.05, ey - er * 0.10], fill=(255, 255, 255, 255))
        # Pink triangle nose + smile + whiskers
        d.polygon([(hx - hr * 0.11, hy + hr * 0.22), (hx + hr * 0.11, hy + hr * 0.22), (hx, hy + hr * 0.34)], fill=(238, 146, 162, 255))
        d.arc([hx - hr * 0.22, hy + hr * 0.28, hx, hy + hr * 0.50], 0, 180, fill=OUTLINE, width=max(2, ow - 1))
        d.arc([hx, hy + hr * 0.28, hx + hr * 0.22, hy + hr * 0.50], 0, 180, fill=OUTLINE, width=max(2, ow - 1))
        for sign in (-1, 1):
            for wy in (0.18, 0.32):
                d.line([(hx + sign * hr * 0.75, hy + hr * wy), (hx + sign * hr * 1.28, hy + hr * (wy + 0.04))], fill=OUTLINE, width=max(1, ow - 1))
        return

    # Dog or Shiba
    is_shiba = (sp == "shiba")
    fur = (224, 132, 56) if is_shiba else (196, 134, 72)
    fur_ear = (210, 114, 42) if is_shiba else (142, 86, 44)
    cream = (248, 236, 214)

    # Wagging tail on left
    if is_shiba:
        d.ellipse([cx - h * 0.34, foot_y - h * 0.36 + wag * 0.4, cx - h * 0.18, foot_y - h * 0.18 + wag * 0.4], fill=_rgba(fur), outline=OUTLINE, width=ow)
        d.ellipse([cx - h * 0.31, foot_y - h * 0.32 + wag * 0.4, cx - h * 0.23, foot_y - h * 0.24 + wag * 0.4], fill=_rgba(cream))
    else:
        _draw_capsule(d, (cx - h * 0.22, foot_y - h * 0.22), (cx - h * 0.34, foot_y - h * 0.30 + wag), h * 0.032, _rgba(fur_ear), ow)

    # Back legs
    _draw_capsule(d, (cx - h * 0.18, foot_y - h * 0.18), (cx - h * 0.20, foot_y - h * 0.04), h * 0.048, _rgba(fur), ow)
    d.ellipse([cx - h * 0.26, foot_y - h * 0.075, cx - h * 0.13, foot_y + h * 0.005], fill=_rgba(cream), outline=OUTLINE, width=ow)

    # Horizontal cute torso
    d.rounded_rectangle([cx - h * 0.26, foot_y - h * 0.30, cx + h * 0.14, foot_y - h * 0.10], radius=int(h * 0.095), fill=_rgba(fur), outline=OUTLINE, width=ow)
    # Cream belly & chest
    d.ellipse([cx - h * 0.14, foot_y - h * 0.22, cx + h * 0.12, foot_y - h * 0.10], fill=_rgba(cream))

    # Front legs
    _draw_capsule(d, (cx + h * 0.06, foot_y - h * 0.18), (cx + h * 0.08, foot_y - h * 0.04), h * 0.044, _rgba(fur), ow)
    d.ellipse([cx + h * 0.02, foot_y - h * 0.075, cx + h * 0.16, foot_y + h * 0.005], fill=_rgba(cream), outline=OUTLINE, width=ow)

    # Head on right
    hx, hy, hr = cx + h * 0.14, foot_y - h * 0.36, h * 0.14
    if is_shiba:
        for sign in (-1, 1):
            e_pts = [(hx + sign * hr * 0.88, hy - hr * 0.30), (hx + sign * hr * 0.62, hy - hr * 1.38), (hx + sign * hr * 0.10, hy - hr * 0.80)]
            d.polygon(e_pts, fill=_rgba(fur), outline=OUTLINE, width=ow)
            ei_pts = [(hx + sign * hr * 0.72, hy - hr * 0.44), (hx + sign * hr * 0.58, hy - hr * 1.12), (hx + sign * hr * 0.24, hy - hr * 0.74)]
            d.polygon(ei_pts, fill=_rgba(cream))
        d.ellipse([hx - hr * 1.08, hy - hr * 0.90, hx + hr * 1.08, hy + hr * 0.92], fill=_rgba(fur), outline=OUTLINE, width=ow)
        d.ellipse([hx - hr * 0.90, hy - hr * 0.05, hx + hr * 0.90, hy + hr * 0.90], fill=_rgba(cream))
    else:
        # Floppy puppy ears
        for sign in (-1, 1):
            d.rounded_rectangle(
                [hx + sign * hr * 0.70 - hr * 0.36, hy - hr * 0.55, hx + sign * hr * 0.70 + hr * 0.36, hy + hr * 0.58],
                radius=int(hr * 0.32), fill=_rgba(fur_ear), outline=OUTLINE, width=ow,
            )
        d.ellipse([hx - hr * 1.02, hy - hr * 0.92, hx + hr * 1.02, hy + hr * 0.90], fill=_rgba(fur), outline=OUTLINE, width=ow)
        d.ellipse([hx - hr * 0.58, hy + hr * 0.02, hx + hr * 0.58, hy + hr * 0.84], fill=_rgba(cream))

    # Glossy dark dog eyes + dual catchlights
    for sign in (-1, 1):
        ex, ey, er = hx + sign * hr * 0.42, hy - hr * 0.10, hr * 0.17
        d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(28, 32, 42, 255))
        d.ellipse([ex - er * 0.50, ey - er * 0.52, ex - er * 0.02, ey - er * 0.05], fill=(255, 255, 255, 255))
    # Cute dark nose & happy mouth
    d.ellipse([hx - hr * 0.16, hy + hr * 0.12, hx + hr * 0.16, hy + hr * 0.34], fill=(35, 40, 50, 255))
    d.arc([hx - hr * 0.24, hy + hr * 0.26, hx, hy + hr * 0.54], 0, 180, fill=OUTLINE, width=max(2, ow - 1))
    d.arc([hx, hy + hr * 0.26, hx + hr * 0.24, hy + hr * 0.54], 0, 180, fill=OUTLINE, width=max(2, ow - 1))


def _draw_hair_back(
    d: ImageDraw.ImageDraw,
    hx: float, hy: float, hr: float,
    hairstyle: str, hair_rgb: Tuple[int, int, int], accent_rgb: Tuple[int, int, int], ow: int,
) -> None:
    hair_dark = _mix(hair_rgb, (16, 18, 24), 0.22)
    if hairstyle == "long_wave":
        d.rounded_rectangle([hx - hr * 1.18, hy - hr * 0.45, hx + hr * 1.18, hy + hr * 1.48], radius=int(hr * 0.45), fill=_rgba(hair_dark), outline=OUTLINE, width=ow)
    elif hairstyle == "bob":
        d.rounded_rectangle([hx - hr * 1.16, hy - hr * 0.45, hx + hr * 1.16, hy + hr * 1.05], radius=int(hr * 0.42), fill=_rgba(hair_dark), outline=OUTLINE, width=ow)
    elif hairstyle == "ponytail":
        # Flowing side ponytail on viewer's left + colored hair-tie
        pts = [
            (hx - hr * 0.85, hy - hr * 0.45),
            (hx - hr * 1.55, hy - hr * 0.05),
            (hx - hr * 1.48, hy + hr * 0.88),
            (hx - hr * 1.05, hy + hr * 0.72),
            (hx - hr * 0.88, hy + hr * 0.10),
        ]
        d.polygon(pts, fill=_rgba(hair_dark), outline=OUTLINE, width=ow)
        d.ellipse([hx - hr * 1.54, hy + hr * 0.48, hx - hr * 1.02, hy + hr * 0.96], fill=_rgba(hair_dark), outline=OUTLINE, width=ow)
        d.ellipse([hx - hr * 1.06, hy - hr * 0.56, hx - hr * 0.78, hy - hr * 0.26], fill=_rgba(accent_rgb), outline=OUTLINE, width=max(1, ow - 1))
    elif hairstyle == "pigtails":
        for sign in (-1, 1):
            px = hx + sign * hr * 1.24
            d.ellipse([px - hr * 0.34, hy - hr * 0.32, px + hr * 0.34, hy + hr * 0.56], fill=_rgba(hair_dark), outline=OUTLINE, width=ow)
            d.ellipse([hx + sign * hr * 0.96 - hr * 0.14, hy - hr * 0.30, hx + sign * hr * 0.96 + hr * 0.14, hy - hr * 0.02], fill=_rgba(accent_rgb), outline=OUTLINE, width=max(1, ow - 1))
    elif hairstyle == "bun":
        d.ellipse([hx - hr * 0.46, hy - hr * 1.66, hx + hr * 0.46, hy - hr * 0.86], fill=_rgba(hair_rgb), outline=OUTLINE, width=ow)
        d.arc([hx - hr * 0.30, hy - hr * 1.52, hx + hr * 0.26, hy - hr * 1.06], 200, 330, fill=_rgba(_mix(hair_rgb, (255, 255, 255), 0.28)), width=max(2, ow))


def _draw_hair_front(
    d: ImageDraw.ImageDraw,
    hx: float, hy: float, hr: float,
    hairstyle: str, hair_rgb: Tuple[int, int, int], surgical_cap: bool, ow: int,
) -> None:
    if surgical_cap:
        cap_col = (44, 174, 152)
        d.chord([hx - hr * 1.08, hy - hr * 1.22, hx + hr * 1.08, hy + hr * 0.32], 180, 360, fill=_rgba(cap_col), outline=OUTLINE, width=ow)
        d.rounded_rectangle([hx - hr * 1.10, hy - hr * 0.52, hx + hr * 1.10, hy - hr * 0.32], radius=int(hr * 0.09), fill=_rgba(_mix(cap_col, (255, 255, 255), 0.18)), outline=OUTLINE, width=ow)
        return

    if hairstyle == "bald":
        # Cute side tufts (grandpa look)
        for sign in (-1, 1):
            d.ellipse([hx + sign * hr * 0.88 - hr * 0.22, hy - hr * 0.42, hx + sign * hr * 0.88 + hr * 0.22, hy + hr * 0.08], fill=_rgba(hair_rgb), outline=OUTLINE, width=ow)
        return

    sheen = _mix(hair_rgb, (255, 255, 255), 0.26)
    if hairstyle == "spiky":
        # Energetic spiky crown (boy look)
        pts = [
            (hx - hr * 1.05, hy - hr * 0.18),
            (hx - hr * 1.08, hy - hr * 0.86),
            (hx - hr * 0.68, hy - hr * 1.25),
            (hx - hr * 0.36, hy - hr * 0.96),
            (hx, hy - hr * 1.38),
            (hx + hr * 0.34, hy - hr * 0.96),
            (hx + hr * 0.72, hy - hr * 1.26),
            (hx + hr * 1.08, hy - hr * 0.82),
            (hx + hr * 1.05, hy - hr * 0.18),
            (hx + hr * 0.65, hy - hr * 0.48),
            (hx, hy - hr * 0.38),
            (hx - hr * 0.65, hy - hr * 0.48),
        ]
        d.polygon(pts, fill=_rgba(hair_rgb), outline=OUTLINE, width=ow)
        return

    if hairstyle == "curly":
        # Fluffy rounded curls along top
        for ang_deg in range(195, 355, 26):
            rad = math.radians(ang_deg)
            bx = hx + math.cos(rad) * hr * 0.88
            by = hy + math.sin(rad) * hr * 0.84 - hr * 0.12
            r = hr * 0.34
            d.ellipse([bx - r, by - r, bx + r, by + r], fill=_rgba(hair_rgb), outline=OUTLINE, width=ow)
        d.chord([hx - hr * 0.96, hy - hr * 1.08, hx + hr * 0.96, hy + hr * 0.10], 195, 345, fill=_rgba(hair_rgb))
        return

    # Clean arched cap + parted bangs (bun, ponytail, pigtails, bob, long_wave, side_part, short_crop, swept)
    d.chord([hx - hr * 1.08, hy - hr * 1.14, hx + hr * 1.08, hy + hr * 0.28], 184, 356, fill=_rgba(hair_rgb), outline=OUTLINE, width=ow)
    # Soft parted swoop bangs
    if hairstyle in ("ponytail", "pigtails", "bun", "bob", "long_wave", "swept"):
        bang_l = [(hx - hr * 1.04, hy - hr * 0.25), (hx - hr * 0.30, hy - hr * 0.56), (hx - hr * 0.12, hy - hr * 0.28), (hx - hr * 0.86, hy - hr * 0.05)]
        bang_r = [(hx - hr * 0.18, hy - hr * 0.54), (hx + hr * 1.04, hy - hr * 0.26), (hx + hr * 0.88, hy - hr * 0.04), (hx + hr * 0.10, hy - hr * 0.30)]
        d.polygon(bang_l, fill=_rgba(hair_rgb))
        d.polygon(bang_r, fill=_rgba(hair_rgb))
        d.line([(hx - hr * 0.88, hy - hr * 0.08), (hx - hr * 0.14, hy - hr * 0.32), (hx + hr * 0.88, hy - hr * 0.08)], fill=OUTLINE, width=max(1, ow - 1))
    # Subtle hair highlight arc
    d.arc([hx - hr * 0.62, hy - hr * 0.96, hx + hr * 0.55, hy - hr * 0.42], 205, 315, fill=_rgba(sheen), width=max(2, ow))


def _draw_held_prop(d: ImageDraw.ImageDraw, hx: float, hy: float, h: float, item: str, ow: int) -> None:
    """Draw a crisp held item cleanly in the character's hand."""
    if item == "cup":
        # Takeaway coffee cup with sleeve & lid (barista look!)
        cw, ch = h * 0.075, h * 0.105
        d.polygon([(hx - cw * 0.52, hy - ch * 0.42), (hx + cw * 0.52, hy - ch * 0.42), (hx + cw * 0.38, hy + ch * 0.52), (hx - cw * 0.38, hy + ch * 0.52)], fill=(246, 242, 232, 255), outline=OUTLINE, width=ow)
        d.rectangle([hx - cw * 0.46, hy - ch * 0.08, hx + cw * 0.46, hy + ch * 0.24], fill=(176, 124, 78, 255), outline=OUTLINE, width=max(1, ow - 1))
        d.rounded_rectangle([hx - cw * 0.58, hy - ch * 0.56, hx + cw * 0.58, hy - ch * 0.36], radius=max(2, int(cw * 0.12)), fill=(255, 255, 255, 255), outline=OUTLINE, width=ow)
    elif item == "clipboard":
        cw, ch = h * 0.10, h * 0.13
        d.rounded_rectangle([hx - cw * 0.5, hy - ch * 0.5, hx + cw * 0.5, hy + ch * 0.5], radius=max(3, int(cw * 0.1)), fill=(166, 122, 82, 255), outline=OUTLINE, width=ow)
        d.rectangle([hx - cw * 0.38, hy - ch * 0.34, hx + cw * 0.38, hy + ch * 0.38], fill=(248, 250, 252, 255), outline=OUTLINE, width=max(1, ow - 1))
        d.rounded_rectangle([hx - cw * 0.20, hy - ch * 0.56, hx + cw * 0.20, hy - ch * 0.36], radius=2, fill=(140, 148, 160, 255), outline=OUTLINE, width=max(1, ow - 1))
        for ly in (-0.16, 0.02, 0.20):
            d.line([(hx - cw * 0.26, hy + ch * ly), (hx + cw * 0.26, hy + ch * ly)], fill=(156, 166, 180, 255), width=max(1, ow - 1))
    elif item == "phone":
        pw, ph = h * 0.056, h * 0.095
        d.rounded_rectangle([hx - pw * 0.5, hy - ph * 0.5, hx + pw * 0.5, hy + ph * 0.5], radius=max(3, int(pw * 0.18)), fill=(28, 34, 46, 255), outline=OUTLINE, width=ow)
        d.rectangle([hx - pw * 0.36, hy - ph * 0.36, hx + pw * 0.36, hy + ph * 0.34], fill=(96, 198, 255, 255))
    elif item == "book":
        bw, bh = h * 0.095, h * 0.115
        d.rounded_rectangle([hx - bw * 0.5, hy - bh * 0.5, hx + bw * 0.5, hy + bh * 0.5], radius=3, fill=(56, 118, 178, 255), outline=OUTLINE, width=ow)
        d.line([(hx - bw * 0.30, hy - bh * 0.45), (hx - bw * 0.30, hy + bh * 0.45)], fill=(242, 200, 121, 255), width=max(2, ow))
    elif item == "briefcase":
        bw, bh = h * 0.13, h * 0.095
        d.rounded_rectangle([hx - bw * 0.5, hy - bh * 0.2, hx + bw * 0.5, hy + bh * 0.8], radius=4, fill=(92, 62, 42, 255), outline=OUTLINE, width=ow)
        d.arc([hx - bw * 0.22, hy - bh * 0.44, hx + bw * 0.22, hy - bh * 0.04], 180, 360, fill=OUTLINE, width=max(2, ow))
    elif item == "mic":
        _draw_capsule(d, (hx, hy + h * 0.04), (hx, hy - h * 0.05), h * 0.015, (52, 58, 70, 255), max(1, ow - 1))
        d.ellipse([hx - h * 0.028, hy - h * 0.095, hx + h * 0.028, hy - h * 0.038], fill=(168, 176, 188, 255), outline=OUTLINE, width=ow)


def draw_studio_character(
    img: Image.Image,
    char_dna: dict,
    anchor_xy: Tuple[float, float],
    scale_px: float,
    time_sec: float = 0.0,
    facing: str = "front",
    emotion: str = "calm",
    pose: str = "standing",
    mouth_open: float = 0.0,
    anchor_is_head: bool = False,
    gaze_xy: Tuple[float, float] = (0.0, 0.0),
    eye_widen: float = 0.0,
    brow_tension: float = 0.0,
    breath_rate_hz: float = 2.2,
) -> None:
    """Render a crisp 2x supersampled 2D studio illustrated character or pet onto img."""
    arch = str(char_dna.get("archetype", "human_adult")).lower()
    if arch == "narrator_only":
        return

    app = char_dna.get("appearance", {})
    body_preset = str(app.get("body_preset", "adult")).lower()
    is_child = (body_preset == "child") or (arch == "human_child")
    is_elder = (body_preset == "elder")
    is_stocky = (body_preset == "stocky")

    h_mult = 0.80 if is_child else (1.08 if body_preset == "tall" else (0.95 if is_elder else 1.0))
    h_target = max(48.0, float(scale_px) * h_mult)

    # Render onto a local 2x supersampled RGBA canvas for razor-sharp anti-aliased vector art
    ss = 2
    cw = int(h_target * 1.15 * ss)
    ch = int(h_target * 1.25 * ss)
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    h = h_target * ss
    cx = cw * 0.5
    foot_y = ch - h * 0.08
    ow = max(2, int(h * 0.011))

    # Pet rig shortcut (always grounded on the floor/surface, never floating at human head height!)
    if arch.startswith("pet_") or str(char_dna.get("species", "")).lower() in ("dog", "cat", "shiba"):
        sp = str(char_dna.get("species") or arch.replace("pet_", "")).lower()
        # Scale pet naturally relative to humans (~55% of human height in scene, full size in gallery)
        pet_scale = h * (0.48 if anchor_is_head else 0.72)
        _draw_pet(d, cx, foot_y, pet_scale, sp, time_sec, ow)
        down = canvas.resize((cw // ss, ch // ss), Image.Resampling.LANCZOS)
        ax, ay = anchor_xy
        # When camera uses anchor_is_head=True (MS/MCU/CU), human head is at ay (~36% H);
        # ground the pet's paws cleanly near the lower floor/table line (~86% H) instead of floating!
        ground_y = min(img.height * 0.87, max(ay + scale_px * 0.42, img.height * 0.84)) if anchor_is_head else ay
        px = int(ax - down.width * 0.5)
        py = int(ground_y - (foot_y / ss))
        img.alpha_composite(down, (px, py))
        return

    skin = _hex(app.get("skin_hex", "#F4D0B5"), (244, 208, 181))
    skin_shadow = _mix(skin, (192, 128, 102), 0.24)
    hair_rgb = _hex(app.get("hair_hex", "#2A2422"), (42, 36, 34))
    pri = _hex(app.get("outfit_primary_hex", "#3A7BD5"), (58, 123, 213))
    acc = _hex(app.get("outfit_accent_hex", "#F5B700"), (245, 183, 0))
    pants_rgb = _hex(app.get("pants_hex", "#364152"), _mix(pri, (34, 40, 52), 0.65))

    hairstyle = str(app.get("hairstyle", "short_crop")).lower()
    outfit = str(app.get("outfit", "tee")).lower()
    glasses = bool(app.get("glasses", False))
    beard = bool(app.get("beard", False))
    mustache = bool(app.get("mustache", False))
    surgical_cap = bool(app.get("surgical_cap", False))
    stethoscope = bool(app.get("stethoscope", False))
    held_l = str(app.get("held_item_l", "none")).lower()
    held_r = str(app.get("held_item_r", "none")).lower()
    gender = str(char_dna.get("voice", {}).get("gender", "male")).lower()

    # Subtle life motion
    breath = math.sin(time_sec * max(0.8, breath_rate_hz)) * h * (0.005 + 0.004 * min(1.0, max(0.0, (breath_rate_hz - 2.2) / 3.5)))
    is_walk = (pose == "walking")
    walk_s = math.sin(time_sec * 5.2) if is_walk else 0.0
    bob = -abs(walk_s) * h * 0.015 if is_walk else 0.0
    is_profile = facing.startswith("profile")
    dir_sign = -1.0 if facing.endswith("_left") else 1.0

    # Key stylized proportions (matching image_04649b.png!)
    hr = h * (0.175 if is_child else 0.155)
    torso_w = h * (0.115 if is_stocky else (0.095 if is_child else 0.098)) * (0.72 if is_profile else 1.0)
    torso_h = h * (0.24 if is_child else 0.27)
    leg_h = h * (0.24 if is_child else 0.29)

    hip_y = foot_y - leg_h + bob
    sh_y = hip_y - torso_h + breath
    hy = sh_y - hr * 0.96
    hx = cx + (h * 0.012 * dir_sign if is_elder else 0.0)

    # 1. Soft Ground Shadow
    d.ellipse([cx - h * 0.14, foot_y - h * 0.028, cx + h * 0.14, foot_y + h * 0.028], fill=(10, 16, 24, 95))

    # 2. Back Hair Layer (drawn behind head & torso)
    _draw_hair_back(d, hx, hy, hr, hairstyle, hair_rgb, acc, ow)

    # 3. Legs & Neat White-Soled Shoes
    hip_spread = torso_w * (0.22 if is_profile else 0.44)
    leg_r = h * 0.032
    use_skirt = outfit in ("dress", "blouse_skirt")
    leg_col = skin if use_skirt else pants_rgb
    for sign, phase in ((-1, 1.0), (1, -1.0)):
        lx0 = cx + sign * hip_spread
        lx1 = lx0 + walk_s * phase * h * 0.055
        ly1 = foot_y - h * 0.028
        _draw_capsule(d, (lx0, hip_y - h * 0.02), (lx1, ly1), leg_r, _rgba(leg_col), ow)
        # Cute sneaker/shoe with crisp white sole
        sw = h * 0.044
        sh_box = h * 0.030
        d.rounded_rectangle([lx1 - sw, ly1 - sh_box * 0.45, lx1 + sw, foot_y], radius=int(sh_box * 0.4), fill=(48, 56, 68, 255), outline=OUTLINE, width=ow)
        d.rectangle([lx1 - sw * 0.92, foot_y - h * 0.011, lx1 + sw * 0.92, foot_y - h * 0.002], fill=(242, 246, 250, 255))

    # 4. Tailored Torso / Outfit
    tx0, tx1 = cx - torso_w, cx + torso_w
    ty0, ty1 = sh_y, hip_y + h * 0.03
    if outfit == "dress":
        d.polygon([(tx0 + torso_w * 0.12, ty0), (tx1 - torso_w * 0.12, ty0), (tx1 + torso_w * 0.42, hip_y + leg_h * 0.42), (tx0 - torso_w * 0.42, hip_y + leg_h * 0.42)], fill=_rgba(pri), outline=OUTLINE, width=ow)
    else:
        d.rounded_rectangle([tx0, ty0, tx1, ty1], radius=int(torso_w * 0.36), fill=_rgba(pri), outline=OUTLINE, width=ow)

    # Outfit-specific studio details!
    if outfit == "blouse_skirt":
        # Skirt over lower hip
        d.polygon([(tx0 + torso_w * 0.04, hip_y - h * 0.02), (tx1 - torso_w * 0.04, hip_y - h * 0.02), (tx1 + torso_w * 0.16, hip_y + leg_h * 0.44), (tx0 - torso_w * 0.16, hip_y + leg_h * 0.44)], fill=_rgba(pants_rgb), outline=OUTLINE, width=ow)
        d.line([(cx, ty0 + h * 0.03), (cx, hip_y - h * 0.02)], fill=OUTLINE, width=max(1, ow - 1))
    elif outfit == "scrubs":
        # V-neck cutout + chest pocket
        d.polygon([(cx - torso_w * 0.34, ty0), (cx + torso_w * 0.34, ty0), (cx, ty0 + torso_h * 0.24)], fill=_rgba(skin), outline=OUTLINE, width=max(1, ow - 1))
        d.rounded_rectangle([cx + torso_w * 0.18, ty0 + torso_h * 0.28, cx + torso_w * 0.68, ty0 + torso_h * 0.50], radius=3, fill=_rgba(_mix(pri, (255, 255, 255), 0.12)), outline=OUTLINE, width=max(1, ow - 1))
    elif outfit == "coat":
        # White lab coat with inner shirt V + lapels + buttons
        d.rounded_rectangle([tx0, ty0, tx1, hip_y + leg_h * 0.22], radius=int(torso_w * 0.28), fill=(246, 249, 252, 255), outline=OUTLINE, width=ow)
        d.polygon([(cx - torso_w * 0.38, ty0), (cx + torso_w * 0.38, ty0), (cx, ty0 + torso_h * 0.42)], fill=_rgba(pri), outline=OUTLINE, width=max(1, ow - 1))
        d.line([(cx, ty0 + torso_h * 0.42), (cx, hip_y + leg_h * 0.20)], fill=OUTLINE, width=max(1, ow - 1))
        for by in (0.55, 0.72):
            d.ellipse([cx + torso_w * 0.12, ty0 + torso_h * by - 3, cx + torso_w * 0.12 + 6, ty0 + torso_h * by + 3], fill=OUTLINE)
    elif outfit == "suit":
        # White V-shirt + colored tie + blazer lapels
        d.polygon([(cx - torso_w * 0.36, ty0), (cx + torso_w * 0.36, ty0), (cx, ty0 + torso_h * 0.45)], fill=(248, 250, 252, 255), outline=OUTLINE, width=max(1, ow - 1))
        d.polygon([(cx - torso_w * 0.10, ty0 + torso_h * 0.06), (cx + torso_w * 0.10, ty0 + torso_h * 0.06), (cx + torso_w * 0.13, ty0 + torso_h * 0.38), (cx, ty0 + torso_h * 0.46), (cx - torso_w * 0.13, ty0 + torso_h * 0.38)], fill=_rgba(acc), outline=OUTLINE, width=max(1, ow - 1))
        d.line([(cx, ty0 + torso_h * 0.46), (cx, ty1)], fill=OUTLINE, width=max(1, ow - 1))
    elif outfit == "apron":
        # Barista apron over shirt
        ap_col = acc if acc != (245, 183, 0) else (62, 118, 78)
        d.rectangle([cx - torso_w * 0.62, ty0 + torso_h * 0.22, cx + torso_w * 0.62, hip_y + leg_h * 0.22], fill=_rgba(ap_col), outline=OUTLINE, width=ow)
        d.line([(cx - torso_w * 0.42, ty0), (cx - torso_w * 0.42, ty0 + torso_h * 0.22)], fill=_rgba(ap_col), width=max(3, ow * 2))
        d.line([(cx + torso_w * 0.42, ty0), (cx + torso_w * 0.42, ty0 + torso_h * 0.22)], fill=_rgba(ap_col), width=max(3, ow * 2))
        d.rounded_rectangle([cx - torso_w * 0.38, ty0 + torso_h * 0.56, cx + torso_w * 0.38, ty0 + torso_h * 0.84], radius=3, fill=_rgba(_mix(ap_col, (0, 0, 0), 0.14)), outline=OUTLINE, width=max(1, ow - 1))
    elif outfit == "hoodie":
        # Hood collar + white drawstrings + front kangaroo pocket
        d.rounded_rectangle([cx - torso_w * 0.48, ty0 - h * 0.01, cx + torso_w * 0.48, ty0 + torso_h * 0.18], radius=int(torso_w * 0.2), fill=_rgba(_mix(pri, (255, 255, 255), 0.12)), outline=OUTLINE, width=max(1, ow - 1))
        for sign in (-1, 1):
            d.line([(cx + sign * torso_w * 0.18, ty0 + torso_h * 0.14), (cx + sign * torso_w * 0.18, ty0 + torso_h * 0.44)], fill=(246, 248, 252, 255), width=max(2, ow))
        d.rounded_rectangle([cx - torso_w * 0.56, ty0 + torso_h * 0.62, cx + torso_w * 0.56, ty0 + torso_h * 0.90], radius=int(torso_w * 0.18), fill=_rgba(_mix(pri, (0, 0, 0), 0.12)), outline=OUTLINE, width=max(1, ow - 1))
    elif outfit == "cardigan":
        # Collared inner shirt + buttoned knit cardigan
        d.rectangle([cx - torso_w * 0.24, ty0, cx + torso_w * 0.24, ty1], fill=(244, 246, 250, 255), outline=OUTLINE, width=max(1, ow - 1))
        for by in (0.28, 0.50, 0.72):
            d.ellipse([cx - 3, ty0 + torso_h * by - 3, cx + 3, ty0 + torso_h * by + 3], fill=OUTLINE)
    elif outfit == "shirt":
        # Crisp collar V + center placket
        d.polygon([(cx - torso_w * 0.34, ty0), (cx, ty0 + torso_h * 0.18), (cx - torso_w * 0.14, ty0 + torso_h * 0.22)], fill=(255, 255, 255, 255), outline=OUTLINE, width=max(1, ow - 1))
        d.polygon([(cx + torso_w * 0.34, ty0), (cx, ty0 + torso_h * 0.18), (cx + torso_w * 0.14, ty0 + torso_h * 0.22)], fill=(255, 255, 255, 255), outline=OUTLINE, width=max(1, ow - 1))
        d.line([(cx, ty0 + torso_h * 0.18), (cx, ty1)], fill=OUTLINE, width=max(1, ow - 1))

    # Optional Stethoscope around neck (vet / doctor / nurse)
    if stethoscope:
        d.arc([cx - torso_w * 0.52, ty0 - torso_h * 0.08, cx + torso_w * 0.52, ty0 + torso_h * 0.44], 0, 180, fill=(58, 66, 78, 255), width=max(3, ow + 1))
        d.ellipse([cx + torso_w * 0.28, ty0 + torso_h * 0.36, cx + torso_w * 0.52, ty0 + torso_h * 0.52], fill=(204, 212, 224, 255), outline=OUTLINE, width=max(1, ow - 1))

    # 5. Articulated Arms + Smart Free-Hand Gesture Switching + Held Props
    arm_r = h * 0.025
    sleeve_col = (246, 249, 252) if outfit == "coat" else (skin if outfit == "dress" else pri)
    short_sleeve = outfit in ("tee", "scrubs", "dress", "apron")

    # Determine left/right hand targets (respecting held_item free-hand auto-switch!)
    sh_l = (tx0 - arm_r * 0.2, sh_y + h * 0.032)
    sh_r = (tx1 + arm_r * 0.2, sh_y + h * 0.032)

    hand_l = (sh_l[0] - h * 0.025 - walk_s * h * 0.04, hip_y + h * 0.04)
    hand_r = (sh_r[0] + h * 0.025 + walk_s * h * 0.04, hip_y + h * 0.04)

    if pose in ("wave", "point_up", "open_palm"):
        # Use free hand if right hand holds an item!
        use_left = (held_r != "none" and held_l == "none")
        if use_left:
            hand_l = (sh_l[0] - h * 0.09, sh_y - h * 0.09 + math.sin(time_sec * 6.0) * h * 0.02)
        else:
            hand_r = (sh_r[0] + h * 0.09, sh_y - h * 0.09 + math.sin(time_sec * 6.0) * h * 0.02)
    elif pose in ("celebrate", "cheer", "rising"):
        hand_l = (sh_l[0] - h * 0.075, sh_y - h * 0.11)
        hand_r = (sh_r[0] + h * 0.075, sh_y - h * 0.11)

    if held_r != "none":
        hand_r = (cx + torso_w * 0.52, ty0 + torso_h * 0.72)
    if held_l != "none":
        hand_l = (cx - torso_w * 0.52, ty0 + torso_h * 0.72)

    for sh_pt, hd_pt, item in ((sh_l, hand_l, held_l), (sh_r, hand_r, held_r)):
        mid = ((sh_pt[0] + hd_pt[0]) * 0.5, (sh_pt[1] + hd_pt[1]) * 0.5)
        if short_sleeve:
            _draw_capsule(d, sh_pt, mid, arm_r * 1.05, _rgba(sleeve_col), ow)
            _draw_capsule(d, mid, hd_pt, arm_r * 0.88, _rgba(skin), ow)
        else:
            _draw_capsule(d, sh_pt, hd_pt, arm_r, _rgba(sleeve_col), ow)
        d.ellipse([hd_pt[0] - arm_r * 1.05, hd_pt[1] - arm_r * 1.05, hd_pt[0] + arm_r * 1.05, hd_pt[1] + arm_r * 1.05], fill=_rgba(skin), outline=OUTLINE, width=ow)
        if item != "none":
            _draw_held_prop(d, hd_pt[0], hd_pt[1], h, item, ow)

    # 6. Neck + Expressive Rounded Head + Cute Ears
    neck_w = hr * 0.28
    d.rounded_rectangle([cx - neck_w, sh_y - hr * 0.25, cx + neck_w, sh_y + h * 0.02], radius=int(neck_w * 0.5), fill=_rgba(skin_shadow), outline=OUTLINE, width=ow)

    # Cute side ears
    for sign in (-1, 1):
        if is_profile and sign != -dir_sign:
            continue
        ex = hx + sign * hr * (0.18 if is_profile else 0.98)
        d.ellipse([ex - hr * 0.18, hy - hr * 0.14, ex + hr * 0.18, hy + hr * 0.22], fill=_rgba(skin), outline=OUTLINE, width=ow)

    # Head oval
    head_rx = hr * (0.90 if is_profile else 1.02)
    head_ry = hr * 0.96
    d.ellipse([hx - head_rx, hy - head_ry, hx + head_rx, hy + head_ry], fill=_rgba(skin), outline=OUTLINE, width=ow)

    # Soft rosy cheek blushes (signature warmth of tinhthanh/character-skill-build!)
    blush_col = _rgba(_mix(skin, (244, 134, 146), 0.34), 255)
    face_shift = (hr * 0.34 * dir_sign) if is_profile else 0.0
    if not is_profile:
        for sign in (-1, 1):
            bx = hx + sign * hr * 0.56
            by = hy + hr * 0.26
            d.ellipse([bx - hr * 0.19, by - hr * 0.10, bx + hr * 0.19, by + hr * 0.10], fill=blush_col)
    else:
        bx = hx + face_shift * 0.85
        d.ellipse([bx - hr * 0.16, hy + hr * 0.20, bx + hr * 0.16, hy + hr * 0.36], fill=blush_col)

    # 7. Big Glossy Eyes + Dual Specular Catchlights + Expressive Brows
    blink = (int(time_sec * 3.0) % 14 == 0) and (time_sec % 0.33 < 0.08)
    eye_positions = [(hx + face_shift * 1.1, hy + hr * 0.02)] if is_profile else [(hx - hr * 0.38, hy + hr * 0.02), (hx + hr * 0.38, hy + hr * 0.02)]
    er = hr * 0.155
    for idx_e, (ex, ey) in enumerate(eye_positions):
        if blink or emotion == "laughing":
            d.arc([ex - er, ey - er * 0.6, ex + er, ey + er * 0.8], 190, 350, fill=OUTLINE, width=max(2, ow + 1))
        else:
            # White sclera halo (widens smoothly with eye_widen!) + gaze-tracking pupil + 2 catchlights
            w_scl = 1.15 + 0.30 * max(0.0, min(1.0, eye_widen))
            p_rad = 0.92 - 0.16 * max(0.0, min(1.0, eye_widen))
            gx = max(-1.0, min(1.0, gaze_xy[0])) * er * 0.36
            gy = max(-1.0, min(1.0, gaze_xy[1])) * er * 0.24
            d.ellipse([ex - er * w_scl, ey - er * (w_scl * 0.95), ex + er * w_scl, ey + er * (w_scl * 0.95)], fill=(255, 255, 255, 245))
            d.ellipse([ex + gx - er * p_rad, ey + gy - er * p_rad, ex + gx + er * p_rad, ey + gy + er * p_rad], fill=(32, 36, 48, 255))
            d.ellipse([ex + gx - er * 0.48, ey + gy - er * 0.52, ex + gx - er * 0.06, ey + gy - er * 0.10], fill=(255, 255, 255, 255))
            d.ellipse([ex + gx + er * 0.14, ey + gy + er * 0.14, ex + gx + er * 0.38, ey + gy + er * 0.38], fill=(255, 255, 255, 220))
            if gender == "female":
                # Subtle outer lash flick
                sgn = -1 if idx_e == 0 else 1
                d.line([(ex + sgn * er * 0.85, ey - er * 0.55), (ex + sgn * er * 1.25, ey - er * 0.82)], fill=OUTLINE, width=max(2, ow))

        # Eyebrows driven by 9 moods
        brow_y = ey - er * (1.55 + 0.25 * max(0.0, min(1.0, eye_widen)))
        tilt = 0.0
        if emotion in ("angry", "determined", "determination"):
            tilt = (hr * 0.08) * (1 if idx_e == 0 else -1)
        elif emotion in ("sad", "sorrow", "worried"):
            tilt = -(hr * 0.08) * (1 if idx_e == 0 else -1)
        bt_shift = (hr * 0.08 * max(0.0, min(1.0, brow_tension))) * (-1 if idx_e == 0 else 1)
        d.line([(ex - er * 0.95, brow_y - tilt - bt_shift), (ex + er * 0.95, brow_y + tilt + bt_shift)], fill=_rgba(_mix(hair_rgb, (25, 25, 30), 0.3)), width=max(2, ow))

    # Optional Glasses (crisp dark round frames with soft lens sheen)
    if glasses:
        gr = er * 1.55
        for ex, ey in eye_positions:
            d.ellipse([ex - gr, ey - gr * 0.92, ex + gr, ey + gr * 0.92], fill=None, outline=(44, 52, 66, 255), width=max(2, ow))
        if not is_profile:
            d.line([(hx - hr * 0.38 + gr, hy + hr * 0.02), (hx + hr * 0.38 - gr, hy + hr * 0.02)], fill=(44, 52, 66, 255), width=max(2, ow))

    # Subtle cute nose
    nx = hx + face_shift * 1.45
    d.arc([nx - hr * 0.07, hy + hr * 0.14, nx + hr * 0.07, hy + hr * 0.28], 10, 170, fill=_rgba(skin_shadow), width=max(2, ow - 1))

    # Optional Mustache / Beard
    if mustache or beard:
        m_col = _rgba(hair_rgb)
        if beard:
            d.chord([hx - hr * 0.65, hy + hr * 0.22, hx + hr * 0.65, hy + hr * 0.98], 0, 180, fill=m_col, outline=OUTLINE, width=max(1, ow - 1))
        if mustache:
            d.ellipse([hx - hr * 0.34, hy + hr * 0.30, hx + hr * 0.04, hy + hr * 0.48], fill=m_col, outline=OUTLINE, width=max(1, ow - 1))
            d.ellipse([hx - hr * 0.04, hy + hr * 0.30, hx + hr * 0.34, hy + hr * 0.48], fill=m_col, outline=OUTLINE, width=max(1, ow - 1))

    # Expressive Mouth + Lip-Sync
    mx, my = hx + face_shift * 1.25, hy + hr * 0.46
    mw = hr * 0.24
    if mouth_open > 0.15:
        mh = hr * (0.08 + 0.14 * min(1.0, mouth_open))
        d.ellipse([mx - mw * 0.8, my - mh * 0.5, mx + mw * 0.8, my + mh], fill=(168, 56, 66, 255), outline=OUTLINE, width=max(2, ow - 1))
        d.chord([mx - mw * 0.6, my - mh * 0.4, mx + mw * 0.6, my + mh * 0.2], 180, 360, fill=(255, 255, 255, 255))
    elif emotion in ("sad", "sorrow", "worried", "angry"):
        d.arc([mx - mw, my, mx + mw, my + hr * 0.22], 195, 345, fill=OUTLINE, width=max(2, ow))
    elif emotion in ("surprised", "shock"):
        d.ellipse([mx - mw * 0.45, my - mw * 0.45, mx + mw * 0.45, my + mw * 0.45], fill=(168, 56, 66, 255), outline=OUTLINE, width=max(2, ow - 1))
    else:
        # Warm friendly smile
        d.arc([mx - mw, my - hr * 0.10, mx + mw, my + hr * 0.18], 12, 168, fill=OUTLINE, width=max(2, ow))

    # 8. Front Hair Layer / Surgical Cap (drawn cleanly on top of forehead)
    _draw_hair_front(d, hx, hy, hr, hairstyle, hair_rgb, surgical_cap, ow)

    # Composite 2x supersampled canvas cleanly onto destination image
    down = canvas.resize((cw // ss, ch // ss), Image.Resampling.LANCZOS)
    ax, ay = anchor_xy
    if anchor_is_head:
        px = int(ax - down.width * 0.5)
        py = int(ay - (hy / ss))
    else:
        px = int(ax - down.width * 0.5)
        py = int(ay - (foot_y / ss))
    img.alpha_composite(down, (px, py))


# 16 Built-In Ready-to-Use Studio Cast Presets (matching tinhthanh/character-skill-build gallery!)
STUDIO_CAST_PRESETS: Dict[str, dict] = {
    "default":      {"name": "default",      "gender": "male",   "body_preset": "adult", "hairstyle": "short_crop", "outfit": "tee",          "skin_hex": "#F4D0B5", "hair_hex": "#2B2422", "outfit_primary_hex": "#4D96E8", "outfit_accent_hex": "#F5B700", "pants_hex": "#3A4454"},
    "vet":          {"name": "vet",          "gender": "female", "body_preset": "adult", "hairstyle": "bun",        "outfit": "scrubs",       "skin_hex": "#F6D6BF", "hair_hex": "#1F222A", "outfit_primary_hex": "#5C636E", "outfit_accent_hex": "#A882DC", "pants_hex": "#4A505A", "stethoscope": True},
    "surgeon":      {"name": "surgeon",      "gender": "male",   "body_preset": "adult", "hairstyle": "short_crop", "outfit": "scrubs",       "skin_hex": "#F0C8A8", "hair_hex": "#26201E", "outfit_primary_hex": "#2BA894", "outfit_accent_hex": "#58D6B8", "pants_hex": "#249482", "surgical_cap": True},
    "nurse":        {"name": "nurse",        "gender": "female", "body_preset": "adult", "hairstyle": "ponytail",   "outfit": "scrubs",       "skin_hex": "#F6D4BC", "hair_hex": "#583A28", "outfit_primary_hex": "#E88AA4", "outfit_accent_hex": "#F06A8E", "pants_hex": "#44628A"},
    "doctor":       {"name": "doctor",       "gender": "male",   "body_preset": "adult", "hairstyle": "side_part",  "outfit": "coat",         "skin_hex": "#F4D2B8", "hair_hex": "#4A3426", "outfit_primary_hex": "#3E7CC4", "outfit_accent_hex": "#58A6FF", "pants_hex": "#384252", "glasses": True, "stethoscope": True},
    "receptionist": {"name": "receptionist", "gender": "female", "body_preset": "adult", "hairstyle": "bob",        "outfit": "suit",         "skin_hex": "#F6D4BC", "hair_hex": "#242228", "outfit_primary_hex": "#2E436E", "outfit_accent_hex": "#D94A4A", "pants_hex": "#26385C"},
    "barista":      {"name": "barista",      "gender": "female", "body_preset": "adult", "hairstyle": "ponytail",   "outfit": "apron",        "skin_hex": "#F4D0B5", "hair_hex": "#5A3624", "outfit_primary_hex": "#ECE8DF", "outfit_accent_hex": "#467A52", "pants_hex": "#38404C", "held_item_r": "cup"},
    "granny":       {"name": "granny",       "gender": "female", "body_preset": "elder", "hairstyle": "ponytail",   "outfit": "blouse_skirt", "skin_hex": "#F4D2BC", "hair_hex": "#C8CED6", "outfit_primary_hex": "#B49AC8", "outfit_accent_hex": "#8A6EA4", "pants_hex": "#6E5882"},
    "grandpa":      {"name": "grandpa",      "gender": "male",   "body_preset": "elder", "hairstyle": "bald",       "outfit": "cardigan",     "skin_hex": "#F0C8AE", "hair_hex": "#D4D8DE", "outfit_primary_hex": "#C89828", "outfit_accent_hex": "#F2C879", "pants_hex": "#525864", "glasses": True, "mustache": True},
    "clerk":        {"name": "clerk",        "gender": "male",   "body_preset": "adult", "hairstyle": "side_part",  "outfit": "shirt",        "skin_hex": "#F4D0B5", "hair_hex": "#4A3424", "outfit_primary_hex": "#DCE6F2", "outfit_accent_hex": "#58A6FF", "pants_hex": "#3A4454", "glasses": True, "held_item_r": "clipboard"},
    "girl":         {"name": "girl",         "gender": "female", "body_preset": "child", "hairstyle": "pigtails",   "outfit": "dress",        "skin_hex": "#F6D4BC", "hair_hex": "#5A3824", "outfit_primary_hex": "#F2B830", "outfit_accent_hex": "#E86A82", "pants_hex": "#F2B830"},
    "boy":          {"name": "boy",          "gender": "male",   "body_preset": "child", "hairstyle": "spiky",      "outfit": "hoodie",       "skin_hex": "#F0C8A6", "hair_hex": "#4C3424", "outfit_primary_hex": "#4CA864", "outfit_accent_hex": "#F5B700", "pants_hex": "#3A546E"},
    "manager":      {"name": "manager",      "gender": "male",   "body_preset": "tall",  "hairstyle": "side_part",  "outfit": "suit",         "skin_hex": "#F4D0B5", "hair_hex": "#282830", "outfit_primary_hex": "#323C4E", "outfit_accent_hex": "#C93E4A", "pants_hex": "#283040"},
    "dog":          {"name": "dog",          "species": "dog"},
    "cat":          {"name": "cat",          "species": "cat"},
    "shiba":        {"name": "shiba",        "species": "shiba"},
}
