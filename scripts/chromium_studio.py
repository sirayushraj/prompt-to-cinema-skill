#!/usr/bin/env python3
"""
chromium_studio.py — Headless Chromium CSS 3D Luxury Commercial & Editorial Renderer (v26.0)
Fixes PIL flatness, DejaVu fonts, and visual clutter by rendering directly in Headless Chromium:
  - Uses Page.setDocumentContent (100% offline/sandbox-safe, never blocked by file:// policies)
  - Inter Display Light / SemiBold / Bold subpixel typography with masked baseline reveals
  - Pure #000000 Obsidian + Apple-style #FAF9F6 Gallery White contrast flash-cuts
  - Auto-keyed real product photo cutout, off-bleed macro zoom, CSS 3D perspective/rotateY,
    mix-blend-mode studio keylight sweeps, and real mirrored obsidian floor reflections
  - ZERO muddy gradients, ZERO confetti dots, ZERO bordered spec pills, ZERO progress bars
  - Mixes real bundled v25.0 studio MP3 SFX from sound-effects/ at -14 LUFS (+ optional --audio voiceover)
"""
from __future__ import annotations

import argparse
import base64
import html as html_lib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

from gif_exporter import export_mp4_to_gif
from remocn_renderer import MinimalCDP
from sound_engine import resolve_studio_sfx
from color_grade import GRADES, ffmpeg_lut_filter
from smart_frame import detect_focal_box


def find_chromium() -> str:
    for cand in ("chromium", "chromium-browser", "google-chrome", "/usr/bin/chromium", "/usr/bin/google-chrome"):
        p = shutil.which(cand) if not cand.startswith("/") else (cand if os.path.isfile(cand) else None)
        if p:
            return p
    raise RuntimeError("Chromium/Chrome not found. Install chromium to run chromium_studio.py.")


