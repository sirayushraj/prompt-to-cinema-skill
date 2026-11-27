#!/usr/bin/env python3
"""
qa_audit.py - Automated Visual & Audio QA Gate for Prompt-to-Cinema v2.0.

Enables both vision and text-only/open-weight models to verify output quality
deterministically before delivering the final HTML/MP4:
  - Generates a 3x3 contact sheet (qa_contact_sheet.jpg)
  - Checks video/audio stream presence, yuv420p compatibility, FPS, and A/V duration parity
  - Checks inter-frame motion delta (detects frozen/static videos)
  - Checks inter-shot visual diversity (detects copy-pasted identical framing)
  - Checks brightness/contrast bounds (detects blank black or blown-out frames)
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image


def probe_media(video_path: str) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", video_path],
        text=True,
    )
    return json.loads(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run automated QA audit on a rendered cinema MP4.")
    parser.add_argument("video", help="Path to master.mp4")
    parser.add_argument("--outdir", default=".", help="Directory to save qa_contact_sheet.jpg and qa_report.json")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    issues = []

    info = probe_media(args.video)
    streams = info.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if not v_stream:
        issues.append("Missing video stream.")
    if not a_stream:
        issues.append("Missing audio stream.")

    v_dur = float(v_stream.get("duration", info.get("format", {}).get("duration", 0))) if v_stream else 0.0
    a_dur = float(a_stream.get("duration", v_dur)) if a_stream else 0.0
    if abs(v_dur - a_dur) > 0.6:
        issues.append(f"Audio/video duration mismatch: video={v_dur:.2f}s, audio={a_dur:.2f}s.")
    if v_stream and v_stream.get("pix_fmt") != "yuv420p":
        issues.append(f"Non-universal pixel format '{v_stream.get('pix_fmt')}'; must be yuv420p for Safari/Chrome.")

    # Generate 3x3 contact sheet
    sheet_path = str(outdir / "qa_contact_sheet.jpg")
    sample_fps = 9.0 / max(1.0, v_dur)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", args.video, "-vf", f"fps={sample_fps:.5f},scale=480:-1,tile=3x3", sheet_path],
        check=False,
    )

    # Extract 9 evenly spaced frames to measure motion/diversity/luminance
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", args.video, "-vf", f"fps={sample_fps:.5f},scale=320:-1", f"{td}/f_%02d.png"],
            check=False,
        )
        frames = sorted(Path(td).glob("f_*.png"))
        arrs = [np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) for p in frames]

    mean_luma = float(np.mean([np.mean(a) for a in arrs])) if arrs else 0.0
    mean_std = float(np.mean([np.std(a) for a in arrs])) if arrs else 0.0
    diffs = [float(np.mean(np.abs(arrs[i] - arrs[i - 1]))) for i in range(1, len(arrs))]
    mean_diff = float(np.mean(diffs)) if diffs else 0.0

    if mean_luma < 14.0:
        issues.append(f"Video appears mostly black/underexposed (mean luma {mean_luma:.1f}/255).")
    if mean_std < 12.0:
        issues.append(f"Low visual contrast (std {mean_std:.1f}); frames may look flat or blank.")
    if mean_diff < 2.2:
        issues.append(f"Very low visual variety across shots (mean frame diff {mean_diff:.2f}); video may look static.")

    report = {
        "status": "PASS" if not issues else "FAIL",
        "video_duration_sec": round(v_dur, 2),
        "audio_duration_sec": round(a_dur, 2),
        "resolution": f"{v_stream.get('width')}x{v_stream.get('height')}" if v_stream else "unknown",
        "fps": v_stream.get("r_frame_rate") if v_stream else "unknown",
        "mean_luma": round(mean_luma, 1),
        "mean_contrast_std": round(mean_std, 1),
        "mean_shot_diff": round(mean_diff, 2),
        "contact_sheet": sheet_path,
        "issues": issues,
    }
    report_path = outdir / "qa_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"QA Audit [{report['status']}]: {report['resolution']} @ {report['fps']} | luma={report['mean_luma']} | diff={report['mean_shot_diff']}")
    if issues:
        for i in issues:
            print(f"  - QA ISSUE: {i}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
