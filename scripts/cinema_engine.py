#!/usr/bin/env python3
"""
cinema_engine.py - Universal 60fps 2D Painterly & Articulated Character Cinema Engine (v2.0).

Zero AI image generation. 100% deterministic code-driven cinema:
  - 60 fps smooth motion with cubic/expo easing, handheld drift, impact shake, Dutch tilt
  - 2x Supersampled Anti-Aliasing (SSAA) for crisp cel-shaded ink lines
  - Full articulated CharacterRig with locked visual consistency, 6 facings, 9 poses,
    9 facial emotions, natural eye blinking, cloth/hair secondary physics, and 60fps lip-sync
  - 7 lighting palettes, 7 environment builders, 6 foreground framing vignettes, volumetric
    god rays, weather particles, Gaussian bloom/halation, and foreground bokeh depth-of-field
  - Direct FFmpeg RGB24 frame piping (H.264 High Profile, yuv420p, bt709)
"""

import math
import random
import subprocess
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter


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
# Curated Cinema Palettes (7 Moods)
# ---------------------------------------------------------------------------

@dataclass
class Palette:
    sky_top: Tuple[int, int, int]
    sky_horizon: Tuple[int, int, int]
    mist: Tuple[int, int, int]
    shadow: Tuple[int, int, int]
    rim_light: Tuple[int, int, int]
    accent_glow: Tuple[int, int, int]
    ink: Tuple[int, int, int] = (28, 26, 30)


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
    "rainy_melancholy": Palette(
        sky_top=hex_to_rgb("#1b2638"),
        sky_horizon=hex_to_rgb("#4b5f73"),
        mist=hex_to_rgb("#8ca2b5"),
        shadow=hex_to_rgb("#141b26"),
        rim_light=hex_to_rgb("#c7e4ff"),
        accent_glow=hex_to_rgb("#f7c56e"),
    ),
    "crimson_tension": Palette(
        sky_top=hex_to_rgb("#1a0b12"),
        sky_horizon=hex_to_rgb("#6e1d2a"),
        mist=hex_to_rgb("#9e3d47"),
        shadow=hex_to_rgb("#14090d"),
        rim_light=hex_to_rgb("#ffb4a2"),
        accent_glow=hex_to_rgb("#ff4d4d"),
    ),
}


# ---------------------------------------------------------------------------
# Virtual Cinema Camera
# ---------------------------------------------------------------------------

class Camera:
    """2.5D cinema camera with parallax depth, easing, drift, shake, and Dutch tilt."""

    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        self.x = 0.0
        self.y = 0.0
        self.zoom = 1.0
        self.tilt_deg = 0.0

    def configure_for_shot(
        self,
        t: float,
        move: str,
        angle: str,
        zoom_range: Optional[Tuple[float, float]] = None,
        is_twist: bool = False,
    ) -> None:
        e = ease_in_out_cubic(t)
        z0, z1 = zoom_range if zoom_range else (1.0, 1.06)
        self.x, self.y, self.zoom, self.tilt_deg = 0.0, 0.0, lerp(z0, z1, e), 0.0

        if move == "slow_push_in":
            self.zoom = lerp(z0, max(z1, z0 + 0.12), e)
        elif move == "slow_pull_out":
            self.zoom = lerp(max(z0, z1 + 0.12), z1, e)
        elif move == "pan_right":
            self.x = lerp(-self.w * 0.06, self.w * 0.06, e)
        elif move == "pan_left":
            self.x = lerp(self.w * 0.06, -self.w * 0.06, e)
        elif move == "tilt_up":
            self.y = lerp(self.h * 0.05, -self.h * 0.06, e)
        elif move == "tilt_down":
            self.y = lerp(-self.h * 0.05, self.h * 0.05, e)
        elif move == "parallax_orbit":
            self.x = math.sin(e * math.pi) * self.w * 0.07
            self.zoom = lerp(1.0, 1.08, e)
        elif move == "whip_pan":
            self.x = lerp(-self.w * 0.16, self.w * 0.04, ease_out_expo(t))
        elif move == "handheld_drift":
            self.x = 5.0 * math.sin(t * 6.28 * 0.8)
            self.y = 3.5 * math.cos(t * 6.28 * 0.6)
        elif move == "impact_shake":
            decay = math.exp(-6.5 * t)
            self.x = 14.0 * decay * math.sin(t * 75.0)
            self.y = 10.0 * decay * math.cos(t * 61.0)
        elif move == "rack_focus":
            self.zoom = lerp(1.0, 1.05, e)

        if angle == "dutch_tilt":
            self.tilt_deg = 6.5
        elif is_twist:
            self.tilt_deg = 3.0 * math.sin(t * math.pi)

        # Always add subtle living micro-breath unless locked_still
        if move != "locked_still":
            self.x += 1.8 * math.sin(t * 4.2)
            self.y += 1.2 * math.cos(t * 3.1)

    def project(self, wx: float, wy: float, depth: float = 1.0) -> Tuple[float, float]:
        cx, cy = self.w * 0.5, self.h * 0.5
        scale = 1.0 + (self.zoom - 1.0) * depth
        sx = cx + (wx - cx - self.x * depth) * scale
        sy = cy + (wy - cy - self.y * depth) * scale
        return (sx, sy)