def prepare_product_cutout_b64(img_path: str) -> str:
    """Auto-crop and softly key pure black/dark studio background while keeping interior dark details opaque."""
    raw = Image.open(img_path).convert("RGBA")
    arr = np.array(raw)
    lum = arr[:, :, :3].max(axis=2)
    ys, xs = np.where(lum > 14)
    if len(ys) == 0:
        crop = raw
    else:
        y0, y1 = max(0, int(ys.min()) - 4), min(arr.shape[0], int(ys.max()) + 4)
        x0, x1 = max(0, int(xs.min()) - 4), min(arr.shape[1], int(xs.max()) + 4)
        crop = raw.crop((x0, y0, x1, y1))

    # Only key pure black studio backgrounds (corners near black)
    ca = np.array(crop).astype(np.float32)
    corners = [ca[0, 0, :3].max(), ca[0, -1, :3].max(), ca[-1, 0, :3].max(), ca[-1, -1, :3].max()]
    if max(corners) < 24:
        cl = ca[:, :, :3].max(axis=2)
        alpha = np.clip((cl - 10.0) / 16.0, 0.0, 1.0)
        for r in range(alpha.shape[0]):
            cols = np.where(alpha[r] > 0.55)[0]
            if len(cols) >= 2:
                alpha[r, cols[0]:cols[-1] + 1] = 1.0
        ca[:, :, 3] = (alpha * 255.0).astype(np.uint8)
        crop = Image.fromarray(ca.astype(np.uint8), mode="RGBA")

    import io
    buf = io.BytesIO()
    crop.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def build_luxury_product_html(
    width: int,
    height: int,
    product_b64: str,
    brand: str,
    subtitle: str,
    macro_eyebrow: str,
    macro_headline: str,
    macro_sub: str,
    gallery_eyebrow: str,
    gallery_headline: str,
    specs_line: str,
    closing_tagline: str,
    edition_label: str,
    accent_hex: str = "#D8B46A",
) -> str:
    esc = html_lib.escape
    b_name = esc(brand.upper())
    wm_top = esc(brand.upper()[:6])
    return f'''<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: #000000;
    font-family: "Inter Display", "Inter", -apple-system, sans-serif;
    -webkit-font-smoothing: antialiased;
    text-rendering: geometricPrecision;
  }}
  #stage {{ position: relative; width: {width}px; height: {height}px; overflow: hidden; background: #000000; }}
  #keylight {{
    position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(ellipse 68% 42% at 50% 48%, rgba(255, 224, 168, 0.14) 0%, rgba(0,0,0,0) 72%);
    opacity: 0;
  }}
  #gallery-bg {{
    position: absolute; inset: 0; pointer-events: none; opacity: 0;
    background: radial-gradient(circle at 50% 42%, #FAF9F6 0%, #EFECE6 100%);
  }}
  #bg-watermark {{
    position: absolute; left: 0; right: 0; top: {int(height * 0.27)}px; text-align: center;
    font-weight: 800; font-size: {int(width * 0.26)}px; letter-spacing: -0.06em; line-height: 0.88;
    color: rgba(20, 18, 16, 0.055); opacity: 0; pointer-events: none;
  }}
  #camera {{
    position: absolute; inset: 0; perspective: 1600px;
    display: flex; align-items: center; justify-content: center; pointer-events: none;
  }}
  #phone-rig {{ position: relative; width: {int(min(width, height) * 0.62)}px; transform-style: preserve-3d; }}
  #phone-img {{ display: block; width: 100%; height: auto; position: relative; z-index: 2; }}
  #floor-shadow {{
    position: absolute; left: 50%; bottom: -56px; width: 72%; height: 42px;
    transform: translateX(-50%);
    background: radial-gradient(ellipse at center, rgba(20,18,15,0.30) 0%, rgba(20,18,15,0) 72%);
    filter: blur(12px); opacity: 0; z-index: 1;
  }}
  #reflection-wrap {{
    position: absolute; left: 0; right: 0; top: 99%; height: 320px; overflow: hidden; opacity: 0; z-index: 1;
    -webkit-mask-image: linear-gradient(to bottom, rgba(0,0,0,0.34) 0%, rgba(0,0,0,0) 68%);
    mask-image: linear-gradient(to bottom, rgba(0,0,0,0.34) 0%, rgba(0,0,0,0) 68%);
  }}
  #reflection-img {{ display: block; width: 100%; height: auto; transform: scaleY(-1); filter: blur(3px) brightness(0.82); }}
  #sheen-bar {{
    position: absolute; inset: -200px; pointer-events: none; opacity: 0; z-index: 10;
    background: linear-gradient(115deg, rgba(255,255,255,0) 42%, rgba(255,244,218,0.22) 50%, rgba(255,255,255,0) 58%);
    mix-blend-mode: screen;
  }}
  .type-layer {{ position: absolute; left: 88px; right: 88px; pointer-events: none; z-index: 20; }}
  .mask-line {{ overflow: hidden; display: block; }}
  .mask-inner {{ display: block; }}
  #t1 {{ top: {int(height * 0.125)}px; text-align: center; }}
  #t1 .h1 {{ font-weight: 600; font-size: {int(min(width, height) * 0.09)}px; letter-spacing: 0.24em; text-indent: 0.24em; color: #F6F3ED; }}
  #t1 .sub {{ margin-top: 20px; font-weight: 300; font-size: {int(min(width, height) * 0.033)}px; color: rgba(235,212,168,0.88); }}
  #t2 {{
    top: {int(height * 0.69)}px; left: 0; right: 0; padding: 48px 88px 180px 88px; text-align: left;
    background: linear-gradient(to bottom, rgba(0,0,0,0) 0%, rgba(0,0,0,0.92) 28%, rgba(0,0,0,1) 100%);
  }}
  #t2 .eyebrow {{ font-weight: 500; font-size: 24px; letter-spacing: 0.22em; color: {accent_hex}; margin-bottom: 16px; }}
  #t2 .h1 {{ font-weight: 600; font-size: {int(min(width, height) * 0.082)}px; line-height: 1.03; letter-spacing: -0.035em; color: #F8F6F2; }}
  #t2 .sub {{ margin-top: 22px; font-weight: 300; font-size: 34px; color: rgba(248,246,242,0.70); }}
  #t3 {{ top: {int(height * 0.11)}px; text-align: center; }}
  #t3 .eyebrow {{ font-weight: 600; font-size: 22px; letter-spacing: 0.24em; color: #9A7738; margin-bottom: 14px; }}
  #t3 .h1 {{ font-weight: 600; font-size: {int(min(width, height) * 0.08)}px; line-height: 1.04; letter-spacing: -0.04em; color: #141311; }}
  #t3-bot {{ bottom: {int(height * 0.085)}px; text-align: center; }}
  #t3-bot .specs {{ font-weight: 400; font-size: 26px; letter-spacing: 0.08em; color: rgba(20,19,17,0.68); }}
  #t4 {{ top: {int(height * 0.115)}px; text-align: center; }}
  #t4 .h1 {{ font-weight: 600; font-size: {int(min(width, height) * 0.098)}px; letter-spacing: 0.28em; text-indent: 0.28em; color: #FAF8F4; }}
  #t4-bot {{ bottom: {int(height * 0.08)}px; text-align: center; }}
  #t4-bot .tagline {{ font-weight: 300; font-size: 38px; color: rgba(245,242,236,0.88); }}
  #t4-bot .edition {{ margin-top: 16px; font-weight: 500; font-size: 24px; letter-spacing: 0.24em; color: {accent_hex}; }}
</style>
</head>
<body>
<div id="stage">
  <div id="gallery-bg"></div>
  <div id="bg-watermark">{wm_top}<br>CRAFT</div>
  <div id="keylight"></div>
  <div id="camera">
    <div id="phone-rig">
      <div id="floor-shadow"></div>
      <img id="phone-img" src="data:image/png;base64,{product_b64}" />
      <div id="reflection-wrap"><img id="reflection-img" src="data:image/png;base64,{product_b64}" /></div>
    </div>
  </div>
  <div id="sheen-bar"></div>
  <div id="t1" class="type-layer">
    <span class="mask-line"><span id="t1-h1" class="mask-inner h1">{b_name}</span></span>
    <span class="mask-line"><span id="t1-sub" class="mask-inner sub">{esc(subtitle)}</span></span>
  </div>
  <div id="t2" class="type-layer">
    <span class="mask-line"><span id="t2-ey" class="mask-inner eyebrow">{esc(macro_eyebrow.upper())}</span></span>
    <span class="mask-line"><span id="t2-h1" class="mask-inner h1">{esc(macro_headline)}</span></span>
    <span class="mask-line"><span id="t2-sub" class="mask-inner sub">{esc(macro_sub)}</span></span>
  </div>
  <div id="t3" class="type-layer">
    <span class="mask-line"><span id="t3-ey" class="mask-inner eyebrow">{esc(gallery_eyebrow.upper())}</span></span>
    <span class="mask-line"><span id="t3-h1" class="mask-inner h1">{esc(gallery_headline)}</span></span>
  </div>
  <div id="t3-bot" class="type-layer">
    <span class="mask-line"><span id="t3-sp" class="mask-inner specs">{esc(specs_line.upper())}</span></span>
  </div>
  <div id="t4" class="type-layer">
    <span class="mask-line"><span id="t4-h1" class="mask-inner h1">{b_name}</span></span>
  </div>
  <div id="t4-bot" class="type-layer">
    <span class="mask-line"><span id="t4-tag" class="mask-inner tagline">{esc(closing_tagline)}</span></span>
    <span class="mask-line"><span id="t4-ed" class="mask-inner edition">{esc(edition_label.upper())}</span></span>
  </div>
</div>
<script>
  const clamp = (v, lo=0, hi=1) => v < lo ? lo : v > hi ? hi : v;
  const easeOutExpo = t => t >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(t));
  const easeInOutCubic = t => {{ t = clamp(t); return t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3)/2; }};
  const easeOutCubic = t => 1 - Math.pow(1 - clamp(t), 3);
  const el = id => document.getElementById(id);
  const rig = el("phone-rig"), keylight = el("keylight"), galleryBg = el("gallery-bg"),
        bgWm = el("bg-watermark"), floorShadow = el("floor-shadow"), refl = el("reflection-wrap"), sheen = el("sheen-bar");
  function setMask(id, p, outP=0) {{
    const n = el(id);
    n.style.transform = `translateY(${{((1 - easeOutExpo(p)) * 115 - easeInOutCubic(outP) * 90).toFixed(1)}}%)`;
    n.style.opacity = (clamp(p * 1.4) * (1 - clamp(outP * 1.4))).toFixed(3);
  }}
  window.__seek = function(t) {{
    ["t1-h1","t1-sub","t2-ey","t2-h1","t2-sub","t3-ey","t3-h1","t3-sp","t4-h1","t4-tag","t4-ed"].forEach(id => {{
      el(id).style.opacity = "0"; el(id).style.transform = "translateY(115%)";
    }});
    galleryBg.style.opacity = "0"; bgWm.style.opacity = "0"; floorShadow.style.opacity = "0"; refl.style.opacity = "0"; sheen.style.opacity = "0";
    if (t < 3.6) {{
      const rise = easeOutExpo(clamp(t / 1.8)), exit = clamp((t - 3.0) / 0.55);
      rig.style.transform = `translate3d(0px, ${{(220*(1-rise)+80).toFixed(1)}}px, 0px) scale(${{(1.30-0.20*rise).toFixed(3)}}) rotateY(${{(-16*(1-rise)+4*Math.sin(t*0.9)).toFixed(2)}}deg) rotateX(${{(10*(1-rise)).toFixed(2)}}deg)`;
      rig.style.opacity = clamp(t / 0.7).toFixed(3);
      rig.style.filter = `blur(${{Math.max(0,(1-clamp(t/0.9))*10).toFixed(1)}}px)`;
      keylight.style.opacity = (0.85 * clamp(t / 1.2)).toFixed(3);
      sheen.style.transform = `translateX(${{(-700 + 1600 * easeInOutCubic(clamp((t - 0.4) / 2.4))).toFixed(1)}}px)`;
      sheen.style.opacity = (0.82 * Math.sin(clamp((t - 0.3) / 2.6) * Math.PI)).toFixed(3);
      setMask("t1-h1", clamp((t - 0.35) / 0.85), exit);
      setMask("t1-sub", clamp((t - 0.70) / 0.85), exit);
    }} else if (t < 7.4) {{
      const lt = t - 3.6, enter = easeOutExpo(clamp(lt / 1.1)), exit = clamp((lt - 3.2) / 0.55);
      rig.style.transform = `translate3d(${{(280-55*enter).toFixed(1)}}px, ${{(-90+35*enter).toFixed(1)}}px, 0px) scale(${{(2.02+0.16*easeOutCubic(clamp(lt/3.8))).toFixed(3)}}) rotateY(${{(12*(1-enter)-4).toFixed(2)}}deg) rotateX(${{(-6*(1-enter)+2).toFixed(2)}}deg)`;
      rig.style.opacity = "1"; rig.style.filter = "none"; keylight.style.opacity = "1";
      setMask("t2-ey", clamp((lt - 0.25) / 0.70), exit);
      setMask("t2-h1", clamp((lt - 0.42) / 0.85), exit);
      setMask("t2-sub", clamp((lt - 0.72) / 0.85), exit);
    }} else if (t < 11.4) {{
      const lt = t - 7.4, enter = easeOutExpo(clamp(lt / 1.0)), exit = clamp((lt - 3.4) / 0.55);
      galleryBg.style.opacity = "1"; bgWm.style.opacity = (0.95 * clamp(lt / 0.8)).toFixed(3);
      bgWm.style.transform = `translateY(${{(40 - lt * 18).toFixed(1)}}px)`;
      keylight.style.opacity = "0"; floorShadow.style.opacity = (0.9 * enter).toFixed(3);
      rig.style.transform = `translate3d(0px, 60px, 0px) scale(${{(1.02+0.04*Math.sin(lt*0.8)).toFixed(3)}}) rotateY(${{(-14+26*easeInOutCubic(clamp(lt/3.8))).toFixed(2)}}deg) rotateX(${{(4-6*easeInOutCubic(clamp(lt/3.8))).toFixed(2)}}deg)`;
      rig.style.opacity = "1"; rig.style.filter = "drop-shadow(0 28px 42px rgba(24,20,14,0.22))";
      setMask("t3-ey", clamp((lt - 0.15) / 0.65), exit);
      setMask("t3-h1", clamp((lt - 0.30) / 0.80), exit);
      setMask("t3-sp", clamp((lt - 0.60) / 0.80), exit);
    }} else {{
      const lt = t - 11.4, enter = easeOutExpo(clamp(lt / 1.15));
      keylight.style.opacity = (0.95 * enter).toFixed(3); refl.style.opacity = (0.95 * enter).toFixed(3);
      rig.style.transform = `translate3d(0px, ${{(45-15*enter).toFixed(1)}}px, 0px) scale(${{(0.86+0.08*enter).toFixed(3)}}) rotateY(${{(8*(1-enter)).toFixed(2)}}deg) rotateX(${{(-5*(1-enter)).toFixed(2)}}deg)`;
      rig.style.opacity = "1"; rig.style.filter = "none";
      sheen.style.transform = `translateX(${{(-650 + 1500 * easeInOutCubic(clamp((lt - 0.3) / 2.2))).toFixed(1)}}px)`;
      sheen.style.opacity = (0.70 * Math.sin(clamp((lt - 0.2) / 2.4) * Math.PI)).toFixed(3);
      setMask("t4-h1", clamp((lt - 0.20) / 0.85), 0);
      setMask("t4-tag", clamp((lt - 0.55) / 0.85), 0);
      setMask("t4-ed", clamp((lt - 0.85) / 0.85), 0);
    }}
  }};
  window.__seek(0);
</script>
</body></html>'''


