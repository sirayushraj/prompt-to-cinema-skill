#!/usr/bin/env python3
"""
brand_kit.py - Persistent Creator Brand Design System & About-Me Kit for /edit Mode.

Inspired by Mohcen56/ytb-edit-kit's "never make them do it twice" workflow:
  - Auto-discovers brand/design.json or existing brand/design/style/theme/identity files
    (and CLAUDE.md / GEMINI.md / AGENTS.md color/font notes) across the project.
  - Converts standard #RRGGBB hex colors into FFmpeg/libass &HAABBGGRR format so any
    creator's custom palette drives captions, hooks, and callout cards natively.
  - Scaffolds brand/design.json and brand/about_me/ (who_i_am.md, how_you_work.md,
    voice.md, competitors.md) on demand.
"""

import argparse
import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

SKIP_DIRS = {".git", "node_modules", "videos", "renders", "__pycache__", ".venv", "venv"}
BRAND_NAME_TOKENS = ("design", "brand", "style", "theme", "identity")
BRAND_EXTS = {".json", ".md", ".txt", ".yaml", ".yml"}
AGENT_DOCS = {"CLAUDE.md", "GEMINI.md", "AGENTS.md"}

NEUTRAL_DEFAULT_DESIGN: Dict[str, object] = {
    "brand_name": "Neutral Editorial Default",
    "colors": {
        "background": "#F7F6F2",
        "text": "#FFFFFF",
        "accent": "#2563EB",
        "outline": "#0F1115",
        "card_bg": "#111318",
    },
    "fonts": {
        "title": "DejaVu Sans",
        "body": "DejaVu Sans",
    },
    "pacing": {
        "max_hold_sec": 4.0,
        "trim_silences": True,
        "min_silence_sec": 0.55,
        "keep_pad_sec": 0.12,
    },
    "captions": {
        "enabled": True,
        "uppercase_hook": False,
        "words_per_beat": 5,
    },
    "sfx": {
        "dir": "sfx",
        "hook": "whoosh",
        "broll": "pop",
        "callout": "chime",
    },
}


def hex_to_ass_bgr(hex_color: str, alpha: int = 0) -> str:
    """Convert #RRGGBB (or RRGGBB) hex string into ASS &HAABBGGRR color code."""
    s = str(hex_color).strip()
    if s.startswith("&H"):
        return s
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6 or not re.fullmatch(r"[0-9a-fA-F]{6}", s):
        return "&H00FFFFFF"
    r, g, b = s[0:2].upper(), s[2:4].upper(), s[4:6].upper()
    a = max(0, min(255, int(alpha)))
    return f"&H{a:02X}{b}{g}{r}"


def discover_brand_files(root_dir: str = ".") -> Dict[str, object]:
    """Search project directory for brand/design.json, brand/about_me/, and existing brand docs."""
    root = Path(root_dir).resolve()
    design_json = root / "brand" / "design.json"
    about_me_dir = root / "brand" / "about_me"

    candidates: List[str] = []
    agent_docs_found: List[str] = []

    for cur_root, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel_dir = Path(cur_root).relative_to(root)
        # Keep scan fast & bounded
        if len(rel_dir.parts) > 4:
            dirs[:] = []
            continue
        for fn in files:
            p = Path(cur_root) / fn
            rel = str(p.relative_to(root))
            if fn in AGENT_DOCS:
                agent_docs_found.append(rel)
                continue
            low = fn.lower()
            ext = p.suffix.lower()
            if ext in BRAND_EXTS and any(tok in low for tok in BRAND_NAME_TOKENS):
                candidates.append(rel)

    about_files = []
    if about_me_dir.is_dir():
        about_files = sorted(str(p.relative_to(root)) for p in about_me_dir.glob("*.md"))

    return {
        "has_design_json": design_json.is_file(),
        "design_json_path": str(design_json) if design_json.is_file() else None,
        "has_about_me": bool(about_files),
        "about_me_files": about_files,
        "other_brand_candidates": sorted(c for c in candidates if c != "brand/design.json"),
        "agent_docs": sorted(agent_docs_found),
    }