# ---------------------------------------------------------------------------
# Articulated Character Rig (Consistent Identity + Emotions + 60fps Lip-Sync)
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
) -> None:
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = max(1e-4, math.hypot(dx, dy))
    nx, ny = -dy / dist, dx / dist
    poly = [
        (p1[0] + nx * r1, p1[1] + ny * r1),
        (p2[0] + nx * r2, p2[1] + ny * r2),
        (p2[0] - nx * r2, p2[1] - ny * r2),
        (p1[0] - nx * r1, p1[1] - ny * r1),
    ]
    shadow_col = mix_rgb(base_color, palette.shadow, 0.45)
    draw.polygon(poly, fill=base_color + (255,))
    draw.ellipse([p1[0] - r1, p1[1] - r1, p1[0] + r1, p1[1] + r1], fill=base_color + (255,))
    draw.ellipse([p2[0] - r2, p2[1] - r2, p2[0] + r2, p2[1] + r2], fill=base_color + (255,))
    shadow_poly = [
        (p1[0], p1[1]),
        (p2[0], p2[1]),
        (p2[0] - nx * r2, p2[1] - ny * r2),
        (p1[0] - nx * r1, p1[1] - ny * r1),
    ]
    draw.polygon(shadow_poly, fill=shadow_col + (195,))
    draw.line(
        [(p1[0] + nx * (r1 * 0.86), p1[1] + ny * (r1 * 0.86)), (p2[0] + nx * (r2 * 0.86), p2[1] + ny * (r2 * 0.86))],
        fill=palette.rim_light + (215,),
        width=max(2, outline_width),
    )
    draw.line(poly + [poly[0]], fill=palette.ink + (255,), width=outline_width)


