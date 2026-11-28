#!/usr/bin/env python3
"""
pixel_avatar.py - Crisp 48x48 16-Bit Pixel-Art Creator Avatar Engine (v7.1).

Replaces floating vector hands and boxy torsos with a cohesive, razor-sharp 48x48
pixel-art sprite upscaled cleanly with Image.Resampling.NEAREST:
  - 3-tone shaded fluffy/swept hair, optional pixel glasses, shaded cheeks & chin shadow
  - Sloped hoodie shoulders, hood collar, folds, drawstrings, and chest badge
  - FULLY CONNECTED pixel sleeves & forearms for all 6 gestures (ZERO floating hands!):
      idle | point_up | open_palm | chin_think | hands_on_head | celebrate
  - 4-state pixel lip-sync + blinking + emotional eyebrows
  - Auto-loads custom PNG sprites from assets/avatars/<char_id>/<gesture>.png if present!
"""

import math
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
from PIL import Image


def _mix(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (int(c1[0] + (c2[0] - c1[0]) * t), int(c1[1] + (c2[1] - c1[1]) * t), int(c1[2] + (c2[2] - c1[2]) * t))


def _hex(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


class PixelGrid:
    """Tiny 48x48 integer pixel painter with automatic 1px dark outline pass."""

    def __init__(self, size: int = 48):
        self.s = size
        self.buf = np.zeros((size, size, 4), dtype=np.uint8)

    def px(self, x: int, y: int, rgb: Tuple[int, int, int], a: int = 255) -> None:
        if 0 <= x < self.s and 0 <= y < self.s:
            self.buf[y, x] = (rgb[0], rgb[1], rgb[2], a)

    def rect(self, x0: int, y0: int, x1: int, y1: int, rgb: Tuple[int, int, int]) -> None:
        x0, x1 = max(0, x0), min(self.s - 1, x1)
        y0, y1 = max(0, y0), min(self.s - 1, y1)
        if x1 >= x0 and y1 >= y0:
            self.buf[y0 : y1 + 1, x0 : x1 + 1] = (rgb[0], rgb[1], rgb[2], 255)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, rgb: Tuple[int, int, int]) -> None:
        for y in range(max(0, int(cy - ry - 1)), min(self.s, int(cy + ry + 2))):
            for x in range(max(0, int(cx - rx - 1)), min(self.s, int(cx + rx + 2))):
                if ((x - cx) / max(0.5, rx)) ** 2 + ((y - cy) / max(0.5, ry)) ** 2 <= 1.0:
                    self.buf[y, x] = (rgb[0], rgb[1], rgb[2], 255)

    def line(self, x0: int, y0: int, x1: int, y1: int, rgb: Tuple[int, int, int], thick: int = 1) -> None:
        steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 2))
        for i in range(steps + 1):
            t = i / float(steps)
            x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            if thick <= 1:
                self.px(x, y, rgb)
            else:
                r = thick // 2
                self.rect(x - r, y - r, x + r, y + r, rgb)

    def add_pixel_outline(self, ink: Tuple[int, int, int] = (18, 16, 22)) -> None:
        """Crisp 1px pixel-art outer contour around all non-transparent pixels."""
        alpha = self.buf[:, :, 3] > 0
        out = self.buf.copy()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            shifted = np.roll(np.roll(alpha, dy, axis=0), dx, axis=1)
            if dy == -1:
                shifted[-1, :] = False
            elif dy == 1:
                shifted[0, :] = False
            if dx == -1:
                shifted[:, -1] = False
            elif dx == 1:
                shifted[:, 0] = False
            border = shifted & (~alpha)
            out[border] = (ink[0], ink[1], ink[2], 255)
        self.buf = out

    def to_image(self, target_px: int) -> Image.Image:
        return Image.fromarray(self.buf, mode="RGBA").resize((target_px, target_px), Image.Resampling.NEAREST)


