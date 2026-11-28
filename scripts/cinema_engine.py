#!/usr/bin/env python3
"""
cinema_engine.py - v5.0 "True Film Director" 60fps Cinema Engine.

Fixes every film-critic & continuity flaw from v4.0:
  1. SPATIAL LOGIC: In rainy_city, characters walk on the raised SIDEWALK in 3/4 or
     profile view matched to the parallax scroll direction, while cars drive along
     the ROAD LANE cleanly in front/below the sidewalk — never clipping behind knees!
  2. MULTI-CAMERA ROOM BLOCKING (never repeats the same flat desk shot!):
     - room_desk_wide: Classic establishing interior (window, shelf, clock, desk, lamp)
     - room_window_profile: Intimate cinematic profile by the rain-streaked night window
       looking out over bokeh city lights (visualizes reflection & loneliness!)
     - room_closeup_hero: Dramatic tight close-up lit by glowing screen & warm rim light
  3. VISUAL STORYTELLING PROPS ("Show, Don't Tell"):
     - bank_alert: Cold red-blue "$0.00 · BALANCE LOW" screen/phone visual beat
     - missed_call: Vibrating phone notification "FAMILY · 3 MISSED CALLS"
     - ninety_day_board: Animated handwritten "90 DAYS" goal board with live red underline
     - breakthrough_spark: Warm golden light build & blueprint glow
  4. NATURAL HUMAN ACTING & WEIGHT:
     - Distinct emotional silhouettes (slumped exhaustion -> window gaze -> leaning forward
       determination -> purposeful sidewalk stride) with organic weight shift & easing.
"""

import math
from motion_engine import ease_personality, readability_hold_sec
from gif_exporter import export_mp4_to_gif
from studio_characters import draw_studio_character
import subprocess
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from human_art import draw_front_or_3q_head, draw_profile_head