class CharacterRig:
    """
    Consistent articulated character rig supporting:
      - Locked visual identity (colors, proportions, signature prop)
      - 6 facings (front, 3/4 L/R, profile L/R, back)
      - 9 poses with smooth keyframe interpolation + breathing + cloth sway
      - 9 facial emotions + automatic eye blinking + 60fps audio lip-sync
    """

    POSE_ANGLES = {
        "standing":   {"torso": 0,   "head": 0,   "l_arm": 16,  "r_arm": -16, "l_leg": 4,   "r_leg": -4,  "pelvis_dy": 0.0},
        "walking":    {"torso": 5,   "head": -2,  "l_arm": 34,  "r_arm": -30, "l_leg": 26,  "r_leg": -22, "pelvis_dy": -0.02},
        "running":    {"torso": 16,  "head": -6,  "l_arm": 58,  "r_arm": -52, "l_leg": 44,  "r_leg": -38, "pelvis_dy": -0.05},
        "kneeling":   {"torso": 10,  "head": 8,   "l_arm": 24,  "r_arm": -14, "l_leg": 58,  "r_leg": -48, "pelvis_dy": 0.28},
        "looking_up": {"torso": -6,  "head": -18, "l_arm": 18,  "r_arm": -22, "l_leg": 5,   "r_leg": -5,  "pelvis_dy": 0.0},
        "reaching":   {"torso": 10,  "head": -4,  "l_arm": 22,  "r_arm": -95, "l_leg": 10,  "r_leg": -12, "pelvis_dy": 0.0},
        "turning":    {"torso": -8,  "head": 12,  "l_arm": 28,  "r_arm": -20, "l_leg": 8,   "r_leg": -10, "pelvis_dy": 0.0},
        "crouching":  {"torso": 22,  "head": 6,   "l_arm": 36,  "r_arm": -30, "l_leg": 46,  "r_leg": -42, "pelvis_dy": 0.22},
        "rising":     {"torso": -8,  "head": -14, "l_arm": 48,  "r_arm": -48, "l_leg": 12,  "r_leg": -12, "pelvis_dy": -0.14},
    }

    def __init__(self, char_spec: dict):
        self.id = char_spec["id"]
        self.name = char_spec["name"]
        self.archetype = char_spec.get("archetype", "human_adult")
        app = char_spec["appearance"]
        self.skin = hex_to_rgb(app["skin_hex"])
        self.hair = hex_to_rgb(app["hair_hex"])
        self.outfit_primary = hex_to_rgb(app["outfit_primary_hex"])
        self.outfit_accent = hex_to_rgb(app["outfit_accent_hex"])
        self.prop = app.get("signature_prop", "scarf")
        self.height_scale = float(app.get("height_scale", 1.0))

    def draw(
        self,
        img: Image.Image,
        anchor_xy: Tuple[float, float],
        scale_px: float,
        palette: Palette,
        time_sec: float,
        progress: float,
        facing: str = "three_quarter_right",
        emotion: str = "calm",
        pose_start: str = "standing",
        pose_end: str = "standing",
        mouth_open: float = 0.0,
    ) -> None:
        if self.archetype == "narrator_only":
            return

        draw = ImageDraw.Draw(img)
        h_unit = scale_px * self.height_scale * (0.76 if self.archetype == "human_child" else (1.35 if self.archetype == "giant_guardian" else 1.0))
        ow = max(2, int(h_unit * 0.011))

        p0 = self.POSE_ANGLES.get(pose_start, self.POSE_ANGLES["standing"])
        p1 = self.POSE_ANGLES.get(pose_end, self.POSE_ANGLES["standing"])
        e = ease_in_out_cubic(progress)

        # Continuous life: breathing + walking/running stride cycle
        breath = math.sin(time_sec * 2.1) * h_unit * 0.008
        stride = math.sin(time_sec * (7.5 if pose_end == "running" else 4.2)) if pose_end in ("walking", "running") else 0.0

        torso_deg = lerp(p0["torso"], p1["torso"], e)
        head_deg = lerp(p0["head"], p1["head"], e)
        l_arm_deg = lerp(p0["l_arm"], p1["l_arm"], e) + stride * 18.0
        r_arm_deg = lerp(p0["r_arm"], p1["r_arm"], e) - stride * 18.0
        l_leg_deg = lerp(p0["l_leg"], p1["l_leg"], e) - stride * 20.0
        r_leg_deg = lerp(p0["r_leg"], p1["r_leg"], e) + stride * 20.0
        pelvis_dy = lerp(p0["pelvis_dy"], p1["pelvis_dy"], e) * h_unit

        dir_sign = -1.0 if facing.endswith("_left") else 1.0
        is_profile = facing.startswith("profile")
        is_back = facing == "back"
        shoulder_spread = 0.06 if is_profile else (0.14 if self.archetype != "giant_guardian" else 0.24)

        ax, ay = anchor_xy
        pelvis = (ax, ay - h_unit * 0.44 + pelvis_dy + breath)
        torso_len = h_unit * 0.28
        t_rad = math.radians(torso_deg * dir_sign)
        chest = (pelvis[0] + math.sin(t_rad) * torso_len, pelvis[1] - math.cos(t_rad) * torso_len)
        head_r = h_unit * (0.115 if self.archetype == "human_child" else (0.095 if self.archetype == "giant_guardian" else 0.095))
        head_c = (chest[0] + math.sin(math.radians(head_deg * dir_sign)) * head_r * 0.5, chest[1] - head_r * 1.45)

        # Ground contact shadow
        sh_w = h_unit * 0.28
        sh_h = h_unit * 0.055
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.ellipse([ax - sh_w, ay - sh_h, ax + sh_w, ay + sh_h], fill=palette.shadow + (115,))
        img.alpha_composite(overlay)

        # Back-side limbs
        leg_len = h_unit * 0.42
        arm_len = h_unit * 0.31
        hip_l = (pelvis[0] - h_unit * 0.06, pelvis[1])
        hip_r = (pelvis[0] + h_unit * 0.06, pelvis[1])
        foot_l = (hip_l[0] + math.sin(math.radians(l_leg_deg)) * leg_len, min(ay, hip_l[1] + math.cos(math.radians(l_leg_deg)) * leg_len))
        foot_r = (hip_r[0] + math.sin(math.radians(r_leg_deg)) * leg_len, min(ay, hip_r[1] + math.cos(math.radians(r_leg_deg)) * leg_len))

        pants_col = mix_rgb(self.outfit_primary, palette.shadow, 0.35)
        limb_r = h_unit * (0.055 if self.archetype == "giant_guardian" else 0.036)
        draw_cel_limb(draw, hip_l, foot_l, limb_r, limb_r * 0.72, pants_col, palette, ow)
        draw_cel_limb(draw, hip_r, foot_r, limb_r, limb_r * 0.72, pants_col, palette, ow)

        # Flowing cloak / scarf behind body
        if self.prop in ("cloak", "scarf") or self.archetype == "traveler_cloaked":
            self._draw_cloth_tail(draw, chest, h_unit, time_sec, dir_sign, palette, ow)

        # Torso (tapered cel-shaded coat/armor)
        sh_l = (chest[0] - h_unit * shoulder_spread, chest[1])
        sh_r = (chest[0] + h_unit * shoulder_spread, chest[1])
        waist_w = h_unit * (0.13 if self.archetype == "giant_guardian" else 0.095)
        torso_poly = [
            sh_l,
            sh_r,
            (pelvis[0] + waist_w, pelvis[1] + h_unit * 0.06),
            (pelvis[0] - waist_w, pelvis[1] + h_unit * 0.06),
        ]
        draw.polygon(torso_poly, fill=self.outfit_primary + (255,))
        # Shadow half of torso
        torso_sh = [
            chest,
            sh_r if dir_sign < 0 else sh_l,
            (pelvis[0] - waist_w if dir_sign >= 0 else pelvis[0] + waist_w, pelvis[1] + h_unit * 0.06),
            (pelvis[0], pelvis[1] + h_unit * 0.06),
        ]
        draw.polygon(torso_sh, fill=mix_rgb(self.outfit_primary, palette.shadow, 0.45) + (190,))
        # Rim light edge on lit shoulder
        lit_sh = sh_r if dir_sign >= 0 else sh_l
        lit_hip = (pelvis[0] + waist_w, pelvis[1] + h_unit * 0.06) if dir_sign >= 0 else (pelvis[0] - waist_w, pelvis[1] + h_unit * 0.06)
        draw.line([lit_sh, lit_hip], fill=palette.rim_light + (220,), width=max(2, ow))
        draw.line(torso_poly + [torso_poly[0]], fill=palette.ink + (255,), width=ow)

        # Accent collar / glowing core (for giant_guardian)
        if self.archetype == "giant_guardian":
            cr = h_unit * 0.055
            ScenePainter.draw_glow(img, (chest[0], chest[1] + h_unit * 0.08), int(cr * 3.0), palette.accent_glow, 0.75)
            draw.ellipse([chest[0] - cr, chest[1] + h_unit * 0.08 - cr, chest[0] + cr, chest[1] + h_unit * 0.08 + cr], fill=palette.accent_glow + (255,), outline=palette.ink + (255,), width=ow)
        else:
            # Scarf/collar wrap
            col_r = h_unit * 0.055
            draw.ellipse([chest[0] - col_r * 1.4, chest[1] - col_r * 0.5, chest[0] + col_r * 1.4, chest[1] + col_r * 0.7], fill=self.outfit_accent + (255,), outline=palette.ink + (255,), width=ow)

        # Arms
        hand_l = (sh_l[0] - math.sin(math.radians(l_arm_deg)) * arm_len, sh_l[1] + math.cos(math.radians(l_arm_deg)) * arm_len)
        hand_r = (sh_r[0] - math.sin(math.radians(r_arm_deg)) * arm_len, sh_r[1] + math.cos(math.radians(r_arm_deg)) * arm_len)
        arm_r = limb_r * 0.82
        draw_cel_limb(draw, sh_l, hand_l, arm_r, arm_r * 0.7, self.outfit_primary, palette, ow)
        draw_cel_limb(draw, sh_r, hand_r, arm_r, arm_r * 0.7, self.outfit_primary, palette, ow)

        # Signature handheld prop (lantern / pocket_watch)
        if self.prop == "lantern":
            lx, ly = hand_r[0], hand_r[1] + h_unit * 0.08
            ScenePainter.draw_glow(img, (lx, ly), int(h_unit * 0.22), palette.accent_glow, 0.7)
            draw.rectangle([lx - h_unit * 0.025, ly - h_unit * 0.04, lx + h_unit * 0.025, ly + h_unit * 0.04], fill=palette.accent_glow + (255,), outline=palette.ink + (255,), width=ow)

        # Head + Hair + Expressive Face
        self._draw_head_and_face(img, draw, head_c, head_r, palette, time_sec, facing, emotion, mouth_open, ow)

    def _draw_cloth_tail(
        self,
        draw: ImageDraw.ImageDraw,
        chest: Tuple[float, float],
        h_unit: float,
        time_sec: float,
        dir_sign: float,
        palette: Palette,
        ow: int,
    ) -> None:
        pts_top = []
        pts_bot = []
        length = h_unit * (0.45 if self.prop == "cloak" else 0.34)
        for i in range(6):
            frac = i / 5.0
            sway = math.sin(time_sec * 3.6 - i * 0.75) * h_unit * 0.045 * frac
            px = chest[0] - dir_sign * frac * length
            py = chest[1] + frac * h_unit * 0.14 + sway
            w = h_unit * (0.04 + 0.05 * frac)
            pts_top.append((px, py - w * 0.4))
            pts_bot.append((px, py + w * 0.6))
        poly = pts_top + list(reversed(pts_bot))
        draw.polygon(poly, fill=self.outfit_accent + (240,))
        draw.line(pts_top, fill=palette.rim_light + (200,), width=max(1, ow - 1))
        draw.line(poly + [poly[0]], fill=palette.ink + (255,), width=ow)

    def _draw_head_and_face(
        self,
        img: Image.Image,
        draw: ImageDraw.ImageDraw,
        hc: Tuple[float, float],
        hr: float,
        palette: Palette,
        time_sec: float,
        facing: str,
        emotion: str,
        mouth_open: float,
        ow: int,
    ) -> None:
        hx, hy = hc
        # Base head oval
        head_box = [hx - hr * 0.92, hy - hr, hx + hr * 0.92, hy + hr]
        draw.ellipse(head_box, fill=self.skin + (255,))
        # Subtle chin/side cel shadow
        sh_col = mix_rgb(self.skin, palette.shadow, 0.32)
        draw.pieslice(head_box, 70, 210, fill=sh_col + (155,))
        # Rim light arc
        draw.arc(head_box, -60, 45, fill=palette.rim_light + (215,), width=max(2, ow))
        draw.ellipse(head_box, outline=palette.ink + (255,), width=ow)

        # Hair crown + swaying bangs
        hair_sway = math.sin(time_sec * 2.8) * hr * 0.08
        if self.archetype == "giant_guardian":
            # Moss clusters on head
            moss_col = (120, 168, 86)
            for ox, oy, mr in [(-0.55, -0.7, 0.42), (0.0, -0.85, 0.48), (0.55, -0.65, 0.38)]:
                draw.ellipse([hx + ox * hr - mr * hr, hy + oy * hr - mr * hr, hx + ox * hr + mr * hr, hy + oy * hr + mr * hr], fill=moss_col + (255,), outline=palette.ink + (255,), width=ow)
        else:
            hair_poly = [
                (hx - hr * 1.02, hy - hr * 0.05),
                (hx - hr * 0.98, hy - hr * 0.85),
                (hx - hr * 0.3, hy - hr * 1.18),
                (hx + hr * 0.4, hy - hr * 1.16),
                (hx + hr * 1.02, hy - hr * 0.72),
                (hx + hr * 1.05, hy + hr * 0.05),
                (hx + hr * 0.65, hy - hr * 0.45),
                (hx + hair_sway, hy - hr * 0.25),
                (hx - hr * 0.55, hy - hr * 0.45),
            ]
            draw.polygon(hair_poly, fill=self.hair + (255,))
            draw.line(hair_poly[:5], fill=palette.rim_light + (185,), width=max(2, ow))
            draw.line(hair_poly + [hair_poly[0]], fill=palette.ink + (255,), width=ow)

        if facing == "back":
            draw.ellipse([hx - hr * 0.95, hy - hr * 0.95, hx + hr * 0.95, hy + hr * 0.95], fill=self.hair + (255,), outline=palette.ink + (255,), width=ow)
            return

        # Horizontal face shift for 3/4 or profile views
        shift_map = {
            "front": 0.0,
            "three_quarter_right": 0.22,
            "three_quarter_left": -0.22,
            "profile_right": 0.48,
            "profile_left": -0.48,
        }
        fx = hx + shift_map.get(facing, 0.0) * hr
        eye_y = hy + hr * 0.02
        eye_sep = hr * (0.14 if facing.startswith("profile") else 0.34)
        eye_r = hr * 0.13

        # Natural eye blink every ~3.6 seconds (120ms blink)
        blink_cycle = (time_sec + (hash(self.id) % 10) * 0.37) % 3.6
        is_blinking = blink_cycle > 3.46

        eyes = [fx] if facing.startswith("profile") else [fx - eye_sep, fx + eye_sep]
        for idx, ex in enumerate(eyes):
            if is_blinking or emotion == "calm":
                draw.arc([ex - eye_r, eye_y - eye_r * 0.4, ex + eye_r, eye_y + eye_r * 0.5], 0, 180, fill=palette.ink + (255,), width=max(2, ow))
            else:
                ey_h = eye_r * (1.25 if emotion in ("shock", "awe", "fear") else (0.72 if emotion in ("anger", "determination") else 1.0))
                draw.ellipse([ex - eye_r, eye_y - ey_h, ex + eye_r, eye_y + ey_h], fill=(248, 248, 252, 255), outline=palette.ink + (255,), width=max(1, ow - 1))
                pr = eye_r * (0.45 if emotion == "shock" else 0.62)
                pupil_col = palette.accent_glow if self.archetype == "giant_guardian" else (30, 34, 48)
                draw.ellipse([ex - pr, eye_y - pr, ex + pr, eye_y + pr], fill=pupil_col + (255,))
                # Expressive specular eye catchlight
                draw.ellipse([ex - pr * 0.45, eye_y - pr * 0.55, ex - pr * 0.05, eye_y - pr * 0.15], fill=(255, 255, 255, 240))

            # Eyebrows expressing emotion
            brow_y = eye_y - eye_r * 1.45
            tilt = 0.0
            if emotion in ("anger", "determination"):
                tilt = (1 if idx == 0 else -1) * eye_r * 0.55
            elif emotion in ("sorrow", "fear"):
                tilt = (-1 if idx == 0 else 1) * eye_r * 0.50
            elif emotion in ("shock", "awe"):
                brow_y -= eye_r * 0.45
            draw.line([(ex - eye_r * 1.1, brow_y - tilt), (ex + eye_r * 1.1, brow_y + tilt)], fill=palette.ink + (255,), width=max(2, ow))

        # Mouth (emotion + real-time 60fps lip-sync openness!)
        my = hy + hr * 0.46
        mw = hr * 0.24
        if mouth_open > 0.08:
            mh = hr * (0.06 + 0.20 * min(1.0, mouth_open))
            draw.ellipse([fx - mw * 0.7, my - mh, fx + mw * 0.7, my + mh], fill=(115, 42, 48, 255), outline=palette.ink + (255,), width=max(1, ow - 1))
        elif emotion == "joy":
            draw.arc([fx - mw, my - mw * 0.5, fx + mw, my + mw * 0.6], 15, 165, fill=palette.ink + (255,), width=max(2, ow))
        elif emotion in ("sorrow", "fear"):
            draw.arc([fx - mw, my, fx + mw, my + mw * 0.8], 200, 340, fill=palette.ink + (255,), width=max(2, ow))
        elif emotion in ("shock", "awe"):
            draw.ellipse([fx - mw * 0.45, my - mw * 0.45, fx + mw * 0.45, my + mw * 0.45], fill=(90, 35, 42, 255), outline=palette.ink + (255,), width=max(1, ow - 1))
        else:
            draw.line([(fx - mw * 0.7, my), (fx + mw * 0.7, my)], fill=palette.ink + (255,), width=max(2, ow))


