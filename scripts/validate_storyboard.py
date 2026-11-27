#!/usr/bin/env python3
"""
validate_storyboard.py - Schema & Cinema-Grammar Linter for Prompt-to-Cinema v2.0.

Enforces structural validity AND filmmaking quality rules so even compact 7B/8B
open-weight models cannot emit flat talking-head slideshows, repeated camera angles,
missing voices, or mismatched timelines.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


def lint_cinema_grammar(film: dict) -> Tuple[List[str], List[str]]:
    """Return (errors, warnings) enforcing professional film direction."""
    errors: List[str] = []
    warnings: List[str] = []

    meta = film.get("meta", {})
    shots = film.get("shots", [])
    characters = film.get("characters", [])
    char_ids = {c["id"] for c in characters if "id" in c}

    # 1. Zero AI image policy check
    if meta.get("render_tier") not in ("auto", "webgl_toon", "python_ssaa"):
        errors.append("meta.render_tier must be one of 'auto', 'webgl_toon', or 'python_ssaa' (AI image generation is strictly forbidden).")

    # 2. Shot count & duration bounds
    if len(shots) < 5:
        errors.append(f"Too few shots ({len(shots)}). A cinematic short needs at least 5 distinct shots.")
    total_dur = sum(float(s.get("duration_sec", 0)) for s in shots)
    if total_dur < 15.0:
        errors.append(f"Total duration {total_dur:.1f}s is too short (<15s) for a full narrative arc.")
    if total_dur > 180.0:
        warnings.append(f"Total duration {total_dur:.1f}s exceeds 3 minutes; HTML file size will be large.")

    # 3. Camera scale & angle diversity (prevents static slideshow like v1 master.mp4)
    scales = [s.get("shot_scale") for s in shots]
    angles = [s.get("camera_angle") for s in shots]
    unique_scales = set(scales)
    unique_angles = set(angles)
    if len(unique_scales) < 3:
        errors.append(
            f"Only {len(unique_scales)} unique shot_scale values ({sorted(unique_scales)}). "
            "Use at least 3 scales (e.g. EWS, WS, MS, CU, ECU) for visual rhythm."
        )
    if len(unique_angles) < 2:
        errors.append(
            f"Only {len(unique_angles)} unique camera_angle value ({sorted(unique_angles)}). "
            "Break monotony with low_angle, high_angle, birds_eye, or over_shoulder."
        )

    consecutive_same = 0
    for i in range(1, len(shots)):
        prev, curr = shots[i - 1], shots[i]
        if prev.get("shot_scale") == curr.get("shot_scale") and prev.get("camera_angle") == curr.get("camera_angle"):
            consecutive_same += 1
            errors.append(
                f"Consecutive identical framing on {prev.get('id')} -> {curr.get('id')} "
                f"({curr.get('shot_scale')} / {curr.get('camera_angle')}). Vary scale or angle on every cut."
            )

    # 4. Hard cuts required for cinematic pacing (not all dissolves)
    hard_cuts = sum(1 for s in shots[1:] if s.get("transition_in") == "hard_cut")
    if len(shots) >= 5 and hard_cuts < 2:
        errors.append(
            f"Only {hard_cuts} hard cuts across {len(shots)} shots. Use hard_cut on at least 2 transitions "
            "to create real editing rhythm instead of slow slideshow dissolves."
        )

    # 5. Twist / emotional progression check
    emotions = set()
    has_twist = False
    dialogue_count = 0
    for s in shots:
        if s.get("is_twist_moment"):
            has_twist = True
        for a in s.get("actors", []):
            cid = a.get("character_id")
            if cid not in char_ids:
                errors.append(f"{s.get('id')}: actor references unknown character_id '{cid}'.")
            emotions.add(a.get("emotion"))
        for d in s.get("dialogue", []):
            dialogue_count += 1
            sid = d.get("speaker_id")
            if sid not in char_ids:
                errors.append(f"{s.get('id')}: dialogue references unknown speaker_id '{sid}'.")
            # Check speaking time fits shot duration
            words = len(d.get("text", "").split())
            est_sec = words / 2.3
            if est_sec + float(d.get("offset_sec", 0.0)) > float(s.get("duration_sec", 0.0)) + 0.8:
                warnings.append(
                    f"{s.get('id')}: dialogue ({words} words, ~{est_sec:.1f}s) may overrun shot duration ({s.get('duration_sec')}s)."
                )

    if not has_twist:
        warnings.append("No shot marked with is_twist_moment=true; consider flagging your key reversal beat for lighting/audio impact.")
    if len(emotions) < 2 and any(s.get("actors") for s in shots):
        errors.append(f"Characters only show {len(emotions)} emotion(s) ({sorted(emotions)}). Show an emotional shift across the film.")
    if dialogue_count == 0:
        warnings.append("No dialogue or narration lines defined; film will have music + Foley only.")

    # 6. Check opening & closing transitions
    if shots and shots[0].get("transition_in") == "hard_cut":
        warnings.append("Shot 01 uses hard_cut; fade_from_black is usually smoother for opening.")
    if shots and shots[-1].get("transition_out") != "fade_to_black":
        warnings.append("Final shot should typically end with fade_to_black.")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate film.json against schema and cinema grammar.")
    parser.add_argument("film_json", help="Path to film.json storyboard")
    parser.add_argument("--schema", default="", help="Optional path to film.schema.json")
    args = parser.parse_args()

    film_path = Path(args.film_json)
    if not film_path.is_file():
        print(f"ERROR: file not found: {film_path}", file=sys.stderr)
        return 1

    try:
        film = json.loads(film_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: invalid JSON: {exc}", file=sys.stderr)
        return 1

    schema_path = Path(args.schema) if args.schema else (Path(__file__).resolve().parent.parent / "schemas" / "film.schema.json")
    if HAS_JSONSCHEMA and schema_path.is_file():
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        validator = jsonschema.Draft202012Validator(schema)
        schema_errs = sorted(validator.iter_errors(film), key=lambda e: list(e.path))
        if schema_errs:
            print("SCHEMA VALIDATION FAILED:", file=sys.stderr)
            for err in schema_errs[:12]:
                loc = ".".join(str(p) for p in err.path) or "<root>"
                print(f"  - [{loc}] {err.message}", file=sys.stderr)
            return 2

    errors, warnings = lint_cinema_grammar(film)
    for w in warnings:
        print(f"WARNING: {w}")
    if errors:
        print("CINEMA GRAMMAR LINT FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 3

    shots = film["shots"]
    total_dur = sum(float(s["duration_sec"]) for s in shots)
    fps = film["meta"].get("fps", 60)
    print(
        f"VALID: '{film['meta']['title']}' | {len(shots)} shots | {total_dur:.1f}s @ {fps}fps "
        f"({int(round(total_dur * fps))} frames) | {len(film['characters'])} characters"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
