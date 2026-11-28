#!/usr/bin/env python3
"""
pro_ui_renderer.py - Pro-Grade Technical Software & DAW UI Renderer (v21.0).

Replaces simplified cartoon sliders with authentic iZotope RX / Pro Tools-grade interfaces:
  - Left track headers (M / S / R badges, track ID, live dB meter)
  - Multi-layer audio view: crisp waveform + live spectral frequency heatmap underneath
  - Real-time animated Parametric EQ curve with movable Q-nodes (replaces basic progress bars!)
  - Right vertical mixer channel strip with fader ticks & LED peak meters
  - Strictly diegetic monitor bezel framing so telemetry always lives ON a physical screen.
"""

import math
import os
from typing import Tuple

from PIL import Image, ImageDraw, ImageFont


def _mono_font(size: int, bold: bool = True):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    if os.path.isfile(p):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def draw_pro_daw_screen(
    img: Image.Image,
    box: Tuple[int, int, int, int],
    t: float,
    mode: str = "voice",
    eq_progress: float = 0.0,
    bg_isolate_clicked: bool = False,
    gain_norm: float = 0.0,
    header_title: str = "RX STUDIO PRO · TRACK 04 · 48kHz / 24-BIT",
) -> None:
    """Draw a gritty, authentic Pro Tools / iZotope RX-style DAW interface inside a physical monitor bezel."""
    d = ImageDraw.Draw(img, "RGBA")
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    f_xs = _mono_font(11, True)
    f_sm = _mono_font(13, True)
    f_md = _mono_font(16, True)

    # Physical dark monitor bezel + subtle rim highlight
    d.rounded_rectangle([x0 - 8, y0 - 8, x1 + 8, y1 + 8], radius=14, fill=(10, 13, 19, 255), outline=(44, 60, 82, 255), width=3)
    d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(11, 15, 22, 255), outline=(30, 44, 62, 255), width=2)

    # Top Transport & Timecode Bar
    top_h = 34
    d.rectangle([x0 + 2, y0 + 2, x1 - 2, y0 + top_h], fill=(18, 24, 34, 255))
    d.line([(x0, y0 + top_h), (x1, y0 + top_h)], fill=(36, 52, 72, 255), width=1)
    d.text((x0 + 14, y0 + 10), header_title, fill=(154, 194, 228, 240), font=f_sm)
    tc = f"00:04:12:{int((t * 24) % 24):02d}" if mode in ("ekg", "flatline") else f"00:00:{int(t):02d}:{int((t * 24) % 24):02d}"
    d.rounded_rectangle([x1 - 134, y0 + 6, x1 - 12, y0 + 28], radius=4, fill=(6, 10, 16, 255), outline=(44, 72, 98, 255), width=1)
    d.text((x1 - 73, y0 + 17), tc, fill=(52, 232, 138, 255) if mode != "ekg" else (248, 86, 94, 255), font=f_xs, anchor="mm")

    # Left Track Header Column (M / S / R buttons + Track Names)
    lh_w = int(w * 0.17)
    mx_w = int(w * 0.13)
    cx0, cx1 = x0 + lh_w, x1 - mx_w
    cy0, cy1 = y0 + top_h + 6, y1 - 8

    d.rectangle([x0 + 2, y0 + top_h + 1, cx0 - 2, y1 - 2], fill=(15, 20, 29, 255))
    d.line([(cx0 - 2, y0 + top_h), (cx0 - 2, y1)], fill=(34, 48, 66, 255), width=1)

    tracks = [("TRK 01 · ROOM", False, bg_isolate_clicked), ("TRK 04 · VOCAL", True, not bg_isolate_clicked), ("BUS A · MASTER", False, False)]
    tr_h = max(44, (cy1 - cy0) // 3 - 6)
    for idx, (tname, is_rec, is_solo) in enumerate(tracks):
        ty = cy0 + idx * (tr_h + 4)
        d.rounded_rectangle([x0 + 8, ty, cx0 - 8, ty + tr_h], radius=5, fill=(22, 30, 42, 255) if is_solo else (17, 23, 33, 255), outline=(56, 189, 248, 180) if is_solo else (34, 46, 62, 255), width=1)
        d.text((x0 + 14, ty + 8), tname, fill=(220, 234, 248, 240), font=f_xs)
        # M / S / R micro buttons
        for b_i, (bl, bcol) in enumerate((("M", (72, 84, 102)), ("S", (245, 183, 0) if is_solo else (72, 84, 102)), ("R", (224, 62, 62) if is_rec else (72, 84, 102)))):
            bx = x0 + 14 + b_i * 24
            d.rounded_rectangle([bx, ty + 26, bx + 19, ty + 42], radius=3, fill=(*bcol, 235))
            d.text((bx + 9, ty + 34), bl, fill=(10, 14, 20, 255) if bcol != (72, 84, 102) else (220, 230, 240, 255), font=f_xs, anchor="mm")

    # Right Mixer Fader & Live Stereo Peak LED Strip
    d.rectangle([cx1 + 2, y0 + top_h + 1, x1 - 2, y1 - 2], fill=(15, 20, 29, 255))
    d.line([(cx1 + 2, y0 + top_h), (cx1 + 2, y1)], fill=(34, 48, 66, 255), width=1)
    d.text(((cx1 + x1) // 2, cy0 + 8), "MIXER", fill=(138, 162, 188, 220), font=f_xs, anchor="mm")

    # Vertical fader rail + sliding cap
    fx = cx1 + int(mx_w * 0.34)
    fy0, fy1 = cy0 + 26, cy1 - 26
    d.line([(fx, fy0), (fx, fy1)], fill=(48, 64, 84, 255), width=4)
    for tick in range(8):
        ty = fy0 + int((fy1 - fy0) * (tick / 7.0))
        d.line([(fx - 10, ty), (fx - 4, ty)], fill=(78, 96, 118, 200), width=1)
    fader_y = int(fy1 - (fy1 - fy0) * (0.25 + 0.65 * max(eq_progress, gain_norm)))
    d.rounded_rectangle([fx - 11, fader_y - 7, fx + 11, fader_y + 7], radius=3, fill=(214, 224, 236, 255), outline=(14, 18, 26, 255), width=2)

    # Live Stereo LED Level Meter next to fader
    mx_bar = cx1 + int(mx_w * 0.68)
    lvl = 0.08 if mode == "flatline" else (0.86 if mode == "ekg" else (0.55 + 0.25 * math.sin(t * 11.0)))
    for seg in range(18):
        frac = seg / 18.0
        sy = fy1 - int((fy1 - fy0) * frac)
        if frac <= lvl:
            scol = (239, 68, 68, 255) if frac > 0.80 else ((245, 183, 0, 255) if frac > 0.58 else (52, 232, 138, 255))
        else:
            scol = (26, 36, 48, 255)
        d.rectangle([mx_bar - 7, sy - 4, mx_bar + 7, sy], fill=scol)

    # Center Pane: Top = Waveform, Middle = Spectral Frequency Heatmap, Bottom = Real-Time Parametric EQ / Controls
    cw = cx1 - cx0 - 16
    wx0, wx1 = cx0 + 8, cx1 - 8
    wf_h = int((cy1 - cy0) * 0.36)
    sp_h = int((cy1 - cy0) * 0.24)
    wy0, wy1 = cy0 + 2, cy0 + 2 + wf_h
    sy0, sy1 = wy1 + 6, wy1 + 6 + sp_h
    eq_y0, eq_y1 = sy1 + 8, cy1 - 4

    # 1. Waveform Pane
    d.rectangle([wx0, wy0, wx1, wy1], fill=(7, 12, 18, 255), outline=(34, 56, 78, 255), width=1)
    mid_y = (wy0 + wy1) // 2
    d.line([(wx0, mid_y), (wx1, mid_y)], fill=(22, 42, 58, 255), width=1)
    w_col = (248, 86, 94, 255) if mode == "ekg" else (52, 236, 146, 255)
    if mode == "flatline":
        d.line([(wx0 + 4, mid_y), (wx1 - 4, mid_y)], fill=(52, 236, 146, 255), width=3)
    else:
        pts = []
        for px in range(0, cw, 3):
            u = (px / max(1.0, cw)) * 14.0 + t * (5.6 if mode == "ekg" else 3.8)
            if mode == "ekg":
                ph = u % 2.4
                amp = -wf_h * 0.38 if (0.86 < ph < 0.96) else (wf_h * 0.24 if (0.96 <= ph < 1.05) else math.sin(u * 2) * 1.5)
            elif mode == "sharp":
                amp = (math.sin(u * 4.2) * 0.52 + math.sin(u * 10.8) * 0.32) * wf_h * 0.36
            else:
                amp = (math.sin(u * 3.1) * 0.45 + math.sin(u * 8.4) * 0.30 + math.sin(u * 16.5) * 0.18) * wf_h * 0.38
            pts.append((wx0 + px, mid_y + amp))
        if len(pts) >= 2:
            d.line(pts, fill=w_col, width=2)

    # 2. Spectral Frequency Heatmap (iZotope RX authentic look!)
    d.rectangle([wx0, sy0, wx1, sy1], fill=(10, 8, 18, 255), outline=(34, 56, 78, 255), width=1)
    cols = 42
    col_w = max(2, cw // cols)
    for ci in range(cols):
        bx = wx0 + ci * col_w
        if mode == "flatline":
            # Thin horizontal 1000Hz flatline carrier band in spectrogram!
            by = sy0 + int(sp_h * 0.42)
            d.rectangle([bx, by, bx + col_w - 1, by + 4], fill=(255, 224, 96, 240))
        else:
            for band in range(5):
                val = 0.5 + 0.5 * math.sin(ci * 0.45 + t * 4.5 + band * 1.3)
                if mode == "ekg":
                    heat = (int(180 * val), int(40 * val), int(55 * val), 210)
                else:
                    heat = (int(235 * val), int(120 * val), int(45 + 90 * (1 - val)), 195)
                by0 = sy1 - int((band + 1) * (sp_h / 5.0))
                by1 = sy1 - int(band * (sp_h / 5.0))
                d.rectangle([bx, by0 + 1, bx + col_w - 1, by1 - 1], fill=heat)
    d.text((wx0 + 8, sy0 + 4), "SPECTRAL FREQ (20Hz - 20kHz)", fill=(224, 212, 186, 210), font=f_xs)

    # 3. Bottom Pane: Real-Time Parametric EQ Curve OR Isolate Background Noise Console
    d.rectangle([wx0, eq_y0, wx1, eq_y1], fill=(12, 17, 25, 255), outline=(36, 56, 78, 255), width=1)
    eq_h = eq_y1 - eq_y0
    if eq_progress > 0.0:
        # Draw frequency grid & real-time adjusting Parametric EQ curve with 3 Q-nodes!
        for gx in range(1, 6):
            xx = wx0 + int(cw * gx / 6.0)
            d.line([(xx, eq_y0), (xx, eq_y1)], fill=(26, 38, 54, 255), width=1)
        eq_mid = eq_y0 + int(eq_h * 0.58)
        d.line([(wx0, eq_mid), (wx1, eq_mid)], fill=(44, 62, 82, 255), width=1)
        eq_pts = []
        for px in range(0, cw, 4):
            f_u = px / max(1.0, cw)
            # Low-cut rumble + warm 2.8kHz vocal presence bell curve rising with eq_progress!
            low_cut = -eq_h * 0.34 * eq_progress * math.exp(-((f_u / 0.14) ** 2))
            vocal_boost = -eq_h * 0.36 * eq_progress * math.exp(-(((f_u - 0.56) / 0.15) ** 2))
            air_cut = eq_h * 0.20 * eq_progress * math.exp(-(((f_u - 0.88) / 0.12) ** 2))
            eq_pts.append((wx0 + px, eq_mid - low_cut + vocal_boost + air_cut))
        if len(eq_pts) >= 2:
            d.line(eq_pts, fill=(56, 217, 255, 255), width=3)
            for node_idx in (int(len(eq_pts) * 0.14), int(len(eq_pts) * 0.56), int(len(eq_pts) * 0.86)):
                nx, ny = eq_pts[min(len(eq_pts) - 1, node_idx)]
                d.ellipse([nx - 6, ny - 6, nx + 6, ny + 6], fill=(245, 183, 0, 255), outline=(10, 14, 20, 255), width=2)
        d.text((wx0 + 10, eq_y0 + 6), f"PARAMETRIC EQ · VOCAL ISOLATION ({int(eq_progress * 100)}%)", fill=(160, 214, 248, 240), font=f_xs)
    else:
        # Isolate Background Noise Button + Rotary Gain Knob
        btn_box = [wx0 + 16, eq_y0 + int(eq_h * 0.24), wx0 + int(cw * 0.64), eq_y1 - int(eq_h * 0.22)]
        b_fill = (56, 189, 248, 255) if bg_isolate_clicked else (22, 38, 56, 255)
        d.rounded_rectangle(btn_box, radius=8, fill=b_fill, outline=(110, 212, 255, 255), width=2)
        d.text(((btn_box[0] + btn_box[2]) // 2, (btn_box[1] + btn_box[3]) // 2), "ISOLATE BACKGROUND NOISE", fill=(8, 12, 18, 255) if bg_isolate_clicked else (232, 244, 255, 255), font=f_md, anchor="mm")
        # Rotary gain knob
        kx, ky, kr = wx0 + int(cw * 0.82), (eq_y0 + eq_y1) // 2 - 4, min(32, eq_h // 3)
        d.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=(20, 28, 40, 255), outline=(92, 148, 196, 255), width=3)
        ang = math.radians(-210 + gain_norm * 240)
        d.line([(kx, ky), (kx + math.cos(ang) * (kr - 6), ky + math.sin(ang) * (kr - 6))], fill=(52, 232, 138, 255), width=4)
        d.text((kx, ky + kr + 12), f"GAIN +{int(gain_norm * 24)}dB", fill=(52, 232, 138, 240), font=f_xs, anchor="mm")