# ---------------------------------------------------------------------------
# Painterly 4-Layer Environment & Post-Processing Engine
# ---------------------------------------------------------------------------

class ScenePainter:
    """High-craft 4-layer painterly environment builder + filmic post-processing."""

    @staticmethod
    def draw_sky(width: int, height: int, palette: Palette, sun_pos: Optional[Tuple[float, float]] = None) -> Image.Image:
        y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
        top = np.array(palette.sky_top, dtype=np.float32)[None, None, :]
        hor = np.array(palette.sky_horizon, dtype=np.float32)[None, None, :]
        arr = top + (hor - top) * (y ** 0.82)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
        if sun_pos is not None:
            rad = int(min(width, height) * 0.28)
            ScenePainter.draw_glow(img, sun_pos, rad, palette.rim_light, intensity=0.58)
            ScenePainter.draw_glow(img, sun_pos, int(rad * 0.38), (255, 252, 240), intensity=0.78)
        return img

    @staticmethod
    def draw_glow(img: Image.Image, center: Tuple[float, float], radius: int, color: Tuple[int, int, int], intensity: float = 0.6) -> None:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        cx, cy = center
        for i in range(6, 0, -1):
            r = radius * (i / 6.0)
            alpha = int(255 * intensity * ((1.0 - (i - 1) / 6.0) ** 1.7) * 0.36)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (max(1, min(255, alpha)),))
        img.alpha_composite(overlay)

    @staticmethod
    def draw_painterly_clouds(img: Image.Image, palette: Palette, cam: Camera, time_sec: float, seed: int = 101) -> None:
        rng = random.Random(seed)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        w, h = img.size
        shadow_col = mix_rgb(palette.sky_top, palette.shadow, 0.32)
        lit_col = mix_rgb(palette.sky_horizon, palette.rim_light, 0.72)
        for _ in range(10):
            bx = (rng.uniform(-0.1, 1.1) * w + time_sec * rng.uniform(5.0, 14.0)) % (w * 1.25) - w * 0.12
            by = rng.uniform(0.10, 0.40) * h
            px, py = cam.project(bx, by, depth=0.16)
            sc = rng.uniform(0.8, 1.6) * (w / 1280.0)
            for p in range(rng.randint(6, 10)):
                ox = (p - 3.5) * 28 * sc + rng.uniform(-12, 12) * sc
                oy = rng.uniform(-14, 10) * sc
                rx = rng.uniform(34, 72) * sc
                ry = rng.uniform(14, 30) * sc
                d.ellipse([px + ox - rx, py + oy - ry + 6 * sc, px + ox + rx, py + oy + ry + 6 * sc], fill=shadow_col + (115,))
                d.ellipse([px + ox - rx, py + oy - ry, px + ox + rx, py + oy + ry], fill=lit_col + (180,))
        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(1.0, w / 640.0)))
        img.alpha_composite(overlay)

    @staticmethod
    def draw_environment(
        img: Image.Image,
        setting: str,
        palette: Palette,
        cam: Camera,
        time_sec: float,
        shot_scale: str,
        camera_angle: str,
        seed: int = 7,
    ) -> None:
        w, h = img.size
        draw = ImageDraw.Draw(img)
        rng = random.Random(seed)

        # Horizon line shifts by camera_angle (low_angle -> lower horizon, high/birds_eye -> higher horizon)
        horizon_map = {
            "eye_level": 0.66,
            "low_angle": 0.78,
            "worms_eye": 0.88,
            "high_angle": 0.42,
            "birds_eye": 0.22,
            "over_shoulder": 0.62,
            "dutch_tilt": 0.64,
        }
        hy_ratio = horizon_map.get(camera_angle, 0.66)

        if setting == "cloud_sky":
            ScenePainter.draw_painterly_clouds(img, palette, cam, time_sec * 2.2, seed + 5)
            return

        # Far ridge / skyline (Layer 2 with aerial perspective haze)
        for layer_idx, (y_off, amp, depth, haze) in enumerate([(hy_ratio - 0.08, 0.14, 0.25, 0.65), (hy_ratio, 0.09, 0.45, 0.42)]):
            col = mix_rgb(palette.shadow, palette.mist, haze)
            if setting == "rainy_city":
                for b in range(22):
                    bx = (b / 22.0) * w * 1.15 - w * 0.05
                    bw = rng.uniform(0.03, 0.07) * w
                    bh = rng.uniform(0.12, 0.36) * h * (0.75 if layer_idx == 0 else 1.0)
                    p0 = cam.project(bx, y_off * h - bh, depth=depth)
                    p1 = cam.project(bx + bw, h + 40, depth=depth)
                    draw.rectangle([p0[0], p0[1], p1[0], p1[1]], fill=col + (255,))
                    # Warm lit window grid
                    if layer_idx == 1:
                        for wy in range(int(p0[1] + 10), int(y_off * h - 10), max(10, int(h * 0.025))):
                            for wx in range(int(p0[0] + 6), int(p1[0] - 6), max(8, int(w * 0.012))):
                                if rng.random() > 0.62:
                                    draw.rectangle([wx, wy, wx + 4, wy + 5], fill=palette.accent_glow + (180,))
            else:
                pts = []
                p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
                for i in range(-40, w + 80, 18):
                    nx = i / max(1.0, float(w))
                    ridge = math.sin(nx * 5.2 + p1) * 0.55 + math.sin(nx * 12.1 + p2) * 0.28 + math.sin(nx * 25.0 + p3) * 0.12
                    pts.append(cam.project(float(i), y_off * h - ridge * amp * h, depth=depth))
                pts.extend([(w + 80, h + 80), (-80, h + 80)])
                draw.polygon(pts, fill=col + (255,))

        # Ground mist band separating far background from midground stage
        ScenePainter.draw_mist_band(img, palette, y_center_ratio=hy_ratio + 0.04, thickness_ratio=0.22, alpha_max=115)

        # Midground plane (water reflection for moonlit_lake / cliff_coast, forest floor otherwise)
        g_top = int(hy_ratio * h)
        ground_col = mix_rgb(palette.shadow, palette.sky_horizon, 0.22 if setting == "moonlit_lake" else 0.12)
        draw.rectangle([0, g_top, w, h], fill=ground_col + (255,))

        if setting in ("moonlit_lake", "cliff_coast"):
            # Shimmering water ripples
            for r_idx in range(28):
                ry = g_top + (r_idx / 28.0) * (h - g_top)
                rx = w * 0.5 + math.sin(time_sec * 1.8 + r_idx * 0.9) * w * 0.12
                rw = (0.04 + 0.16 * (r_idx / 28.0)) * w
                draw.line([(rx - rw, ry), (rx + rw, ry)], fill=palette.rim_light + (115,), width=max(1, int(h / 360)))

        # Volumetric god rays
        if setting in ("misty_forest", "ancient_ruins", "quiet_room"):
            ScenePainter.draw_god_rays(img, palette, (w * 0.78, -h * 0.08), count=5, alpha=34, seed=seed + 19)

    @staticmethod
    def draw_mist_band(img: Image.Image, palette: Palette, y_center_ratio: float = 0.70, thickness_ratio: float = 0.22, alpha_max: int = 115) -> None:
        w, h = img.size
        yc = int(y_center_ratio * h)
        half = max(1, int(thickness_ratio * h * 0.5))
        yy = np.arange(h, dtype=np.float32)
        dist = np.abs(yy - yc) / half
        falloff = np.where(dist < 1.0, np.cos(dist * (math.pi * 0.5)) ** 2, 0.0)
        alpha = (falloff * alpha_max).astype(np.uint8)
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = palette.mist
        rgba[:, :, 3] = alpha[:, None]
        img.alpha_composite(Image.fromarray(rgba, mode="RGBA"))

    @staticmethod
    def draw_god_rays(img: Image.Image, palette: Palette, origin: Tuple[float, float], count: int = 5, alpha: int = 34, seed: int = 33) -> None:
        rng = random.Random(seed)
        w, h = img.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        ox, oy = origin
        length = math.hypot(w, h) * 1.4
        for i in range(count):
            ang = math.radians(118.0 + (i - (count - 1) * 0.5) * 9.0 + rng.uniform(-2.5, 2.5))
            hw = math.radians(rng.uniform(2.2, 4.8))
            p1 = (ox + math.cos(ang - hw) * length, oy + math.sin(ang - hw) * length)
            p2 = (ox + math.cos(ang + hw) * length, oy + math.sin(ang + hw) * length)
            d.polygon([(ox, oy), p1, p2], fill=palette.rim_light + (alpha,))
        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(2.0, w / 280.0)))
        img.alpha_composite(overlay)

    @staticmethod
    def draw_foreground_frame(img: Image.Image, style: str, palette: Palette, cam: Camera, time_sec: float, seed: int = 88) -> None:
        if style == "none":
            return
        w, h = img.size
        fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(fg)
        rng = random.Random(seed)
        sil = mix_rgb(palette.shadow, (10, 12, 14), 0.62)
        rim = mix_rgb(palette.shadow, palette.rim_light, 0.38)

        if style in ("forest_trunks", "overhanging_vines"):
            for tx in [0.03, 0.11, 0.89, 0.97]:
                tw = rng.uniform(28, 52) * (w / 1280.0)
                pt = cam.project(tx * w, -40, depth=1.38)
                pb = cam.project(tx * w, h + 40, depth=1.38)
                draw.polygon([(pt[0] - tw * 0.45, pt[1]), (pt[0] + tw * 0.45, pt[1]), (pb[0] + tw * 0.6, pb[1]), (pb[0] - tw * 0.6, pb[1])], fill=sil + (250,))
                side = 1 if tx < 0.5 else -1
                draw.line([(pt[0] + side * tw * 0.45, pt[1]), (pb[0] + side * tw * 0.58, pb[1])], fill=rim + (190,), width=max(2, int(w / 600)))
            for i in range(12):
                vx = rng.uniform(0.05, 0.95) * w
                vlen = rng.uniform(0.10, 0.24) * h
                sway = math.sin(time_sec * 1.9 + i) * 12.0 * (w / 1280.0)
                p0 = cam.project(vx, -10, depth=1.42)
                p1 = cam.project(vx + sway, vlen, depth=1.42)
                draw.line([p0, p1], fill=sil + (235,), width=max(2, int(w / 480)))
        elif style == "window_mullions":
            bar = max(14, int(w * 0.018))
            draw.rectangle([0, 0, w, bar], fill=sil + (245,))
            draw.rectangle([0, h - bar * 2, w, h], fill=sil + (245,))
            draw.rectangle([int(w * 0.22), 0, int(w * 0.22) + bar, h], fill=sil + (235,))
            draw.rectangle([int(w * 0.78), 0, int(w * 0.78) + bar, h], fill=sil + (235,))
        elif style == "reeds_grass":
            for i in range(28):
                gx = rng.uniform(0.0, 1.0) * w
                gh = rng.uniform(0.10, 0.24) * h
                sway = math.sin(time_sec * 2.4 + i * 0.6) * 14.0 * (w / 1280.0)
                p0 = cam.project(gx, h + 10, depth=1.42)
                p1 = cam.project(gx + sway, h - gh, depth=1.42)
                draw.line([p0, p1], fill=sil + (235,), width=max(3, int(w / 320)))
        elif style in ("archway", "rooftop_parapet"):
            draw.rectangle([0, 0, int(w * 0.09), h], fill=sil + (245,))
            draw.rectangle([int(w * 0.91), 0, w, h], fill=sil + (245,))
            if style == "rooftop_parapet":
                draw.rectangle([0, int(h * 0.86), w, h], fill=sil + (248,))

        # Subtle foreground optical depth-of-field bokeh blur
        fg = fg.filter(ImageFilter.GaussianBlur(radius=max(1.2, w / 720.0)))
        img.alpha_composite(fg)

    @staticmethod
    def apply_filmic_bloom(img: Image.Image, strength: float = 0.22) -> Image.Image:
        """Subtle cinema highlight halation / bloom."""
        rgb = img.convert("RGB")
        arr = np.asarray(rgb, dtype=np.float32)
        bright = np.clip((arr - 185.0) * 3.0, 0.0, 255.0).astype(np.uint8)
        glow = Image.fromarray(bright, mode="RGB").filter(ImageFilter.GaussianBlur(radius=max(4.0, img.width / 120.0)))
        blended = ImageChops.screen(rgb, Image.blend(Image.new("RGB", rgb.size, (0, 0, 0)), glow, strength))
        return blended.convert("RGBA")


