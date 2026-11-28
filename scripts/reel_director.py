#!/usr/bin/env python3
"""
reel_director.py - Multi-Template Dynamic 9:16 `/reel` Director (v22.0).

Eliminates repetitive single-template reels and removes the forced pixel-avatar lock.
Automatically routes any brief.json / film.json into 5 genuinely distinct native 9:16 vertical
templates with flexible cast modes (--avatar studio_2d | none | pixel):

  1. cinematic_thriller  -> Native 9:16 moody drama/thriller (dynamic screen-cast lighting,
                            heavy vignette, 35mm film grain, diegetic vertical DAW/EKG/alert
                            panels matched to each beat, Studio 2D Character with creeping
                            micro-expressions OR faceless drama — ZERO pixel avatar)
  2. liquid_editorial    -> Native 9:16 Remotion + Remocn + iArt Liquid Glass, Data-Viz curves,
                            KPI Bento & Soft-Blur-In typography (faceless motion design)
  3. creative_fx_reel    -> Native 9:16 Matter.js physics words, Rough.js sketchy diagrams,
                            thinking-orbs, p5.brush watercolor & Anime.js choreography
  4. whiteboard_studio   -> Native 9:16 whiteboard/chalkboard/comic/neon explainer with comic
                            bubbles, animated props & 2D Studio Character
  5. retro_pixel_creator -> Classic 9:16 HyperMotion 4-tone isometric 3D + 48x48 pixel avatar
                            (opt-in only, never forced!)
"""

import argparse
from sound_engine import resolve_studio_sfx
from color_grade import grade_frame, ffmpeg_lut_filter
from smart_frame import smart_crop_to_aspect
from editor_fx import apply_directional_blur, luma_matte_blend
from font_resolver import load_premium_font
import json
import math
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from character_kit import normalize_character  # noqa: E402
from cinema_engine import FilmAssembler, ease_in_out_cubic  # noqa: E402
from cinema_postfx import apply_screen_light_cast, apply_thriller_postfx  # noqa: E402
from pro_ui_renderer import draw_pro_daw_screen  # noqa: E402
from sound_engine import CinemaScore  # noqa: E402
from studio_characters import draw_studio_character  # noqa: E402
from taste_director import VIBE_ARCHETYPES, roll_design_plan  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402

REEL_TEMPLATES = (
    "auto",
    "chromium_luxury",
    "editorial_taste",
    "ink_line_art",
    "cinematic_thriller",
    "liquid_editorial",
    "creative_fx_reel",
    "whiteboard_studio",
    "retro_pixel_creator",
)


def _font(size: int, bold: bool = True, mono: bool = False):
    return load_premium_font(size, bold=bold, mono=mono)


def pick_reel_template(film: dict) -> str:
    """Auto-select the best native 9:16 template from the story's tone and keywords."""
    blob = (
        film.get("meta", {}).get("title", "") + " "
        + film.get("meta", {}).get("logline", "") + " "
        + " ".join(" ".join(d.get("text", "") for d in s.get("dialogue", [])) for s in film.get("shots", []))
    ).lower()
    if any(k in blob for k in ("ink", "line art", "line-art", "hand-drawn", "day/night", "day night", "walker", "pen on paper", "motion craft")):
        return "ink_line_art"
    if any(k in blob for k in ("flatline", "hospital", "horror", "thriller", "dark", "isolation", "heartbeat", "death", "mystery", "waveform", "headphones")):
        return "cinematic_thriller"
    if any(k in blob for k in ("pixel", "8-bit", "16-bit", "retro", "arcade", "game dev")):
        return "retro_pixel_creator"
    if any(k in blob for k in ("gravity", "sketch", "watercolor", "orb", "physics", "diagram")):
        return "creative_fx_reel"
    if any(k in blob for k in ("saas", "launch", "retention", "chart", "revenue", "growth", "metrics", "api", "startup")):
        return "liquid_editorial"
    return "whiteboard_studio"


