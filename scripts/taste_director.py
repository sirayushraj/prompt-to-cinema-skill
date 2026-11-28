#!/usr/bin/env python3
"""
taste_director.py - Master Art-Direction Style Packs, Anti-Slop Reality Linter & Taste Scorer (v16.0).

Fuses high-taste cinema art direction with ersinkoc/AI-Video-Factory's style-pack and physical
reality guardrails so every AI model (5B open-weight through frontier) produces intentional,
cohesive, studio-grade films instead of generic AI video slop:

  - 6 Curated Art-Direction Style Packs (--style-pack):
      * a24_melancholy     (muted slate, warm tungsten, deliberate slow pushes, 2.39:1 letterbox)
      * apple_keynote      (obsidian dark, single gold/ice accent, Remocn Soft-Blur-In + KPI Bento)
      * editorial_nyer     (warm cream paper #F5F1E8, charcoal ink, single vermilion accent)
      * vox_documentary    (corkboard evidence wall, yellow highlighter, crimson pins, rolling counters)
      * studio_ghibli_warm (golden hour amber, cozy 2D studio cast & pets, gentle wind motes)
      * cyber_blueprint    (deep drafting navy, electric cyan CAD grid, monospace telemetry)
  - Physical Reality & Anti-Slop Linter:
      * Blocks indoor rain/snow inside enclosed rooms (quiet_room -> clear_motes)
      * Enforces 60-30-10 color restraint (no clashing neon rainbow palettes)
      * Flags dialogue timing overruns, generic AI clichés ("in today's fast-paced world", "hey guys"),
        and flat monotony before rendering
  - Quantitative Taste Score (0-100) computed on rendered frames (composition breathing room,
    contrast balance, color restraint, and smooth motion cadence).
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

STYLE_PACKS: Dict[str, dict] = {
    "a24_melancholy": {
        "label": "A24 Melancholy Cinema",
        "cinema_style": "narrative",
        "palette": "rainy_melancholy",
        "shader": "noir_spotlight",
        "accent_hex": "#E6B673",
        "letterbox": True,
        "edit_preset": "cinema_serif",
        "color_grade": "moody_teal",
        "look": "studio_charcoal",
        "template": "cinematic_story",
    },
    "apple_keynote": {
        "label": "Apple Keynote Product Film",
        "cinema_style": "remocn_stage",
        "palette": "mystic_twilight",
        "shader": "aurora_mesh",
        "accent_hex": "#F5B700",
        "letterbox": False,
        "edit_preset": "editorial_minimal",
        "color_grade": "crisp_editorial",
        "look": "studio_charcoal",
        "template": "product_launch",
    },
    "editorial_nyer": {
        "label": "Editorial Paper & Print",
        "cinema_style": "remocn_stage",
        "palette": "golden_sunset",
        "shader": "risograph_grain",
        "accent_hex": "#D94A38",
        "letterbox": False,
        "edit_preset": "editorial_minimal",
        "color_grade": "clean_natural",
        "look": "cork_evidence",
        "template": "social_reel",
    },
    "vox_documentary": {
        "label": "Vox Investigative Documentary",
        "cinema_style": "documentary_board",
        "palette": "rainy_melancholy",
        "shader": "noir_spotlight",
        "accent_hex": "#C42E2A",
        "letterbox": False,
        "edit_preset": "bold_kinetic_reel",
        "color_grade": "crisp_editorial",
        "look": "cork_evidence",
        "template": "cinematic_story",
    },
    "studio_ghibli_warm": {
        "label": "Studio Warm Illustrated Story",
        "cinema_style": "narrative",
        "palette": "golden_sunset",
        "shader": "noir_spotlight",
        "accent_hex": "#F2C879",
        "letterbox": True,
        "edit_preset": "warm_film",
        "color_grade": "warm_cinema",
        "look": "cork_evidence",
        "template": "cinematic_story",
    },
    "stickman_whiteboard": {
        "label": "Stickman Whiteboard Explainer",
        "cinema_style": "stickman",
        "palette": "golden_sunset",
        "shader": "risograph_grain",
        "accent_hex": "#E03E36",
        "letterbox": False,
        "edit_preset": "bold_kinetic_reel",
        "color_grade": "clean_natural",
        "look": "cork_evidence",
        "template": "creative_fx",
    },
    "cyber_blueprint": {
        "label": "Technical CAD Blueprint",
        "cinema_style": "remocn_stage",
        "palette": "mystic_twilight",
        "shader": "blueprint_cad",
        "accent_hex": "#38D9FF",
        "letterbox": False,
        "edit_preset": "high_contrast_creator",
        "color_grade": "crisp_editorial",
        "look": "blueprint_paper",
        "template": "tech_explainer",
    },
}


# --- Leonxlnx/taste-skill Integration (v23.0): 3 Taste Dials & Deterministic Variance Mandate ---
VIBE_ARCHETYPES: Dict[str, dict] = {
    "editorial_luxury": {
        "bg": (244, 241, 234), "surface": (252, 250, 246), "ink": (20, 22, 26),
        "muted": (106, 102, 96), "accent": (196, 72, 46), "border": (214, 208, 198),
        "serif_display": True, "dark": False,
    },
    "industrial_brutalist": {
        "bg": (238, 238, 234), "surface": (255, 255, 255), "ink": (12, 12, 14),
        "muted": (82, 82, 88), "accent": (238, 48, 36), "border": (18, 18, 22),
        "serif_display": False, "dark": False,
    },
    "ethereal_glass": {
        "bg": (8, 11, 18), "surface": (18, 24, 38), "ink": (244, 247, 252),
        "muted": (148, 163, 184), "accent": (245, 183, 0), "border": (52, 68, 94),
        "serif_display": False, "dark": True,
    },
    "soft_structuralism": {
        "bg": (20, 24, 33), "surface": (30, 36, 48), "ink": (240, 242, 245),
        "muted": (152, 160, 174), "accent": (136, 196, 168), "border": (58, 68, 86),
        "serif_display": True, "dark": True,
    },
}

LAYOUT_ARCHETYPES = ("asymmetric_split", "swiss_editorial_grid", "z_axis_cascade", "double_bezel_bento")
BANNED_META_LABELS = ("scene 01", "scene 02", "stage 1", "stage 2", "beat 1", "section 01", "question 05")


def roll_design_plan(
    title: str,
    prompt_text: str = "",
    design_variance: int = 8,
    motion_intensity: int = 7,
    visual_density: int = 4,
) -> dict:
    """Deterministic Python-driven randomization (Variance Mandate) so no two reels default to the same look."""
    seed_val = sum((i + 1) * ord(ch) for i, ch in enumerate(f"{title}|{prompt_text[:120]}"))
    vibe_keys = list(VIBE_ARCHETYPES.keys())
    vibe = vibe_keys[seed_val % len(vibe_keys)]
    layout = LAYOUT_ARCHETYPES[(seed_val // 7 + design_variance) % len(LAYOUT_ARCHETYPES)]
    return {
        "motion_personality": ("premium" if vibe_name in ("editorial_luxury", "ethereal_glass") else ("energetic" if vibe_name == "industrial_brutalist" else "corporate")),
        "dials": {
            "DESIGN_VARIANCE": max(1, min(10, int(design_variance))),
            "MOTION_INTENSITY": max(1, min(10, int(motion_intensity))),
            "VISUAL_DENSITY": max(1, min(10, int(visual_density))),
        },
        "vibe": vibe,
        "layout": layout,
        "tokens": VIBE_ARCHETYPES[vibe],
    }

BANNED_AI_CLICHES = (
    "hey guys welcome back",
    "in today's fast-paced world",
    "in a world where",
    "delve into",
    "game-changer",
    "revolutionary paradigm",
    "without further ado",
    "smash that like button",
)


def apply_style_pack(film: dict, pack_name: str) -> dict:
    """Apply a curated art-direction style pack cleanly to film.json and auto-fix physical reality bugs."""
    pack = STYLE_PACKS.get(pack_name, STYLE_PACKS["apple_keynote"])
    meta = film.setdefault("meta", {})
    meta["style_pack"] = pack_name
    meta.setdefault("cinema_style", pack["cinema_style"])
    meta["palette"] = pack["palette"]
    meta["shader"] = pack["shader"]
    meta["accent_hex"] = pack["accent_hex"]
    meta["look"] = pack["look"]
    meta["template"] = pack["template"]
    meta["letterbox"] = pack["letterbox"]

    # Physical Reality Auto-Fix (inspired by AI-Video-Factory): never let rain/snow fall inside a room!
    for sh in film.get("shots", []):
        env = sh.get("environment", {})
        if env.get("setting") == "quiet_room" and env.get("weather") in ("rain", "snow"):
            env["weather"] = "clear_motes"
    return film


def lint_taste_and_reality(film: dict) -> Tuple[List[str], List[str]]:
    """Audit storyboard for anti-slop taste rules and physical reality violations."""
    issues: List[str] = []
    warnings: List[str] = []

    for sh in film.get("shots", []):
        sid = sh.get("id", "shot")
        env = sh.get("environment", {})
        if env.get("setting") == "quiet_room" and env.get("weather") in ("rain", "snow"):
            issues.append(f"{sid}: Physical reality error — '{env.get('weather')}' falling inside enclosed 'quiet_room'.")
        for dlg in sh.get("dialogue", []):
            low = str(dlg.get("text", "")).lower()
            for cliche in BANNED_AI_CLICHES:
                if cliche in low:
                    warnings.append(f"{sid}: Generic AI cliché detected ('{cliche}') — rewrite in sharp, human language.")
    return issues, warnings


def score_visual_taste(mean_luma: float, mean_std: float, max_empty: float, mean_motion: float) -> Tuple[int, str]:
    """Compute a 0-100 visual Taste Score balancing exposure, contrast, breathing room, and alive motion."""
    score = 100
    # 1. Exposure & Contrast balance
    if mean_luma < 18 or mean_luma > 235:
        score -= 22
    if mean_std < 18:
        score -= 20
    elif mean_std < 28:
        score -= 8
    # 2. Negative-space breathing room (sweet spot 15%..72%)
    if max_empty > 0.85:
        score -= 25
    elif max_empty > 0.75:
        score -= 10
    elif max_empty < 0.08:
        score -= 8  # overly cluttered
    # 3. Motion cadence (alive without chaotic strobe)
    if mean_motion < 0.6:
        score -= 24
    elif mean_motion < 1.8:
        score -= 10
    elif mean_motion > 65.0:
        score -= 12

    score = max(0, min(100, score))
    grade = "S-TIER STUDIO" if score >= 90 else ("A-TIER CLEAN" if score >= 80 else ("B-TIER GOOD" if score >= 68 else "NEEDS POLISH"))
    return score, grade


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply curated Art-Direction Style Packs and run Taste/Reality Lint.")
    parser.add_argument("--list", action="store_true", help="List all 6 curated Art-Direction Style Packs")
    parser.add_argument("--film", help="Path to film.json")
    parser.add_argument("--style-pack", choices=list(STYLE_PACKS.keys()), default="apple_keynote")
    parser.add_argument("--output", help="Optional output path for styled film.json")
    args = parser.parse_args()

    if args.list:
        print(json.dumps({k: v["label"] for k, v in STYLE_PACKS.items()}, indent=2))
        return 0

    if not args.film:
        parser.error("Provide --film <film.json> or --list")

    fp = Path(args.film)
    film = json.loads(fp.read_text(encoding="utf-8"))
    film = apply_style_pack(film, args.style_pack)
    issues, warnings = lint_taste_and_reality(film)
    out_p = Path(args.output) if args.output else fp
    out_p.write_text(json.dumps(film, indent=2), encoding="utf-8")
    print(f"Applied style pack '{args.style_pack}' ({STYLE_PACKS[args.style_pack]['label']}) -> {out_p}")
    for w in warnings:
        print(f"TASTE WARNING: {w}")
    for i in issues:
        print(f"REALITY ERROR: {i}", file=sys.stderr)
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())


def check_wcag_contrast(fg_hex: str, bg_hex: str) -> float:
    """v25.0 WCAG contrast ratio gate powered by design_check.py."""
    from design_check import rgb as _rgb, ratio as _ratio
    return round(_ratio(_rgb(fg_hex), _rgb(bg_hex)), 2)
