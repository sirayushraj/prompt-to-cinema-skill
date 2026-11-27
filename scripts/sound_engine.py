#!/usr/bin/env python3
"""
sound_engine.py (v2) - Zero-dependency procedural cinema soundtrack & foley synthesizer.

Adds Nolan-style tension and foley tools on top of v1:
- Warm detuned stereo pad chords & delicate harp/piano plucks
- Low-pass wind/atmosphere bed & birdsong chirps
- Heartbeat sub-bass pulse, cinematic risers, impact booms, and pre-climax silence drops
- Soft tanh saturation + peak normalization to -1.1 dB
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
    """Timeline-synced stereo procedural soundtrack and foley builder."""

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
            env = 1.0
            if i < att_s:
                env = i / att_s
            elif i > total - rel_s:
                env = max(0.0, (total - i) / rel_s)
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

    def add_birdsong_chirp(self, start_sec: float, base_hz: float = 2850.0, gain: float = 0.08, pan: float = 0.3) -> None:
        """Add a delicate two-note morning birdsong chirp."""
        two_pi = 2.0 * math.pi
        l_g = gain * math.sqrt(0.5 * (1.0 - max(-1.0, min(1.0, pan))))
        r_g = gain * math.sqrt(0.5 * (1.0 + max(-1.0, min(1.0, pan))))
        for offset, mult in [(0.0, 1.0), (0.14, 1.18)]:
            s0 = max(0, int((start_sec + offset) * self.sr))
            s1 = min(self.n_samples, int((start_sec + offset + 0.11) * self.sr))
            phase = 0.0
            for i in range(s1 - s0):
                p = i / max(1, s1 - s0)
                freq = base_hz * mult * (1.0 + 0.16 * math.sin(p * math.pi))
                phase += two_pi * freq / self.sr
                env = math.sin(p * math.pi) ** 1.5
                sig = math.sin(phase) * env
                self.left[s0 + i] += sig * l_g
                self.right[s0 + i] += sig * r_g

    def add_heartbeat_pulse(self, start_sec: float, beats: int = 6, bpm: float = 72.0, gain: float = 0.28) -> None:
        """Add a Nolan-style tense sub-bass heartbeat pulse."""
        step = 60.0 / bpm
        two_pi = 2.0 * math.pi
        for b in range(beats):
            for sub_off, amp in [(0.0, 1.0), (0.18, 0.58)]:
                s0 = max(0, int((start_sec + b * step + sub_off) * self.sr))
                s1 = min(self.n_samples, s0 + int(0.16 * self.sr))
                for i in range(s1 - s0):
                    t = i / self.sr
                    sig = math.sin(two_pi * (56.0 - 18.0 * t) * t) * math.exp(-t * 24.0) * gain * amp
                    self.left[s0 + i] += sig
                    self.right[s0 + i] += sig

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

    def add_impact_boom(self, start_sec: float, dur_sec: float = 1.6, gain: float = 0.42) -> None:
        """Add a deep theatrical impact boom for launch/climax moments."""
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        phase = 0.0
        two_pi = 2.0 * math.pi
        for i in range(s1 - s0):
            t = i / self.sr
            freq = 95.0 * math.exp(-t * 3.5) + 34.0
            phase += two_pi * freq / self.sr
            sig = math.sin(phase) * math.exp(-t * 2.4) * min(1.0, t / 0.008) * gain
            self.left[s0 + i] += sig
            self.right[s0 + i] += sig

    def add_silence_drop(self, start_sec: float, dur_sec: float = 0.42) -> None:
        """Duck existing audio to near-silence right before a climax impact (Nolan breath)."""
        s0 = max(0, int(start_sec * self.sr))
        s1 = min(self.n_samples, int((start_sec + dur_sec) * self.sr))
        total = max(1, s1 - s0)
        for i in range(total):
            p = i / total
            duck = 1.0 - 0.92 * math.sin(p * math.pi)
            self.left[s0 + i] *= duck
            self.right[s0 + i] *= duck

    def export_wav(self, path: str, target_peak_db: float = -1.1) -> None:
        peak = 1e-6
        for i in range(self.n_samples):
            self.left[i] = math.tanh(self.left[i] * 1.15)
            self.right[i] = math.tanh(self.right[i] * 1.15)
            peak = max(peak, abs(self.left[i]), abs(self.right[i]))
        target_lin = 10.0 ** (target_peak_db / 20.0)
        scale = min(1.8, target_lin / peak) * 32767.0
        frames = bytearray(self.n_samples * 4)
        pack_into = struct.pack_into
        for i in range(self.n_samples):
            pack_into(
                "<hh",
                frames,
                i * 4,
                int(max(-32767, min(32767, self.left[i] * scale))),
                int(max(-32767, min(32767, self.right[i] * scale))),
            )
        with wave.open(path, "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(self.sr)
            wf.writeframes(bytes(frames))
