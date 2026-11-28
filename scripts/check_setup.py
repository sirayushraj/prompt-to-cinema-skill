#!/usr/bin/env python3
"""
check_setup.py - Universal Pre-Flight Environment Checker for All AI Agents (v12.0).

Inspired by Moh4696/cinematic-skill's check_setup.py. Run this once in any agent
(Claude Code, Cursor, Codex, Gemini CLI, Antigravity, OpenCode, or local 5B Ollama)
to verify Python, Pillow, NumPy, FFmpeg/FFprobe, libass, Chromium, and edge-tts.
"""

import importlib
import json
import shutil
import subprocess
import sys


def _has_module(name: str) -> bool:
    try:
        importlib.import_module(name)
        return True
    except Exception:
        return False


def _has_libass() -> bool:
    if not shutil.which("ffmpeg"):
        return False
    res = subprocess.run(["ffmpeg", "-filters"], capture_output=True, text=True)
    return " ass " in res.stdout


def main() -> int:
    chromium = next((shutil.which(b) for b in ("chromium", "chromium-browser", "google-chrome", "chrome") if shutil.which(b)), None)
    status = {
        "python": sys.version.split()[0],
        "required": {
            "pillow": _has_module("PIL"),
            "numpy": _has_module("numpy"),
            "ffmpeg": bool(shutil.which("ffmpeg")),
            "ffprobe": bool(shutil.which("ffprobe")),
            "libass_captions": _has_libass(),
        },
        "recommended": {
            "edge_tts_neural_voices": _has_module("edge_tts"),
            "jsonschema": _has_module("jsonschema"),
            "chromium_hypermotion": bool(chromium),
            "whisper_transcription": bool(shutil.which("whisper")),
        },
        "modes_ready": {},
    }
    req_ok = all(status["required"].values())
    status["modes_ready"] = {
        "/cinema_narrative": req_ok,
        "/cinema_documentary_board": req_ok,
        "/reel_kinetic_stage": req_ok,
        "/reel_hypermotion_chromium": req_ok and status["recommended"]["chromium_hypermotion"],
        "/edit_pro_editor": req_ok,
    }
    print(json.dumps(status, indent=2))
    return 0 if req_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
