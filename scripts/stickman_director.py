#!/usr/bin/env python3
"""
stickman_director.py - Faceless YouTube, Shorts & TikTok Stickman Video Director (v18.0).

Inspired by kaomei/stickman-video-director's Code Engine — 100% deterministic, zero AI image
generation, works for EVERY AI model (5B open-weight through frontier):
  - 8 Iconic Stickman Styles:
      * minimal_whiteboard (crisp black marker on warm paper + crimson/gold accent)
      * chalkboard         (white/yellow chalk on deep slate blackboard)
      * retro_tv           (CRT scanlines, warm amber phosphor glow)
      * rubber_hose        (1930s sepia paper, pie-cut eyes, curved limbs & white gloves)
      * neon_dark          (glowing cyan/magenta neon stickman on obsidian grid)
      * prehistoric_cave   (warm sandstone wall + charcoal/terracotta strokes)
      * meme_comic         (bold comic panels + yellow burst callouts)
      * blueprint_ink      (white drafting ink on technical navy blueprint)
  - 8 Expressive Faces: happy, shocked, thinking, angry, sad, smug, idea, laughing
  - 8 Dynamic Poses: explain, point_board, shrug, run, celebrate, facepalm, thinking, desk_type
  - 8 Hand-Drawn Props: lightbulb, whiteboard_chart, laptop, megaphone, money_stack, clock, trophy, warning_sign
  - Comic speech bubbles, pop-in impact burst rays, 16:9 YouTube & 9:16 Shorts/TikTok,
    --preview-sec opening preview mode, synced captions, SFX, and QA Taste Audit.
"""

import argparse
from font_resolver import load_premium_font
from motion_engine import readability_hold_sec, ProtonEmitter
from line_art_engine import daynight_palette, draw_ink_walker
from gif_exporter import export_mp4_to_gif
from sound_engine import resolve_studio_sfx
from color_grade import grade_frame, ffmpeg_lut_filter
from smart_frame import smart_crop_to_aspect
from editor_fx import apply_directional_blur, luma_matte_blend
import json
import math
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from cinema_engine import FilmAssembler, ease_in_out_cubic  # noqa: E402
from sound_engine import CinemaScore  # noqa: E402
from character_kit import normalize_character  # noqa: E402
from pixel_avatar import render_pixel_avatar  # noqa: E402
from studio_characters import draw_studio_character  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402

STICKMAN_STYLES: Dict[str, dict] = {
    "minimal_whiteboard": {"bg": (248, 246, 240), "grid": (228, 224, 214), "ink": (24, 28, 36),   "head_fill": (255, 255, 255), "accent": (224, 62, 54),  "accent2": (245, 183, 0),  "rubber": False, "scanlines": False},
    "chalkboard":         {"bg": (28, 42, 38),    "grid": (40, 58, 52),    "ink": (242, 244, 236), "head_fill": (34, 50, 45),    "accent": (248, 214, 92), "accent2": (132, 218, 198),"rubber": False, "scanlines": False},
    "retro_tv":           {"bg": (22, 26, 32),    "grid": (34, 42, 52),    "ink": (248, 210, 122), "head_fill": (30, 36, 44),    "accent": (64, 218, 210), "accent2": (248, 120, 88), "rubber": False, "scanlines": True},
    "rubber_hose":        {"bg": (240, 228, 202), "grid": (218, 204, 176), "ink": (28, 24, 20),    "head_fill": (252, 246, 232), "accent": (196, 58, 44),  "accent2": (224, 168, 46), "rubber": True,  "scanlines": False},
    "neon_dark":          {"bg": (11, 14, 24),    "grid": (26, 34, 56),    "ink": (56, 217, 255),  "head_fill": (16, 22, 38),    "accent": (244, 63, 148), "accent2": (245, 183, 0),  "rubber": False, "scanlines": False},
    "prehistoric_cave":   {"bg": (206, 174, 134), "grid": (184, 150, 110), "ink": (54, 34, 22),    "head_fill": (218, 188, 148), "accent": (168, 56, 34),  "accent2": (96, 62, 38),   "rubber": False, "scanlines": False},
    "meme_comic":         {"bg": (252, 250, 244), "grid": (232, 228, 216), "ink": (18, 18, 22),    "head_fill": (255, 255, 255), "accent": (245, 183, 0),  "accent2": (234, 64, 64),  "rubber": False, "scanlines": False},
    "blueprint_ink":      {"bg": (18, 44, 82),    "grid": (34, 72, 124),   "ink": (240, 248, 255), "head_fill": (24, 54, 98),    "accent": (56, 217, 255), "accent2": (245, 183, 0),  "rubber": False, "scanlines": False},
}


