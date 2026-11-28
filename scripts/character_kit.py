#!/usr/bin/env python3
"""
character_kit.py - Universal Shared-Skeleton Character Kit & Mistake-Proof Verifier (v13.0).

Infuses the core architecture of tinhthanh/character-skill-build across ALL 3 Prompt-to-Cinema
studio modes (/cinema, /reel, /edit) so EVERY AI model (5B open-weight through frontier) builds
anatomically consistent, mistake-free characters with zero freehand drawing and zero AI images:

  - Shared-Skeleton Presets (pick names, never guess coordinates):
      * 6 Body Presets: child | teen | adult | tall | stocky | elder (head ratio, torso_width, stoop)
      * 11 Hairstyles: short_crop | swept | bob | ponytail | curly | spiky | long_wave | bun | buzz | bald | side_part
      * 9 Outfits: hoodie | suit | tee | shirt | coat | dress | scrubs | apron | tunic
      * Accessories: glasses, beard, wrinkles, scarf
      * Held Items (held_item_l / held_item_r): none | phone | cup | clipboard | book | briefcase | mic
        -> Smart Free-Hand Auto-Switch: one-handed gestures automatically use the free hand!
      * Companion Pets: dog | cat (wag, bark, beg, meow, stretch, idle)
      * 9 Mood Expressions: neutral | calm | happy | laughing | worried | sad | angry | surprised | determined
  - Action Registry Collision Guard (prevents duplicate/conflicting action definitions)
  - Spectral WAV-to-Mouth-Cue Extractor (built-in fallback when Rhubarb is absent)
  - Automated Character x Action Audit (--check) integrated into validate_storyboard.py
  - Visual 2x4 Character Pose & Turnaround Sheet Generator (--sheet) verifying both
    /cinema (human_art.py) and /reel (pixel_avatar.py) twins before full film render.
"""

import argparse
import json
import math
import re
import sys
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from studio_characters import STUDIO_CAST_PRESETS, draw_studio_character

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

BODY_PRESETS: Dict[str, dict] = {
    "child":  {"height_scale": 0.68, "torso_width": 0.86, "head_scale": 1.18, "stoop": 0.00},
    "teen":   {"height_scale": 0.90, "torso_width": 0.92, "head_scale": 1.04, "stoop": 0.00},
    "adult":  {"height_scale": 1.00, "torso_width": 1.00, "head_scale": 1.00, "stoop": 0.00},
    "tall":   {"height_scale": 1.10, "torso_width": 0.96, "head_scale": 0.95, "stoop": 0.00},
    "stocky": {"height_scale": 0.96, "torso_width": 1.22, "head_scale": 1.00, "stoop": 0.02},
    "elder":  {"height_scale": 0.94, "torso_width": 0.96, "head_scale": 1.00, "stoop": 0.14},
}

HAIRSTYLES = (
    "short_crop", "swept", "bob", "ponytail", "curly",
    "spiky", "long_wave", "bun", "buzz", "bald", "side_part", "pigtails",
)

OUTFITS = (
    "hoodie", "suit", "tee", "shirt", "coat",
    "dress", "scrubs", "apron", "tunic", "cardigan", "blouse_skirt",
)

HELD_ITEMS = ("none", "phone", "cup", "clipboard", "book", "briefcase", "mic")

MOOD_EXPRESSIONS = (
    "neutral", "calm", "happy", "laughing", "worried",
    "sad", "angry", "surprised", "determined",
)

PET_SPECIES = ("dog", "cat", "shiba")
PET_ACTIONS = {
    "dog": ("idle", "sit", "wag", "bark", "beg", "walk"),
    "cat": ("idle", "sit", "meow", "stretch", "hiss", "walk"),
}

# Action Registry with collision guard (inspired by character-skill-build's mix guard)
_ACTION_REGISTRY: Dict[str, dict] = {}


def register_action(name: str, group: str, hands_needed: int = 0) -> None:
    if name in _ACTION_REGISTRY:
        raise ValueError(f"Action collision detected: '{name}' is already registered in group '{_ACTION_REGISTRY[name]['group']}'")
    _ACTION_REGISTRY[name] = {"group": group, "hands_needed": hands_needed}


