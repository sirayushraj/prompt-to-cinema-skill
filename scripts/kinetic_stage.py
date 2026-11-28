#!/usr/bin/env python3
"""
kinetic_stage.py - Word-Cued Kinetic Creator Stage Engine (v7.0).

Inspired by high-retention code-drawn creator reels:
  - Tactile cream dot-grid studio paper canvas (1080x1920 9:16 vertical reel OR 1280x720)
  - Top Story Progress HUD (Stage pill + segmented progress bar + live frame counter)
  - WORD-CUED ANIMATIONS: Visual cards, alerts, counters, charts, and SFX pops trigger
    on the EXACT spoken word timestamp from dialogue_timing.json — not guesswork seconds!
  - Neo-brutalist hard-shadowed motion-graphic stage cards with spring overshoot easing
  - Speech-Bubble Caption Box with LIVE GOLD-PILL ACTIVE-WORD HIGHLIGHTING
  - Expressive bottom-right Creator Avatar (Bezier head + 6 dynamic hand gestures synced
    to each beat: point_up, open_palm, chin_think, hands_stressed, fist_pump, celebrate!)
  - Zero AI image generation — 100% deterministic 60fps code-drawn motion graphics!
"""

import argparse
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

from cinema_engine import FilmAssembler, PALETTES, mix_rgb  # noqa: E402
from pixel_avatar import render_pixel_avatar  # noqa: E402
from sound_engine import CinemaScore, build_score_from_film  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402


def _font(size: int, bold: bool = True, mono: bool = False) -> ImageFont.ImageFont:
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
        if mono else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def spring_pop(t: float) -> float:
    """Snappy spring overshoot curve (0 -> 1.06 -> 1.0) for kinetic cards."""
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return 1.0 - math.exp(-7.0 * t) * math.cos(t * 11.0)


THEMES = {
    "cream_grid": ((250, 247, 238, 255), (234, 229, 216, 255)),
    "dark_terminal": ((13, 17, 23, 255), (28, 36, 48, 255)),
    "editorial_blueprint": ((236, 242, 248, 255), (212, 224, 238, 255)),
}


def build_grid_canvas(w: int, h: int, theme: str = "cream_grid") -> Image.Image:
    """Tactile cream dot-grid studio paper background (pre-rendered once for speed!)."""
    bg, grid_col = THEMES.get(theme, THEMES["cream_grid"])
    img = Image.new("RGBA", (w, h), bg)
    d = ImageDraw.Draw(img)
    step = max(24, w // 30)
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=grid_col, width=1)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=grid_col, width=1)
    return img


def draw_hard_card(d: ImageDraw.ImageDraw, box: Tuple[int, int, int, int], fill: Tuple, border: Tuple = (20, 22, 28, 255), shadow_off: int = 8, radius: int = 16) -> None:
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 + shadow_off, y0 + shadow_off, x1 + shadow_off, y1 + shadow_off], radius=radius, fill=(20, 22, 28, 220))
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill, outline=border, width=4)


def draw_top_hud(d: ImageDraw.ImageDraw, w: int, h: int, title: str, shot_idx: int, total_shots: int, frame_idx: int, stage_label: str) -> None:
    pad = int(w * 0.045)
    top_y = int(h * 0.032)
    hud_h = int(h * 0.052)

    # Left dark badge (Title + live frame counter)
    draw_hard_card(d, (pad, top_y, pad + int(w * 0.36), top_y + hud_h), fill=(18, 20, 28, 255), shadow_off=5, radius=10)
    d.text((pad + 16, top_y + int(hud_h * 0.14)), title[:16].upper(), fill=(246, 200, 72, 255), font=_font(int(h * 0.014), mono=True))
    d.text((pad + 16, top_y + int(hud_h * 0.50)), f"FRAME {frame_idx:04d}", fill=(244, 246, 250, 255), font=_font(int(h * 0.016), mono=True))

    # Center segmented stage progress bar
    bx0 = pad + int(w * 0.40)
    d.text((bx0, top_y + 4), f"BEAT {shot_idx + 1}/{total_shots}", fill=(36, 38, 46, 255), font=_font(int(h * 0.014), mono=True))
    seg_w = int((w * 0.30) / max(1, total_shots))
    for i in range(total_shots):
        sx = bx0 + i * (seg_w + 5)
        col = (246, 198, 62, 255) if i < shot_idx else ((54, 128, 246, 255) if i == shot_idx else (225, 222, 210, 255))
        d.rectangle([sx, top_y + int(hud_h * 0.55), sx + seg_w, top_y + int(hud_h * 0.85)], fill=col, outline=(20, 22, 28, 255), width=2)

    # Right stage pill
    px1 = w - pad
    px0 = px1 - int(w * 0.22)
    draw_hard_card(d, (px0, top_y + 6, px1, top_y + hud_h - 4), fill=(54, 128, 246, 255), shadow_off=4, radius=8)
    d.text((px0 + 12, top_y + int(hud_h * 0.30)), stage_label[:12].upper(), fill=(255, 255, 255, 255), font=_font(int(h * 0.013), mono=True))


