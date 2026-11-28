#!/usr/bin/env python3
"""
remocn_renderer.py - Zero-Dependency Browser-Grade Remotion + Remocn Renderer (v15.0).

Renders HTML + CSS + JS + SVG + Canvas2D motion graphics (Aurora Mesh / Blueprint CAD /
Noir Spotlight / Risograph shaders, Soft-Blur-In kinetic typography, Rolling Odometer KPI
Bento grids, Animated Terminal/AI UI, Transitions, Logo Sting, and embedded v14 Studio 2D
Characters) directly to MP4 via local headless Chromium CDP + FFmpeg — with ZERO npm build!

Works for ALL AI models (5B open-weight through frontier) straight from film.json.
"""

import argparse
from motion_engine import readability_hold_sec, MOTION_PERSONALITIES
from gif_exporter import export_mp4_to_gif
from sound_engine import resolve_studio_sfx
from color_grade import grade_frame, ffmpeg_lut_filter
from smart_frame import smart_crop_to_aspect
from editor_fx import apply_directional_blur, luma_matte_blend
import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional

from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = SCRIPT_DIR.parent / "assets"
sys.path.insert(0, str(SCRIPT_DIR))

from hyper_renderer import MinimalCDP, find_chromium  # noqa: E402
from sound_engine import CinemaScore  # noqa: E402
from studio_characters import draw_studio_character  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402

TEMPLATE_DEFAULTS = {
    "product_launch":  {"shader": "aurora_mesh",     "accent": "#F5B700"},
    "cinematic_story": {"shader": "noir_spotlight",  "accent": "#F2C879"},
    "tech_explainer":  {"shader": "blueprint_cad",   "accent": "#38D9FF"},
    "social_reel":     {"shader": "risograph_grain", "accent": "#F5B700"},
    "creative_fx":     {"shader": "aurora_mesh",     "accent": "#F5B700"},
    "iart_motion":     {"shader": "aurora_mesh",     "accent": "#38D9FF"},
}


def _render_char_b64(char_dna: dict, emotion: str = "happy", pose: str = "standing") -> str:
    img = Image.new("RGBA", (240, 290), (0, 0, 0, 0))
    draw_studio_character(img, char_dna, (120, 272), scale_px=220, time_sec=0.3, facing="front", emotion=emotion, pose=pose)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _extract_metrics_from_shots(shots: List[dict]) -> List[dict]:
    found = []
    for sh in shots:
        txt = " ".join(d.get("text", "") for d in sh.get("dialogue", []))
        m = re.search(r"([$€£]?)(\d[\d,]*(?:\.\d+)?)\s*(%|days|months|years|users|fps|x|k)?", txt, re.IGNORECASE)
        if m:
            try:
                v = float(m.group(2).replace(",", ""))
                if v > 0:
                    found.append({
                        "label": (sh.get("id", "STAT")).upper().replace("_", " "),
                        "prefix": m.group(1) or "",
                        "value": int(round(v)),
                        "suffix": (" " + m.group(3).upper()) if m.group(3) else "",
                        "delta": "Verified beat metric",
                    })
            except ValueError:
                pass
        if len(found) >= 3:
            break
    while len(found) < 3:
        defaults = [
            {"label": "FRAME RATE", "value": 60, "suffix": " FPS", "delta": "Deterministic Chromium"},
            {"label": "MOTION PRIMITIVES", "value": 935, "suffix": "+", "delta": "Remotion + Remocn"},
            {"label": "AI IMAGE GEN", "value": 0, "suffix": " USED", "delta": "100% pure code"},
        ]
        found.append(defaults[len(found)])
    return found[:3]


