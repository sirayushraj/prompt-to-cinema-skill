#!/usr/bin/env python3
"""
expand_brief.py - v5.0 True Film Director Auto-Blocking Expander (5B Model Friendly).

Directs 5 genuinely distinct camera setups, spatially consistent sidewalk walking,
multi-angle room coverage (desk -> panoramic rain window -> dramatic close-up),
and story-driven visual props ("Show, Don't Tell": bank_alert, missed_call, ninety_day_board).
"""

import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from character_kit import normalize_character

SHOT_ARC_PRESETS = [
    # Shot 1: Walking along the rainy sidewalk in 3/4 view (matched to parallax scroll!)
    {"scale": "WS",  "angle": "eye_level",  "move": "handheld_drift", "pose": ("walking", "walking"),    "facing": "three_quarter_right", "x": 0.42, "room_view": "desk",   "tin": "fade_from_black", "tout": "cross_dissolve", "mood": "melancholy_piano", "foley": ["rain", "footsteps"]},
    # Shot 2: Dimly lit room desk establishing shot + bank_alert visual prop
    {"scale": "MS",  "angle": "low_angle",  "move": "slow_push_in",   "pose": ("standing", "standing"),  "facing": "three_quarter_right", "x": 0.44, "room_view": "desk",   "tin": "cross_dissolve",  "tout": "hard_cut",       "mood": "melancholy_piano", "foley": ["rain"]},
    # Shot 3: Intimate panoramic rain-window profile shot (breaks desk monotony!) + missed_call prop
    {"scale": "MCU", "angle": "eye_level",  "move": "slow_push_in",   "pose": ("standing", "looking_up"),"facing": "profile_left",        "x": 0.42, "room_view": "window", "tin": "hard_cut",        "tout": "hard_cut",       "mood": "rising_tension",   "foley": ["heartbeat", "rain"]},
    # Shot 4: Dramatic tight desk close-up + 90-day animated board + Dutch tilt twist
    {"scale": "CU",  "angle": "dutch_tilt", "move": "impact_shake",   "pose": ("standing", "rising"),    "facing": "three_quarter_right", "x": 0.40, "room_view": "desk",   "tin": "hard_cut",        "tout": "dip_to_gold",    "mood": "twist_sting",      "foley": ["twist_riser", "impact_boom"]},
    # Shot 5: Golden sunrise city sidewalk wide shot + safe top-sky CTA
    {"scale": "WS",  "angle": "low_angle",  "move": "slow_pull_out",  "pose": ("walking", "standing"),   "facing": "three_quarter_right", "x": 0.46, "room_view": "desk",   "tin": "dip_to_gold",     "tout": "fade_to_black",  "mood": "epic_climax",      "foley": ["wind"]},
]

DEFAULT_APPEARANCES = [
    {"skin_hex": "#e2b898", "hair_hex": "#1d1b24", "outfit_primary_hex": "#2a3b4d", "outfit_accent_hex": "#d97736", "signature_prop": "none"},
    {"skin_hex": "#d8b498", "hair_hex": "#3b2c26", "outfit_primary_hex": "#3a3646", "outfit_accent_hex": "#f2c879", "signature_prop": "scarf"},
]


def _pick_setting_and_prop(beat_text: str, default_setting: str, idx: int, total: int):
    low = beat_text.lower()
    prop = "none"
    if any(k in low for k in ("bank", "savings", "failed", "money", "broke")):
        prop = "bank_alert"
    elif any(k in low for k in ("family", "mom", "parents", "9-to-5", "begged", "job")):
        prop = "missed_call"
    elif any(k in low for k in ("90 days", "purpose", "build", "real problem", "paycheck")):
        prop = "ninety_day_board"

    if any(k in low for k in ("room", "desk", "laptop", "startup", "bank", "90 days", "paycheck", "job", "family", "build")):
        return "quiet_room", prop
    if any(k in low for k in ("night", "walk", "city", "street", "stuck", "series")):
        return "rainy_city", prop
    if any(k in low for k in ("forest", "tree", "moss")):
        return "misty_forest", prop
    return ("rainy_city" if idx in (0, total - 1) else "quiet_room"), prop