def build_studio_audio(work: Path, total_dur: float, voice_audio: Optional[str] = None) -> Path:
    bed = work / "bed.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-f", "lavfi", "-i", f"sine=frequency=55:duration={total_dur}",
        "-f", "lavfi", "-i", f"sine=frequency=82.41:duration={total_dur}",
        "-filter_complex", f"[0:a]volume=0.14[a];[1:a]volume=0.06[b];[a][b]amix=inputs=2:duration=first,afade=t=in:d=0.6,afade=t=out:st={max(0.1, total_dur-1.5):.2f}:d=1.5[out]",
        "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(bed),
    ])
    queries = [
        (0.05, "riser", 0.60),
        (1.05, "impact", 0.76),
        (3.55, "swoosh", 0.70),
        (4.30, "camera click", 0.72),
        (7.35, "cinestrike", 0.74),
        (11.35, "product reveal", 0.80),
        (13.60, "final whoosh", 0.52),
    ]
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(bed)]
    fc, labels = [], ["[0:a]"]
    idx = 1
    if voice_audio and os.path.isfile(voice_audio):
        cmd.extend(["-i", voice_audio])
        fc.append(f"[{idx}:a]apad=whole_dur={total_dur:.2f},highpass=f=80,volume=1.15[v{idx}]")
        labels.append(f"[v{idx}]")
        idx += 1
    for ds, q, vol in queries:
        hit = resolve_studio_sfx(q)
        if hit and hit["path"].is_file():
            cmd.extend(["-i", str(hit["path"])])
            ms = int(round(ds * 1000))
            fc.append(f"[{idx}:a]adelay={ms}|{ms},volume={vol:.2f}[s{idx}]")
            labels.append(f"[s{idx}]")
            idx += 1
    mix_wav = work / "mix.wav"
    if len(labels) == 1:
        shutil.copy2(bed, mix_wav)
        return mix_wav
    fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.2:LRA=9[out]")
    cmd.extend(["-filter_complex", ";".join(fc), "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(mix_wav)])
    subprocess.check_call(cmd)
    return mix_wav


def render_html_via_chromium_cdp(html_str: str, out_mp4: Path, mix_wav: Path, width: int, height: int, fps: int, duration_s: float) -> Path:
    chrome_bin = find_chromium()
    total_frames = max(1, int(round(duration_s * fps)))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    chrome = subprocess.Popen(
        [
            chrome_bin, "--headless=new", "--no-sandbox", "--disable-gpu-sandbox",
            "--disable-dev-shm-usage", "--hide-scrollbars",
            f"--remote-debugging-port={port}", f"--window-size={width},{height}", "about:blank",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        ws_url = None
        for _ in range(50):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as r:
                    pages = json.loads(r.read().decode("utf-8"))
                    if pages and pages[0].get("webSocketDebuggerUrl"):
                        ws_url = pages[0]["webSocketDebuggerUrl"]
                        break
            except Exception:
                time.sleep(0.15)
        if not ws_url:
            raise RuntimeError("Headless Chromium CDP did not start.")
        cdp = MinimalCDP(ws_url)
        cdp.call("Page.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
        frame_id = cdp.call("Page.getFrameTree")["frameTree"]["frame"]["id"]
        cdp.call("Page.setDocumentContent", {"frameId": frame_id, "html": html_str})
        time.sleep(0.6)

        ff = subprocess.Popen(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "-",
                "-i", str(mix_wav), "-map", "0:v", "-map", "1:a", "-shortest",
                "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out_mp4),
            ],
            stdin=subprocess.PIPE,
        )
        for f_idx in range(total_frames):
            t_sec = f_idx / float(fps)
            cdp.call("Runtime.evaluate", {"expression": f"window.__seek({t_sec:.4f});", "returnByValue": True})
            shot = cdp.call("Page.captureScreenshot", {"format": "png"})
            ff.stdin.write(base64.b64decode(shot["data"]))
        ff.stdin.close()
        ff.wait()
        cdp.close()
    finally:
        chrome.terminate()
        try:
            chrome.wait(timeout=5)
        except Exception:
            chrome.kill()
    return out_mp4


def main() -> int:
    ap = argparse.ArgumentParser(description="Headless Chromium CSS 3D Luxury Commercial & Editorial Renderer (v26.0).")
    ap.add_argument("--product-image", required=True, help="Path to product photo (PNG/JPG)")
    ap.add_argument("--outdir", default="build_chromium_studio")
    ap.add_argument("--brand", default="FLAGSHIP")
    ap.add_argument("--subtitle", default="Sculpted to stand apart.")
    ap.add_argument("--macro-eyebrow", default="SIGNATURE OPTICS")
    ap.add_argument("--macro-headline", default="Built to capture every ray of light.")
    ap.add_argument("--macro-sub", default="Precision optics. Zero compromise.")
    ap.add_argument("--gallery-eyebrow", default="INDUSTRIAL CRAFT")
    ap.add_argument("--gallery-headline", default="Pure form. Zero excess.")
    ap.add_argument("--specs", default="TITANIUM  ·  OLED  ·  120Hz")
    ap.add_argument("--tagline", default="Designed to be held.")
    ap.add_argument("--edition", default="EDITION ONE")
    ap.add_argument("--aspect", default="9:16", choices=["9:16", "16:9", "1:1"])
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--duration", type=float, default=15.0)
    ap.add_argument("--audio", default="", help="Optional voiceover MP3/WAV to mix with studio SFX")
    ap.add_argument("--grade", default="", choices=[""] + list(GRADES.keys()), help="Optional cinema 3D LUT color grade")
    ap.add_argument("--export-gif", action="store_true")
    args = ap.parse_args()

    dims = {"9:16": (1080, 1920), "16:9": (1280, 720), "1:1": (1080, 1080)}[args.aspect]
    out_dir = Path(args.outdir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _focal = detect_focal_box(Image.open(args.product_image))
    print(f'Smart Frame focal lock: {_focal["kind"]} cx={_focal["cx"]:.2f} cy={_focal["cy"]:.2f}')
    b64 = prepare_product_cutout_b64(args.product_image)
    html_str = build_luxury_product_html(
        dims[0], dims[1], b64, args.brand, args.subtitle,
        args.macro_eyebrow, args.macro_headline, args.macro_sub,
        args.gallery_eyebrow, args.gallery_headline, args.specs,
        args.tagline, args.edition,
    )
    (out_dir / "stage.html").write_text(html_str, encoding="utf-8")
    mix_wav = build_studio_audio(out_dir, args.duration, voice_audio=args.audio or None)
    out_mp4 = out_dir / "master_chromium_luxury.mp4"
    render_html_via_chromium_cdp(html_str, out_mp4, mix_wav, dims[0], dims[1], args.fps, args.duration)
    if args.grade:
        graded = out_dir / "master_chromium_graded.mp4"
        subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", str(out_mp4), "-vf", ffmpeg_lut_filter(args.grade), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "copy", str(graded)])
        os.replace(graded, out_mp4)
    subprocess.run([sys.executable, str(SCRIPT_DIR / "qa_audit.py"), str(out_mp4), "--outdir", str(out_dir)], check=False)
    if args.export_gif:
        export_mp4_to_gif(str(out_mp4), str(out_dir / "preview.gif"), width=420, fps=12, max_sec=6.0)
    print(f"Chromium Studio Luxury Ad exported: {out_mp4} ({dims[0]}x{dims[1]} @ {args.fps}fps, {args.duration:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
