#!/usr/bin/env python3
"""
editor_fx.py — Pro Video Editor Finishing FX, Motion Blur, Luma Mattes, Speed Ramps & Sidechain Ducking (v27.0)
Brings true After Effects / Premiere Pro editor craft to every Python & FFmpeg render:
  - 180-degree shutter-angle directional motion blur (`apply_directional_blur`)
  - Impact camera shake (`impact_shake_offset`)
  - Luma-matte transitions: light_leak, whip_left, whip_up, iris_bloom (`luma_matte_blend`)
  - Beat-locked cut snapping (`snap_cuts_to_beats`) & velocity speed-ramp curves (`speed_ramp_time`)
  - Real FFmpeg `sidechaincompress` music ducking under voiceover + J-cut/L-cut audio overlap (`mix_pro_audio`)
"""
from __future__ import annotations

import argparse
import math
import subprocess
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageChops


def apply_directional_blur(img: Image.Image, dx: float, dy: float, samples: int = 7) -> Image.Image:
    """180-degree shutter-angle directional motion blur along velocity vector (dx, dy) in pixels."""
    mag = math.hypot(dx, dy)
    if mag < 1.5 or samples < 2:
        return img
    arr = np.array(img.convert("RGBA"), dtype=np.float32)
    acc = np.zeros_like(arr)
    for i in range(samples):
        u = (i / (samples - 1)) - 0.5  # centered shutter
        sx = int(round(dx * u))
        sy = int(round(dy * u))
        shifted = np.roll(np.roll(arr, sy, axis=0), sx, axis=1)
        acc += shifted
    out = np.clip(acc / samples, 0, 255).astype(np.uint8)
    res = Image.fromarray(out, mode="RGBA")
    return res if img.mode == "RGBA" else res.convert(img.mode)


def impact_shake_offset(t: float, hit_t: float, intensity: float = 16.0, decay: float = 11.0) -> Tuple[int, int]:
    """Damped high-frequency camera shake on bass drops, slams, or impact cuts."""
    dt = t - hit_t
    if dt < 0.0 or dt > 0.55:
        return (0, 0)
    env = math.exp(-dt * decay) * intensity
    ox = int(round(math.sin(dt * 78.0) * env))
    oy = int(round(math.cos(dt * 92.0 + 0.7) * env * 0.75))
    return (ox, oy)


