#!/usr/bin/env python3
"""
cinema_engine.py (v2) - Theatrical 2D painterly cinema engine for Story-to-HTML-Cinema.

Upgrades over v1:
- True Gaussian-blurred optical bloom (zero concentric ring banding)
- Painterly multi-tone organic brush clusters for foliage, moss, clouds, and smoke
- Environment-matched foreground framing (forest, urban, interior, cliff)
- Cinema VFX primitives: water ripples, lens glints, dust billows, shockwave rings,
  curved contrails, and startled bird flocks
- Improved articulated human/character anatomy (neck, sloped shoulders, hands, soft shading)
- Theatrical safe-margin typography (auto-wrap, >=12% horizontal safe zone, no gray bars)
"""

import math
import random
import subprocess
import textwrap
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


# ---------------------------------------------------------------------------
# Color & Easing Utilities
# ---------------------------------------------------------------------------

def hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def mix_rgb(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_expo(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


# ---------------------------------------------------------------------------
# Curated Lighting Palettes
# ---------------------------------------------------------------------------

@dataclass
class Palette:
    sky_top: Tuple[int, int, int]
    sky_horizon: Tuple[int, int, int]
    mist: Tuple[int, int, int]
    shadow: Tuple[int, int, int]
    rim_light: Tuple[int, int, int]
    accent_glow: Tuple[int, int, int]
    ink: Tuple[int, int, int] = (30, 28, 34)


PALETTES: Dict[str, Palette] = {
    "sunrise_forest": Palette(
        sky_top=hex_to_rgb("#8bb8d4"),
        sky_horizon=hex_to_rgb("#fde3a7"),
        mist=hex_to_rgb("#eef3d8"),
        shadow=hex_to_rgb("#243832"),
        rim_light=hex_to_rgb("#fff1b8"),
        accent_glow=hex_to_rgb("#f2c879"),
    ),
    "mystic_twilight": Palette(
        sky_top=hex_to_rgb("#0e1428"),
        sky_horizon=hex_to_rgb("#3b3f6b"),
        mist=hex_to_rgb("#6c7aa8"),
        shadow=hex_to_rgb("#111322"),
        rim_light=hex_to_rgb("#a8dcff"),
        accent_glow=hex_to_rgb("#6ef3d6"),
    ),
    "neon_noir": Palette(
        sky_top=hex_to_rgb("#090814"),
        sky_horizon=hex_to_rgb("#241438"),
        mist=hex_to_rgb("#3a1e52"),
        shadow=hex_to_rgb("#0c0d18"),
        rim_light=hex_to_rgb("#ff4d94"),
        accent_glow=hex_to_rgb("#00e5ff"),
    ),
    "golden_sunset": Palette(
        sky_top=hex_to_rgb("#4d385c"),
        sky_horizon=hex_to_rgb("#f4975c"),
        mist=hex_to_rgb("#f8cfa0"),
        shadow=hex_to_rgb("#2d1b24"),
        rim_light=hex_to_rgb("#ffe49e"),
        accent_glow=hex_to_rgb("#ff7a3d"),
    ),
    "stormy_sea": Palette(
        sky_top=hex_to_rgb("#18222c"),
        sky_horizon=hex_to_rgb("#4c6170"),
        mist=hex_to_rgb("#8ba0ad"),
        shadow=hex_to_rgb("#0f161c"),
        rim_light=hex_to_rgb("#d7ecff"),
        accent_glow=hex_to_rgb("#f0b45b"),
    ),
}


# ---------------------------------------------------------------------------
# Camera & Parallax Projection
# ---------------------------------------------------------------------------

class Camera:
    """Virtual 2D cinema camera with smooth pan, zoom, handheld drift, and damped shake."""

    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        self.x = 0.0
        self.y = 0.0
        self.zoom = 1.0

    def set_motion(
        self,
        t: float,
        start_xy: Tuple[float, float] = (0.0, 0.0),
        end_xy: Tuple[float, float] = (0.0, 0.0),
        start_zoom: float = 1.0,
        end_zoom: float = 1.0,
        handheld: float = 0.0,
        shake_amp: float = 0.0,
        shake_t: float = 0.0,
    ) -> None:
        e = ease_in_out_cubic(t)
        self.x = lerp(start_xy[0], end_xy[0], e)
        self.y = lerp(start_xy[1], end_xy[1], e)
        self.zoom = lerp(start_zoom, end_zoom, e)
        if handheld > 0.0:
            self.x += handheld * 3.0 * math.sin(t * 6.28 * 0.7)
            self.y += handheld * 2.0 * math.cos(t * 6.28 * 0.5)
        if shake_amp > 0.0 and shake_t >= 0.0:
            decay = math.exp(-7.0 * shake_t)
            self.x += shake_amp * decay * math.sin(shake_t * 70.0)
            self.y += shake_amp * decay * math.cos(shake_t * 57.0)

    def project(self, wx: float, wy: float, depth: float = 1.0) -> Tuple[float, float]:
        cx, cy = self.w * 0.5, self.h * 0.5
        sx = cx + (wx - cx - self.x * depth) * (1.0 + (self.zoom - 1.0) * depth)
        sy = cy + (wy - cy - self.y * depth) * (1.0 + (self.zoom - 1.0) * depth)
        return (sx, sy)


# ---------------------------------------------------------------------------
# Atmospheric & Painterly Scene Painter (v2)
# ---------------------------------------------------------------------------

class ScenePainter:
    """High-level painterly cinema primitives with smooth Gaussian bloom and matched framing."""

    @staticmethod
    def draw_sky(
        width: int,
        height: int,
        palette: Palette,
        sun_pos: Optional[Tuple[float, float]] = None,
        sun_radius: float = 0.26,
    ) -> Image.Image:
        if HAS_NUMPY:
            y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
            top = np.array(palette.sky_top, dtype=np.float32)[None, None, :]
            hor = np.array(palette.sky_horizon, dtype=np.float32)[None, None, :]
            arr = top + (hor - top) * (y ** 0.85)
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
        else:
            img = Image.new("RGBA", (width, height))
            draw = ImageDraw.Draw(img)
            for row in range(height):
                col = mix_rgb(palette.sky_top, palette.sky_horizon, (row / max(1, height - 1)) ** 0.85)
                draw.line([(0, row), (width, row)], fill=col + (255,))

        if sun_pos is not None:
            rad = int(min(width, height) * sun_radius)
            ScenePainter.draw_glow(img, sun_pos, rad, palette.rim_light, intensity=0.65)
            ScenePainter.draw_glow(img, sun_pos, int(rad * 0.38), (255, 252, 242), intensity=0.85)
        return img

    @staticmethod
    def draw_glow(
        img: Image.Image,
        center: Tuple[float, float],
        radius: int,
        color: Tuple[int, int, int],
        intensity: float = 0.65,
    ) -> None:
        """Render smooth Gaussian-blurred optical bloom (zero concentric ring banding)."""
        w, h = img.size
        scale = 4
        sw, sh = max(16, w // scale), max(16, h // scale)
        low = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        d = ImageDraw.Draw(low)
        cx, cy = center[0] / scale, center[1] / scale
        r = max(2.0, radius / scale)
        a_outer = int(max(1, min(255, 210 * intensity)))
        a_core = int(max(1, min(255, 255 * intensity)))
        d.ellipse([cx - r * 0.65, cy - r * 0.65, cx + r * 0.65, cy + r * 0.65], fill=color + (a_outer,))
        d.ellipse([cx - r * 0.25, cy - r * 0.25, cx + r * 0.25, cy + r * 0.25], fill=color + (a_core,))
        low = low.filter(ImageFilter.GaussianBlur(radius=max(2.0, r * 0.45)))
        bloom = low.resize((w, h), Image.Resampling.BILINEAR)
        img.alpha_composite(bloom)

    @staticmethod
    def draw_painterly_cluster(
        draw: ImageDraw.ImageDraw,
        center: Tuple[float, float],
        radius: float,
        base_color: Tuple[int, int, int],
        palette: Palette,
        seed: int = 1,
        blobs: int = 11,
        alpha: int = 240,
    ) -> None:
        """Draw an organic multi-tone stippled brush cluster (foliage, moss, clouds, smoke)."""
        rng = random.Random(seed)
        cx, cy = center
        dark = mix_rgb(base_color, palette.shadow, 0.48)
        lit = mix_rgb(base_color, palette.rim_light, 0.42)
        for i in range(blobs):
            ang = rng.uniform(0, 6.283)
            dist = rng.uniform(0.0, 0.72) * radius
            bx = cx + math.cos(ang) * dist * 1.25
            by = cy + math.sin(ang) * dist * 0.82
            rx = rng.uniform(0.28, 0.58) * radius
            ry = rng.uniform(0.22, 0.46) * radius
            col = dark if by > cy + radius * 0.12 else (lit if by < cy - radius * 0.14 else base_color)
            draw.ellipse([bx - rx, by - ry, bx + rx, by + ry], fill=col + (alpha,))

    @staticmethod
    def draw_cloud_bank(
        img: Image.Image,
        palette: Palette,
        cam: Camera,
        time_sec: float,
        seed: int = 101,
        count: int = 8,
        y_band: Tuple[float, float] = (0.12, 0.40),
    ) -> None:
        rng = random.Random(seed)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        w, h = img.size
        base_col = mix_rgb(palette.sky_horizon, palette.rim_light, 0.45)
        for idx in range(count):
            base_x = (rng.uniform(-0.1, 1.1) * w + time_sec * rng.uniform(4.0, 11.0)) % (w * 1.25) - w * 0.12
            base_y = rng.uniform(y_band[0], y_band[1]) * h
            px, py = cam.project(base_x, base_y, depth=0.18)
            rad = rng.uniform(45, 95) * (w / 1280.0)
            ScenePainter.draw_painterly_cluster(d, (px, py), rad, base_col, palette, seed=seed + idx * 17, blobs=12, alpha=195)
        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=1.2))
        img.alpha_composite(overlay)

    @staticmethod
    def draw_mountain_ridge(
        img: Image.Image,
        palette: Palette,
        cam: Camera,
        y_base: float,
        amplitude: float,
        depth: float = 0.3,
        haze: float = 0.55,
        seed: int = 7,
    ) -> None:
        rng = random.Random(seed)
        w, h = img.size
        col = mix_rgb(palette.shadow, palette.mist, haze)
        pts = []
        p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        for i in range(0, w + 40, 18):
            nx = i / max(1.0, float(w))
            ridge = math.sin(nx * 5.0 + p1) * 0.55 + math.sin(nx * 11.3 + p2) * 0.28 + math.sin(nx * 23.0 + p3) * 0.12
            pts.append(cam.project(float(i), y_base * h - ridge * amplitude * h, depth=depth))
        pts.extend([(w + 60, h + 60), (-60, h + 60)])
        ImageDraw.Draw(img).polygon(pts, fill=col + (255,))

    @staticmethod
    def draw_mist_band(
        img: Image.Image,
        palette: Palette,
        y_center_ratio: float = 0.72,
        thickness_ratio: float = 0.24,
        alpha_max: int = 120,
    ) -> None:
        w, h = img.size
        yc = int(y_center_ratio * h)
        half = max(1, int(thickness_ratio * h * 0.5))
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for dy in range(-half, half + 1):
            y = yc + dy
            if 0 <= y < h:
                a = int(alpha_max * (math.cos((dy / half) * (math.pi * 0.5)) ** 2))
                if a > 0:
                    d.line([(0, y), (w, y)], fill=palette.mist + (a,))
        img.alpha_composite(overlay)

    @staticmethod
    def draw_god_rays(
        img: Image.Image,
        palette: Palette,
        origin: Tuple[float, float],
        count: int = 5,
        spread_deg: float = 42.0,
        base_angle_deg: float = 115.0,
        alpha: int = 34,
        seed: int = 33,
    ) -> None:
        rng = random.Random(seed)
        w, h = img.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        ox, oy = origin
        length = math.hypot(w, h) * 1.4
        for i in range(count):
            ang = math.radians(base_angle_deg + (i - (count - 1) * 0.5) * (spread_deg / max(1, count)) + rng.uniform(-3, 3))
            half_w = math.radians(rng.uniform(2.5, 5.5))
            p1 = (ox + math.cos(ang - half_w) * length, oy + math.sin(ang - half_w) * length)
            p2 = (ox + math.cos(ang + half_w) * length, oy + math.sin(ang + half_w) * length)
            d.polygon([(ox, oy), p1, p2], fill=palette.rim_light + (alpha,))
        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=4.0))
        img.alpha_composite(overlay)

    @staticmethod
    def draw_foreground_framing(
        img: Image.Image,
        palette: Palette,
        cam: Camera,
        time_sec: float,
        env_type: str = "forest",
        seed: int = 88,
    ) -> None:
        """Draw environment-matched dark foreground framing silhouettes (forest/urban/interior/cliff)."""
        rng = random.Random(seed)
        w, h = img.size
        draw = ImageDraw.Draw(img)
        dark = mix_rgb(palette.shadow, (10, 12, 16), 0.62)
        rim = mix_rgb(palette.shadow, palette.rim_light, 0.35)
        sc = w / 1280.0

        if env_type == "urban":
            # Dark flanking building walls + rooftop ledges + overhead power cable
            for side, x0, x1 in [(-1, -40, 0.11 * w), (1, 0.89 * w, w + 40)]:
                p_tl = cam.project(x0, -40, depth=1.35)
                p_br = cam.project(x1, h + 40, depth=1.35)
                draw.rectangle([p_tl[0], p_tl[1], p_br[0], p_br[1]], fill=dark + (248,))
                edge_x = p_br[0] if side == -1 else p_tl[0]
                draw.line([(edge_x, 0), (edge_x, h)], fill=rim + (150,), width=max(2, int(2 * sc)))
            # Subtle drooping utility wire across upper sky
            pts = [cam.project(x, 0.08 * h + math.sin((x / w) * math.pi) * 28 * sc, depth=1.3) for x in range(0, w + 40, 40)]
            draw.line(pts, fill=dark + (180,), width=max(1, int(2 * sc)))
            return

        if env_type == "interior":
            # Architectural window/doorway frame borders
            bw = int(0.06 * w)
            bh = int(0.06 * h)
            draw.rectangle([0, 0, bw, h], fill=dark + (245,))
            draw.rectangle([w - bw, 0, w, h], fill=dark + (245,))
            draw.rectangle([0, 0, w, bh], fill=dark + (245,))
            draw.line([(bw, bh), (bw, h)], fill=rim + (120,), width=max(2, int(2 * sc)))
            draw.line([(w - bw, bh), (w - bw, h)], fill=rim + (120,), width=max(2, int(2 * sc)))
            return

        if env_type == "cliff":
            # Jagged dark coastal rocks in bottom-left and bottom-right corners
            left_rock = [cam.project(-20, h + 20, 1.35), cam.project(-20, h * 0.62, 1.35), cam.project(w * 0.16, h * 0.78, 1.35), cam.project(w * 0.24, h + 20, 1.35)]
            right_rock = [cam.project(w + 20, h + 20, 1.35), cam.project(w + 20, h * 0.66, 1.35), cam.project(w * 0.82, h * 0.80, 1.35), cam.project(w * 0.74, h + 20, 1.35)]
            draw.polygon(left_rock, fill=dark + (255,))
            draw.polygon(right_rock, fill=dark + (255,))
            return

        # Default: forest trunks + painterly canopy + swaying vines
        for tx_ratio in [0.04, 0.12, 0.88, 0.96]:
            tw = rng.uniform(24, 42) * sc
            p_top = cam.project(tx_ratio * w, -40, depth=1.35)
            p_bot = cam.project(tx_ratio * w, h + 40, depth=1.35)
            draw.polygon([(p_top[0] - tw * 0.45, p_top[1]), (p_top[0] + tw * 0.45, p_top[1]), (p_bot[0] + tw * 0.6, p_bot[1]), (p_bot[0] - tw * 0.6, p_bot[1])], fill=dark + (255,))
            rim_side = 1 if tx_ratio < 0.5 else -1
            draw.line([(p_top[0] + rim_side * tw * 0.45, p_top[1]), (p_bot[0] + rim_side * tw * 0.58, p_bot[1])], fill=rim + (175,), width=max(2, int(2 * sc)))
        for i in range(9):
            vx = rng.uniform(0.05, 0.95) * w
            vlen = rng.uniform(0.09, 0.22) * h
            sway = math.sin(time_sec * 1.9 + i * 0.9) * 10.0 * sc
            p0 = cam.project(vx, -10, depth=1.4)
            p1 = cam.project(vx + sway, vlen, depth=1.4)
            draw.line([p0, p1], fill=dark + (235,), width=max(2, int(2 * sc)))
            ScenePainter.draw_painterly_cluster(draw, p0, 48 * sc, dark, palette, seed=seed + i * 11, blobs=7, alpha=230)

    # Alias for backward compatibility
    draw_foreground_vignette_trees = draw_foreground_framing