# ---------------------------------------------------------------------------
# Deterministic Weather & Particle System
# ---------------------------------------------------------------------------

class ParticleSystem:
    def __init__(self, width: int, height: int, count: int = 55, mode: str = "clear_motes", seed: int = 42):
        self.w, self.h, self.mode = width, height, mode
        rng = random.Random(seed)
        self.items = [
            {
                "x": rng.uniform(0, width),
                "y": rng.uniform(0, height),
                "vx": -140.0 if mode == "wind_streaks" else (rng.uniform(-45, -18) if mode == "rain" else rng.uniform(-16, 16)),
                "vy": rng.uniform(360, 520) if mode == "rain" else (rng.uniform(-28, -10) if mode == "embers" else rng.uniform(14, 38) if mode in ("falling_leaves", "snow") else rng.uniform(-6, 6)),
                "size": rng.uniform(2.0, 5.5) * (width / 1280.0),
                "phase": rng.uniform(0, 6.28),
            }
            for _ in range(count)
        ]

    def draw(self, img: Image.Image, time_sec: float, color: Tuple[int, int, int], alpha: int = 175) -> None:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for p in self.items:
            x = (p["x"] + p["vx"] * time_sec + math.sin(time_sec * 1.7 + p["phase"]) * (4.0 if self.mode == "rain" else 18.0)) % self.w
            y = (p["y"] + p["vy"] * time_sec) % self.h
            r = p["size"]
            if self.mode == "rain":
                d.line([(x, y), (x - 4, y + r * 5.5)], fill=color + (alpha,), width=max(1, int(r * 0.45)))
            elif self.mode == "wind_streaks":
                d.line([(x, y), (x + r * 14.0, y)], fill=color + (min(255, alpha // 2),), width=max(1, int(r * 0.4)))
            elif self.mode == "falling_leaves":
                d.ellipse([x - r * 1.7, y - r * 0.7, x + r * 1.7, y + r * 0.7], fill=color + (alpha,))
            else:
                d.ellipse([x - r, y - r, x + r, y + r], fill=color + (alpha,))
        img.alpha_composite(overlay)


# ---------------------------------------------------------------------------
# Film Assembler & Direct 60fps FFmpeg Pipe
# ---------------------------------------------------------------------------

class FilmAssembler:
    """Streams rendered PIL frames directly to FFmpeg with cinema vignette & transitions."""

    def __init__(self, output_mp4: str, width: int = 1280, height: int = 692, fps: int = 60, crf: int = 20):
        self.output_mp4 = output_mp4
        self.w, self.h, self.fps, self.crf = width, height, fps, crf
        self._vignette = self._build_vignette()
        self._proc: Optional[subprocess.Popen] = None

    def _build_vignette(self) -> Image.Image:
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        nx = (xx / self.w - 0.5) * 2.0
        ny = (yy / self.h - 0.5) * 2.0
        dist = np.clip(np.sqrt(nx * nx + ny * ny), 0.0, 1.45)
        alpha = np.clip((dist - 0.65) * 115.0, 0, 92).astype(np.uint8)
        rgba = np.zeros((self.h, self.w, 4), dtype=np.uint8)
        rgba[:, :, 3] = alpha
        return Image.fromarray(rgba, mode="RGBA")

    def __enter__(self) -> "FilmAssembler":
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{self.w}x{self.h}", "-pix_fmt", "rgb24", "-r", str(self.fps),
            "-i", "-",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-crf", str(self.crf), "-preset", "medium",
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

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._proc is not None:
            if self._proc.stdin:
                self._proc.stdin.close()
                self._proc.stdin = None
            err = self._proc.stderr.read() if self._proc.stderr else b""
            self._proc.wait()
            if self._proc.returncode != 0 and exc_type is None:
                raise RuntimeError(f"FFmpeg encoding failed: {err.decode('utf-8', errors='replace')}")