def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    for p in (
        "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _pick_pose_face_prop(text: str, idx: int) -> Tuple[str, str, str]:
    low = text.lower()
    if any(k in low for k in ("idea", "secret", "click", "trick", "eureka", "solve")):
        return "point_board", "idea", "lightbulb"
    if any(k in low for k in ("money", "$", "revenue", "cost", "profit", "chart", "grow", "100", "million")):
        return "point_board", "smug", "whiteboard_chart"
    if any(k in low for k in ("code", "ai", "script", "build", "laptop", "app", "render")):
        return "explain", "happy", "laptop"
    if any(k in low for k in ("fail", "mistake", "wrong", "broke", "stuck", "problem", "burn")):
        return "facepalm", "sad", "warning_sign"
    if any(k in low for k in ("fast", "run", "seconds", "minute", "time", "speed")):
        return "run", "shocked", "clock"
    if any(k in low for k in ("win", "ship", "done", "success", "best", "viral")):
        return "celebrate", "laughing", "trophy"
    if any(k in low for k in ("shout", "hook", "viral", "youtube", "channel", "audience")):
        return "explain", "happy", "megaphone"
    defaults = [
        ("explain", "happy", "lightbulb"),
        ("point_board", "thinking", "whiteboard_chart"),
        ("shrug", "shocked", "clock"),
        ("celebrate", "laughing", "trophy"),
    ]
    return defaults[idx % len(defaults)]


def _draw_thick_line(d: ImageDraw.ImageDraw, p0: Tuple[float, float], p1: Tuple[float, float], col: Tuple[int, int, int, int], w: int) -> None:
    d.line([p0, p1], fill=col, width=w)
    r = w * 0.5
    d.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=col)
    d.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=col)


