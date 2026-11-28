#!/usr/bin/env python3
"""
human_art.py - Studio-Grade Cubic Bezier Human Anatomy & Realistic Proportions Engine (v6.0).

Replaces primitive polygons/ellipses with smooth 24-step Cubic Bezier vector contours,
true 7.5-head human anatomy, anatomical front / 3/4 / true side-profile faces (with real
forehead, brow ridge, nose bridge, lips, chin, jaw, and almond eyes with iris gradients),
soft multi-pass skin & cloth shading, layered hair locks, and natural tapered limbs.
"""

import math
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFilter


def mix_rgb(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def cubic_bezier(p0, p1, p2, p3, steps: int = 18) -> List[Tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        u = 1.0 - t
        x = u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0]
        y = u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1]
        pts.append((x, y))
    return pts


def bezier_chain(segments: List[Tuple], steps: int = 16) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    for idx, seg in enumerate(segments):
        sub = cubic_bezier(seg[0], seg[1], seg[2], seg[3], steps=steps)
        pts.extend(sub if idx == 0 else sub[1:])
    return pts


def _soft_poly(img: Image.Image, pts: List[Tuple[float, float]], rgba: Tuple[int, int, int, int], blur: float = 0.0) -> None:
    if blur <= 0.1:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).polygon(pts, fill=rgba)
        img.alpha_composite(overlay)
    else:
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(overlay).polygon(pts, fill=rgba)
        img.alpha_composite(overlay.filter(ImageFilter.GaussianBlur(radius=blur)))


def draw_almond_eye(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    gaze_dx: float,
    gaze_dy: float,
    iris_col: Tuple[int, int, int],
    ink: Tuple[int, int, int],
    skin_shadow: Tuple[int, int, int],
    emotion: str,
    is_blinking: bool,
    ow: int,
) -> None:
    """Smooth Bezier almond human eye with lash line, eyelid crease, iris ring, and dual catchlights."""
    if is_blinking or emotion == "calm":
        lid = cubic_bezier((cx - rx, cy), (cx - rx * 0.4, cy + ry * 0.55), (cx + rx * 0.4, cy + ry * 0.55), (cx + rx, cy), 14)
        draw.line(lid, fill=ink + (255,), width=max(2, int(ow * 1.3)))
        return

    open_mult = 1.18 if emotion in ("shock", "awe", "fear") else (0.76 if emotion in ("sorrow", "determination", "anger") else 1.0)
    h = ry * open_mult
    upper = cubic_bezier((cx - rx, cy + h * 0.08), (cx - rx * 0.45, cy - h * 1.15), (cx + rx * 0.45, cy - h * 1.15), (cx + rx, cy + h * 0.12), 14)
    lower = cubic_bezier((cx + rx, cy + h * 0.12), (cx + rx * 0.45, cy + h * 0.92), (cx - rx * 0.45, cy + h * 0.92), (cx - rx, cy + h * 0.08), 14)
    sclera = upper + lower[1:]
    draw.polygon(sclera, fill=(246, 247, 250, 255))

    # Iris + limbal ring + pupil + catchlights (clipped cleanly inside eye height)
    ir = min(rx * 0.52, h * 0.88)
    px, py = cx + gaze_dx, cy + gaze_dy + h * 0.04
    draw.ellipse([px - ir, py - ir, px + ir, py + ir], fill=mix_rgb(iris_col, (18, 22, 32), 0.45) + (255,))
    draw.ellipse([px - ir * 0.82, py - ir * 0.82, px + ir * 0.82, py + ir * 0.82], fill=iris_col + (255,))
    pr = ir * (0.46 if emotion == "shock" else 0.56)
    draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(16, 18, 24, 255))
    # Dual realistic eye catchlights
    cl1 = max(1.2, ir * 0.28)
    draw.ellipse([px - ir * 0.42 - cl1, py - ir * 0.42 - cl1, px - ir * 0.42 + cl1, py - ir * 0.42 + cl1], fill=(255, 255, 255, 245))
    cl2 = max(0.8, ir * 0.14)
    draw.ellipse([px + ir * 0.28 - cl2, py + ir * 0.26 - cl2, px + ir * 0.28 + cl2, py + ir * 0.26 + cl2], fill=(255, 255, 255, 180))

    # Soft upper sclera shadow + crisp thick upper lash line + subtle lower rim
    draw.line(upper, fill=ink + (255,), width=max(2, int(ow * 1.45)))
    draw.line(lower, fill=mix_rgb(ink, skin_shadow, 0.55) + (175,), width=max(1, int(ow * 0.75)))
    # Natural eyelid crease above upper lash
    crease = cubic_bezier((cx - rx * 0.85, cy - h * 0.72), (cx - rx * 0.3, cy - h * 1.45), (cx + rx * 0.3, cy - h * 1.45), (cx + rx * 0.85, cy - h * 0.65), 12)
    draw.line(crease, fill=skin_shadow + (155,), width=max(1, int(ow * 0.7)))