for _act, _grp, _h in [
    ("idle", "basic", 0), ("standing", "stance", 0), ("sitting", "stance", 0),
    ("walking", "motion", 0), ("rising", "motion", 0), ("looking_up", "basic", 0),
    ("wave", "gestures", 1), ("point_up", "gestures", 1), ("open_palm", "gestures", 1),
    ("chin_think", "gestures", 1), ("peace_sign", "gestures", 1),
    ("hands_on_head", "gestures", 2), ("celebrate", "presenter", 2), ("cheer", "presenter", 2),
]:
    register_action(_act, _grp, _h)


def _valid_hex(val: Optional[str], fallback: str) -> str:
    if isinstance(val, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", val.strip()):
        return val.strip()
    return fallback


def resolve_gesture_hand(char_dna: dict, action: str) -> str:
    """Smart Free-Hand Auto-Switch: if one hand holds an item, route 1-handed gestures to the free hand."""
    app = char_dna.get("appearance", {})
    left_item = app.get("held_item_l", "none")
    right_item = app.get("held_item_r", "none")
    info = _ACTION_REGISTRY.get(action, {"hands_needed": 0})
    if info["hands_needed"] == 1:
        if right_item != "none" and left_item == "none":
            return "left"
        if left_item != "none" and right_item == "none":
            return "right"
        if left_item != "none" and right_item != "none":
            return "head_nod_fallback"
        return "right"
    if info["hands_needed"] == 2:
        return "both"
    return "none"


def normalize_character(spec: dict, idx: int = 0) -> dict:
    """Turn any minimal 5B-model character spec into a canonical, mistake-proof Character DNA dict."""
    preset_key = str(spec.get("preset", "")).lower().strip()
    if preset_key in STUDIO_CAST_PRESETS:
        merged = dict(STUDIO_CAST_PRESETS[preset_key])
        merged.update(spec)
        spec = merged
    name = str(spec.get("name", f"Character {idx + 1}")).strip() or f"Character {idx + 1}"
    cid = spec.get("id") or ("".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_") or f"char_{idx}")
    gender = str(spec.get("gender", spec.get("voice", {}).get("gender", "male"))).lower()
    if gender not in ("male", "female", "neutral"):
        gender = "male"
    age = str(spec.get("age", spec.get("voice", {}).get("age", "young_adult"))).lower()

    # Map age -> default body preset if not explicitly given
    default_body = "child" if age == "child" else ("elder" if age == "elder" else ("teen" if age == "teen" else "adult"))
    body_preset = str(spec.get("body_preset", spec.get("body", default_body))).lower()
    if body_preset not in BODY_PRESETS:
        body_preset = default_body
    body_metrics = dict(BODY_PRESETS[body_preset])

    raw_app = spec.get("appearance", {}) if isinstance(spec.get("appearance"), dict) else {}
    default_hair = "ponytail" if gender == "female" else "curly"
    hairstyle = str(spec.get("hairstyle", raw_app.get("hairstyle", default_hair))).lower()
    if hairstyle not in HAIRSTYLES:
        hairstyle = default_hair

    outfit = str(spec.get("outfit", raw_app.get("outfit", "hoodie"))).lower()
    if outfit not in OUTFITS:
        outfit = "hoodie"

    held_l = str(spec.get("held_item_l", raw_app.get("held_item_l", "none"))).lower()
    held_r = str(spec.get("held_item_r", raw_app.get("held_item_r", "none"))).lower()
    if held_l not in HELD_ITEMS:
        held_l = "none"
    if held_r not in HELD_ITEMS:
        held_r = "none"

    palette_defaults = [
        ("#e2b898", "#1d1b24", "#2a3b4d", "#d97736"),
        ("#d8b498", "#3b2c26", "#3a3646", "#f2c879"),
        ("#c99672", "#16141a", "#1f4e5f", "#f5b700"),
        ("#ecc6a8", "#5a3825", "#4a2c40", "#58d68d"),
    ]
    d_skin, d_hair, d_pri, d_acc = palette_defaults[idx % len(palette_defaults)]

    appearance = {
        "skin_hex": _valid_hex(spec.get("skin_hex", raw_app.get("skin_hex")), d_skin),
        "hair_hex": _valid_hex(spec.get("hair_hex", raw_app.get("hair_hex")), d_hair),
        "outfit_primary_hex": _valid_hex(spec.get("outfit_primary_hex", raw_app.get("outfit_primary_hex")), d_pri),
        "outfit_accent_hex": _valid_hex(spec.get("outfit_accent_hex", raw_app.get("outfit_accent_hex")), d_acc),
        "body_preset": body_preset,
        "body_metrics": body_metrics,
        "hairstyle": hairstyle,
        "outfit": outfit,
        "glasses": bool(spec.get("glasses", raw_app.get("glasses", False))),
        "beard": bool(spec.get("beard", raw_app.get("beard", False))),
        "wrinkles": bool(spec.get("wrinkles", raw_app.get("wrinkles", age == "elder"))),
        "held_item_l": held_l,
        "held_item_r": held_r,
        "signature_prop": str(spec.get("signature_prop", raw_app.get("signature_prop", "none"))),
        "pants_hex": _valid_hex(spec.get("pants_hex", raw_app.get("pants_hex")), "#364152"),
        "mustache": bool(spec.get("mustache", raw_app.get("mustache", False))),
        "surgical_cap": bool(spec.get("surgical_cap", raw_app.get("surgical_cap", False))),
        "stethoscope": bool(spec.get("stethoscope", raw_app.get("stethoscope", False))),
    }

    voice_in = spec.get("voice", {}) if isinstance(spec.get("voice"), dict) else {}
    voice = {
        "gender": gender,
        "age": age,
        "tone": str(voice_in.get("tone", spec.get("tone", "intense"))),
        "pitch_shift": float(voice_in.get("pitch_shift", 0.4 if gender == "female" else -0.4)),
        "speaking_rate": float(voice_in.get("speaking_rate", 1.0)),
    }

    pet_species = str(spec.get("species", "")).lower()
    archetype = spec.get("archetype") or (
        "narrator_only" if spec.get("role") == "narrator"
        else (f"pet_{pet_species}" if pet_species in PET_SPECIES else "human_adult")
    )

    return {
        "id": cid,
        "name": name,
        "archetype": archetype,
        "voice": voice,
        "appearance": appearance,
    }


def extract_mouth_cues_from_wav(wav_path: str, step_sec: float = 0.04) -> List[dict]:
    """Spectral/RMS voice-to-mouth cue extractor (built-in fallback when Rhubarb is not installed)."""
    p = Path(wav_path)
    if not p.is_file():
        return []
    with wave.open(str(p), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw != 2 or not raw:
        return []
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        samples = samples.reshape(-1, nch).mean(axis=1)
    hop = max(1, int(sr * step_sec))
    cues: List[dict] = []
    for i in range(0, len(samples), hop):
        chunk = samples[i : i + hop]
        rms = float(np.sqrt(np.mean(chunk * chunk))) if chunk.size else 0.0
        # Map RMS energy to 4 mouth shapes (X=closed, B=small, C=medium, D=wide)
        if rms < 0.015:
            shape, open_amt = "X", 0.0
        elif rms < 0.055:
            shape, open_amt = "B", 0.35
        elif rms < 0.13:
            shape, open_amt = "C", 0.68
        else:
            shape, open_amt = "D", 1.0
        cues.append({"t": round(i / float(sr), 3), "shape": shape, "open": open_amt})
    return cues


def audit_film_characters(film: dict) -> Tuple[List[str], List[str]]:
    """Mistake-proof character consistency & action audit for validate_storyboard.py."""
    errors: List[str] = []
    warnings: List[str] = []
    chars = film.get("characters", [])
    by_id: Dict[str, dict] = {}
    for c in chars:
        cid = c.get("id", "")
        if not cid:
            errors.append("Character entry is missing required 'id'.")
            continue
        if cid in by_id:
            errors.append(f"Duplicate character id '{cid}'.")
            continue
        by_id[cid] = c
        app = c.get("appearance", {})
        for k in ("skin_hex", "hair_hex", "outfit_primary_hex", "outfit_accent_hex"):
            if k in app and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(app[k]).strip()):
                errors.append(f"Character '{cid}' has invalid hex color for {k}: '{app[k]}'.")
        bp = app.get("body_preset")
        if bp and bp not in BODY_PRESETS:
            warnings.append(f"Character '{cid}' uses unknown body_preset '{bp}' (valid: {', '.join(BODY_PRESETS)}).")
        hs = app.get("hairstyle")
        if hs and hs not in HAIRSTYLES:
            warnings.append(f"Character '{cid}' uses unknown hairstyle '{hs}'.")
        hl, hr = app.get("held_item_l", "none"), app.get("held_item_r", "none")
        if hl != "none" and hr != "none":
            warnings.append(f"Character '{cid}' holds items in BOTH hands ({hl}, {hr}); one-handed gestures will fall back to head nods.")

    # Verify actor references & check held-item hand conflicts across shots
    for sh in film.get("shots", []):
        for act in sh.get("actors", []):
            cid = act.get("character_id")
            if cid in by_id:
                pose = act.get("pose_start", "standing")
                hand = resolve_gesture_hand(by_id[cid], pose)
                if hand == "head_nod_fallback":
                    warnings.append(f"{sh.get('id')}: '{cid}' attempts '{pose}' with both hands occupied; auto-routed to head nod.")
    return errors, warnings


def render_character_sheet(char_dna: dict, out_png: str) -> Path:
    """Render a 2x4 visual Character Verification Sheet (/cinema poses + /reel pixel avatar twin)."""
    from cinema_engine import CharacterRig, PALETTES  # noqa: E402
    from pixel_avatar import render_pixel_avatar  # noqa: E402

    cell_w, cell_h = 320, 360
    cols, rows = 4, 2
    sheet = Image.new("RGB", (cell_w * cols, cell_h * rows + 72), (22, 26, 34))
    draw = ImageDraw.Draw(sheet)

    try:
        f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
        f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        f_title = f_lbl = f_sub = ImageFont.load_default()

    app = char_dna["appearance"]
    header_txt = (
        f"CHARACTER SHEET · {char_dna['name'].upper()}  |  "
        f"body={app.get('body_preset','adult')} · hair={app.get('hairstyle','curly')} · "
        f"outfit={app.get('outfit','hoodie')} · free_hand(wave)={resolve_gesture_hand(char_dna, 'wave')}"
    )
    draw.text((24, 22), header_txt, fill=(245, 247, 250), font=f_title)

    rig = CharacterRig(char_dna)
    cinema_cells = [
        ("1. FRONT · NEUTRAL", "front", "standing", "neutral"),
        ("2. 3/4 RIGHT · WALK", "three_quarter_right", "walking", "determination"),
        ("3. SIDE PROFILE · CALM", "profile_left", "standing", "calm"),
        ("4. 3/4 · RISING JOY", "three_quarter_right", "rising", "joy"),
        ("5. CLOSE-UP · SORROW", "front", "standing", "sorrow"),
        ("6. CLOSE-UP · DETERMINATION", "three_quarter_right", "looking_up", "determination"),
    ]

    for idx, (label, facing, pose, emo) in enumerate(cinema_cells):
        c, r = idx % cols, idx // cols
        x0, y0 = c * cell_w, 72 + r * cell_h
        cell = Image.new("RGBA", (cell_w, cell_h), (32, 38, 48, 255))
        cd = ImageDraw.Draw(cell)
        cd.rectangle([0, cell_h - 46, cell_w, cell_h], fill=(18, 22, 30, 255))
        cd.rectangle([2, 2, cell_w - 3, cell_h - 3], outline=(62, 74, 92, 255), width=2)
        scale_h = 240 if idx < 4 else 330
        base_y = cell_h - 56 if idx < 4 else cell_h + 45
        rig.draw(cell, (cell_w // 2, base_y), scale_h, PALETTES["mystic_twilight"], time_sec=idx * 0.6, progress=0.5, facing=facing, emotion=emo, pose_start=pose, pose_end=pose, mouth_open=(0.5 if idx == 3 else 0.0))
        sheet.paste(cell.convert("RGB"), (x0, y0))
        draw.text((x0 + 14, y0 + cell_h - 32), label, fill=(242, 200, 121), font=f_lbl)

    # Cells 7 & 8: /reel Pixel Avatar Twin (point_up + celebrate) verifying cross-mode consistency!
    pixel_cells = [
        (6, "7. /REEL TWIN · POINT_UP", "point_up", "determined"),
        (7, "8. /REEL TWIN · CELEBRATE", "celebrate", "happy"),
    ]
    for idx, label, gesture, mood in pixel_cells:
        c, r = idx % cols, idx // cols
        x0, y0 = c * cell_w, 72 + r * cell_h
        cell = Image.new("RGBA", (cell_w, cell_h), (244, 240, 232, 255))
        cd = ImageDraw.Draw(cell)
        cd.rectangle([0, cell_h - 46, cell_w, cell_h], fill=(18, 22, 30, 255))
        cd.rectangle([2, 2, cell_w - 3, cell_h - 3], outline=(62, 74, 92, 255), width=2)
        av = render_pixel_avatar(
            char_dna,
            emotion="joy" if mood == "happy" else "determination",
            gesture=gesture,
            time_sec=idx * 0.4,
            mouth_open=0.6 if idx == 6 else 0.2,
            target_px=260,
        )
        cell.alpha_composite(av, ((cell_w - av.width) // 2, 28))
        sheet.paste(cell.convert("RGB"), (x0, y0))
        draw.text((x0 + 14, y0 + cell_h - 32), label, fill=(110, 243, 168), font=f_lbl)

    out_p = Path(out_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_p, quality=92)
    return out_p



def render_cast_gallery(out_png: str) -> Path:
    """Render the full 4x4 16-Character Studio Cast Gallery (humans + pets)."""
    cell_w, cell_h = 280, 310
    cols, rows = 4, 4
    gal = Image.new("RGBA", (cell_w * cols, cell_h * rows + 64), (24, 46, 62, 255))
    draw = ImageDraw.Draw(gal)
    try:
        f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        f_title = f_lbl = ImageFont.load_default()
    draw.text((cell_w * cols // 2, 32), "PROMPT-TO-CINEMA v14.0 · STUDIO 2D CHARACTER & PET CAST GALLERY", fill=(232, 240, 248, 255), font=f_title, anchor="mm")
    for idx, (key, raw_spec) in enumerate(list(STUDIO_CAST_PRESETS.items())[:16]):
        c, r = idx % cols, idx // cols
        x0, y0 = c * cell_w, 64 + r * cell_h
        dna = normalize_character(raw_spec, idx)
        draw_studio_character(gal, dna, (x0 + cell_w * 0.5, y0 + cell_h - 52), scale_px=225, time_sec=0.2, facing="front", emotion="happy", pose="standing")
        draw.text((x0 + cell_w // 2, y0 + cell_h - 24), key, fill=(198, 214, 228, 255), font=f_lbl, anchor="mm")
    out_p = Path(out_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    gal.convert("RGB").save(out_p, quality=94)
    return out_p

def main() -> int:
    parser = argparse.ArgumentParser(description="Universal Shared-Skeleton Character Kit & Verifier (v13.0).")
    parser.add_argument("--film", help="Path to film.json to audit or render character sheet from")
    parser.add_argument("--spec", help="Inline JSON string or path to a single character JSON spec")
    parser.add_argument("--check", action="store_true", help="Run automated character x action consistency audit")
    parser.add_argument("--sheet", help="Output path for 2x4 visual character verification sheet PNG")
    parser.add_argument("--gallery", help="Output path for 4x4 16-character Studio Cast Gallery PNG")
    parser.add_argument("--cues", help="Path to WAV audio file to extract spectral mouth cues JSON")
    args = parser.parse_args()

    if args.gallery:
        out_p = render_cast_gallery(args.gallery)
        print(f'Studio Cast Gallery saved: {out_p}')
        return 0

    if args.cues:
        cues = extract_mouth_cues_from_wav(args.cues)
        print(json.dumps({"wav": args.cues, "cue_count": len(cues), "sample": cues[:10]}, indent=2))
        return 0

    if args.film:
        film = json.loads(Path(args.film).read_text(encoding="utf-8"))
        if args.check:
            errs, warns = audit_film_characters(film)
            for w in warns:
                print(f"CHAR WARNING: {w}")
            if errs:
                for e in errs:
                    print(f"CHAR ERROR: {e}", file=sys.stderr)
                return 2
            print(f"CHAR AUDIT [PASS]: {len(film.get('characters', []))} characters verified across {len(film.get('shots', []))} shots.")
        if args.sheet and film.get("characters"):
            dna = normalize_character(film["characters"][0])
            out_p = render_character_sheet(dna, args.sheet)
            print(f"Character verification sheet saved: {out_p}")
        return 0

    if args.spec:
        raw = json.loads(Path(args.spec).read_text(encoding="utf-8")) if Path(args.spec).is_file() else json.loads(args.spec)
        dna = normalize_character(raw)
        if args.sheet:
            out_p = render_character_sheet(dna, args.sheet)
            print(f"Character verification sheet saved: {out_p}")
        else:
            print(json.dumps(dna, indent=2))
        return 0

    print(json.dumps({
        "body_presets": list(BODY_PRESETS.keys()),
        "hairstyles": list(HAIRSTYLES),
        "outfits": list(OUTFITS),
        "held_items": list(HELD_ITEMS),
        "mood_expressions": list(MOOD_EXPRESSIONS),
        "pet_species": list(PET_SPECIES),
        "registered_actions": sorted(_ACTION_REGISTRY.keys()),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