def _draw_prop(d: ImageDraw.ImageDraw, kind: str, cx: float, cy: float, sz: float, st: dict, t: float, lw: int) -> None:
    ink = (*st["ink"], 255)
    acc = (*st["accent"], 255)
    acc2 = (*st["accent2"], 255)
    pulse = 1.0 + 0.06 * math.sin(t * 5.0)
    s = sz * pulse

    if kind == "lightbulb":
        # Glowing idea lightbulb + animated rays!
        d.ellipse([cx - s * 0.42, cy - s * 0.52, cx + s * 0.42, cy + s * 0.28], fill=acc2, outline=ink, width=lw)
        d.rounded_rectangle([cx - s * 0.20, cy + s * 0.22, cx + s * 0.20, cy + s * 0.44], radius=4, fill=(148, 163, 184, 255), outline=ink, width=lw)
        for ang_deg in range(-150, 30, 36):
            rad = math.radians(ang_deg)
            r0, r1 = s * 0.56, s * (0.76 + 0.08 * math.sin(t * 7.0 + ang_deg))
            _draw_thick_line(d, (cx + math.cos(rad) * r0, cy - s * 0.12 + math.sin(rad) * r0), (cx + math.cos(rad) * r1, cy - s * 0.12 + math.sin(rad) * r1), acc, max(2, lw - 1))
    elif kind == "whiteboard_chart":
        bw, bh = s * 1.45, s * 1.05
        d.rounded_rectangle([cx - bw * 0.5, cy - bh * 0.5, cx + bw * 0.5, cy + bh * 0.5], radius=10, fill=(*st["head_fill"], 255), outline=ink, width=lw)
        # Rising bars + trend arrow
        prog = min(1.0, (t % 3.5) / 1.1 + 0.35)
        for i, h_frac in enumerate((0.28, 0.46, 0.68, 0.88)):
            bx0 = cx - bw * 0.38 + i * (bw * 0.20)
            bh_i = bh * 0.62 * h_frac * min(1.0, prog)
            d.rectangle([bx0, cy + bh * 0.34 - bh_i, bx0 + bw * 0.13, cy + bh * 0.34], fill=acc if i == 3 else acc2, outline=ink, width=max(2, lw - 2))
        _draw_thick_line(d, (cx - bw * 0.36, cy + bh * 0.18), (cx + bw * 0.36, cy - bh * 0.32), acc, lw)
    elif kind == "laptop":
        bw, bh = s * 1.15, s * 0.72
        d.rounded_rectangle([cx - bw * 0.44, cy - bh * 0.48, cx + bw * 0.44, cy + bh * 0.18], radius=8, fill=(*st["head_fill"], 255), outline=ink, width=lw)
        for ly in (-0.28, -0.10, 0.06):
            _draw_thick_line(d, (cx - bw * 0.30, cy + bh * ly), (cx + bw * (0.18 if ly > 0 else 0.28), cy + bh * ly), acc if ly < -0.15 else ink, max(2, lw - 2))
        d.polygon([(cx - bw * 0.56, cy + bh * 0.38), (cx + bw * 0.56, cy + bh * 0.38), (cx + bw * 0.44, cy + bh * 0.18), (cx - bw * 0.44, cy + bh * 0.18)], fill=acc2, outline=ink, width=lw)
    elif kind == "warning_sign":
        pts = [(cx, cy - s * 0.55), (cx + s * 0.56, cy + s * 0.44), (cx - s * 0.56, cy + s * 0.44)]
        d.polygon(pts, fill=acc2, outline=ink, width=lw)
        _draw_thick_line(d, (cx, cy - s * 0.22), (cx, cy + s * 0.10), ink, lw + 1)
        d.ellipse([cx - lw, cy + s * 0.22 - lw, cx + lw, cy + s * 0.22 + lw], fill=ink)
    elif kind == "trophy":
        d.chord([cx - s * 0.40, cy - s * 0.48, cx + s * 0.40, cy + s * 0.22], 0, 180, fill=acc2, outline=ink, width=lw)
        d.rectangle([cx - s * 0.40, cy - s * 0.48, cx + s * 0.40, cy - s * 0.12], fill=acc2, outline=ink, width=lw)
        _draw_thick_line(d, (cx, cy + s * 0.20), (cx, cy + s * 0.44), ink, lw + 1)
        d.rounded_rectangle([cx - s * 0.30, cy + s * 0.40, cx + s * 0.30, cy + s * 0.54], radius=4, fill=acc, outline=ink, width=lw)
    elif kind == "clock":
        d.ellipse([cx - s * 0.46, cy - s * 0.46, cx + s * 0.46, cy + s * 0.46], fill=(*st["head_fill"], 255), outline=ink, width=lw)
        ang = t * 3.8
        _draw_thick_line(d, (cx, cy), (cx + math.cos(ang) * s * 0.30, cy + math.sin(ang) * s * 0.30), acc, lw)
        _draw_thick_line(d, (cx, cy), (cx, cy - s * 0.22), ink, lw)
    else:  # megaphone
        d.polygon([(cx - s * 0.42, cy - s * 0.12), (cx + s * 0.38, cy - s * 0.42), (cx + s * 0.38, cy + s * 0.28), (cx - s * 0.42, cy + s * 0.08)], fill=acc, outline=ink, width=lw)
        _draw_thick_line(d, (cx - s * 0.22, cy + s * 0.06), (cx - s * 0.30, cy + s * 0.38), ink, lw + 1)
        for i in range(3):
            rr = s * (0.50 + i * 0.14)
            d.arc([cx + s * 0.10, cy - rr * 0.55, cx + s * 0.10 + rr, cy + rr * 0.45], -45, 45, fill=acc2, width=max(2, lw - 1))


