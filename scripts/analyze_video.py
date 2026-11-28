#!/usr/bin/env python3
"""
analyze_video.py - Deep Pre-Edit Video, Audio, Pacing & Brand Analyzer for /edit Mode (v11.0).

Inspects any user-uploaded video before editing:
  - Probes resolution, FPS, aspect ratio, duration, audio codecs, and mean/max loudness
  - Auto-discovers creator Brand Design System (brand/design.json, brand/about_me/, or existing brand files)
  - Detects dead-air silence intervals & computes kept speech segments for tight jump-cut trimming
  - Detects existing scene cuts & flags stagnant stretches exceeding max_hold_sec
  - Checks sfx/ folder inventory for custom sound effects
  - Generates a 3x3 visual contact sheet (analysis_contact_sheet.jpg)
  - Auto-detects local whisper if installed for speech transcription
  - Outputs video_analysis.json so ANY LLM (5B+) can plot edit_plan.json accurately.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from brand_kit import check_sfx_inventory, discover_brand_files, load_brand_design  # noqa: E402


def probe_video(path: str) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", path],
        text=True,
    )
    data = json.loads(out)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    dur = float(data.get("format", {}).get("duration", v.get("duration", 0.0)))
    fps_str = v.get("r_frame_rate", "30/1")
    num, den = fps_str.split("/") if "/" in fps_str else (fps_str, "1")
    fps = round(float(num) / max(1.0, float(den)), 2)
    return {
        "width": int(v.get("width", 0)),
        "height": int(v.get("height", 0)),
        "fps": fps,
        "duration_sec": round(dur, 3),
        "has_audio": bool(a),
        "audio_sample_rate": int(a.get("sample_rate", 0)) if a else 0,
        "aspect_ratio": round(int(v.get("width", 1)) / max(1, int(v.get("height", 1))), 3),
    }


def detect_silences(path: str, noise_db: float = -32.0, min_dur: float = 0.55) -> List[Tuple[float, float]]:
    res = subprocess.run(
        ["ffmpeg", "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", res.stderr)]
    return [(round(s, 3), round(e, 3)) for s, e in zip(starts, ends)]


def compute_keep_segments(
    duration_sec: float,
    silences: List[Tuple[float, float]],
    keep_pad_sec: float = 0.12,
) -> List[Tuple[float, float]]:
    """Invert silence intervals into tight speech keep-segments with natural breath padding."""
    if not silences or duration_sec <= 0.0:
        return [(0.0, round(duration_sec, 3))]
    raw: List[Tuple[float, float]] = []
    cursor = 0.0
    for s, e in sorted(silences):
        seg_end = min(duration_sec, s + keep_pad_sec)
        if seg_end - cursor >= 0.15:
            raw.append((round(cursor, 3), round(seg_end, 3)))
        cursor = max(cursor, e - keep_pad_sec)
    if duration_sec - cursor >= 0.15:
        raw.append((round(cursor, 3), round(duration_sec, 3)))
    if not raw:
        return [(0.0, round(duration_sec, 3))]
    # Merge overlapping segments
    merged: List[Tuple[float, float]] = [raw[0]]
    for s, e in raw[1:]:
        ps, pe = merged[-1]
        if s <= pe + 0.05:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def detect_loudness(path: str) -> dict:
    res = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean_m = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", res.stderr)
    max_m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", res.stderr)
    return {
        "mean_volume_db": float(mean_m.group(1)) if mean_m else None,
        "max_volume_db": float(max_m.group(1)) if max_m else None,
    }


def detect_scene_cuts(path: str, threshold: float = 0.30) -> List[float]:
    res = subprocess.run(
        ["ffmpeg", "-i", path, "-vf", f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    return [round(float(x), 3) for x in re.findall(r"pts_time:([0-9.]+)", res.stderr)][:60]


def find_max_hold_gaps(duration_sec: float, cuts: List[float], max_hold_sec: float = 4.0) -> List[dict]:
    """Identify visual stretches longer than max_hold_sec without a scene cut."""
    pts = [0.0] + sorted(c for c in cuts if 0.0 < c < duration_sec) + [duration_sec]
    gaps = []
    for a, b in zip(pts[:-1], pts[1:]):
        if (b - a) > max_hold_sec:
            gaps.append({"start_sec": round(a, 2), "end_sec": round(b, 2), "hold_sec": round(b - a, 2)})
    return gaps


def try_transcribe(path: str, outdir: Path) -> List[dict]:
    """Attempt local whisper CLI transcription if available on host."""
    whisper_bin = shutil.which("whisper")
    if not whisper_bin:
        return []
    try:
        subprocess.run(
            [whisper_bin, path, "--model", "base", "--output_format", "json", "--output_dir", str(outdir)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
        )
        jpath = outdir / f"{Path(path).stem}.json"
        if jpath.is_file():
            wdata = json.loads(jpath.read_text(encoding="utf-8"))
            return [
                {"start_sec": round(s["start"], 2), "end_sec": round(s["end"], 2), "text": s["text"].strip()}
                for s in wdata.get("segments", [])
            ]
    except Exception:
        pass
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze an uploaded video for /edit reel & YouTube editing.")
    parser.add_argument("video", help="Path to uploaded video file")
    parser.add_argument("--outdir", default="edit_analysis", help="Output directory")
    parser.add_argument("--project-root", default=".", help="Project root to scan for brand/design.json & sfx/")
    parser.add_argument("--max-hold", type=float, default=None, help="Max seconds before flagging a stagnant shot")
    args = parser.parse_args()

    vpath = Path(args.video)
    if not vpath.is_file():
        print(f"ERROR: video not found: {vpath}", file=sys.stderr)
        return 1

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    brand_scan = discover_brand_files(args.project_root)
    brand_cfg = load_brand_design(args.project_root)
    max_hold = float(
        args.max_hold
        if args.max_hold is not None
        else (brand_cfg.get("pacing", {}).get("max_hold_sec", 4.0) if brand_cfg else 4.0)
    )

    meta = probe_video(str(vpath))
    silences = detect_silences(str(vpath)) if meta["has_audio"] else []
    keep_segments = compute_keep_segments(meta["duration_sec"], silences)
    trimmed_dur = round(sum(e - s for s, e in keep_segments), 2)
    loudness = detect_loudness(str(vpath)) if meta["has_audio"] else {}
    cuts = detect_scene_cuts(str(vpath))
    hold_gaps = find_max_hold_gaps(meta["duration_sec"], cuts, max_hold_sec=max_hold)
    sfx_dir = brand_cfg.get("sfx", {}).get("dir", "sfx") if brand_cfg else "sfx"
    sfx_status = check_sfx_inventory(str(Path(args.project_root) / sfx_dir), ["whoosh", "pop", "chime", "impact_boom"])

    # Extract 3x3 visual contact sheet
    sheet = outdir / "analysis_contact_sheet.jpg"
    sample_fps = 9.0 / max(1.0, meta["duration_sec"])
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(vpath), "-vf", f"fps={sample_fps:.5f},scale=360:-1,tile=3x3", str(sheet)],
        check=False,
    )

    transcript = try_transcribe(str(vpath), outdir) if meta["has_audio"] else []
    saved_sec = round(max(0.0, meta["duration_sec"] - trimmed_dur), 2)

    actions = []
    if not brand_scan["has_design_json"]:
        actions.append("No brand/design.json found — run `python3 scripts/brand_kit.py --init` or proceed with a curated taste_preset")
    else:
        actions.append(f"Using creator brand design system: {brand_scan['design_json_path']}")
    actions.append(
        f"Tight jump-cut trim: cut {len(silences)} pauses ({saved_sec:.1f}s saved -> {trimmed_dur:.1f}s final)"
        if saved_sec > 0.35
        else "Audio pacing is already tight (no long dead-air gaps)"
    )
    if hold_gaps:
        actions.append(f"Break {len(hold_gaps)} stagnant stretches > {max_hold:.1f}s with B-roll overlays, callout_cards, or zoom_punches")
    actions.extend([
        "Add result-first 0-3s viral hook headline + SFX",
        "Render word-highlighted ASS captions inside 9:16 Reels safe zones + -14 LUFS vocal polish",
    ])

    report = {
        "source_video": str(vpath),
        "meta": meta,
        "brand_discovery": brand_scan,
        "sfx_inventory": sfx_status,
        "loudness": loudness,
        "silence_intervals": silences,
        "keep_segments": keep_segments,
        "estimated_trimmed_duration_sec": trimmed_dur,
        "total_dead_air_sec": round(sum(e - s for s, e in silences), 2),
        "scene_cuts_sec": cuts,
        "max_hold_sec": max_hold,
        "max_hold_gaps": hold_gaps,
        "contact_sheet": str(sheet),
        "auto_transcript": transcript,
        "recommended_actions": actions,
    }
    out_json = outdir / "video_analysis.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"Video analysis complete: {meta['width']}x{meta['height']} @ {meta['fps']}fps, {meta['duration_sec']}s | "
        f"{len(silences)} silences ({saved_sec:.1f}s trimmable) | {len(hold_gaps)} hold-gaps > {max_hold}s -> {out_json}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
