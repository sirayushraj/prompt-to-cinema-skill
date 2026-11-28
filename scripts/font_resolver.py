#!/usr/bin/env python3
"""
font_resolver.py — Universal Premium Typography Resolver (v26.0)
Always prioritizes Inter Display / Inter / SF Pro / Helvetica Neue over generic Linux DejaVu.
Works across Linux, macOS, and Windows with safe fallback.
"""
from __future__ import annotations

import os
from typing import Optional
from PIL import ImageFont

DISPLAY_BOLD_CANDIDATES = [
    "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
    "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf",
    "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
    "/usr/share/fonts/truetype/inter/InterDisplay-Bold.ttf",
    "/System/Library/Fonts/SFNSDisplay.ttf",
    "/Library/Fonts/InterDisplay-Bold.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

DISPLAY_REGULAR_CANDIDATES = [
    "/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf",
    "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf",
    "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "/usr/share/fonts/opentype/inter/Inter-Light.otf",
    "/System/Library/Fonts/SFNS.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

MONO_BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
]

MONO_REGULAR_CANDIDATES = [
    "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def load_premium_font(size: int, bold: bool = True, mono: bool = False) -> ImageFont.FreeTypeFont:
    """Return the highest-taste installed font (Inter Display / Inter first)."""
    if mono:
        cands = MONO_BOLD_CANDIDATES if bold else MONO_REGULAR_CANDIDATES
    else:
        cands = DISPLAY_BOLD_CANDIDATES if bold else DISPLAY_REGULAR_CANDIDATES
    for path in cands:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


if __name__ == "__main__":
    f = load_premium_font(48, bold=True)
    print("Resolved premium font:", getattr(f, "path", str(f)))
