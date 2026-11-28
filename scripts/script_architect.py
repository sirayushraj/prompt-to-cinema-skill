#!/usr/bin/env python3
"""
script_architect.py — High-Retention 9-Beat Reel Scriptwriter & Voice-Tightening Auto-Director (v30.0)
Builds agency-grade production scripts (SCRIPT.md) + multi-track timeline.json + synced MP4s
using the 9-Beat Viral Retention Architecture:
  1. HOOK                  (0.0-2.5s: scroll-stopping pattern interrupt + instant stakes)
  2. LOCK-IN ZONE          (2.5-6.0s: validate promise + open curiosity loop past 5s drop-off)
  3. BODY BLOCK 1          (first concrete proof / visual demonstration)
  4. RE-HOOK 1             (attention reset: contrast flip + whip/flash pattern interrupt)
  5. BODY BLOCK 2          (deeper mechanism / live transformation)
  6. RE-HOOK 2             (second tension spike / counter-intuitive reveal)
  7. BODY BLOCK 3 [opt]    (final clincher / real-world payoff for 30-60s reels)
  8. CLOSING      [opt]    (identity echo bookending the Hook)
  9. CTA + LEAD MAGNET     (aligned keyword / free asset CTA—never generic "follow for more")
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from color_grade import GRADES
from motion_engine import readability_hold_sec
from sound_engine import resolve_studio_sfx
from timeline_engine import probe_audio_duration, render_timeline

# 9-Beat High-Retention Reel Architecture:
# (stage_name, retention_goal, visual_camera_direction, sfx_query, transition, default_sec, optional)
REEL_RETENTION_BLUEPRINT = [
    (
        "HOOK",
        "Stop the scroll in <1.5s with high-contrast visual tension and an immediate stake.",
        "Fast 3D camera whip push-in (180-deg shutter blur) locking dead-center on the core visual conflict; pure obsidian studio backdrop with sharp specular rim light.",
        "impact",
        "fade",
        2.6,
        False,
    ),
    (
        "LOCK-IN ZONE",
        "Confirm the promise and open a curiosity loop so viewers commit past the 5-second drop-off.",
        "Controlled 3D dolly reveal pulling slightly back to expose the full system/stakes; Inter Display kinetic baseline wipe inside 9:16 safe margins.",
        "swoosh",
        "whip_left",
        3.4,
        False,
    ),
    (
        "BODY BLOCK 1",
        "Deliver the first concrete proof or visual demonstration (zero abstract filler).",
        "Layered 3D UI/subject demonstration with animated callout progression, real motion paths, and subtle depth-of-field rack focus.",
        "camera click",
        "light_leak",
        5.0,
        False,
    ),
    (
        "RE-HOOK 1",
        "Reset viewer attention with an unexpected twist, contrast flip, or myth-bust.",
        "Abrupt Apple-style high-contrast backdrop flip (obsidian -> gallery warm alabaster) + damped impact camera shake to shatter visual monotony.",
        "cinestrike",
        "whip_up",
        2.5,
        False,
    ),
    (
        "BODY BLOCK 2",
        "Escalate with the deeper mechanism, live split-screen proof, or tangible before/after.",
        "Dynamic 3D split-view dolly showing live cause-and-effect transformation with synchronized keyframe ticks and glowing connector beam.",
        "rising sweep",
        "light_leak",
        5.2,
        False,
    ),
    (
        "RE-HOOK 2",
        "Second tension spike right before the final payoff so retention stays flat into the CTA.",
        "Tight macro zoom-in (200% off-bleed framing) paired with a 0.4s audio vacuum/breath before the reveal hit.",
        "riser",
        "iris_bloom",
        2.4,
        False,
    ),
    (
        "BODY BLOCK 3",
        "Optional clincher: real-world result, proof metric, or final synthesis (for 30-60s reels).",
        "Continuous documentary-board camera sweep connecting the final proof node with a warm volumetric spotlight and subtle golden halation.",
        "success tap",
        "whip_left",
        4.6,
        True,
    ),
    (
        "CLOSING",
        "Optional identity echo that bookends the opening Hook with quiet authority.",
        "Slow 3D pull-out settling into pure obsidian negative space with mirrored glass floor reflection and calm breathing light.",
        "soft whoosh",
        "light_leak",
        3.0,
        True,
    ),
    (
        "CTA + ALIGNED LEAD MAGNET",
        "Convert high-intent viewers with a single specific action tied to a directly relevant free asset.",
        "Refined studio hero lockup displaying the exact Lead Magnet card/badge with Inter Display tracking and a clean low-end finish + UI ping.",
        "product reveal",
        "light_leak",
        3.6,
        False,
    ),
]


def _pick_grade_from_text(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ("gold", "luxury", "watch", "flagship", "perfume", "jewelry")):
        return "luxury_gold"
    if any(k in low for k in ("dark", "thriller", "horror", "night", "crime", "mystery", "shadow")):
        return "midnight_teal"
    if any(k in low for k in ("black and white", "monochrome", "portrait", "editorial", "magazine")):
        return "silver_mono"
    if any(k in low for k in ("saas", "app", "code", "software", "premiere", "after effects", "ai", "tech")):
        return "apple_studio"
    if any(k in low for k in ("story", "memory", "hope", "warm", "journey", "life")):
        return "warm_editorial"
    return "kodak_2383"


def _distill_headline(sentence: str, max_words: int = 5) -> str:
    clean = re.sub(r"[^A-Za-z0-9\s'×\-]", "", sentence).strip()
    words = clean.split()
    if not words:
        return "STOP SCROLLING"
    return " ".join(words[:max_words]).upper()


def _select_stages(include_block3: bool = False, include_closing: bool = False) -> List[tuple]:
    out = []
    for st in REEL_RETENTION_BLUEPRINT:
        name, is_opt = st[0], st[6]
        if is_opt:
            if name == "BODY BLOCK 3" and not include_block3:
                continue
            if name == "CLOSING" and not include_closing:
                continue
        out.append(st)
    return out


def _map_passage_to_stages(
    passage: str,
    stages: List[tuple],
    lead_magnet: str,
) -> List[Dict[str, Any]]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", passage.strip()) if s.strip()]
    if not sents:
        sents = ["Most videos lose viewers in the first three seconds."]

    beats: List[Dict[str, Any]] = []
    n_content = len(stages) - 1  # reserve final stage for CTA + Lead Magnet
    for idx, st in enumerate(stages):
        name, goal, cam, sfx_q, trans, def_dur, _ = st
        if name == "CTA + ALIGNED LEAD MAGNET":
            vo = lead_magnet
            hl = _distill_headline(lead_magnet, max_words=4)
            sub = lead_magnet[:64]
            dur = max(def_dur, readability_hold_sec(vo))
        else:
            # Map sentences proportionally across stages with crisp re-hook connectors
            s_i = min(len(sents) - 1, int(idx * len(sents) / max(1, n_content)))
            base_line = sents[s_i]
            if name == "RE-HOOK 1":
                vo = f"Here's the part most people miss: {base_line}"
                hl = "WAIT—LOOK CLOSER."
            elif name == "RE-HOOK 2":
                vo = f"And this is where everything changes: {base_line}"
                hl = "THE REAL SHIFT."
            elif name == "LOCK-IN ZONE":
                vo = f"Stay with me—in the next few seconds, you'll see why. {base_line}"
                hl = "HERE'S WHY IT WORKS"
            else:
                vo = base_line
                hl = _distill_headline(base_line, max_words=5)
            sub = base_line[:62]
            dur = max(def_dur, min(6.2, readability_hold_sec(vo)))
        beats.append({
            "stage": name,
            "retention_goal": goal,
            "camera": cam,
            "sfx_query": sfx_q,
            "transition": trans,
            "duration": round(dur, 2),
            "headline": hl,
            "sub_label": sub,
            "voiceover": vo,
        })
    return beats


# ---------------------------------------------------------------------------
# Intelligent Voice Dead-Air Trimmer (Cuts Empty Silences, Preserves 0.16s Breaths)
# ---------------------------------------------------------------------------
def trim_voice_dead_air(
    audio_path: str,
    out_wav: str,
    min_silence_s: float = 0.42,
    keep_breath_s: float = 0.16,
    noise_db: str = "-32dB",
) -> Dict[str, Any]:
    orig_dur = probe_audio_duration(audio_path)
    res = subprocess.run(
        ["ffmpeg", "-i", audio_path, "-af", f"silencedetect=noise={noise_db}:d={min_silence_s}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    silences: List[Tuple[float, float]] = []
    cur_s: Optional[float] = None
    for ln in res.stderr.splitlines():
        m1 = re.search(r"silence_start:\s*([0-9.]+)", ln)
        m2 = re.search(r"silence_end:\s*([0-9.]+)", ln)
        if m1:
            cur_s = float(m1.group(1))
        elif m2 and cur_s is not None:
            silences.append((cur_s, float(m2.group(1))))
            cur_s = None
    if cur_s is not None:
        silences.append((cur_s, orig_dur))

    keep: List[Tuple[float, float]] = []
    pos = 0.0
    for s0, s1 in silences:
        seg_end = min(orig_dur, s0 + keep_breath_s * 0.5)
        if seg_end - pos > 0.25:
            keep.append((round(pos, 3), round(seg_end, 3)))
        pos = max(pos, s1 - keep_breath_s * 0.5)
    if orig_dur - pos > 0.25:
        keep.append((round(pos, 3), round(orig_dur, 3)))
    if not keep:
        keep = [(0.0, round(orig_dur, 3))]

    fc_parts, concat_in, remapped_phrases = [], [], []
    new_cursor = 0.0
    for i, (st, en) in enumerate(keep):
        dur = max(0.15, en - st)
        fc_parts.append(
            f"[0:a]atrim=start={st:.3f}:end={en:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.015,afade=t=out:st={max(0.01, dur - 0.015):.3f}:d=0.015[a{i}]"
        )
        concat_in.append(f"[a{i}]")
        remapped_phrases.append((round(new_cursor, 2), round(new_cursor + dur, 2)))
        new_cursor += dur

    fc_parts.append(f"{''.join(concat_in)}concat=n={len(keep)}:v=0:a=1,highpass=f=80,loudnorm=I=-14:TP=-1.2:LRA=9[out]")
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", audio_path,
        "-filter_complex", ";".join(fc_parts),
        "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out_wav,
    ])
    new_dur = probe_audio_duration(out_wav)
    return {
        "orig_dur": round(orig_dur, 2),
        "new_dur": round(new_dur, 2),
        "dead_air_cut_sec": round(max(0.0, orig_dur - new_dur), 2),
        "kept_segments": keep,
        "remapped_phrases": remapped_phrases,
    }


def _try_whisper_transcribe(audio_path: str) -> List[Dict[str, Any]]:
    try:
        from faster_whisper import WhisperModel  # type: ignore
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segs, _ = model.transcribe(audio_path)
        return [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs if s.text.strip()]
    except Exception:
        return []


def build_script_and_timeline(
    beats: List[Dict[str, Any]],
    title: str,
    aspect: str = "9:16",
    fps: int = 30,
    grade: str = "apple_studio",
    lead_magnet: str = "",
    voice_path: str = "",
    music_path: str = "",
    trim_report: Optional[Dict[str, Any]] = None,
) -> Tuple[str, Dict[str, Any]]:
    dims = {"9:16": "1080x1920", "16:9": "1920x1080", "1:1": "1080x1080"}[aspect]
    total_dur = round(sum(float(b["duration"]) for b in beats), 2)

    md_lines = [
        f"# [{total_dur:.1f}-SECOND HIGH-RETENTION REEL SCRIPT: {title.upper()}]",
        "",
        f"**Format:** {aspect} ({dims}), {fps}fps | **Typography:** `Inter Display` (9:16 safe margins) | **Color Grade:** `{grade}` | **Audio:** `-14 LUFS`",
        f"**Retention Architecture:** `{' -> '.join(b['stage'] for b in beats)}`",
    ]
    if lead_magnet:
        md_lines.append(f"**Aligned Lead Magnet:** {lead_magnet}")
    if trim_report:
        md_lines.append(
            f"**Voice Tightening:** Original `{trim_report['orig_dur']}s` -> Tightened `{trim_report['new_dur']}s` "
            f"(cut `{trim_report['dead_air_cut_sec']}s` of dead air, preserving 0.16s natural breaths)."
        )
    md_lines.append("")

    video_clips = []
    sfx_tracks = []
    cursor = 0.0
    for idx, b in enumerate(beats):
        dur = round(float(b["duration"]), 2)
        st = round(cursor, 2)
        en = round(cursor + dur, 2)
        cursor = en

        sfx_hit = resolve_studio_sfx(b["sfx_query"])
        sfx_name = sfx_hit["path"].name if sfx_hit else f"procedural {b['sfx_query']}"
        if sfx_hit:
            sfx_tracks.append({"at": max(0.0, st - 0.05 if idx > 0 else 0.08), "query": b["sfx_query"], "file": str(sfx_hit["path"]), "volume": 0.68})

        md_lines.extend([
            f"### [{st:.1f}s - {en:.1f}s | {b['stage']}]",
            f"- **Retention Goal:** {b['retention_goal']}",
            f"- **Visuals & Camera:** {b['camera']}",
            f"- **On-Screen Text:** \"{b['headline']}\" (Inter Display Bold, tight tracking) + \"{b['sub_label']}\" (clean sub-label inside safe frame).",
            f"- **Voiceover:** \"{b['voiceover']}\"",
            f"- **Audio & SFX:** `{sfx_name}` (sidechain-ducked bed) | **Transition:** `{b['transition']}` | **Grade:** `{grade}`",
            "",
        ])

        video_clips.append({
            "id": f"scene_{idx + 1}",
            "stage": b["stage"],
            "start": st,
            "end": en,
            "duration": dur,
            "headline": b["headline"],
            "subtitle": b["sub_label"],
            "voiceover": b["voiceover"],
            "camera": b["camera"],
            "transition": b["transition"],
        })

    timeline = {
        "version": "30.0.0",
        "meta": {"title": title, "aspect": aspect, "fps": fps, "duration": round(cursor, 2), "color_grade": grade, "lead_magnet": lead_magnet},
        "tracks": {
            "video": video_clips,
            "audio_voice": str(Path(voice_path).resolve()) if voice_path else "",
            "audio_music": str(Path(music_path).resolve()) if music_path else "",
            "audio_sfx": sfx_tracks,
        },
    }
    return "\n".join(md_lines) + "\n", timeline


def main() -> int:
    ap = argparse.ArgumentParser(description="High-Retention 9-Beat Reel Scriptwriter & Voice-Tightening Auto-Director (v30.0).")
    ap.add_argument("--passage", default="", help="Raw story/paragraph text to convert into 9-beat SCRIPT.md + timeline.json")
    ap.add_argument("--passage-file", default="", help="Path to .txt/.md passage file")
    ap.add_argument("--from-voice", default="", help="Raw voice audio (.mp3/.wav/.m4a) to trim dead air, script, and sync")
    ap.add_argument("--title", default="STUDIO REEL")
    ap.add_argument("--lead-magnet", default="Comment 'BLUEPRINT' and I'll send you the exact free template pack.")
    ap.add_argument("--include-block3", action="store_true", help="Include optional BODY BLOCK 3 (recommended for 30-60s reels)")
    ap.add_argument("--include-closing", action="store_true", help="Include optional CLOSING echo before CTA")
    ap.add_argument("--aspect", default="9:16", choices=["9:16", "16:9", "1:1"])
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--grade", default="", choices=[""] + list(GRADES.keys()))
    ap.add_argument("--music", default="")
    ap.add_argument("--outdir", default="build_script")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--export-gif", action="store_true")
    args = ap.parse_args()

    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)

    passage = args.passage.strip()
    if args.passage_file and Path(args.passage_file).is_file():
        passage = Path(args.passage_file).read_text(encoding="utf-8").strip()

    stages = _select_stages(include_block3=args.include_block3, include_closing=args.include_closing)
    voice_for_tl = ""
    trim_rep = None

    if args.from_voice:
        tight_wav = str(out / "voice_tight.wav")
        trim_rep = trim_voice_dead_air(args.from_voice, tight_wav)
        voice_for_tl = tight_wav
        w_segs = _try_whisper_transcribe(tight_wav)
        if w_segs:
            full_text = " ".join(s["text"] for s in w_segs)
            beats = _map_passage_to_stages(full_text, stages, args.lead_magnet)
        else:
            phrases = trim_rep["remapped_phrases"]
            beats = []
            for idx, (st, en) in enumerate(phrases):
                arch = stages[min(idx, len(stages) - 1)]
                beats.append({
                    "stage": arch[0],
                    "retention_goal": arch[1],
                    "camera": arch[2],
                    "sfx_query": arch[3],
                    "transition": arch[4],
                    "duration": round(max(1.2, en - st), 2),
                    "headline": f"{args.title.upper()}" if idx == 0 else arch[0],
                    "sub_label": f"Synced phrase {idx + 1} ({st:.1f}s - {en:.1f}s)",
                    "voiceover": f"[Spoken phrase {idx + 1}: {st:.1f}s - {en:.1f}s]",
                })
        chosen_grade = args.grade or "apple_studio"
    elif passage:
        beats = _map_passage_to_stages(passage, stages, args.lead_magnet)
        chosen_grade = args.grade or _pick_grade_from_text(passage)
    else:
        raise SystemExit("Provide --passage, --passage-file, or --from-voice")

    script_md, timeline = build_script_and_timeline(
        beats, title=args.title, aspect=args.aspect, fps=args.fps, grade=chosen_grade,
        lead_magnet=args.lead_magnet, voice_path=voice_for_tl, music_path=args.music, trim_report=trim_rep,
    )
    (out / "SCRIPT.md").write_text(script_md, encoding="utf-8")
    (out / "timeline.json").write_text(json.dumps(timeline, indent=2) + "\n", encoding="utf-8")
    print(f"Script Architect v30.0 generated: {out / 'SCRIPT.md'} ({len(beats)} retention beats, {timeline['meta']['duration']}s, grade={chosen_grade})")
    if trim_rep:
        print(f"Voice Dead-Air Tightened: {trim_rep['orig_dur']}s -> {trim_rep['new_dur']}s (cut {trim_rep['dead_air_cut_sec']}s)")
    if args.render:
        mp4, stats = render_timeline(timeline, str(out), export_gif=args.export_gif)
        print(f"Synced video rendered: {mp4} (rendered={stats['rendered']}, cache_hits={stats['cache_hits']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
