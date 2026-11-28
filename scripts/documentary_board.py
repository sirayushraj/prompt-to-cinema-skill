#!/usr/bin/env python3
"""
documentary_board.py - Continuous-Camera Documentary World Engine for /cinema Mode (v12.0).

Infuses the core craft of Moh4696/cinematic-skill into Prompt-to-Cinema with ZERO heavy
dependencies (pure Pillow + NumPy + FFmpeg — no skia-python needed) and full 5B-model
declarative JSON compatibility:
  - One continuous camera gliding smoothly across a single 3840x2160 designed world canvas
    ending in a full-board pull-back reveal
  - 4 curated documentary/explainer looks:
      * cork_evidence   (Documentary, history, true crime — corkboard + red string)
      * studio_charcoal (Product launch, brand, founder story — matte charcoal studio)
      * blueprint_paper (Science, engineering, how it works — crisp technical blueprint)
      * night_slate     (Tech, space, trailers — deep nocturnal obsidian slate)
  - Word-cued tactile overlays driven by voice_engine.py timestamps:
      * Slamming rubber stamps (spring overshoot + impact SFX)
      * Swiping translucent highlighters across key phrases
      * Hand-drawn ink pen circles around hero facts
      * Rolling numeric counters (e.g., 0 -> 18400, 0 -> 90)
      * Red evidence string connecting pinned cards + stylized vector route map
  - Dynamic radial camera spotlight keeping one unmistakable hero per narration beat
  - Synthesized tactile SFX + neural narration + burned-in captions + standalone HTML export.
"""

import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from cinema_engine import FilmAssembler, ease_in_out_cubic  # noqa: E402
from sound_engine import CinemaScore  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402

BOARD_W, BOARD_H = 3840, 2160

BOARD_LOOKS: Dict[str, dict] = {
    "cork_evidence": {
        "bg": (72, 54, 40),
        "grid": (92, 70, 52),
        "card_bg": (244, 236, 220),
        "card_edge": (176, 158, 130),
        "ink": (28, 24, 20),
        "muted": (96, 84, 70),
        "accent": (196, 46, 42),       # crimson evidence pin / string / stamp
        "highlight": (250, 214, 72),   # warm yellow highlighter
        "string": (198, 38, 38),
        "spotlight_dark": 0.42,
    },
    "studio_charcoal": {
        "bg": (24, 27, 34),
        "grid": (38, 43, 54),
        "card_bg": (34, 39, 49),
        "card_edge": (74, 84, 102),
        "ink": (245, 247, 250),
        "muted": (158, 168, 184),
        "accent": (245, 183, 0),       # editorial gold
        "highlight": (245, 183, 0),
        "string": (245, 183, 0),
        "spotlight_dark": 0.46,
    },
    "blueprint_paper": {
        "bg": (20, 48, 86),
        "grid": (36, 76, 128),
        "card_bg": (236, 243, 250),
        "card_edge": (92, 142, 204),
        "ink": (18, 36, 62),
        "muted": (68, 96, 134),
        "accent": (224, 92, 42),       # drafting vermilion
        "highlight": (88, 198, 255),
        "string": (224, 92, 42),
        "spotlight_dark": 0.38,
    },
    "night_slate": {
        "bg": (12, 15, 24),
        "grid": (26, 34, 52),
        "card_bg": (20, 26, 40),
        "card_edge": (64, 92, 138),
        "ink": (238, 244, 255),
        "muted": (138, 158, 190),
        "accent": (56, 217, 255),      # electric cyan
        "highlight": (56, 217, 255),
        "string": (238, 88, 118),
        "spotlight_dark": 0.50,
    },
}


