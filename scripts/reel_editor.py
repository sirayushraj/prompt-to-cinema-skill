#!/usr/bin/env python3
"""
reel_editor.py - Pro 60fps Reel & YouTube Video Editor (/edit mode, v11.0).

Fuses Prompt-to-Cinema's deterministic 60fps FFmpeg/ASS typography engine with
Mohcen56/ytb-edit-kit's creator workflow:
  - Creator Brand Design System (brand/design.json): auto-loads exact hex colors,
    fonts, and max_hold_sec so creators never set up their style twice
  - Tight jump-cut silence trimming with automatic timestamp remapping across
    captions, zoom punches, B-roll overlays, and callout cards
  - max_hold_sec retention pacing enforcer (auto-injects subtle 1.06x zoom beats
    on stagnant uncut stretches)
  - Real creator asset overlays (broll_overlays: screenshots, screen recordings,
    B-roll clips, logos in pip_card / split_top / full_bleed modes)
  - Rhythm-breaking callout_cards (chapter badges, before/after, stat banners)
  - Multi-event SFX track (custom files in sfx/ or procedural Foley fallback)
  - Curated ASS typography in 9:16 Reels/TikTok/Shorts safe zones + -14 LUFS vocal polish
  - Zero AI image generation — 100% deterministic FFmpeg + Python execution.
"""

import argparse
from motion_engine import readability_hold_sec
from gif_exporter import export_mp4_to_gif
from sound_engine import resolve_studio_sfx
from color_grade import grade_frame, ffmpeg_lut_filter
from smart_frame import smart_crop_to_aspect
from editor_fx import apply_directional_blur, luma_matte_blend
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from analyze_video import compute_keep_segments, detect_silences  # noqa: E402
from brand_kit import check_sfx_inventory, hex_to_ass_bgr, load_brand_design  # noqa: E402
from sound_engine import CinemaScore  # noqa: E402

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}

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


def resolve_typography_preset(plan: dict, brand_cfg: Optional[dict]) -> dict:
    """Resolve ASS typography preset from brand/design.json (if present) or curated taste_preset."""
    base_name = plan.get("taste_preset", "bold_kinetic_reel")
    base = dict(TASTE_PRESETS.get(base_name, TASTE_PRESETS["bold_kinetic_reel"]))
    if brand_cfg:
        colors = brand_cfg.get("colors", {})
        fonts = brand_cfg.get("fonts", {})
        if colors.get("text"):
            base["primary"] = hex_to_ass_bgr(colors["text"], alpha=0)
        if colors.get("accent"):
            base["accent"] = hex_to_ass_bgr(colors["accent"], alpha=0)
        if colors.get("outline"):
            base["outline"] = hex_to_ass_bgr(colors["outline"], alpha=0)
        if colors.get("card_bg"):
            base["back"] = hex_to_ass_bgr(colors["card_bg"], alpha=145)
        if fonts.get("title"):
            base["font"] = str(fonts["title"])
    return base


def remap_timestamp(t_orig: float, keep_segments: List[Tuple[float, float]]) -> float:
    """Map an original timeline timestamp onto the tightly-cut concatenated timeline."""
    acc = 0.0
    for s, e in keep_segments:
        if t_orig <= s:
            return round(acc, 3)
        if t_orig <= e:
            return round(acc + (t_orig - s), 3)
        acc += (e - s)
    return round(acc, 3)


def remap_intervals(items: List[dict], keep_segments: List[Tuple[float, float]], min_dur: float = 0.15) -> List[dict]:
    """Remap start_sec/end_sec fields of captions, punches, B-roll, or callout cards after silence trimming."""
    out = []
    for item in items:
        ns = remap_timestamp(float(item["start_sec"]), keep_segments)
        ne = remap_timestamp(float(item["end_sec"]), keep_segments)
        if ne - ns >= min_dur:
            cp = dict(item)
            cp["start_sec"] = ns
            cp["end_sec"] = ne
            out.append(cp)
    return out