def _draw_stickman(
    d: ImageDraw.ImageDraw,
    cx: float,
    foot_y: float,
    h: float,
    pose: str,
    face: str,
    st: dict,
    t: float,
    mouth_open: float,
) -> None:
    """Draw a 2x supersampled expressive stickman with dynamic pose, face, and optional rubber-hose gloves."""
    ink = (*st["ink"], 255)
    acc = (*st["accent"], 255)
    lw = max(5, int(h * 0.026))

    # Ground shadow
    d.ellipse([cx - h * 0.18, foot_y - h * 0.03, cx + h * 0.18, foot_y + h * 0.03], fill=(0, 0, 0, 55))

    bounce = math.sin(t * (7.0 if pose == "run" else 3.2)) * h * (0.022 if pose == "run" else 0.008)
    hr = h * 0.165
    hip = (cx, foot_y - h * 0.34 + bounce)
    lean = h * 0.06 if pose == "run" else (-h * 0.03 if pose == "facepalm" else 0.0)
    sh = (cx + lean, hip[1] - h * 0.28)
    head_c = (sh[0] + lean * 0.2, sh[1] - hr * 1.05)

    # Legs
    if pose == "run":
        sw = math.sin(t * 9.0) * h * 0.16
        l_foot = (cx - h * 0.06 + sw, foot_y - abs(sw) * 0.25)
        r_foot = (cx + h * 0.06 - sw, foot_y - abs(sw) * 0.25)
    else:
        l_foot = (cx - h * 0.11, foot_y - h * 0.01)
        r_foot = (cx + h * 0.11, foot_y - h * 0.01)
    _draw_thick_line(d, hip, l_foot, ink, lw)
    _draw_thick_line(d, hip, r_foot, ink, lw)

    # Torso
    _draw_thick_line(d, hip, sh, ink, lw + 1)

    # Arms by pose
    wave = math.sin(t * 6.0) * h * 0.035
    if pose == "point_board":
        el_l, hd_l = (sh[0] - h * 0.12, sh[1] + h * 0.10), (sh[0] - h * 0.10, sh[1] + h * 0.22)
        el_r, hd_r = (sh[0] + h * 0.14, sh[1] - h * 0.02), (sh[0] + h * 0.28, sh[1] - h * 0.08 + wave * 0.5)
    elif pose == "celebrate":
        el_l, hd_l = (sh[0] - h * 0.14, sh[1] - h * 0.06), (sh[0] - h * 0.20, sh[1] - h * 0.22 + wave)
        el_r, hd_r = (sh[0] + h * 0.14, sh[1] - h * 0.06), (sh[0] + h * 0.20, sh[1] - h * 0.22 - wave)
    elif pose == "facepalm":
        el_l, hd_l = (sh[0] - h * 0.14, sh[1] + h * 0.10), (sh[0] - h * 0.10, sh[1] + h * 0.24)
        el_r, hd_r = (sh[0] + h * 0.16, sh[1] - h * 0.02), (head_c[0] + hr * 0.35, head_c[1] + hr * 0.10)
    elif pose == "shrug":
        el_l, hd_l = (sh[0] - h * 0.15, sh[1] + h * 0.06), (sh[0] - h * 0.22, sh[1] - h * 0.04)
        el_r, hd_r = (sh[0] + h * 0.15, sh[1] + h * 0.06), (sh[0] + h * 0.22, sh[1] - h * 0.04)
    else:  # explain / run / thinking
        el_l, hd_l = (sh[0] - h * 0.14, sh[1] + h * 0.08), (sh[0] - h * 0.18, sh[1] + h * 0.18 + wave * 0.4)
        el_r, hd_r = (sh[0] + h * 0.14, sh[1] + h * 0.04), (sh[0] + h * 0.24, sh[1] - h * 0.04 - wave * 0.5)

    for el, hd in ((el_l, hd_l), (el_r, hd_r)):
        _draw_thick_line(d, sh, el, ink, lw)
        _draw_thick_line(d, el, hd, ink, lw)
        if st.get("rubber"):
            # Vintage rubber-hose cartoon white gloves!
            gr = lw * 1.45
            d.ellipse([hd[0] - gr, hd[1] - gr, hd[0] + gr, hd[1] + gr], fill=(255, 255, 255, 255), outline=ink, width=max(2, lw // 2))

    # Head circle
    hx, hy = head_c
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(*st["head_fill"], 255), outline=ink, width=lw)

    # Expressive face
    er = hr * 0.16
    for idx_e, sx in enumerate((-0.34, 0.34)):
        ex, ey = hx + sx * hr, hy - hr * 0.10
        if face == "laughing":
            d.arc([ex - er, ey - er, ex + er, ey + er], 180, 360, fill=ink, width=max(3, lw - 2))
        elif st.get("rubber"):
            # Pie-cut 1930s rubber-hose eyes
            d.pieslice([ex - er * 1.2, ey - er * 1.4, ex + er * 1.2, ey + er * 1.4], 30, 330, fill=ink)
        else:
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=ink)
            d.ellipse([ex - er * 0.4, ey - er * 0.5, ex, ey - er * 0.1], fill=(255, 255, 255, 255))
        # Brows
        if face in ("angry", "smug"):
            tilt = hr * 0.10 * (1 if idx_e == 0 else -1)
            d.line([(ex - er, ey - er * 1.8 - tilt), (ex + er, ey - er * 1.8 + tilt)], fill=ink, width=max(3, lw - 2))
        elif face in ("sad", "shocked"):
            tilt = -hr * 0.10 * (1 if idx_e == 0 else -1)
            d.line([(ex - er, ey - er * 1.8 - tilt), (ex + er, ey - er * 1.8 + tilt)], fill=ink, width=max(3, lw - 2))

    # Mouth
    my = hy + hr * 0.34
    mw = hr * 0.32
    if mouth_open > 0.25 or face == "shocked":
        d.ellipse([hx - mw * 0.6, my - hr * 0.14, hx + mw * 0.6, my + hr * 0.18], fill=acc, outline=ink, width=max(2, lw - 2))
    elif face in ("sad", "angry"):
        d.arc([hx - mw, my, hx + mw, my + hr * 0.28], 190, 350, fill=ink, width=max(3, lw - 1))
    else:
        d.arc([hx - mw, my - hr * 0.16, hx + mw, my + hr * 0.22], 12, 168, fill=ink, width=max(3, lw - 1))


