# Pro Editor Suite — The 7 Finishing Superpowers (v27.0)

This suite bridges the gap between generative scripts and a $1,000+ human Premiere Pro / After Effects edit across **every studio mode** (`/cinema`, `/reel`, `/edit`, `/stickman`, `/factory`).

## 1. Non-Destructive Multi-Track Timeline (`scripts/timeline_engine.py`)
- Declarative `timeline.json` with separate `video`, `audio_voice`, `audio_music`, and `audio_sfx` tracks.
- **Content-Hashed Scene Cache (`cache/<sha256>.mp4`)** + **`--patch`**: apply Director's Notes (`{"set_grade": "kodak_2383", "trim": {"scene_2": -0.5}, "retitle": {"scene_1": "NEW HOOK"}, "sfx_gain_mult": 0.8}`) and re-render **only** the modified scenes in seconds.

## 2. Motion Blur, Whip-Pans, Luma Mattes & Impact Shake (`scripts/editor_fx.py`)
- `apply_directional_blur(img, dx, dy, samples=7)` — 180-degree shutter-angle directional blur during fast moves.
- `luma_matte_blend(frame_a, frame_b, p, mode='light_leak'|'whip_left'|'whip_up'|'iris_bloom')` — smooth editor wipes.
- `impact_shake_offset(t, hit_t, intensity)` — damped camera shake on impacts and bass drops.

## 3. Beat-Locked Cuts & Velocity Speed Ramps (`scripts/editor_fx.py` + `scripts/beat_sync.py`)
- `snap_cuts_to_beats(cuts, beat_times)` snaps cuts directly onto detected musical transients.
- `speed_ramp_time(t, total_dur, peak_speed=2.6)` remaps motion velocity smoothly into slow-mo impact landings.

## 4. Automatic Face/Subject Framing & Eye Match-Cuts (`scripts/smart_frame.py`)
- `detect_focal_box(img)` locates faces (OpenCV Haar cascade) or foreground products/subjects (zero-dep NumPy saliency fallback).
- `smart_crop_to_aspect(img, w, h)` removes dead studio headroom and locks foreheads/eyes cleanly into 9:16, 16:9, or 1:1.
- `compute_match_cut_offset(img_a, img_b)` aligns eye-lines or product centers across consecutive shots.

## 5. Unified Cinema Color Grading, Halation & `.cube` 3D LUTs (`scripts/color_grade.py`)
- 6 pro cinema grades: `kodak_2383`, `apple_studio`, `warm_editorial`, `silver_mono`, `midnight_teal`, `luxury_gold`.
- `grade_frame(img, grade, halation=True)` for Python frames, and `ffmpeg_lut_filter(grade)` generating real Adobe/DaVinci `.cube` 3D LUTs for FFmpeg video pipelines.

## 6. Raw Audio-to-Video Auto-Director & Real Sidechain Ducking (`scripts/timeline_engine.py` + `scripts/editor_fx.py`)
- Pass `--from-audio raw.mp3` (with zero script!) to auto-detect speech pauses, snap cuts to beats, place real studio MP3 SFX from `sound-effects/`, and duck background music cleanly under speech via FFmpeg `sidechaincompress` + `-14 LUFS`.