def trim_video_silences(
    src: str,
    keep_segments: List[Tuple[float, float]],
    has_audio: bool,
    out_path: str,
) -> None:
    """Concatenate kept speech segments cleanly via FFmpeg filter_complex."""
    n = len(keep_segments)
    parts: List[str] = []
    concat_inputs: List[str] = []
    for idx, (s, e) in enumerate(keep_segments):
        parts.append(f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS[v{idx}]")
        if has_audio:
            parts.append(f"[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS[a{idx}]")
            concat_inputs.append(f"[v{idx}][a{idx}]")
        else:
            concat_inputs.append(f"[v{idx}]")

    if has_audio:
        parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[vout][aout]")
        cmd = [
            "ffmpeg", "-y", "-v", "error", "-i", src,
            "-filter_complex", ";".join(parts),
            "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", out_path,
        ]
    else:
        parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=0[vout]")
        cmd = [
            "ffmpeg", "-y", "-v", "error", "-i", src,
            "-filter_complex", ";".join(parts),
            "-map", "[vout]",
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-an", out_path,
        ]
    subprocess.check_call(cmd)


def enforce_max_hold_pacing(
    duration_sec: float,
    hook_dur: float,
    punches: List[dict],
    brolls: List[dict],
    callouts: List[dict],
    max_hold_sec: float = 4.0,
) -> List[dict]:
    """Ensure no visual stretch exceeds max_hold_sec by injecting subtle 1.06x micro zoom beats."""
    anchors = sorted(set(
        [0.0, min(duration_sec, hook_dur), duration_sec]
        + [float(x["start_sec"]) for x in punches + brolls + callouts]
        + [float(x["end_sec"]) for x in punches + brolls + callouts]
    ))
    merged = list(punches)
    for a, b in zip(anchors[:-1], anchors[1:]):
        span = b - a
        if span > max_hold_sec:
            steps = int(span // max_hold_sec)
            for k in range(1, steps + 1):
                if len(merged) >= 12:
                    break
                center = a + (span * k) / (steps + 1)
                ps = round(max(0.2, center - 0.55), 2)
                pe = round(min(duration_sec - 0.1, center + 0.55), 2)
                if pe - ps >= 0.4:
                    merged.append({"start_sec": ps, "end_sec": pe, "zoom_factor": 1.06})
    merged.sort(key=lambda x: float(x["start_sec"]))
    return merged[:12]


def build_ass_subtitles(
    plan: dict,
    preset: dict,
    play_w: int,
    play_h: int,
    captions: List[dict],
    callouts: List[dict],
    out_ass: str,
) -> None:
    """Generate designer kinetic ASS captions, 0-3s hook title card, and rhythm-breaking callout cards."""
    is_vertical = play_h > play_w

    # Safe margins: keep captions above bottom 20% UI bar & clear of right 15% Reels buttons
    margin_v_cap = int(play_h * (0.22 if is_vertical else 0.11))
    margin_lr = int(play_w * (0.10 if is_vertical else 0.08))
    hook_y = int(play_h * (0.24 if is_vertical else 0.22))
    callout_y = int(play_h * (0.14 if is_vertical else 0.13))
    scale_f = play_w / 1080.0 if is_vertical else play_w / 1920.0
    cap_sz = max(28, int(preset["cap_size"] * scale_f * (0.86 if is_vertical else 1.0)))
    hook_sz = max(34, int(preset["hook_size"] * scale_f * (0.82 if is_vertical else 1.0)))
    sub_sz = max(22, int(hook_sz * 0.48))
    co_sz = max(26, int(cap_sz * 0.84))
    co_kick_sz = max(18, int(co_sz * 0.58))

    header = f"""[Script Info]
Title: Reel Editor Typography v11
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
Style: CalloutTitle,{preset['font']},{co_sz},{preset['primary']},{preset['accent']},{preset['outline']},{preset['back']},1,0,0,0,100,100,0.8,0,3,{preset['border'] + 4},0,5,{margin_lr},{margin_lr},40,1
Style: CalloutKicker,{preset['font']},{co_kick_sz},{preset['accent']},{preset['primary']},{preset['outline']},{preset['back']},1,0,0,0,100,100,1.6,0,1,{preset['border']},1,5,{margin_lr},{margin_lr},40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    # 1. Opening 0-3s Viral Hook Banner with crisp scale-pop animation
    hook = plan.get("hook", {})
    if hook.get("headline"):
        h_dur = float(hook.get("duration_sec", 2.8))
        raw_hl = hook["headline"].upper() if plan.get("taste_preset") == "bold_kinetic_reel" else hook["headline"]
        hl = _escape_ass(textwrap.fill(raw_hl, width=18 if is_vertical else 34))
        anim = f"{{\\an5\\pos({play_w // 2},{hook_y})\\fad(180,350)\\fscx88\\fscy88\\t(0,220,\\fscx100\\fscy100)}}"
        lines.append(f"Dialogue: 2,{_fmt_ass_time(0.05)},{_fmt_ass_time(h_dur)},Hook,,0,0,0,,{anim}{hl}\n")
        if hook.get("subline"):
            sl = _escape_ass(hook["subline"])
            sub_anim = f"{{\\an5\\pos({play_w // 2},{hook_y + int(hook_sz * 1.15)})\\fad(260,350)}}"
            lines.append(f"Dialogue: 2,{_fmt_ass_time(0.18)},{_fmt_ass_time(h_dur)},HookSub,,0,0,0,,{sub_anim}{sl}\n")

    # 2. Rhythm-Breaking Callout Cards (Chapter / Before-After / Stat badges)
    for co in callouts:
        st, en = float(co["start_sec"]), float(co["end_sec"])
        if en <= st:
            continue
        title = _escape_ass(textwrap.fill(co["title"], width=22 if is_vertical else 38))
        c_anim = f"{{\\an5\\pos({play_w // 2},{callout_y + int(co_kick_sz * 1.5)})\\fad(140,220)\\fscx92\\fscy92\\t(0,180,\\fscx100\\fscy100)}}"
        lines.append(f"Dialogue: 3,{_fmt_ass_time(st)},{_fmt_ass_time(en)},CalloutTitle,,0,0,0,,{c_anim} {title} \n")
        if co.get("kicker"):
            kick = _escape_ass(co["kicker"].upper())
            k_anim = f"{{\\an5\\pos({play_w // 2},{callout_y})\\fad(120,220)}}"
            lines.append(f"Dialogue: 3,{_fmt_ass_time(st)},{_fmt_ass_time(en)},CalloutKicker,,0,0,0,,{k_anim}{kick}\n")

    # 3. Kinetic Word-Highlighted Captions (emphasis words pop in accent color + 108% scale)
    for cap in captions:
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
        max_w = 24 if is_vertical else 44
        wrapped_lines, cur_line, cur_len = [], [], 0
        for raw_w, fmt_w in zip(words, formatted_words):
            if cur_line and cur_len + 1 + len(raw_w) > max_w:
                wrapped_lines.append(" ".join(cur_line))
                cur_line, cur_len = [fmt_w], len(raw_w)
            else:
                cur_line.append(fmt_w)
                cur_len += len(raw_w) + (1 if cur_line else 0)
        if cur_line:
            wrapped_lines.append(" ".join(cur_line))
        body = "\\N".join(wrapped_lines)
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


def build_sfx_track(
    dur: float,
    sfx_events: List[Tuple[str, float]],
    sfx_dir: str,
    out_wav: str,
) -> bool:
    """Synthesize procedural Foley or mix custom sfx/ files for every hook, B-roll, and callout cue."""
    valid_events = [(kind, t) for kind, t in sfx_events if kind and kind != "none" and 0.0 <= t < dur]
    if not valid_events:
        return False

    inv = check_sfx_inventory(sfx_dir, [k for k, _ in valid_events])
    custom_map: Dict[str, str] = inv["custom_files"]

    # Always render synthesized bed for any cues not backed by custom sfx/ files
    sc = CinemaScore(max(dur, 3.0))
    synth_count = 0
    for kind, t in valid_events:
        if kind in custom_map:
            continue
        if kind in ("whoosh", "impact_boom"):
            sc.add_foley(kind, t, 1.0, gain=0.22)
            synth_count += 1
        elif kind in ("pop", "chime"):
            sc.add_ui_pop(t, kind=kind, gain=0.26)
            synth_count += 1

    custom_events = [(custom_map[k], t) for k, t in valid_events if k in custom_map]
    if not custom_events:
        if synth_count == 0:
            return False
        sc.export_wav(out_wav, target_peak_db=-6.0)
        return True

    # Mix synthesized track + custom sfx/ audio files at exact millisecond offsets
    with tempfile.TemporaryDirectory() as td:
        base_wav = os.path.join(td, "synth_base.wav")
        sc.export_wav(base_wav, target_peak_db=-6.0)
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", base_wav]
        fparts = ["[0:a]volume=1.0[s0]"]
        labels = ["[s0]"]
        for i, (fpath, t) in enumerate(custom_events, start=1):
            cmd.extend(["-i", fpath])
            ms = int(round(t * 1000.0))
            fparts.append(f"[{i}:a]adelay={ms}|{ms},volume=0.85[s{i}]")
            labels.append(f"[s{i}]")
        fparts.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:dropout_transition=0[aout]")
        cmd.extend(["-filter_complex", ";".join(fparts), "-map", "[aout]", "-ar", "44100", "-ac", "2", out_wav])
        subprocess.check_call(cmd)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute /edit pro reel & YouTube editing from edit_plan.json (v11.0).")
    parser.add_argument("--plan", required=True, help="Path to edit_plan.json")
    parser.add_argument("--export-gif", action="store_true", help="Export palette-quantized looping preview.gif alongside output MP4")
    parser.add_argument("--output", default="edited_reel_60fps.mp4", help="Final 60fps polished reel MP4")
    parser.add_argument("--brand", default=None, help="Optional explicit path to brand/design.json")
    args = parser.parse_args()

    plan_path = Path(args.plan).resolve()
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    src = plan["source_video"]
    if not os.path.isfile(src):
        print(f"ERROR: source video not found: {src}", file=sys.stderr)
        return 1

    brand_cfg = load_brand_design(str(plan_path.parent), explicit_path=args.brand or plan.get("brand_design_path"))
    preset = resolve_typography_preset(plan, brand_cfg)

    src_w, src_h, orig_dur, has_audio = _probe_dims_and_dur(src)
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

    captions = list(plan.get("captions", []))
    punches = list(plan.get("zoom_punches", []))
    brolls = [b for b in plan.get("broll_overlays", []) if os.path.isfile(b.get("asset_path", ""))]
    callouts = list(plan.get("callout_cards", []))
    for _co in callouts:
        _lbl = str(_co.get("title", "")) + " " + str(_co.get("subtitle", _co.get("body", "")))
        _min_h = readability_hold_sec(_lbl)
        if "start_sec" in _co and "end_sec" in _co and float(_co["end_sec"]) - float(_co["start_sec"]) < _min_h:
            _co["end_sec"] = round(float(_co["start_sec"]) + _min_h, 2)

    with tempfile.TemporaryDirectory() as td:
        active_src = src
        active_dur = orig_dur
        trimmed_saved = 0.0

        # 1. Tight Jump-Cut Silence Trimming + Automatic Timestamp Remapping
        trim_cfg = plan.get("trim_silences", {})
        if trim_cfg.get("enabled", False) and has_audio:
            noise_db = float(trim_cfg.get("noise_db", -32.0))
            min_sil = float(trim_cfg.get("min_silence_sec", 0.55))
            pad_sec = float(trim_cfg.get("keep_pad_sec", 0.12))
            silences = detect_silences(src, noise_db=noise_db, min_dur=min_sil)
            keep_segs = compute_keep_segments(orig_dur, silences, keep_pad_sec=pad_sec)
            est_dur = sum(e - s for s, e in keep_segs)
            if len(keep_segs) >= 1 and (orig_dur - est_dur) >= 0.35 and est_dur >= 1.5:
                trimmed_mp4 = os.path.join(td, "trimmed_tight.mp4")
                trim_video_silences(src, keep_segs, has_audio, trimmed_mp4)
                _, _, active_dur, has_audio = _probe_dims_and_dur(trimmed_mp4)
                trimmed_saved = round(orig_dur - active_dur, 2)
                active_src = trimmed_mp4
                captions = remap_intervals(captions, keep_segs, min_dur=0.15)
                punches = remap_intervals(punches, keep_segs, min_dur=0.20)
                brolls = remap_intervals(brolls, keep_segs, min_dur=0.25)
                callouts = remap_intervals(callouts, keep_segs, min_dur=0.25)
                print(f"Tight silence jump-cut: {len(keep_segs)} speech segments kept ({trimmed_saved:.2f}s dead air removed)")

        # 2. Enforce max_hold_sec retention pacing (auto-fill gentle micro zoom beats on stagnant stretches)
        pacing_cfg = plan.get("pacing", {})
        default_hold = float(brand_cfg.get("pacing", {}).get("max_hold_sec", 4.0)) if brand_cfg else 4.0
        max_hold_sec = float(pacing_cfg.get("max_hold_sec", default_hold))
        if pacing_cfg.get("auto_fill_zoom_punches", True):
            hook_dur = float(plan.get("hook", {}).get("duration_sec", 2.8))
            punches = enforce_max_hold_pacing(active_dur, hook_dur, punches, brolls, callouts, max_hold_sec=max_hold_sec)

        # 3. Build ASS typography (Hook + Callout Cards + Word-Highlighted Safe-Zone Captions)
        ass_path = os.path.join(td, "captions.ass")
        build_ass_subtitles(plan, preset, tw, th, captions, callouts, ass_path)

        # 4. Build Multi-Event SFX Track (Hook + B-roll entries + Callout cards)
        sfx_events: List[Tuple[str, float]] = []
        hook_sfx = plan.get("hook", {}).get("sound_fx", "whoosh")
        if hook_sfx and hook_sfx != "none":
            sfx_events.append((hook_sfx, 0.05))
        for br in brolls:
            sfx_events.append((br.get("sound_fx", "pop"), float(br["start_sec"])))
        for co in callouts:
            sfx_events.append((co.get("sound_fx", "chime"), float(co["start_sec"])))

        sfx_dir = plan.get("sfx_dir", brand_cfg.get("sfx", {}).get("dir", "sfx") if brand_cfg else "sfx")
        sfx_wav = os.path.join(td, "sfx_mix.wav")
        use_sfx = build_sfx_track(active_dur, sfx_events, sfx_dir, sfx_wav)

        # 5. Build Video Filter Graph: scale/crop -> zoom punches -> color grade -> B-roll overlays -> ASS typography
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", active_src]
        next_in = 1
        sfx_idx = None
        if use_sfx:
            cmd.extend(["-i", sfx_wav])
            sfx_idx = next_in
            next_in += 1

        broll_inputs: List[Tuple[int, dict]] = []
        for br in brolls[:8]:
            ap = br["asset_path"]
            if Path(ap).suffix.lower() in IMAGE_EXTS:
                cmd.extend(["-loop", "1", "-t", f"{active_dur:.2f}", "-i", ap])
            else:
                cmd.extend(["-stream_loop", "-1", "-i", ap])
            broll_inputs.append((next_in, br))
            next_in += 1

        base_vf: List[str] = [
            f"scale={tw}:{th}:force_original_aspect_ratio=increase",
            f"crop={tw}:{th}",
            f"fps={fps}",
        ]
        if punches:
            z_expr = "1.0"
            for zp in punches[:12]:
                s, e, zf = float(zp["start_sec"]), float(zp["end_sec"]), float(zp["zoom_factor"])
                delta = round(zf - 1.0, 4)
                z_expr = f"if(between(on/{fps},{s:.2f},{e:.2f}),1.0+{delta}*sin(PI*(on/{fps}-{s:.2f})/{max(0.05, e - s):.2f}),{z_expr})"
            base_vf.append(f"zoompan=z='{z_expr}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={tw}x{th}:fps={fps}")

        grade_key = out_cfg.get("color_grade", "crisp_editorial")
        if grade_key in COLOR_GRADES:
            base_vf.append(COLOR_GRADES[grade_key])

        fc_parts: List[str] = [f"[0:v]{','.join(base_vf)}[vbase]"]
        cur_v = "vbase"

        for b_i, (in_idx, br) in enumerate(broll_inputs):
            mode = br.get("mode", "pip_card")
            st, en = float(br["start_sec"]), float(br["end_sec"])
            if mode == "full_bleed":
                bw, bh, bx, by = tw, th, "0", "0"
                b_filt = f"[{in_idx}:v]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},fps={fps}[br{b_i}]"
            elif mode == "split_top":
                bw, bh, bx, by = tw, int(th * 0.46), "0", "0"
                b_filt = f"[{in_idx}:v]scale={bw}:{bh}:force_original_aspect_ratio=increase,crop={bw}:{bh},fps={fps}[br{b_i}]"
            else:  # pip_card (centered in upper safe zone with subtle dark border)
                bw = int(tw * 0.78)
                bh = int(th * 0.36) if th > tw else int(th * 0.52)
                bx = "(W-w)/2"
                by = f"{int(th * 0.16)}"
                b_filt = (
                    f"[{in_idx}:v]scale={bw}:{bh}:force_original_aspect_ratio=decrease,"
                    f"pad=iw+12:ih+12:6:6:color=0x14171F,fps={fps}[br{b_i}]"
                )
            fc_parts.append(b_filt)
            nxt_v = f"vbr{b_i}"
            fc_parts.append(f"[{cur_v}][br{b_i}]overlay=x={bx}:y={by}:enable='between(t,{st:.2f},{en:.2f})':shortest=1[{nxt_v}]")
            cur_v = nxt_v

        esc_ass = ass_path.replace("\\", "/").replace(":", "\\:")
        fc_parts.append(f"[{cur_v}]ass='{esc_ass}'[vout]")

        # 6. Audio polish (-14 LUFS + vocal presence EQ + SFX mix)
        polish = plan.get("audio_polish", {})
        target_lufs = float(polish.get("normalize_lufs", -14.0))
        vocal_af = []
        if polish.get("vocal_presence_eq", True):
            vocal_af.extend(["highpass=f=85", "equalizer=f=3000:width_type=q:width=1.4:g=2.2"])
        vocal_af.append(f"loudnorm=I={target_lufs}:TP=-1.2:LRA=9")

        if has_audio and use_sfx and sfx_idx is not None:
            fc_parts.append(f"[0:a]{','.join(vocal_af)}[va]")
            fc_parts.append(f"[{sfx_idx}:a]volume=0.55[sfx]")
            fc_parts.append("[va][sfx]amix=inputs=2:duration=first:dropout_transition=1[aout]")
            cmd.extend(["-filter_complex", ";".join(fc_parts), "-map", "[vout]", "-map", "[aout]"])
        elif has_audio:
            fc_parts.append(f"[0:a]{','.join(vocal_af)}[aout]")
            cmd.extend(["-filter_complex", ";".join(fc_parts), "-map", "[vout]", "-map", "[aout]"])
        elif use_sfx and sfx_idx is not None:
            cmd.extend(["-filter_complex", ";".join(fc_parts), "-map", "[vout]", "-map", f"{sfx_idx}:a", "-shortest"])
        else:
            cmd.extend(["-filter_complex", ";".join(fc_parts), "-map", "[vout]", "-an"])

        cmd.extend([
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
            "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium", "-r", str(fps),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", args.output,
        ])
        subprocess.check_call(cmd)

    brand_note = f"brand={brand_cfg.get('brand_name')}" if brand_cfg else f"preset={plan.get('taste_preset')}"
    print(
        f"Polished 60fps edit exported: {args.output} ({tw}x{th} @ {fps}fps, {active_dur:.1f}s, "
        f"{brand_note}, punches={len(punches)}, brolls={len(brolls)}, callouts={len(callouts)}, dead_air_cut={trimmed_saved:.1f}s)"
    )
    if getattr(args, "export_gif", False):
        export_mp4_to_gif(str(args.output), str(Path(args.output).with_suffix(".gif")), width=420, fps=12, max_sec=6.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def get_mode_sfx(query: str):
    """v25.0 studio MP3 SFX resolver for reel_editor.py."""
    return resolve_studio_sfx(query)


def apply_pro_editor_finish(frame, grade: str = 'apple_studio', blur_dx: float = 0.0, crop_wh=None, blend_to=None, blend_p: float = 0.0, lut_name: str = ''):
    """v27.0 Pro Editor finishing pass for reel_editor.py."""
    if lut_name:
        return ffmpeg_lut_filter(lut_name)
    out = smart_crop_to_aspect(frame, crop_wh[0], crop_wh[1]) if crop_wh else frame
    if abs(blur_dx) >= 1.5:
        out = apply_directional_blur(out, blur_dx, 0.0)
    if blend_to is not None and 0.0 < blend_p < 1.0:
        out = luma_matte_blend(out, blend_to, blend_p)
    return grade_frame(out, grade)
