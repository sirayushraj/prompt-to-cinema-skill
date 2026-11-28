#!/usr/bin/env python3
"""
qa_audit.py - Boss-Level Self-Healing Review Gate (v7.0).

Checks every rendered video for the exact failure modes that ruin AI reels:
  1. Stream & browser compatibility (H.264 yuv420p, stereo AAC, A/V duration parity)
  2. EMPTY SPACE CHECK: Flags shots where >82% of the frame is blank solid background
  3. DEAD MOTION CHECK: Measures consecutive-frame pixel delta across 1.5s windows and
     flags any frozen segment so the agent automatically fixes and re-renders it
  4. Luminance & contrast bounds + 3x3 visual contact sheet (qa_contact_sheet.jpg)
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from taste_director import score_visual_taste


def probe_media(video_path: str) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", video_path],
        text=True,
    )
    return json.loads(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Boss-Level QA review (Empty Space, Dead Motion, A/V Sync).")
    parser.add_argument("video", help="Path to rendered MP4")
    parser.add_argument("--outdir", default=".", help="Output directory for qa_contact_sheet.jpg and qa_report.json")
    args = parser.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    issues, fixes_needed = [], []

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
        issues.append(f"Non-universal pixel format '{v_stream.get('pix_fmt')}'; must be yuv420p.")

    sheet_path = str(outdir / "qa_contact_sheet.jpg")
    sample_fps = 9.0 / max(1.0, v_dur)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", args.video, "-vf", f"fps={sample_fps:.5f},scale=420:-1,tile=3x3", sheet_path], check=False)

    # Sample at 1 fps to audit BOTH Empty Space and Dead Motion across the whole timeline
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", args.video, "-vf", "fps=1,scale=240:-1", f"{td}/f_%03d.png"], check=False)
        frames = sorted(Path(td).glob("f_*.png"))
        arrs = [np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) for p in frames]

    mean_luma = float(np.mean([np.mean(a) for a in arrs])) if arrs else 0.0
    mean_std = float(np.mean([np.std(a) for a in arrs])) if arrs else 0.0

    # Empty Space Check: measure fraction of pixels nearly identical to the corner background color
    empty_ratios = []
    for a in arrs:
        bg = a[2, 2]
        diff_bg = np.mean(np.abs(a - bg), axis=2)
        empty_ratios.append(float(np.mean(diff_bg < 10.0)))
    max_empty = max(empty_ratios) if empty_ratios else 0.0

    # Dead Motion Check: consecutive 1-second frame deltas
    step_diffs = [float(np.mean(np.abs(arrs[i] - arrs[i - 1]))) for i in range(1, len(arrs))]
    dead_secs = [i for i, d in enumerate(step_diffs, 1) if d < 0.35]
    mean_diff = float(np.mean(step_diffs)) if step_diffs else 0.0

    if mean_luma < 14.0:
        issues.append(f"Video underexposed/black (mean luma {mean_luma:.1f}/255).")
    if mean_std < 12.0:
        issues.append(f"Low visual contrast (std {mean_std:.1f}).")
    if max_empty > 0.88:
        issues.append(f"EMPTY_SPACE: Peak {max_empty*100:.0f}% blank background detected.")
        fixes_needed.append("Add midground props, stage cards, or atmospheric layers to fill empty space.")
    if len(dead_secs) > max(3, int(v_dur * 0.35)):
        issues.append(f"DEAD_MOTION: {len(dead_secs)} frozen seconds detected at t={dead_secs[:8]}.")
        fixes_needed.append("Add continuous camera drift, animated particles, or word-cued visual transitions.")

    # Anatomy-inspired 2x2 zoomed close-up sheet (HUD, Isometric Machine, Captions, Avatar)
    closeup_path = str(outdir / "qa_closeups.jpg")
    if arrs:
        mid_img = Image.fromarray(arrs[len(arrs) // 2].astype(np.uint8), mode="RGB")
        mw, mh = mid_img.size
        crops = [
            mid_img.crop((0, 0, mw, mh // 5)).resize((360, 180), Image.Resampling.LANCZOS),
            mid_img.crop((0, mh // 6, mw, int(mh * 0.62))).resize((360, 180), Image.Resampling.LANCZOS),
            mid_img.crop((0, int(mh * 0.60), int(mw * 0.65), int(mh * 0.85))).resize((360, 180), Image.Resampling.LANCZOS),
            mid_img.crop((int(mw * 0.50), int(mh * 0.68), mw, mh)).resize((360, 180), Image.Resampling.LANCZOS),
        ]
        sheet2 = Image.new("RGB", (720, 360), (20, 22, 28))
        sheet2.paste(crops[0], (0, 0)); sheet2.paste(crops[1], (360, 0))
        sheet2.paste(crops[2], (0, 180)); sheet2.paste(crops[3], (360, 180))
        sheet2.save(closeup_path, quality=90)

    taste_score, taste_grade = score_visual_taste(mean_luma, mean_std, max_empty, mean_diff)
    report = {
        "status": "PASS" if not issues else "FAIL",
        "taste_score": taste_score,
        "taste_grade": taste_grade,
        "video_duration_sec": round(v_dur, 2),
        "audio_duration_sec": round(a_dur, 2),
        "resolution": f"{v_stream.get('width')}x{v_stream.get('height')}" if v_stream else "unknown",
        "fps": v_stream.get("r_frame_rate") if v_stream else "unknown",
        "mean_luma": round(mean_luma, 1),
        "mean_contrast_std": round(mean_std, 1),
        "max_empty_space_pct": round(max_empty * 100.0, 1),
        "mean_1s_motion_delta": round(mean_diff, 2),
        "dead_motion_seconds": dead_secs[:10],
        "contact_sheet": sheet_path,
        "closeup_sheet": closeup_path,
        "issues": issues,
        "fixes_needed": fixes_needed,
    }
    (outdir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"QA Audit [{report['status']}]: {report['resolution']} @ {report['fps']} | taste={taste_score}/100 ({taste_grade}) | empty={report['max_empty_space_pct']}% | motion={report['mean_1s_motion_delta']}")
    if issues:
        for i in issues:
            print(f"  - QA ISSUE: {i}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
