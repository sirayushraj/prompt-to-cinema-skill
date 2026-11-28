#!/usr/bin/env python3
"""
line_art_engine.py — Thin Ink-on-Paper Procedural Animation Engine (v24.0)
Inspired by JDhruv14/line-art-animation:
  - Everything drawn with a single expressive pen on textured warm paper
  - Open-stroke limbs (two curved pen lines filled with paper tone, never rigid tubes)
  - Planted-foot GaitSolver (walk / shuffle / run) so stance feet never slide
  - Secondary spring/pendulum physics for scarves, sleeves, coat hems, and lanterns
  - Continuous Day/Night Cycle palette(tau) transitioning Dawn -> Day -> Sunset -> Indigo Night
  - Zero AI image generation; 100% deterministic Pillow + NumPy rendering.
"""
from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw

from motion_engine import clamp, min_jerk, trim_polyline


# ---------------------------------------------------------------------------
# 1. Continuous Day / Night Palette (tau in [0.0, 1.0])
# ---------------------------------------------------------------------------

def _lerp_rgb(a: Tuple[int, int, int], b: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    u = clamp(t, 0.0, 1.0)
    return (
        int(round(a[0] + (b[0] - a[0]) * u)),
        int(round(a[1] + (b[1] - a[1]) * u)),
        int(round(a[2] + (b[2] - a[2]) * u)),
    )


def daynight_palette(tau: float) -> Dict[str, object]:
    """
    Returns continuous time-of-day colors for tau in [0, 1]:
      0.00 = Warm Paper Day
      0.45 = Golden Sunset
      0.75 = Deep Indigo Night (pale ink + warm amber windows/lamps)
      1.00 = Back to Dawn Paper
    """
    tau = tau % 1.0
    stops = [
        (0.00, (246, 241, 231), (28, 30, 36), (196, 78, 46), (255, 224, 150), 0.0),   # Warm Paper Day
        (0.45, (242, 219, 194), (38, 30, 34), (210, 82, 42), (255, 198, 108), 0.35),  # Golden Sunset
        (0.72, (26, 33, 56),    (228, 224, 214), (235, 158, 72), (255, 206, 112), 1.0), # Indigo Night
        (0.92, (42, 49, 76),    (220, 218, 210), (224, 128, 72), (255, 202, 118), 0.75), # Pre-Dawn
        (1.00, (246, 241, 231), (28, 30, 36), (196, 78, 46), (255, 224, 150), 0.0),
    ]
    for i in range(len(stops) - 1):
        t0, p0, i0, a0, l0, n0 = stops[i]
        t1, p1, i1, a1, l1, n1 = stops[i + 1]
        if t0 <= tau <= t1:
            f = (tau - t0) / max(1e-5, t1 - t0)
            return {
                "paper": _lerp_rgb(p0, p1, f),
                "ink": _lerp_rgb(i0, i1, f),
                "accent": _lerp_rgb(a0, a1, f),
                "lamp": _lerp_rgb(l0, l1, f),
                "night_factor": n0 + (n1 - n0) * f,
            }
    return {
        "paper": (246, 241, 231),
        "ink": (28, 30, 36),
        "accent": (196, 78, 46),
        "lamp": (255, 224, 150),
        "night_factor": 0.0,
    }


def make_paper_canvas(w: int, h: int, paper_rgb: Tuple[int, int, int], seed: int = 7) -> Image.Image:
    """Create subtly textured paper canvas (warm archival grain, zero flat digital plastic)."""
    rng = np.random.default_rng(seed)
    base = np.zeros((h, w, 4), dtype=np.uint8)
    base[:, :, 0] = paper_rgb[0]
    base[:, :, 1] = paper_rgb[1]
    base[:, :, 2] = paper_rgb[2]
    base[:, :, 3] = 255
    grain = rng.integers(-6, 7, size=(h, w, 1), dtype=np.int16)
    rgb = np.clip(base[:, :, :3].astype(np.int16) + grain, 0, 255).astype(np.uint8)
    base[:, :, :3] = rgb
    return Image.fromarray(base, mode="RGBA")


# ---------------------------------------------------------------------------
# 2. Organic Ink Strokes & Open-Stroke Limbs (Never Ruler-Straight)
# ---------------------------------------------------------------------------

def organic_curve(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    bow: float = 3.0,
    steps: int = 12,
    wobble_phase: float = 0.0,
) -> List[Tuple[float, float]]:
    """Generate a slightly bowed, hand-drawn ink curve between p0 and p1."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = max(1e-4, math.hypot(dx, dy))
    nx, ny = -dy / length, dx / length
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        u = i / steps
        arch = math.sin(u * math.pi) * bow
        micro = math.sin(u * 9.0 + wobble_phase) * 0.65
        x = p0[0] + dx * u + nx * (arch + micro)
        y = p0[1] + dy * u + ny * (arch + micro)
        pts.append((x, y))
    return pts


def draw_ink_polyline(
    draw: ImageDraw.ImageDraw,
    pts: Sequence[Tuple[float, float]],
    ink_rgba: Tuple[int, int, int, int],
    width: int = 3,
    progress: float = 1.0,
) -> None:
    """Draw a hand-inked polyline with optional progressive draw-on (0..1)."""
    vis = trim_polyline(pts, progress) if progress < 0.999 else list(pts)
    if len(vis) < 2:
        return
    draw.line(vis, fill=ink_rgba, width=width, joint="curve")


def draw_open_limb(
    draw: ImageDraw.ImageDraw,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    half_width: float,
    paper_rgba: Tuple[int, int, int, int],
    ink_rgba: Tuple[int, int, int, int],
    pen_w: int = 3,
    bow: float = 2.5,
) -> None:
    """
    Signature JDhruv14/line-art-animation open-stroke limb:
    Paper-filled band between two curved pen lines that stay open at the joints.
    """
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = max(1e-4, math.hypot(dx, dy))
    nx, ny = -dy / length, dx / length

    side_a = organic_curve(
        (p0[0] + nx * half_width, p0[1] + ny * half_width),
        (p1[0] + nx * half_width * 0.85, p1[1] + ny * half_width * 0.85),
        bow=bow,
        steps=8,
    )
    side_b = organic_curve(
        (p0[0] - nx * half_width, p0[1] - ny * half_width),
        (p1[0] - nx * half_width * 0.85, p1[1] - ny * half_width * 0.85),
        bow=bow,
        steps=8,
    )
    poly = side_a + list(reversed(side_b))
    draw.polygon(poly, fill=paper_rgba)
    draw.line(side_a, fill=ink_rgba, width=pen_w, joint="curve")
    draw.line(side_b, fill=ink_rgba, width=pen_w, joint="curve")


# ---------------------------------------------------------------------------
# 3. Planted-Foot Gait Solver & Pendulum Scarf Physics
# ---------------------------------------------------------------------------

class GaitSolver:
    """
    Planted-foot walk/run solver (JDhruv14/line-art-animation).
    Stance foot stays grounded while hips advance at exact `speed * scale` px/sec.
    """

    PRESETS = {
        "walk": {"period": 0.92, "stride": 38.0, "lift": 12.0, "bob": 3.5, "arm_swing": 0.55},
        "shuffle": {"period": 1.15, "stride": 24.0, "lift": 6.0, "bob": 2.0, "arm_swing": 0.30},
        "run": {"period": 0.58, "stride": 54.0, "lift": 22.0, "bob": 7.0, "arm_swing": 0.95},
    }

    def __init__(self, kind: str = "walk"):
        cfg = self.PRESETS.get(kind, self.PRESETS["walk"])
        self.period = cfg["period"]
        self.stride = cfg["stride"]
        self.lift = cfg["lift"]
        self.bob = cfg["bob"]
        self.arm_swing = cfg["arm_swing"]
        # Speed matches 2 strides per full cycle so stance foot stays planted
        self.speed = (2.0 * self.stride) / self.period

    def foot_offset(self, phase: float) -> Tuple[float, float]:
        """Returns (dx, dy) relative to hip x and ground y (dy <= 0)."""
        p = phase % 1.0
        if p < 0.5:
            # Stance phase: linear ground contact from +stride/2 to -stride/2
            u = p / 0.5
            dx = (0.5 - u) * self.stride
            dy = 0.0
        else:
            # Swing phase: smooth min-jerk forward arc
            u = (p - 0.5) / 0.5
            dx = (-0.5 + min_jerk(u)) * self.stride
            dy = -math.sin(u * math.pi) * self.lift
        return (dx, dy)


def draw_ink_walker(
    draw: ImageDraw.ImageDraw,
    x: float,
    ground_y: float,
    t: float,
    scale: float = 1.6,
    facing: int = 1,
    kind: str = "walk",
    paper_rgb: Tuple[int, int, int] = (246, 241, 231),
    ink_rgb: Tuple[int, int, int] = (28, 30, 36),
    accent_rgb: Tuple[int, int, int] = (196, 78, 46),
    wind: float = 1.0,
) -> None:
    """Draw an expressive thin-ink walking figure with open-stroke limbs and trailing scarf."""
    gait = GaitSolver(kind)
    phase = (t / gait.period) % 1.0
    bob = -abs(math.sin(phase * math.tau)) * gait.bob * scale

    paper = (*paper_rgb, 255)
    ink = (*ink_rgb, 255)
    accent = (*accent_rgb, 255)
    pen = max(2, int(round(2.1 * scale)))

    hip_y = ground_y - 46.0 * scale + bob
    shoulder_y = hip_y - 30.0 * scale
    head_y = shoulder_y - 14.0 * scale

    # Feet via planted gait solver
    lf_dx, lf_dy = gait.foot_offset(phase)
    rf_dx, rf_dy = gait.foot_offset(phase + 0.5)
    l_foot = (x + facing * lf_dx * scale, ground_y + lf_dy * scale)
    r_foot = (x + facing * rf_dx * scale, ground_y + rf_dy * scale)

    # Subtle ground shadow
    draw.ellipse(
        (x - 24 * scale, ground_y - 3 * scale, x + 24 * scale, ground_y + 4 * scale),
        fill=(ink_rgb[0], ink_rgb[1], ink_rgb[2], 32),
    )

    # Back leg (open-stroke limb)
    r_knee = ((x + r_foot[0]) * 0.5 + facing * 5 * scale, (hip_y + r_foot[1]) * 0.5)
    draw_open_limb(draw, (x, hip_y), r_knee, 4.2 * scale, paper, ink, pen_w=pen)
    draw_open_limb(draw, r_knee, r_foot, 3.6 * scale, paper, ink, pen_w=pen)

    # Back arm
    arm_a = math.sin(phase * math.tau) * gait.arm_swing
    b_hand = (x - facing * math.sin(arm_a) * 26 * scale, shoulder_y + 26 * scale)
    draw_open_limb(draw, (x, shoulder_y + 2 * scale), b_hand, 3.2 * scale, paper, ink, pen_w=pen)

    # Front leg
    l_knee = ((x + l_foot[0]) * 0.5 + facing * 6 * scale, (hip_y + l_foot[1]) * 0.5)
    draw_open_limb(draw, (x, hip_y), l_knee, 4.4 * scale, paper, ink, pen_w=pen)
    draw_open_limb(draw, l_knee, l_foot, 3.7 * scale, paper, ink, pen_w=pen)

    # Coat / torso (opens slightly with stride per JDhruv14 clothes-around-skeleton rule)
    stride_open = abs(lf_dx - rf_dx) * 0.14 * scale
    coat_poly = [
        (x - 10 * scale, shoulder_y),
        (x + 11 * scale, shoulder_y),
        (x + (14 + stride_open) * scale, hip_y + 12 * scale),
        (x - (14 + stride_open) * scale, hip_y + 12 * scale),
    ]
    draw.polygon(coat_poly, fill=paper)
    draw.line(coat_poly + [coat_poly[0]], fill=ink, width=pen, joint="curve")

    # Swinging scarf (pendulum secondary motion in accent ink)
    scarf_pts = []
    for k in range(7):
        u = k / 6.0
        sx = x - facing * (6 + u * 34 * wind) * scale
        sy = shoulder_y + 2 * scale + math.sin(t * 5.2 - u * 3.1) * (4.5 * u) * scale + u * 6 * scale
        scarf_pts.append((sx, sy))
    draw.line(scarf_pts, fill=accent, width=max(3, int(round(5.0 * scale))), joint="curve")

    # Head
    hr = 10.5 * scale
    draw.ellipse((x - hr, head_y - hr, x + hr, head_y + hr), fill=paper, outline=ink, width=pen)
    # Minimal expressive eye dot
    ex = x + facing * 4.5 * scale
    ey = head_y - 1.0 * scale
    draw.ellipse((ex - 1.6 * scale, ey - 1.6 * scale, ex + 1.6 * scale, ey + 1.6 * scale), fill=ink)

    # Front arm
    f_hand = (x + facing * math.sin(arm_a) * 26 * scale, shoulder_y + 26 * scale)
    draw_open_limb(draw, (x, shoulder_y + 3 * scale), f_hand, 3.3 * scale, paper, ink, pen_w=pen)


def draw_ink_street_backdrop(
    canvas: Image.Image,
    t: float,
    ground_y: float,
    pal: Dict[str, object],
    draw_progress: float = 1.0,
) -> None:
    """Draw a hand-inked living architectural street with streetlamp & warm glowing night windows."""
    w, h = canvas.size
    d = ImageDraw.Draw(canvas)
    ink = (*pal["ink"], 220)  # type: ignore
    ink_soft = (*pal["ink"], 115)  # type: ignore
    lamp = pal["lamp"]  # type: ignore
    nf = float(pal["night_factor"])

    # Ground line (progressive ink draw-on)
    ground_pts = organic_curve((w * 0.06, ground_y), (w * 0.94, ground_y), bow=2.2, steps=18)
    draw_ink_polyline(d, ground_pts, ink, width=3, progress=draw_progress)

    # Minimalist ink buildings (architectural silhouettes)
    buildings = [
        (int(w * 0.08), int(ground_y - 210), int(w * 0.28), int(ground_y)),
        (int(w * 0.30), int(ground_y - 290), int(w * 0.56), int(ground_y)),
        (int(w * 0.62), int(ground_y - 240), int(w * 0.88), int(ground_y)),
    ]
    for bi, (x0, y0, x1, y1) in enumerate(buildings):
        outline = [(x0, y1), (x0, y0), (x1, y0), (x1, y1)]
        draw_ink_polyline(d, outline, ink_soft, width=2, progress=clamp(draw_progress * 1.15 - bi * 0.08))
        # Warm glowing windows fade in as night_factor rises
        cols = 2
        rows = 3
        bw = (x1 - x0) / (cols + 1)
        bh = (y1 - y0 - 30) / (rows + 1)
        for r in range(rows):
            for c in range(cols):
                wx = int(x0 + (c + 1) * bw - 14)
                wy = int(y0 + (r + 1) * bh - 16)
                if nf > 0.12 and ((bi + r + c) % 2 == 0):
                    win_alpha = int(clamp(nf * 220, 0, 230))
                    d.rectangle((wx, wy, wx + 28, wy + 34), fill=(lamp[0], lamp[1], lamp[2], win_alpha))
                d.rectangle((wx, wy, wx + 28, wy + 34), outline=ink_soft, width=2)

    # Streetlamp with gentle wind-sway lantern & warm night halo
    lx = int(w * 0.78)
    ltop = int(ground_y - 265)
    pole = organic_curve((lx, ground_y), (lx, ltop), bow=3.0, steps=10)
    draw_ink_polyline(d, pole, ink, width=3, progress=draw_progress)
    arm = organic_curve((lx, ltop), (lx - 44, ltop + 8), bow=-5.0, steps=6)
    draw_ink_polyline(d, arm, ink, width=3, progress=draw_progress)

    sway = math.sin(t * 2.4) * 5.0
    lan_x = lx - 44 + sway
    lan_y = ltop + 26
    if nf > 0.08:
        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for rad, mult in [(95, 0.12), (58, 0.22), (28, 0.38)]:
            a = int(clamp(nf * mult * 255, 0, 255))
            gd.ellipse((lan_x - rad, lan_y - rad, lan_x + rad, lan_y + rad), fill=(lamp[0], lamp[1], lamp[2], a))
        canvas.alpha_composite(glow)
    d.line([(lx - 44, ltop + 8), (lan_x, lan_y - 8)], fill=ink, width=2)
    d.rounded_rectangle((lan_x - 8, lan_y - 8, lan_x + 8, lan_y + 10), radius=3, outline=ink, width=2)


if __name__ == "__main__":
    p = daynight_palette(0.72)
    print("line_art_engine.py v24.0 self-test: night palette =", p)
