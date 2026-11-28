#!/usr/bin/env python3
"""
motion_engine.py — Universal Motion Craft & Physics Engine (v24.0)
Unifies core motion primitives from:
  - LottieFiles/motion-design-skill (4 Personalities, Material Physics, 1/3 Rule, Emotion Map)
  - lemomo-ai/lemo-opuscar (Readability Hold Formula, 2-Silence/J-Cut Pacing)
  - franciscop/ola (Velocity-Preserving Smooth Value Interpolation)
  - motiondivision/motion (Damped Harmonic Springs, FLIP Layout Transitions, Reduced Motion)
  - motion-canvas/motion-canvas (Declarative Timeline: chain / parallel / stagger)
  - juliangarnier/anime & Shifty/TweenJS (Cubic Bezier, Min-Jerk, Stagger Budgets < 500ms)
  - ManimCommunity/manim (Progressive Stroke Draw-On & Polyline Path Morphing)
  - drawcall/Proton (Seeded 2D Particle Emitter with Embers, Dust, Sparks, Snow, Bokeh, Ink Bloom)
Zero external dependencies beyond stdlib + Pillow/NumPy.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None
    ImageDraw = None


# ---------------------------------------------------------------------------
# 1. LottieFiles Motion Personalities, Material Physics & Emotion Map
# ---------------------------------------------------------------------------

MOTION_PERSONALITIES: Dict[str, dict] = {
    "playful": {
        "duration_ms": (150, 300),
        "bezier": (0.175, 0.885, 0.32, 1.275),  # ease-out-back
        "overshoot": 0.15,
        "stiffness": 280.0,
        "damping": 16.0,
        "keywords": ["fun", "whimsical", "bouncy", "creator", "explainer", "stickman"],
    },
    "premium": {
        "duration_ms": (350, 600),
        "bezier": (0.4, 0.0, 0.2, 1.0),  # editorial luxury
        "overshoot": 0.0,
        "stiffness": 140.0,
        "damping": 24.0,
        "keywords": ["editorial", "luxury", "minimal", "thriller", "cinema", "drama"],
    },
    "corporate": {
        "duration_ms": (200, 400),
        "bezier": (0.2, 0.0, 0.0, 1.0),  # MD3 standard
        "overshoot": 0.02,
        "stiffness": 210.0,
        "damping": 24.0,
        "keywords": ["clean", "professional", "business", "dashboard", "data", "tech"],
    },
    "energetic": {
        "duration_ms": (100, 250),
        "bezier": (0.05, 0.7, 0.1, 1.0),  # MD3 emphasized / expo feel
        "overshoot": 0.22,
        "stiffness": 360.0,
        "damping": 15.0,
        "keywords": ["dynamic", "bold", "viral", "hype", "sports", "reel", "action"],
    },
}

MATERIAL_PHYSICS: Dict[str, dict] = {
    "rigid": {"duration_scale": 1.2, "overshoot": 0.0, "damping_mult": 1.3},
    "elastic": {"duration_scale": 0.8, "overshoot": 0.20, "damping_mult": 0.65},
    "fluid": {"duration_scale": 1.5, "overshoot": 0.05, "damping_mult": 0.95},
    "paper": {"duration_scale": 1.0, "overshoot": 0.04, "damping_mult": 1.05},
    "gas": {"duration_scale": 2.0, "overshoot": 0.0, "damping_mult": 1.5},
    "glass": {"duration_scale": 0.9, "overshoot": 0.0, "damping_mult": 1.2},
}

EMOTION_MOTION_MAP: Dict[str, dict] = {
    "joy": {"path": "arc_up", "bezier": (0.175, 0.885, 0.32, 1.275), "duration_s": 0.30},
    "calm": {"path": "gentle_curve", "bezier": (0.37, 0.0, 0.63, 1.0), "duration_s": 0.75},
    "urgency": {"path": "straight", "bezier": (0.0, 0.0, 0.2, 1.0), "duration_s": 0.16},
    "sadness": {"path": "droop", "bezier": (0.65, 0.0, 0.35, 1.0), "duration_s": 0.90},
    "surprise": {"path": "radial", "bezier": (0.16, 1.0, 0.3, 1.0), "duration_s": 0.22},
    "elegance": {"path": "long_arc", "bezier": (0.4, 0.0, 0.2, 1.0), "duration_s": 0.55},
    "playfulness": {"path": "arc_bounce", "bezier": (0.175, 0.885, 0.32, 1.275), "duration_s": 0.28},
}

NAMED_BEZIERS: Dict[str, Tuple[float, float, float, float]] = {
    "md3_standard": (0.2, 0.0, 0.0, 1.0),
    "md3_emphasized": (0.05, 0.7, 0.1, 1.0),
    "md3_accelerate": (0.3, 0.0, 1.0, 1.0),
    "apple_hig": (0.25, 0.1, 0.25, 1.0),
    "gentle_float": (0.4, 0.0, 0.2, 1.0),
    "bounce_settle": (0.175, 0.885, 0.32, 1.275),
    "ease_out_expo": (0.16, 1.0, 0.3, 1.0),
    "ease_in_cubic": (0.32, 0.0, 0.67, 0.0),
    "ease_out_cubic": (0.33, 1.0, 0.68, 1.0),
}


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def cubic_bezier(t: float, x1: float, y1: float, x2: float, y2: float) -> float:
    """Evaluate CSS cubic-bezier(x1, y1, x2, y2) at normalized time t in [0, 1]."""
    t = clamp(t, 0.0, 1.0)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0

    # Newton-Raphson solve for parameter u where Bx(u) = t
    u = t
    for _ in range(6):
        inv = 1.0 - u
        bx = 3.0 * inv * inv * u * x1 + 3.0 * inv * u * u * x2 + u * u * u
        dbx = 3.0 * inv * inv * x1 + 6.0 * inv * u * (x2 - x1) + 3.0 * u * u * (1.0 - x2)
        if abs(dbx) < 1e-6:
            break
        u = clamp(u - (bx - t) / dbx, 0.0, 1.0)
    inv = 1.0 - u
    return 3.0 * inv * inv * u * y1 + 3.0 * inv * u * u * y2 + u * u * u


def min_jerk(t: float) -> float:
    """Minimum-jerk trajectory (JDhruv14/line-art-animation) for natural biological motion."""
    t = clamp(t, 0.0, 1.0)
    return t * t * t * (10.0 - 15.0 * t + 6.0 * t * t)


def ease_personality(t: float, personality: str = "premium", direction: str = "enter") -> float:
    """Directional easing: enter decelerates (ease-out), exit accelerates (ease-in)."""
    t = clamp(t, 0.0, 1.0)
    if direction == "exit":
        return cubic_bezier(t, *NAMED_BEZIERS["md3_accelerate"])
    cfg = MOTION_PERSONALITIES.get(personality, MOTION_PERSONALITIES["premium"])
    return cubic_bezier(t, *cfg["bezier"])


def stagger_delays(count: int, pattern: str = "standard", max_budget_s: float = 0.48) -> List[float]:
    """LottieFiles + Anime.js stagger scheduler enforcing <500ms total stagger budget."""
    if count <= 1:
        return [0.0]
    base_ms = {"micro": 30.0, "standard": 70.0, "dramatic": 140.0, "wave": 45.0}.get(pattern, 70.0)
    step = base_ms / 1000.0
    total = step * (count - 1)
    if total > max_budget_s:
        step = max_budget_s / (count - 1)
    return [round(i * step, 4) for i in range(count)]


def readability_hold_sec(text: str, is_title_card: bool = False, spoken_sec: float = 0.0) -> float:
    """
    lemomo-ai/lemo-opuscar readability hold rule:
      - English: letters / 15 + 1.5s, minimum 1.8s, never shorter than spoken + 0.6s
      - Title card: minimum 4.0s
    """
    clean = "".join(ch for ch in (text or "") if not ch.isspace())
    cjk_count = sum(1 for ch in clean if "\u4e00" <= ch <= "\u9fff")
    if cjk_count > len(clean) * 0.35:
        base = cjk_count / 4.5 + 1.5
    else:
        base = len(clean) / 15.0 + 1.5
    hold = max(1.8, base, spoken_sec + 0.6 if spoken_sec > 0 else 0.0)
    if is_title_card:
        hold = max(4.0, hold)
    return round(hold, 2)


# ---------------------------------------------------------------------------
# 2. Motion (motiondivision/motion) — Spring Physics & FLIP Layout Transitions
# ---------------------------------------------------------------------------

def spring_eval(
    t: float,
    stiffness: float = 180.0,
    damping: float = 20.0,
    mass: float = 1.0,
    initial_velocity: float = 0.0,
) -> float:
    """Analytical damped harmonic spring returning 0 -> 1 over time t (seconds)."""
    if t <= 0.0:
        return 0.0
    omega0 = math.sqrt(max(1e-4, stiffness / max(1e-4, mass)))
    zeta = damping / (2.0 * math.sqrt(max(1e-4, stiffness * mass)))
    x0 = -1.0  # displacement from target 1.0
    v0 = initial_velocity

    if zeta < 1.0:  # underdamped (overshoot)
        wd = omega0 * math.sqrt(1.0 - zeta * zeta)
        env = math.exp(-zeta * omega0 * t)
        a = x0
        b = (v0 + zeta * omega0 * x0) / wd
        x = env * (a * math.cos(wd * t) + b * math.sin(wd * t))
    elif abs(zeta - 1.0) < 1e-4:  # critically damped
        env = math.exp(-omega0 * t)
        x = env * (x0 + (v0 + omega0 * x0) * t)
    else:  # overdamped
        s = math.sqrt(zeta * zeta - 1.0)
        r1 = -omega0 * (zeta - s)
        r2 = -omega0 * (zeta + s)
        c2 = (v0 - r1 * x0) / (r2 - r1)
        c1 = x0 - c2
        x = c1 * math.exp(r1 * t) + c2 * math.exp(r2 * t)
    return 1.0 + x


def flip_rect(
    rect_from: Tuple[float, float, float, float],
    rect_to: Tuple[float, float, float, float],
    progress: float,
    reduced_motion: bool = False,
) -> Tuple[float, float, float, float]:
    """FLIP layout transition (x, y, w, h) with optional reduced-motion support."""
    if reduced_motion:
        return rect_to if progress >= 0.5 else rect_from
    return tuple(rect_from[i] + (rect_to[i] - rect_from[i]) * progress for i in range(4))  # type: ignore


def arc_position(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    progress: float,
    arc_height: float = -24.0,
) -> Tuple[float, float]:
    """LottieFiles arc-path movement (never robotic straight lines for organic elements)."""
    u = clamp(progress, 0.0, 1.0)
    mx = (p0[0] + p1[0]) * 0.5
    my = (p0[1] + p1[1]) * 0.5 + arc_height
    inv = 1.0 - u
    x = inv * inv * p0[0] + 2.0 * inv * u * mx + u * u * p1[0]
    y = inv * inv * p0[1] + 2.0 * inv * u * my + u * u * p1[1]
    return (x, y)


# ---------------------------------------------------------------------------
# 3. Ola (franciscop/ola) — Velocity-Preserving Smooth Value Interpolation
# ---------------------------------------------------------------------------

class OlaValue:
    """
    Smooth real-time value interpolator inspired by franciscop/ola.
    Preserves velocity/slope when target changes mid-flight (zero sharp turns).
    """

    def __init__(self, initial: float = 0.0, smooth_time: float = 0.25):
        self.value = float(initial)
        self.target = float(initial)
        self.velocity = 0.0
        self.smooth_time = max(0.02, float(smooth_time))

    def set(self, new_target: float) -> None:
        self.target = float(new_target)

    def step(self, dt: float) -> float:
        """Critically damped spring integration (SmoothDamp) preserving velocity."""
        dt = max(1e-4, float(dt))
        omega = 2.0 / self.smooth_time
        x = omega * dt
        exp_term = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
        change = self.value - self.target
        temp = (self.velocity + omega * change) * dt
        self.velocity = (self.velocity - omega * temp) * exp_term
        self.value = self.target + (change + temp) * exp_term
        return self.value


# ---------------------------------------------------------------------------
# 4. Motion Canvas — Declarative Timeline (chain / parallel / stagger)
# ---------------------------------------------------------------------------

@dataclass
class TrackClip:
    name: str
    start: float
    duration: float
    personality: str = "premium"
    direction: str = "enter"

    def progress(self, t: float) -> float:
        if t <= self.start:
            return 0.0
        if t >= self.start + self.duration:
            return 1.0
        raw = (t - self.start) / max(1e-4, self.duration)
        return ease_personality(raw, self.personality, self.direction)


class MotionTimeline:
    """Generator-inspired declarative timeline (chain, parallel, stagger, wait)."""

    def __init__(self, personality: str = "premium"):
        self.personality = personality
        self.cursor = 0.0
        self.clips: Dict[str, TrackClip] = {}

    def wait(self, sec: float) -> "MotionTimeline":
        self.cursor += max(0.0, sec)
        return self

    def chain(self, name: str, duration: float, direction: str = "enter") -> "MotionTimeline":
        self.clips[name] = TrackClip(name, self.cursor, duration, self.personality, direction)
        self.cursor += duration
        return self

    def parallel(self, items: Sequence[Tuple[str, float]], direction: str = "enter") -> "MotionTimeline":
        max_d = 0.0
        for name, dur in items:
            self.clips[name] = TrackClip(name, self.cursor, dur, self.personality, direction)
            max_d = max(max_d, dur)
        self.cursor += max_d
        return self

    def stagger(
        self,
        names: Sequence[str],
        duration: float,
        pattern: str = "standard",
        direction: str = "enter",
    ) -> "MotionTimeline":
        delays = stagger_delays(len(names), pattern=pattern)
        end_t = self.cursor
        for name, d in zip(names, delays):
            self.clips[name] = TrackClip(name, self.cursor + d, duration, self.personality, direction)
            end_t = max(end_t, self.cursor + d + duration)
        self.cursor = end_t
        return self

    def at(self, name: str, t: float) -> float:
        clip = self.clips.get(name)
        return clip.progress(t) if clip else 0.0


# ---------------------------------------------------------------------------
# 5. Manim — Progressive Vector Stroke Draw-On & Polyline Morphing
# ---------------------------------------------------------------------------

def _polyline_lengths(pts: Sequence[Tuple[float, float]]) -> Tuple[List[float], float]:
    cum = [0.0]
    total = 0.0
    for i in range(1, len(pts)):
        d = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        total += d
        cum.append(total)
    return cum, total


def resample_polyline(pts: Sequence[Tuple[float, float]], n: int = 48) -> List[Tuple[float, float]]:
    """Resample a polyline into n evenly spaced vertices for clean Manim morphing."""
    if len(pts) < 2 or n < 2:
        return list(pts)
    cum, total = _polyline_lengths(pts)
    if total < 1e-6:
        return [pts[0]] * n
    out: List[Tuple[float, float]] = []
    idx = 0
    for i in range(n):
        target = (i / (n - 1)) * total
        while idx < len(cum) - 2 and cum[idx + 1] < target:
            idx += 1
        seg_len = max(1e-6, cum[idx + 1] - cum[idx])
        frac = clamp((target - cum[idx]) / seg_len, 0.0, 1.0)
        x = pts[idx][0] + (pts[idx + 1][0] - pts[idx][0]) * frac
        y = pts[idx][1] + (pts[idx + 1][1] - pts[idx][1]) * frac
        out.append((x, y))
    return out


def trim_polyline(
    pts: Sequence[Tuple[float, float]],
    progress: float,
    start_frac: float = 0.0,
) -> List[Tuple[float, float]]:
    """Return the visible sub-polyline from start_frac to progress (Manim Create / stroke-dashoffset)."""
    if len(pts) < 2:
        return list(pts)
    p0 = clamp(start_frac, 0.0, 1.0)
    p1 = clamp(progress, 0.0, 1.0)
    if p1 <= p0:
        return []
    cum, total = _polyline_lengths(pts)
    if total < 1e-6:
        return list(pts)

    d0, d1 = p0 * total, p1 * total
    out: List[Tuple[float, float]] = []

    def sample_at(dist: float) -> Tuple[float, float]:
        for i in range(len(cum) - 1):
            if cum[i + 1] >= dist:
                seg = max(1e-6, cum[i + 1] - cum[i])
                f = clamp((dist - cum[i]) / seg, 0.0, 1.0)
                return (
                    pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f,
                    pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f,
                )
        return pts[-1]

    out.append(sample_at(d0))
    for i in range(1, len(pts) - 1):
        if d0 < cum[i] < d1:
            out.append(pts[i])
    out.append(sample_at(d1))
    return out


def morph_polyline(
    pts_a: Sequence[Tuple[float, float]],
    pts_b: Sequence[Tuple[float, float]],
    progress: float,
    samples: int = 48,
) -> List[Tuple[float, float]]:
    """Smoothly morph polyline A into polyline B (Manim Transform)."""
    ra = resample_polyline(pts_a, samples)
    rb = resample_polyline(pts_b, samples)
    u = clamp(progress, 0.0, 1.0)
    return [(ra[i][0] + (rb[i][0] - ra[i][0]) * u, ra[i][1] + (rb[i][1] - ra[i][1]) * u) for i in range(samples)]


# ---------------------------------------------------------------------------
# 6. Proton (drawcall/Proton) — Deterministic 2D Particle Emitter & Behaviors
# ---------------------------------------------------------------------------

@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    alpha: float = 1.0
    drift_phase: float = 0.0


class ProtonEmitter:
    """
    Deterministic seeded 2D particle engine inspired by drawcall/Proton.
    Presets: 'dust_motes', 'embers', 'sparks', 'snow', 'bokeh', 'ink_bloom'
    """

    def __init__(
        self,
        width: int,
        height: int,
        preset: str = "dust_motes",
        count: int = 42,
        seed: int = 42,
        accent_rgb: Tuple[int, int, int] = (205, 88, 52),
    ):
        self.w = width
        self.h = height
        self.preset = preset
        self.rng = random.Random(seed)
        self.accent = accent_rgb
        self.particles: List[Particle] = []
        for _ in range(count):
            self.particles.append(self._spawn(prewarm=True))

    def _spawn(self, prewarm: bool = False) -> Particle:
        r = self.rng
        if self.preset == "embers":
            x = r.uniform(0, self.w)
            y = r.uniform(0, self.h) if prewarm else self.h + r.uniform(5, 30)
            vx = r.uniform(-18, 18)
            vy = r.uniform(-85, -35)
            rad = r.uniform(1.8, 4.2)
            col = r.choice([self.accent, (255, 165, 70), (255, 220, 130)])
            ml = r.uniform(2.5, 5.5)
        elif self.preset == "snow":
            x = r.uniform(0, self.w)
            y = r.uniform(0, self.h) if prewarm else -r.uniform(5, 25)
            vx = r.uniform(-22, 16)
            vy = r.uniform(28, 68)
            rad = r.uniform(1.5, 3.8)
            col = (242, 246, 252)
            ml = r.uniform(4.0, 8.0)
        elif self.preset == "bokeh":
            x = r.uniform(0, self.w)
            y = r.uniform(0, self.h)
            vx = r.uniform(-12, 12)
            vy = r.uniform(-14, 10)
            rad = r.uniform(10.0, 28.0)
            col = r.choice([self.accent, (255, 245, 230), (190, 210, 235)])
            ml = r.uniform(4.0, 8.0)
        elif self.preset == "ink_bloom":
            x = r.uniform(self.w * 0.1, self.w * 0.9)
            y = r.uniform(self.h * 0.12, self.h * 0.88)
            vx = r.uniform(-14, 14)
            vy = r.uniform(-18, -5)
            rad = r.uniform(1.4, 3.2)
            col = self.accent
            ml = r.uniform(3.0, 6.0)
        else:  # dust_motes / ambient air
            x = r.uniform(0, self.w)
            y = r.uniform(0, self.h)
            vx = r.uniform(-14, 14)
            vy = r.uniform(-16, -4)
            rad = r.uniform(1.5, 3.6)
            col = self.accent
            ml = r.uniform(3.5, 7.0)

        life = r.uniform(0.0, ml) if prewarm else 0.0
        return Particle(x, y, vx, vy, rad, life, ml, col, 1.0, r.uniform(0, math.tau))

    def step(self, dt: float, wind_x: float = 0.0) -> None:
        for i, p in enumerate(self.particles):
            p.life += dt
            if p.life >= p.max_life or p.x < -40 or p.x > self.w + 40 or p.y < -40 or p.y > self.h + 40:
                self.particles[i] = self._spawn(prewarm=False)
                continue
            sway = math.sin(p.life * 2.2 + p.drift_phase) * 10.0
            p.x += (p.vx + wind_x + sway * 0.35) * dt
            p.y += p.vy * dt
            # Smooth fade in / fade out over lifetime
            u = p.life / max(1e-4, p.max_life)
            p.alpha = math.sin(clamp(u, 0.0, 1.0) * math.pi)

    def render_rgba(self, canvas: "Image.Image", opacity: float = 0.45) -> None:
        """Composite particles onto an RGBA Pillow image."""
        if Image is None or ImageDraw is None:
            return
        overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for p in self.particles:
            a = int(clamp(p.alpha * opacity, 0.0, 1.0) * 255)
            if a <= 3:
                continue
            r = p.radius
            fill = (p.color[0], p.color[1], p.color[2], a)
            if self.preset == "bokeh":
                d.ellipse((p.x - r, p.y - r, p.x + r, p.y + r), fill=(p.color[0], p.color[1], p.color[2], a // 3))
                d.ellipse((p.x - r, p.y - r, p.x + r, p.y + r), outline=fill, width=1)
            else:
                d.ellipse((p.x - r, p.y - r, p.x + r, p.y + r), fill=fill)
        canvas.alpha_composite(overlay)


if __name__ == "__main__":
    print("motion_engine.py v24.0 self-test:")
    print("  playful(0.5) =", round(ease_personality(0.5, "playful"), 4))
    print("  stagger(5)   =", stagger_delays(5, "standard"))
    print("  hold_sec     =", readability_hold_sec("Motion craft turns static frames into living stories."))
    ola = OlaValue(0.0, 0.2)
    ola.set(100.0)
    vals = [round(ola.step(1 / 24), 1) for _ in range(6)]
    print("  Ola step     =", vals)