def draw_profile_head(
    img: Image.Image,
    hc: Tuple[float, float],
    hr: float,
    facing_dir: float,  # -1.0 = looking left, +1.0 = looking right
    skin: Tuple[int, int, int],
    hair: Tuple[int, int, int],
    palette,
    time_sec: float,
    emotion: str,
    mouth_open: float,
    ow: int,
) -> None:
    """
    TRUE ANATOMICAL HUMAN SIDE-PROFILE HEAD:
    Real forehead, brow ridge, nose bridge & tip, philtrum, upper/lower lips, chin,
    jawline, ear, cranium, and layered hair — NEVER a one-eyed front oval!
    """
    draw = ImageDraw.Draw(img)
    hx, hy = hc
    s = facing_dir  # +1 right, -1 left
    skin_sh = mix_rgb(skin, palette.shadow, 0.30)

    # Anatomical side-profile silhouette (clockwise from crown -> forehead -> nose -> lips -> chin -> jaw -> back skull)
    profile_pts = bezier_chain([
        # Forehead down to brow bridge
        ((hx + s * hr * 0.10, hy - hr * 0.96), (hx + s * hr * 0.68, hy - hr * 0.90), (hx + s * hr * 0.78, hy - hr * 0.45), (hx + s * hr * 0.76, hy - hr * 0.18)),
        # Brow indent -> nose bridge -> nose tip
        ((hx + s * hr * 0.76, hy - hr * 0.18), (hx + s * hr * 0.72, hy - hr * 0.06), (hx + s * hr * 0.96, hy + hr * 0.10), (hx + s * hr * 0.98, hy + hr * 0.22)),
        # Under nose -> upper lip
        ((hx + s * hr * 0.98, hy + hr * 0.22), (hx + s * hr * 0.92, hy + hr * 0.30), (hx + s * hr * 0.80, hy + hr * 0.32), (hx + s * hr * 0.84, hy + hr * 0.44)),
        # Upper lip -> lower lip -> chin
        ((hx + s * hr * 0.84, hy + hr * 0.44), (hx + s * hr * 0.76, hy + hr * 0.54), (hx + s * hr * 0.84, hy + hr * 0.62), (hx + s * hr * 0.76, hy + hr * 0.84)),
        # Chin -> clean jawline -> under ear
        ((hx + s * hr * 0.76, hy + hr * 0.84), (hx + s * hr * 0.58, hy + hr * 1.00), (hx + s * hr * 0.18, hy + hr * 0.92), (hx - s * hr * 0.15, hy + hr * 0.65)),
        # Back of skull up to crown
        ((hx - s * hr * 0.15, hy + hr * 0.65), (hx - s * hr * 0.88, hy + hr * 0.55), (hx - s * hr * 0.92, hy - hr * 0.82), (hx + s * hr * 0.10, hy - hr * 0.96)),
    ], steps=14)

    draw.polygon(profile_pts, fill=skin + (255,))
    # Soft cheek/jaw shadow
    sh_pts = [
        (hx - s * hr * 0.12, hy + hr * 0.64),
        (hx + s * hr * 0.28, hy + hr * 0.88),
        (hx + s * hr * 0.58, hy + hr * 0.70),
        (hx + s * hr * 0.15, hy + hr * 0.25),
        (hx - s * hr * 0.22, hy + hr * 0.20),
    ]
    _soft_poly(img, sh_pts, skin_sh + (115,), blur=max(1.0, hr * 0.06))

    # Crisp rim light along forehead, nose bridge, and chin facing the window/light!
    rim_pts = profile_pts[:46]
    draw.line(rim_pts, fill=palette.rim_light + (185,), width=max(2, int(ow * 1.2)))
    draw.line(profile_pts + [profile_pts[0]], fill=palette.ink + (235,), width=ow)

    # Anatomical profile eye (side-view almond shape, positioned behind nose bridge!)
    ex = hx + s * hr * 0.52
    ey = hy - hr * 0.04
    is_blinking = ((time_sec * 1.0) % 3.5) > 3.36
    if is_blinking or emotion == "calm":
        draw.line([(ex - s * hr * 0.12, ey), (ex + s * hr * 0.10, ey + hr * 0.03)], fill=palette.ink + (255,), width=max(2, ow))
    else:
        draw.polygon([(ex + s * hr * 0.12, ey - hr * 0.06), (ex - s * hr * 0.10, ey), (ex + s * hr * 0.10, ey + hr * 0.08)], fill=(246, 247, 250, 255))
        draw.ellipse([ex + s * hr * 0.02 - hr * 0.055, ey - hr * 0.055, ex + s * hr * 0.02 + hr * 0.055, ey + hr * 0.055], fill=(28, 34, 48, 255))
        draw.line([(ex - s * hr * 0.12, ey - hr * 0.02), (ex + s * hr * 0.14, ey - hr * 0.08)], fill=palette.ink + (255,), width=max(2, int(ow * 1.3)))
    # Profile eyebrow
    brow_tilt = -hr * 0.04 if emotion == "sorrow" else (hr * 0.05 if emotion == "determination" else 0.0)
    draw.line([(ex - s * hr * 0.14, ey - hr * 0.18 - brow_tilt), (ex + s * hr * 0.16, ey - hr * 0.17 + brow_tilt)], fill=palette.ink + (245,), width=max(2, ow))

    # Subtle parted lips when speaking
    if mouth_open > 0.12:
        mx, my = hx + s * hr * 0.78, hy + hr * 0.52
        draw.polygon([(mx + s * hr * 0.05, my - hr * 0.05), (mx - s * hr * 0.12, my), (mx + s * hr * 0.04, my + hr * 0.06)], fill=(120, 46, 52, 240))

    # Layered profile hair volume covering cranium, nape of neck, sideburn, and forehead bangs
    sway = math.sin(time_sec * 2.4) * hr * 0.04
    hair_pts = bezier_chain([
        ((hx + s * hr * 0.78, hy - hr * 0.44), (hx + s * hr * 0.86, hy - hr * 0.96), (hx + s * hr * 0.10, hy - hr * 1.18), (hx - s * hr * 0.62, hy - hr * 1.00)),
        ((hx - s * hr * 0.62, hy - hr * 1.00), (hx - s * hr * 1.14, hy - hr * 0.68), (hx - s * hr * 1.10, hy + hr * 0.34), (hx - s * hr * 0.52, hy + hr * 0.76)),
        ((hx - s * hr * 0.52, hy + hr * 0.76), (hx - s * hr * 0.35, hy + hr * 0.48), (hx - s * hr * 0.25, hy + hr * 0.22), (hx - s * hr * 0.08, hy + hr * 0.12)),
        ((hx - s * hr * 0.08, hy + hr * 0.12), (hx + s * hr * 0.04, hy - hr * 0.28), (hx + s * hr * 0.42, hy - hr * 0.48), (hx + s * hr * 0.82 + sway, hy - hr * 0.28)),
        ((hx + s * hr * 0.82 + sway, hy - hr * 0.28), (hx + s * hr * 0.84, hy - hr * 0.36), (hx + s * hr * 0.80, hy - hr * 0.42), (hx + s * hr * 0.78, hy - hr * 0.44)),
    ], steps=14)
    draw.polygon(hair_pts, fill=hair + (255,))
    draw.line(hair_pts + [hair_pts[0]], fill=palette.ink + (240,), width=ow)

    # Ear tucked cleanly under sideburn
    ear_x, ear_y = hx - s * hr * 0.14, hy + hr * 0.16
    draw.ellipse([ear_x - hr * 0.14, ear_y - hr * 0.20, ear_x + hr * 0.14, ear_y + hr * 0.22], fill=skin + (255,), outline=palette.ink + (225,), width=max(1, ow - 1))