def expand_brief(brief: dict) -> dict:
    title = brief.get("title", "Untitled Short")
    default_setting = brief.get("setting", "rainy_city")
    raw_chars = brief.get("characters", [{"name": "Founder", "gender": "male", "age": "young_adult"}])
    characters = [normalize_character(c, idx) for idx, c in enumerate(raw_chars[:4])]

    main_id = characters[0]["id"]
    beats = brief.get("beats", [])
    while len(beats) < 5:
        beats.append({"line": "", "emotion": "calm"})

    shots = []
    n = len(beats)
    for i, b in enumerate(beats):
        preset = SHOT_ARC_PRESETS[min(i, len(SHOT_ARC_PRESETS) - 1)]
        if i == n - 1:
            preset = SHOT_ARC_PRESETS[-1]
        is_twist = (i == n - 2) or bool(b.get("is_twist"))
        line_text = str(b.get("line", b.get("text", ""))).strip()
        words = len(line_text.split())
        dur = max(3.8, min(9.0, round(words / 2.3 + 1.3, 1))) if line_text else 3.5

        speaker_name = str(b.get("speaker", "")).lower()
        speaker_id = next((c["id"] for c in characters if c["name"].lower() == speaker_name or c["id"] == speaker_name), main_id)
        auto_set, auto_prop = _pick_setting_and_prop(line_text, default_setting, i, n)
        setting = b.get("setting") or auto_set
        story_prop = b.get("story_prop") or (auto_prop if i > 0 else "none")

        emo = b.get("emotion", "determination" if is_twist else ("joy" if i == n - 1 else "sorrow"))
        if emo not in ("neutral", "calm", "joy", "sorrow", "anger", "fear", "determination", "awe", "shock"):
            emo = "determination"
        pal = "golden_sunset" if i == n - 1 else ("crimson_tension" if is_twist else ("mystic_twilight" if setting == "quiet_room" else "rainy_melancholy"))
        weather = "clear_motes" if (setting == "quiet_room" or i == n - 1) else "rain"

        shots.append({
            "id": f"shot_{i + 1:02d}",
            "duration_sec": dur,
            "beat": b.get("visual", line_text or f"Beat {i + 1}"),
            "is_twist_moment": is_twist,
            "shot_scale": preset["scale"],
            "camera_angle": preset["angle"],
            "camera_move": preset["move"],
            "environment": {
                "setting": setting,
                "room_view": b.get("room_view", preset["room_view"]),
                "story_prop": story_prop,
                "weather": weather,
                "foreground_frame": "none",
                "micro_details": ["eye saccades", "living world motion", f"prop:{story_prop}"],
            },
            "lighting_palette": pal,
            "actors": [{
                "character_id": main_id, "x_norm": preset["x"], "y_norm": 0.80,
                "facing": preset["facing"], "emotion": emo,
                "pose_start": preset["pose"][0], "pose_end": preset["pose"][1],
            }],
            "dialogue": ([{"speaker_id": speaker_id, "text": line_text, "emotion": "intense" if is_twist else "warm", "offset_sec": 0.35}] if line_text else []),
            "transition_in": preset["tin"],
            "transition_out": preset["tout"],
            "audio_cue": {"music_mood": preset["mood"], "chord_root_midi": 48 + (i % 4) * 2, "foley": ["wind"] if setting == "quiet_room" else preset["foley"]},
            **({"board_card": b["board_card"]} if isinstance(b.get("board_card"), dict) else {}),
        })

    return {
        "meta": {
            "title": title, "logline": brief.get("logline", f"A directed 60fps short film titled {title}."),
            "fps": 60, "width": 1280, "height": 692, "palette": "rainy_melancholy",
            "render_tier": "python_ssaa", "allow_subtitles": True,
            "hook_overlay": brief.get("hook_overlay", ""), "cta_overlay": brief.get("cta_overlay", ""),
            "cinema_style": brief.get("cinema_style", "narrative"),
            "look": brief.get("look", "cork_evidence"),
        },
        "story_arc": {
            "hook": brief.get("hook", "Raw opening hook."), "conflict": brief.get("conflict", "Facing rock bottom."),
            "twist": brief.get("twist", "The 90-day turning point."), "resolution": brief.get("resolution", "Rising toward a new chapter."),
            "emotional_journey": ["melancholy", "tension", "determination", "awe", "catharsis"],
        },
        "characters": characters,
        "shots": shots,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Expand a 5B-friendly brief.json into a directed 60fps film.json.")
    parser.add_argument("brief_json")
    parser.add_argument("--output", default="film.json")
    args = parser.parse_args()
    brief = json.loads(Path(args.brief_json).read_text(encoding="utf-8"))
    film = expand_brief(brief)
    Path(args.output).write_text(json.dumps(film, indent=2), encoding="utf-8")
    print(f"Expanded brief -> {args.output} ({len(film['shots'])} shots, 60fps, multi-camera blocking + story props)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