def _hash01(a: int, b: int = 0, c: int = 0) -> float:
    n = (a * 374761393 + b * 668265263 + c * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFF) / 65536.0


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


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_expo(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def _load_font(size: int, bold: bool = True) -> ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


@dataclass
class Palette:
    sky_top: Tuple[int, int, int]
    sky_horizon: Tuple[int, int, int]
    mist: Tuple[int, int, int]
    shadow: Tuple[int, int, int]
    rim_light: Tuple[int, int, int]
    accent_glow: Tuple[int, int, int]
    ink: Tuple[int, int, int] = (18, 18, 24)


PALETTES: Dict[str, Palette] = {
    "sunrise_forest": Palette(
        sky_top=hex_to_rgb("#78a9c6"), sky_horizon=hex_to_rgb("#fde1a2"),
        mist=hex_to_rgb("#eef2d6"), shadow=hex_to_rgb("#20342e"),
        rim_light=hex_to_rgb("#fff1b8"), accent_glow=hex_to_rgb("#f2c879"),
    ),
    "mystic_twilight": Palette(
        sky_top=hex_to_rgb("#0c1224"), sky_horizon=hex_to_rgb("#313862"),
        mist=hex_to_rgb("#6574a2"), shadow=hex_to_rgb("#0f121f"),
        rim_light=hex_to_rgb("#a8dcff"), accent_glow=hex_to_rgb("#6ef3d6"),
    ),
    "neon_noir": Palette(
        sky_top=hex_to_rgb("#090814"), sky_horizon=hex_to_rgb("#241438"),
        mist=hex_to_rgb("#3a1e52"), shadow=hex_to_rgb("#0c0d18"),
        rim_light=hex_to_rgb("#ff5c9e"), accent_glow=hex_to_rgb("#00e5ff"),
    ),
    "golden_sunset": Palette(
        sky_top=hex_to_rgb("#3a2a52"), sky_horizon=hex_to_rgb("#f29457"),
        mist=hex_to_rgb("#f8cfa0"), shadow=hex_to_rgb("#241620"),
        rim_light=hex_to_rgb("#ffe49e"), accent_glow=hex_to_rgb("#ff8c42"),
    ),
    "stormy_sea": Palette(
        sky_top=hex_to_rgb("#16202a"), sky_horizon=hex_to_rgb("#485d6c"),
        mist=hex_to_rgb("#889dab"), shadow=hex_to_rgb("#0e151b"),
        rim_light=hex_to_rgb("#d7ecff"), accent_glow=hex_to_rgb("#f0b45b"),
    ),
    "rainy_melancholy": Palette(
        sky_top=hex_to_rgb("#111a29"), sky_horizon=hex_to_rgb("#35485e"),
        mist=hex_to_rgb("#687f98"), shadow=hex_to_rgb("#0e141e"),
        rim_light=hex_to_rgb("#b9ddff"), accent_glow=hex_to_rgb("#f5be64"),
    ),
    "crimson_tension": Palette(
        sky_top=hex_to_rgb("#180a11"), sky_horizon=hex_to_rgb("#661c28"),
        mist=hex_to_rgb("#963b45"), shadow=hex_to_rgb("#13080c"),
        rim_light=hex_to_rgb("#ffb4a2"), accent_glow=hex_to_rgb("#ff5959"),
    ),
}


class Camera:
    def __init__(self, width: int, height: int):
        self.w, self.h = width, height
        self.x, self.y, self.zoom, self.tilt_deg = 0.0, 0.0, 1.0, 0.0

    def configure_for_shot(self, t: float, move: str, angle: str, zoom_range: Optional[Tuple[float, float]] = None, is_twist: bool = False) -> None:
        e = ease_in_out_cubic(t)
        z0, z1 = zoom_range if zoom_range else (1.0, 1.05)
        self.x, self.y, self.zoom, self.tilt_deg = 0.0, 0.0, lerp(z0, z1, e), 0.0

        if move == "slow_push_in":
            self.zoom = lerp(z0, min(1.14, max(z1, z0 + 0.08)), e)
        elif move == "slow_pull_out":
            self.zoom = lerp(min(1.14, max(z0, z1 + 0.08)), z1, e)
        elif move == "pan_right":
            self.x = lerp(-self.w * 0.04, self.w * 0.04, e)
        elif move == "pan_left":
            self.x = lerp(self.w * 0.04, -self.w * 0.04, e)
        elif move == "tilt_up":
            self.y = lerp(self.h * 0.03, -self.h * 0.03, e)
        elif move == "tilt_down":
            self.y = lerp(-self.h * 0.03, self.h * 0.03, e)
        elif move == "parallax_orbit":
            self.x = math.sin(e * math.pi) * self.w * 0.04
            self.zoom = lerp(1.0, 1.05, e)
        elif move == "whip_pan":
            self.x = lerp(-self.w * 0.10, self.w * 0.02, ease_out_expo(t))
        elif move == "handheld_drift":
            self.x = 3.2 * math.sin(t * 6.28 * 0.65)
            self.y = 2.2 * math.cos(t * 6.28 * 0.45)
        elif move == "impact_shake":
            decay = math.exp(-6.5 * t)
            self.x = 7.5 * decay * math.sin(t * 68.0)
            self.y = 5.0 * decay * math.cos(t * 56.0)

        if angle == "dutch_tilt":
            self.tilt_deg = 3.2
        elif is_twist:
            self.tilt_deg = 1.4 * math.sin(t * math.pi)

        if move != "locked_still":
            self.x += 1.0 * math.sin(t * 3.5)
            self.y += 0.8 * math.cos(t * 2.7)

    def project(self, wx: float, wy: float, depth: float = 1.0) -> Tuple[float, float]:
        cx, cy = self.w * 0.5, self.h * 0.5
        scale = 1.0 + (self.zoom - 1.0) * depth
        return (cx + (wx - cx - self.x * depth) * scale, cy + (wy - cy - self.y * depth) * scale)


# ---------------------------------------------------------------------------
# Natural Weight-Shifted Character Rig (v5.0)
# ---------------------------------------------------------------------------

def draw_cel_limb(draw: ImageDraw.ImageDraw, p1: Tuple[float, float], p2: Tuple[float, float], r1: float, r2: float, base_color: Tuple[int, int, int], palette: Palette, ow: int = 2) -> None:
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = max(1e-4, math.hypot(dx, dy))
    nx, ny = -dy / dist, dx / dist
    poly = [(p1[0] + nx * r1, p1[1] + ny * r1), (p2[0] + nx * r2, p2[1] + ny * r2), (p2[0] - nx * r2, p2[1] - ny * r2), (p1[0] - nx * r1, p1[1] - ny * r1)]
    shadow_col = mix_rgb(base_color, palette.shadow, 0.40)
    rim_soft = mix_rgb(base_color, palette.rim_light, 0.34)
    draw.polygon(poly, fill=base_color + (255,))
    draw.ellipse([p1[0] - r1, p1[1] - r1, p1[0] + r1, p1[1] + r1], fill=base_color + (255,))
    draw.ellipse([p2[0] - r2, p2[1] - r2, p2[0] + r2, p2[1] + r2], fill=base_color + (255,))
    draw.polygon([p1, p2, (p2[0] - nx * r2, p2[1] - ny * r2), (p1[0] - nx * r1, p1[1] - ny * r1)], fill=shadow_col + (150,))
    draw.line([(p1[0] + nx * (r1 * 0.78), p1[1] + ny * (r1 * 0.78)), (p2[0] + nx * (r2 * 0.78), p2[1] + ny * (r2 * 0.78))], fill=rim_soft + (110,), width=max(1, ow))
    draw.line(poly + [poly[0]], fill=palette.ink + (235,), width=ow)


def _fk(origin: Tuple[float, float], length: float, angle_deg: float) -> Tuple[float, float]:
    rad = math.radians(angle_deg)
    return (origin[0] + math.sin(rad) * length, origin[1] + math.cos(rad) * length)


class CharacterRig:
    POSE_ANGLES = {
        "standing":   {"torso": 0,  "head": 0,   "ua_l": -10, "fa_l": -4,  "ua_r": 10,  "fa_r": 4,   "th_l": -4,  "sh_l": -2,  "th_r": 4,   "sh_r": 2,   "dy": 0.0},
        "walking":    {"torso": 7,  "head": -3,  "ua_l": -18, "fa_l": 8,   "ua_r": 22,  "fa_r": 36,  "th_l": -18, "sh_l": -24, "th_r": 22,  "sh_r": 8,   "dy": 0.0},
        "running":    {"torso": 14, "head": -5,  "ua_l": -34, "fa_l": 12,  "ua_r": 38,  "fa_r": 72,  "th_l": -28, "sh_l": -52, "th_r": 34,  "sh_r": 4,   "dy": 0.01},
        "kneeling":   {"torso": 12, "head": 10,  "ua_l": -12, "fa_l": 18,  "ua_r": 18,  "fa_r": 32,  "th_l": -26, "sh_l": -70, "th_r": 36,  "sh_r": 2,   "dy": 0.14},
        "looking_up": {"torso": -4, "head": -12, "ua_l": -10, "fa_l": -4,  "ua_r": 12,  "fa_r": 6,   "th_l": -4,  "sh_l": -2,  "th_r": 4,   "sh_r": 2,   "dy": 0.0},
        "reaching":   {"torso": 9,  "head": -3,  "ua_l": -12, "fa_l": -4,  "ua_r": 58,  "fa_r": 86,  "th_l": -6,  "sh_l": -8,  "th_r": 8,   "sh_r": 4,   "dy": 0.0},
        "turning":    {"torso": -5, "head": 9,   "ua_l": -14, "fa_l": 0,   "ua_r": 16,  "fa_r": 20,  "th_l": -6,  "sh_l": -4,  "th_r": 8,   "sh_r": 2,   "dy": 0.0},
        "crouching":  {"torso": 16, "head": 8,   "ua_l": -14, "fa_l": 12,  "ua_r": 20,  "fa_r": 38,  "th_l": -22, "sh_l": -50, "th_r": 24,  "sh_r": -8,  "dy": 0.10},
        "rising":     {"torso": -4, "head": -6,  "ua_l": -18, "fa_l": -6,  "ua_r": 22,  "fa_r": 12,  "th_l": -5,  "sh_l": -3,  "th_r": 5,   "sh_r": 2,   "dy": -0.02},
    }

    def __init__(self, char_spec: dict):
        self.char_dna = char_spec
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
        anchor_is_head: bool = False,
        seated_at_desk: bool = False,
    ) -> None:
        if self.archetype == "narrator_only":
            return

        # Studio-Grade 2D Illustrated Vector Character Renderer (v14.0, 2x supersampled)
        draw_studio_character(
            img,
            self.char_dna,
            anchor_xy=anchor_xy,
            scale_px=scale_px * self.height_scale,
            time_sec=time_sec,
            facing=facing,
            emotion=emotion,
            pose=pose_end if progress >= 0.5 else pose_start,
            mouth_open=mouth_open,
            anchor_is_head=anchor_is_head,
        )
        return

        draw = ImageDraw.Draw(img)
        h_unit = scale_px * self.height_scale * (0.80 if self.archetype == "human_child" else (1.28 if self.archetype == "giant_guardian" else 1.0))
        ow = max(2, int(h_unit * 0.0085))

        p0 = self.POSE_ANGLES.get(pose_start, self.POSE_ANGLES["standing"])
        p1 = self.POSE_ANGLES.get(pose_end, self.POSE_ANGLES["standing"])
        e = ease_in_out_cubic(progress)

        # Natural emotional acting posture: exhausted slump vs leaning-in determination
        slump_y = h_unit * 0.024 if (emotion == "sorrow" and seated_at_desk) else 0.0
        breath = math.sin(time_sec * (1.7 if emotion == "sorrow" else 2.2)) * h_unit * 0.006
        is_walking = (pose_end in ("walking", "running")) and not seated_at_desk
        walk_freq = 7.0 if pose_end == "running" else 4.4
        walk_cyc = math.sin(time_sec * walk_freq) if is_walking else 0.0
        walk_bob = -abs(math.sin(time_sec * walk_freq)) * h_unit * 0.016 if is_walking else 0.0

        head_nod = math.sin(time_sec * 3.0) * h_unit * (0.007 if mouth_open > 0.1 else 0.003) + slump_y * 0.5
        head_sway = math.sin(time_sec * 1.2) * h_unit * 0.007

        dir_sign = -1.0 if facing.endswith("_left") else 1.0
        is_profile = facing.startswith("profile")
        sh_spread = 0.065 if is_profile else (0.132 if self.archetype != "giant_guardian" else 0.21)

        head_r = h_unit * (0.105 if self.archetype == "human_child" else 0.090)
        neck_len = head_r * 0.40
        torso_len = h_unit * 0.27
        pelvis_to_feet = h_unit * 0.43

        if anchor_is_head:
            hx, hy = anchor_xy
            ay = hy + head_r + neck_len + torso_len + pelvis_to_feet
            ax = hx
        else:
            ax, ay = anchor_xy

        dy = lerp(p0["dy"], p1["dy"], e) * h_unit + walk_bob + slump_y
        pelvis = (ax, ay - pelvis_to_feet + dy + breath)
        t_deg = (math.sin(time_sec * 1.2) * 1.6 if seated_at_desk else lerp(p0["torso"], p1["torso"], e)) * dir_sign
        t_rad = math.radians(t_deg)
        chest = (pelvis[0] + math.sin(t_rad) * torso_len, pelvis[1] - math.cos(t_rad) * torso_len)
        neck_top = (chest[0] + math.sin(t_rad) * neck_len, chest[1] - math.cos(t_rad) * neck_len)
        head_c = (neck_top[0] + head_sway, neck_top[1] - head_r * 0.80 + head_nod)

        if not anchor_is_head and not seated_at_desk:
            sh_w, sh_h = h_unit * 0.20, h_unit * 0.036
            overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(overlay).ellipse([ax - sh_w, ay - sh_h, ax + sh_w, ay + sh_h], fill=palette.shadow + (120,))
            img.alpha_composite(overlay)

        # Jointed 2-segment legs
        if not seated_at_desk:
            thigh_len, shin_len = h_unit * 0.215, h_unit * 0.215
            leg_r = h_unit * (0.048 if self.archetype == "giant_guardian" else 0.032)
            pants_col = mix_rgb(self.outfit_primary, palette.shadow, 0.35)
            shoe_col = mix_rgb(palette.shadow, (26, 24, 30), 0.5)
            hip_l, hip_r = (pelvis[0] - h_unit * (0.025 if is_profile else 0.052), pelvis[1]), (pelvis[0] + h_unit * (0.025 if is_profile else 0.052), pelvis[1])
            th_l = (lerp(p0["th_l"], p1["th_l"], e) + walk_cyc * 22.0) * dir_sign
            sh_l = (lerp(p0["sh_l"], p1["sh_l"], e) + walk_cyc * 15.0) * dir_sign
            th_r = (lerp(p0["th_r"], p1["th_r"], e) - walk_cyc * 22.0) * dir_sign
            sh_r = (lerp(p0["sh_r"], p1["sh_r"], e) - walk_cyc * 15.0) * dir_sign
            knee_l, knee_r = _fk(hip_l, thigh_len, th_l), _fk(hip_r, thigh_len, th_r)
            ankle_l = (_fk(knee_l, shin_len, sh_l)[0], min(ay, _fk(knee_l, shin_len, sh_l)[1]))
            ankle_r = (_fk(knee_r, shin_len, sh_r)[0], min(ay, _fk(knee_r, shin_len, sh_r)[1]))
            draw_cel_limb(draw, hip_l, knee_l, leg_r, leg_r * 0.86, pants_col, palette, ow)
            draw_cel_limb(draw, knee_l, ankle_l, leg_r * 0.84, leg_r * 0.68, pants_col, palette, ow)
            draw_cel_limb(draw, hip_r, knee_r, leg_r, leg_r * 0.86, pants_col, palette, ow)
            draw_cel_limb(draw, knee_r, ankle_r, leg_r * 0.84, leg_r * 0.68, pants_col, palette, ow)
            for ank in (ankle_l, ankle_r):
                sr = leg_r * 0.92
                draw.ellipse([ank[0] - sr * 0.7, ank[1] - sr * 0.42, ank[0] + sr * 1.3, ank[1] + sr * 0.52], fill=shoe_col + (255,), outline=palette.ink + (235,), width=ow)

        sh_l_pt = (chest[0] - h_unit * sh_spread, chest[1] + h_unit * 0.018)
        sh_r_pt = (chest[0] + h_unit * sh_spread, chest[1] + h_unit * 0.018)
        waist_w = h_unit * (0.075 if is_profile else 0.10)
        torso_poly = [
            (chest[0] - h_unit * sh_spread * 0.65, chest[1] - h_unit * 0.01),
            (chest[0] + h_unit * sh_spread * 0.65, chest[1] - h_unit * 0.01),
            sh_r_pt,
            (pelvis[0] + waist_w, pelvis[1] + h_unit * 0.05),
            (pelvis[0] - waist_w, pelvis[1] + h_unit * 0.05),
            sh_l_pt,
        ]
        draw.polygon(torso_poly, fill=self.outfit_primary + (255,))
        if not is_profile:
            inner_col = mix_rgb(self.outfit_accent, (232, 234, 242), 0.35)
            draw.polygon([(chest[0] - head_r * 0.35, chest[1]), (chest[0] + head_r * 0.35, chest[1]), (chest[0], chest[1] + h_unit * 0.12)], fill=inner_col + (245,))
            draw.line([(chest[0], chest[1] + h_unit * 0.12), (pelvis[0], pelvis[1] + h_unit * 0.05)], fill=palette.ink + (185,), width=max(1, ow - 1))
            str_sway = math.sin(time_sec * 3.2) * head_r * 0.10
            for side in (-1, 1):
                sx = chest[0] + side * head_r * 0.24
                draw.line([(sx, chest[1] + head_r * 0.18), (sx + str_sway, chest[1] + h_unit * 0.12)], fill=(230, 232, 238, 220), width=max(1, ow - 1))
        draw.polygon([chest, sh_l_pt if dir_sign >= 0 else sh_r_pt, (pelvis[0] - waist_w if dir_sign >= 0 else pelvis[0] + waist_w, pelvis[1] + h_unit * 0.05), (pelvis[0], pelvis[1] + h_unit * 0.05)], fill=mix_rgb(self.outfit_primary, palette.shadow, 0.38) + (150,))
        draw.line(torso_poly + [torso_poly[0]], fill=palette.ink + (235,), width=ow)

        # Cel-shaded neck + chin cast shadow
        neck_w = head_r * 0.33
        neck_poly = [
            (neck_top[0] - neck_w, neck_top[1] - head_r * 0.25),
            (neck_top[0] + neck_w, neck_top[1] - head_r * 0.25),
            (chest[0] + neck_w * 1.15, chest[1] + head_r * 0.14),
            (chest[0] - neck_w * 1.15, chest[1] + head_r * 0.14),
        ]
        draw.polygon(neck_poly, fill=mix_rgb(self.skin, palette.shadow, 0.20) + (255,))
        draw.pieslice([neck_top[0] - neck_w * 1.2, neck_top[1] - head_r * 0.35, neck_top[0] + neck_w * 1.2, neck_top[1] + head_r * 0.18], 0, 180, fill=mix_rgb(self.skin, palette.shadow, 0.45) + (180,))
        draw.line(neck_poly + [neck_poly[0]], fill=palette.ink + (220,), width=max(1, ow - 1))

        cw, ch = head_r * 0.62, head_r * 0.22
        draw.rounded_rectangle([chest[0] - cw, chest[1] - ch * 0.5, chest[0] + cw, chest[1] + ch], radius=int(max(2, ch * 0.6)), fill=self.outfit_accent + (255,), outline=palette.ink + (230,), width=ow)

        # Arms with natural stride or seated desk acting
        ua_len, fa_len = h_unit * 0.16, h_unit * 0.15
        arm_r = h_unit * (0.040 if self.archetype == "giant_guardian" else 0.026)
        if seated_at_desk:
            type_l = math.sin(time_sec * 8.0) * 5.0 if emotion in ("determination", "joy") else math.sin(time_sec * 1.8) * 2.0
            type_r = math.cos(time_sec * 8.6) * 5.0 if emotion in ("determination", "joy") else math.cos(time_sec * 1.6) * 2.0
            ua_l, fa_l = -18 + type_l * 0.4, 34 + type_l
            ua_r, fa_r = 18 - type_r * 0.4, -34 - type_r
        else:
            ua_l = (lerp(p0["ua_l"], p1["ua_l"], e) - walk_cyc * 16.0) * dir_sign
            fa_l = (lerp(p0["fa_l"], p1["fa_l"], e) - walk_cyc * 10.0) * dir_sign
            ua_r = (lerp(p0["ua_r"], p1["ua_r"], e) + walk_cyc * 16.0) * dir_sign
            fa_r = (lerp(p0["fa_r"], p1["fa_r"], e) + walk_cyc * 10.0) * dir_sign

        if is_profile:
            sh_c = (chest[0], chest[1] + h_unit * 0.02)
            el_c = _fk(sh_c, ua_len, 6 * dir_sign)
            wr_c = _fk(el_c, fa_len, 12 * dir_sign)
            draw_cel_limb(draw, sh_c, el_c, arm_r * 1.05, arm_r * 0.90, self.outfit_primary, palette, ow)
            draw_cel_limb(draw, el_c, wr_c, arm_r * 0.88, arm_r * 0.74, self.outfit_primary, palette, ow)
            hr_h = arm_r * 0.86
            draw.ellipse([wr_c[0] - hr_h, wr_c[1] - hr_h, wr_c[0] + hr_h, wr_c[1] + hr_h], fill=self.skin + (255,), outline=palette.ink + (220,), width=max(1, ow - 1))
        else:
            el_l, el_r = _fk(sh_l_pt, ua_len, ua_l), _fk(sh_r_pt, ua_len, ua_r)
            wr_l, wr_r = _fk(el_l, fa_len, fa_l), _fk(el_r, fa_len, fa_r)
            draw_cel_limb(draw, sh_l_pt, el_l, arm_r, arm_r * 0.88, self.outfit_primary, palette, ow)
            draw_cel_limb(draw, el_l, wr_l, arm_r * 0.86, arm_r * 0.72, self.outfit_primary, palette, ow)
            draw_cel_limb(draw, sh_r_pt, el_r, arm_r, arm_r * 0.88, self.outfit_primary, palette, ow)
            draw_cel_limb(draw, el_r, wr_r, arm_r * 0.86, arm_r * 0.72, self.outfit_primary, palette, ow)
            for wr in (wr_l, wr_r):
                hr_h = arm_r * 0.84
                draw.ellipse([wr[0] - hr_h, wr[1] - hr_h, wr[0] + hr_h, wr[1] + hr_h], fill=self.skin + (255,), outline=palette.ink + (220,), width=max(1, ow - 1))

        self._draw_expressive_head(img, draw, head_c, head_r, palette, time_sec, facing, emotion, mouth_open, ow, seated_at_desk)

    def _draw_expressive_head(self, img: Image.Image, draw: ImageDraw.ImageDraw, hc: Tuple[float, float], hr: float, palette: Palette, time_sec: float, facing: str, emotion: str, mouth_open: float, ow: int, seated_at_desk: bool) -> None:
        if facing == "back":
            hx, hy = hc
            draw.ellipse([hx - hr * 0.96, hy - hr * 0.96, hx + hr * 0.96, hy + hr * 0.96], fill=self.hair + (255,), outline=palette.ink + (240,), width=ow)
            return
        if facing.startswith("profile"):
            fdir = -1.0 if facing.endswith("_left") else 1.0
            draw_profile_head(img, hc, hr, fdir, self.skin, self.hair, palette, time_sec, emotion, mouth_open, ow)
        else:
            shift = {"front": 0.0, "three_quarter_right": 0.16, "three_quarter_left": -0.16}.get(facing, 0.0)
            draw_front_or_3q_head(img, hc, hr, shift, self.skin, self.hair, palette, time_sec, emotion, mouth_open, ow, seated_at_desk)


