#!/usr/bin/env python3
"""
hyper_renderer.py - Zero-Dependency Browser-Grade HTML-to-MP4 Engine (v9.0).

Fuses the best of HyperFrames (plain HTML/CSS/SVG deterministic seeking) and Remotion
(frame-based spring() & interpolate() physics) with ZERO npm install and ZERO Playwright:
  - Drives local headless Chromium/Chrome directly via a tiny pure-Python RFC 6455
    Chrome DevTools Protocol (CDP) WebSocket client!
  - Injects film.json, WordBoundary word_timestamps, and crisp 48x48 pixel_avatar sprites
    into assets/hypermotion-stage.html and pipes browser-rendered frames straight to FFmpeg.
  - Supports `--overlay` mode (transparent PNG/WebM motion-graphic overlay for `/edit`!).
  - Automatically falls back to scripts/kinetic_stage.py if Chrome/Chromium is absent.
"""

import argparse
import base64
import hashlib
import io
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Dict, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from pixel_avatar import render_pixel_avatar  # noqa: E402
from sound_engine import CinemaScore, build_score_from_film  # noqa: E402
from voice_engine import build_voice_track  # noqa: E402


def find_chromium() -> Optional[str]:
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if os.path.isfile(mac):
        return mac
    return None


class MinimalCDP:
    """Zero-dependency Python stdlib RFC 6455 WebSocket client for Chrome DevTools Protocol."""

    def __init__(self, ws_url: str):
        assert ws_url.startswith("ws://")
        host_port, path = ws_url[5:].split("/", 1)
        host, port_s = host_port.split(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        resp = b""
        while b"\r\n\r\n" not in resp:
            resp += self.sock.recv(4096)
        self._buf = resp.split(b"\r\n\r\n", 1)[1]
        self._id = 0

    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("CDP socket closed")
            self._buf += chunk
        out, self._buf = self._buf[:n], self._buf[n:]
        return out

    def _send_text(self, text: str) -> None:
        data = text.encode("utf-8")
        mask = os.urandom(4)
        hdr = bytearray([0x81])
        L = len(data)
        if L < 126:
            hdr.append(0x80 | L)
        elif L < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", L))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", L))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.sock.sendall(bytes(hdr) + masked)

    def _recv_frame(self) -> str:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            payload = self._recv_exact(length)
            if opcode == 1:
                return payload.decode("utf-8")
            elif opcode == 8:
                raise EOFError("CDP closed")

    def call(self, method: str, params: Optional[dict] = None) -> dict:
        self._id += 1
        cid = self._id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv_frame())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result", {})

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def _build_sprite_data_uris(char_spec: dict) -> Dict[str, str]:
    """Pre-render all 6 gestures x (idle, talk) 48x48 pixel-art sprites as PNG data URIs."""
    sprites: Dict[str, str] = {}
    for g in ("point_up", "open_palm", "chin_think", "hands_on_head", "peace_sign", "celebrate"):
        for state, mouth in (("idle", 0.0), ("talk", 0.65)):
            im = render_pixel_avatar(char_spec, emotion="determination", gesture=g, time_sec=0.0, mouth_open=mouth, target_px=288)
            bio = io.BytesIO()
            im.save(bio, format="PNG")
            sprites[f"{g}_{state}"] = "data:image/png;base64," + base64.b64encode(bio.getvalue()).decode("ascii")
    return sprites