def build_remocn_payload(
    film: dict,
    timing: dict,
    fps: int,
    template: str = "product_launch",
    letterbox: bool = False,
) -> dict:
    meta = film.get("meta", {})
    shots = film.get("shots", [])
    chars = {c["id"]: c for c in film.get("characters", []) if "id" in c}
    tpl = TEMPLATE_DEFAULTS.get(template, TEMPLATE_DEFAULTS["product_launch"])
    transitions = ["soft_blur_dissolve", "curtain_slide", "zoom_whip", "iris_wipe"]
    shot_durs = timing.get("shot_durations") or [float(s.get("duration_sec", 4.5)) for s in shots]

    scenes = []
    cursor = 0.0
    n = len(shots)
    metrics = _extract_metrics_from_shots(shots)

    for idx, sh in enumerate(shots):
        dur = float(shot_durs[idx]) if idx < len(shot_durs) else float(sh.get("duration_sec", 4.5))
        line = " ".join(d.get("text", "") for d in sh.get("dialogue", [])).strip() or sh.get("beat", f"Scene {idx + 1}")
        headline = " ".join(line.split()[:7]).rstrip(".,!?")
        if len(line.split()) > 7:
            headline += "..."

        # Smart Remocn component variety across beats (Hero -> Terminal -> KPI Bento -> Story -> Logo Sting)
        rc = sh.get("remocn_component")
        if rc:
            kind = rc
        elif template == "creative_fx":
            fx_cycle = ["physics_words", "rough_diagram", "thinking_orb", "watercolor_brush", "anime_choreo"]
            kind = fx_cycle[idx % len(fx_cycle)]
        elif template == "iart_motion":
            ia_cycle = ["liquid_glass", "data_chart", "thinking_orb", "kpi_bento", "logo_sting"]
            kind = ia_cycle[idx % len(ia_cycle)]
        elif idx == n - 1:
            kind = "logo_sting"
        elif idx == 1 and template in ("product_launch", "tech_explainer"):
            kind = "terminal"
        elif idx == max(2, n - 2):
            kind = "kpi_bento"
        else:
            kind = "hero"

        char_b64, char_name = "", ""
        if sh.get("actors"):
            act = sh["actors"][0]
            cid = act.get("character_id")
            if cid in chars and chars[cid].get("archetype") != "narrator_only":
                char_b64 = _render_char_b64(chars[cid], emotion=act.get("emotion", "happy"), pose=act.get("pose_end", "standing"))
                char_name = chars[cid].get("name", cid)

        scenes.append({
            "start": round(cursor, 3),
            "end": round(cursor + dur, 3),
            "kind": kind,
            "kicker": meta.get("title", "").upper()[:28],
            "headline": meta.get("title", "Prompt-to-Cinema") if kind == "logo_sting" else headline,
            "subtitle": meta.get("cta_overlay") or "REMOTION + REMOCN · 100% CODE-DRIVEN",
            "line": line,
            "transition": transitions[idx % len(transitions)],
            "metrics": metrics if kind == "kpi_bento" else None,
            "char_b64": char_b64,
            "char_name": char_name,
            "physics_words": [w.strip(".,!?").upper() for w in line.split() if len(w.strip(".,!?")) >= 3][:7],
            "diagram_nodes": ["BRIEF.JSON", "CHARACTERS", "CREATIVE FX", "60FPS MP4"],
            "orb_mode": ["working", "searching", "solving", "listening", "composing", "shaping"][idx % 6],
            "fx_filter": "glitch" if (template == "creative_fx" and idx == n - 1) else "none",
        })
        cursor += dur

    return {
        "title": meta.get("title", "Prompt-to-Cinema v15"),
        "fps": fps,
        "total_dur": round(cursor, 3),
        "shader": meta.get("shader") or tpl["shader"],
        "accent": meta.get("accent_hex") or tpl["accent"],
        "letterbox": letterbox,
        "scenes": scenes,
    }