def _render_cinematic_thriller_9x16(
    film: dict,
    outdir: str,
    width: int = 720,
    height: int = 1280,
    fps: int = 24,
    avatar_mode: str = "studio_2d",
) -> Path:
    """Native 9:16 vertical dark-thriller reel (diegetic top monitor + studio character + safe-zone captions + dynamic rim light + 35mm grain)."""
    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)
    meta = film.get("meta", {})
    shots = film.get("shots", [])
    raw_chars = [c for c in film.get("characters", []) if c.get("archetype") != "narrator_only"]
    lead_dna = normalize_character(raw_chars[0]) if raw_chars else normalize_character({"name": "Lead", "preset": "default"})

    voice_wav = out_path / "voice.wav"
    timing_json = out_path / "dialogue_timing.json"
    timing = build_voice_track(film, str(voice_wav), str(timing_json))
    shot_durs = timing.get("shot_durations") or [float(s.get("duration_sec", 4.5)) for s in shots]

    beats = []
    cursor = 0.0
    for idx, sh in enumerate(shots):
        dur = float(shot_durs[idx]) if idx < len(shot_durs) else float(sh.get("duration_sec", 4.5))
        line = " ".join(d.get("text", "") for d in sh.get("dialogue", [])).strip() or sh.get("beat", "")
        low = line.lower()
        # Beat-matched diegetic monitor mode & screen light color
        if any(k in low for k in ("flatline", "4:12", "death", "delete", "rip")):
            daw_mode, light_rgb, kicker = "flatline", (52, 232, 138), "SIGNAL FLAT · 04:12 AM"
        elif any(k in low for k in ("beep", "hospital", "monitor", "crack", "horror")):
            daw_mode, light_rgb, kicker = "ekg", (238, 62, 72), "BACKGROUND TRACK · +24 dB"
        elif any(k in low for k in ("filter", "clarity", "memory", "warm", "whisper")):
            daw_mode, light_rgb, kicker = "sharp", (245, 192, 98), "VOCAL ISOLATOR · ACTIVE"
        else:
            daw_mode, light_rgb, kicker = "voice", (56, 189, 248), f"TRACK 04 · BEAT {idx + 1:02d}"
        beats.append({
            "idx": idx, "start": cursor, "end": cursor + dur, "dur": dur,
            "line": line, "daw_mode": daw_mode, "light_rgb": light_rgb, "kicker": kicker,
            "emotion": (sh.get("actors", [{}])[0].get("emotion", "calm") if sh.get("actors") else "calm"),
        })
        cursor += dur
    total_dur = max(4.0, cursor)

    # Procedural tense audio bed + beat SFX
    sfx_wav = out_path / "reel_sfx.wav"
    sc = CinemaScore(total_dur)
    for b in beats:
        if b["daw_mode"] == "ekg":
            sc.add_foley("heartbeat", b["start"], b["dur"], gain=0.22)
        elif b["daw_mode"] == "flatline":
            sc.add_foley("impact_boom", b["start"], 0.8, gain=0.20)
        else:
            sc.add_foley("whoosh", b["start"], 0.5, gain=0.14)
    sc.export_wav(str(sfx_wav), target_peak_db=-8.0)

    mix_wav = out_path / "reel_mix.wav"
    if voice_wav.is_file() and voice_wav.stat().st_size > 1000:
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", str(voice_wav), "-i", str(sfx_wav),
            "-filter_complex", "[0:a]highpass=f=80,loudnorm=I=-14:TP=-1.2:LRA=9[v];[1:a]volume=0.45[s];[v][s]amix=inputs=2:duration=longest[aout]",
            "-map", "[aout]", "-ar", "44100", "-ac", "2", str(mix_wav),
        ])
    else:
        mix_wav = sfx_wav

    f_kicker = _font(17, bold=True, mono=True)
    f_title = _font(32, bold=True)
    f_cap = _font(28, bold=True)

    raw_mp4 = out_path / "reel_raw.mp4"
    total_frames = max(1, int(round(total_dur * fps)))

    with FilmAssembler(str(raw_mp4), width=width, height=height, fps=fps) as asm:
        for f_idx in range(total_frames):
            t = f_idx / float(fps)
            cur = beats[0]
            for b in beats:
                if t >= b["start"]:
                    cur = b
            local_t = max(0.0, t - cur["start"])
            local_p = min(1.0, local_t / max(0.5, cur["dur"]))

            img = Image.new("RGBA", (width, height), (7, 10, 16, 255))
            d = ImageDraw.Draw(img, "RGBA")

            # Ambient vertical glow cone behind top diegetic monitor
            lr = cur["light_rgb"]
            glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            gd.ellipse([40, 120, width - 40, 680], fill=(lr[0], lr[1], lr[2], 78))
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=58)))

            # Top progress bar & title header (inside 9:16 top safe zone!)
            d.rectangle([0, 0, int(width * (t / total_dur)), 6], fill=(*lr, 255))
            d.rounded_rectangle([42, 68, width - 42, 114], radius=18, fill=(14, 20, 30, 210), outline=(*lr, 165), width=2)
            d.text((width // 2, 91), f"{meta.get('title', 'REEL').upper()}  ·  {cur['kicker']}", fill=(*lr, 245), font=f_kicker, anchor="mm")

            # Upper-Middle Native 9:16 Diegetic Pro DAW Monitor (fits 100% inside 720px width — ZERO clipping!)
            draw_pro_daw_screen(
                img, (38, 146, width - 38, 540), t,
                mode=cur["daw_mode"],
                eq_progress=(local_p if cur["daw_mode"] == "sharp" else 0.0),
                bg_isolate_clicked=(cur["daw_mode"] in ("ekg", "flatline")),
                gain_norm=(1.0 if cur["daw_mode"] in ("ekg", "flatline") else local_p * 0.5),
                header_title=cur["kicker"],
            )

            # Center-Lower 2D Studio Character with continuous micro-expressions & screen-cast glow (NO pixel avatar!)
            if avatar_mode != "none":
                eye_w = 0.85 if cur["daw_mode"] == "ekg" else (0.55 if cur["daw_mode"] == "flatline" else 0.0)
                brow_t = 0.80 if cur["daw_mode"] in ("ekg", "flatline") else 0.25
                gaze_x = math.sin(t * 2.4) * 0.65 if cur["daw_mode"] == "ekg" else 0.0
                emo = "surprised" if cur["daw_mode"] == "ekg" else ("sad" if cur["daw_mode"] == "flatline" else ("laughing" if cur["daw_mode"] == "sharp" else "calm"))
                draw_studio_character(
                    img, lead_dna, (width * 0.50, height * 0.78), scale_px=340,
                    time_sec=t, facing="front", emotion=emo, pose="standing",
                    mouth_open=(0.45 if cur["daw_mode"] == "ekg" else 0.0),
                    gaze_xy=(gaze_x, -0.35), eye_widen=eye_w, brow_tension=brow_t,
                    breath_rate_hz=(4.8 if cur["daw_mode"] == "ekg" else 2.2),
                )

            # Native 9:16 Safe-Zone Word-Highlighted Caption Card (above bottom 20% UI bar!)
            if cur["line"]:
                cap_box = [42, int(height * 0.785), width - 42, int(height * 0.915)]
                d.rounded_rectangle(cap_box, radius=18, fill=(8, 12, 20, 225), outline=(*lr, 160), width=2)
                wrapped = textwrap.wrap(cur["line"], width=30)[:3]
                ty = cap_box[1] + 22
                for ln in wrapped:
                    d.text((width // 2, ty), ln, fill=(244, 248, 255, 255), font=f_cap, anchor="mt")
                    ty += 38

            # Apply dynamic screen-cast rim light + thriller vignette + subtle film grain!
            lit = apply_screen_light_cast(img, lr, intensity=0.28, origin_norm=(0.50, 0.34), radius_norm=0.78)
            final_f = apply_thriller_postfx(lit, vignette_strength=0.58, grain_amount=5.5, frame_seed=f_idx)
            asm.write_frame(final_f)

    final_mp4 = out_path / "master_reel_9x16.mp4"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4), "-i", str(mix_wav),
        "-map", "0:v", "-map", "1:a", "-shortest",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_mp4),
    ])
    print(f"Native 9:16 Cinematic Thriller Reel exported: {final_mp4} ({width}x{height} @ {fps}fps, {total_dur:.1f}s)")
    return final_mp4