def load_brand_design(project_dir: str = ".", explicit_path: Optional[str] = None) -> Optional[dict]:
    """Load brand/design.json if present (or explicit_path), merged with safe defaults."""
    target = Path(explicit_path) if explicit_path else (Path(project_dir) / "brand" / "design.json")
    if not target.is_file():
        return None
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return None
    merged = json.loads(json.dumps(NEUTRAL_DEFAULT_DESIGN))
    for k, v in raw.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k].update(v)
        else:
            merged[k] = v
    return merged


def check_sfx_inventory(sfx_dir: str, required_cues: List[str]) -> Dict[str, object]:
    """Verify which SFX cues exist as custom audio files in sfx/ vs synthesized fallback."""
    base = Path(sfx_dir)
    found: Dict[str, str] = {}
    missing: List[str] = []
    exts = (".wav", ".mp3", ".m4a", ".ogg", ".flac")
    for cue in sorted(set(c for c in required_cues if c and c != "none")):
        matched = None
        if base.is_dir():
            for ext in exts:
                cand = base / f"{cue}{ext}"
                if cand.is_file():
                    matched = str(cand)
                    break
        if matched:
            found[cue] = matched
        else:
            missing.append(cue)
    return {"sfx_dir": str(base), "custom_files": found, "synthesized_fallback": missing}


def scaffold_brand_kit(root_dir: str = ".", force: bool = False) -> List[str]:
    """Create starter brand/design.json and brand/about_me/ files without overwriting unless forced."""
    root = Path(root_dir)
    brand_dir = root / "brand"
    about_dir = brand_dir / "about_me"
    about_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    created: List[str] = []

    design_path = brand_dir / "design.json"
    if force or not design_path.exists():
        design_path.write_text(json.dumps(NEUTRAL_DEFAULT_DESIGN, indent=2) + "\n", encoding="utf-8")
        created.append(str(design_path))

    templates = {
        "who_i_am.md": f"# Who I Am ({today})\n\n- Creator / Channel:\n- Current projects:\n- Core goals (numbers & dates):\n- Ideal viewer (one person):\n- Current struggles:\n",
        "how_you_work.md": f"# How We Work Together ({today})\n\n- When to ask vs act directly:\n- Feedback style:\n- Pet peeves / things to avoid:\n- Definition of done:\n",
        "voice.md": f"# Creator Voice ({today})\n\n- Signature phrases I actually say:\n- Words or AI clichés I never use:\n- Pacing & energy:\n- Sample lines from past scripts:\n",
        "competitors.md": f"# Reference Channels & Outliers ({today})\n\n- Channel / Handle | Format (Long/Short) | What works well:\n",
    }
    for fname, body in templates.items():
        p = about_dir / fname
        if force or not p.exists():
            p.write_text(body, encoding="utf-8")
            created.append(str(p))

    char_path = brand_dir / "character.json"
    if force or not char_path.exists():
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parent))
        from character_kit import normalize_character
        default_char = normalize_character({"name": "Creator Host", "gender": "male", "body_preset": "adult", "hairstyle": "curly", "outfit": "hoodie", "glasses": True, "held_item_r": "none"})
        char_path.write_text(json.dumps(default_char, indent=2) + "\n", encoding="utf-8")
        created.append(str(char_path))
    return created


def main() -> int:
    parser = argparse.ArgumentParser(description="Discover or initialize a creator Brand Design System & About-Me kit.")
    parser.add_argument("--root", default=".", help="Project root directory")
    parser.add_argument("--discover", action="store_true", help="Scan project for existing brand/design files")
    parser.add_argument("--init", action="store_true", help="Scaffold starter brand/design.json and brand/about_me/")
    parser.add_argument("--force", action="store_true", help="Overwrite existing scaffold files on --init")
    args = parser.parse_args()

    if args.init:
        created = scaffold_brand_kit(args.root, force=args.force)
        print(json.dumps({"action": "init", "created": created}, indent=2))
        return 0

    report = discover_brand_files(args.root)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
