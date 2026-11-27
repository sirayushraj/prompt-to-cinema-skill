#!/usr/bin/env python3
"""
render_from_json.py - Universal Deterministic Cinema Renderer (v2.0).

Executes any validated film.json end-to-end with ZERO AI image generation:
  1. Validates film.json against schema & cinema grammar
  2. Synthesizes script-driven character voices (male/female/age/emotion) + 60fps lip-sync timing
  3. Synthesizes vectorized cinema score + Foley + sidechain voice ducking
  4. Renders smooth 60fps frames (with optional 2x SSAA, CharacterRig emotions/lip-sync,
     bloom, foreground bokeh, and transitions) directly into FFmpeg
  5. Muxes H.264/AAC master.mp4, runs automated QA audit, and packages standalone HTML cinema
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional

from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from cinema_engine import Camera, CharacterRig, FilmAssembler, PALETTES, ParticleSystem, ScenePainter, lerp  # noqa: E402
from sound_engine import build_score_from_film  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402


SCALE_HEIGHT_RATIO = {
    "EWS": 0.16,
    "WS": 0.50,
    "MS": 0.72,
    "MCU": 0.92,
    "CU": 1.25,
    "ECU": 1.65,
}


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
    t = shot_frame_idx / max(1, shot_total_frames - 1)
    time_sec = global_frame_idx / float(fps)

    palette = PALETTES.get(shot.get("lighting_palette", "sunrise_forest"), PALETTES["sunrise_forest"])
    cam = Camera(rw, rh)
    z_range = tuple(shot["camera_zoom_range"]) if shot.get("camera_zoom_range") else None
    cam.configure_for_shot(
        t,
        move=shot.get("camera_move", "slow_push_in"),
        angle=shot.get("camera_angle", "eye_level"),
        zoom_range=z_range,
        is_twist=bool(shot.get("is_twist_moment", False)),
    )

    env = shot["environment"]
    sun_pos = (rw * 0.72, rh * 0.34) if env["setting"] != "quiet_room" else None
    img = ScenePainter.draw_sky(rw, rh, palette, sun_pos=sun_pos)
    ScenePainter.draw_painterly_clouds(img, palette, cam, time_sec, seed=101 + hash(shot["id"]) % 500)
    ScenePainter.draw_environment(
        img,
        setting=env["setting"],
        palette=palette,
        cam=cam,
        time_sec=time_sec,
        shot_scale=shot["shot_scale"],
        camera_angle=shot["camera_angle"],
        seed=17 + hash(shot["id"]) % 900,
    )

    # Render actors with locked identity, emotion, pose interpolation, and 60fps lip-sync
    scale_ratio = SCALE_HEIGHT_RATIO.get(shot["shot_scale"], 0.65)
    for actor in shot.get("actors", []):
        cid = actor["character_id"]
        rig = rigs.get(cid)
        if not rig:
            continue
        wx = float(actor.get("x_norm", 0.5)) * rw
        wy = float(actor.get("y_norm", 0.78)) * rh
        # For CU / ECU, push anchor lower so face/upper torso fills the frame cleanly
        if shot["shot_scale"] in ("CU", "ECU"):
            wy = rh * (1.28 if shot["shot_scale"] == "CU" else 1.56)
        sx, sy = cam.project(wx, wy, depth=1.0)
        mouth_vals = lip_sync.get(cid, [])
        mouth_open = float(mouth_vals[global_frame_idx]) if global_frame_idx < len(mouth_vals) else 0.0
        rig.draw(
            img=img,
            anchor_xy=(sx, sy),
            scale_px=rh * scale_ratio * cam.zoom,
            palette=palette,
            time_sec=time_sec,
            progress=t,
            facing=actor.get("facing", "three_quarter_right"),
            emotion=actor.get("emotion", "calm"),
            pose_start=actor.get("pose_start", "standing"),
            pose_end=actor.get("pose_end", "standing"),
            mouth_open=mouth_open,
        )

    # Weather particles + foreground cinema framing
    p_col = palette.rim_light if env["weather"] != "falling_leaves" else palette.accent_glow
    particles.draw(img, time_sec, p_col, alpha=165)
    ScenePainter.draw_foreground_frame(img, env.get("foreground_frame", "none"), palette, cam, time_sec, seed=88 + hash(shot["id"]) % 400)

    # Twist flash/bloom accent
    bloom_strength = 0.34 if shot.get("is_twist_moment") else 0.18
    img = ScenePainter.apply_filmic_bloom(img, strength=bloom_strength)

    # Optional Dutch tilt
    if abs(cam.tilt_deg) > 0.1:
        img = img.rotate(cam.tilt_deg, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=palette.shadow + (255,))

    if ssaa > 1:
        img = img.resize((width, height), Image.Resampling.LANCZOS)
    return img


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a complete 60fps HTML cinema film from film.json.")
    parser.add_argument("--film", required=True, help="Path to validated film.json")
    parser.add_argument("--outdir", default="build_cinema", help="Output working directory")
    parser.add_argument("--ssaa", type=int, default=2, choices=[1, 2], help="Supersampling factor (2=crisp anti-aliased, 1=fast)")
    parser.add_argument("--fps", type=int, default=0, help="Override FPS (default: use film.json meta.fps, usually 60)")
    parser.add_argument("--voice-backend", default="auto", choices=["auto", "edge-tts", "piper", "say", "espeak-ng", "formant"])
    parser.add_argument("--skip-html", action="store_true", help="Skip standalone HTML packaging")
    args = parser.parse_args()

    film_path = Path(args.film)
    film = json.loads(film_path.read_text(encoding="utf-8"))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    # 1. Validate storyboard first
    val_res = subprocess.run([sys.executable, str(SCRIPT_DIR / "validate_storyboard.py"), str(film_path)])
    if val_res.returncode != 0:
        print("Aborting render: fix film.json validation errors first.", file=sys.stderr)
        return val_res.returncode

    meta = film["meta"]
    fps = args.fps if args.fps > 0 else int(meta.get("fps", 60))
    width = int(meta.get("width", 1280))
    height = int(meta.get("height", 692))

    # 2. Synthesize character voices + 60fps lip-sync timing
    voices_wav = str(outdir / "voices.wav")
    timing_json = str(outdir / "dialogue_timing.json")
    timing = build_voice_track(film, voices_wav, timing_json, backend=args.voice_backend)
    lip_sync = timing.get("lip_sync", {})

    # 3. Synthesize vectorized score + Foley + sidechain ducked voice mix
    score_wav = str(outdir / "score_master.wav")
    build_score_from_film(film, score_wav, voices_wav=voices_wav, timing_json=timing_json)

    # 4. Render 60fps video frames
    rigs = {c["id"]: CharacterRig(c) for c in film["characters"]}
    shots = film["shots"]
    silent_mp4 = str(outdir / "video_silent.mp4")
    poster_jpg = str(outdir / "poster.jpg")
    poster_saved = False

    global_f = 0
    total_shots = len(shots)
    poster_shot_idx = min(total_shots - 1, max(1, total_shots // 3))

    with FilmAssembler(silent_mp4, width=width, height=height, fps=fps, crf=20) as asm:
        for s_idx, shot in enumerate(shots):
            n_frames = max(1, int(round(float(shot["duration_sec"]) * fps)))
            particles = ParticleSystem(width * args.ssaa, height * args.ssaa, count=55, mode=shot["environment"]["weather"], seed=42 + s_idx * 13)
            fade_in_f = int(0.8 * fps) if shot["transition_in"] != "hard_cut" else 0
            fade_out_f = int(1.0 * fps) if shot["transition_out"] != "hard_cut" else 0

            for sf in range(n_frames):
                frame = render_shot_frame(shot, rigs, particles, global_f, sf, n_frames, fps, width, height, args.ssaa, lip_sync)

                # Save bright iconic mid-film poster frame
                if not poster_saved and s_idx == poster_shot_idx and sf == n_frames // 2:
                    frame.convert("RGB").save(poster_jpg, quality=88)
                    poster_saved = True

                fade_col, fade_amt = None, 0.0
                if fade_in_f > 0 and sf < fade_in_f:
                    fade_amt = 1.0 - (sf / fade_in_f)
                    fade_col = (242, 200, 121) if shot["transition_in"] == "dip_to_gold" else ((255, 255, 255) if shot["transition_in"] == "dip_to_white" else (0, 0, 0))
                elif fade_out_f > 0 and sf >= n_frames - fade_out_f:
                    fade_amt = (sf - (n_frames - fade_out_f)) / max(1, fade_out_f)
                    fade_col = (242, 200, 121) if shot["transition_out"] == "dip_to_gold" else ((255, 255, 255) if shot["transition_out"] == "dip_to_white" else (0, 0, 0))

                asm.write_frame(frame, fade_color=fade_col, fade_amount=fade_amt)
                global_f += 1

    # 5. Mux final master.mp4
    master_mp4 = str(outdir / "master.mp4")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-i", silent_mp4, "-i", score_wav,
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart", "-shortest", master_mp4,
    ])
    print(f"Mastered 60fps MP4: {master_mp4}")

    # 6. Run automated QA gate
    qa_script = SCRIPT_DIR / "qa_audit.py"
    if qa_script.is_file():
        subprocess.run([sys.executable, str(qa_script), master_mp4, "--outdir", str(outdir)])

    # 7. Package standalone HTML cinema file
    if not args.skip_html:
        slug = "".join(c if c.isalnum() else "_" for c in meta["title"].lower()).strip("_") or "cinema_film"
        out_html = str(outdir / f"{slug}.html")
        subprocess.check_call([
            sys.executable, str(SCRIPT_DIR / "package_html_cinema.py"),
            "--video", master_mp4,
            "--poster", poster_jpg if os.path.isfile(poster_jpg) else "",
            "--title", meta["title"],
            "--description", meta["logline"],
            "--output", out_html,
        ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