# ---------------------------------------------------------------------------
# Cinema VFX Primitives (v2)
# ---------------------------------------------------------------------------

def draw_water_ripples(img: Image.Image, center: Tuple[float, float], progress: float, palette: Palette, max_radius: float = 160.0) -> None:
    """Draw expanding concentric water ripples (cause-and-effect tremor insert)."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    cx, cy = center
    for k in range(4):
        p = (progress + k * 0.25) % 1.0
        rx = max(4.0, p * max_radius)
        ry = rx * 0.34
        alpha = int((1.0 - p) * 190)
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=palette.rim_light + (alpha,), width=max(1, int(3 * (1.0 - p) + 1)))
    img.alpha_composite(overlay)


def draw_lens_glint(img: Image.Image, center: Tuple[float, float], progress: float, color: Tuple[int, int, int], size: float = 75.0) -> None:
    """Draw a sharp 4-point cinema glint flash (peaks at progress=0.5)."""
    strength = math.sin(max(0.0, min(1.0, progress)) * math.pi)
    if strength < 0.03:
        return
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    cx, cy = center
    L = size * strength
    w = max(2.0, L * 0.10)
    a = int(245 * strength)
    d.polygon([(cx - L, cy), (cx, cy - w), (cx + L, cy), (cx, cy + w)], fill=color + (a,))
    d.polygon([(cx, cy - L * 0.85), (cx + w, cy), (cx, cy + L * 0.85), (cx - w, cy)], fill=color + (a,))
    img.alpha_composite(overlay)
    ScenePainter.draw_glow(img, center, int(L * 0.9), color, intensity=0.55 * strength)


def draw_dust_billow(img: Image.Image, origin: Tuple[float, float], progress: float, palette: Palette, spread: float = 220.0, seed: int = 55) -> None:
    """Draw rolling stylized dust plumes bursting outward from heavy motion."""
    rng = random.Random(seed)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    ox, oy = origin
    col = mix_rgb(palette.mist, palette.sky_horizon, 0.45)
    e = ease_out_expo(progress)
    alpha = int(max(0.0, (1.0 - progress * 0.85)) * 210)
    for i in range(10):
        side = -1 if i % 2 == 0 else 1
        bx = ox + side * (rng.uniform(0.15, 1.0) * spread * e)
        by = oy - rng.uniform(0.0, 0.35) * spread * e + rng.uniform(-14, 14)
        rad = rng.uniform(22, 52) * (0.5 + 0.8 * e)
        ScenePainter.draw_painterly_cluster(d, (bx, by), rad, col, palette, seed=seed + i * 13, blobs=6, alpha=alpha)
    img.alpha_composite(overlay)


def draw_shockwave_ring(img: Image.Image, center: Tuple[float, float], progress: float, palette: Palette, max_radius: float = 520.0) -> None:
    """Draw an expanding aerial/climax shockwave ring."""
    e = ease_out_expo(progress)
    r = max(10.0, e * max_radius)
    alpha = int(max(0.0, (1.0 - progress) ** 1.3) * 220)
    if alpha <= 2:
        return
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    cx, cy = center
    d.ellipse([cx - r, cy - r * 0.58, cx + r, cy + r * 0.58], outline=palette.rim_light + (alpha,), width=max(3, int(18 * (1.0 - progress) + 2)))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=2.5))
    img.alpha_composite(overlay)


def draw_contrail(img: Image.Image, points: List[Tuple[float, float]], palette: Palette, max_width: float = 14.0) -> None:
    """Draw a tapering luminous sky contrail behind a soaring subject."""
    if len(points) < 2:
        return
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    n = len(points)
    for i in range(n - 1):
        frac = (i + 1) / n
        w = max(1, int(max_width * frac))
        a = int(215 * frac)
        d.line([points[i], points[i + 1]], fill=palette.rim_light + (a,), width=w)
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=1.5))
    img.alpha_composite(overlay)


def draw_bird_flock(img: Image.Image, progress: float, palette: Palette, count: int = 24, seed: int = 77) -> None:
    """Draw a startled flock of silhouette birds bursting upward across the horizon."""
    rng = random.Random(seed)
    w, h = img.size
    draw = ImageDraw.Draw(img)
    col = mix_rgb(palette.shadow, palette.ink, 0.5)
    for i in range(count):
        bx = rng.uniform(0.15, 0.85) * w + (progress * rng.uniform(-160, 160))
        by = rng.uniform(0.55, 0.78) * h - (progress * rng.uniform(0.30, 0.62) * h)
        s = rng.uniform(4.0, 9.0) * (w / 1280.0)
        flap = math.sin(progress * 26.0 + i * 1.3) * s * 0.6
        draw.line([(bx - s, by - flap), (bx, by), (bx + s, by - flap)], fill=col + (225,), width=max(1, int(s * 0.28)))


# ---------------------------------------------------------------------------
# Articulated Character & Safe Typography Helpers (v2)
# ---------------------------------------------------------------------------

def draw_cel_limb(
    draw: ImageDraw.ImageDraw,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    r1: float,
    r2: float,
    base_color: Tuple[int, int, int],
    palette: Palette,
    outline_width: int = 3,
    draw_hand: bool = False,
) -> None:
    """Draw a tapered cel-shaded capsule limb with optional rounded hand/mitt end."""
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = max(1e-4, math.hypot(dx, dy))
    nx, ny = -dy / dist, dx / dist
    poly = [
        (p1[0] + nx * r1, p1[1] + ny * r1),
        (p2[0] + nx * r2, p2[1] + ny * r2),
        (p2[0] - nx * r2, p2[1] - ny * r2),
        (p1[0] - nx * r1, p1[1] - ny * r1),
    ]
    shadow_col = mix_rgb(base_color, palette.shadow, 0.42)
    draw.polygon(poly, fill=base_color + (255,))
    draw.ellipse([p1[0] - r1, p1[1] - r1, p1[0] + r1, p1[1] + r1], fill=base_color + (255,))
    draw.ellipse([p2[0] - r2, p2[1] - r2, p2[0] + r2, p2[1] + r2], fill=base_color + (255,))
    shadow_poly = [(p1[0], p1[1]), (p2[0], p2[1]), (p2[0] - nx * r2, p2[1] - ny * r2), (p1[0] - nx * r1, p1[1] - ny * r1)]
    draw.polygon(shadow_poly, fill=shadow_col + (165,))
    draw.line([(p1[0] + nx * r1 * 0.85, p1[1] + ny * r1 * 0.85), (p2[0] + nx * r2 * 0.85, p2[1] + ny * r2 * 0.85)], fill=palette.rim_light + (200,), width=max(2, outline_width))
    draw.line(poly + [poly[0]], fill=palette.ink + (255,), width=outline_width)
    if draw_hand:
        hr = r2 * 1.15
        draw.ellipse([p2[0] - hr, p2[1] - hr, p2[0] + hr, p2[1] + hr], fill=base_color + (255,), outline=palette.ink + (255,), width=max(2, outline_width - 1))


def draw_human_bust(
    draw: ImageDraw.ImageDraw,
    center_xy: Tuple[float, float],
    scale: float,
    skin_color: Tuple[int, int, int],
    hair_color: Tuple[int, int, int],
    outfit_color: Tuple[int, int, int],
    palette: Palette,
    head_tilt_deg: float = 0.0,
    breath: float = 0.0,
) -> None:
    """Draw a well-proportioned cel-shaded humanoid bust (sloped shoulders, neck, soft shading)."""
    cx, cy = center_xy
    cy += breath * 3.0 * scale
    # Sloped shoulders + tapered torso
    sw = 62 * scale
    th = 110 * scale
    torso = [(cx - sw, cy + th), (cx - sw * 0.85, cy + 16 * scale), (cx - 18 * scale, cy), (cx + 18 * scale, cy), (cx + sw * 0.85, cy + 16 * scale), (cx + sw, cy + th)]
    draw.polygon(torso, fill=outfit_color + (255,), outline=palette.ink + (255,))
    # Rim light on lit shoulder
    draw.line([(cx + 18 * scale, cy), (cx + sw * 0.85, cy + 16 * scale)], fill=palette.rim_light + (210,), width=max(2, int(3 * scale)))
    # Neck
    nw, nh = 13 * scale, 22 * scale
    neck_shadow = mix_rgb(skin_color, palette.shadow, 0.25)
    draw.rectangle([cx - nw, cy - nh, cx + nw, cy + 6 * scale], fill=neck_shadow + (255,), outline=palette.ink + (255,))
    # Head (soft oval + warm rim crescent instead of harsh 50/50 split)
    hx = cx + math.sin(math.radians(head_tilt_deg)) * 6 * scale
    hy = cy - nh - 26 * scale
    hrx, hry = 27 * scale, 33 * scale
    draw.ellipse([hx - hrx, hy - hry, hx + hrx, hy + hry], fill=skin_color + (255,), outline=palette.ink + (255,), width=max(2, int(2.5 * scale)))
    # Hair cap
    draw.pieslice([hx - hrx * 1.06, hy - hry * 1.12, hx + hrx * 1.06, hy + hry * 0.45], start=180, end=360, fill=hair_color + (255,), outline=palette.ink + (255,))
    # Subtle eyes + brows
    ey = hy + 2 * scale
    er = max(2.0, 2.8 * scale)
    for sgn in (-1, 1):
        ex = hx + sgn * 10 * scale
        draw.ellipse([ex - er, ey - er, ex + er, ey + er], fill=palette.ink + (255,))
        draw.line([(ex - 5 * scale, ey - 7 * scale), (ex + 5 * scale, ey - 7 * scale)], fill=hair_color + (230,), width=max(1, int(2 * scale)))


def _load_cinema_font(size: int, serif: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"]
        if serif
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def draw_cinema_caption(
    img: Image.Image,
    text: str,
    opacity: float = 1.0,
    palette: Optional[Palette] = None,
    serif: bool = False,
) -> None:
    """Render safe-margin theatrical caption with soft shadow (no edge clipping, no gray box)."""
    if not text or opacity <= 0.02:
        return
    w, h = img.size
    alpha = int(max(0.0, min(1.0, opacity)) * 240)
    font_size = max(18, int(h * 0.036))
    font = _load_cinema_font(font_size, serif=serif)
    lines = textwrap.wrap(text.strip(), width=42)[:2]

    # Subtle bottom gradient scrim only when text is active
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    scrim_h = int(h * 0.18)
    for dy in range(scrim_h):
        a = int((dy / max(1, scrim_h)) ** 1.6 * 125 * opacity)
        sd.line([(0, h - scrim_h + dy), (w, h - scrim_h + dy)], fill=(6, 6, 10, a))
    img.alpha_composite(scrim)

    # Render text + soft drop shadow strictly within central 76% width
    txt_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    ink = (243, 234, 216) if palette is None else (243, 234, 216)
    line_h = int(font_size * 1.32)
    y_start = int(h * 0.88) - (len(lines) - 1) * line_h // 2
    for idx, line in enumerate(lines):
        bbox = td.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        tx = max(int(w * 0.12), (w - tw) // 2)
        ty = y_start + idx * line_h
        td.text((tx + 2, ty + 2), line, font=font, fill=(0, 0, 0, int(alpha * 0.72)))
        td.text((tx, ty), line, font=font, fill=ink + (alpha,))
    img.alpha_composite(txt_layer)


# ---------------------------------------------------------------------------
# Deterministic Particle System & Film Assembler
# ---------------------------------------------------------------------------

class ParticleSystem:
    def __init__(self, width: int, height: int, count: int = 45, mode: str = "motes", seed: int = 42):
        self.w = width
        self.h = height
        self.mode = mode
        rng = random.Random(seed)
        self.items = [
            {
                "x": rng.uniform(0, width),
                "y": rng.uniform(0, height),
                "vx": rng.uniform(-18, 18),
                "vy": rng.uniform(-24, -8) if mode == "embers" else rng.uniform(12, 34) if mode == "leaves" else rng.uniform(-6, 6),
                "size": rng.uniform(2.0, 5.5) * (width / 1280.0),
                "phase": rng.uniform(0, 6.28),
            }
            for _ in range(count)
        ]

    def draw(self, img: Image.Image, time_sec: float, color: Tuple[int, int, int], alpha: int = 175) -> None:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for p in self.items:
            x = (p["x"] + p["vx"] * time_sec + math.sin(time_sec * 1.6 + p["phase"]) * 18.0) % self.w
            y = (p["y"] + p["vy"] * time_sec) % self.h
            r = p["size"]
            if self.mode == "leaves":
                d.ellipse([x - r * 1.7, y - r * 0.7, x + r * 1.7, y + r * 0.7], fill=color + (alpha,))
            else:
                d.ellipse([x - r, y - r, x + r, y + r], fill=color + (alpha,))
        img.alpha_composite(overlay)


class FilmAssembler:
    """Streams rendered PIL frames directly to FFmpeg with vignette and transitions."""

    def __init__(self, output_mp4: str, width: int = 1280, height: int = 692, fps: int = 24, crf: int = 20):
        self.output_mp4 = output_mp4
        self.w = width
        self.h = height
        self.fps = fps
        self.crf = crf
        self._vignette = self._build_vignette()
        self._proc: Optional[subprocess.Popen] = None

    def _build_vignette(self) -> Image.Image:
        if HAS_NUMPY:
            yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
            nx = (xx / self.w - 0.5) * 2.0
            ny = (yy / self.h - 0.5) * 2.0
            dist = np.clip(np.sqrt(nx * nx + ny * ny), 0.0, 1.4)
            alpha = np.clip((dist - 0.65) * 115.0, 0, 88).astype(np.uint8)
            rgba = np.zeros((self.h, self.w, 4), dtype=np.uint8)
            rgba[:, :, 3] = alpha
            return Image.fromarray(rgba, mode="RGBA")
        return Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))

    def __enter__(self) -> "FilmAssembler":
        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{self.w}x{self.h}", "-pix_fmt", "rgb24", "-r", str(self.fps),
            "-i", "-",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
            "-pix_fmt", "yuv420p", "-crf", str(self.crf), "-preset", "medium",
            self.output_mp4,
        ]
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        return self

    def write_frame(self, img: Image.Image, fade_color: Optional[Tuple[int, int, int]] = None, fade_amount: float = 0.0) -> None:
        frame = img.convert("RGBA") if img.mode != "RGBA" else img.copy()
        if frame.size != (self.w, self.h):
            frame = frame.resize((self.w, self.h), Image.Resampling.LANCZOS)
        frame.alpha_composite(self._vignette)
        if fade_color is not None and fade_amount > 0.001:
            a = int(max(0.0, min(1.0, fade_amount)) * 255)
            frame.alpha_composite(Image.new("RGBA", (self.w, self.h), fade_color + (a,)))
        rgb = frame.convert("RGB")
        assert self._proc is not None and self._proc.stdin is not None
        self._proc.stdin.write(rgb.tobytes())

    @staticmethod
    def cross_dissolve(img_a: Image.Image, img_b: Image.Image, t: float) -> Image.Image:
        return Image.blend(img_a.convert("RGBA"), img_b.convert("RGBA"), max(0.0, min(1.0, t)))

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._proc is not None:
            if self._proc.stdin:
                self._proc.stdin.close()
                self._proc.stdin = None
            err = self._proc.stderr.read() if self._proc.stderr else b""
            self._proc.wait()
            if self._proc.returncode != 0 and exc_type is None:
                raise RuntimeError(f"FFmpeg encoding failed: {err.decode('utf-8', errors='replace')}")
