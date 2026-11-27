#!/usr/bin/env python3
"""
reel_editor.py - Pro 60fps Reel & Short-Form Video Editor (/edit mode).

Executes a director-plotted edit_plan.json on any user-uploaded video:
  - Curated designer typography presets (Editorial Minimal, Bold Kinetic Reel,
    Cinema Serif, High-Contrast Creator, Warm Film)
  - Dynamic word-highlighted ASS captions respecting Instagram/TikTok/Shorts UI safe zones
  - 0-3s viral hook title banner + optional synthesized whoosh/impact SFX
  - Optional jump-cut dead-air silence trimming
  - Smooth 60fps emphasis zoom punches + tasteful filmic color grading
  - Social-ready -14 LUFS vocal loudness normalization & presence EQ
  - Zero AI image generation — 100% deterministic FFmpeg + Python execution.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from sound_engine import CinemaScore  # noqa: E402

# ASS colors use &HAABBGGRR format (BGR order!)
TASTE_PRESETS: Dict[str, dict] = {
    "editorial_minimal": {
        "font": "DejaVu Sans",
        "cap_size": 52,
        "hook_size": 74,
        "primary": "&H00F8FAFC",
        "accent": "&H0079C8F2",     # warm champagne gold
        "outline": "&H00121418",
        "back": "&H880A0C10",
        "border": 3,
        "shadow": 2,
        "bold": 1,
    },
    "bold_kinetic_reel": {
        "font": "DejaVu Sans",
        "cap_size": 62,
        "hook_size": 84,
        "primary": "&H00FFFFFF",
        "accent": "&H0038D9FF",     # punchy amber-gold
        "outline": "&H000D0D10",
        "back": "&H99000000",
        "border": 5,
        "shadow": 3,
        "bold": 1,
    },
    "cinema_serif": {
        "font": "DejaVu Serif",
        "cap_size": 50,
        "hook_size": 76,
        "primary": "&H00D8EAF3",    # warm parchment cream
        "accent": "&H0079C8F2",     # golden hour
        "outline": "&H00100E0C",
        "back": "&H7707060A",
        "border": 3,
        "shadow": 2,
        "bold": 0,
    },
    "high_contrast_creator": {
        "font": "DejaVu Sans",
        "cap_size": 60,
        "hook_size": 82,
        "primary": "&H00FFFFFF",
        "accent": "&H006EF3A8",     # crisp mint-emerald pop
        "outline": "&H00000000",
        "back": "&HA0000000",
        "border": 5,
        "shadow": 2,
        "bold": 1,
    },
    "warm_film": {
        "font": "DejaVu Serif",
        "cap_size": 54,
        "hook_size": 78,
        "primary": "&H00E6F0F8",
        "accent": "&H005CB4F0",
        "outline": "&H00161412",
        "back": "&H80100E0C",
        "border": 3,
        "shadow": 3,
        "bold": 1,
    },
}

COLOR_GRADES = {
    "warm_cinema": "eq=contrast=1.08:brightness=0.01:saturation=1.12,colorbalance=rs=0.04:gs=0.01:bs=-0.04,unsharp=5:5:0.45:5:5:0.0",
    "crisp_editorial": "eq=contrast=1.07:brightness=0.01:saturation=1.06,unsharp=5:5:0.55:5:5:0.0",
    "moody_teal": "eq=contrast=1.12:brightness=-0.02:saturation=0.94,colorbalance=rs=-0.04:gs=0.01:bs=0.05,unsharp=5:5:0.45:5:5:0.0",
    "clean_natural": "eq=contrast=1.03:saturation=1.03,unsharp=3:3:0.30:3:3:0.0",
}


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def build_ass_subtitles(plan: dict, play_w: int, play_h: int, out_ass: str) -> None:
    """Generate designer kinetic ASS captions + 0-3s hook title card with Reels safe zones."""
    preset = TASTE_PRESETS.get(plan.get("taste_preset", "bold_kinetic_reel"), TASTE_PRESETS["bold_kinetic_reel"])
    is_vertical = play_h > play_w

    # Safe margins: keep captions above bottom 20% UI bar & clear of right 15% Reels buttons
    margin_v_cap = int(play_h * (0.22 if is_vertical else 0.11))
    margin_lr = int(play_w * (0.10 if is_vertical else 0.08))
    hook_y = int(play_h * (0.24 if is_vertical else 0.22))
    scale_f = play_w / 1080.0 if is_vertical else play_w / 1920.0
    cap_sz = max(28, int(preset["cap_size"] * scale_f))
    hook_sz = max(36, int(preset["hook_size"] * scale_f))
    sub_sz = max(22, int(hook_sz * 0.48))

    header = f"""[Script Info]