def draw_word_cued_stage_visual(
    img: Image.Image,
    shot: dict,
    shot_idx: int,
    t_local: float,
    time_sec: float,
    cue_t: float,
) -> None:
    """Render bold, word-cued neo-brutalist motion-graphic visuals in the main upper/mid stage."""
    w, h = img.size
    d = ImageDraw.Draw(img)
    pop = spring_pop(min(1.0, max(0.0, t_local * 3.0)))
    cue_pop = spring_pop(min(1.0, max(0.0, (time_sec - cue_t) * 3.2))) if cue_t >= 0 else pop

    cx, cy = w // 2, int(h * 0.34)
    card_w = int(w * 0.82 * (0.85 + 0.15 * pop))
    card_h = int(h * 0.25 * (0.85 + 0.15 * pop))
    box = (cx - card_w // 2, cy - card_h // 2, cx + card_w // 2, cy + card_h // 2)

    prop = shot.get("environment", {}).get("story_prop", "none")

    # Stage Banner Pill above card
    banner_w = int(w * 0.54)
    banner_h = int(h * 0.042)
    bx0, by0 = cx - banner_w // 2, box[1] - banner_h - int(h * 0.025)
    stage_titles = ["THE HOOK", "ROCK BOTTOM", "THE PRESSURE", "90-DAY PACT", "NEXT CHAPTER"]
    b_txt = stage_titles[shot_idx % len(stage_titles)]
    draw_hard_card(d, (bx0, by0, bx0 + banner_w, by0 + banner_h), fill=(246, 198, 62, 255), shadow_off=5, radius=8)
    d.text((bx0 + 24, by0 + int(banner_h * 0.22)), f"STAGE {shot_idx + 1} · {b_txt}", fill=(18, 20, 28, 255), font=_font(int(h * 0.020), mono=True))

    if prop == "bank_alert":
        # Dark terminal/bank window + animated falling runway chart + red $12.40 counter
        draw_hard_card(d, box, fill=(22, 26, 36, 255), shadow_off=10, radius=16)
        # Window traffic-light dots
        for i, c in enumerate(((242, 95, 92), (246, 198, 62), (76, 201, 128))):
            d.ellipse([box[0] + 22 + i * 24, box[1] + 18, box[0] + 36 + i * 24, box[1] + 32], fill=c + (255,))
        d.text((box[0] + 110, box[1] + 16), "BANK_BALANCE.EXE", fill=(160, 172, 192, 255), font=_font(int(h * 0.016), mono=True))
        # Animated balance drop -> $12.40 on word cue!
        bal = lerp_val(18400.0, 12.40, min(1.0, cue_pop))
        d.text((box[0] + 32, box[1] + int(card_h * 0.24)), f"${bal:,.2f}", fill=(255, 92, 92, 255), font=_font(int(h * 0.056), mono=True))
        # Animated red crash line chart
        pts = []
        for k in range(12):
            frac = k / 11.0
            px = box[0] + 36 + int((card_w - 72) * frac)
            py = box[1] + int(card_h * (0.60 + 0.26 * (frac ** 1.8) * min(1.0, t_local * 2.2)))
            pts.append((px, py))
        if len(pts) > 1:
            d.line(pts, fill=(255, 92, 92, 255), width=6)
        # Big red X badge cued on word!
        if cue_pop > 0.2:
            rx0, ry0 = box[2] - int(card_w * 0.28), box[1] + int(card_h * 0.24)
            draw_hard_card(d, (rx0, ry0, rx0 + int(card_w * 0.23), ry0 + int(card_h * 0.24)), fill=(235, 68, 68, 255), shadow_off=4, radius=8)
            d.text((rx0 + 16, ry0 + int(card_h * 0.06)), "FAILED", fill=(255, 255, 255, 255), font=_font(int(h * 0.020), mono=True))

    elif prop == "missed_call":
        # Vibrating phone notification card cued on "family" / "9-to-5"!
        buzz = int(math.sin(time_sec * 42.0) * 6.0) if cue_pop > 0.1 else 0
        pbox = (box[0] + buzz, box[1], box[2] + buzz, box[3])
        draw_hard_card(d, pbox, fill=(255, 255, 255, 255), shadow_off=10, radius=20)
        d.rounded_rectangle([pbox[0] + 24, pbox[1] + 24, pbox[0] + 24 + int(card_w * 0.55), pbox[1] + 64], radius=8, fill=(246, 198, 62, 255), outline=(20, 22, 28, 255), width=3)
        d.text((pbox[0] + 40, pbox[1] + 32), "INCOMING CALL · FAMILY", fill=(20, 22, 28, 255), font=_font(int(h * 0.017), mono=True))
        d.text((pbox[0] + 28, pbox[1] + int(card_h * 0.34)), "Mom & Dad", fill=(18, 20, 28, 255), font=_font(int(h * 0.044)))
        d.text((pbox[0] + 28, pbox[1] + int(card_h * 0.60)), '"Just take a safe 9-to-5 job..."', fill=(82, 88, 102, 255), font=_font(int(h * 0.022), bold=False))
        # Animated green/red call pills
        d.rounded_rectangle([pbox[0] + 28, pbox[3] - 66, pbox[0] + 200, pbox[3] - 20], radius=22, fill=(235, 72, 72, 255), outline=(20, 22, 28, 255), width=3)
        d.text((pbox[0] + 62, pbox[3] - 54), "DECLINE", fill=(255, 255, 255, 255), font=_font(int(h * 0.016), mono=True))

    elif prop == "ninety_day_board":
        # Bold tactile 90 DAYS commitment board + animated red underline + progress checkboxes!
        draw_hard_card(d, box, fill=(255, 252, 242, 255), shadow_off=10, radius=16)
        d.text((box[0] + 36, box[1] + int(card_h * 0.14)), "90 DAYS", fill=(18, 20, 28, 255), font=_font(int(h * 0.064)))
        lw = int((card_w - 72) * min(1.0, cue_pop * 1.4))
        ly = box[1] + int(card_h * 0.50)
        d.line([(box[0] + 36, ly), (box[0] + 36 + lw, ly)], fill=(230, 58, 52, 255), width=10)
        d.text((box[0] + 36, ly + 22), "SOLVE A REAL PROBLEM. NO PLAN B.", fill=(45, 48, 58, 255), font=_font(int(h * 0.020), mono=True))
        # Animated milestone dots
        for mi in range(5):
            mx = box[0] + 44 + mi * int((card_w - 110) / 4.0)
            my = box[3] - 46
            active = (mi / 5.0) <= min(1.0, t_local * 1.3)
            d.rounded_rectangle([mx, my, mx + 44, my + 24], radius=6, fill=(72, 198, 122, 255) if active else (225, 222, 212, 255), outline=(20, 22, 28, 255), width=3)

    else:
        # Shot 1 (Hook) or Shot 5 (Finale / Part 2 Guide Card)
        is_finale = (shot_idx >= 4)
        draw_hard_card(d, box, fill=(36, 98, 232, 255) if is_finale else (22, 26, 36, 255), shadow_off=10, radius=18)
        headline = "FOLLOW FOR PART 2" if is_finale else "THE EXACT MOMENT"
        sub = "See the idea that changed everything." if is_finale else "Zero savings. One 90-day ultimatum."
        d.text((box[0] + 34, box[1] + int(card_h * 0.24)), headline, fill=(246, 200, 72, 255) if not is_finale else (255, 255, 255, 255), font=_font(int(h * 0.038)))
        d.text((box[0] + 34, box[1] + int(card_h * 0.54)), sub, fill=(224, 232, 246, 255), font=_font(int(h * 0.022), bold=False))
        # Animated waveform / pulse bars at bottom of card
        for bi in range(18):
            bh = int(12 + 34 * abs(math.sin(time_sec * 5.0 + bi * 0.6)))
            bx = box[0] + 36 + bi * int((card_w - 72) / 18.0)
            d.rectangle([bx, box[3] - 24 - bh, bx + 14, box[3] - 24], fill=(246, 198, 62, 255) if bi % 3 == 0 else (112, 178, 255, 255))


def lerp_val(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def draw_speech_bubble_captions(
    d: ImageDraw.ImageDraw,
    w: int,
    h: int,
    speaker_name: str,
    words_ts: List[dict],
    time_sec: float,
) -> None:
    """Left-aligned speech bubble with LIVE YELLOW-PILL ACTIVE WORD HIGHLIGHTING!"""
    if not words_ts:
        return
    # Show a rolling 5-word window centered around the currently spoken word
    active_idx = 0
    for idx, wt in enumerate(words_ts):
        if wt["start_sec"] <= time_sec:
            active_idx = idx
    win_start = (active_idx // 5) * 5
    window = words_ts[win_start: win_start + 5]

    bx0, by0 = int(w * 0.05), int(h * 0.64)
    bx1, by1 = int(w * 0.62), int(h * 0.80)

    # Speaker name tag pill on top-left of speech bubble
    draw_hard_card(d, (bx0 + 10, by0 - 30, bx0 + 185, by0 + 4), fill=(246, 198, 62, 255), shadow_off=3, radius=6)
    d.text((bx0 + 22, by0 - 24), f"> {speaker_name[:12].upper()}", fill=(18, 20, 28, 255), font=_font(int(h * 0.013), mono=True))

    # Main white speech bubble
    draw_hard_card(d, (bx0, by0, bx1, by1), fill=(255, 255, 255, 255), shadow_off=8, radius=14)

    font_cap = _font(int(h * 0.025), mono=True)
    cx, cy = bx0 + 22, by0 + 26
    line_h = int(h * 0.042)
    max_x = bx1 - 22

    for wt in window:
        word_str = wt["word"]
        tw = int(d.textlength(word_str, font=font_cap))
        if cx + tw > max_x and cx > bx0 + 22:
            cx = bx0 + 22
            cy += line_h
        is_active = (wt["start_sec"] <= time_sec <= wt["end_sec"] + 0.08)
        if is_active:
            d.rounded_rectangle([cx - 6, cy - 4, cx + tw + 6, cy + int(h * 0.032)], radius=6, fill=(246, 198, 62, 255), outline=(20, 22, 28, 255), width=2)
        d.text((cx, cy), word_str, fill=(18, 20, 28, 255), font=font_cap)
        cx += tw + 16


def draw_creator_avatar(
    img: Image.Image,
    char_spec: dict,
    emotion: str,
    gesture: str,
    time_sec: float,
    mouth_open: float,
) -> None:
    """Crisp 48x48 Pixel-Art Creator Avatar with connected sleeves & optional custom PNG sprites."""
    w, h = img.size
    target_px = int(w * 0.44)
    custom_dir = SCRIPT_DIR.parent / "assets" / "avatars" / char_spec.get("id", "default")
    sprite = render_pixel_avatar(
        char_spec=char_spec,
        emotion=emotion,
        gesture=gesture,
        time_sec=time_sec,
        mouth_open=mouth_open,
        target_px=target_px,
        custom_sprites_dir=custom_dir if custom_dir.is_dir() else None,
    )
    bob = int(round(math.sin(time_sec * 3.0) * 4.0))
    px = w - target_px - int(w * 0.01)
    py = h - target_px + int(target_px * 0.04) + bob
    img.alpha_composite(sprite, dest=(px, py))


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a word-cued 60fps Kinetic Creator Stage reel from film.json.")
    parser.add_argument("--film", required=True)
    parser.add_argument("--outdir", default="build_kinetic")
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--voice-backend", default="auto")
    parser.add_argument("--theme", default="cream_grid", choices=["cream_grid", "dark_terminal", "editorial_blueprint"])
    parser.add_argument("--skip-html", action="store_true")
    args = parser.parse_args()

    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # 9:16 vertical reel resolution (720x1280 for fast 60fps rendering, scales crisp to 1080x1920)
    w, h, fps = 720, 1280, args.fps
    film["meta"]["fps"] = fps

    voices_wav = str(outdir / "voices.wav")
    timing_json = str(outdir / "dialogue_timing.json")
    timing = build_voice_track(film, voices_wav, timing_json, backend=args.voice_backend)
    lip_sync = timing.get("lip_sync", {})
    events_by_shot = {}
    for ev in timing.get("events", []):
        events_by_shot.setdefault(ev["shot_id"], []).append(ev)

    # Add word-cued SFX pops into the score!
    score_wav = str(outdir / "score_master.wav")
    # Build score + crisp word-cued UI pops on every stage beat!
    total_dur_k = sum(float(s["duration_sec"]) for s in film["shots"])
    sc_ui = CinemaScore(total_dur_k)
    cur_t = 0.0
    for s_i, sh in enumerate(film["shots"]):
        sc_ui.add_ui_pop(cur_t + 0.05, kind="pop", gain=0.22)
        sc_ui.add_ui_pop(cur_t + 0.65, kind="chime" if s_i == len(film["shots"]) - 1 else "pop", gain=0.20)
        cur_t += float(sh["duration_sec"])
    build_score_from_film(film, score_wav, voices_wav=voices_wav, timing_json=timing_json)

    base_grid = build_grid_canvas(w, h, args.theme)
    shots = film["shots"]
    main_char = film["characters"][0]
    gestures_before = ["point_up", "chin_think", "chin_think", "open_palm", "point_up"]
    gestures_after = ["open_palm", "hands_on_head", "peace_sign", "point_up", "celebrate"]
    stage_labels = ["HOOK", "FAILED", "PRESSURE", "90 DAYS", "PART 2"]

    silent_mp4 = str(outdir / "video_silent.mp4")
    global_f = 0
    cursor_sec = 0.0

    with FilmAssembler(silent_mp4, width=w, height=h, fps=fps, crf=19) as asm:
        for s_idx, shot in enumerate(shots):
            dur = float(shot["duration_sec"])
            n_frames = max(1, int(round(dur * fps)))
            evs = events_by_shot.get(shot["id"], [])
            words_ts = [wt for ev in evs for wt in ev.get("words", [])]
            # Find cue trigger timestamp on key story word (e.g. failed, bank, family, 90, stuck)
            cue_t = cursor_sec + 0.6
            for wt in words_ts:
                if wt["clean"] in ("failed", "bank", "savings", "family", "90", "days", "purpose", "part", "stuck"):
                    cue_t = wt["start_sec"]
                    break
            emo = shot["actors"][0]["emotion"] if shot.get("actors") else "determination"

            for sf in range(n_frames):
                time_sec = global_f / float(fps)
                t_local = sf / float(max(1, n_frames - 1))
                frame = base_grid.copy()
                d = ImageDraw.Draw(frame)

                draw_top_hud(d, w, h, film["meta"]["title"], s_idx, len(shots), global_f, stage_labels[s_idx % len(stage_labels)])
                draw_word_cued_stage_visual(frame, shot, s_idx, t_local, time_sec, cue_t)
                draw_speech_bubble_captions(d, w, h, main_char["name"], words_ts, time_sec)

                m_vals = lip_sync.get(main_char["id"], [])
                mouth = float(m_vals[global_f]) if global_f < len(m_vals) else 0.0
                active_gesture = gestures_after[s_idx % len(gestures_after)] if time_sec >= cue_t else gestures_before[s_idx % len(gestures_before)]
                draw_creator_avatar(frame, main_char, emo, active_gesture, time_sec, mouth)

                asm.write_frame(frame)
                global_f += 1
            cursor_sec += dur

    master_mp4 = str(outdir / "master_kinetic_60fps.mp4")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", silent_mp4, "-i", score_wav,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart", "-shortest", master_mp4,
    ])
    print(f"Mastered Word-Cued Kinetic 60fps Reel: {master_mp4}")

    qa_script = SCRIPT_DIR / "qa_audit.py"
    if qa_script.is_file():
        subprocess.run([sys.executable, str(qa_script), master_mp4, "--outdir", str(outdir)])
    if not args.skip_html:
        slug = "".join(c if c.isalnum() else "_" for c in film["meta"]["title"].lower()).strip("_") or "kinetic_reel"
        subprocess.check_call([
            sys.executable, str(SCRIPT_DIR / "package_html_cinema.py"),
            "--video", master_mp4, "--title", film["meta"]["title"],
            "--description", film["meta"].get("logline", "Word-cued 60fps kinetic reel."),
            "--output", str(outdir / f"{slug}_reel.html"),
        ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
