#!/usr/bin/env python3
"""
package_html_cinema.py - Package an H.264/AAC MP4 + poster into a self-contained HTML cinema file.

Uses assets/cinema-player-template.html with zero external dependencies.
Automatically probes video dimensions via ffprobe and extracts a hero poster frame
if --poster is not supplied.
"""

import argparse
import base64
import html
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def probe_dimensions(video_path: str) -> tuple[int, int, float]:
    """Return (width, height, duration) from ffprobe, with safe cinema defaults."""
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "quiet", "-print_format", "json",
                "-show_streams", "-show_format", video_path,
            ],
            text=True,
        )
        data = json.loads(out)
        w, h = 1920, 1040
        for st in data.get("streams", []):
            if st.get("codec_type") == "video":
                w = int(st.get("width", 1920))
                h = int(st.get("height", 1040))
                break
        dur = float(data.get("format", {}).get("duration", 60.0))
        return w, h, dur
    except Exception:
        return 1920, 1040, 60.0


def extract_hero_poster(video_path: str, duration: float, out_jpg: str) -> None:
    """Extract a sharp hero frame at ~30% into the film (avoiding dark intro fades)."""
    ts = max(1.0, min(duration * 0.30, max(1.0, duration - 1.0)))
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-ss", f"{ts:.2f}", "-i", video_path,
            "-frames:v", "1", "-q:v", "3", out_jpg,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Package MP4 into standalone HTML cinema player.")
    parser.add_argument("--video", required=True, help="Path to mastered H.264/AAC MP4 file")
    parser.add_argument("--poster", default="", help="Optional path to poster JPEG (auto-extracted if omitted)")
    parser.add_argument("--title", required=True, help="Film title")
    parser.add_argument("--description", default="An animated short film.", help="Meta description")
    parser.add_argument("--poster-alt", default="Opening still frame of the film", help="Alt text for poster image")
    parser.add_argument("--accent", default="#f2c879", help="Accent hex color")
    parser.add_argument("--bg", default="#07060a", help="Background hex color")
    parser.add_argument("--ink", default="#f3ead8", help="Text/icon ink hex color")
    parser.add_argument("--rewind-sec", type=int, default=14, help="Rewind-to-0 threshold when sound is enabled")
    parser.add_argument("--template", default="", help="Optional path to HTML template")
    parser.add_argument("--output", required=True, help="Output standalone HTML file path")
    args = parser.parse_args()

    if not os.path.isfile(args.video):
        print(f"Error: video file not found: {args.video}", file=sys.stderr)
        return 1

    script_dir = Path(__file__).resolve().parent
    template_path = Path(args.template) if args.template else (script_dir.parent / "assets" / "cinema-player-template.html")
    if not template_path.is_file():
        print(f"Error: template not found: {template_path}", file=sys.stderr)
        return 1

    width, height, duration = probe_dimensions(args.video)
    aspect_float = f"{width / max(1, height):.4f}"

    tmp_poster = None
    poster_path = args.poster
    if not poster_path or not os.path.isfile(poster_path):
        fd, tmp_poster = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        extract_hero_poster(args.video, duration, tmp_poster)
        poster_path = tmp_poster

    try:
        with open(poster_path, "rb") as pf:
            poster_b64 = base64.b64encode(pf.read()).decode("ascii")
        with open(args.video, "rb") as vf:
            reel_b64 = base64.b64encode(vf.read()).decode("ascii")
    finally:
        if tmp_poster and os.path.exists(tmp_poster):
            os.remove(tmp_poster)

    tpl = template_path.read_text(encoding="utf-8")
    replacements = {
        "{{TITLE}}": html.escape(args.title),
        "{{TITLE_JSON}}": json.dumps(args.title),
        "{{DESCRIPTION}}": html.escape(args.description),
        "{{ARIA_LABEL}}": html.escape(f"{args.title}, animated short film"),
        "{{POSTER_ALT}}": html.escape(args.poster_alt),
        "{{POSTER_BASE64}}": poster_b64,
        "{{REEL_BASE64}}": reel_b64,
        "{{ACCENT_COLOR}}": args.accent,
        "{{BG_COLOR}}": args.bg,
        "{{INK_COLOR}}": args.ink,
        "{{WIDTH}}": str(width),
        "{{HEIGHT}}": str(height),
        "{{ASPECT_FLOAT}}": aspect_float,
        "{{REWIND_THRESHOLD_SEC}}": str(args.rewind_sec),
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(tpl, encoding="utf-8")

    # Sanity check no unreplaced placeholders remain
    leftover = [k for k in replacements if k in tpl]
    if leftover:
        print(f"Warning: unreplaced placeholders: {leftover}", file=sys.stderr)
        return 2

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Packaged standalone HTML cinema: {out_path} ({size_mb:.2f} MB, {width}x{height}, {duration:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