def main() -> int:
    parser = argparse.ArgumentParser(description="Browser-grade HyperFrames + Remotion 60fps HTML-to-MP4 renderer.")
    parser.add_argument("--film", required=True)
    parser.add_argument("--outdir", default="build_hyper")
    parser.add_argument("--fps", type=int, default=30, choices=[24, 30, 60])
    parser.add_argument("--theme", default="cream_grid", choices=["cream_grid", "dark_terminal", "editorial_blueprint"])
    parser.add_argument("--overlay", action="store_true", help="Render with transparent background for /edit compositing")
    parser.add_argument("--voice-backend", default="auto")
    parser.add_argument("--skip-html", action="store_true")
    args = parser.parse_args()

    chrome_bin = find_chromium()
    if not chrome_bin:
        print("Chromium not found; falling back cleanly to scripts/kinetic_stage.py (pure Python).", file=sys.stderr)
        return subprocess.call([sys.executable, str(SCRIPT_DIR / "kinetic_stage.py"), "--film", args.film, "--outdir", args.outdir, "--fps", str(args.fps), "--theme", args.theme])

    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    fps = args.fps
    film["meta"]["fps"] = fps
    w, h = 720, 1280

    # 1. Voices + WordBoundary timestamps + Ducked Score
    voices_wav = str(outdir / "voices.wav")
    timing_json = str(outdir / "dialogue_timing.json")
    timing = build_voice_track(film, voices_wav, timing_json, backend=args.voice_backend)
    score_wav = str(outdir / "score_master.wav")
    build_score_from_film(film, score_wav, voices_wav=voices_wav, timing_json=timing_json)

    words_by_shot: Dict[str, list] = {}
    for ev in timing.get("events", []):
        words_by_shot.setdefault(ev["shot_id"], []).extend(ev.get("words", []))

    main_char = film["characters"][0]
    payload = {
        "film": film,
        "fps": fps,
        "theme": args.theme,
        "overlay": args.overlay,
        "wordsByShot": words_by_shot,
        "lipSync": timing.get("lip_sync", {}).get(main_char["id"], []),
        "sprites": _build_sprite_data_uris(main_char),
    }

    total_dur = sum(float(s["duration_sec"]) for s in film["shots"])
    total_frames = max(1, int(round(total_dur * fps)))
    stage_html = (SCRIPT_DIR.parent / "assets" / "hypermotion-stage.html").resolve()
    silent_mp4 = str(outdir / "video_silent.mp4")

    # 2. Pick a free local port & launch headless Chromium
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    with tempfile.TemporaryDirectory() as prof_dir:
        chrome_proc = subprocess.Popen(
            [
                chrome_bin, "--headless=new", "--no-sandbox", "--disable-gpu",
                "--disable-dev-shm-usage", "--hide-scrollbars",
                f"--window-size={w},{h}",
                f"--remote-debugging-port={port}",
                f"--user-data-dir={prof_dir}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

        cdp = None
        ff_proc = None
        try:
            ws_url = None
            for _ in range(40):
                try:
                    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1).read().decode())
                    page = next((t for t in tabs if t.get("type") == "page" and "webSocketDebuggerUrl" in t), None)
                    if page:
                        ws_url = page["webSocketDebuggerUrl"]
                        break
                except Exception:
                    time.sleep(0.15)
            if not ws_url:
                raise RuntimeError("Headless Chromium CDP did not start in time.")

            cdp = MinimalCDP(ws_url)
            cdp.call("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False})
            if args.overlay:
                cdp.call("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})

            # Inject stage HTML directly via Page.setDocumentContent (works even when file:// is blocked!)
            ft = cdp.call("Page.getFrameTree")
            frame_id = ft["frameTree"]["frame"]["id"]
            cdp.call("Page.setDocumentContent", {"frameId": frame_id, "html": stage_html.read_text(encoding="utf-8")})
            for _ in range(30):
                r = cdp.call("Runtime.evaluate", {"expression": "typeof window.__initStage === 'function'", "returnByValue": True})
                if r.get("result", {}).get("value") is True:
                    break
                time.sleep(0.05)

            cdp.call("Runtime.evaluate", {"expression": f"window.__initStage({json.dumps(payload)})"})

            # Pipe MJPEG/PNG browser frames directly into FFmpeg!
            fmt = "png" if args.overlay else "jpeg"
            vcodec_in = "png" if args.overlay else "mjpeg"
            ff_cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-f", "image2pipe", "-vcodec", vcodec_in, "-r", str(fps), "-i", "-",
                "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
                "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                silent_mp4,
            ]
            ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

            shot_params = {"format": fmt} if fmt == "png" else {"format": "jpeg", "quality": 92}
            for f_idx in range(total_frames):
                t_sec = f_idx / float(fps)
                cdp.call("Runtime.evaluate", {"expression": f"window.__seek({f_idx}, {t_sec:.4f})"})
                shot_res = cdp.call("Page.captureScreenshot", shot_params)
                ff_proc.stdin.write(base64.b64decode(shot_res["data"]))

            ff_proc.stdin.close()
            ff_proc.wait()
            if ff_proc.returncode != 0:
                raise RuntimeError(ff_proc.stderr.read().decode("utf-8", errors="replace"))
        finally:
            if cdp:
                cdp.close()
            chrome_proc.terminate()
            try:
                chrome_proc.wait(timeout=5)
            except Exception:
                chrome_proc.kill()

    master_mp4 = str(outdir / "master_hypermotion.mp4")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", silent_mp4, "-i", score_wav,
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart", "-shortest", master_mp4,
    ])
    print(f"Mastered Browser-Grade HyperMotion MP4 ({fps}fps, {w}x{h}): {master_mp4}")

    qa_script = SCRIPT_DIR / "qa_audit.py"
    if qa_script.is_file():
        subprocess.run([sys.executable, str(qa_script), master_mp4, "--outdir", str(outdir)])

    if not args.skip_html:
        slug = "".join(c if c.isalnum() else "_" for c in film["meta"]["title"].lower()).strip("_") or "hypermotion"
        subprocess.check_call([
            sys.executable, str(SCRIPT_DIR / "package_html_cinema.py"),
            "--video", master_mp4, "--title", film["meta"]["title"],
            "--description", film["meta"].get("logline", "Browser-grade HyperMotion reel."),
            "--output", str(outdir / f"{slug}_hypermotion.html"),
        ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