def _render_editorial_taste_9x16(
    film: dict,
    outdir: str,
    width: int = 720,
    height: int = 1280,
    fps: int = 24,
    vibe_override: str = "",
    design_variance: int = 8,
    motion_intensity: int = 7,
    visual_density: int = 4,
) -> Path:
    """Native 9:16 Leonxlnx-grade Editorial Reel: Asymmetric Swiss typography, Double-Bezel cards, massive whitespace, ZERO cheap pills, ZERO pixel avatar."""
    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)
    meta = film.get("meta", {})
    shots = film.get("shots", [])
    all_text = " ".join(" ".join(d.get("text", "") for d in s.get("dialogue", [])) for s in shots)
    plan = roll_design_plan(meta.get("title", "Editorial"), all_text, design_variance, motion_intensity, visual_density)
    vibe_name = vibe_override if vibe_override in VIBE_ARCHETYPES else plan["vibe"]
    tok = VIBE_ARCHETYPES[vibe_name]
    layout_mode = plan["layout"]
    print(f"Editorial Taste Plan: vibe={vibe_name} | layout={layout_mode} | dials={plan['dials']}")

    voice_wav = out_path / "voice.wav"
    timing_json = out_path / "dialogue_timing.json"
    timing = build_voice_track(film, str(voice_wav), str(timing_json))
    shot_durs = timing.get("shot_durations") or [float(s.get("duration_sec", 4.0)) for s in shots]

    beats = []
    cursor = 0.0
    for idx, sh in enumerate(shots):
        dur = float(shot_durs[idx]) if idx < len(shot_durs) else float(sh.get("duration_sec", 4.0))
        line = " ".join(d.get("text", "") for d in sh.get("dialogue", [])).strip() or sh.get("beat", "")
        words = line.split()
        # Extract punchy 3-5 word editorial display headline + clean supporting body
        hl = " ".join(words[:5]).rstrip(".,!?")
        sub = " ".join(words[5:]) if len(words) > 5 else ""
        beats.append({"idx": idx, "start": cursor, "end": cursor + dur, "dur": dur, "line": line, "hl": hl, "sub": sub})
        cursor += dur
    total_dur = max(4.0, cursor)

    sfx_wav = out_path / "editorial_sfx.wav"
    sc = CinemaScore(total_dur)
    for i, b in enumerate(beats):
        if i > 0:
            sc.add_foley("whoosh", max(0.0, b["start"] - 0.04), 0.38, gain=0.12)
        sc.add_ui_pop(b["start"] + 0.12, kind="pop", gain=0.16)
    sc.export_wav(str(sfx_wav), target_peak_db=-9.0)

    mix_wav = out_path / "editorial_mix.wav"
    if voice_wav.is_file() and voice_wav.stat().st_size > 1000:
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", str(voice_wav), "-i", str(sfx_wav),
            "-filter_complex", "[0:a]highpass=f=80,loudnorm=I=-14:TP=-1.2:LRA=9[v];[1:a]volume=0.40[s];[v][s]amix=inputs=2:duration=longest[aout]",
            "-map", "[aout]", "-ar", "44100", "-ac", "2", str(mix_wav),
        ])
    else:
        mix_wav = sfx_wav

    def _f(sz, bold=True, serif=False, mono=False):
        p = (
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if (serif and bold)
            else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf" if serif
            else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if mono
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
            else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        )
        return ImageFont.truetype(p, sz) if os.path.isfile(p) else ImageFont.load_default()

    f_num = _f(142, bold=True, serif=False)
    f_hl = _f(56, bold=True, serif=tok["serif_display"])
    f_sub = _f(28, bold=False, serif=False)
    f_meta = _f(15, bold=True, mono=True)

    raw_mp4 = out_path / "editorial_raw.mp4"
    total_frames = max(1, int(round(total_dur * fps)))

    with FilmAssembler(str(raw_mp4), width=width, height=height, fps=fps) as asm:
        for f_idx in range(total_frames):
            t = f_idx / float(fps)
            cur = beats[0]
            for b in beats:
                if t >= b["start"]:
                    cur = b
            local_t = max(0.0, t - cur["start"])
            # Asymmetric timing: graceful 0.42s ease-out entrance!
            enter_p = ease_in_out_cubic(min(1.0, local_t / 0.42))
            slide_y = int((1.0 - enter_p) * 34)

            img = Image.new("RGBA", (width, height), (*tok["bg"], 255))
            d = ImageDraw.Draw(img, "RGBA")

            # Subtle Swiss architectural grid lines (restrained, high-taste)
            grid_a = 28 if tok["dark"] else 22
            for gx in (64, width // 2, width - 64):
                d.line([(gx, 0), (gx, height)], fill=(*tok["ink"], grid_a), width=1)
            d.line([(0, 148), (width, 148)], fill=(*tok["border"], 140), width=1)
            d.line([(0, height - 180), (width, height - 180)], fill=(*tok["border"], 140), width=1)

            # Razor-thin top progress rule
            d.rectangle([0, 0, int(width * (t / total_dur)), 5], fill=(*tok["accent"], 255))

            # Clean editorial masthead (NO cheap "SCENE 01" pills!)
            d.text((64, 98), meta.get("title", "EDITORIAL").upper()[:32], fill=(*tok["ink"], 220), font=f_meta)
            d.text((width - 64, 98), f"{cur['idx'] + 1:02d} / {len(beats):02d}", fill=(*tok["accent"], 240), font=f_meta, anchor="ra")

            # Oversized architectural numeral watermark (varies left/right by beat for true layout variance!)
            align_right = (cur["idx"] % 2 == 1) and (design_variance >= 6)
            num_x = (width - 72) if align_right else 62
            d.text((num_x, 195 + slide_y // 2), f"0{cur['idx'] + 1}", fill=(*tok["accent"], 42 if tok["dark"] else 34), font=f_num, anchor=("ra" if align_right else "la"))

            # Nested "Double-Bezel" Editorial Card (Leonxlnx signature!)
            card_top = 340 + slide_y
            card_bot = 860 + slide_y
            # Outer bezel
            d.rounded_rectangle([54, card_top, width - 54, card_bot], radius=24, fill=(*tok["border"], 70), outline=(*tok["border"], 210), width=2)
            # Inner precision surface
            d.rounded_rectangle([64, card_top + 10, width - 64, card_bot - 10], radius=18, fill=(*tok["surface"], 255), outline=(*tok["border"], 120), width=1)
            # Single vertical signal bar (10% accent discipline)
            bar_x = (width - 82) if align_right else 82
            d.rounded_rectangle([bar_x, card_top + 42, bar_x + 6, card_top + 148], radius=3, fill=(*tok["accent"], 255))

            # Left-aligned or right-aligned asymmetric editorial display typography
            tx = (width - 108) if align_right else 108
            anch = "ra" if align_right else "la"
            hl_lines = textwrap.wrap(cur["hl"], width=15)[:3]
            ty = card_top + 48
            for ln in hl_lines:
                d.text((tx, ty), ln, fill=(*tok["ink"], 255), font=f_hl, anchor=anch)
                ty += 68

            # Hairline rule separating headline from supporting copy
            d.line([(104, ty + 18), (width - 104, ty + 18)], fill=(*tok["border"], 180), width=1)
            if cur["sub"]:
                sy = ty + 44
                for sl in textwrap.wrap(cur["sub"], width=30)[:4]:
                    d.text((tx, sy), sl, fill=(*tok["muted"], 255), font=f_sub, anchor=anch)
                    sy += 40

            # Bottom safe-zone clean editorial footer (no clutter!)
            cta = meta.get("cta_overlay") or "BUILT WITH TASTE · ZERO AI SLOP"
            d.text((width // 2, height - 134), cta.upper()[:42], fill=(*tok["muted"], 210), font=f_meta, anchor="mm")

            # Subtle organic paper/film grain
            out_f = apply_thriller_postfx(img, vignette_strength=(0.35 if tok["dark"] else 0.08), grain_amount=3.5, frame_seed=f_idx)
            asm.write_frame(out_f)

    final_mp4 = out_path / "master_reel_9x16.mp4"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4), "-i", str(mix_wav),
        "-map", "0:v", "-map", "1:a", "-shortest",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_mp4),
    ])
    print(f"Native 9:16 Editorial Taste Reel exported: {final_mp4} ({width}x{height} @ {fps}fps, {total_dur:.1f}s, vibe={vibe_name})")
    return final_mp4


def _render_ink_line_art_9x16(
    film: dict,
    outdir: str,
    fps: int = 24,
    personality: str = "premium",
) -> Path:
    """
    v24.0 Native 9:16 Thin Ink-on-Paper + Motion Craft Renderer:
      - JDhruv14/line-art-animation: continuous day/night cycle, open-stroke limbs, planted-foot walker
      - LottieFiles/motion-design-skill: 3 motion layers (Primary/Secondary/Ambient), personality curves
      - franciscop/ola: velocity-preserving smooth camera tracking
      - Manim: progressive ink stroke draw-on
      - drawcall/Proton: ambient wind/firefly particle emitter
      - lemomo-ai/lemo-opuscar: readability hold floor
    """
    from motion_engine import (
        OlaValue,
        ProtonEmitter,
        ease_personality,
        readability_hold_sec,
        spring_eval,
        clamp,
    )
    from line_art_engine import (
        GaitSolver,
        daynight_palette,
        draw_ink_street_backdrop,
        draw_ink_walker,
        make_paper_canvas,
    )
    from cinema_postfx import apply_thriller_postfx

    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)
    width, height = 720, 1280
    meta = film.get("meta", {})
    scenes = film.get("scenes", [])
    if not scenes:
        scenes = [{"id": "s1", "duration": 4.0, "narration": meta.get("title", "Motion Craft"), "caption": "Living ink on paper."}]

    # Enforce Lemo-Opuscar readability floor on every beat
    beats = []
    cur_t = 0.0
    for idx, sc in enumerate(scenes):
        hl = (sc.get("headline") or sc.get("title") or sc.get("narration") or f"Moment {idx + 1}").strip()
        sub = (sc.get("caption") or sc.get("subtext") or "").strip()
        if sub == hl:
            sub = ""
        dur = max(float(sc.get("duration", 3.6)), readability_hold_sec(hl + " " + sub))
        beats.append({"idx": idx, "start": cur_t, "end": cur_t + dur, "dur": dur, "hl": hl, "sub": sub})
        cur_t += dur
    total_dur = max(4.0, cur_t)
    total_frames = max(1, int(round(total_dur * fps)))

    # Audio bed (quiet atmospheric ambient + soft pulse)
    mix_wav = out_path / "mix.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", f"anoisesrc=d={total_dur:.2f}:c=pink:r=48000:a=0.015",
        "-af", "lowpass=f=480,afade=t=in:d=0.6,afade=t=out:st=" + f"{max(0.1, total_dur - 0.8):.2f}:d=0.8",
        "-c:a", "pcm_s16le", str(mix_wav),
    ])

    f_hl = _font(44, bold=True)
    f_sub = _font(25, bold=False)
    f_meta = _font(18, bold=True)

    raw_mp4 = out_path / "raw_ink_9x16.mp4"
    gait = GaitSolver("walk")
    ola_card_y = OlaValue(0.0, smooth_time=0.22)
    emitter = ProtonEmitter(width, height, preset="ink_bloom", count=36, seed=24, accent_rgb=(218, 130, 68))

    walker_x = width * 0.14
    ground_y = height * 0.80

    with FilmAssembler(str(raw_mp4), width=width, height=height, fps=fps) as asm:
        for f_idx in range(total_frames):
            t = f_idx / fps
            dt = 1.0 / fps
            # Continuous Day -> Sunset -> Indigo Night cycle across the reel
            tau = 0.04 + 0.72 * (t / total_dur)
            pal = daynight_palette(tau)
            paper_rgb = pal["paper"]
            ink_rgb = pal["ink"]
            accent_rgb = pal["accent"]
            nf = float(pal["night_factor"])

            # Find active beat
            cur = beats[-1]
            for b in beats:
                if b["start"] <= t < b["end"]:
                    cur = b
                    break
            local_t = t - cur["start"]
            enter_p = ease_personality(clamp(local_t / 0.55), personality=personality, direction="enter")
            spring_p = spring_eval(local_t, stiffness=170.0, damping=22.0)

            # Ola velocity-preserving subtle card offset per beat
            ola_card_y.set(14.0 if (cur["idx"] % 2 == 1) else 0.0)
            card_shift = ola_card_y.step(dt)

            # Layer 1: Textured archival paper canvas (zero flat plastic)
            canvas = make_paper_canvas(width, height, paper_rgb, seed=10 + (f_idx % 4))

            # Layer 2 (Ambient): Hand-inked living street with Manim progressive draw-on + glowing night windows
            draw_prog = clamp(t / 1.4, 0.08, 1.0)
            draw_ink_street_backdrop(canvas, t, ground_y, pal, draw_progress=draw_prog)

            # Layer 3 (Primary character): Planted-foot walker advancing at exact gait.speed * scale
            scale = 1.55
            walker_x = ((width * 0.12) + gait.speed * scale * 0.42 * t) % (width + 120) - 60
            d = ImageDraw.Draw(canvas, "RGBA")
            draw_ink_walker(
                d, walker_x, ground_y, t, scale=scale, facing=1, kind="walk",
                paper_rgb=paper_rgb, ink_rgb=ink_rgb, accent_rgb=accent_rgb, wind=1.15,
            )

            # Layer 4 (Ambient Particles - Proton): drifting ink motes / warm fireflies at night
            emitter.accent = pal["lamp"] if nf > 0.45 else accent_rgb
            emitter.step(dt, wind_x=14.0)
            emitter.render_rgba(canvas, opacity=0.38 + 0.35 * nf)

            # Layer 5 (Editorial Double-Bezel Typography Card — top safe zone, zero overlap with walker!)
            d = ImageDraw.Draw(canvas, "RGBA")
            # Razor-thin progress rule
            d.rectangle([0, 0, int(width * (t / total_dur)), 5], fill=(*accent_rgb, 255))
            d.text((56, 76), meta.get("title", "MOTION CRAFT").upper()[:30], fill=(*ink_rgb, 210), font=f_meta)
            d.text((width - 56, 76), f"{cur['idx'] + 1:02d} / {len(beats):02d}", fill=(*accent_rgb, 240), font=f_meta, anchor="ra")

            slide_y = int((1.0 - enter_p) * 28 + card_shift)
            c_top = 148 + slide_y
            c_bot = 500 + slide_y
            card_bg = (28, 36, 62, 236) if nf > 0.45 else (252, 249, 243, 236)
            card_ink = (242, 238, 228) if nf > 0.45 else (26, 28, 34)
            bezel_col = (*ink_rgb, 55)
            d.rounded_rectangle([46, c_top, width - 46, c_bot], radius=22, fill=bezel_col, outline=(*ink_rgb, 110), width=2)
            d.rounded_rectangle([54, c_top + 8, width - 54, c_bot - 8], radius=16, fill=card_bg, outline=(*ink_rgb, 65), width=1)

            # Secondary motion: spring-animated vertical accent bar
            bar_h = int(clamp(spring_p, 0.0, 1.05) * 96)
            d.rounded_rectangle([76, c_top + 38, 82, c_top + 38 + bar_h], radius=3, fill=(*accent_rgb, 255))

            ty = c_top + 42
            for ln in textwrap.wrap(cur["hl"], width=18)[:3]:
                d.text((102, ty), ln, fill=(*card_ink, 255), font=f_hl)
                ty += 56
            if cur["sub"]:
                sy = ty + 18
                for sl in textwrap.wrap(cur["sub"], width=32)[:3]:
                    d.text((102, sy), sl, fill=(*card_ink, 210), font=f_sub)
                    sy += 34

            # Subtle bottom editorial footer
            cta = meta.get("cta_overlay") or "INK & MOTION CRAFT · V24"
            d.text((width // 2, height - 92), cta.upper()[:42], fill=(*ink_rgb, 185), font=f_meta, anchor="mm")

            out_f = apply_thriller_postfx(canvas, vignette_strength=(0.30 if nf > 0.5 else 0.08), grain_amount=2.5, frame_seed=f_idx)
            asm.write_frame(out_f)

    final_mp4 = out_path / "master_reel_9x16.mp4"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4), "-i", str(mix_wav),
        "-map", "0:v", "-map", "1:a", "-shortest",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_mp4),
    ])
    print(f"Native 9:16 Ink Line-Art Reel exported: {final_mp4} ({width}x{height} @ {fps}fps, {total_dur:.1f}s)")
    return final_mp4