def render_pixel_avatar(
    char_spec: dict,
    emotion: str = "determination",
    gesture: str = "point_up",
    time_sec: float = 0.0,
    mouth_open: float = 0.0,
    target_px: int = 288,
    custom_sprites_dir: Optional[Path] = None,
) -> Image.Image:
    """Render a crisp 48x48 pixel-art creator bust with connected sleeves & hand gestures."""
    # Optional custom user PNG sprite override
    if custom_sprites_dir and custom_sprites_dir.is_dir():
        for name in (f"{gesture}.png", f"{emotion}.png", "idle.png"):
            cand = custom_sprites_dir / name
            if cand.is_file():
                return Image.open(cand).convert("RGBA").resize((target_px, target_px), Image.Resampling.NEAREST)

    app = char_spec.get("appearance", {})
    skin = _hex(app.get("skin_hex", "#e2b28a"))
    skin_sh = _mix(skin, (96, 52, 42), 0.36)
    skin_hi = _mix(skin, (255, 242, 225), 0.25)

    hair = _hex(app.get("hair_hex", "#231a18"))
    hair_sh = _mix(hair, (10, 8, 12), 0.45)
    hair_hi = _mix(hair, (120, 92, 82), 0.36)

    hoodie = _hex(app.get('hoodie_hex', '#f4c23a'))
    hoodie_sh = _mix(hoodie, (145, 86, 22), 0.44)
    hoodie_hi = _mix(hoodie, (255, 244, 190), 0.35)
    ink = (20, 18, 26)
    glasses_col = (28, 30, 38)

    g = PixelGrid(48)

    # 1. Hoodie Torso & Sloped Shoulders (rows 31..47)
    g.rect(14, 34, 33, 47, hoodie)
    g.rect(12, 37, 35, 47, hoodie)
    # Shoulder shading & fold shadows
    g.rect(12, 37, 15, 47, hoodie_sh)
    g.rect(32, 37, 35, 47, hoodie_sh)
    g.rect(16, 34, 31, 36, hoodie_hi)
    # Hood collar wrap around neck
    g.rect(17, 31, 30, 35, hoodie_sh)
    g.rect(19, 32, 28, 34, hoodie)
    # White hoodie drawstrings + zipper line + tiny chest badge
    g.line(23, 35, 23, 47, hoodie_sh, 1)
    g.line(20, 34, 20, 41, (248, 248, 252), 1)
    g.line(27, 34, 27, 41, (248, 248, 252), 1)
    g.rect(28, 39, 31, 42, (46, 118, 240))
    g.px(29, 40, (246, 200, 72))

    # 2. Connected Pixel Sleeves + Arms + Hands (drawn directly from shoulders!)
    hand_bob = int(round(math.sin(time_sec * 5.0)))
    if gesture == "point_up":
        # Left sleeve bends out to elbow (8,39) then forearm up to raised index finger!
        g.line(13, 36, 9, 40, hoodie, 4)
        g.line(13, 38, 9, 41, hoodie_sh, 2)
        g.line(9, 40, 10, 31 + hand_bob, hoodie, 3)
        g.rect(8, 29 + hand_bob, 12, 31 + hand_bob, hoodie_sh)  # cuff
        # Pixel hand + raised pointing index finger
        g.rect(8, 24 + hand_bob, 12, 28 + hand_bob, skin)
        g.rect(8, 27 + hand_bob, 12, 28 + hand_bob, skin_sh)
        g.rect(9, 19 + hand_bob, 10, 24 + hand_bob, skin)  # pointing finger!
        g.px(9, 19 + hand_bob, skin_hi)
        # Right relaxed arm at side
        g.line(34, 36, 36, 46, hoodie, 3)
        g.line(35, 38, 37, 46, hoodie_sh, 1)

    elif gesture == "open_palm":
        # Left sleeve extends up into a 4-fingered open palm
        g.line(13, 36, 8, 39, hoodie, 4)
        g.line(8, 39, 8, 31 + hand_bob, hoodie, 3)
        g.rect(6, 29 + hand_bob, 10, 31 + hand_bob, hoodie_sh)
        g.rect(6, 24 + hand_bob, 11, 28 + hand_bob, skin)
        for fx in (6, 8, 10, 11):
            g.line(fx, 20 + hand_bob, fx, 24 + hand_bob, skin, 1)
        g.line(34, 36, 36, 46, hoodie, 3)

    elif gesture == "chin_think":
        # Left sleeve bends inward to rest pixel hand thoughtfully under chin!
        g.line(13, 36, 12, 41, hoodie, 4)
        g.line(12, 41, 18, 32, hoodie, 3)
        g.rect(17, 28, 22, 31, skin)
        g.rect(17, 30, 22, 31, skin_sh)
        g.line(34, 36, 36, 46, hoodie, 3)

    elif gesture == "hands_on_head":
        # BOTH sleeves bend cleanly up from shoulders to grip sides of fluffy hair!
        g.line(13, 35, 8, 28, hoodie, 3)
        g.line(8, 28, 12, 18 + hand_bob, hoodie, 3)
        g.rect(11, 15 + hand_bob, 15, 19 + hand_bob, skin)
        g.line(34, 35, 39, 28, hoodie, 3)
        g.line(39, 28, 35, 18 + hand_bob, hoodie, 3)
        g.rect(32, 15 + hand_bob, 36, 19 + hand_bob, skin)

    elif gesture == "celebrate":
        # BOTH sleeves raised triumphantly into fists above head!
        g.line(13, 35, 8, 27, hoodie, 3)
        g.line(8, 27, 8, 18 + hand_bob, hoodie, 3)
        g.rect(6, 13 + hand_bob, 11, 17 + hand_bob, skin)
        g.rect(6, 16 + hand_bob, 11, 17 + hand_bob, skin_sh)
        g.line(34, 35, 39, 27, hoodie, 3)
        g.line(39, 27, 39, 18 + hand_bob, hoodie, 3)
        g.rect(36, 13 + hand_bob, 41, 17 + hand_bob, skin)
        g.rect(36, 16 + hand_bob, 41, 17 + hand_bob, skin_sh)

    elif gesture == "peace_sign":
        g.line(13, 36, 8, 39, hoodie, 4)
        g.line(8, 39, 9, 30 + hand_bob, hoodie, 3)
        g.rect(7, 28 + hand_bob, 11, 30 + hand_bob, hoodie_sh)
        g.rect(7, 24 + hand_bob, 11, 27 + hand_bob, skin)
        g.line(8, 24 + hand_bob, 7, 19 + hand_bob, skin, 1)
        g.line(10, 24 + hand_bob, 11, 19 + hand_bob, skin, 1)
        g.line(34, 36, 36, 46, hoodie, 3)

    else:
        g.line(13, 36, 11, 46, hoodie, 3)
        g.line(34, 36, 36, 46, hoodie, 3)

    # 3. Neck + Chin Shadow (rows 27..32)
    g.rect(21, 27, 26, 32, skin)
    g.rect(21, 27, 26, 29, skin_sh)

    # 4. Fluffy Textured Pixel Hair Back-Layer (rows 6..21)
    for cx, cy, rx, ry in [(24, 12, 10.5, 6.5), (16, 14, 4.5, 4.5), (32, 14, 4.5, 4.5), (19, 8, 5.0, 3.8), (28, 8, 5.0, 3.8), (24, 7, 5.5, 3.2)]:
        g.ellipse(cx, cy, rx, ry, hair)
    # 3-tone curl texture highlights inside fluffy hair
    for hx, hy in [(18, 9), (20, 8), (23, 7), (26, 8), (29, 9), (16, 12), (22, 10), (27, 11)]:
        g.rect(hx, hy, hx + 1, hy, hair_hi)
    for hx, hy in [(15, 16), (32, 16), (17, 14), (30, 14)]:
        g.px(hx, hy, hair_sh)

    if char_spec.get("voice", {}).get("gender") == "female" or app.get("hair_style") == "long":
        g.rect(13, 18, 17, 33, hair)
        g.rect(30, 18, 34, 33, hair)
        g.rect(13, 24, 14, 32, hair_sh)
        g.rect(33, 24, 34, 32, hair_sh)

    # 5. Ears + Rounded Pixel Face (rows 14..27)
    g.rect(15, 19, 16, 22, skin_sh)
    g.rect(31, 19, 32, 22, skin_sh)
    g.rect(17, 15, 30, 25, skin)
    g.rect(18, 25, 29, 26, skin)
    g.rect(20, 26, 27, 27, skin)
    # Soft pixel cheek/jaw shading + forehead highlight
    g.rect(17, 21, 18, 24, skin_sh)
    g.rect(29, 21, 30, 24, skin_sh)
    g.rect(20, 26, 27, 27, skin_sh)
    g.rect(22, 16, 26, 17, skin_hi)

    # Front hair bangs overlapping forehead cleanly
    g.rect(17, 13, 30, 15, hair)
    for bx in (18, 21, 24, 27, 29):
        g.px(bx, 16, hair)

    # 6. Expressive Pixel Eyes + Optional Stylish Glasses + Eyebrows
    is_blinking = ((time_sec + 0.4) % 3.4) > 3.26
    for ex in (19, 26):
        if is_blinking or emotion == "calm":
            g.rect(ex, 20, ex + 2, 20, ink)
        else:
            g.rect(ex, 19, ex + 2, 20, (248, 248, 252))
            g.rect(ex + 1, 19, ex + 2, 20, ink)
            g.px(ex, 19, (255, 255, 255))

        # Eyebrows expressing emotion
        if emotion in ("determination", "anger"):
            g.line(ex, 17, ex + 2, 18 if ex == 19 else 17, hair_sh, 1)
            if ex == 26:
                g.line(ex, 18, ex + 2, 17, hair_sh, 1)
        elif emotion in ("sorrow", "fear"):
            g.line(ex, 18 if ex == 19 else 17, ex + 2, 17 if ex == 19 else 18, hair_sh, 1)
        else:
            g.rect(ex, 17, ex + 2, 17, hair_sh)

    # Crisp pixel glasses frame (signature creator look!)
    for gx0 in (18, 25):
        g.line(gx0, 18, gx0 + 4, 18, glasses_col, 1)
        g.line(gx0, 21, gx0 + 4, 21, glasses_col, 1)
        g.line(gx0, 18, gx0, 21, glasses_col, 1)
        g.line(gx0 + 4, 18, gx0 + 4, 21, glasses_col, 1)
    g.rect(23, 19, 24, 19, glasses_col)  # bridge

    # Subtle nose dot + expressive 4-state pixel mouth (lip-sync!)
    g.px(23, 22, skin_sh)
    if mouth_open > 0.14:
        g.rect(22, 24, 25, 25, (125, 42, 48))
        g.rect(23, 24, 24, 24, (245, 245, 248))  # teeth glint
    elif emotion == "joy":
        g.rect(21, 24, 26, 24, ink)
        g.px(21, 23, ink)
        g.px(26, 23, ink)
    elif emotion in ("sorrow", "fear"):
        g.rect(22, 24, 25, 24, ink)
        g.px(21, 25, ink)
        g.px(26, 25, ink)
    else:
        g.rect(22, 24, 25, 24, ink)

    # 7. Crisp 1px Pixel-Art Outline Pass!
    g.add_pixel_outline(ink)
    return g.to_image(target_px)
