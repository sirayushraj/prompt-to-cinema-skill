#!/usr/bin/env python3
"""
render_canvas_film.py - Deterministic Headless Browser (Canvas/SVG/Three.js) -> FFmpeg renderer.

Loads a self-contained scene.html exposing:
    window.renderFrame(frameIdx, totalFrames, timeSec, width, height)

Steps frame-by-frame at exact cinema fps (default 24), pipes crisp frames directly
into FFmpeg (H.264 High yuv420p BT.709), and saves a sharp mid-film poster.jpg.

Requires: playwright (with chromium) and ffmpeg on PATH.
If Playwright is unavailable, exits with code 2 and instructs fallback to cinema_engine.py.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Render deterministic HTML5 Canvas/SVG/WebGL scene to MP4.")
    parser.add_argument("--scene", required=True, help="Path to scene.html exposing window.renderFrame")
    parser.add_argument("--width", type=int, default=1280, help="Frame width (default 1280)")
    parser.add_argument("--height", type=int, default=692, help="Frame height (default 692)")
    parser.add_argument("--fps", type=int, default=24, help="Frame rate (default 24)")
    parser.add_argument("--duration", type=float, required=True, help="Duration in seconds")
    parser.add_argument("--crf", type=int, default=20, help="H.264 CRF quality (default 20)")
    parser.add_argument("--output", required=True, help="Output silent MP4 path")
    parser.add_argument("--poster", default="", help="Optional poster JPEG output path")
    parser.add_argument("--poster-sec", type=float, default=-1.0, help="Timestamp for poster capture (default 35% of duration)")
    args = parser.parse_args()

    scene_path = Path(args.scene).resolve()
    if not scene_path.is_file():
        print(f"Error: scene file not found: {scene_path}", file=sys.stderr)
        return 1

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "Playwright is not installed in this environment. Fall back to scripts/cinema_engine.py.",
            file=sys.stderr,
        )
        return 2

    total_frames = max(1, int(round(args.duration * args.fps)))
    poster_frame = (
        int(round(args.poster_sec * args.fps))
        if args.poster_sec >= 0
        else max(1, min(total_frames - 1, int(total_frames * 0.35)))
    )

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(args.fps),
        "-i", "-",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.1",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-crf", str(args.crf), "-preset", "medium",
        args.output,
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist"],
            )
            page = browser.new_page(viewport={"width": args.width, "height": args.height})
            page.goto(scene_path.as_uri(), wait_until="load")

            has_fn = page.evaluate("typeof window.renderFrame === 'function'")
            if not has_fn:
                raise RuntimeError("scene.html must define window.renderFrame(frame, totalFrames, timeSec, width, height)")

            for f in range(total_frames):
                t = f / float(args.fps)
                page.evaluate(
                    "([f, tot, t, w, h]) => window.renderFrame(f, tot, t, w, h)",
                    [f, total_frames, t, args.width, args.height],
                )
                png_bytes = page.screenshot(type="png")
                assert proc.stdin is not None
                proc.stdin.write(png_bytes)

                if args.poster and f == poster_frame:
                    page.screenshot(path=args.poster, type="jpeg", quality=86)

            browser.close()
    finally:
        if proc.stdin:
            proc.stdin.close()
            proc.stdin = None
        err = proc.stderr.read() if proc.stderr else b""
        proc.wait()

    if proc.returncode != 0:
        print(f"FFmpeg failed:\n{err.decode('utf-8', errors='replace')}", file=sys.stderr)
        return 1

    print(f"Rendered {total_frames} frames ({args.width}x{args.height} @ {args.fps}fps) -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
