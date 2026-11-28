/**
 * creative-fx-suite.js — Zero-Dependency Deterministic Creative-Coding FX Suite (v17.0)
 *
 * Implements the visual power of 6 beloved creative-coding libraries natively in pure
 * deterministic frame-exact Canvas2D/JS (zero npm install, zero CDN, works offline for all AI):
 *   1. Matter.js-style 2D Rigid-Body Physics (gravity, bounce, collisions, stacking word cards)
 *   2. Rough.js-style Hand-Drawn Sketchy Outlines & Diagonal Hachure Hatched Fills
 *   3. PixiJS Filters-style Post-FX (RGB glitch, bloom glow, ASCII matrix, crosshatch)
 *   4. Anime.js-style Coordinated Stagger Choreography (from_center, wave, cascade)
 *   5. p5.brush-style Watercolor Bleed Washes & Multi-Bristle Pencil/Charcoal Strokes
 *   6. thinking-orbs-style Animated Dotted AI Activity Orbs (working, searching, solving,
 *      listening, composing, shaping)
 */
(function (global) {
  "use strict";

  // Seeded deterministic PRNG (Mulberry32) so every frame seeks identically
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // --- 1. Matter.js-Style 2D Gravity & Stacking Word Cards ---
  function renderPhysicsWords(ctx, w, h, words, localFrame, fps, accentHex) {
    const list = (words && words.length) ? words : ["GRAVITY", "PHYSICS", "BOUNCE", "COLLIDE", "STACK", "60 FPS"];
    const rng = mulberry32(4217);
    const cardH = Math.max(46, Math.round(h * 0.082));
    const floorY = h * 0.80;
    const leftWall = w * 0.14;
    const rightWall = w * 0.86;
    const dt = 1 / Math.max(15, fps);
    const gravity = h * 2.4;

    ctx.save();
    ctx.font = `800 ${Math.round(cardH * 0.44)}px "Inter", "DejaVu Sans", sans-serif`;

    // Initialize rigid bodies
    const bodies = list.slice(0, 8).map((txt, i) => {
      const tw = ctx.measureText(txt).width + 46;
      const col = i % 3;
      const startX = leftWall + (rightWall - leftWall) * (0.22 + col * 0.28 + (rng() - 0.5) * 0.10);
      return {
        txt,
        w: Math.max(130, tw),
        h: cardH,
        x: startX,
        y: -cardH * (1.2 + i * 1.4),
        vx: (rng() - 0.5) * 140,
        vy: 0,
        ang: (rng() - 0.5) * 0.28,
        vang: (rng() - 0.5) * 1.4,
        spawnFrame: Math.round(i * fps * 0.18),
        color: i % 2 === 0 ? "#161E31" : accentHex,
        ink: i % 2 === 0 ? "#F8FAFC" : "#0B0F19",
      };
    });

    // Deterministic fixed-timestep physics stepping up to localFrame
    const steps = Math.min(260, Math.max(0, Math.round(localFrame)));
    for (let f = 0; f < steps; f++) {
      for (let i = 0; i < bodies.length; i++) {
        const b = bodies[i];
        if (f < b.spawnFrame) continue;
        b.vy += gravity * dt;
        b.x += b.vx * dt;
        b.y += b.vy * dt;
        b.ang += b.vang * dt;
        b.vx *= 0.992;
        b.vang *= 0.94;

        // Floor bounce
        if (b.y + b.h * 0.5 > floorY) {
          b.y = floorY - b.h * 0.5;
          b.vy = -b.vy * 0.42;
          if (Math.abs(b.vy) < 35) b.vy = 0;
          b.vx *= 0.84;
          b.ang *= 0.78;
        }
        // Walls
        if (b.x - b.w * 0.5 < leftWall) { b.x = leftWall + b.w * 0.5; b.vx = Math.abs(b.vx) * 0.5; }
        if (b.x + b.w * 0.5 > rightWall) { b.x = rightWall - b.w * 0.5; b.vx = -Math.abs(b.vx) * 0.5; }
      }
      // Simple AABB stacking collisions between active cards
      for (let i = 0; i < bodies.length; i++) {
        for (let j = i + 1; j < bodies.length; j++) {
          const a = bodies[i], b = bodies[j];
          if (f < a.spawnFrame || f < b.spawnFrame) continue;
          const ox = (a.w + b.w) * 0.5 - Math.abs(a.x - b.x);
          const oy = (a.h + b.h) * 0.5 - Math.abs(a.y - b.y);
          if (ox > 0 && oy > 0) {
            if (oy < ox) {
              const push = oy * 0.5;
              if (a.y < b.y) { a.y -= push; b.y += push; a.vy = Math.min(0, a.vy * -0.35); }
              else { b.y -= push; a.y += push; b.vy = Math.min(0, b.vy * -0.35); }
              a.ang *= 0.88; b.ang *= 0.88;
            } else {
              const push = ox * 0.5;
              if (a.x < b.x) { a.x -= push; b.x += push; }
              else { b.x -= push; a.x += push; }
            }
          }
        }
      }
    }

    // Draw floor line + stacked rigid-body cards
    ctx.strokeStyle = "rgba(255,255,255,0.18)";
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(leftWall, floorY + 2); ctx.lineTo(rightWall, floorY + 2); ctx.stroke();

    for (const b of bodies) {
      if (steps < b.spawnFrame) continue;
      ctx.save();
      ctx.translate(b.x, b.y);
      ctx.rotate(b.ang);
      ctx.shadowColor = "rgba(0,0,0,0.42)";
      ctx.shadowBlur = 18;
      ctx.shadowOffsetY = 8;
      ctx.fillStyle = b.color;
      ctx.strokeStyle = "rgba(255,255,255,0.22)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(-b.w * 0.5, -b.h * 0.5, b.w, b.h, 14);
      ctx.fill();
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.fillStyle = b.ink;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(b.txt, 0, 1);
      ctx.restore();
    }
    ctx.restore();
  }

  // --- 2. Rough.js-Style Hand-Drawn Sketchy Lines, Boxes & Hachure Hatching ---
  function roughLine(ctx, x1, y1, x2, y2, stroke, width, seed) {
    const rng = mulberry32(seed || 101);
    ctx.save();
    ctx.strokeStyle = stroke;
    ctx.lineWidth = width || 2.5;
    ctx.lineCap = "round";
    for (let pass = 0; pass < 2; pass++) {
      const mx = (x1 + x2) * 0.5 + (rng() - 0.5) * 6;
      const my = (y1 + y2) * 0.5 + (rng() - 0.5) * 6;
      ctx.beginPath();
      ctx.moveTo(x1 + (rng() - 0.5) * 3, y1 + (rng() - 0.5) * 3);
      ctx.quadraticCurveTo(mx, my, x2 + (rng() - 0.5) * 3, y2 + (rng() - 0.5) * 3);
      ctx.stroke();
    }
    ctx.restore();
  }

  function roughRect(ctx, x, y, w, h, opts) {
    const o = opts || {};
    const seed = o.seed || 77;
    if (o.hatchColor) {
      ctx.save();
      ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
      ctx.strokeStyle = o.hatchColor;
      ctx.lineWidth = 1.6;
      for (let d = -h; d < w + h; d += 12) {
        roughLine(ctx, x + d, y, x + d - h * 0.65, y + h, o.hatchColor, 1.4, seed + d);
      }
      ctx.restore();
    }
    const col = o.stroke || "#F8FAFC";
    roughLine(ctx, x, y, x + w, y, col, o.width || 2.6, seed + 1);
    roughLine(ctx, x + w, y, x + w, y + h, col, o.width || 2.6, seed + 2);
    roughLine(ctx, x + w, y + h, x, y + h, col, o.width || 2.6, seed + 3);
    roughLine(ctx, x, y + h, x, y, col, o.width || 2.6, seed + 4);
  }

  function renderRoughDiagram(ctx, w, h, nodes, localFrame, fps, accentHex) {
    const labels = (nodes && nodes.length) ? nodes : ["BRIEF.JSON", "CHARACTER KIT", "CREATIVE FX", "60FPS MP4"];
    const p = Math.min(1, localFrame / Math.max(1, fps * 1.1));
    const n = Math.min(4, labels.length);
    const boxW = Math.min(210, (w * 0.72) / n);
    const boxH = 88;
    const gap = 46;
    const totalW = n * boxW + (n - 1) * gap;
    const startX = (w - totalW) * 0.5;
    const cy = h * 0.54;

    ctx.save();
    ctx.font = `700 17px "DejaVu Sans Mono", monospace`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    for (let i = 0; i < n; i++) {
      const reveal = Math.max(0, Math.min(1, (p - i * 0.16) / 0.35));
      if (reveal <= 0) continue;
      const bx = startX + i * (boxW + gap);
      const by = cy - boxH * 0.5 + (1 - reveal) * 20;
      ctx.globalAlpha = reveal;
      roughRect(ctx, bx, by, boxW, boxH, {
        stroke: i === n - 1 ? accentHex : "#F8FAFC",
        hatchColor: i === n - 1 ? "rgba(245,183,0,0.22)" : "rgba(148,163,184,0.16)",
        seed: 200 + i * 31,
      });
      ctx.fillStyle = "#F8FAFC";
      ctx.fillText(labels[i], bx + boxW * 0.5, by + boxH * 0.5);
      if (i < n - 1 && reveal > 0.65) {
        const ax1 = bx + boxW + 6, ax2 = bx + boxW + gap - 6;
        roughLine(ctx, ax1, cy, ax2, cy, accentHex, 2.8, 500 + i);
        roughLine(ctx, ax2 - 10, cy - 8, ax2, cy, accentHex, 2.6, 510 + i);
        roughLine(ctx, ax2 - 10, cy + 8, ax2, cy, accentHex, 2.6, 520 + i);
      }
    }
    ctx.restore();
  }

  // --- 3. p5.brush-Style Watercolor Bleed Washes & Charcoal Strokes ---
  function renderWatercolorBrush(ctx, w, h, localFrame, fps, accentHex) {
    const p = Math.min(1, localFrame / Math.max(1, fps * 1.4));
    const blobs = [
      { cx: w * 0.30, cy: h * 0.48, r: Math.min(w, h) * 0.24, col: "rgba(56, 189, 248, 0.16)", seed: 11 },
      { cx: w * 0.54, cy: h * 0.56, r: Math.min(w, h) * 0.28, col: "rgba(245, 183, 0, 0.18)", seed: 29 },
      { cx: w * 0.72, cy: h * 0.45, r: Math.min(w, h) * 0.22, col: "rgba(244, 114, 182, 0.16)", seed: 47 },
    ];
    ctx.save();
    for (const b of blobs) {
      const rng = mulberry32(b.seed);
      // 4 translucent deformed watercolor wash layers (authentic pigment bleed!)
      for (let layer = 0; layer < 4; layer++) {
        ctx.beginPath();
        const verts = 28;
        const rad = b.r * (0.72 + layer * 0.11) * (0.5 + 0.5 * p);
        for (let i = 0; i <= verts; i++) {
          const ang = (i / verts) * Math.PI * 2;
          const wobble = 1.0 + (rng() - 0.5) * 0.26;
          const px = b.cx + Math.cos(ang) * rad * wobble;
          const py = b.cy + Math.sin(ang) * rad * wobble;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.closePath();
        ctx.fillStyle = b.col;
        ctx.fill();
      }
    }
    // Multi-bristle charcoal underline stroke sweeping across center
    const rng = mulberry32(909);
    const sx0 = w * 0.22, sx1 = w * 0.22 + w * 0.56 * p, sy = h * 0.68;
    for (let bristle = 0; bristle < 9; bristle++) {
      ctx.strokeStyle = bristle % 3 === 0 ? accentHex : "rgba(248,250,252,0.55)";
      ctx.lineWidth = 1.1 + rng() * 1.4;
      ctx.beginPath();
      const oy = (bristle - 4) * 2.1;
      ctx.moveTo(sx0, sy + oy);
      for (let step = 1; step <= 12; step++) {
        const u = step / 12;
        ctx.lineTo(sx0 + (sx1 - sx0) * u, sy + oy + (rng() - 0.5) * 4.5);
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  // --- 4. thinking-orbs-Style 6-Mode Animated Dotted AI Activity Orb ---
  function renderThinkingOrb(ctx, cx, cy, radius, t, mode, accentHex) {
    const m = mode || "solving";
    ctx.save();
    // Soft ambient halo behind dotted orb
    const g = ctx.createRadialGradient(cx, cy, radius * 0.1, cx, cy, radius * 1.45);
    g.addColorStop(0, "rgba(56, 217, 255, 0.24)");
    g.addColorStop(0.6, "rgba(245, 183, 0, 0.10)");
    g.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, radius * 1.45, 0, Math.PI * 2); ctx.fill();

    const rings = 5;
    for (let rIdx = 1; rIdx <= rings; rIdx++) {
      const count = rIdx * 10;
      const baseR = (radius * rIdx) / rings;
      for (let i = 0; i < count; i++) {
        const baseAng = (i / count) * Math.PI * 2;
        let ang = baseAng + t * (0.7 + rIdx * 0.18) * (rIdx % 2 === 0 ? 1 : -1);
        let rr = baseR;
        let dotR = 2.6 + (rings - rIdx) * 0.35;
        let alpha = 0.45 + 0.50 * Math.sin(t * 3.0 + i * 0.4 + rIdx);

        if (m === "searching") {
          const sweep = (t * 2.4) % (Math.PI * 2);
          const diff = Math.abs(Math.atan2(Math.sin(ang - sweep), Math.cos(ang - sweep)));
          alpha = diff < 0.7 ? 1.0 : 0.22;
          dotR = diff < 0.7 ? 4.2 : 2.2;
        } else if (m === "listening") {
          rr = baseR * (1.0 + 0.16 * Math.sin(t * 5.2 - rIdx * 1.1));
        } else if (m === "solving") {
          const snap = 0.5 + 0.5 * Math.sin(t * 2.0);
          rr = baseR * (0.85 + 0.20 * Math.cos(baseAng * 4 + t * 2.5) * snap);
        } else if (m === "composing") {
          ang = baseAng + rIdx * 0.35 + t * 1.1;
          rr = baseR * (0.88 + 0.12 * Math.sin(t * 3.0 + baseAng * 2));
        } else if (m === "shaping") {
          rr = baseR * (0.86 + 0.18 * Math.sin(baseAng * 3 - t * 2.2));
        }

        const px = cx + Math.cos(ang) * rr;
        const py = cy + Math.sin(ang) * rr;
        ctx.fillStyle = (rIdx <= 2) ? accentHex : "#38D9FF";
        ctx.globalAlpha = Math.max(0.15, Math.min(1, alpha));
        ctx.beginPath();
        ctx.arc(px, py, dotR, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
    ctx.fillStyle = "rgba(248,250,252,0.82)";
    ctx.font = `700 13px "DejaVu Sans Mono", monospace`;
    ctx.textAlign = "center";
    ctx.fillText(`AI · ${m.toUpperCase()}`, cx, cy + radius + 28);
    ctx.restore();
  }

  // --- 5. Anime.js-Style Coordinated Stagger Choreography ---
  function buildAnimeChoreographyHTML(text, localFrame, fps, accentHex) {
    const chars = String(text || "CHOREOGRAPHY").split("");
    const mid = (chars.length - 1) * 0.5;
    return `<div style="display:flex;justify-content:center;flex-wrap:wrap;gap:2px;font-size:58px;font-weight:900;letter-spacing:0.04em">` +
      chars.map((ch, i) => {
        const dist = Math.abs(i - mid);
        const delay = Math.round(dist * fps * 0.045);
        const f = Math.max(0, localFrame - delay);
        const p = Math.min(1, f / Math.max(1, fps * 0.45));
        const ease = 1 - Math.pow(1 - p, 3);
        const waveY = Math.sin(localFrame * 0.14 + i * 0.45) * 6 * ease;
        const rot = (1 - ease) * (i % 2 === 0 ? -18 : 18);
        const col = (i % 4 === 0) ? accentHex : "#F8FAFC";
        return `<span style="display:inline-block;opacity:${ease.toFixed(3)};transform:translateY(${((1-ease)*38 + waveY).toFixed(1)}px) rotate(${rot.toFixed(1)}deg);color:${col}">${ch === " " ? "&nbsp;" : ch}</span>`;
      }).join("") + `</div>`;
  }

  // --- 6. PixiJS Filters-Style Post-FX (Glitch, Crosshatch, Bloom Glow) ---
  function applyPostFilter(ctx, w, h, t, kind) {
    if (!kind || kind === "none") return;
    ctx.save();
    if (kind === "glitch") {
      // Deterministic horizontal glitch bands & chromatic split accents
      const rng = mulberry32(Math.floor(t * 24) * 37 + 13);
      for (let i = 0; i < 6; i++) {
        const gy = Math.floor(rng() * h);
        const gh = 4 + Math.floor(rng() * 14);
        const shift = (rng() - 0.5) * 32;
        ctx.fillStyle = i % 2 === 0 ? "rgba(56, 217, 255, 0.16)" : "rgba(244, 63, 94, 0.16)";
        ctx.fillRect(shift, gy, w, gh);
      }
    } else if (kind === "crosshatch") {
      ctx.strokeStyle = "rgba(255,255,255,0.06)";
      ctx.lineWidth = 1;
      for (let x = -h; x < w + h; x += 22) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x + h, h); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x + h, 0); ctx.lineTo(x, h); ctx.stroke();
      }
    } else if (kind === "ascii_matrix") {
      ctx.fillStyle = "rgba(56, 217, 255, 0.10)";
      ctx.font = '12px "DejaVu Sans Mono", monospace';
      const glyphs = "01.:-=+*#%@";
      for (let y = 20; y < h; y += 28) {
        for (let x = 16; x < w; x += 28) {
          const idx = Math.floor((Math.sin(x * 0.03 + y * 0.02 + t * 2.5) * 0.5 + 0.5) * glyphs.length);
          ctx.fillText(glyphs[idx % glyphs.length], x, y);
        }
      }
    }
    ctx.restore();
  }

  global.CreativeFX = {
    renderPhysicsWords,
    roughLine,
    roughRect,
    renderRoughDiagram,
    renderWatercolorBrush,
    renderThinkingOrb,
    buildAnimeChoreographyHTML,
    applyPostFilter,
  };
})(window);
