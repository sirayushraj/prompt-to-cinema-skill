#!/usr/bin/env python3
"""
analyze_video.py - Deep Pre-Edit Video & Audio Analyzer for /edit Reel Editor.

Inspects any user-uploaded video before editing:
  - Probes resolution, FPS, aspect ratio, duration, audio codecs, and mean/max loudness
  - Detects dead-air silence intervals (for tight retention jump-cuts)
  - Detects existing scene cut timestamps
  - Generates a 3x3 visual contact sheet (analysis_contact_sheet.jpg)
  - Auto-detects local whisper/faster-whisper if installed for speech transcription
  - Outputs a structured video_analysis.json so ANY LLM can plot edit_plan.json accurately.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple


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


def detect_silences(path: str, noise_db: float = -32.0, min_dur: float = 0.50) -> List[Tuple[float, float]]:
    res = subprocess.run(
        ["ffmpeg", "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", res.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", res.stderr)]
    return [(round(s, 3), round(e, 3)) for s, e in zip(starts, ends)]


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
    return [round(float(x), 3) for x in re.findall(r"pts_time:([0-9.]+)", res.stderr)][:50]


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
    parser = argparse.ArgumentParser(description="Analyze an uploaded video for /edit reel editing.")
    parser.add_argument("video", help="Path to uploaded video file")
    parser.add_argument("--outdir", default="edit_analysis", help="Output directory")
    args = parser.parse_args()

    vpath = Path(args.video)
    if not vpath.is_file():
        print(f"ERROR: video not found: {vpath}", file=sys.stderr)
        return 1

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    meta = probe_video(str(vpath))
    silences = detect_silences(str(vpath)) if meta["has_audio"] else []
    loudness = detect_loudness(str(vpath)) if meta["has_audio"] else {}
    cuts = detect_scene_cuts(str(vpath))

    # Extract 3x3 visual contact sheet
    sheet = outdir / "analysis_contact_sheet.jpg"
    sample_fps = 9.0 / max(1.0, meta["duration_sec"])
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(vpath), "-vf", f"fps={sample_fps:.5f},scale=360:-1,tile=3x3", str(sheet)],
        check=False,
    )

    transcript = try_transcribe(str(vpath), outdir) if meta["has_audio"] else []

    report = {
        "source_video": str(vpath),
        "meta": meta,
        "loudness": loudness,
        "silence_intervals": silences,
        "total_dead_air_sec": round(sum(e - s for s, e in silences), 2),
        "scene_cuts_sec": cuts,
        "contact_sheet": str(sheet),
        "auto_transcript": transcript,
        "recommended_actions": [
            f"Trim {len(silences)} dead-air pauses ({sum(e - s for s, e in silences):.1f}s saved)" if silences else "Pacing is already tight (no long silences)",
            "Add 0-3s kinetic hook headline + whoosh SFX",
            "Render word-highlighted ASS captions inside 9:16 Reels safe zones",
            "Upscale/smooth to 60fps with micro zoom-punches and -14 LUFS vocal polish",
        ],
    }
    out_json = outdir / "video_analysis.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Video analysis complete: {meta['width']}x{meta['height']} @ {meta['fps']}fps, {meta['duration_sec']}s | {len(silences)} silences -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
