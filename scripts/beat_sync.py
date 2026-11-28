#!/usr/bin/env python3
"""
beat_sync.py - Zero-Dependency Audio Beat & Transient Onset Detector (v19.0).

Inspired by iart-ai/motion-skills' beat-sync-editing skill. Extracts exact musical beat
and transient timestamps from any .wav, .mp3, or .mp4 file using FFmpeg + NumPy energy
flux so /edit zoom punches, /reel word-cued transitions, and /cinema cuts land right on the beat.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Dict, List

import numpy as np


def _load_mono_pcm(media_path: str, sr: int = 22050) -> np.ndarray:
    with tempfile.TemporaryDirectory() as td:
        wav_p = os.path.join(td, "mono.wav")
        subprocess.check_call(
            ["ffmpeg", "-y", "-v", "error", "-i", media_path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "wav", wav_p]
        )
        with wave.open(wav_p, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
    if not raw:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def detect_beats(media_path: str, min_gap_sec: float = 0.35, sensitivity: float = 1.35) -> Dict[str, object]:
    """Return exact onset/beat timestamps (sec), estimated BPM, and suggested zoom_punches."""
    sr = 22050
    samples = _load_mono_pcm(media_path, sr=sr)
    if samples.size < sr // 4:
        return {"source": media_path, "duration_sec": 0.0, "estimated_bpm": 0.0, "beats_sec": [], "suggested_zoom_punches": []}

    dur = samples.size / float(sr)
    hop = int(sr * 0.02)  # 20ms frames
    win = int(sr * 0.04)
    n_frames = max(1, (samples.size - win) // hop)
    energies = np.array([
        float(np.sqrt(np.mean(samples[i * hop : i * hop + win] ** 2)))
        for i in range(n_frames)
    ], dtype=np.float32)

    # Positive energy flux (onset strength)
    flux = np.maximum(0.0, np.diff(energies, prepend=energies[0]))
    # Local adaptive threshold (0.6s moving window)
    k = max(5, int(0.6 / 0.02))
    kernel = np.ones(k, dtype=np.float32) / k
    local_avg = np.convolve(flux, kernel, mode="same")
    global_floor = float(np.mean(flux) + 0.5 * np.std(flux))

    beats: List[float] = []
    last_t = -min_gap_sec
    for i in range(1, n_frames - 1):
        val = flux[i]
        if val > flux[i - 1] and val >= flux[i + 1]:
            if val > max(global_floor, local_avg[i] * sensitivity):
                t = round(i * 0.02, 3)
                if t - last_t >= min_gap_sec:
                    beats.append(t)
                    last_t = t

    bpm = 0.0
    if len(beats) >= 3:
        intervals = np.diff(beats)
        med = float(np.median(intervals))
        if med > 0.15:
            bpm = round(60.0 / med, 1)
            while bpm < 70:
                bpm = round(bpm * 2.0, 1)
            while bpm > 180:
                bpm = round(bpm * 0.5, 1)

    # Pick up to 8 strongest well-spaced beats for /edit zoom_punches
    punches = []
    last_p = -2.5
    for bt in beats:
        if bt >= 1.5 and bt <= dur - 0.8 and (bt - last_p) >= 2.8:
            punches.append({"start_sec": round(max(0.0, bt - 0.12), 2), "end_sec": round(min(dur, bt + 0.72), 2), "zoom_factor": 1.08})
            last_p = bt
        if len(punches) >= 8:
            break

    return {
        "source": media_path,
        "duration_sec": round(dur, 2),
        "estimated_bpm": bpm,
        "beat_count": len(beats),
        "beats_sec": beats,
        "suggested_zoom_punches": punches,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract audio beat timestamps and beat-synced zoom punches.")
    parser.add_argument("media", help="Path to audio or video file (.wav, .mp3, .mp4)")
    parser.add_argument("--min-gap", type=float, default=0.35, help="Minimum seconds between detected beats")
    parser.add_argument("--output", help="Optional path to save beats JSON")
    args = parser.parse_args()

    res = detect_beats(args.media, min_gap_sec=args.min_gap)
    out_str = json.dumps(res, indent=2)
    if args.output:
        Path(args.output).write_text(out_str + "\n", encoding="utf-8")
        print(f"Beat-sync analysis saved -> {args.output} ({res['beat_count']} beats, ~{res['estimated_bpm']} BPM)")
    else:
        print(out_str)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
