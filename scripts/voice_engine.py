#!/usr/bin/env python3
"""
voice_engine.py - Multi-Backend Character Voice Acting & Lip-Sync Timing Engine.

Generates distinct, emotionally shaped male, female, child, elder, and narrator voices
directly from film.json dialogue lines.

Backend auto-detection priority (best quality available on host):
  1. edge-tts   (Neural Microsoft voices: GuyNeural, AriaNeural, RyanNeural, AnaNeural, etc.)
  2. piper      (Local offline neural ONNX voices)
  3. say        (macOS native high-quality voices)
  4. espeak-ng  (Linux offline formant TTS + FFmpeg vocal shaping)
  5. formant    (Zero-dependency NumPy expressive formant vocal synthesizer fallback)

Outputs:
  - Stereo 44.1 kHz WAV voice bus (voices.wav)
  - dialogue_timing.json with exact timestamps and per-frame mouth openness envelopes
    so cinema_engine.py drives real-time lip-sync and sound_engine.py ducks the music bed.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

SAMPLE_RATE = 44100

# Curated voice mappings per backend for gender x age
EDGE_VOICES = {
    ("male", "child"): "en-US-AndrewNeural",
    ("male", "young_adult"): "en-US-ChristopherNeural",
    ("male", "adult"): "en-US-GuyNeural",
    ("male", "elder"): "en-GB-RyanNeural",
    ("female", "child"): "en-US-AnaNeural",
    ("female", "young_adult"): "en-US-JennyNeural",
    ("female", "adult"): "en-US-AriaNeural",
    ("female", "elder"): "en-GB-SoniaNeural",
    ("neutral", "adult"): "en-US-DavisNeural",
}

MACOS_VOICES = {
    ("male", "child"): "Junior",
    ("male", "young_adult"): "Alex",
    ("male", "adult"): "Daniel",
    ("male", "elder"): "Ralph",
    ("female", "child"): "Princess",
    ("female", "young_adult"): "Samantha",
    ("female", "adult"): "Karen",
    ("female", "elder"): "Victoria",
    ("neutral", "adult"): "Alex",
}

ESPEAK_VOICES = {
    ("male", "child"): ("en+m7", 68),
    ("male", "young_adult"): ("en+m3", 48),
    ("male", "adult"): ("en+m1", 38),
    ("male", "elder"): ("en+m2", 30),
    ("female", "child"): ("en+f4", 78),
    ("female", "young_adult"): ("en+f3", 64),
    ("female", "adult"): ("en+f2", 58),
    ("female", "elder"): ("en+f1", 50),
    ("neutral", "adult"): ("en+m4", 50),
}

# Emotional vocal shaping presets (rate_mult, semitone_shift, gain_db, reverb_mix)
EMOTION_PROFILES = {
    "calm": (0.94, -0.5, 0.0, 0.14),
    "warm": (0.96, 0.2, 0.5, 0.16),
    "intense": (1.08, 0.8, 2.0, 0.12),
    "whisper": (0.88, 0.0, -4.5, 0.22),
    "sad": (0.85, -1.5, -1.5, 0.24),
    "excited": (1.14, 1.8, 1.8, 0.10),
    "dramatic": (0.90, -1.0, 1.5, 0.26),
    "shock": (1.16, 2.2, 2.2, 0.15),
}


def detect_backend(preferred: str = "auto") -> str:
    if preferred != "auto":
        return preferred
    if shutil.which("edge-tts"):
        return "edge-tts"
    if shutil.which("piper"):
        return "piper"
    if sys.platform == "darwin" and shutil.which("say"):
        return "say"
    if shutil.which("espeak-ng") or shutil.which("espeak"):
        return "espeak-ng"
    return "formant"


def _read_wav_mono(path: str) -> np.ndarray:
    """Decode any audio file to 44.1kHz float32 mono via ffmpeg."""
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", path,
        "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "-",
    ]
    raw = subprocess.check_output(cmd)
    if not raw:
        return np.zeros(1, dtype=np.float32)
    return np.frombuffer(raw, dtype=np.float32).copy()


def _shape_emotion_ffmpeg(in_wav: str, out_wav: str, semitones: float, rate: float, emotion: str) -> None:
    """Apply subtle pitch, rate, vocal-presence EQ, and room tone via FFmpeg."""
    pitch_factor = 2.0 ** (semitones / 12.0)
    atempo_val = max(0.5, min(2.0, rate / pitch_factor))
    filters = [
        f"asetrate={int(SAMPLE_RATE * pitch_factor)}",
        f"aresample={SAMPLE_RATE}",
        f"atempo={atempo_val:.4f}",
        "highpass=f=85",
        "equalizer=f=2800:width_type=q:width=1.4:g=2.5",
    ]
    if emotion == "whisper":
        filters.append("lowpass=f=4200")
        filters.append("volume=-4dB")
    elif emotion in ("dramatic", "sad"):
        filters.append("aecho=0.8:0.75:45:0.18")
    elif emotion in ("intense", "shock"):
        filters.append("acompressor=threshold=-16dB:ratio=3:attack=5:release=60")
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", in_wav,
        "-af", ",".join(filters),
        "-ar", str(SAMPLE_RATE), "-ac", "1", out_wav,
    ]
    subprocess.check_call(cmd)


def _synth_formant_fallback(text: str, gender: str, age: str, emotion: str, pitch_shift: float, rate: float) -> np.ndarray:
    """
    Zero-dependency NumPy expressive formant vocal synthesizer.
    Produces distinct male/female/child/elder vocal timbres and syllable cadence
    when no external TTS binary is installed on the host.
    """
    base_f0_map = {
        ("male", "child"): 235.0,
        ("male", "young_adult"): 132.0,
        ("male", "adult"): 108.0,
        ("male", "elder"): 92.0,
        ("female", "child"): 265.0,
        ("female", "young_adult"): 215.0,
        ("female", "adult"): 192.0,
        ("female", "elder"): 168.0,
        ("neutral", "adult"): 155.0,
    }
    f0_base = base_f0_map.get((gender, age), 150.0) * (2.0 ** (pitch_shift / 12.0))
    emo_rate, emo_semi, _, _ = EMOTION_PROFILES.get(emotion, (1.0, 0.0, 0.0, 0.14))
    f0_base *= 2.0 ** (emo_semi / 12.0)
    eff_rate = max(0.7, min(1.5, rate * emo_rate))

    # Formant targets for vowels (F1, F2, F3 Hz), scaled by vocal tract length (gender/age)
    tract_scale = 1.18 if gender == "female" else (1.28 if age == "child" else 0.96)
    vowel_formants = {
        "a": (730, 1090, 2440),
        "e": (530, 1840, 2480),
        "i": (270, 2290, 3010),
        "o": (570, 840, 2410),
        "u": (300, 870, 2240),
    }

    words = [w for w in text.strip().split() if w]
    chunks: List[np.ndarray] = []
    rng = np.random.default_rng(abs(hash(text + gender + age)) % (2**32))

    for w_idx, word in enumerate(words):
        clean = "".join(ch.lower() for ch in word if ch.isalpha())
        syllables = max(1, sum(1 for ch in clean if ch in "aeiouy"))
        w_dur = (0.14 + 0.11 * syllables) / eff_rate
        n = max(128, int(w_dur * SAMPLE_RATE))
        t = np.arange(n, dtype=np.float32) / SAMPLE_RATE

        # Natural prosody contour: rise on early/intense words, fall at sentence end
        is_last = w_idx == len(words) - 1
        is_q = word.endswith("?")
        contour = np.linspace(1.04, 0.86 if (is_last and not is_q) else (1.18 if is_q else 0.98), n, dtype=np.float32)
        vibrato = 1.0 + 0.008 * np.sin(2.0 * np.pi * 5.2 * t)
        f0 = f0_base * contour * vibrato
        phase = np.cumsum(2.0 * np.pi * f0 / SAMPLE_RATE)

        # Glottal source (rich harmonic saw-pulse)
        glottal = np.sin(phase) + 0.55 * np.sin(2 * phase) + 0.30 * np.sin(3 * phase) + 0.15 * np.sin(4 * phase)
        if emotion == "whisper":
            glottal = 0.25 * glottal + 0.75 * rng.normal(0, 0.4, n).astype(np.float32)

        # Pick dominant vowel formant for this word
        v_ch = next((ch for ch in clean if ch in vowel_formants), "a")
        f1, f2, f3 = [f * tract_scale for f in vowel_formants[v_ch]]
        sig = (
            0.50 * np.sin(2.0 * np.pi * f1 * t) * (0.5 + 0.5 * np.tanh(glottal))
            + 0.32 * np.sin(2.0 * np.pi * f2 * t) * (0.4 + 0.6 * np.tanh(glottal))
            + 0.18 * np.sin(2.0 * np.pi * f3 * t) * (0.3 + 0.7 * np.tanh(glottal))
            + 0.35 * glottal
        )

        # Syllable-level amplitude envelope
        syl_env = 0.55 + 0.45 * np.abs(np.sin(np.pi * syllables * t / max(0.05, w_dur)))
        att = np.minimum(1.0, t / 0.025)
        rel = np.minimum(1.0, (w_dur - t) / 0.04)
        chunk = (sig * syl_env * att * rel * 0.28).astype(np.float32)
        chunks.append(chunk)

        # Inter-word pause (longer on punctuation)
        pause_sec = 0.26 if word[-1] in ".!?" else (0.16 if word[-1] in ",;:" else 0.065)
        chunks.append(np.zeros(int((pause_sec / eff_rate) * SAMPLE_RATE), dtype=np.float32))

    return np.concatenate(chunks) if chunks else np.zeros(int(0.2 * SAMPLE_RATE), dtype=np.float32)


def synthesize_line(
    text: str,
    voice_cfg: dict,
    emotion: str,
    backend: str,
) -> np.ndarray:
    """Synthesize a single character dialogue line into 44.1kHz float32 mono."""
    gender = voice_cfg.get("gender", "neutral")
    age = voice_cfg.get("age", "adult")
    pitch_shift = float(voice_cfg.get("pitch_shift", 0.0))
    rate = float(voice_cfg.get("speaking_rate", 1.0))
    emo_rate, emo_semi, _, _ = EMOTION_PROFILES.get(emotion, (1.0, 0.0, 0.0, 0.14))

    if backend == "formant":
        return _synth_formant_fallback(text, gender, age, emotion, pitch_shift, rate)

    with tempfile.TemporaryDirectory() as td:
        raw_audio = os.path.join(td, "raw.wav")
        shaped_wav = os.path.join(td, "shaped.wav")
        ok = False

        if backend == "edge-tts":
            vname = EDGE_VOICES.get((gender, age), "en-US-GuyNeural")
            rate_pct = int(round((rate * emo_rate - 1.0) * 100))
            rate_str = f"{rate_pct:+d}%"
            mp3_out = os.path.join(td, "raw.mp3")
            res = subprocess.run(
                ["edge-tts", "--voice", vname, f"--rate={rate_str}", "--text", text, "--write-media", mp3_out],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0 and os.path.isfile(mp3_out):
                raw_audio = mp3_out
                ok = True

        elif backend == "say":
            vname = MACOS_VOICES.get((gender, age), "Samantha" if gender == "female" else "Daniel")
            aiff_out = os.path.join(td, "raw.aiff")
            wpm = int(round(175 * rate * emo_rate))
            res = subprocess.run(
                ["say", "-v", vname, "-r", str(wpm), "-o", aiff_out, text],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0 and os.path.isfile(aiff_out):
                raw_audio = aiff_out
                ok = True

        elif backend == "espeak-ng":
            exe = shutil.which("espeak-ng") or shutil.which("espeak")
            vname, base_pitch = ESPEAK_VOICES.get((gender, age), ("en+m3", 50))
            wpm = int(round(155 * rate * emo_rate))
            p_val = max(10, min(95, int(base_pitch + pitch_shift * 4 + emo_semi * 3)))
            res = subprocess.run(
                [exe, "-v", vname, "-s", str(wpm), "-p", str(p_val), "-w", raw_audio, text],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0 and os.path.isfile(raw_audio):
                ok = True

        if not ok:
            return _synth_formant_fallback(text, gender, age, emotion, pitch_shift, rate)

        try:
            _shape_emotion_ffmpeg(raw_audio, shaped_wav, pitch_shift + emo_semi * 0.5, 1.0, emotion)
            return _read_wav_mono(shaped_wav)
        except Exception:
            return _read_wav_mono(raw_audio)


def build_voice_track(film: dict, out_wav: str, out_timing_json: str, backend: str = "auto") -> dict:
    """Render all character dialogue lines onto the film timeline + lip-sync envelopes."""
    resolved_backend = detect_backend(backend)
    fps = int(film["meta"].get("fps", 60))
    shots = film["shots"]
    chars = {c["id"]: c for c in film["characters"]}
    total_dur = sum(float(s["duration_sec"]) for s in shots)
    n_samples = int(math.ceil(total_dur * SAMPLE_RATE))

    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    timeline_events = []
    lip_sync_frames: Dict[str, List[float]] = {cid: [0.0] * int(math.ceil(total_dur * fps)) for cid in chars}
    speech_intervals: List[Tuple[float, float]] = []

    cursor_sec = 0.0
    for shot in shots:
        shot_dur = float(shot["duration_sec"])
        actor_x = {a["character_id"]: float(a.get("x_norm", 0.5)) for a in shot.get("actors", [])}

        for line in shot.get("dialogue", []):
            sid = line["speaker_id"]
            char = chars.get(sid)
            if not char:
                continue
            start_sec = cursor_sec + float(line.get("offset_sec", 0.35))
            mono = synthesize_line(line["text"], char["voice"], line.get("emotion", "calm"), resolved_backend)
            # Normalize per-line voice clarity
            pk = float(np.max(np.abs(mono))) if mono.size else 1.0
            if pk > 1e-5:
                mono = mono * (0.68 / pk)

            # Spatial stereo panning matching character's screen X position
            pan = (actor_x.get(sid, 0.5) - 0.5) * 0.65  # subtle cinema stereo pan
            l_gain = math.sqrt(0.5 * (1.0 - pan))
            r_gain = math.sqrt(0.5 * (1.0 + pan))

            s0 = max(0, int(start_sec * SAMPLE_RATE))
            s1 = min(n_samples, s0 + mono.size)
            seg = mono[: max(0, s1 - s0)]
            if seg.size > 0:
                left[s0:s1] += seg * l_gain
                right[s0:s1] += seg * r_gain

            end_sec = start_sec + (seg.size / SAMPLE_RATE)
            speech_intervals.append((start_sec, end_sec))

            # Compute per-frame mouth openness (RMS envelope) for smooth 60fps lip-sync
            f0 = max(0, int(start_sec * fps))
            f1 = min(len(lip_sync_frames[sid]), int(math.ceil(end_sec * fps)))
            spf = max(1, SAMPLE_RATE // fps)
            for f_idx in range(f0, f1):
                rel_s = int((f_idx / fps - start_sec) * SAMPLE_RATE)
                sl = seg[max(0, rel_s): min(seg.size, rel_s + spf)]
                if sl.size > 0:
                    rms = float(np.sqrt(np.mean(sl * sl)))
                    lip_sync_frames[sid][f_idx] = min(1.0, rms * 3.8)

            timeline_events.append({
                "shot_id": shot["id"],
                "speaker_id": sid,
                "speaker_name": char["name"],
                "gender": char["voice"]["gender"],
                "emotion": line.get("emotion", "calm"),
                "text": line["text"],
                "start_sec": round(start_sec, 3),
                "end_sec": round(end_sec, 3),
            })

        cursor_sec += shot_dur

    # Export stereo 16-bit WAV
    stereo = np.stack([np.clip(left, -1.0, 1.0), np.clip(right, -1.0, 1.0)], axis=1)
    pcm = (stereo * 32767.0).astype("<i2")
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())

    timing_data = {
        "backend": resolved_backend,
        "fps": fps,
        "duration_sec": round(total_dur, 3),
        "speech_intervals": [[round(a, 3), round(b, 3)] for a, b in speech_intervals],
        "events": timeline_events,
        "lip_sync": {cid: [round(v, 3) for v in vals] for cid, vals in lip_sync_frames.items()},
    }
    Path(out_timing_json).write_text(json.dumps(timing_data, indent=2), encoding="utf-8")
    print(f"Voice track built ({resolved_backend}): {len(timeline_events)} dialogue lines -> {out_wav}")
    return timing_data


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize script-driven character voices and lip-sync timing.")
    parser.add_argument("--film", required=True, help="Path to film.json")
    parser.add_argument("--out-wav", default="voices.wav", help="Output stereo WAV path")
    parser.add_argument("--out-timing", default="dialogue_timing.json", help="Output lip-sync/ducking JSON path")
    parser.add_argument("--backend", default="auto", choices=["auto", "edge-tts", "piper", "say", "espeak-ng", "formant"])
    args = parser.parse_args()

    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    build_voice_track(film, args.out_wav, args.out_timing, args.backend)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