Title: Reel Editor Typography
ScriptType: v4.00+
PlayResX: {play_w}
PlayResY: {play_h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{preset['font']},{cap_sz},{preset['primary']},{preset['accent']},{preset['outline']},{preset['back']},{preset['bold']},0,0,0,100,100,0.5,0,1,{preset['border']},{preset['shadow']},2,{margin_lr},{margin_lr},{margin_v_cap},1
Style: Hook,{preset['font']},{hook_sz},{preset['primary']},{preset['accent']},{preset['outline']},{preset['back']},1,0,0,0,100,100,1.2,0,1,{preset['border'] + 1},{preset['shadow'] + 1},5,{margin_lr},{margin_lr},60,1
Style: HookSub,{preset['font']},{sub_sz},{preset['accent']},{preset['primary']},{preset['outline']},{preset['back']},0,0,0,0,100,100,1.0,0,1,{preset['border']},{preset['shadow']},5,{margin_lr},{margin_lr},60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    # 1. Opening 0-3s Viral Hook Banner with crisp scale-pop animation
    hook = plan.get("hook", {})
    if hook.get("headline"):
        h_dur = float(hook.get("duration_sec", 2.8))
        hl = _escape_ass(hook["headline"].upper() if plan.get("taste_preset") == "bold_kinetic_reel" else hook["headline"])
        anim = f"{{\\an5\\pos({play_w // 2},{hook_y})\\fad(180,350)\\fscx88\\fscy88\\t(0,220,\\fscx100\\fscy100)}}"
        lines.append(f"Dialogue: 2,{_fmt_ass_time(0.05)},{_fmt_ass_time(h_dur)},Hook,,0,0,0,,{anim}{hl}\n")
        if hook.get("subline"):
            sl = _escape_ass(hook["subline"])
            sub_anim = f"{{\\an5\\pos({play_w // 2},{hook_y + int(hook_sz * 1.15)})\\fad(260,350)}}"
            lines.append(f"Dialogue: 2,{_fmt_ass_time(0.18)},{_fmt_ass_time(h_dur)},HookSub,,0,0,0,,{sub_anim}{sl}\n")

    # 2. Kinetic Word-Highlighted Captions (emphasis words pop in accent color + 108% scale)
    for cap in plan.get("captions", []):
        st = float(cap["start_sec"])
        en = float(cap["end_sec"])
        if en <= st:
            continue
        emph = {w.lower().strip(".,!?;:\"'") for w in cap.get("emphasis_words", [])}
        words = cap["text"].split()
        formatted_words = []
        for w in words:
            clean = w.lower().strip(".,!?;:\"'")
            ew = _escape_ass(w)
            if clean in emph:
                formatted_words.append(f"{{\\c{preset['accent']}\\fscx108\\fscy108}}{ew}{{\\c{preset['primary']}\\fscx100\\fscy100}}")
            else:
                formatted_words.append(ew)
        body = " ".join(formatted_words)
        lines.append(f"Dialogue: 1,{_fmt_ass_time(st)},{_fmt_ass_time(en)},Caption,,0,0,0,,{{\\fad(90,90)}}{body}\n")

    Path(out_ass).write_text("".join(lines), encoding="utf-8")


def _probe_dims_and_dur(path: str) -> Tuple[int, int, float, bool]:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", path],
        text=True,
    )
    data = json.loads(out)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    return int(v.get("width", 1080)), int(v.get("height", 1920)), float(data.get("format", {}).get("duration", 10.0)), bool(a)


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute /edit pro reel editing from edit_plan.json.")
    parser.add_argument("--plan", required=True, help="Path to edit_plan.json")
    parser.add_argument("--output", default="edited_reel_60fps.mp4", help="Final 60fps polished reel MP4")
    args = parser.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    src = plan["source_video"]
    if not os.path.isfile(src):
        print(f"ERROR: source video not found: {src}", file=sys.stderr)
        return 1

    src_w, src_h, dur, has_audio = _probe_dims_and_dur(src)
    out_cfg = plan.get("output", {})
    aspect = out_cfg.get("aspect", "9:16_reel")
    fps = int(out_cfg.get("fps", 60))

    if aspect == "9:16_reel":
        tw, th = 1080, 1920
    elif aspect == "16:9_cinema":
        tw, th = 1920, 1080
    elif aspect == "1:1_square":
        tw, th = 1080, 1080
    else:
        tw, th = (src_w // 2) * 2, (src_h // 2) * 2

    with tempfile.TemporaryDirectory() as td:
        ass_path = os.path.join(td, "captions.ass")
        build_ass_subtitles(plan, tw, th, ass_path)

        # Build video filter chain: smart center-crop scale -> smooth 60fps zoom punches -> color grade -> ASS typography
        vf_parts: List[str] = [
            f"scale={tw}:{th}:force_original_aspect_ratio=increase",
            f"crop={tw}:{th}",
            f"fps={fps}",
        ]

        # Optional smooth micro zoom-punches on key emphasis beats
        punches = plan.get("zoom_punches", [])
        if punches:
            # Build clean FFmpeg zoompan expression using frame time (on/fps)
            z_expr = "1.0"
            for zp in punches[:8]:
                s, e, zf = float(zp["start_sec"]), float(zp["end_sec"]), float(zp["zoom_factor"])
                delta = round(zf - 1.0, 4)
                z_expr = f"if(between(on/{fps},{s:.2f},{e:.2f}),1.0+{delta}*sin(PI*(on/{fps}-{s:.2f})/{max(0.05, e - s):.2f}),{z_expr})"
            vf_parts.append(f"zoompan=z='{z_expr}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={tw}x{th}:fps={fps}")

        grade_key = out_cfg.get("color_grade", "crisp_editorial")
        if grade_key in COLOR_GRADES:
            vf_parts.append(COLOR_GRADES[grade_key])

        # Escape path for FFmpeg ass filter
        esc_ass = ass_path.replace("\\", "/").replace(":", "\\:")
        vf_parts.append(f"ass='{esc_ass}'")
        vf_chain = ",".join(vf_parts)

        # Optional Hook SFX audio mix
        hook_sfx = plan.get("hook", {}).get("sound_fx", "whoosh")
        sfx_wav = os.path.join(td, "hook_sfx.wav")
        use_sfx = hook_sfx in ("whoosh", "impact_boom")
        if use_sfx:
            sc = CinemaScore(max(dur, 3.0))
            sc.add_foley(hook_sfx, 0.05, 1.1, gain=0.22)
            sc.export_wav(sfx_wav, target_peak_db=-6.0)

        # Build FFmpeg command
        polish = plan.get("audio_polish", {})
        target_lufs = float(polish.get("normalize_lufs", -14.0))
        vocal_af = []
        if polish.get("vocal_presence_eq", True):
            vocal_af.extend(["highpass=f=85", "equalizer=f=3000:width_type=q:width=1.4:g=2.2"])
        vocal_af.append(f"loudnorm=I={target_lufs}:TP=-1.2:LRA=9")

        cmd = ["ffmpeg", "-y", "-v", "error", "-i", src]
        if use_sfx:
            cmd.extend(["-i", sfx_wav])

        if has_audio and use_sfx:
            af_complex = f"[0:a]{','.join(vocal_af)}[va];[1:a]volume=0.55[sfx];[va][sfx]amix=inputs=2:duration=first:dropout_transition=1[aout]"
            cmd.extend(["-filter_complex", f"[0:v]{vf_chain}[vout];{af_complex}", "-map", "[vout]", "-map", "[aout]"])
        elif has_audio:
            cmd.extend(["-vf", vf_chain, "-af", ",".join(vocal_af)])
        elif use_sfx:
            cmd.extend(["-vf", vf_chain, "-map", "0:v", "-map", "1:a", "-shortest"])
        else:
            cmd.extend(["-vf", vf_chain, "-an"])

        cmd.extend([
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
            "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium", "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", args.output,
        ])
        subprocess.check_call(cmd)

    print(f"Polished 60fps reel exported: {args.output} ({tw}x{th} @ {fps}fps, preset={plan.get('taste_preset')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
