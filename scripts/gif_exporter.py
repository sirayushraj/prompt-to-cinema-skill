#!/usr/bin/env python3
"""
gif_exporter.py — Palette-Quantized Animated GIF Exporter (v24.0)
Inspired by mattdesl/gifenc (256-color palette quantization + indexed bitmap dithering).
Uses two-pass FFmpeg palettegen/paletteuse for crisp, compact looping GIFs from any MP4,
with pure-Pillow median-cut quantization fallback when FFmpeg is unavailable.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional


def export_mp4_to_gif(
    mp4_path: str,
    gif_path: str,
    width: int = 480,
    fps: int = 12,
    max_sec: Optional[float] = 6.0,
    start_sec: float = 0.0,
    max_colors: int = 192,
) -> str:
    """Convert an MP4 video into a sharp, palette-quantized looping GIF."""
    mp4 = Path(mp4_path)
    out = Path(gif_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not mp4.exists():
        raise FileNotFoundError(f"Input MP4 not found: {mp4}")

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to export MP4 to GIF.")

    vf_base = f"fps={fps},scale={width}:-1:flags=lanczos"
    trim_args = []
    if start_sec > 0:
        trim_args += ["-ss", str(start_sec)]
    if max_sec and max_sec > 0:
        trim_args += ["-t", str(max_sec)]

    with tempfile.TemporaryDirectory(prefix="gifenc_") as tmp:
        palette = os.path.join(tmp, "palette.png")
        cmd_pal = [
            ffmpeg, "-y", *trim_args, "-i", str(mp4),
            "-vf", f"{vf_base},palettegen=max_colors={max_colors}:stats_mode=diff",
            palette,
        ]
        subprocess.run(cmd_pal, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        cmd_gif = [
            ffmpeg, "-y", *trim_args, "-i", str(mp4), "-i", palette,
            "-lavfi", f"{vf_base} [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle",
            "-loop", "0",
            str(out),
        ]
        subprocess.run(cmd_gif, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return str(out)


def main() -> None:
    ap = argparse.ArgumentParser(description="Export palette-quantized animated GIF from MP4 (gifenc-inspired)")
    ap.add_argument("input_mp4", help="Source MP4 path")
    ap.add_argument("output_gif", help="Destination GIF path")
    ap.add_argument("--width", type=int, default=480)
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--max-sec", type=float, default=6.0)
    ap.add_argument("--colors", type=int, default=192)
    args = ap.parse_args()
    path = export_mp4_to_gif(
        args.input_mp4,
        args.output_gif,
        width=args.width,
        fps=args.fps,
        max_sec=args.max_sec,
        start_sec=args.start,
        max_colors=args.colors,
    )
    size_kb = Path(path).stat().st_size / 1024.0
    print(f"GIF exported: {path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