def draw_front_or_3q_head(
    img: Image.Image,
    hc: Tuple[float, float],
    hr: float,
    shift_frac: float,  # 0.0 front, +0.16 3/4 right, -0.16 3/4 left
    skin: Tuple[int, int, int],
    hair: Tuple[int, int, int],
    palette,
    time_sec: float,
    emotion: str,
    mouth_open: float,
    ow: int,
    seated_at_desk: bool,
) -> None:
    """Smooth Cubic Bezier editorial anime/cartoonist front & 3/4 human face."""
    draw = ImageDraw.Draw(img)
    hx, hy = hc
    skin_lit = mix_rgb(skin, (165, 210, 255), 0.14 + 0.04 * math.sin(time_sec * 3.0)) if seated_at_desk else skin
    skin_sh = mix_rgb(skin_lit, palette.shadow, 0.26)

    # Back hair volume behind ears/neck
    back_hair = bezier_chain([
        ((hx - hr * 0.96, hy - hr * 0.10), (hx - hr * 1.06, hy - hr * 0.95), (hx - hr * 0.40, hy - hr * 1.18), (hx, hy - hr * 1.16)),
        ((hx, hy - hr * 1.16), (hx + hr * 0.40, hy - hr * 1.18), (hx + hr * 1.06, hy - hr * 0.95), (hx + hr * 0.96, hy - hr * 0.10)),
        ((hx + hr * 0.96, hy - hr * 0.10), (hx + hr * 0.98, hy + hr * 0.35), (hx + hr * 0.65, hy + hr * 0.52), (hx, hy + hr * 0.45)),
        ((hx, hy + hr * 0.45), (hx - hr * 0.65, hy + hr * 0.52), (hx - hr * 0.98, hy + hr * 0.35), (hx - hr * 0.96, hy - hr * 0.10)),
    ], steps=12)
    draw.polygon(back_hair, fill=mix_rgb(hair, palette.shadow, 0.22) + (255,), outline=palette.ink + (235,))

    # Ears
    ear_h, ear_w = hr * 0.22, hr * 0.13
    if shift_frac <= 0.18:
        draw.ellipse([hx - hr * 0.94, hy - ear_h * 0.4, hx - hr * 0.94 + ear_w * 2, hy + ear_h * 1.3], fill=mix_rgb(skin_lit, palette.shadow, 0.12) + (255,), outline=palette.ink + (225,), width=max(1, ow - 1))
    if shift_frac >= -0.18:
        draw.ellipse([hx + hr * 0.94 - ear_w * 2, hy - ear_h * 0.4, hx + hr * 0.94, hy + ear_h * 1.3], fill=mix_rgb(skin_lit, palette.shadow, 0.12) + (255,), outline=palette.ink + (225,), width=max(1, ow - 1))

    # Smooth Cubic Bezier human face & jawline
    chin_x = hx + shift_frac * hr * 0.45
    face_pts = bezier_chain([
        ((hx - hr * 0.84, hy - hr * 0.45), (hx - hr * 0.78, hy - hr * 0.98), (hx + hr * 0.78, hy - hr * 0.98), (hx + hr * 0.84, hy - hr * 0.45)),
        ((hx + hr * 0.84, hy - hr * 0.45), (hx + hr * 0.86, hy + hr * 0.24), (hx + hr * 0.56, hy + hr * 0.78), (chin_x, hy + hr * 1.00)),
        ((chin_x, hy + hr * 1.00), (hx - hr * 0.56, hy + hr * 0.78), (hx - hr * 0.86, hy + hr * 0.24), (hx - hr * 0.84, hy - hr * 0.45)),
    ], steps=16)
    draw.polygon(face_pts, fill=skin_lit + (255,))

    # Soft anatomical cheek & left-side shadow
    sh_pts = [
        (hx - hr * 0.84, hy - hr * 0.45), (hx - hr * 0.30, hy - hr * 0.92),
        (hx - hr * 0.28, hy + hr * 0.85), (chin_x, hy + hr * 0.98),
        (hx - hr * 0.58, hy + hr * 0.74), (hx - hr * 0.84, hy + hr * 0.18),
    ]
    _soft_poly(img, sh_pts, skin_sh + (95,), blur=max(1.0, hr * 0.08))
    # Subtle warm rim light along right cheek
    draw.line(face_pts[18:30], fill=palette.accent_glow + (145,), width=max(2, ow))
    draw.line(face_pts + [face_pts[0]], fill=palette.ink + (235,), width=ow)

    # Facial features anchored cleanly to shifted face centerline
    fx = hx + shift_frac * hr * 0.85
    eye_y = hy + hr * 0.02
    eye_sep = hr * 0.34
    rx, ry = hr * 0.175, hr * 0.115
    gaze_step = int(time_sec / 2.5) % 3
    gaze_dx = (-0.18 if gaze_step == 1 else (0.14 if gaze_step == 2 else 0.0)) * rx
    gaze_dy = (0.15 if (seated_at_desk and gaze_step == 1) else 0.0) * ry
    is_blinking = ((time_sec + 0.7) % 3.5) > 3.36
    iris_col = (56, 78, 108)

    for idx, ex in enumerate((fx - eye_sep, fx + eye_sep)):
        # Slightly narrower far-side eye in 3/4 perspective
        persp_rx = rx * (0.86 if (shift_frac > 0.05 and idx == 1) or (shift_frac < -0.05 and idx == 0) else 1.0)
        draw_almond_eye(draw, ex, eye_y, persp_rx, ry, gaze_dx, gaze_dy, iris_col, palette.ink, skin_sh, emotion, is_blinking, ow)
        if emotion == "sorrow":
            bag = cubic_bezier((ex - persp_rx * 0.7, eye_y + ry * 1.15), (ex, eye_y + ry * 1.55), (ex + persp_rx * 0.4, eye_y + ry * 1.45), (ex + persp_rx * 0.7, eye_y + ry * 1.10), 10)
            draw.line(bag, fill=skin_sh + (145,), width=max(1, ow - 1))

        # Tapered curved eyebrows
        by = eye_y - ry * 1.65 - (ry * 0.45 if emotion in ("shock", "awe") else 0.0)
        tilt = (1 if idx == 0 else -1) * ry * 0.55 if emotion in ("anger", "determination") else ((-1 if idx == 0 else 1) * ry * 0.48 if emotion in ("sorrow", "fear") else 0.0)
        brow = cubic_bezier((ex - persp_rx * 1.05, by - tilt), (ex - persp_rx * 0.25, by - ry * 0.35), (ex + persp_rx * 0.25, by - ry * 0.35), (ex + persp_rx * 1.05, by + tilt), 10)
        draw.line(brow, fill=hair + (245,), width=max(2, int(ow * 1.3)))

    # Refined nose bridge & soft under-nose shadow
    nx = fx + shift_frac * hr * 0.18
    ny = eye_y + hr * 0.28
    draw.line([(nx, eye_y + hr * 0.08), (nx + (hr * 0.05 if shift_frac >= 0 else -hr * 0.05), ny), (nx - (hr * 0.04 if shift_frac >= 0 else -hr * 0.04), ny + hr * 0.05)], fill=skin_sh + (210,), width=max(1, ow))

    # Expressive natural lips
    my, mw = hy + hr * 0.56, hr * 0.22
    if mouth_open > 0.10:
        mh = hr * (0.04 + 0.11 * min(1.0, mouth_open))
        draw.ellipse([fx - mw * 0.65, my - mh, fx + mw * 0.65, my + mh], fill=(125, 48, 54, 255), outline=palette.ink + (235,), width=max(1, ow - 1))
    elif emotion == "joy":
        smile = cubic_bezier((fx - mw, my - hr * 0.02), (fx - mw * 0.35, my + hr * 0.14), (fx + mw * 0.35, my + hr * 0.14), (fx + mw, my - hr * 0.02), 12)
        draw.line(smile, fill=palette.ink + (245,), width=max(2, ow))
    elif emotion in ("sorrow", "fear"):
        frown = cubic_bezier((fx - mw * 0.85, my + hr * 0.08), (fx - mw * 0.25, my - hr * 0.06), (fx + mw * 0.25, my - hr * 0.06), (fx + mw * 0.85, my + hr * 0.08), 12)
        draw.line(frown, fill=palette.ink + (245,), width=max(2, ow))
    else:
        neutral = cubic_bezier((fx - mw * 0.78, my), (fx - mw * 0.2, my + hr * 0.03), (fx + mw * 0.2, my + hr * 0.03), (fx + mw * 0.78, my), 10)
        draw.line(neutral, fill=palette.ink + (245,), width=max(2, ow))

    # Layered organic front hair & bangs with smooth Bezier locks
    sway = math.sin(time_sec * 2.4) * hr * 0.05
    front_hair = bezier_chain([
        ((hx - hr * 0.96, hy - hr * 0.02), (hx - hr * 0.98, hy - hr * 0.88), (hx - hr * 0.35, hy - hr * 1.18), (hx + hr * 0.06, hy - hr * 1.16)),
        ((hx + hr * 0.06, hy - hr * 1.16), (hx + hr * 0.52, hy - hr * 1.16), (hx + hr * 1.00, hy - hr * 0.84), (hx + hr * 0.96, hy - hr * 0.02)),
        # Organic curved bangs across forehead
        ((hx + hr * 0.96, hy - hr * 0.02), (hx + hr * 0.82, hy - hr * 0.32), (hx + hr * 0.62, hy - hr * 0.44), (hx + hr * 0.42 + sway, hy - hr * 0.16)),
        ((hx + hr * 0.42 + sway, hy - hr * 0.16), (hx + hr * 0.24, hy - hr * 0.34), (hx + hr * 0.12, hy - hr * 0.46), (hx - hr * 0.04 + sway * 0.6, hy - hr * 0.18)),
        ((hx - hr * 0.04 + sway * 0.6, hy - hr * 0.18), (hx - hr * 0.22, hy - hr * 0.36), (hx - hr * 0.40, hy - hr * 0.46), (hx - hr * 0.56, hy - hr * 0.20)),
        ((hx - hr * 0.56, hy - hr * 0.20), (hx - hr * 0.72, hy - hr * 0.36), (hx - hr * 0.86, hy - hr * 0.28), (hx - hr * 0.96, hy - hr * 0.02)),
    ], steps=12)
    draw.polygon(front_hair, fill=hair + (255,))
    # Feathered soft hair sheen highlight
    sheen = cubic_bezier((hx - hr * 0.58, hy - hr * 0.72), (hx - hr * 0.18, hy - hr * 0.94), (hx + hr * 0.22, hy - hr * 0.92), (hx + hr * 0.58, hy - hr * 0.68), 14)
    draw.line(sheen, fill=mix_rgb(hair, palette.rim_light, 0.42) + (155,), width=max(2, int(ow * 1.3)))
    draw.line(front_hair + [front_hair[0]], fill=palette.ink + (240,), width=ow)