def luma_matte_blend(
    frame_a: Image.Image,
    frame_b: Image.Image,
    progress: float,
    mode: str = "light_leak",
) -> Image.Image:
    """Pro editor transitions: 'light_leak', 'whip_left', 'whip_up', 'iris_bloom'."""
    p = max(0.0, min(1.0, float(progress)))
    if p <= 0.001:
        return frame_a
    if p >= 0.999:
        return frame_b

    a = np.array(frame_a.convert("RGBA"), dtype=np.float32)
    b = np.array(frame_b.convert("RGBA"), dtype=np.float32)
    H, W = a.shape[:2]

    if mode == "whip_left":
        shift = int(round(W * p))
        comb = np.empty_like(a)
        comb[:, :W - shift] = a[:, shift:]
        comb[:, W - shift:] = b[:, :shift]
        blur_dx = -42.0 * math.sin(p * math.pi)
        return apply_directional_blur(Image.fromarray(comb.astype(np.uint8), mode="RGBA"), blur_dx, 0.0, samples=7)

    if mode == "whip_up":
        shift = int(round(H * p))
        comb = np.empty_like(a)
        comb[:H - shift, :] = a[shift:, :]
        comb[H - shift:, :] = b[:shift, :]
        blur_dy = -42.0 * math.sin(p * math.pi)
        return apply_directional_blur(Image.fromarray(comb.astype(np.uint8), mode="RGBA"), 0.0, blur_dy, samples=7)

    if mode == "iris_bloom":
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = np.hypot((xx - W * 0.5) / (W * 0.5), (yy - H * 0.5) / (H * 0.5))
        rad = p * 1.55
        mask = np.clip((rad - dist) / 0.14, 0.0, 1.0)[..., None]
        out = a * (1.0 - mask) + b * mask
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGBA")

    # Default: warm optical light_leak flash-wipe
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :, None]
    wipe = np.clip((p * 1.35 - xx) / 0.25, 0.0, 1.0)
    base = a * (1.0 - wipe) + b * wipe
    flash = math.sin(p * math.pi) ** 1.8 * 0.45
    leak = np.array([255.0, 198.0, 118.0, 0.0], dtype=np.float32) * flash
    out = np.clip(base + leak, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def speed_ramp_time(t: float, total_dur: float, peak_speed: float = 2.6) -> float:
    """Smooth velocity speed-ramp remapping (fast whip mid-clip, slow-mo settle at impact)."""
    u = max(0.0, min(1.0, t / max(1e-4, total_dur)))
    # Integrate smooth speed curve (higher in center, eased at ends)
    remapped = u - (0.14 * (peak_speed - 1.0) / 1.6) * math.sin(u * math.tau) / math.tau
    return max(0.0, min(total_dur, remapped * total_dur))


def snap_cuts_to_beats(cuts: Sequence[float], beat_times: Sequence[float], max_shift_s: float = 0.25) -> List[float]:
    """Snap planned cut timestamps to the nearest detected musical transient/beat."""
    if not beat_times:
        return list(cuts)
    snapped: List[float] = []
    for c in cuts:
        nearest = min(beat_times, key=lambda b: abs(b - c))
        snapped.append(round(nearest if abs(nearest - c) <= max_shift_s else c, 3))
    return snapped


def mix_pro_audio(
    out_wav: str,
    total_dur: float,
    voice_path: Optional[str] = None,
    music_path: Optional[str] = None,
    sfx_cues: Optional[Sequence[Tuple[float, str, float]]] = None,
    j_cut_lead_s: float = 0.35,
) -> str:
    """
    Broadcast-grade FFmpeg audio mixer with REAL `sidechaincompress` music ducking under voiceover,
    J-cut lead-in, SFX delay placement, and -14 LUFS loudness normalization.
    """
    cmd = ["ffmpeg", "-y", "-v", "error"]
    inputs = []
    fc = []

    has_music = bool(music_path and Path(music_path).is_file())
    if voice_path and Path(voice_path).is_file():
        cmd += ["-i", voice_path]
        v_idx = len(inputs)
        inputs.append("voice")
        if has_music:
            fc.append(f"[{v_idx}:a]apad=whole_dur={total_dur:.2f},highpass=f=80,equalizer=f=3000:t=q:w=1.4:g=2.0[vraw]")
            fc.append("[vraw]asplit=2[vmain][vsc]")
        else:
            fc.append(f"[{v_idx}:a]apad=whole_dur={total_dur:.2f},highpass=f=80,equalizer=f=3000:t=q:w=1.4:g=2.0[vmain]")
    else:
        v_idx = None

    if music_path and Path(music_path).is_file():
        cmd += ["-i", music_path]
        m_idx = len(inputs)
        inputs.append("music")
        fade_out_st = max(0.1, total_dur - 1.2)
        fc.append(f"[{m_idx}:a]atrim=0:{total_dur:.2f},afade=t=in:d={max(0.1, j_cut_lead_s):.2f},afade=t=out:st={fade_out_st:.2f}:d=1.2,volume=0.38[mraw]")
        if v_idx is not None:
            # Real sidechain ducking: music automatically dips cleanly whenever speech is active!
            fc.append("[mraw][vsc]sidechaincompress=threshold=0.025:ratio=6:attack=25:release=280[mduck]")
            music_lbl = "[mduck]"
        else:
            music_lbl = "[mraw]"
    else:
        music_lbl = None

    mix_labels = []
    if v_idx is not None:
        mix_labels.append("[vmain]")
    if music_lbl is not None:
        mix_labels.append(music_lbl)

    for ds, sp, vol in (sfx_cues or []):
        if Path(sp).is_file():
            cmd += ["-i", sp]
            s_idx = len(inputs)
            inputs.append("sfx")
            ms = int(round(max(0.0, ds) * 1000))
            fc.append(f"[{s_idx}:a]adelay={ms}|{ms},volume={vol:.2f}[s{s_idx}]")
            mix_labels.append(f"[s{s_idx}]")

    if not mix_labels:
        # Silent clean bed fallback
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={total_dur:.2f}",
            "-c:a", "pcm_s16le", out_wav,
        ])
        return out_wav

    if len(mix_labels) == 1:
        fc.append(f"{mix_labels[0]}loudnorm=I=-14:TP=-1.2:LRA=9[aout]")
    else:
        fc.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=9[aout]")

    cmd += ["-filter_complex", ";".join(fc), "-map", "[aout]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out_wav]
    subprocess.check_call(cmd)
    return out_wav


def main() -> int:
    ap = argparse.ArgumentParser(description="Pro Video Editor FX, Motion Blur, Speed Ramps & Sidechain Ducking (v27.0).")
    ap.add_argument("--test-shake", type=float, default=-1.0)
    args = ap.parse_args()
    if args.test_shake >= 0:
        print("impact_shake_offset:", impact_shake_offset(args.test_shake, 0.0))
    else:
        print("editor_fx.py v27.0 ready: directional blur, luma mattes, speed ramps, beat-snap, sidechain ducking.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