def _load_font(size: int, bold: bool = False, serif: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if serif:
        candidates += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ]
    candidates += [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _wrap_text(text: str, max_chars: int) -> List[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines[:5]


def _extract_counter(text: str) -> Optional[Tuple[str, float, str]]:
    """Find a numeric figure in beat text for animated rolling counter (prefix, target, suffix)."""
    m = re.search(r"([$€£]?)(\d[\d,]*(?:\.\d+)?)\s*(%|days|months|years|seconds|sec|k|m|x)?", text, re.IGNORECASE)
    if not m:
        return None
    prefix = m.group(1) or ""
    num_str = m.group(2).replace(",", "")
    suffix = (" " + m.group(3).upper()) if m.group(3) else ""
    try:
        val = float(num_str)
        if val > 0:
            return (prefix, val, suffix)
    except ValueError:
        pass
    return None


def _pick_stamp(text: str, idx: int) -> str:
    low = text.lower()
    if any(k in low for k in ("fail", "broke", "bank", "depleted", "crash", "lost")):
        return "DEPLETED"
    if any(k in low for k in ("first", "flight", "launch", "shipped", "breakthrough")):
        return "CONFIRMED"
    if any(k in low for k in ("secret", "hidden", "truth", "never", "clue")):
        return "EVIDENCE"
    if any(k in low for k in ("90", "plan", "build", "mission", "goal")):
        return "LOCKED IN"
    defaults = ["EXHIBIT A", "VERIFIED", "KEY FACT", "PIVOT", "CASE CLOSED"]
    return defaults[idx % len(defaults)]


def _build_card_layout(shots: List[dict], look: dict) -> List[dict]:
    """Arrange documentary cards across the 3840x2160 world canvas in a cinematic reading path."""
    n = max(1, len(shots))
    # Zig-zag editorial layout across 3840x2160 so every camera move sweeps diagonally
    anchors = [
        (780, 620),
        (1920, 560),
        (3040, 680),
        (1140, 1480),
        (2680, 1460),
        (1920, 1080),
    ]
    cards = []
    for i, sh in enumerate(shots):
        cx, cy = anchors[i % len(anchors)]
        # Pull narration text from dialogue or description
        dlg = sh.get("dialogue", [])
        narration = " ".join(d.get("text", "") for d in dlg).strip() or sh.get("description", f"Beat {i + 1}")
        bc = sh.get("board_card", {})
        kicker = bc.get("kicker") or f"EXHIBIT {i + 1:02d} · {sh.get('setting', 'ARCHIVE').upper().replace('_', ' ')}"
        headline = bc.get("headline") or (" ".join(narration.split()[:6]).rstrip(".,!?") + ("..." if len(narration.split()) > 6 else ""))
        quote = bc.get("quote") or narration
        stamp = bc.get("stamp") or _pick_stamp(narration, i)
        highlight_phrase = bc.get("highlight_phrase") or " ".join(narration.split()[2:6])
        counter = bc.get("counter") or _extract_counter(narration)
        card_type = bc.get("card_type") or ("route_map" if i == n - 1 else "document")
        tilt = (-2.2 if i % 2 == 0 else 2.0) if look is BOARD_LOOKS["cork_evidence"] else 0.0
        cards.append({
            "idx": i,
            "cx": cx,
            "cy": cy,
            "w": 920,
            "h": 600,
            "kicker": kicker,
            "headline": headline,
            "quote": quote,
            "stamp": stamp,
            "highlight_phrase": highlight_phrase,
            "counter": counter,
            "card_type": card_type,
            "photo_path": bc.get("photo_path", ""),
            "tilt": tilt,
            "start_sec": 0.0,
            "end_sec": float(sh.get("duration_sec", 4.0)),
            "cue_sec": 0.0,
        })
    return cards


def _paint_world_base(look_name: str, look: dict, cards: List[dict], title: str) -> Image.Image:
    """Paint the static 3840x2160 world background, grid/grain, red evidence strings, and pinned card frames."""
    rng = np.random.default_rng(42)
    base = np.zeros((BOARD_H, BOARD_W, 3), dtype=np.uint8)
    base[:, :, 0] = look["bg"][0]
    base[:, :, 1] = look["bg"][1]
    base[:, :, 2] = look["bg"][2]

    # Subtle tactile texture (cork grain / matte studio grain)
    noise = rng.integers(-7, 8, size=(BOARD_H // 2, BOARD_W // 2, 1), dtype=np.int16)
    noise_full = np.repeat(np.repeat(noise, 2, axis=0), 2, axis=1)
    base = np.clip(base.astype(np.int16) + noise_full, 0, 255).astype(np.uint8)
    img = Image.fromarray(base, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Background drafting grid
    step = 96 if look_name == "blueprint_paper" else 120
    gcol = (*look["grid"], 115 if look_name == "blueprint_paper" else 65)
    for x in range(0, BOARD_W, step):
        draw.line([(x, 0), (x, BOARD_H)], fill=gcol, width=2 if x % (step * 4) == 0 else 1)
    for y in range(0, BOARD_H, step):
        draw.line([(0, y), (BOARD_W, y)], fill=gcol, width=2 if y % (step * 4) == 0 else 1)

    # Subtle board header watermark at top center
    f_wm = _load_font(42, bold=True, serif=(look_name == "cork_evidence"))
    draw.text((BOARD_W // 2, 74), title.upper(), fill=(*look["ink"], 75) if look_name == "blueprint_paper" else (255, 255, 255, 58), font=f_wm, anchor="mm")

    # Red evidence string / connector routes between consecutive cards
    for a, b in zip(cards[:-1], cards[1:]):
        x0, y0 = a["cx"], a["cy"] - a["h"] // 2 + 28
        x1, y1 = b["cx"], b["cy"] - b["h"] // 2 + 28
        # Slight catenary sag for physical string realism
        pts = []
        for s in range(25):
            u = s / 24.0
            px = x0 + (x1 - x0) * u
            py = y0 + (y1 - y0) * u + math.sin(math.pi * u) * 75.0
            pts.append((px, py))
        draw.line([(p[0] + 4, p[1] + 8) for p in pts], fill=(0, 0, 0, 80), width=6)
        draw.line(pts, fill=(*look["string"], 225), width=5)

    # Draw static card bodies + drop shadows + pushpins + optional user photo or route map
    f_kick = _load_font(26, bold=True)
    f_head = _load_font(44, bold=True, serif=(look_name == "cork_evidence"))
    f_body = _load_font(30, bold=False, serif=(look_name == "cork_evidence"))

    for c in cards:
        x0 = c["cx"] - c["w"] // 2
        y0 = c["cy"] - c["h"] // 2
        x1 = x0 + c["w"]
        y1 = y0 + c["h"]

        # Drop shadow
        draw.rounded_rectangle([x0 + 16, y0 + 20, x1 + 16, y1 + 20], radius=16, fill=(0, 0, 0, 115))
        # Card surface
        draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(*look["card_bg"], 255), outline=(*look["card_edge"], 255), width=4)
        # Top accent stripe
        draw.rectangle([x0 + 4, y0 + 4, x1 - 4, y0 + 14], fill=(*look["accent"], 255))

        # Pushpin at top-center
        px, py = c["cx"], y0 + 28
        draw.ellipse([px - 14, py - 10, px + 18, py + 22], fill=(0, 0, 0, 95))
        draw.ellipse([px - 15, py - 15, px + 15, py + 15], fill=(*look["accent"], 255), outline=(255, 255, 255, 180), width=3)

        # Kicker & Headline
        draw.text((x0 + 42, y0 + 48), c["kicker"][:44], fill=(*look["accent"], 255), font=f_kick)
        hl_lines = _wrap_text(c["headline"], 28)[:2]
        ty = y0 + 92
        for line in hl_lines:
            draw.text((x0 + 42, ty), line, fill=(*look["ink"], 255), font=f_head)
            ty += 54

        # Divider line
        draw.line([(x0 + 42, ty + 8), (x1 - 42, ty + 8)], fill=(*look["card_edge"], 160), width=2)
        body_y = ty + 28

        # Optional real photo inset OR stylized route map on final card
        if c["photo_path"] and os.path.isfile(c["photo_path"]):
            try:
                ph = Image.open(c["photo_path"]).convert("RGB")
                ph.thumbnail((320, 220))
                img.paste(ph, (x1 - ph.width - 42, body_y))
            except Exception:
                pass
        elif c["card_type"] == "route_map":
            mx0, my0, mx1, my1 = x1 - 360, body_y, x1 - 42, y1 - 48
            draw.rounded_rectangle([mx0, my0, mx1, my1], radius=10, fill=(*look["bg"], 210), outline=(*look["card_edge"], 220), width=2)
            # Stylized map grid & dashed route
            for gx in range(mx0 + 36, mx1, 44):
                draw.line([(gx, my0), (gx, my1)], fill=(*look["grid"], 140), width=1)
            for gy in range(my0 + 36, my1, 44):
                draw.line([(mx0, gy), (mx1, gy)], fill=(*look["grid"], 140), width=1)
            p_start = (mx0 + 46, my1 - 46)
            p_mid = ((mx0 + mx1) // 2, my0 + 78)
            p_end = (mx1 - 48, my0 + 54)
            draw.line([p_start, p_mid, p_end], fill=(*look["accent"], 240), width=5)
            for pt in (p_start, p_mid, p_end):
                draw.ellipse([pt[0] - 9, pt[1] - 9, pt[0] + 9, pt[1] + 9], fill=(*look["accent"], 255), outline=(255, 255, 255, 230), width=2)
            draw.text((mx0 + 18, my0 + 14), "STORY ROUTE", fill=(255, 255, 255, 200), font=_load_font(18, bold=True))

        # Body quote lines
        max_c = 28 if (c["card_type"] == "route_map" or c["photo_path"]) else 42
        q_lines = _wrap_text(c["quote"], max_c)[:4]
        c["body_origin"] = (x0 + 42, body_y)
        c["body_lines"] = q_lines
        qy = body_y
        for ql in q_lines:
            draw.text((x0 + 42, qy), ql, fill=(*look["muted"], 255), font=f_body)
            qy += 42

    return img


def _render_frame(
    world_base: Image.Image,
    look: dict,
    cards: List[dict],
    t: float,
    total_dur: float,
    out_w: int,
    out_h: int,
    vignette_mask: np.ndarray,
) -> Image.Image:
    """Render one frame of the continuous camera gliding across the designed world with live word-cued overlays."""
    # Determine active card & smooth camera interpolation (final 2.4s pulls back to reveal full board)
    pullback_dur = min(2.4, total_dur * 0.16)
    pullback_start = max(0.1, total_dur - pullback_dur)

    if t >= pullback_start:
        u = ease_in_out_cubic((t - pullback_start) / max(0.1, pullback_dur))
        last = cards[-1]
        cam_x = last["cx"] + (BOARD_W * 0.5 - last["cx"]) * u
        cam_y = last["cy"] + (BOARD_H * 0.5 - last["cy"]) * u
        # Zoom out from card close-up (~1320w) to full 3840w world
        view_w = 1360.0 + (BOARD_W - 1360.0) * u
    else:
        active_idx = 0
        for i, c in enumerate(cards):
            if t >= c["start_sec"]:
                active_idx = i
        cur = cards[active_idx]
        prev = cards[max(0, active_idx - 1)]
        glide_dur = min(0.85, (cur["end_sec"] - cur["start_sec"]) * 0.28)
        local_t = max(0.0, t - cur["start_sec"])
        if active_idx > 0 and local_t < glide_dur:
            u = ease_in_out_cubic(local_t / max(0.05, glide_dur))
            cam_x = prev["cx"] + (cur["cx"] - prev["cx"]) * u
            cam_y = prev["cy"] + (cur["cy"] - prev["cy"]) * u
            # Slight arc zoom-out mid-glide for true camera crane feel
            view_w = 1340.0 + 260.0 * math.sin(math.pi * u)
        else:
            # Subtle alive push-in + gentle organic camera breathing while holding on card
            hold_u = min(1.0, local_t / max(0.5, cur["end_sec"] - cur["start_sec"]))
            cam_x = cur["cx"] + math.sin(t * 0.9) * 10.0
            cam_y = cur["cy"] + math.cos(t * 0.7) * 8.0
            view_w = 1380.0 - 90.0 * hold_u

    view_h = view_w * (out_h / float(out_w))
    x0 = max(0.0, min(BOARD_W - view_w, cam_x - view_w * 0.5))
    y0 = max(0.0, min(BOARD_H - view_h, cam_y - view_h * 0.5))
    x1 = x0 + view_w
    y1 = y0 + view_h

    # Crop camera viewport from 3840x2160 world and scale cleanly to output resolution
    crop = world_base.crop((int(x0), int(y0), int(x1), int(y1))).resize((out_w, out_h), Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(crop, "RGBA")

    sx = out_w / view_w
    sy = out_h / view_h

    def to_screen(wx: float, wy: float) -> Tuple[float, float]:
        return (wx - x0) * sx, (wy - y0) * sy

    # Draw live word-cued animations on visible cards: highlighter swipe, rolling counter, pen circle, slamming stamp
    for c in cards:
        if t < c["start_sec"] + 0.15:
            continue
        cue_t = c["cue_sec"]
        age = t - cue_t

        # 1. Highlighter swipe across first body line (starts 0.25s after card start)
        hl_age = t - (c["start_sec"] + 0.35)
        if hl_age > 0.0 and c.get("body_origin"):
            hl_p = min(1.0, ease_in_out_cubic(hl_age / 0.55))
            bx, by = c["body_origin"]
            hx0, hy0 = to_screen(bx - 6, by + 2)
            hx1, hy1 = to_screen(bx + 420 * hl_p, by + 36)
            if hx1 > 0 and hx0 < out_w and hy1 > 0 and hy0 < out_h:
                draw.rectangle([hx0, hy0, hx1, hy1], fill=(*look["highlight"], 88))

        # 2. Rolling numeric counter (if card has a number)
        if c.get("counter") and age > -0.2:
            prefix, target_val, suffix = c["counter"]
            cnt_p = min(1.0, max(0.0, (t - (c["start_sec"] + 0.25)) / 1.15))
            val_now = target_val * (1.0 - (1.0 - cnt_p) ** 3)
            val_str = f"{prefix}{val_now:,.0f}{suffix}" if target_val >= 10 else f"{prefix}{val_now:.1f}{suffix}"
            cx_s, cy_s = to_screen(c["cx"] - c["w"] * 0.43, c["cy"] + c["h"] * 0.30)
            if -200 < cx_s < out_w + 200 and -100 < cy_s < out_h + 100:
                f_cnt = _load_font(max(18, int(52 * sx)), bold=True)
                draw.text((cx_s, cy_s), val_str, fill=(*look["accent"], 255), font=f_cnt)
                # Hand-drawn pen circle around rolling counter once settled
                if cnt_p > 0.72:
                    circ_p = min(1.0, (cnt_p - 0.72) / 0.28)
                    rx, ry = 130 * sx, 38 * sy
                    pts = []
                    steps = max(4, int(28 * circ_p))
                    for k in range(steps + 1):
                        ang = -0.3 + (2.0 * math.pi * k / 28.0)
                        pts.append((cx_s + 95 * sx + math.cos(ang) * rx, cy_s + 26 * sy + math.sin(ang) * ry))
                    if len(pts) >= 2:
                        draw.line(pts, fill=(*look["accent"], 215), width=max(2, int(4 * sx)))

        # 3. Slamming rubber stamp on exact word cue (spring overshoot scale!)
        if age >= 0.0:
            st_p = min(1.0, age / 0.22)
            # Spring overshoot: drops from 1.75x -> 0.94x -> 1.0x
            scale = 1.0 + 0.75 * math.exp(-st_p * 7.5) * math.cos(st_p * 5.2)
            stx, sty = to_screen(c["cx"] + c["w"] * 0.22, c["cy"] + c["h"] * 0.28)
            if -220 < stx < out_w + 220 and -120 < sty < out_h + 120:
                bw = max(44, int(220 * sx * scale))
                bh = max(20, int(68 * sy * scale))
                alpha = int(min(235, 255 * min(1.0, age / 0.08)))
                draw.rounded_rectangle(
                    [stx - bw // 2, sty - bh // 2, stx + bw // 2, sty + bh // 2],
                    radius=max(4, int(8 * sx)),
                    outline=(*look["accent"], alpha),
                    width=max(2, int(5 * sx)),
                    fill=(*look["accent"], int(alpha * 0.14)),
                )
                f_st = _load_font(max(12, int(30 * sx * scale)), bold=True)
                draw.text((stx, sty), c["stamp"], fill=(*look["accent"], alpha), font=f_st, anchor="mm")

    # Apply soft moving radial spotlight vignette so the active card stays the unmistakable hero
    arr = np.asarray(crop, dtype=np.float32)
    arr *= vignette_mask
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def _build_vignette_mask(w: int, h: int, dark_strength: float) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(1, w) - 0.5) * 2.0
    ny = (yy / max(1, h) - 0.5) * 2.0
    r2 = np.clip(nx * nx * 0.75 + ny * ny * 0.95, 0.0, 1.8)
    mask = 1.0 - dark_strength * np.clip((r2 - 0.28) / 1.3, 0.0, 1.0)
    return mask[:, :, None].astype(np.float32)


def render_documentary_board(
    film: dict,
    outdir: str,
    width: int = 1280,
    height: int = 720,
    fps: int = 30,
    look_name: Optional[str] = None,
    letterbox: bool = False,
) -> Path:
    """Render a full continuous-camera documentary board film from film.json."""
    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)
    meta = film.get("meta", {})
    shots = film.get("shots", [])
    if not shots:
        raise ValueError("film.json has no shots")

    chosen_look = look_name or meta.get("look", "cork_evidence")
    if chosen_look not in BOARD_LOOKS:
        chosen_look = "cork_evidence"
    look = BOARD_LOOKS[chosen_look]

    # 1. Generate narration voice track + word timestamps (exact sync!)
    voice_wav = out_path / "voice.wav"
    timing = build_voice_track(film, str(voice_wav), str(out_path / "dialogue_timing.json"))
    shot_durs = timing.get("shot_durations") or [float(s.get("duration_sec", 4.5)) for s in shots]
    word_ts = timing.get("word_timestamps", [])

    cards = _build_card_layout(shots, look)
    cursor = 0.0
    for idx, c in enumerate(cards):
        dur = float(shot_durs[idx]) if idx < len(shot_durs) else float(shots[idx].get("duration_sec", 4.5))
        c["start_sec"] = round(cursor, 3)
        c["end_sec"] = round(cursor + dur, 3)
        # Cue stamp slam on the first matching spoken word inside this beat (or 55% through beat)
        beat_words = [w for w in word_ts if c["start_sec"] <= float(w.get("start", -1)) < c["end_sec"]]
        if len(beat_words) >= 3:
            c["cue_sec"] = round(float(beat_words[len(beat_words) // 2]["start"]), 3)
        else:
            c["cue_sec"] = round(c["start_sec"] + dur * 0.52, 3)
        cursor += dur

    total_dur = round(cursor + 2.2, 3)  # extra 2.2s for sweeping full-board pull-back reveal

    # 2. Synthesize tactile documentary SFX (camera glide whooshes + stamp slams + counter chimes)
    sfx_wav = out_path / "board_sfx.wav"
    sc = CinemaScore(total_dur)
    for idx, c in enumerate(cards):
        if idx > 0:
            sc.add_foley("whoosh", max(0.0, c["start_sec"] - 0.05), 0.75, gain=0.18)
        sc.add_foley("impact_boom", c["cue_sec"], 0.45, gain=0.20)
        if c.get("counter"):
            sc.add_ui_pop(c["start_sec"] + 0.35, kind="chime", gain=0.18)
    sc.add_foley("whoosh", max(0.0, total_dur - 2.3), 1.4, gain=0.20)
    sc.export_wav(str(sfx_wav), target_peak_db=-8.0)

    # Mix voice + SFX cleanly
    mix_wav = out_path / "board_mix.wav"
    if voice_wav.is_file() and voice_wav.stat().st_size > 1000:
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(voice_wav), "-i", str(sfx_wav),
            "-filter_complex", "[0:a]highpass=f=80,loudnorm=I=-15:TP=-1.5:LRA=9[v];[1:a]volume=0.45[s];[v][s]amix=inputs=2:duration=longest[aout]",
            "-map", "[aout]", "-ar", "44100", "-ac", "2", str(mix_wav),
        ])
    else:
        mix_wav = sfx_wav

    # 3. Paint the single 3840x2160 designed world canvas once, then render continuous camera frames
    world_base = _paint_world_base(chosen_look, look, cards, meta.get("title", "Documentary Film"))
    vig_mask = _build_vignette_mask(width, height, look["spotlight_dark"])

    raw_mp4 = out_path / "board_raw.mp4"
    total_frames = max(1, int(round(total_dur * fps)))
    with FilmAssembler(str(raw_mp4), width=width, height=height, fps=fps) as assembler:
        for f_idx in range(total_frames):
            t = f_idx / float(fps)
            frame = _render_frame(world_base, look, cards, t, total_dur, width, height, vig_mask)
            assembler.write_frame(frame)

    # 4. Burn in clean cinema captions + optional 2.39:1 letterbox + audio mux
    from render_from_json import build_cinema_captions_ass  # noqa: E402

    ass_path = out_path / "board_captions.ass"
    has_ass = build_cinema_captions_ass(film, timing, width, height, str(ass_path))

    final_mp4 = out_path / "final_documentary_cinema.mp4"
    vf_parts = []
    if letterbox:
        bar_h = max(2, int(height * 0.11))
        vf_parts.append(f"drawbox=x=0:y=0:w=iw:h={bar_h}:color=black:t=fill,drawbox=x=0:y=ih-{bar_h}:w=iw:h={bar_h}:color=black:t=fill")
    if has_ass:
        esc = str(ass_path).replace("\\", "/").replace(":", "\\:")
        vf_parts.append(f"ass='{esc}'")

    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4), "-i", str(mix_wav)]
    if vf_parts:
        cmd.extend(["-vf", ",".join(vf_parts)])
    cmd.extend([
        "-map", "0:v", "-map", "1:a", "-shortest",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_mp4),
    ])
    subprocess.check_call(cmd)
    print(f"Documentary Board Cinema exported: {final_mp4} ({width}x{height} @ {fps}fps, {total_dur:.1f}s, look={chosen_look}, cards={len(cards)})")
    return final_mp4


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Render a continuous-camera documentary world film from film.json.")
    parser.add_argument("--film", required=True, help="Path to film.json")
    parser.add_argument("--outdir", default="build_doc_cinema", help="Output directory")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--look", choices=list(BOARD_LOOKS.keys()), default=None)
    parser.add_argument("--letterbox", action="store_true")
    args = parser.parse_args()

    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    render_documentary_board(film, args.outdir, width=args.width, height=args.height, fps=args.fps, look_name=args.look, letterbox=args.letterbox)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