# ---------------------------------------------------------------------------
# Multi-Camera Blocking, Story Props & Spatial-Logic Environments (v5.0)
# ---------------------------------------------------------------------------

class ScenePainter:
    @staticmethod
    def draw_sky(width: int, height: int, palette: Palette, sun_pos: Optional[Tuple[float, float]] = None) -> Image.Image:
        y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
        top = np.array(palette.sky_top, dtype=np.float32)[None, None, :]
        hor = np.array(palette.sky_horizon, dtype=np.float32)[None, None, :]
        arr = np.broadcast_to(top + (hor - top) * (y ** 0.82), (height, width, 3))
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
        if sun_pos is not None:
            rad = int(min(width, height) * 0.28)
            ScenePainter.draw_glow(img, sun_pos, rad, palette.rim_light, intensity=0.52)
            ScenePainter.draw_glow(img, sun_pos, int(rad * 0.36), (255, 252, 240), intensity=0.70)
        return img

    @staticmethod
    def draw_glow(img: Image.Image, center: Tuple[float, float], radius: int, color: Tuple[int, int, int], intensity: float = 0.6) -> None:
        r = max(4, int(radius))
        cx, cy = int(center[0]), int(center[1])
        x0, y0 = max(0, cx - r), max(0, cy - r)
        x1, y1 = min(img.width, cx + r), min(img.height, cy + r)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / float(r)
        alpha = np.clip(np.maximum(0.0, 1.0 - dist) ** 2.2 * 255.0 * intensity * 0.85, 0.0, 255.0).astype(np.uint8)
        patch = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.uint8)
        patch[:, :, 0], patch[:, :, 1], patch[:, :, 2] = color
        patch[:, :, 3] = alpha
        img.alpha_composite(Image.fromarray(patch, mode="RGBA"), dest=(x0, y0))

    @staticmethod
    def draw_painterly_clouds(img: Image.Image, palette: Palette, cam: Camera, time_sec: float, seed: int = 101) -> None:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        w, h = img.size
        shadow_col = mix_rgb(palette.sky_top, palette.shadow, 0.32)
        lit_col = mix_rgb(palette.sky_horizon, palette.rim_light, 0.68)
        for c_idx in range(8):
            bx = ((_hash01(seed, c_idx, 1) * 1.2 - 0.1) * w + time_sec * (6.0 + _hash01(seed, c_idx, 2) * 9.0)) % (w * 1.25) - w * 0.12
            by = (0.10 + _hash01(seed, c_idx, 3) * 0.25) * h
            px, py = cam.project(bx, by, depth=0.15)
            sc = (0.75 + _hash01(seed, c_idx, 4) * 0.70) * (w / 1280.0)
            for p in range(7):
                ox = (p - 3.0) * 28 * sc + (_hash01(seed, c_idx, 10 + p) - 0.5) * 20 * sc
                oy = (_hash01(seed, c_idx, 20 + p) - 0.5) * 22 * sc
                rx, ry = (34 + _hash01(seed, c_idx, 30 + p) * 34) * sc, (14 + _hash01(seed, c_idx, 40 + p) * 14) * sc
                d.ellipse([px + ox - rx, py + oy - ry + 6 * sc, px + ox + rx, py + oy + ry + 6 * sc], fill=shadow_col + (100,))
                d.ellipse([px + ox - rx, py + oy - ry, px + ox + rx, py + oy + ry], fill=lit_col + (160,))
        img.alpha_composite(overlay.filter(ImageFilter.GaussianBlur(radius=max(1.5, w / 520.0))))

        if palette.sky_horizon[0] > 180:
            bd = ImageDraw.Draw(img)
            for bi in range(6):
                bx = (w * 0.15 + bi * 42 + time_sec * 36.0) % (w * 1.15) - w * 0.05
                by = h * (0.22 + 0.05 * math.sin(bi * 1.4)) + math.sin(time_sec * 3.0 + bi) * 5.0
                flap = math.sin(time_sec * 11.0 + bi * 1.7) * 5.0
                bd.line([(bx - 9, by - flap), (bx, by), (bx + 9, by - flap)], fill=palette.shadow + (180,), width=2)

    @staticmethod
    def draw_room_window_view(img: Image.Image, palette: Palette, cam: Camera, time_sec: float, seed: int = 23) -> None:
        """Camera Setup B inside quiet_room: Panoramic rain-streaked night window overlooking city bokeh."""
        w, h = img.size
        draw = ImageDraw.Draw(img)
        # Full panoramic glass night skyline
        for b in range(18):
            bx = (b / 18.0) * w * 1.1 - w * 0.05
            bw = (0.045 + _hash01(seed, b, 1) * 0.035) * w
            bh = (0.20 + _hash01(seed, b, 2) * 0.42) * h
            p0 = cam.project(bx, h * 0.82 - bh, depth=0.35)
            p1 = cam.project(bx + bw, h, depth=0.35)
            draw.rectangle([p0[0], p0[1], p1[0], p1[1]], fill=mix_rgb(palette.shadow, palette.mist, 0.25) + (255,))
            for r in range(6):
                for c in range(2):
                    if _hash01(seed, b * 19 + r, c) > 0.52:
                        wx = lerp(p0[0] + 6, p1[0] - 8, c / 1.5)
                        wy = lerp(p0[1] + 12, h * 0.80, r / 6.0)
                        ScenePainter.draw_glow(img, (wx, wy), int(w * 0.012), palette.accent_glow if (r + b) % 3 else (140, 205, 255), 0.55)
        # Animated raindrops sliding down panoramic window glass
        for di in range(36):
            rx = _hash01(seed, di, 7) * w
            ry = ((_hash01(seed, di, 8) * h + time_sec * (36 + (di % 5) * 14)) % h)
            draw.line([(rx, ry), (rx, ry + 18)], fill=(195, 225, 255, 135), width=2)
        # Architectural dark window mullions on left/top/bottom creating intimate interior framing
        mull = (16, 18, 24, 245)
        draw.rectangle([0, 0, w, int(h * 0.06)], fill=mull)
        draw.rectangle([0, int(h * 0.86), w, h], fill=mull)
        draw.rectangle([int(w * 0.34), 0, int(w * 0.365), h], fill=mull)
        draw.rectangle([0, int(h * 0.48), w, int(h * 0.50)], fill=mull)

    @staticmethod
    def draw_quiet_room_backdrop(img: Image.Image, palette: Palette, cam: Camera, time_sec: float, seed: int = 11) -> None:
        w, h = img.size
        draw = ImageDraw.Draw(img)
        wall_col = mix_rgb(palette.shadow, (30, 34, 48), 0.55)
        wall_dark = mix_rgb(palette.shadow, (15, 17, 24), 0.72)
        draw.rectangle([0, 0, w, h], fill=wall_col + (255,))
        for wx in range(0, w, max(60, w // 14)):
            draw.line([(wx, 0), (wx, h)], fill=mix_rgb(wall_col, wall_dark, 0.25) + (90,), width=2)
        wb_y = cam.project(0, h * 0.72, depth=0.65)[1]
        draw.rectangle([0, int(wb_y), w, h], fill=wall_dark + (255,))
        draw.line([(0, wb_y), (w, wb_y)], fill=mix_rgb(wall_col, palette.rim_light, 0.18) + (255,), width=3)

        # Rain window
        win_p0, win_p1 = cam.project(w * 0.06, h * 0.10, depth=0.60), cam.project(w * 0.36, h * 0.56, depth=0.60)
        draw.rectangle([win_p0[0], win_p0[1], win_p1[0], win_p1[1]], fill=palette.sky_top + (255,))
        for b in range(8):
            bx = lerp(win_p0[0], win_p1[0], b / 8.0)
            bw = (win_p1[0] - win_p0[0]) / 7.6
            bh = (win_p1[1] - win_p0[1]) * (0.24 + _hash01(seed, b, 1) * 0.40)
            draw.rectangle([bx, win_p1[1] - bh, bx + bw, win_p1[1]], fill=mix_rgb(palette.shadow, palette.sky_horizon, 0.25) + (255,))
            for r in range(4):
                if _hash01(seed, b, 10 + r) > 0.48:
                    lx, ly = bx + bw * 0.35, win_p1[1] - bh * (0.2 + r * 0.2)
                    draw.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=palette.accent_glow + (190,))
        for di in range(16):
            rx = lerp(win_p0[0] + 10, win_p1[0] - 10, _hash01(seed, di, 5))
            ry = win_p0[1] + ((_hash01(seed, di, 6) * (win_p1[1] - win_p0[1]) + time_sec * (28 + (di % 4) * 10)) % max(1.0, win_p1[1] - win_p0[1]))
            draw.line([(rx, ry), (rx, min(win_p1[1], ry + 14))], fill=(185, 220, 255, 130), width=2)
        draw.rectangle([win_p0[0], win_p0[1], win_p1[0], win_p1[1]], outline=(22, 24, 32, 255), width=max(6, int(w * 0.008)))
        mid_wx, mid_wy = (win_p0[0] + win_p1[0]) * 0.5, (win_p0[1] + win_p1[1]) * 0.5
        draw.line([(mid_wx, win_p0[1]), (mid_wx, win_p1[1])], fill=(22, 24, 32, 255), width=max(4, int(w * 0.005)))
        draw.line([(win_p0[0], mid_wy), (win_p1[0], mid_wy)], fill=(22, 24, 32, 255), width=max(4, int(w * 0.005)))

        # Bookshelf
        sh0, sh1 = cam.project(w * 0.06, h * 0.62, depth=0.64), cam.project(w * 0.28, h * 0.64, depth=0.64)
        draw.rectangle([sh0[0], sh0[1], sh1[0], sh1[1]], fill=(58, 42, 34, 255), outline=(22, 18, 16, 255), width=2)
        book_cols = [(165, 62, 58), (62, 108, 138), (195, 152, 72), (76, 122, 86), (118, 86, 138)]
        for bi in range(8):
            bx = sh0[0] + 10 + bi * 22 * (w / 1280.0)
            bh = (26 + _hash01(seed, bi, 9) * 16) * (w / 1280.0)
            draw.rectangle([bx, sh0[1] - bh, bx + 16 * (w / 1280.0), sh0[1]], fill=book_cols[bi % len(book_cols)] + (235,), outline=(20, 18, 22, 220), width=1)

        # Ticking clock
        clk_c = cam.project(w * 0.58, h * 0.16, depth=0.62)
        cr = 26 * (w / 1280.0)
        draw.ellipse([clk_c[0] - cr, clk_c[1] - cr, clk_c[0] + cr, clk_c[1] + cr], fill=(235, 232, 224, 240), outline=(28, 26, 30, 255), width=4)
        sec_ang, min_ang = math.radians(time_sec * 6.0 - 90.0), math.radians(time_sec * 0.4 + 40.0)
        draw.line([clk_c, (clk_c[0] + math.cos(min_ang) * cr * 0.62, clk_c[1] + math.sin(min_ang) * cr * 0.62)], fill=(28, 26, 30, 255), width=3)
        draw.line([clk_c, (clk_c[0] + math.cos(sec_ang) * cr * 0.78, clk_c[1] + math.sin(sec_ang) * cr * 0.78)], fill=(205, 55, 48, 255), width=2)

        # Goal corkboard
        cb0, cb1 = cam.project(w * 0.67, h * 0.12, depth=0.62), cam.project(w * 0.93, h * 0.48, depth=0.62)
        draw.rectangle([cb0[0], cb0[1], cb1[0], cb1[1]], fill=(58, 44, 36, 255), outline=(26, 20, 18, 255), width=5)
        note_cols = [(240, 214, 134), (214, 230, 244), (242, 168, 132), (222, 232, 198)]
        for ni in range(6):
            nx = lerp(cb0[0] + 18, cb1[0] - 58, (ni % 3) / 2.2)
            ny = lerp(cb0[1] + 18, cb1[1] - 58, (ni // 3) / 1.4)
            ns = 44 * (w / 1280.0)
            draw.rectangle([nx, ny, nx + ns, ny + ns], fill=note_cols[ni % len(note_cols)] + (235,), outline=(30, 26, 24, 180), width=1)
            for li in range(3):
                draw.line([(nx + 6, ny + 12 + li * 9), (nx + ns - 8, ny + 12 + li * 9)], fill=(60, 56, 52, 160), width=1)
            if ni < 3:
                draw.ellipse([nx + ns * 0.45, ny + 2, nx + ns * 0.55, ny + 8], fill=(210, 55, 50, 255))

        lamp_pos = cam.project(w * 0.86, h * 0.52, depth=0.85)
        ScenePainter.draw_glow(img, lamp_pos, int(w * 0.28), palette.accent_glow, intensity=0.52 + 0.05 * math.sin(time_sec * 2.4))

    @staticmethod
    def draw_quiet_room_foreground_desk(img: Image.Image, palette: Palette, cam: Camera, time_sec: float) -> None:
        w, h = img.size
        draw = ImageDraw.Draw(img)
        desk_y = cam.project(0, h * 0.78, depth=1.12)[1]
        draw.rectangle([0, int(desk_y), w, h], fill=(46, 34, 28, 255))
        for gy in range(int(desk_y + 10), h, 14):
            draw.line([(0, gy), (w, gy)], fill=(36, 26, 22, 180), width=2)
        draw.line([(0, desk_y), (w, desk_y)], fill=mix_rgb((72, 54, 44), palette.accent_glow, 0.28) + (255,), width=4)

        lx0, ly0 = cam.project(w * 0.25, h * 0.63, depth=1.10)
        lx1, ly1 = cam.project(w * 0.43, h * 0.78, depth=1.10)
        ScenePainter.draw_glow(img, ((lx0 + lx1) * 0.5, ly0), int(w * 0.17), (125, 195, 255), intensity=0.45 + 0.08 * math.sin(time_sec * 4.0))
        draw.polygon([(lx0, ly0), (lx1, ly0 + 6), (lx1 - 8, ly1), (lx0 + 8, ly1)], fill=(30, 36, 48, 255), outline=palette.ink + (255,), width=3)
        draw.polygon([(lx0 + 6, ly0 + 6), (lx1 - 6, ly0 + 10), (lx1 - 12, ly1 - 6), (lx0 + 12, ly1 - 6)], fill=(48, 92, 148, 240))
        for ci in range(5):
            cy = ly0 + 16 + ((ci * 16 + int(time_sec * 18)) % max(20, int(ly1 - ly0 - 26)))
            cw = (lx1 - lx0 - 36) * (0.45 + 0.4 * _hash01(9, ci, 1))
            draw.line([(lx0 + 16, cy), (lx0 + 16 + cw, cy)], fill=(175, 230, 255, 220), width=3)

        mx, my = cam.project(w * 0.73, h * 0.74, depth=1.12)
        mr = 18 * (w / 1280.0)
        draw.rounded_rectangle([mx - mr, my - mr * 1.1, mx + mr, my + mr * 0.9], radius=4, fill=(218, 208, 196, 255), outline=palette.ink + (240,), width=2)
        draw.arc([mx + mr * 0.6, my - mr * 0.7, mx + mr * 1.5, my + mr * 0.5], -90, 90, fill=(218, 208, 196, 255), width=3)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for si in range(4):
            sx = mx + (si - 1.5) * 6 + math.sin(time_sec * 2.4 + si * 1.4) * 6
            sy = my - mr * 1.3 - ((time_sec * 22 + si * 12) % 44)
            od.ellipse([sx - 4, sy - 7, sx + 4, sy + 7], fill=(240, 240, 248, 72))
        img.alpha_composite(overlay.filter(ImageFilter.GaussianBlur(radius=2.0)))

        base, joint, shade = cam.project(w * 0.90, h * 0.80, 1.12), cam.project(w * 0.92, h * 0.64, 1.12), cam.project(w * 0.85, h * 0.56, 1.12)
        draw.ellipse([base[0] - 28, base[1] - 8, base[0] + 28, base[1] + 8], fill=(32, 34, 40, 255), outline=palette.ink + (255,), width=2)
        draw.line([base, joint, shade], fill=(42, 46, 54, 255), width=6)
        draw.polygon([(shade[0] - 24, shade[1] + 16), (shade[0] + 18, shade[1] - 10), (shade[0] + 26, shade[1] + 4), (shade[0] - 6, shade[1] + 28)], fill=(38, 42, 50, 255), outline=palette.ink + (255,), width=2)

    @staticmethod
    def draw_story_prop(img: Image.Image, prop: str, progress: float, time_sec: float) -> None:
        """Visual 'Show, Don't Tell' narrative prop inserts integrated into the scene."""
        if not prop or prop == "none":
            return
        w, h = img.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        fade = min(1.0, progress * 3.5) * min(1.0, (1.0 - progress) * 4.0)
        a = int(235 * max(0.0, fade))
        if a < 10:
            return

        pad_x = int(w * 0.02)
        if prop == "bank_alert":
            x0, y0, x1, y1 = int(w * 0.62), int(h * 0.20), int(w * 0.93), int(h * 0.44)
            d.rounded_rectangle([x0, y0, x1, y1], radius=int(h * 0.02), fill=(16, 22, 34, int(a * 0.92)), outline=(235, 82, 82, a), width=max(2, int(w / 420)))
            d.text((x0 + pad_x, y0 + int(h * 0.028)), "CHECKING ACCOUNT", fill=(160, 175, 198, a), font=_load_font(int(h * 0.024)))
            d.text((x0 + pad_x, y0 + int(h * 0.075)), "$12.40", fill=(255, 95, 95, a), font=_load_font(int(h * 0.066)))
            d.text((x0 + pad_x, y0 + int(h * 0.172)), "STARTUP RUNWAY: 0 DAYS", fill=(242, 190, 100, a), font=_load_font(int(h * 0.022)))

        elif prop == "missed_call":
            buzz = math.sin(time_sec * 36.0) * (w * 0.002) if progress < 0.7 else 0.0
            x0, y0, x1, y1 = int(w * 0.62 + buzz), int(h * 0.22), int(w * 0.93 + buzz), int(h * 0.46)
            d.rounded_rectangle([x0, y0, x1, y1], radius=int(h * 0.02), fill=(18, 22, 32, int(a * 0.92)), outline=(245, 190, 100, a), width=max(2, int(w / 420)))
            d.text((x0 + pad_x, y0 + int(h * 0.028)), "INCOMING CALL · FAMILY", fill=(245, 190, 100, a), font=_load_font(int(h * 0.024)))
            d.text((x0 + pad_x, y0 + int(h * 0.075)), "Mom", fill=(248, 250, 252, a), font=_load_font(int(h * 0.058)))
            d.text((x0 + pad_x, y0 + int(h * 0.170)), "\"Please take the 9-to-5 job...\"", fill=(185, 198, 215, a), font=_load_font(int(h * 0.023), bold=False))

        elif prop == "ninety_day_board":
            x0, y0, x1, y1 = int(w * 0.62), int(h * 0.18), int(w * 0.93), int(h * 0.48)
            d.rounded_rectangle([x0, y0, x1, y1], radius=int(h * 0.015), fill=(244, 238, 224, int(a * 0.95)), outline=(32, 28, 26, a), width=max(3, int(w / 320)))
            d.text((x0 + pad_x, y0 + int(h * 0.03)), "90 DAYS", fill=(24, 22, 26, a), font=_load_font(int(h * 0.068)))
            line_w = int((x1 - x0 - pad_x * 2) * min(1.0, progress * 2.2))
            ly = y0 + int(h * 0.135)
            d.line([(x0 + pad_x, ly), (x0 + pad_x + line_w, ly)], fill=(215, 52, 42, a), width=max(4, int(h * 0.010)))
            d.text((x0 + pad_x, y0 + int(h * 0.165)), "BUILD SOMETHING REAL.", fill=(52, 48, 44, a), font=_load_font(int(h * 0.026)))
            d.text((x0 + pad_x, y0 + int(h * 0.215)), "NO PLAN B.", fill=(195, 52, 42, a), font=_load_font(int(h * 0.024)))

        img.alpha_composite(overlay)

    @staticmethod
    def draw_environment(img: Image.Image, setting: str, palette: Palette, cam: Camera, time_sec: float, shot_scale: str, camera_angle: str, seed: int = 7, room_view: str = "desk") -> None:
        w, h = img.size
        draw = ImageDraw.Draw(img)

        if setting == "quiet_room":
            if room_view == "window":
                ScenePainter.draw_room_window_view(img, palette, cam, time_sec, seed)
            else:
                ScenePainter.draw_quiet_room_backdrop(img, palette, cam, time_sec, seed)
            return

        horizon_map = {"eye_level": 0.64, "low_angle": 0.72, "worms_eye": 0.82, "high_angle": 0.48, "birds_eye": 0.30, "over_shoulder": 0.62, "dutch_tilt": 0.62}
        hy_ratio = horizon_map.get(camera_angle, 0.64)

        if setting == "cloud_sky":
            ScenePainter.draw_painterly_clouds(img, palette, cam, time_sec * 2.0, seed + 5)
            return

        scroll_px = (time_sec * 42.0) if setting == "rainy_city" else 0.0

        # Layer 2: Skyline / Ridges (zero-flicker hashed)
        for layer_idx, (y_off, amp, depth, haze) in enumerate([(hy_ratio - 0.08, 0.13, 0.24, 0.62), (hy_ratio, 0.08, 0.44, 0.38)]):
            col = mix_rgb(palette.shadow, palette.mist, haze)
            if setting == "rainy_city":
                span = w * 1.35
                for b in range(22):
                    bx = ((b / 22.0) * span - scroll_px * depth) % span - w * 0.15
                    bw = (0.036 + _hash01(seed, layer_idx, b * 3) * 0.034) * w
                    bh = (0.14 + _hash01(seed, layer_idx, b * 3 + 1) * 0.28) * h * (0.78 if layer_idx == 0 else 1.0)
                    p0, p1 = cam.project(bx, y_off * h - bh, depth=depth), cam.project(bx + bw, y_off * h + 20, depth=depth)
                    draw.rectangle([p0[0], p0[1], p1[0], p1[1]], fill=col + (255,))
                    if _hash01(seed, layer_idx, b * 3 + 2) > 0.62:
                        ax = (p0[0] + p1[0]) * 0.5
                        draw.line([(ax, p0[1]), (ax, p0[1] - 24)], fill=col + (255,), width=2)
                        draw.ellipse([ax - 2, p0[1] - 26, ax + 2, p0[1] - 22], fill=(255, 70, 70, 220))
                    if layer_idx == 1:
                        rows = int(bh / max(14, h * 0.028))
                        cols = max(2, int(bw / max(10, w * 0.015)))
                        for r in range(1, rows):
                            for c in range(cols):
                                if _hash01(seed + 77, b * 31 + r, c * 17 + layer_idx) > 0.66:
                                    wx = bx + (c + 0.3) * (bw / cols)
                                    wy = (y_off * h - bh) + r * (bh / max(1, rows))
                                    wp = cam.project(wx, wy, depth=depth)
                                    wcol = palette.accent_glow if _hash01(seed, b, r + c) > 0.25 else (160, 215, 255)
                                    draw.rectangle([wp[0], wp[1], wp[0] + 4, wp[1] + 5], fill=wcol + (185,))
            else:
                pts = []
                p1, p2, p3 = _hash01(seed, layer_idx, 1) * 6.28, _hash01(seed, layer_idx, 2) * 6.28, _hash01(seed, layer_idx, 3) * 6.28
                for i in range(-40, w + 80, 18):
                    nx = i / max(1.0, float(w))
                    ridge = math.sin(nx * 5.2 + p1) * 0.55 + math.sin(nx * 12.1 + p2) * 0.28 + math.sin(nx * 25.0 + p3) * 0.12
                    pts.append(cam.project(float(i), y_off * h - ridge * amp * h, depth=depth))
                pts.extend([(w + 80, h + 80), (-80, h + 80)])
                draw.polygon(pts, fill=col + (255,))

        ScenePainter.draw_mist_band(img, palette, y_center_ratio=hy_ratio + 0.02, thickness_ratio=0.16, alpha_max=95)
        g_top = int(hy_ratio * h)
        ground_col = mix_rgb(palette.shadow, palette.sky_horizon, 0.15)
        draw.rectangle([0, g_top, w, h], fill=ground_col + (255,))

        if setting == "rainy_city":
            # Raised SIDEWALK (g_top -> curb_y = 0.81*h) where the character walks cleanly!
            curb_y = int(h * 0.82)
            draw.rectangle([0, g_top, w, curb_y], fill=mix_rgb(ground_col, palette.mist, 0.14) + (255,))
            draw.line([(0, curb_y), (w, curb_y)], fill=mix_rgb(ground_col, palette.rim_light, 0.30) + (235,), width=4)

            # Scrolling streetlamps planted ON the sidewalk edge (depth=0.88)
            lamp_span = w * 1.4
            for li in range(3):
                lx = ((li * (lamp_span / 3.0) + w * 0.14 - scroll_px * 0.90) % lamp_span) - w * 0.20
                lp_top = cam.project(lx, h * 0.14, depth=0.86)
                lp_bot = cam.project(lx, curb_y - 4, depth=0.86)
                draw.line([lp_top, lp_bot], fill=(20, 24, 34, 255), width=max(5, int(w * 0.005)))
                head = (lp_top[0] + 24 * (w / 1280.0), lp_top[1] + 6)
                draw.line([lp_top, head], fill=(20, 24, 34, 255), width=max(4, int(w * 0.004)))
                ScenePainter.draw_glow(img, head, int(w * 0.13), palette.accent_glow, intensity=0.62)
                draw.ellipse([head[0] - 8, head[1] - 5, head[0] + 8, head[1] + 5], fill=(255, 245, 215, 255))
                for ri in range(6):
                    ry = curb_y + 12 + ri * ((h - curb_y) / 7.0)
                    rw = (14 + ri * 5) * (w / 1280.0)
                    rx = head[0] + math.sin(time_sec * 3.0 + ri) * 4
                    draw.line([(rx - rw, ry), (rx + rw, ry)], fill=palette.accent_glow + (max(25, 100 - ri * 10),), width=2)

            # Foreground road lane dashes + raindrop puddle rings (BELOW the sidewalk curb!)
            lane_y = int(lerp(curb_y, h, 0.55))
            for li in range(10):
                lx = ((li * 180.0 - scroll_px * 1.15) % (w + 220)) - 110
                draw.rectangle([lx, lane_y, lx + 72, lane_y + 5], fill=mix_rgb(ground_col, palette.rim_light, 0.22) + (150,))
            for pi in range(6):
                cycle = (time_sec * 1.4 + _hash01(seed, pi, 19)) % 1.0
                px = _hash01(seed, pi, 20) * w
                py = lerp(curb_y + 14, h - 14, _hash01(seed, pi, 21))
                rr = 6 + cycle * 24 * (w / 1280.0)
                draw.ellipse([px - rr, py - rr * 0.35, px + rr, py + rr * 0.35], outline=palette.rim_light + (int((1.0 - cycle) * 115),), width=2)

        elif setting in ("misty_forest", "ancient_ruins"):
            path_poly = [cam.project(w * 0.44, hy_ratio * h, 0.75), cam.project(w * 0.56, hy_ratio * h, 0.75), cam.project(w * 0.72, h, 1.0), cam.project(w * 0.28, h, 1.0)]
            draw.polygon(path_poly, fill=mix_rgb(ground_col, palette.mist, 0.18) + (210,))
            tree_col = mix_rgb(palette.shadow, (18, 28, 22), 0.45)
            for ti, tx_r in enumerate((0.14, 0.26, 0.74, 0.86)):
                tp_bot, tp_top = cam.project(tx_r * w, (hy_ratio + 0.06) * h, 0.72), cam.project(tx_r * w, (hy_ratio - 0.34) * h, 0.72)
                tw = 18 * (w / 1280.0)
                draw.polygon([(tp_top[0] - tw * 0.4, tp_top[1]), (tp_top[0] + tw * 0.4, tp_top[1]), (tp_bot[0] + tw * 0.7, tp_bot[1]), (tp_bot[0] - tw * 0.7, tp_bot[1])], fill=tree_col + (245,))
                for ci in range(4):
                    sway = math.sin(time_sec * 1.6 + ti + ci) * 5.0
                    cx, cy = tp_top[0] + (ci - 1.5) * 32 * (w / 1280.0) + sway, tp_top[1] + (_hash01(seed, ti, ci) - 0.5) * 36
                    cr = (38 + _hash01(seed, ti, ci + 10) * 24) * (w / 1280.0)
                    draw.ellipse([cx - cr, cy - cr * 0.7, cx + cr, cy + cr * 0.7], fill=mix_rgb(tree_col, palette.rim_light, 0.14) + (230,))
            ScenePainter.draw_god_rays(img, palette, (w * 0.76, -h * 0.08), count=5, alpha=30, seed=seed + 19)

    @staticmethod
    def draw_rainy_city_foreground_cars(img: Image.Image, palette: Palette, time_sec: float) -> None:
        """Draw passing cars in the FOREGROUND road lane (cleanly IN FRONT of the sidewalk!)."""
        w, h = img.size
        draw = ImageDraw.Draw(img)
        car_x = ((time_sec * 360.0 + 260.0) % (w + 1100)) - 550
        car_y = h * 0.97
        # Realistic foreground sedan scale: 4.4m long x 1.48m tall (~380x132 px at 1280x692)
        cw, ch = 380 * (w / 1280.0), 76 * (h / 692.0)
        cab_h = 56 * (h / 692.0)
        # Car body + cabin + glowing windows + wheels
        draw.rounded_rectangle([car_x, car_y - ch, car_x + cw, car_y - 12], radius=16, fill=(18, 22, 32, 240), outline=palette.ink + (240,), width=3)
        cabin = [(car_x + cw * 0.18, car_y - ch + 2), (car_x + cw * 0.74, car_y - ch + 2), (car_x + cw * 0.62, car_y - ch - cab_h), (car_x + cw * 0.30, car_y - ch - cab_h)]
        draw.polygon(cabin, fill=(24, 30, 42, 238), outline=palette.ink + (240,))
        # Tinted glass windows inside cabin
        win = [(car_x + cw * 0.24, car_y - ch - 4), (car_x + cw * 0.68, car_y - ch - 4), (car_x + cw * 0.59, car_y - ch - cab_h + 10), (car_x + cw * 0.33, car_y - ch - cab_h + 10)]
        draw.polygon(win, fill=mix_rgb(palette.sky_horizon, (32, 42, 58), 0.65) + (210,))
        # Wheels with alloy rims
        wr = 28 * (w / 1280.0)
        for wx_f in (0.22, 0.78):
            wx, wy = car_x + cw * wx_f, car_y - 16
            draw.ellipse([wx - wr, wy - wr, wx + wr, wy + wr], fill=(12, 14, 18, 255), outline=(48, 52, 62, 255), width=3)
            draw.ellipse([wx - wr * 0.45, wy - wr * 0.45, wx + wr * 0.45, wy + wr * 0.45], fill=(95, 102, 118, 230))
        # Sweeping headlight beam + glowing red taillight
        ScenePainter.draw_glow(img, (car_x + cw, car_y - ch * 0.52), int(w * 0.14), (255, 242, 195), intensity=0.58)
        ScenePainter.draw_glow(img, (car_x, car_y - ch * 0.52), int(w * 0.08), (255, 65, 65), intensity=0.55)

    @staticmethod
    def draw_mist_band(img: Image.Image, palette: Palette, y_center_ratio: float = 0.70, thickness_ratio: float = 0.18, alpha_max: int = 95) -> None:
        w, h = img.size
        yc, half = int(y_center_ratio * h), max(1, int(thickness_ratio * h * 0.5))
        dist = np.abs(np.arange(h, dtype=np.float32) - yc) / half
        falloff = np.where(dist < 1.0, np.cos(dist * (math.pi * 0.5)) ** 2, 0.0)
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = palette.mist
        rgba[:, :, 3] = (falloff * alpha_max).astype(np.uint8)[:, None]
        img.alpha_composite(Image.fromarray(rgba, mode="RGBA"))

    @staticmethod
    def draw_god_rays(img: Image.Image, palette: Palette, origin: Tuple[float, float], count: int = 5, alpha: int = 30, seed: int = 33) -> None:
        w, h = img.size
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        ox, oy = origin
        length = math.hypot(w, h) * 1.4
        for i in range(count):
            ang = math.radians(118.0 + (i - (count - 1) * 0.5) * 9.0 + (_hash01(seed, i, 1) - 0.5) * 5.0)
            hw = math.radians(2.4 + _hash01(seed, i, 2) * 2.2)
            d.polygon([(ox, oy), (ox + math.cos(ang - hw) * length, oy + math.sin(ang - hw) * length), (ox + math.cos(ang + hw) * length, oy + math.sin(ang + hw) * length)], fill=palette.rim_light + (alpha,))
        img.alpha_composite(overlay.filter(ImageFilter.GaussianBlur(radius=max(2.0, w / 260.0))))

    @staticmethod
    def draw_foreground_frame(img: Image.Image, style: str, palette: Palette, cam: Camera, time_sec: float, seed: int = 88) -> None:
        if style == "none":
            return
        w, h = img.size
        fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(fg)
        sil = mix_rgb(palette.shadow, (12, 14, 18), 0.58)
        if style in ("forest_trunks", "overhanging_vines"):
            for i in range(8):
                vx, vlen = (0.04 + _hash01(seed, i, 1) * 0.92) * w, (0.07 + _hash01(seed, i, 2) * 0.12) * h
                sway = math.sin(time_sec * 1.9 + i) * 9.0 * (w / 1280.0)
                draw.line([cam.project(vx, -10, 1.4), cam.project(vx + sway, vlen, 1.4)], fill=sil + (175,), width=max(2, int(w / 520)))
        img.alpha_composite(fg.filter(ImageFilter.GaussianBlur(radius=max(2.0, w / 420.0))))

    @staticmethod
    def apply_filmic_bloom(img: Image.Image, strength: float = 0.20) -> Image.Image:
        rgb = img.convert("RGB")
        small = rgb.resize((max(1, rgb.width // 4), max(1, rgb.height // 4)), Image.Resampling.BILINEAR)
        arr = np.asarray(small, dtype=np.float32)
        bright = np.clip((arr - 185.0) * 2.8, 0.0, 255.0).astype(np.uint8)
        glow = Image.fromarray(bright, mode="RGB").filter(ImageFilter.GaussianBlur(radius=max(2.0, small.width / 45.0))).resize(rgb.size, Image.Resampling.BILINEAR)
        return ImageChops.screen(rgb, Image.blend(Image.new("RGB", rgb.size, (0, 0, 0)), glow, strength)).convert("RGBA")


class ParticleSystem:
    def __init__(self, width: int, height: int, count: int = 55, mode: str = "clear_motes", seed: int = 42):
        self.w, self.h, self.mode = width, height, mode
        self.items = [
            {
                "x": _hash01(seed, i, 1) * width, "y": _hash01(seed, i, 2) * height,
                "vx": -140.0 if mode == "wind_streaks" else ((-42 + _hash01(seed, i, 3) * 24) if mode == "rain" else (_hash01(seed, i, 3) - 0.5) * 28),
                "vy": (360 + _hash01(seed, i, 4) * 160) if mode == "rain" else ((-26 + _hash01(seed, i, 4) * 16) if mode == "embers" else (14 + _hash01(seed, i, 4) * 22) if mode in ("falling_leaves", "snow") else (_hash01(seed, i, 4) - 0.5) * 10),
                "size": (2.0 + _hash01(seed, i, 5) * 3.0) * (width / 1280.0), "phase": _hash01(seed, i, 6) * 6.28,
            }
            for i in range(count)
        ]

    def draw(self, img: Image.Image, time_sec: float, color: Tuple[int, int, int], alpha: int = 160) -> None:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for p in self.items:
            x = (p["x"] + p["vx"] * time_sec + math.sin(time_sec * 1.7 + p["phase"]) * (3.0 if self.mode == "rain" else 14.0)) % self.w
            y = (p["y"] + p["vy"] * time_sec) % self.h
            r = p["size"]
            if self.mode == "rain":
                d.line([(x, y), (x - 4, y + r * 5.2)], fill=color + (alpha,), width=max(1, int(r * 0.45)))
            elif self.mode == "wind_streaks":
                d.line([(x, y), (x + r * 14.0, y)], fill=color + (min(255, alpha // 2),), width=max(1, int(r * 0.4)))
            else:
                d.ellipse([x - r, y - r, x + r, y + r], fill=color + (alpha,))
        img.alpha_composite(overlay)


class FilmAssembler:
    def __init__(self, output_mp4: str, width: int = 1280, height: int = 692, fps: int = 60, crf: int = 20):
        self.output_mp4, self.w, self.h, self.fps, self.crf = output_mp4, width, height, fps, crf
        self._vignette = self._build_vignette()
        self._proc: Optional[subprocess.Popen] = None

    def _build_vignette(self) -> Image.Image:
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        dist = np.clip(np.sqrt(((xx / self.w - 0.5) * 2.0) ** 2 + ((yy / self.h - 0.5) * 2.0) ** 2), 0.0, 1.45)
        rgba = np.zeros((self.h, self.w, 4), dtype=np.uint8)
        rgba[:, :, 3] = np.clip((dist - 0.68) * 100.0, 0, 78).astype(np.uint8)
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
            frame.alpha_composite(Image.new("RGBA", (self.w, self.h), fade_color + (int(max(0.0, min(1.0, fade_amount)) * 255),)))
        assert self._proc is not None and self._proc.stdin is not None
        self._proc.stdin.write(frame.convert("RGB").tobytes())

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._proc is not None:
            if self._proc.stdin:
                self._proc.stdin.close()
                self._proc.stdin = None
            err = self._proc.stderr.read() if self._proc.stderr else b""
            self._proc.wait()
            if self._proc.returncode != 0 and exc_type is None:
                raise RuntimeError(f"FFmpeg encoding failed: {err.decode('utf-8', errors='replace')}")


def cinema_ease_personality(t: float, personality: str = 'premium', direction: str = 'enter') -> float:
    return ease_personality(t, personality=personality, direction=direction)

def cinema_min_hold(text: str, spoken_sec: float = 0.0) -> float:
    return readability_hold_sec(text, spoken_sec=spoken_sec)

def cinema_export_gif(mp4_path: str, gif_path: str, width: int = 480, fps: int = 12, max_sec: float = 6.0) -> str:
    return export_mp4_to_gif(mp4_path, gif_path, width=width, fps=fps, max_sec=max_sec)