def render_stickman_video(
    film: dict,
    outdir: str,
    width: int = 1280,
    height: int = 720,
    fps: int = 24,
    stickman_style: str = "minimal_whiteboard",
    preview_sec: float = 0.0,
    cast_mode: str = "studio_2d",
) -> Path:
    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)
    st = STICKMAN_STYLES.get(stickman_style, STICKMAN_STYLES["minimal_whiteboard"])
    shots = film.get("shots", [])
    meta = film.get("meta", {})
    raw_chars = [c for c in film.get("characters", []) if c.get("archetype") != "narrator_only"]
    lead_dna = normalize_character(raw_chars[0]) if raw_chars else normalize_character({"name": "Host", "preset": "default"})

    # 1. Voice track + WordBoundary timestamps
    voice_wav = out_path / "voice.wav"
    timing_json = out_path / "dialogue_timing.json"
    timing = build_voice_track(film, str(voice_wav), str(timing_json))
    shot_durs = timing.get("shot_durations") or [float(s.get("duration_sec", 4.0)) for s in shots]

    beats = []
    cursor = 0.0
    for idx, sh in enumerate(shots):
        dur = float(shot_durs[idx]) if idx < len(shot_durs) else float(sh.get("duration_sec", 4.0))
        line = " ".join(d.get("text", "") for d in sh.get("dialogue", [])).strip() or sh.get("beat", f"Beat {idx + 1}")
        pose, face, prop = _pick_pose_face_prop(line, idx)
        beats.append({
            "idx": idx, "start": cursor, "end": cursor + dur, "dur": dur,
            "line": line, "pose": pose, "face": face, "prop": prop,
            "headline": " ".join(line.split()[:5]).upper(),
        })
        cursor += dur

    for _b in beats:
        _b["dur"] = max(float(_b.get("dur", 3.0)), readability_hold_sec(str(_b.get("text", ""))))
    total_dur = min(cursor, preview_sec) if preview_sec > 0.5 else cursor
    _emitter = ProtonEmitter(width, height, preset="dust_motes", count=22, seed=18)

    # 2. Synthesize comic SFX (pop on beat start, chime on idea/trophy, whoosh on transitions)
    sfx_wav = out_path / "stickman_sfx.wav"
    sc = CinemaScore(max(total_dur, 3.0))
    for i, b in enumerate(beats):
        if b["start"] >= total_dur:
            break
        if i > 0:
            sc.add_foley("whoosh", max(0.0, b["start"] - 0.05), 0.45, gain=0.16)
        sc.add_ui_pop(b["start"] + 0.15, kind=("chime" if b["prop"] in ("lightbulb", "trophy") else "pop"), gain=0.22)
    sc.export_wav(str(sfx_wav), target_peak_db=-8.0)

    mix_wav = out_path / "stickman_mix.wav"
    if voice_wav.is_file() and voice_wav.stat().st_size > 1000:
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", str(voice_wav), "-i", str(sfx_wav),
            "-filter_complex", "[0:a]highpass=f=80,loudnorm=I=-14:TP=-1.2:LRA=9[v];[1:a]volume=0.45[s];[v][s]amix=inputs=2:duration=longest[aout]",
            "-map", "[aout]", "-ar", "44100", "-ac", "2", str(mix_wav),
        ])
    else:
        mix_wav = sfx_wav

    # 3. Render 2x supersampled frames directly to FFmpeg
    f_hdr = _font(max(24, int(height * 0.044)), bold=True)
    f_bub = _font(max(20, int(height * 0.032)), bold=True)
    f_tag = _font(max(14, int(height * 0.020)), bold=True)

    raw_mp4 = out_path / "stickman_raw.mp4"
    total_frames = max(1, int(round(total_dur * fps)))
    is_vert = height > width

    with FilmAssembler(str(raw_mp4), width=width, height=height, fps=fps) as asm:
        for f_idx in range(total_frames):
            t = f_idx / float(fps)
            cur = beats[0]
            for b in beats:
                if t >= b["start"]:
                    cur = b
            local_t = max(0.0, t - cur["start"])
            pop_p = ease_in_out_cubic(min(1.0, local_t / 0.35))

            img = Image.new("RGBA", (width, height), (*st["bg"], 255))
            d = ImageDraw.Draw(img)

            # Subtle style grid
            step = 56
            for x in range(0, width, step):
                d.line([(x, 0), (x, height)], fill=(*st["grid"], 110), width=1)
            for y in range(0, height, step):
                d.line([(0, y), (width, y)], fill=(*st["grid"], 110), width=1)

            # Top style tag & beat progress bar
            d.rectangle([0, 0, int(width * (t / max(0.1, total_dur))), 6], fill=(*st["accent"], 255))
            d.text((28, 22), f"{meta.get('title', 'STICKMAN DIRECTOR').upper()} · {stickman_style.upper().replace('_', ' ')}", fill=(*st["ink"], 175), font=f_tag)

            # Draw expressive stickman + hand-drawn prop (layout adapts cleanly to 16:9 or 9:16!)
            mouth_open = 0.55 if (math.sin(t * 14.0) > 0.1 and local_t < cur["dur"] * 0.85) else 0.0
            if is_vert:
                sm_x, sm_y, sm_h = width * 0.34, height * 0.72, height * 0.30
                pr_x, pr_y, pr_s = width * 0.72, height * 0.56, width * 0.24 * pop_p
                bub_box = [int(width * 0.08), int(height * 0.12), int(width * 0.92), int(height * 0.32)]
            else:
                sm_x, sm_y, sm_h = width * 0.30, height * 0.78, height * 0.48
                pr_x, pr_y, pr_s = width * 0.70, height * 0.56, height * 0.24 * pop_p
                bub_box = [int(width * 0.42), int(height * 0.12), int(width * 0.93), int(height * 0.32)]

            if cast_mode == "studio_2d":
                st_pose_map = {"point_board": "wave", "explain": "open_palm", "celebrate": "celebrate", "run": "walking", "facepalm": "standing", "shrug": "standing"}
                st_emo_map = {"idea": "happy", "happy": "happy", "laughing": "laughing", "shocked": "surprised", "sad": "sad", "angry": "angry", "smug": "determined", "thinking": "calm"}
                draw_studio_character(
                    img, lead_dna, (sm_x, sm_y), scale_px=sm_h * 1.12,
                    time_sec=t, facing="front",
                    emotion=st_emo_map.get(cur["face"], "happy"),
                    pose=st_pose_map.get(cur["pose"], "standing"),
                    mouth_open=mouth_open,
                )
            elif cast_mode == "pixel_avatar":
                px_gest_map = {"point_board": "point_up", "explain": "open_palm", "celebrate": "celebrate", "facepalm": "hands_on_head", "shrug": "chin_think", "run": "point_up"}
                px_emo_map = {"idea": "joy", "happy": "joy", "laughing": "joy", "sad": "sorrow", "angry": "determination"}
                av_sz = int(sm_h * 0.92)
                av = render_pixel_avatar(
                    lead_dna,
                    emotion=px_emo_map.get(cur["face"], "determination"),
                    gesture=px_gest_map.get(cur["pose"], "point_up"),
                    time_sec=t, mouth_open=mouth_open, target_px=av_sz,
                )
                img.alpha_composite(av, (int(sm_x - av.width * 0.5), int(sm_y - av.height)))
            elif cast_mode == "ink_walker":
                _pal = daynight_palette((t / max(1.0, total_dur)) * 0.72)
                draw_ink_walker(d, int(width * 0.28), int(height * 0.76), t, scale=max(1.2, height / 620.0), facing=1, kind="walk", paper_rgb=_pal["paper"], ink_rgb=st["ink"], accent_rgb=st["accent"])
            else:
                _draw_stickman(d, sm_x, sm_y, sm_h, cur["pose"], cur["face"], st, t, mouth_open)
            if pr_s > 12:
                _draw_prop(d, cur["prop"], pr_x, pr_y, pr_s, st, t, max(4, int(height * 0.007)))

            # Comic Speech Bubble with pointer tail toward stickman!
            d.rounded_rectangle(bub_box, radius=20, fill=(*st["head_fill"], 245), outline=(*st["ink"], 255), width=4)
            tail = [(bub_box[0] + 36, bub_box[3] - 2), (bub_box[0] + 68, bub_box[3] - 2), (sm_x + sm_h * 0.18, bub_box[3] + 34)]
            d.polygon(tail, fill=(*st["head_fill"], 245), outline=(*st["ink"], 255), width=3)
            wrapped = textwrap.wrap(cur["line"], width=34 if not is_vert else 26)[:3]
            ty = bub_box[1] + 22
            for ln in wrapped:
                d.text((bub_box[0] + 24, ty), ln, fill=(*st["ink"], 255), font=f_bub)
                ty += int(height * 0.044)

            # Optional retro TV scanlines
            if st.get("scanlines"):
                for sy in range(0, height, 6):
                    d.line([(0, sy), (width, sy)], fill=(0, 0, 0, 52), width=2)

            _emitter.step(1.0 / max(1, fps))
            _emitter.render_rgba(img, opacity=0.28)
            _emitter.step(1.0 / max(1, fps))
            _emitter.render_rgba(img, opacity=0.25)
            asm.write_frame(img)

    final_mp4 = out_path / "master_stickman.mp4"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4), "-i", str(mix_wav),
        "-map", "0:v", "-map", "1:a", "-shortest",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_mp4),
    ])
    print(f"Stickman Video Director exported: {final_mp4} ({width}x{height} @ {fps}fps, {total_dur:.1f}s, style={stickman_style})")
    return final_mp4


