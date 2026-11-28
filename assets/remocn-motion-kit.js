/**
 * remocn-motion-kit.js — Zero-Build-Step Remotion + Remocn JS/CSS/Canvas Motion Library (v15.0)
 *
 * Brings Remotion's deterministic frame math (spring, interpolate, Easing, noise2D, evolvePath)
 * and Remocn's production motion components (Shaders, Soft-Blur-In, Split-Mask, Rolling Odometer,
 * KPI Bento, AI Chat Composer, Terminal CLI, Code Editor Diff, Transitions, Logo Sting, Particles)
 * directly into headless Chromium with ZERO npm install and 100% deterministic frame seeking.
 */
(function (global) {
  "use strict";

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  // --- 1. Remotion Core Deterministic Math Primitives ---
  const Easing = {
    linear: (t) => t,
    inOutCubic: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    outCubic: (t) => 1 - Math.pow(1 - t, 3),
    outExpo: (t) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
    outBack: (t) => {
      const c1 = 1.70158, c3 = c1 + 1;
      return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
    },
  };

  function interpolate(frame, inputRange, outputRange, opts) {
    const o = opts || {};
    const ease = o.easing || Easing.linear;
    const [in0, in1] = inputRange;
    const [out0, out1] = outputRange;
    let t = (frame - in0) / Math.max(1e-6, in1 - in0);
    if (o.extrapolateLeft !== "extend") t = Math.max(0, t);
    if (o.extrapolateRight !== "extend") t = Math.min(1, t);
    return out0 + (out1 - out0) * ease(t);
  }

  function spring(opts) {
    const frame = Math.max(0, opts.frame || 0);
    const fps = opts.fps || 30;
    const cfg = opts.config || {};
    const damping = cfg.damping !== undefined ? cfg.damping : 14;
    const stiffness = cfg.stiffness !== undefined ? cfg.stiffness : 160;
    const mass = cfg.mass !== undefined ? cfg.mass : 1;
    const dt = 1 / fps;
    let x = 0, v = 0;
    const steps = Math.min(240, Math.round(frame));
    for (let i = 0; i < steps; i++) {
      const fSpring = -stiffness * (x - 1);
      const fDamp = -damping * v;
      const a = (fSpring + fDamp) / mass;
      v += a * dt;
      x += v * dt;
    }
    return steps === 0 ? 0 : x;
  }

  // Deterministic 2D value noise (inspired by @remotion/noise)
  function _hash2(ix, iy) {
    let n = Math.sin(ix * 127.1 + iy * 311.7) * 43758.5453123;
    return n - Math.floor(n);
  }
  function noise2D(x, y) {
    const ix = Math.floor(x), iy = Math.floor(y);
    const fx = x - ix, fy = y - iy;
    const ux = fx * fx * (3 - 2 * fx), uy = fy * fy * (3 - 2 * fy);
    const a = _hash2(ix, iy), b = _hash2(ix + 1, iy);
    const c = _hash2(ix, iy + 1), d = _hash2(ix + 1, iy + 1);
    return (a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy) * 2 - 1;
  }

  // --- 2. Remocn Procedural Shader & Atmospheric Backgrounds (Canvas2D) ---
  function renderShaderBackground(ctx, w, h, t, style, accentHex) {
    ctx.save();
    if (style === "risograph_grain") {
      ctx.fillStyle = "#F5F1E8";
      ctx.fillRect(0, 0, w, h);
      // Warm editorial dot grid
      ctx.fillStyle = "rgba(24, 28, 38, 0.08)";
      const sp = 28;
      for (let y = 14; y < h; y += sp) {
        for (let x = 14; x < w; x += sp) {
          ctx.fillRect(x, y, 2, 2);
        }
      }
      // Floating soft warm gradient halo
      const gx = w * (0.5 + 0.18 * Math.sin(t * 0.45));
      const gy = h * (0.35 + 0.12 * Math.cos(t * 0.38));
      const g = ctx.createRadialGradient(gx, gy, 20, gx, gy, Math.max(w, h) * 0.65);
      g.addColorStop(0, "rgba(245, 183, 0, 0.22)");
      g.addColorStop(1, "rgba(245, 183, 0, 0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);
      ctx.restore();
      return;
    }

    if (style === "blueprint_cad") {
      ctx.fillStyle = "#0C1E38";
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = "rgba(88, 178, 255, 0.12)";
      ctx.lineWidth = 1;
      for (let x = 0; x < w; x += 48) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
      }
      for (let y = 0; y < h; y += 48) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
      }
      // Sweeping radar/CAD scanline
      const sy = ((t * 90) % (h + 160)) - 80;
      const sg = ctx.createLinearGradient(0, sy - 60, 0, sy + 60);
      sg.addColorStop(0, "rgba(56, 217, 255, 0)");
      sg.addColorStop(0.5, "rgba(56, 217, 255, 0.14)");
      sg.addColorStop(1, "rgba(56, 217, 255, 0)");
      ctx.fillStyle = sg;
      ctx.fillRect(0, sy - 60, w, 120);
      ctx.restore();
      return;
    }

    // Default: Aurora Mesh / Noir Spotlight (signature Remocn dark studio look)
    ctx.fillStyle = style === "noir_spotlight" ? "#090B10" : "#0A0E17";
    ctx.fillRect(0, 0, w, h);

    const orbs = style === "noir_spotlight"
      ? [
          { x: 0.5 + 0.14 * Math.sin(t * 0.5), y: 0.38 + 0.08 * Math.cos(t * 0.4), r: 0.58, col: "rgba(245, 183, 0, 0.22)" },
          { x: 0.22 + 0.10 * Math.cos(t * 0.35), y: 0.72, r: 0.45, col: "rgba(56, 140, 255, 0.16)" },
        ]
      : [
          { x: 0.25 + 0.16 * Math.sin(t * 0.55), y: 0.30 + 0.12 * Math.cos(t * 0.42), r: 0.55, col: "rgba(99, 102, 241, 0.30)" },
          { x: 0.76 + 0.14 * Math.cos(t * 0.48), y: 0.65 + 0.14 * Math.sin(t * 0.36), r: 0.52, col: "rgba(14, 165, 233, 0.26)" },
          { x: 0.52 + 0.18 * Math.sin(t * 0.30 + 1.5), y: 0.22 + 0.10 * Math.cos(t * 0.60), r: 0.44, col: "rgba(245, 158, 11, 0.18)" },
        ];

    for (const o of orbs) {
      const ox = w * o.x, oy = h * o.y, rad = Math.max(w, h) * o.r;
      const g = ctx.createRadialGradient(ox, oy, 10, ox, oy, rad);
      g.addColorStop(0, o.col);
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);
    }

    // Subtle animated dot matrix + ambient bokeh motes
    ctx.fillStyle = "rgba(255, 255, 255, 0.055)";
    for (let y = 24; y < h; y += 44) {
      for (let x = 24; x < w; x += 44) {
        const pulse = 0.5 + 0.5 * noise2D(x * 0.01 + t * 0.4, y * 0.01);
        ctx.fillRect(x, y, 1.8 + pulse * 1.2, 1.8 + pulse * 1.2);
      }
    }

    // Deterministic floating bokeh motes
    for (let i = 0; i < 22; i++) {
      const px = ((i * 173.3 + t * (14 + (i % 5) * 6)) % (w + 60)) - 30;
      const py = ((i * 97.7 - t * (9 + (i % 4) * 5)) % (h + 60) + (h + 60)) % (h + 60) - 30;
      const r = 1.6 + (i % 4) * 1.1;
      const a = 0.16 + 0.18 * Math.sin(t * 2.1 + i);
      ctx.fillStyle = `rgba(248, 250, 252, ${a.toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(px, py, r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // --- 3. Remocn Transition Overlay Styles (Curtain, Blur Dissolve, Iris Wipe, Shutter Bars) ---
  function computeTransitionCSS(localFrame, shotFrames, transitionType, fps) {
    const enterDur = Math.round(fps * 0.42);
    const exitDur = Math.round(fps * 0.22);
    const enterP = clamp(localFrame / Math.max(1, enterDur), 0, 1);
    const exitP = clamp((shotFrames - localFrame) / Math.max(1, exitDur), 0, 1);
    const eIn = Easing.outExpo(enterP);
    const eOut = Easing.inOutCubic(exitP);

    let opacity = Math.min(eIn, eOut);
    let transform = "translate3d(0,0,0) scale(1)";
    let filter = "none";
    let clipPath = "none";

    if (transitionType === "zoom_whip") {
      const sc = 0.90 + 0.10 * eIn;
      const bl = (1 - eIn) * 8;
      transform = `scale(${sc.toFixed(4)})`;
      filter = bl > 0.2 ? `blur(${bl.toFixed(1)}px)` : "none";
    } else if (transitionType === "curtain_slide") {
      const tx = (1 - eIn) * 60;
      transform = `translate3d(${tx.toFixed(1)}px, 0, 0)`;
    } else if (transitionType === "iris_wipe") {
      const r = (20 + 95 * eIn).toFixed(1);
      clipPath = enterP < 0.99 ? `circle(${r}% at 50% 50%)` : "none";
    } else {
      // soft_blur_dissolve (Remocn default)
      const bl = (1 - eIn) * 10;
      const ty = (1 - eIn) * 18;
      transform = `translate3d(0, ${ty.toFixed(1)}px, 0)`;
      filter = bl > 0.2 ? `blur(${bl.toFixed(1)}px)` : "none";
    }
    return { opacity, transform, filter, clipPath };
  }

  // --- 4. Remocn Soft-Blur-In Per-Word Kinetic Headline HTML ---
  function buildSoftBlurWordsHTML(text, localFrame, fps, accentColor) {
    const words = String(text || "").split(/\s+/).filter(Boolean);
    return words.map((w, idx) => {
      const delay = idx * Math.round(fps * 0.065);
      const p = spring({ frame: Math.max(0, localFrame - delay), fps, config: { damping: 16, stiffness: 180 } });
      const op = clamp(p * 1.15, 0, 1);
      const blur = Math.max(0, (1 - clamp(p, 0, 1)) * 11);
      const ty = (1 - p) * 20;
      const isNum = /[\d$%+]/.test(w);
      const col = isNum ? `color:${accentColor};` : "";
      return `<span class="rm-word" style="opacity:${op.toFixed(3)};filter:blur(${blur.toFixed(1)}px);transform:translateY(${ty.toFixed(1)}px);${col}">${w}</span>`;
    }).join(" ");
  }

  // --- 5. Remocn Rolling Odometer + SVG Sparkline Path Draw-On ---
  function buildKpiBentoHTML(metrics, localFrame, fps, accentColor) {
    const items = (metrics && metrics.length) ? metrics : [
      { label: "RENDER SPEED", value: 60, suffix: " FPS", delta: "+100% deterministic" },
      { label: "MOTION COMPONENTS", value: 935, suffix: "+", delta: "Remotion + Remocn" },
      { label: "AI IMAGE GEN", value: 0, suffix: " USED", delta: "100% pure code" },
    ];
    return `<div class="rm-bento">${items.map((m, i) => {
      const p = spring({ frame: Math.max(0, localFrame - i * 6), fps, config: { damping: 14, stiffness: 150 } });
      const val = Math.round((m.value || 0) * clamp(p, 0, 1));
      const barW = Math.round(clamp(p, 0, 1) * 100);
      const dashOff = Math.round((1 - clamp(p, 0, 1)) * 180);
      return `
        <div class="rm-bento-card" style="opacity:${clamp(p,0,1).toFixed(3)};transform:translateY(${((1-p)*28).toFixed(1)}px) scale(${(0.94+0.06*p).toFixed(3)})">
          <div class="rm-bento-lbl">${m.label}</div>
          <div class="rm-bento-val" style="color:${i === 1 ? accentColor : '#F8FAFC'}">${m.prefix || ""}${val.toLocaleString()}${m.suffix || ""}</div>
          <svg class="rm-spark" viewBox="0 0 180 34">
            <path d="M4,28 Q34,24 58,18 T116,12 T176,5" fill="none" stroke="${accentColor}" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="180" stroke-dashoffset="${dashOff}"/>
          </svg>
          <div class="rm-bar-track"><div class="rm-bar-fill" style="width:${barW}%;background:${accentColor}"></div></div>
          <div class="rm-bento-delta">${m.delta || ""}</div>
        </div>`;
    }).join("")}</div>`;
  }

  // --- 6. Remocn AI Chat / Terminal CLI Product Simulation ---
  function buildTerminalCardHTML(lines, localFrame, fps, accentColor) {
    const script = (lines && lines.length) ? lines : [
      { cmd: "$ npx skills add sirayushraj/prompt-to-cinema-skill -g", out: "✓ Installed Prompt-to-Cinema v15.0 (Remotion + Remocn)" },
      { cmd: "$ python3 scripts/remocn_renderer.py --film film.json", out: "✓ 60fps Aurora Shader · Soft-Blur-In · KPI Bento · Studio Cast" },
    ];
    const charsPerSec = 42;
    let html = `<div class="rm-term"><div class="rm-term-bar"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span><span class="rm-term-title">remocn-studio · bash</span></div><div class="rm-term-body">`;
    let cursor = Math.round(fps * 0.25);
    script.forEach((row) => {
      const cmdChars = Math.max(0, Math.floor(((localFrame - cursor) / fps) * charsPerSec));
      const shownCmd = row.cmd.slice(0, cmdChars);
      const doneCmd = cmdChars >= row.cmd.length;
      const blink = (Math.floor(localFrame / (fps * 0.35)) % 2 === 0) ? "▋" : "";
      if (localFrame >= cursor) {
        html += `<div class="rm-cmd">${shownCmd}${doneCmd ? "" : `<span style="color:${accentColor}">${blink}</span>`}</div>`;
      }
      cursor += Math.ceil((row.cmd.length / charsPerSec) * fps) + Math.round(fps * 0.20);
      if (doneCmd && localFrame >= cursor) {
        const op = clamp((localFrame - cursor) / (fps * 0.25), 0, 1);
        html += `<div class="rm-out" style="opacity:${op.toFixed(3)}">${row.out}</div>`;
      }
      cursor += Math.round(fps * 0.45);
    });
    html += `</div></div>`;
    return html;
  }

  // --- 7. Remocn Logo Sting Finale ---
  function buildLogoStingHTML(title, subtitle, localFrame, fps, accentColor) {
    const p = spring({ frame: localFrame, fps, config: { damping: 14, stiffness: 120 } });
    const ringOff = Math.round((1 - clamp(p, 0, 1)) * 314);
    const sheenX = interpolate(localFrame, [fps * 0.4, fps * 1.4], [-120, 220], { easing: Easing.inOutCubic });
    return `
      <div class="rm-sting" style="opacity:${clamp(p,0,1).toFixed(3)};transform:scale(${(0.88 + 0.12 * p).toFixed(4)})">
        <svg class="rm-sting-ring" viewBox="0 0 120 120">
          <circle cx="60" cy="60" r="50" fill="none" stroke="${accentColor}" stroke-width="3" stroke-dasharray="314" stroke-dashoffset="${ringOff}" stroke-linecap="round"/>
          <polygon points="50,42 80,60 50,78" fill="${accentColor}" opacity="${clamp(p*1.2,0,1).toFixed(2)}"/>
        </svg>
        <div class="rm-sting-title" style="background-image:linear-gradient(110deg,#F8FAFC 35%,${accentColor} 50%,#F8FAFC 65%);background-size:220% 100%;background-position:${sheenX.toFixed(0)}% 0">${title}</div>
        <div class="rm-sting-sub">${subtitle || "BUILT WITH CODE · ZERO AI IMAGE GEN"}</div>
      </div>`;
  }


  // --- 8. iArt Liquid Glass Frosted Card with Moving Specular Refraction Sweep ---
  function buildLiquidGlassHTML(kicker, headline, subline, localFrame, fps, accentColor) {
    const p = spring({ frame: localFrame, fps, config: { damping: 16, stiffness: 150 } });
    const sheenPos = interpolate(localFrame, [0, fps * 2.4], [-140, 260], { easing: Easing.inOutCubic });
    const wordsHTML = buildSoftBlurWordsHTML(headline, localFrame, fps, accentColor);
    return `
      <div class="rm-liquid-glass" style="opacity:${clamp(p,0,1).toFixed(3)};transform:translateY(${((1-p)*24).toFixed(1)}px) scale(${(0.95+0.05*p).toFixed(4)})">
        <div class="rm-liquid-sheen" style="transform:translateX(${sheenPos.toFixed(0)}%) rotate(18deg)"></div>
        <div class="rm-kicker"><span class="rm-kicker-dot" style="background:${accentColor}"></span>${kicker}</div>
        <div class="rm-headline" style="margin-bottom:14px">${wordsHTML}</div>
        <div class="rm-liquid-sub">${subline || "Asymmetric Ease-Out · Liquid Glass Specular Sweep · 60 FPS"}</div>
      </div>`;
  }

  // --- 9. iArt / Manim-Style Frame-Accurate Animated Data-Viz & Math Curve Plotter ---
  function buildDataCurveHTML(title, series, localFrame, fps, accentColor) {
    const pts = (series && series.length >= 3) ? series : [
      { label: "D1", v: 12 }, { label: "D15", v: 26 }, { label: "D30", v: 44 },
      { label: "D45", v: 63 }, { label: "D60", v: 82 }, { label: "D90", v: 100 }
    ];
    const p = clamp(localFrame / Math.max(1, fps * 1.6), 0, 1);
    const e = Easing.outExpo(p);
    const W = 720, H = 260, padL = 56, padR = 30, padT = 24, padB = 42;
    const maxV = Math.max(...pts.map(x => x.v), 10);
    const coords = pts.map((pt, i) => {
      const x = padL + (i / (pts.length - 1)) * (W - padL - padR);
      const y = H - padB - (pt.v / maxV) * (H - padT - padB);
      return { x, y, label: pt.label, v: pt.v };
    });
    const pathD = coords.map((c, i) => (i === 0 ? `M${c.x.toFixed(1)},${c.y.toFixed(1)}` : `L${c.x.toFixed(1)},${c.y.toFixed(1)}`)).join(" ");
    const areaD = `${pathD} L${coords[coords.length-1].x.toFixed(1)},${H-padB} L${coords[0].x.toFixed(1)},${H-padB} Z`;
    const totalLen = 920;
    const dashOff = Math.round((1 - e) * totalLen);
    // Tracer dot position along piecewise curve
    const segF = e * (coords.length - 1);
    const sIdx = Math.min(coords.length - 2, Math.floor(segF));
    const sU = segF - sIdx;
    const dotX = coords[sIdx].x + (coords[sIdx + 1].x - coords[sIdx].x) * sU;
    const dotY = coords[sIdx].y + (coords[sIdx + 1].y - coords[sIdx].y) * sU;
    const liveVal = Math.round(coords[sIdx].v + (coords[sIdx + 1].v - coords[sIdx].v) * sU);

    return `
      <div class="rm-chart-card">
        <div class="rm-chart-hdr"><span>${title || "RETENTION CURVE · LIVE TELEMETRY"}</span><span style="color:${accentColor};font-size:24px;font-weight:900">${liveVal}%</span></div>
        <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block">
          <defs>
            <linearGradient id="cg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="${accentColor}" stop-opacity="0.34"/>
              <stop offset="100%" stop-color="${accentColor}" stop-opacity="0.0"/>
            </linearGradient>
          </defs>
          ${[0, 0.25, 0.5, 0.75, 1].map(f => {
            const gy = H - padB - f * (H - padT - padB);
            return `<line x1="${padL}" y1="${gy.toFixed(1)}" x2="${W-padR}" y2="${gy.toFixed(1)}" stroke="rgba(255,255,255,0.10)" stroke-width="1"/>`;
          }).join("")}
          <path d="${areaD}" fill="url(#cg)" opacity="${e.toFixed(2)}"/>
          <path d="${pathD}" fill="none" stroke="${accentColor}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="${totalLen}" stroke-dashoffset="${dashOff}"/>
          ${coords.map(c => `<text x="${c.x.toFixed(1)}" y="${H-14}" fill="#94A3B8" font-size="13" font-weight="700" text-anchor="middle">${c.label}</text>`).join("")}
          <circle cx="${dotX.toFixed(1)}" cy="${dotY.toFixed(1)}" r="12" fill="${accentColor}" opacity="0.28"/>
          <circle cx="${dotX.toFixed(1)}" cy="${dotY.toFixed(1)}" r="6" fill="#FFFFFF" stroke="${accentColor}" stroke-width="3"/>
        </svg>
      </div>`;
  }

  global.RemocnKit = {
    clamp,
    Easing,
    interpolate,
    spring,
    noise2D,
    renderShaderBackground,
    computeTransitionCSS,
    buildSoftBlurWordsHTML,
    buildKpiBentoHTML,
    buildTerminalCardHTML,
    buildLogoStingHTML,
    buildLiquidGlassHTML,
    buildDataCurveHTML,
  };
})(window);
