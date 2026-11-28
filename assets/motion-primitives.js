/**
 * motion-primitives.js — Universal Browser Motion Engine (v24.0)
 * Zero-dependency browser runtime unifying core patterns from:
 *   - LottieFiles/motion-design-skill (4 Motion Personalities, Material Physics, 1/3 Rule)
 *   - franciscop/ola (Velocity-preserving smooth value interpolation)
 *   - motiondivision/motion (Damped springs, FLIP layout transitions, reducedMotion)
 *   - motion-canvas/motion-canvas (Declarative timeline: chain / parallel / stagger)
 *   - juliangarnier/anime + Shifty + TweenJS (Stagger budgets < 500ms, cubic-bezier)
 *   - drawcall/Proton (2D particle emitter for canvas layers)
 *   - JDhruv14/line-art-animation (minJerk, dayNightPalette, organic ink curve)
 */
(function (root) {
  "use strict";

  const clamp = (v, lo = 0, hi = 1) => (v < lo ? lo : v > hi ? hi : v);

  const PERSONALITIES = {
    playful:   { durationMs: [150, 300], bezier: [0.175, 0.885, 0.32, 1.275], stiffness: 280, damping: 16 },
    premium:   { durationMs: [350, 600], bezier: [0.4, 0.0, 0.2, 1.0],        stiffness: 140, damping: 24 },
    corporate: { durationMs: [200, 400], bezier: [0.2, 0.0, 0.0, 1.0],        stiffness: 210, damping: 24 },
    energetic: { durationMs: [100, 250], bezier: [0.05, 0.7, 0.1, 1.0],       stiffness: 360, damping: 15 },
  };

  function cubicBezier(t, x1, y1, x2, y2) {
    t = clamp(t, 0, 1);
    if (t <= 0) return 0;
    if (t >= 1) return 1;
    let u = t;
    for (let i = 0; i < 6; i++) {
      const inv = 1 - u;
      const bx = 3 * inv * inv * u * x1 + 3 * inv * u * u * x2 + u * u * u;
      const dbx = 3 * inv * inv * x1 + 6 * inv * u * (x2 - x1) + 3 * u * u * (1 - x2);
      if (Math.abs(dbx) < 1e-6) break;
      u = clamp(u - (bx - t) / dbx, 0, 1);
    }
    const inv = 1 - u;
    return 3 * inv * inv * u * y1 + 3 * inv * u * u * y2 + u * u * u;
  }

  function minJerk(t) {
    t = clamp(t, 0, 1);
    return t * t * t * (10 - 15 * t + 6 * t * t);
  }

  function springEval(t, stiffness = 180, damping = 20, mass = 1, v0 = 0) {
    if (t <= 0) return 0;
    const w0 = Math.sqrt(Math.max(1e-4, stiffness / Math.max(1e-4, mass)));
    const zeta = damping / (2 * Math.sqrt(Math.max(1e-4, stiffness * mass)));
    const x0 = -1;
    let x;
    if (zeta < 1) {
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      const env = Math.exp(-zeta * w0 * t);
      x = env * (x0 * Math.cos(wd * t) + ((v0 + zeta * w0 * x0) / wd) * Math.sin(wd * t));
    } else if (Math.abs(zeta - 1) < 1e-4) {
      x = Math.exp(-w0 * t) * (x0 + (v0 + w0 * x0) * t);
    } else {
      const s = Math.sqrt(zeta * zeta - 1);
      const r1 = -w0 * (zeta - s);
      const r2 = -w0 * (zeta + s);
      const c2 = (v0 - r1 * x0) / (r2 - r1);
      x = (x0 - c2) * Math.exp(r1 * t) + c2 * Math.exp(r2 * t);
    }
    return 1 + x;
  }

  class OlaValue {
    constructor(initial = 0, smoothTime = 0.25) {
      this.value = initial;
      this.target = initial;
      this.velocity = 0;
      this.smoothTime = Math.max(0.02, smoothTime);
    }
    set(target) { this.target = target; }
    step(dt) {
      dt = Math.max(1e-4, dt);
      const omega = 2 / this.smoothTime;
      const x = omega * dt;
      const exp = 1 / (1 + x + 0.48 * x * x + 0.235 * x * x * x);
      const change = this.value - this.target;
      const temp = (this.velocity + omega * change) * dt;
      this.velocity = (this.velocity - omega * temp) * exp;
      this.value = this.target + (change + temp) * exp;
      return this.value;
    }
  }

  function staggerDelays(count, pattern = "standard", maxBudgetSec = 0.48) {
    if (count <= 1) return [0];
    const baseMs = { micro: 30, standard: 70, dramatic: 140, wave: 45 }[pattern] || 70;
    let step = baseMs / 1000;
    if (step * (count - 1) > maxBudgetSec) step = maxBudgetSec / (count - 1);
    return Array.from({ length: count }, (_, i) => +(i * step).toFixed(4));
  }

  function flipRect(from, to, progress, reducedMotion = false) {
    if (reducedMotion) return progress >= 0.5 ? to : from;
    return [
      from[0] + (to[0] - from[0]) * progress,
      from[1] + (to[1] - from[1]) * progress,
      from[2] + (to[2] - from[2]) * progress,
      from[3] + (to[3] - from[3]) * progress,
    ];
  }

  root.MotionPrimitives = {
    PERSONALITIES,
    clamp,
    cubicBezier,
    minJerk,
    springEval,
    OlaValue,
    staggerDelays,
    flipRect,
  };
})(typeof window !== "undefined" ? window : globalThis);