def render_remocn_stage(
    film: dict,
    outdir: str,
    width: int = 1280,
    height: int = 720,
    fps: int = 30,
    template: str = "product_launch",
    letterbox: bool = False,
    personality: str = "premium",
) -> Path:
    chromium = find_chromium()
    if not chromium:
        raise RuntimeError("Headless Chromium/Chrome not found on PATH for remocn_renderer.py")

    film = dict(film)
    film.setdefault("meta", {})["motion_personality"] = personality
    for _sc in film.get("shots", film.get("scenes", [])):
        _txt = " ".join(d.get("text", "") for d in _sc.get("dialogue", [])) or _sc.get("narration", "") or _sc.get("headline", "")
        if _txt:
            _sc["duration"] = max(float(_sc.get("duration", 3.0)), readability_hold_sec(_txt))
    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Voice track + WordBoundary timestamps
    voice_wav = out_path / "voice.wav"
    timing_json = out_path / "dialogue_timing.json"
    timing = build_voice_track(film, str(voice_wav), str(timing_json))

    # 2. Build self-contained HTML stage (inject remocn-motion-kit.js + payload)
    payload = build_remocn_payload(film, timing, fps, template=template, letterbox=letterbox)
    kit_js = (ASSETS_DIR / "remocn-motion-kit.js").read_text(encoding="utf-8")
    tpl_html = (ASSETS_DIR / "remocn-cinema-stage.html").read_text(encoding="utf-8")
    fx_js = (ASSETS_DIR / "creative-fx-suite.js").read_text(encoding="utf-8") if (ASSETS_DIR / "creative-fx-suite.js").is_file() else ""
    full_html = tpl_html.replace("<!-- INLINE_REMOCN_KIT -->", f"<script>\n{kit_js}\n</script>")
    full_html = full_html.replace("<!-- INLINE_CREATIVE_FX -->", f"<script>\n{fx_js}\n</script>")
    full_html = full_html.replace("/* INLINE_PAYLOAD */ {}", json.dumps(payload))
    stage_html = out_path / "remocn_stage.html"
    stage_html.write_text(full_html, encoding="utf-8")

    # 3. Synthesize tactile UI & transition SFX
    total_dur = float(payload["total_dur"])
    sfx_wav = out_path / "remocn_sfx.wav"
    sc = CinemaScore(max(total_dur, 3.0))
    for i, sc_item in enumerate(payload["scenes"]):
        if i > 0:
            sc.add_foley("whoosh", max(0.0, sc_item["start"] - 0.05), 0.55, gain=0.18)
        if sc_item["kind"] in ("kpi_bento", "logo_sting"):
            sc.add_ui_pop(sc_item["start"] + 0.25, kind="chime", gain=0.22)
        else:
            sc.add_ui_pop(sc_item["start"] + 0.15, kind="pop", gain=0.18)
    sc.export_wav(str(sfx_wav), target_peak_db=-8.0)

    mix_wav = out_path / "remocn_mix.wav"
    if voice_wav.is_file() and voice_wav.stat().st_size > 1000:
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-i", str(voice_wav), "-i", str(sfx_wav),
            "-filter_complex", "[0:a]highpass=f=80,loudnorm=I=-14:TP=-1.2:LRA=9[v];[1:a]volume=0.45[s];[v][s]amix=inputs=2:duration=longest[aout]",
            "-map", "[aout]", "-ar", "44100", "-ac", "2", str(mix_wav),
        ])
    else:
        mix_wav = sfx_wav

    # 4. Deterministic Headless Chromium CDP Capture -> FFmpeg MP4
    raw_mp4 = out_path / "remocn_raw.mp4"
    port = 9234
    with tempfile.TemporaryDirectory() as user_dir:
        chrome_proc = subprocess.Popen(
            [
                chromium, "--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
                f"--remote-debugging-port={port}", f"--user-data-dir={user_dir}",
                f"--window-size={width},{height}", "--hide-scrollbars", "about:blank",
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            ws_url = None
            for _ in range(40):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1.0) as r:
                        pages = json.loads(r.read().decode("utf-8"))
                    page = next((p for p in pages if p.get("type") == "page" and p.get("webSocketDebuggerUrl")), None)
                    if page:
                        ws_url = page["webSocketDebuggerUrl"]
                        break
                except Exception:
                    time.sleep(0.15)
            if not ws_url:
                raise RuntimeError("Could not connect to Chromium CDP endpoint")

            cdp = MinimalCDP(ws_url)
            cdp.call("Page.enable")
            cdp.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
            tree = cdp.call("Page.getFrameTree")
            frame_id = tree["frameTree"]["frame"]["id"]
            cdp.call("Page.setDocumentContent", {"frameId": frame_id, "html": full_html})
            time.sleep(0.35)

            ff = subprocess.Popen(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "-",
                    "-i", str(mix_wav), "-map", "0:v", "-map", "1:a", "-shortest",
                    "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(raw_mp4),
                ],
                stdin=subprocess.PIPE,
            )
            total_frames = max(1, int(round(total_dur * fps)))
            for f_idx in range(total_frames):
                t_sec = f_idx / float(fps)
                cdp.call("Runtime.evaluate", {"expression": f"window.__seek({t_sec:.4f});", "returnByValue": True})
                shot = cdp.call("Page.captureScreenshot", {"format": "png"})
                ff.stdin.write(base64.b64decode(shot["data"]))
            ff.stdin.close()
            ff.wait()
            cdp.close()
        finally:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=5)

    final_mp4 = out_path / "master_remocn.mp4"
    os.replace(raw_mp4, final_mp4)
    print(f"Remocn Motion Stage exported: {final_mp4} ({width}x{height} @ {fps}fps, {total_dur:.1f}s, template={template})")
    return final_mp4


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a browser-grade Remotion + Remocn motion video from film.json.")
    parser.add_argument("--film", required=True, help="Path to film.json")
    parser.add_argument("--outdir", default="build_remocn", help="Output directory")
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16", "1:1"])
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--template", default="product_launch", choices=list(TEMPLATE_DEFAULTS.keys()))
    parser.add_argument("--letterbox", action="store_true")
    parser.add_argument("--personality", default="premium", choices=list(MOTION_PERSONALITIES.keys()), help="LottieFiles Motion Personality")
    parser.add_argument("--export-gif", action="store_true", help="Also export palette-quantized looping preview.gif")
    args = parser.parse_args()

    dims = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (1080, 1080)}[args.aspect]
    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    mp4 = render_remocn_stage(film, args.outdir, width=dims[0], height=dims[1], fps=args.fps, template=args.template, letterbox=args.letterbox, personality=args.personality)

    qa = SCRIPT_DIR / "qa_audit.py"
    if qa.is_file():
        subprocess.run([sys.executable, str(qa), str(mp4), "--outdir", args.outdir])
    if args.export_gif:
        export_mp4_to_gif(str(mp4), str(Path(args.outdir) / "preview.gif"), width=480, fps=12, max_sec=6.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def get_mode_sfx(query: str):
    """v25.0 studio MP3 SFX resolver for remocn_renderer.py."""
    return resolve_studio_sfx(query)


def apply_pro_editor_finish(frame, grade: str = 'apple_studio', blur_dx: float = 0.0, crop_wh=None, blend_to=None, blend_p: float = 0.0, lut_name: str = ''):
    """v27.0 Pro Editor finishing pass for remocn_renderer.py."""
    if lut_name:
        return ffmpeg_lut_filter(lut_name)
    out = smart_crop_to_aspect(frame, crop_wh[0], crop_wh[1]) if crop_wh else frame
    if abs(blur_dx) >= 1.5:
        out = apply_directional_blur(out, blur_dx, 0.0)
    if blend_to is not None and 0.0 < blend_p < 1.0:
        out = luma_matte_blend(out, blend_to, blend_p)
    return grade_frame(out, grade)