def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-Template Native 9:16 /reel Director (v26.0).")
    parser.add_argument("--film", required=True, help="Path to film.json")
    parser.add_argument("--outdir", default="build_reel", help="Output directory")
    parser.add_argument("--reel-template", default="auto", choices=list(REEL_TEMPLATES))
    parser.add_argument("--avatar", default="studio_2d", choices=["studio_2d", "none", "pixel"], help="Character style (default: studio_2d, never forces pixel!)")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--vibe", default="", help="Optional Leonxlnx vibe override: editorial_luxury|industrial_brutalist|ethereal_glass|soft_structuralism")
    parser.add_argument("--variance", type=int, default=8, help="DESIGN_VARIANCE dial (1-10)")
    parser.add_argument("--motion", type=int, default=7, help="MOTION_INTENSITY dial (1-10)")
    parser.add_argument("--density", type=int, default=4, help="VISUAL_DENSITY dial (1-10)")
    parser.add_argument("--personality", default="premium", choices=["playful", "premium", "corporate", "energetic"], help="LottieFiles Motion Personality")
    parser.add_argument("--product-image", default="", help="Optional product photo for Chromium Luxury Commercial mode")
    parser.add_argument("--export-gif", action="store_true", help="Also export palette-quantized looping preview.gif (gifenc-inspired)")
    args = parser.parse_args()

    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    chosen = pick_reel_template(film) if args.reel_template == "auto" else args.reel_template
    print(f"Reel Director selected native 9:16 template: '{chosen}' (avatar={args.avatar})")

    if chosen == "chromium_luxury" or args.product_image:
        if args.product_image:
            cmd = [sys.executable, str(SCRIPT_DIR / "chromium_studio.py"), "--product-image", args.product_image, "--outdir", args.outdir, "--brand", film.get("meta", {}).get("title", "FLAGSHIP"), "--fps", str(args.fps)]
            if args.export_gif:
                cmd.append("--export-gif")
            return subprocess.call(cmd)
    if chosen == "ink_line_art":
        mp4 = _render_ink_line_art_9x16(film, args.outdir, fps=args.fps, personality=args.personality)
        subprocess.run([sys.executable, str(SCRIPT_DIR / "qa_audit.py"), str(mp4), "--outdir", args.outdir], check=False)
        if args.export_gif:
            from gif_exporter import export_mp4_to_gif
            export_mp4_to_gif(str(mp4), str(Path(args.outdir) / "preview.gif"), width=420, fps=12, max_sec=6.0)
        return 0
    if chosen == "editorial_taste":
        mp4 = _render_editorial_taste_9x16(film, args.outdir, fps=args.fps, vibe_override=args.vibe, design_variance=args.variance, motion_intensity=args.motion, visual_density=args.density)
        subprocess.run([sys.executable, str(SCRIPT_DIR / "qa_audit.py"), str(mp4), "--outdir", args.outdir], check=False)
        return 0
    if chosen == "cinematic_thriller":
        mp4 = _render_cinematic_thriller_9x16(film, args.outdir, fps=args.fps, avatar_mode=args.avatar)
        subprocess.run([sys.executable, str(SCRIPT_DIR / "qa_audit.py"), str(mp4), "--outdir", args.outdir], check=False)
        return 0
    if chosen == "liquid_editorial":
        return subprocess.call([sys.executable, str(SCRIPT_DIR / "remocn_renderer.py"), "--film", args.film, "--outdir", args.outdir, "--aspect", "9:16", "--template", "iart_motion", "--fps", str(args.fps)])
    if chosen == "creative_fx_reel":
        return subprocess.call([sys.executable, str(SCRIPT_DIR / "remocn_renderer.py"), "--film", args.film, "--outdir", args.outdir, "--aspect", "9:16", "--template", "creative_fx", "--fps", str(args.fps)])
    if chosen == "whiteboard_studio":
        cm = "pixel_avatar" if args.avatar == "pixel" else "studio_2d"
        return subprocess.call([sys.executable, str(SCRIPT_DIR / "stickman_director.py"), "--film", args.film, "--outdir", args.outdir, "--aspect", "9:16", "--cast-mode", cm, "--fps", str(args.fps)])
    # retro_pixel_creator (opt-in only!)
    return subprocess.call([sys.executable, str(SCRIPT_DIR / "hyper_renderer.py"), "--film", args.film, "--outdir", args.outdir, "--fps", str(args.fps), "--theme", "dark_terminal"])


if __name__ == "__main__":
    raise SystemExit(main())


def get_mode_sfx(query: str):
    """v25.0 studio MP3 SFX resolver for reel_director.py."""
    return resolve_studio_sfx(query)


def apply_pro_editor_finish(frame, grade: str = 'apple_studio', blur_dx: float = 0.0, crop_wh=None, blend_to=None, blend_p: float = 0.0, lut_name: str = ''):
    """v27.0 Pro Editor finishing pass for reel_director.py."""
    if lut_name:
        return ffmpeg_lut_filter(lut_name)
    out = smart_crop_to_aspect(frame, crop_wh[0], crop_wh[1]) if crop_wh else frame
    if abs(blur_dx) >= 1.5:
        out = apply_directional_blur(out, blur_dx, 0.0)
    if blend_to is not None and 0.0 < blend_p < 1.0:
        out = luma_matte_blend(out, blend_to, blend_p)
    return grade_frame(out, grade)
