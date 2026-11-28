#!/usr/bin/env python3
"""
cinema_postfx.py - Dynamic Environmental Screen Lighting, Vignette & Organic Film Grain (v21.0).

Elevates flat 2D animation into moody, live-action-grade cinema:
  - apply_screen_light_cast(): Casts dynamic colored monitor/environmental light (cold blue,
    waveform green, harsh EKG red) onto a character's face & silhouette so they live INSIDE
    the room's lighting rather than sitting flat on top of it.
  - apply_thriller_postfx(): Fast vectorized NumPy heavy radial vignette + organic 35mm film
    grain (seeded per frame for authentic cinema texture without flicker artifacts).
"""

from typing import Tuple

import numpy as np
from PIL import Image


def apply_screen_light_cast(
    img: Image.Image,
    light_rgb: Tuple[int, int, int],
    intensity: float = 0.32,
    origin_norm: Tuple[float, float] = (0.50, 0.78),
    radius_norm: float = 0.62,
) -> Image.Image:
    """Cast a soft directional screen-glow light wash from the monitor onto the foreground subject."""
    if intensity <= 0.01:
        return img
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(1, w)) - origin_norm[0]
    ny = (yy / max(1, h)) - origin_norm[1]
    dist = np.sqrt(nx * nx * 1.15 + ny * ny * 1.35)
    falloff = np.clip(1.0 - dist / max(0.1, radius_norm), 0.0, 1.0) ** 1.8

    # Weight light cast more strongly on midtone/lit pixels (face, hoodie, headphones) than pure black void
    luma = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]) / 255.0
    surface_mask = np.clip(luma * 1.6 + 0.18, 0.0, 1.0)
    weight = (falloff * surface_mask * intensity)[:, :, None]

    light_vec = np.array(light_rgb, dtype=np.float32).reshape(1, 1, 3)
    # Screen-blend + subtle additive rim tint
    out = arr * (1.0 - weight * 0.45) + light_vec * weight * 0.85
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def apply_thriller_postfx(
    img: Image.Image,
    vignette_strength: float = 0.62,
    grain_amount: float = 7.5,
    frame_seed: int = 0,
) -> Image.Image:
    """Apply heavy atmospheric radial vignette and subtle organic 35mm film grain."""
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape

    # Heavy moody vignette (darkened edges pulling focus to the center)
    if vignette_strength > 0.01:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx / max(1, w) - 0.5) * 2.0
        ny = (yy / max(1, h) - 0.5) * 2.0
        r2 = nx * nx * 0.82 + ny * ny * 1.05
        vig = 1.0 - vignette_strength * np.clip((r2 - 0.22) / 1.25, 0.0, 1.0) ** 1.35
        arr *= vig[:, :, None]

    # Subtle 2x2 organic monochrome cinema film grain
    if grain_amount > 0.1:
        rng = np.random.default_rng(10007 + frame_seed * 97)
        gh, gw = max(1, h // 2), max(1, w // 2)
        g_small = rng.normal(0.0, grain_amount, size=(gh, gw, 1)).astype(np.float32)
        g_full = np.repeat(np.repeat(g_small, 2, axis=0), 2, axis=1)[:h, :w, :]
        arr += g_full

    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
