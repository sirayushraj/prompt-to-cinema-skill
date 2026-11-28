#!/usr/bin/env python3
"""
render_from_json.py - v5.0 "True Film Director" Renderer.

Upgrades in v5.0:
  - REAL overlapping Cross-Dissolves & Soft Golden Light-Bloom Transitions (no flat yellow blank screens!)
  - Multi-camera room blocking (desk vs panoramic rain window) + visual story_prop inserts
  - Spatial layering: foreground passing cars drawn cleanly IN FRONT of sidewalk walkers
  - Safe-zone upper-sky CTA placement (NEVER covers the protagonist's face!)
"""

import argparse
import json
import math
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Dict

from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from cinema_engine import Camera, CharacterRig, FilmAssembler, PALETTES, ParticleSystem, ScenePainter, ease_in_out_cubic  # noqa: E402
from sound_engine import build_score_from_film  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402

SCALE_HEIGHT_RATIO = {"EWS": 0.24, "WS": 0.36, "MS": 0.74, "MCU": 0.96, "CU": 1.28, "ECU": 1.60}


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    return f"{int(sec // 3600)}:{int((sec % 3600) // 60):02d}:{sec % 60.0:05.2f}"


def _esc_ass(t: str) -> str:
    return t.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def build_cinema_captions_ass(film: dict, timing: dict, width: int, height: int, out_ass: str) -> bool:
    events = timing.get("events", [])
    total_dur = float(timing.get("duration_sec", 15.0))
    hook_txt = film.get("meta", {}).get("hook_overlay", "")
    cta_txt = film.get("meta", {}).get("cta_overlay", "")
    if not events and not hook_txt and not cta_txt:
        return False

    fs = max(28, int(height * 0.044))
    hook_fs = max(36, int(height * 0.060))
    margin_v = int(height * 0.095)
    margin_lr = int(width * 0.09)

    # NOTE: CtaCard uses Alignment 8 (top-center negative sky space) so it NEVER covers faces!
    header = f"""[Script Info]
Title: Cinema Typography & Captions
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CinemaCap,DejaVu Sans,{fs},&H00F8FAFC,&H0064BEF5,&H000A0C12,&H9606080C,1,0,0,0,100,100,0.4,0,1,3,2,2,{margin_lr},{margin_lr},{margin_v},1
Style: HookTop,DejaVu Sans,{hook_fs},&H00FFFFFF,&H0064BEF5,&H00080A10,&H99000000,1,0,0,0,100,100,1.0,0,1,4,2,8,{margin_lr},{margin_lr},{int(height * 0.08)},1
Style: CtaCard,DejaVu Sans,{int(fs * 1.12)},&H0064BEF5,&H00FFFFFF,&H00080A10,&HA0000000,1,0,0,0,100,100,0.8,0,1,4,2,8,{margin_lr},{margin_lr},{int(height * 0.09)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    title_txt = film.get("meta", {}).get("title", "")
    if hook_txt:
        hw = _esc_ass(textwrap.fill(hook_txt.strip().upper(), width=34))
        lines.append(f"Dialogue: 2,{_fmt_ass_time(0.15)},{_fmt_ass_time(min(3.4, total_dur))},HookTop,,0,0,0,,{{\\fad(180,320)}}{hw}\n")
    elif title_txt:
        tw = _esc_ass(title_txt.strip().upper())
        lines.append(f"Dialogue: 2,{_fmt_ass_time(0.25)},{_fmt_ass_time(min(2.6, total_dur))},HookTop,,0,0,0,,{{\\fad(300,400)}}{tw}\n")

    for ev in events:
        st, en = float(ev["start_sec"]), float(ev["end_sec"])
        if en <= st + 0.1:
            en = st + 1.8
        speaker = ev.get("speaker_name", "")
        wrapped = _esc_ass(textwrap.fill(ev["text"].strip(), width=46))
        prefix = f"{{\\c&H0064BEF5}}{_esc_ass(speaker.upper())}: {{\\c&H00F8FAFC}}" if (speaker and len(film.get("characters", [])) > 1) else ""
        lines.append(f"Dialogue: 1,{_fmt_ass_time(st)},{_fmt_ass_time(en)},CinemaCap,,0,0,0,,{{\\fad(100,120)}}{prefix}{wrapped}\n")

    if cta_txt and total_dur > 4.0:
        cw = _esc_ass(textwrap.fill(cta_txt.strip(), width=38))
        lines.append(f"Dialogue: 2,{_fmt_ass_time(max(0.0, total_dur - 3.6))},{_fmt_ass_time(total_dur - 0.15)},CtaCard,,0,0,0,,{{\\fad(250,300)}}{cw}\n")

    Path(out_ass).write_text("".join(lines), encoding="utf-8")
    return True


def render_shot_frame(
    shot: dict,
    rigs: Dict[str, CharacterRig],
    particles: ParticleSystem,
    global_frame_idx: int,
    shot_frame_idx: int,
    shot_total_frames: int,
    fps: int,
    width: int,
    height: int,
    ssaa: int,
    lip_sync: Dict[str, list],
) -> Image.Image:
    rw, rh = width * ssaa, height * ssaa
    t = max(0.0, min(1.0, shot_frame_idx / max(1, shot_total_frames - 1)))
    time_sec = global_frame_idx / float(fps)

    palette = PALETTES.get(shot.get("lighting_palette", "sunrise_forest"), PALETTES["sunrise_forest"])
    cam = Camera(rw, rh)
    z_range = tuple(shot["camera_zoom_range"]) if shot.get("camera_zoom_range") else None
    cam.configure_for_shot(t, move=shot.get("camera_move", "slow_push_in"), angle=shot.get("camera_angle", "eye_level"), zoom_range=z_range, is_twist=bool(shot.get("is_twist_moment", False)))

    env = shot["environment"]
    setting = env["setting"]
    room_view = env.get("room_view", "desk")
    story_prop = env.get("story_prop", "none")

    sun_pos = (rw * 0.72, rh * 0.34) if setting != "quiet_room" else None
    img = ScenePainter.draw_sky(rw, rh, palette, sun_pos=sun_pos)
    if setting != "quiet_room":
        ScenePainter.draw_painterly_clouds(img, palette, cam, time_sec, seed=101 + hash(shot["id"]) % 500)
    ScenePainter.draw_environment(img, setting=setting, palette=palette, cam=cam, time_sec=time_sec, shot_scale=shot["shot_scale"], camera_angle=shot["camera_angle"], seed=17 + hash(shot["id"]) % 900, room_view=room_view)

    scale = shot["shot_scale"]
    scale_ratio = SCALE_HEIGHT_RATIO.get(scale, 0.65)
    is_seated = (setting == "quiet_room" and room_view == "desk")
    use_head_anchor = scale in ("MS", "MCU", "CU", "ECU") or setting == "quiet_room"

    for actor in shot.get("actors", []):
        cid = actor["character_id"]
        rig = rigs.get(cid)
        if not rig:
            continue
        wx = float(actor.get("x_norm", 0.5)) * rw
        if use_head_anchor:
            head_y_ratio = {"EWS": 0.44, "WS": 0.44, "MS": 0.38, "MCU": 0.38, "CU": 0.40, "ECU": 0.44}.get(scale, 0.38)
            wy = rh * head_y_ratio
        else:
            # Grounded cleanly ON the raised sidewalk (y = 0.80 * H) in rainy_city!
            wy = rh * (0.80 if setting == "rainy_city" else float(actor.get("y_norm", 0.82)))

        sx, sy = cam.project(wx, wy, depth=1.0)
        mouth_vals = lip_sync.get(cid, [])
        mouth_open = float(mouth_vals[global_frame_idx]) if global_frame_idx < len(mouth_vals) else 0.0
        rig.draw(
            img=img, anchor_xy=(sx, sy), scale_px=rh * scale_ratio * cam.zoom, palette=palette,
            time_sec=time_sec, progress=t, facing=actor.get("facing", "three_quarter_right"),
            emotion=actor.get("emotion", "calm"), pose_start=actor.get("pose_start", "standing"),
            pose_end=actor.get("pose_end", "standing"), mouth_open=mouth_open,
            anchor_is_head=use_head_anchor, seated_at_desk=is_seated,
        )

    # Foreground spatial layers (desk in front of seated actor; passing cars in front of sidewalk!)
    if is_seated:
        ScenePainter.draw_quiet_room_foreground_desk(img, palette, cam, time_sec)
    elif setting == "rainy_city" and scale in ("WS", "MS"):
        ScenePainter.draw_rainy_city_foreground_cars(img, palette, time_sec)

    # Visual "Show, Don't Tell" story prop insert
    if story_prop and story_prop != "none":
        ScenePainter.draw_story_prop(img, story_prop, t, time_sec)

    p_col = palette.rim_light if env["weather"] != "falling_leaves" else palette.accent_glow
    particles.draw(img, time_sec, p_col, alpha=145)
    if setting != "quiet_room":
        ScenePainter.draw_foreground_frame(img, env.get("foreground_frame", "none"), palette, cam, time_sec, seed=88 + hash(shot["id"]) % 400)
    img = ScenePainter.apply_filmic_bloom(img, strength=0.28 if shot.get("is_twist_moment") else 0.18)

    if abs(cam.tilt_deg) > 0.1:
        img = img.rotate(cam.tilt_deg, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=palette.shadow + (255,))
    if ssaa > 1:
        img = img.resize((width, height), Image.Resampling.LANCZOS)
    return img


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a directed 60fps HTML cinema film from film.json.")
    parser.add_argument("--film", required=True)
    parser.add_argument("--outdir", default="build_cinema")
    parser.add_argument("--ssaa", type=int, default=2, choices=[1, 2])
    parser.add_argument("--fps", type=int, default=0)
    parser.add_argument("--voice-backend", default="auto", choices=["auto", "edge-tts", "piper", "say", "sapi", "espeak-ng", "captions_only"])
    parser.add_argument("--no-captions", action="store_true")
    parser.add_argument("--skip-html", action="store_true")
    parser.add_argument("--letterbox", action="store_true", help="Add theatrical 2.39:1 anamorphic cinema bars")
    parser.add_argument("--style", default="", choices=["", "narrative", "documentary_board", "remocn_stage", "whiteboard_explainer", "stickman"], help="Cinema render style (default: from film.meta or narrative)")
    parser.add_argument("--look", default="", choices=["", "cork_evidence", "studio_charcoal", "blueprint_paper", "night_slate"], help="World look for documentary_board style")
    parser.add_argument("--template", default="product_launch", choices=["product_launch", "cinematic_story", "tech_explainer", "social_reel"], help="Template for remocn_stage style")
    parser.add_argument("--stickman-style", default="minimal_whiteboard", help="Visual style for stickman mode")
    args = parser.parse_args()

    film_path = Path(args.film)
    film = json.loads(film_path.read_text(encoding="utf-8"))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    val_res = subprocess.run([sys.executable, str(SCRIPT_DIR / "validate_storyboard.py"), str(film_path)])
    if val_res.returncode != 0:
        return val_res.returncode

    meta = film["meta"]
    chosen_style = args.style or meta.get("cinema_style", "narrative")
    if chosen_style in ("whiteboard_explainer", "stickman"):
        from stickman_director import render_stickman_video
        sm_fps = args.fps if args.fps > 0 else 24
        c_mode = "stickman" if chosen_style == "stickman" else "studio_2d"
        sm_mp4 = render_stickman_video(film, str(outdir), width=1280, height=720, fps=sm_fps, stickman_style=args.stickman_style, cast_mode=c_mode)
        qa_script = SCRIPT_DIR / "qa_audit.py"
        if qa_script.is_file():
            subprocess.run([sys.executable, str(qa_script), str(sm_mp4), "--outdir", str(outdir)])
        return 0
    if chosen_style == "remocn_stage":
        from remocn_renderer import render_remocn_stage
        rm_fps = args.fps if args.fps > 0 else 30
        rm_mp4 = render_remocn_stage(
            film, str(outdir), width=1280, height=720, fps=rm_fps,
            template=args.template, letterbox=args.letterbox,
        )
        qa_script = SCRIPT_DIR / "qa_audit.py"
        if qa_script.is_file():
            subprocess.run([sys.executable, str(qa_script), str(rm_mp4), "--outdir", str(outdir)])
        return 0
    if chosen_style == "documentary_board":
        from documentary_board import render_documentary_board
        doc_fps = args.fps if args.fps > 0 else 30
        doc_w, doc_h = int(meta.get("width", 1280)), int(meta.get("height", 720))
        if doc_h == 692:
            doc_h = 720
        doc_mp4 = render_documentary_board(
            film, str(outdir), width=doc_w, height=doc_h, fps=doc_fps,
            look_name=(args.look or meta.get("look", "cork_evidence")),
            letterbox=args.letterbox,
        )
        qa_script = SCRIPT_DIR / "qa_audit.py"
        if qa_script.is_file():
            subprocess.run([sys.executable, str(qa_script), str(doc_mp4), "--outdir", str(outdir)])
        if not args.skip_html:
            slug = "".join(c if c.isalnum() else "_" for c in meta["title"].lower()).strip("_") or "cinema_film"
            out_html = str(outdir / f"{slug}.html")
            subprocess.check_call([
                sys.executable, str(SCRIPT_DIR / "package_html_cinema.py"),
                "--video", str(doc_mp4), "--poster", "",
                "--title", meta["title"], "--description", meta.get("logline", ""), "--output", out_html,
            ])
        return 0
    fps = args.fps if args.fps > 0 else int(meta.get("fps", 60))
    width, height = int(meta.get("width", 1280)), int(meta.get("height", 692))

    voices_wav = str(outdir / "voices.wav")
    timing_json = str(outdir / "dialogue_timing.json")
    timing = build_voice_track(film, voices_wav, timing_json, backend=args.voice_backend)
    lip_sync = timing.get("lip_sync", {})

    score_wav = str(outdir / "score_master.wav")
    build_score_from_film(film, score_wav, voices_wav=voices_wav, timing_json=timing_json)

    rigs = {c["id"]: CharacterRig(c) for c in film["characters"]}
    shots = film["shots"]
    silent_mp4 = str(outdir / "video_silent.mp4")
    poster_jpg = str(outdir / "poster.jpg")
    poster_saved = False
    global_f = 0
    poster_shot_idx = min(len(shots) - 1, max(1, len(shots) // 3))

    particles_list = [
        ParticleSystem(width * args.ssaa, height * args.ssaa, count=50, mode=s["environment"]["weather"], seed=42 + idx * 13)
        for idx, s in enumerate(shots)
    ]

    with FilmAssembler(silent_mp4, width=width, height=height, fps=fps, crf=20) as asm:
        for s_idx, shot in enumerate(shots):
            n_frames = max(1, int(round(float(shot["duration_sec"]) * fps)))
            next_shot = shots[s_idx + 1] if (s_idx + 1 < len(shots)) else None
            # True seamless cross-dissolve / light-bloom overlap (0.45s) instead of flat blank screens!
            dissolve_f = int(0.45 * fps) if (next_shot and shot["transition_out"] in ("cross_dissolve", "dip_to_gold", "dip_to_white")) else 0
            fade_in_f = int(0.65 * fps) if (s_idx == 0 and shot["transition_in"] == "fade_from_black") else 0
            fade_out_f = int(0.85 * fps) if (s_idx == len(shots) - 1 and shot["transition_out"] == "fade_to_black") else 0

            for sf in range(n_frames):
                frame = render_shot_frame(shot, rigs, particles_list[s_idx], global_f, sf, n_frames, fps, width, height, args.ssaa, lip_sync)
                if not poster_saved and s_idx == poster_shot_idx and sf == n_frames // 2:
                    frame.convert("RGB").save(poster_jpg, quality=88)
                    poster_saved = True

                # True overlapping cross-dissolve / warm light-leak transition into next shot!
                if dissolve_f > 0 and next_shot is not None and sf >= n_frames - dissolve_f:
                    dt = (sf - (n_frames - dissolve_f)) / float(max(1, dissolve_f))
                    e_dt = ease_in_out_cubic(dt)
                    next_n = max(1, int(round(float(next_shot["duration_sec"]) * fps)))
                    frame_b = render_shot_frame(next_shot, rigs, particles_list[s_idx + 1], global_f, sf - (n_frames - dissolve_f), next_n, fps, width, height, args.ssaa, lip_sync)
                    frame = Image.blend(frame.convert("RGBA"), frame_b.convert("RGBA"), e_dt)
                    if shot["transition_out"] == "dip_to_gold":
                        # Soft golden light-leak peak (max 45% opacity — NEVER a flat blank yellow wall!)
                        leak = math.sin(dt * math.pi) * 0.45
                        frame.alpha_composite(Image.new("RGBA", frame.size, (252, 212, 128, int(leak * 255))))

                fade_col, fade_amt = None, 0.0
                if fade_in_f > 0 and sf < fade_in_f:
                    fade_col, fade_amt = (0, 0, 0), 1.0 - (sf / fade_in_f)
                elif fade_out_f > 0 and sf >= n_frames - fade_out_f:
                    fade_col, fade_amt = (0, 0, 0), (sf - (n_frames - fade_out_f)) / max(1, fade_out_f)

                asm.write_frame(frame, fade_color=fade_col, fade_amount=fade_amt)
                global_f += 1

    ass_path = str(outdir / "cinema_captions.ass")
    has_caps = (not args.no_captions) and build_cinema_captions_ass(film, timing, width, height, ass_path)
    master_mp4 = str(outdir / "master.mp4")

    if has_caps:
        esc_ass = ass_path.replace("\\", "/").replace(":", "\\:")
        cmd = [
            "ffmpeg", "-y", "-v", "error", "-i", silent_mp4, "-i", score_wav,
            "-vf", (f"drawbox=x=0:y=0:w=iw:h=ih*0.075:color=black:t=fill,drawbox=x=0:y=ih*0.925:w=iw:h=ih*0.075:color=black:t=fill,ass='{esc_ass}'" if args.letterbox else f"ass='{esc_ass}'"),
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
            "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium", "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", "-shortest", master_mp4,
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-v", "error", "-i", silent_mp4, "-i", score_wav,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", "-shortest", master_mp4,
        ]
    subprocess.check_call(cmd)
    print(f"Mastered 60fps MP4 ({'with captions & overlays' if has_caps else 'no captions'}): {master_mp4}")

    qa_script = SCRIPT_DIR / "qa_audit.py"
    if qa_script.is_file():
        subprocess.run([sys.executable, str(qa_script), master_mp4, "--outdir", str(outdir)])

    if not args.skip_html:
        slug = "".join(c if c.isalnum() else "_" for c in meta["title"].lower()).strip("_") or "cinema_film"
        out_html = str(outdir / f"{slug}.html")
        subprocess.check_call([
            sys.executable, str(SCRIPT_DIR / "package_html_cinema.py"),
            "--video", master_mp4, "--poster", poster_jpg if os.path.isfile(poster_jpg) else "",
            "--title", meta["title"], "--description", meta["logline"], "--output", out_html,
        ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