def main() -> int:
    parser = argparse.ArgumentParser(description="Faceless YouTube/Shorts/TikTok Stickman Video Director (v18.0).")
    parser.add_argument("--film", required=True, help="Path to film.json")
    parser.add_argument("--outdir", default="build_stickman", help="Output directory")
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--stickman-style", default="minimal_whiteboard", choices=list(STICKMAN_STYLES.keys()))
    parser.add_argument("--preview-sec", type=float, default=0.0, help="Render only opening N seconds as fast preview (e.g., 20)")
    parser.add_argument("--export-gif", action="store_true", help="Export palette-quantized looping preview.gif")
    parser.add_argument("--cast-mode", default="studio_2d", choices=["studio_2d", "pixel_avatar", "stickman", "ink_walker"], help="Character renderer on the whiteboard stage (default: studio_2d)")
    args = parser.parse_args()

    w, h = (1280, 720) if args.aspect == "16:9" else (720, 1280)
    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    mp4 = render_stickman_video(film, args.outdir, width=w, height=h, fps=args.fps, stickman_style=args.stickman_style, preview_sec=args.preview_sec, cast_mode=args.cast_mode)

    qa = SCRIPT_DIR / "qa_audit.py"
    if qa.is_file():
        subprocess.run([sys.executable, str(qa), str(mp4), "--outdir", args.outdir])
    if args.export_gif:
        export_mp4_to_gif(str(mp4), str(Path(args.outdir) / "preview.gif"), width=420, fps=12, max_sec=6.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def get_mode_sfx(query: str):
    """v25.0 studio MP3 SFX resolver for stickman_director.py."""
    return resolve_studio_sfx(query)

def _premium_font(size: int, bold: bool = True):
    return load_premium_font(size, bold=bold)


def apply_pro_editor_finish(frame, grade: str = 'apple_studio', blur_dx: float = 0.0, crop_wh=None, blend_to=None, blend_p: float = 0.0, lut_name: str = ''):
    """v27.0 Pro Editor finishing pass for stickman_director.py."""
    if lut_name:
        return ffmpeg_lut_filter(lut_name)
    out = smart_crop_to_aspect(frame, crop_wh[0], crop_wh[1]) if crop_wh else frame
    if abs(blur_dx) >= 1.5:
        out = apply_directional_blur(out, blur_dx, 0.0)
    if blend_to is not None and 0.0 < blend_p < 1.0:
        out = luma_matte_blend(out, blend_to, blend_p)
    return grade_frame(out, grade)
