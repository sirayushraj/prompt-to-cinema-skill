#!/usr/bin/env python3
"""
sound_engine.py (v1.1) - Zero-dependency procedural cinema soundtrack & foley synthesizer.

Generates stereo 44.1 kHz 16-bit WAV scores with warm detuned ambient pads,
delicate plucks, filtered wind ambience, risers, impact booms, silence drops,
and a soft peak limiter targeting -1.1 dB.
"""

import math
import random
import struct
import wave
from typing import List

SAMPLE_RATE = 44100


def midi_to_hz(note: float) -> float:
    return 440.0 * (2.0 ** ((note - 69.0) / 12.0))


class CinemaScore:
    """Timeline-synced stereo procedural soundtrack builder."""

    def __init__(self, duration_sec: float, sample_rate: int = SAMPLE_RATE):
        self.duration = duration_sec
        self.sr = sample_rate
        self.n_samples = int(duration_sec * sample_rate)
        self.left = [0.0] * self.n_samples
        self.right = [0.0] * self.n_samples

    def add_pad_chord(
        self,
        start_sec: float,
        dur_sec: float,
        midi_notes: List[int],
        gain: float = 0.22,
        attack: float = 1.6,
        release: float = 2.0,
    ) -> None:
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        total = max(1, s1 - s0)
        att_s = max(1, int(attack * self.sr))
        rel_s = max(1, int(release * self.sr))
        per_note = gain / max(1, len(midi_notes))
        freqs = [(midi_to_hz(n), midi_to_hz(n) * 1.0035, midi_to_hz(n) * 0.9965) for n in midi_notes]
        two_pi = 2.0 * math.pi
        for i in range(total):
            t = i / self.sr
            env = i / att_s if i < att_s else (max(0.0, (total - i) / rel_s) if i > total - rel_s else 1.0)
            env = env * env * (3.0 - 2.0 * env)
            val_l = val_r = 0.0
            for idx, (f0, f_hi, f_lo) in enumerate(freqs):
                w_l = math.sin(two_pi * f_hi * t) + 0.22 * math.sin(two_pi * f0 * 2.0 * t)
                w_r = math.sin(two_pi * f_lo * t) + 0.22 * math.sin(two_pi * f0 * 2.0 * t + 0.4)
                pan = 0.35 + 0.3 * (idx % 2)
                val_l += w_l * (1.0 - pan * 0.3)
                val_r += w_r * (0.7 + pan * 0.3)
            self.left[s0 + i] += val_l * per_note * env
            self.right[s0 + i] += val_r * per_note * env

    def add_pluck(self, start_sec: float, midi_note: int, dur_sec: float = 2.2, gain: float = 0.18, pan: float = 0.0) -> None:
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        f0 = midi_to_hz(midi_note)
        two_pi = 2.0 * math.pi
        l_gain = gain * math.sqrt(0.5 * (1.0 - max(-1.0, min(1.0, pan))))
        r_gain = gain * math.sqrt(0.5 * (1.0 + max(-1.0, min(1.0, pan))))
        for i in range(s1 - s0):
            t = i / self.sr
            sig = (
                math.sin(two_pi * f0 * t)
                + 0.35 * math.sin(two_pi * f0 * 2.0 * t) * math.exp(-t * 4.0)
                + 0.12 * math.sin(two_pi * f0 * 3.0 * t) * math.exp(-t * 7.0)
            ) * min(1.0, t / 0.012) * math.exp(-t * 2.8)
            self.left[s0 + i] += sig * l_gain
            self.right[s0 + i] += sig * r_gain

    def add_wind_bed(self, start_sec: float, dur_sec: float, gain: float = 0.06, seed: int = 11) -> None:
        rng = random.Random(seed)
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        lp_l = lp_r = 0.0
        total = max(1, s1 - s0)
        fade = min(total // 4, int(1.5 * self.sr))
        for i in range(total):
            t = i / self.sr
            swell = 0.65 + 0.35 * math.sin(t * 0.45)
            env = i / max(1, fade) if i < fade else ((total - i) / max(1, fade) if i > total - fade else 1.0)
            lp_l += 0.018 * (rng.uniform(-1.0, 1.0) - lp_l)
            lp_r += 0.018 * (rng.uniform(-1.0, 1.0) - lp_r)
            self.left[s0 + i] += lp_l * gain * swell * env * 4.5
            self.right[s0 + i] += lp_r * gain * swell * env * 4.5

    def add_riser(self, start_sec: float, dur_sec: float, start_hz: float = 55.0, end_hz: float = 165.0, gain: float = 0.22) -> None:
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        total = max(1, s1 - s0)
        phase = 0.0
        two_pi = 2.0 * math.pi
        for i in range(total):
            p = i / total
            phase += two_pi * (start_hz + (end_hz - start_hz) * (p * p)) / self.sr
            env = (p ** 1.6) * (1.0 if p < 0.9 else (1.0 - p) / 0.1)
            sig = math.sin(phase) * gain * env
            self.left[s0 + i] += sig
            self.right[s0 + i] += sig

    def add_impact_boom(self, start_sec: float, dur_sec: float = 1.6, gain: float = 0.40) -> None:
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        phase = 0.0
        two_pi = 2.0 * math.pi
        for i in range(s1 - s0):
            t = i / self.sr
            phase += two_pi * (95.0 * math.exp(-t * 3.5) + 34.0) / self.sr
            sig = math.sin(phase) * math.exp(-t * 2.4) * min(1.0, t / 0.008) * gain
            self.left[s0 + i] += sig
            self.right[s0 + i] += sig

    def add_silence_drop(self, start_sec: float, dur_sec: float = 0.40) -> None:
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        total = max(1, s1 - s0)
        for i in range(total):
            duck = 1.0 - 0.90 * math.sin((i / total) * math.pi)
            self.left[s0 + i] *= duck
            self.right[s0 + i] *= duck

    def export_wav(self, path: str, target_peak_db: float = -1.1) -> None:
        peak = 1e-6
        for i in range(self.n_samples):
            self.left[i] = math.tanh(self.left[i] * 1.15)
            self.right[i] = math.tanh(self.right[i] * 1.15)
            peak = max(peak, abs(self.left[i]), abs(self.right[i]))
        scale = min(1.8, (10.0 ** (target_peak_db / 20.0)) / peak) * 32767.0
        frames = bytearray(self.n_samples * 4)
        pack_into = struct.pack_into
        for i in range(self.n_samples):
            pack_into("<hh", frames, i * 4, int(max(-32767, min(32767, self.left[i] * scale))), int(max(-32767, min(32767, self.right[i] * scale))))
        with wave.open(path, "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(self.sr)
            wf.writeframes(bytes(frames))
