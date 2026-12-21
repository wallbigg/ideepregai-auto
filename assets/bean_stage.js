/* ============================================================================
 * CÓDIGO ZERO — Studio 2D Bean-Head / Stickman Animation Engine (v7)
 * High-Fidelity 1080x1920 Canvas Renderer for HyperFrames (30fps deterministic)
 *
 * Visual Craft:
 *  - Thick-thin plum-ink contours (#1c1324) inspired by Lumina toonbase.js
 *  - Superellipse Bean-Head anatomy + soft directional crescent shading
 *  - Audio-driven 30fps lip-sync (VOICE_ENV) + natural blinking + eye gaze
 *  - 12 Principles of Animation: squash & stretch, overshoot pop-ins,
 *    articulated stick/bean limbs with ink-dot hands, secondary hair lag,
 *    breathing cycles, comic reaction emblems & directional speech bubbles
 *  - 6 rich multi-layer painted 2D parallax worlds + dynamic virtual camera
 * ============================================================================ */

(function (global) {
  "use strict";

  const W = 1080;
  const H = 1920;
  const INK = "#1b1222";
  const WHITE = "#ffffff";
  const MOUTH_DARK = "#591d2b";
  const TONGUE_COL = "#eb6e7c";

  // ── Math & Deterministic Random Helpers ────────────────────────────────────
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const rad = (d) => (d * Math.PI) / 180;
  const easeOutCubic = (t) => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
  const easeOutBack = (t) => {
    const c1 = 1.70158;
    const c3 = c1 + 1;
    const x = clamp(t, 0, 1);
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  };
  const easeInOutSine = (t) => -(Math.cos(Math.PI * clamp(t, 0, 1)) - 1) / 2;
  const rnd = (seed, k) => {
    const x = Math.sin(seed * 127.1 + k * 311.7) * 43758.5453;
    return x - Math.floor(x);
  };

  function mulCol(hex, m) {
    const n = parseInt(hex.slice(1), 16);
    const ch = (v, k) => clamp(Math.round(v * k), 0, 255).toString(16).padStart(2, "0");
    return `#${ch((n >> 16) & 255, m[0])}${ch((n >> 8) & 255, m[1])}${ch(n & 255, m[2])}`;
  }
  const shade = (hex, k) => mulCol(hex, [k, k, k]);

  // ── Character Cast Definitions (Código Zero Modern Bean-Head Cast) ─────────
  const CAST = {
    protag_m: {
      seed: 11,
      skin: "#f6cfa9",
      skinShadow: "#deaa82",
      hair: "#231a24",
      hairHi: "#48394c",
      hairStyle: "swept",
      jacket: "#2e5a88",
      jacketRise: "#252936",
      accent: "#60a5fa",
      accentRise: "#f5b73b",
      pants: "#1f2636",
      shoes: "#151722",
      hoodie: true,
      glasses: false,
      lashes: false,
    },
    protag_f: {
      seed: 23,
      skin: "#f9d6b8",
      skinShadow: "#e2b28f",
      hair: "#3b231e",
      hairHi: "#6d453b",
      hairStyle: "long_wave",
      jacket: "#b5425d",
      jacketRise: "#22856a",
      accent: "#f79bb0",
      accentRise: "#f5b73b",
      pants: "#232535",
      shoes: "#181822",
      hoodie: false,
      glasses: false,
      lashes: true,
    },
    ex_f: {
      seed: 37,
      skin: "#fce0c8",
      skinShadow: "#e5bca0",
      hair: "#1d1720",
      hairHi: "#45384d",
      hairStyle: "bob_sleek",
      jacket: "#7d2642",
      jacketRise: "#7d2642",
      accent: "#ff6b8b",
      accentRise: "#ff6b8b",
      pants: "#201e2b",
      shoes: "#14121b",
      hoodie: false,
      glasses: false,
      lashes: true,
    },
    ex_m: {
      seed: 41,
      skin: "#ecc098",
      skinShadow: "#d09b70",
      hair: "#2d211b",
      hairHi: "#574237",
      hairStyle: "quiff",
      jacket: "#424a5e",
      jacketRise: "#424a5e",
      accent: "#94a3b8",
      accentRise: "#94a3b8",
      pants: "#1d202b",
      shoes: "#14161e",
      hoodie: false,
      glasses: false,
      lashes: false,
      stubble: true,
    },
    mentor: {
      seed: 53,
      skin: "#f2c69c",
      skinShadow: "#d5a076",
      hair: "#241d26",
      hairHi: "#4f4354",
      hairStyle: "clean_part",
      jacket: "#212633",
      jacketRise: "#212633",
      accent: "#f5b73b",
      accentRise: "#f5b73b",
      pants: "#171a24",
      shoes: "#11131a",
      hoodie: false,
      glasses: true,
      lashes: false,
      czPin: true,
    },
    friend: {
      seed: 61,
      skin: "#eab98c",
      skinShadow: "#cc9668",
      hair: "#2c1e18",
      hairHi: "#5c4237",
      hairStyle: "quiff",
      jacket: "#2f7a5f",
      jacketRise: "#2f7a5f",
      accent: "#f5b73b",
      accentRise: "#f5b73b",
      pants: "#222634",
      shoes: "#151722",
      hoodie: true,
      glasses: false,
      lashes: false,
    },
    brain: {
      seed: 71,
      isBrain: true,
    },
  };

  // ── Superellipse Bean Contour & Variable-Width Ink Helpers ─────────────────
  function beanPoints(cx, cy, a, b, opts = {}) {
    const nTop = opts.nTop ?? 1.82;
    const nBot = opts.nBot ?? 2.35;
    const egg = opts.egg ?? -0.10;
    const asym = opts.asym ?? 0.04;
    const rot = opts.rot ?? 0;
    const n = opts.steps ?? 64;
    const pts = [];
    const cr = Math.cos(rot);
    const sr = Math.sin(rot);
    for (let i = 0; i < n; i++) {
      const t = (i / n) * Math.PI * 2;
      const c = Math.cos(t);
      const s = Math.sin(t);
      const e = 2 / (s < 0 ? nTop : nBot);
      let X = Math.sign(c) * Math.pow(Math.abs(c), e);
      const Y = Math.sign(s) * Math.pow(Math.abs(s), e);
      X *= (1 + egg * Y) * (1 + asym * Math.sign(X));
      const x = a * X;
      const y = b * Y;
      pts.push([cx + x * cr - y * sr, cy + x * sr + y * cr]);
    }
    return pts;
  }

  function tracePoly(ctx, pts, close = true) {
    ctx.beginPath();
    for (let i = 0; i < pts.length; i++) {
      if (i === 0) ctx.moveTo(pts[i][0], pts[i][1]);
      else ctx.lineTo(pts[i][0], pts[i][1]);
    }
    if (close) ctx.closePath();
  }

  function drawVariableInk(ctx, pts, baseW = 9, lightAngle = -2.1, col = INK) {
    const thickAngle = Math.atan2(-Math.sin(lightAngle) + 0.75, -Math.cos(lightAngle));
    const n = pts.length;
    let cx = 0, cy = 0;
    for (let i = 0; i < n; i++) { cx += pts[i][0]; cy += pts[i][1]; }
    cx /= n; cy /= n;
    const outer = [];
    const inner = [];
    for (let i = 0; i < n; i++) {
      const a = pts[(i + n - 1) % n];
      const b = pts[(i + 1) % n];
      let nx = b[1] - a[1];
      let ny = a[0] - b[0];
      const l = Math.hypot(nx, ny) || 1;
      nx /= l; ny /= l;
      const ang = Math.atan2(pts[i][1] - cy, pts[i][0] - cx);
      const half = 0.5 * baseW * (1 + 0.42 * Math.cos(ang - thickAngle));
      outer.push([pts[i][0] + nx * half, pts[i][1] + ny * half]);
      inner.push([pts[i][0] - nx * half, pts[i][1] - ny * half]);
    }
    ctx.beginPath();
    outer.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
    ctx.closePath();
    for (let i = inner.length - 1; i >= 0; i--) {
      const p = inner[i];
      if (i === inner.length - 1) ctx.moveTo(p[0], p[1]);
      else ctx.lineTo(p[0], p[1]);
    }
    ctx.closePath();
    ctx.fillStyle = col;
    ctx.fill("evenodd");
  }

  function fillShadedBlob(ctx, pts, cx, cy, R, baseCol, shadowCol, lightAngle = -2.1) {
    const gx = cx + Math.cos(lightAngle) * 0.44 * R;
    const gy = cy + Math.sin(lightAngle) * 0.44 * R;
    const gr = ctx.createRadialGradient(gx, gy, R * 0.05, gx, gy, R * 1.38);
    gr.addColorStop(0, baseCol);
    gr.addColorStop(0.68, baseCol);
    gr.addColorStop(1, shadowCol);
    tracePoly(ctx, pts, true);
    ctx.fillStyle = gr;
    ctx.fill();
  }

  function drawLimb(ctx, x0, y0, mx, my, x1, y1, width, strokeCol = INK) {
    ctx.save();
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.quadraticCurveTo(mx, my, x1, y1);
    ctx.strokeStyle = strokeCol;
    ctx.lineWidth = width;
    ctx.stroke();
    ctx.restore();
  }

  // ── 6 Rich Multi-Layer 2D Parallax Cartoon Worlds ──────────────────────────
  function drawWorld(ctx, world, t, localT, camX, camY, grade, clockHint) {
    const px = -camX * 0.35;
    const py = -camY * 0.25;

    if (world === "bedroom_night") {
      // Deep midnight indigo bedroom wall
      const bg = ctx.createLinearGradient(0, 0, 0, H);
      bg.addColorStop(0, "#0b1024");
      bg.addColorStop(0.55, "#151d3b");
      bg.addColorStop(0.75, "#11162b");
      bg.addColorStop(1, "#090b16");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Subtle painted wallpaper stripes
      ctx.fillStyle = "rgba(255,255,255,0.018)";
      for (let sx = -40; sx < W + 80; sx += 92) {
        ctx.fillRect(sx + px * 0.4, 0, 38, H * 0.68);
      }

      // Stylized Moonlit Window (upper right/center parallax)
      ctx.save();
      ctx.translate(px * 0.7, py * 0.5);
      const wx = 560, wy = 240, ww = 390, wh = 490;
      // Moonlight glow outside
      const wGlow = ctx.createRadialGradient(wx + 190, wy + 220, 40, wx + 190, wy + 220, 440);
      wGlow.addColorStop(0, "rgba(115, 165, 255, 0.22)");
      wGlow.addColorStop(1, "rgba(115, 165, 255, 0)");
      ctx.fillStyle = wGlow;
      ctx.fillRect(wx - 220, wy - 140, ww + 440, wh + 420);

      // Window sky
      const sky = ctx.createLinearGradient(wx, wy, wx, wy + wh);
      sky.addColorStop(0, "#101b3d");
      sky.addColorStop(0.65, "#1f3263");
      sky.addColorStop(1, "#2f477d");
      ctx.fillStyle = sky;
      ctx.beginPath();
      ctx.roundRect(wx, wy, ww, wh, 18);
      ctx.fill();

      // Clip inside window for moon, clouds, skyline, rain
      ctx.save();
      ctx.beginPath();
      ctx.roundRect(wx, wy, ww, wh, 18);
      ctx.clip();

      // Glowing crescent moon
      ctx.fillStyle = "#fff6cf";
      ctx.beginPath();
      ctx.arc(wx + 285, wy + 112, 42, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#16254d";
      ctx.beginPath();
      ctx.arc(wx + 302, wy + 102, 36, 0, Math.PI * 2);
      ctx.fill();

      // Drifting soft clouds
      ctx.fillStyle = "rgba(165, 195, 245, 0.16)";
      for (let ci = 0; ci < 3; ci++) {
        const cx = wx + ((t * (14 + ci * 5) + ci * 145) % (ww + 180)) - 90;
        const cy = wy + 145 + ci * 46;
        ctx.beginPath();
        ctx.ellipse(cx, cy, 74, 22, 0, 0, Math.PI * 2);
        ctx.ellipse(cx + 36, cy - 10, 44, 18, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      // Distant silhouette buildings
      ctx.fillStyle = "#0e1730";
      const bldgs = [[0, 125, 76], [70, 175, 84], [148, 110, 66], [210, 160, 92], [296, 132, 98]];
      bldgs.forEach(([bx, bh, bw], idx) => {
        ctx.fillRect(wx + bx, wy + wh - bh, bw, bh);
        // Tiny warm lit apartment windows
        ctx.fillStyle = "rgba(255, 224, 140, 0.45)";
        for (let r = 0; r < 3; r++) {
          if ((idx + r) % 2 === 0) {
            ctx.fillRect(wx + bx + 14 + (r % 2) * 26, wy + wh - bh + 22 + r * 28, 12, 16);
          }
        }
        ctx.fillStyle = "#0e1730";
      });

      // Animated diagonal raindrops on window glass
      ctx.strokeStyle = "rgba(180, 220, 255, 0.45)";
      ctx.lineWidth = 3;
      ctx.lineCap = "round";
      for (let ri = 0; ri < 26; ri++) {
        const rx = wx + rnd(ri, 1) * ww;
        const ry = wy + ((rnd(ri, 2) * wh + t * (210 + rnd(ri, 3) * 140)) % (wh + 40)) - 20;
        ctx.beginPath();
        ctx.moveTo(rx, ry);
        ctx.lineTo(rx - 8, ry + 24);
        ctx.stroke();
      }
      ctx.restore();

      // Window frame & mullions (cartoon thick ink)
      ctx.strokeStyle = INK;
      ctx.lineWidth = 14;
      ctx.beginPath();
      ctx.roundRect(wx, wy, ww, wh, 18);
      ctx.stroke();
      ctx.fillStyle = "#242c4c";
      ctx.fillRect(wx - 16, wy + wh - 10, ww + 32, 26);
      ctx.strokeRect(wx - 16, wy + wh - 10, ww + 32, 26);
      ctx.strokeStyle = "#202744";
      ctx.lineWidth = 11;
      ctx.beginPath();
      ctx.moveTo(wx + ww / 2, wy); ctx.lineTo(wx + ww / 2, wy + wh);
      ctx.moveTo(wx, wy + wh * 0.54); ctx.lineTo(wx + ww, wy + wh * 0.54);
      ctx.stroke();
      ctx.restore();

      // Wooden floor & baseboard + stylized bedside lamp silhouette
      const floorY = 1190;
      ctx.fillStyle = "#161b30";
      ctx.fillRect(0, floorY, W, H - floorY);
      ctx.fillStyle = "#222945";
      ctx.fillRect(0, floorY - 22, W, 24);
      ctx.strokeStyle = INK;
      ctx.lineWidth = 8;
      ctx.beginPath(); ctx.moveTo(0, floorY - 22); ctx.lineTo(W, floorY - 22); ctx.stroke();

      // Nightstand silhouette left
      ctx.save();
      ctx.translate(px * 0.9, 0);
      ctx.fillStyle = "#1c2238";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 9;
      ctx.beginPath(); ctx.roundRect(70, 975, 195, 220, 16); ctx.fill(); ctx.stroke();
      // Digital clock dynamically synced to story hour!
      ctx.fillStyle = "#0b0e18";
      ctx.beginPath(); ctx.roundRect(102, 932, 128, 46, 10); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#ff4d6d";
      ctx.font = "900 26px 'JetBrains Mono', monospace";
      ctx.textAlign = "center";
      ctx.fillText(clockHint || "02:14", 166, 964);
      ctx.restore();

      // Floating night dust motes
      drawAmbientMotes(ctx, t, "rgba(145, 200, 255, 0.35)", 18);

    } else if (world === "phone_trap") {
      // Dramatic Crimson / Obsidian Psychological Stage
      const bg = ctx.createRadialGradient(W * 0.5, H * 0.44, 60, W * 0.5, H * 0.46, 1150);
      bg.addColorStop(0, "#2c1732");
      bg.addColorStop(0.5, "#171124");
      bg.addColorStop(1, "#090812");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Rotating subtle comic tension rays
      ctx.save();
      ctx.translate(W * 0.5 + px * 0.5, 860 + py * 0.5);
      ctx.rotate(t * 0.09);
      ctx.fillStyle = "rgba(255, 59, 92, 0.065)";
      for (let i = 0; i < 16; i++) {
        ctx.rotate((Math.PI * 2) / 16);
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(-42, -1100);
        ctx.lineTo(42, -1100);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();

      // Pulsing notification radar rings behind protagonist
      for (let r = 0; r < 3; r++) {
        const prog = (t * 0.55 + r * 0.33) % 1;
        const radR = 110 + prog * 460;
        ctx.strokeStyle = `rgba(255, 75, 110, ${(1 - prog) * 0.32})`;
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.arc(W * 0.5, 840, radR, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Painted stage floor
      drawStageFloor(ctx, 1195, "#191229", "#0c0914", "rgba(255, 75, 110, 0.25)");
      drawAmbientMotes(ctx, t, "rgba(255, 110, 140, 0.36)", 16);

    } else if (world === "cafe_split") {
      // Modern Urban Split-Tone Confrontation ("Você" vs "O Ex")
      const leftBg = ctx.createLinearGradient(0, 0, 0, H);
      leftBg.addColorStop(0, "#122138");
      leftBg.addColorStop(0.65, "#1e3252");
      leftBg.addColorStop(1, "#0d1424");
      ctx.fillStyle = leftBg;
      ctx.fillRect(0, 0, W * 0.52, H);

      const rightBg = ctx.createLinearGradient(0, 0, 0, H);
      rightBg.addColorStop(0, "#2b162a");
      rightBg.addColorStop(0.65, "#421e38");
      rightBg.addColorStop(1, "#180d1a");
      ctx.fillStyle = rightBg;
      ctx.fillRect(W * 0.48, 0, W * 0.52, H);

      // Stylized diagonal comic split line
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(W * 0.53, 0);
      ctx.lineTo(W * 0.47, H);
      ctx.lineTo(W, H);
      ctx.lineTo(W, 0);
      ctx.closePath();
      ctx.fillStyle = rightBg;
      ctx.fill();
      ctx.strokeStyle = INK;
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.moveTo(W * 0.53, 0);
      ctx.lineTo(W * 0.47, H);
      ctx.stroke();
      ctx.restore();

      // Soft warm café/street bokeh circles
      for (let i = 0; i < 12; i++) {
        const bx = (rnd(i, 1) * W + Math.sin(t * 0.4 + i) * 18);
        const by = 260 + rnd(i, 2) * 760;
        const br = 24 + rnd(i, 3) * 44;
        ctx.fillStyle = bx < W * 0.5 ? "rgba(110, 185, 255, 0.09)" : "rgba(255, 130, 165, 0.10)";
        ctx.beginPath();
        ctx.arc(bx, by, br, 0, Math.PI * 2);
        ctx.fill();
      }

      drawStageFloor(ctx, 1195, "#191c2e", "#0b0d17", "rgba(245, 183, 59, 0.25)");

    } else if (world === "neuro_lab") {
      // Kurzgesagt / Paint-Explainer Neuroscience Studio
      const bg = ctx.createLinearGradient(0, 0, 0, H);
      bg.addColorStop(0, "#0a1b26");
      bg.addColorStop(0.55, "#102d3e");
      bg.addColorStop(1, "#07121a");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Blueprint scientific grid
      ctx.strokeStyle = "rgba(86, 210, 235, 0.07)";
      ctx.lineWidth = 2;
      const step = 64;
      for (let gx = (px % step); gx < W; gx += step) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke();
      }
      for (let gy = (py % step); gy < H; gy += step) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke();
      }

      // Live Animated Dopamine & Cortisol Meter Board (upper right / mid-back)
      const boardX = 115, boardY = 475, boardW = 850, boardH = 195;
      ctx.save();
      ctx.fillStyle = "rgba(9, 22, 33, 0.82)";
      ctx.strokeStyle = "rgba(86, 210, 235, 0.55)";
      ctx.lineWidth = 5;
      ctx.beginPath(); ctx.roundRect(boardX, boardY, boardW, boardH, 24); ctx.fill(); ctx.stroke();

      const dopaVal = 0.28 + 0.62 * (0.5 + 0.5 * Math.sin(localT * 3.4));
      const cortVal = 0.78 - 0.42 * easeOutCubic(localT / 3.2);

      // Dopamina bar
      ctx.fillStyle = "#f5b73b";
      ctx.font = "900 24px 'JetBrains Mono', monospace";
      ctx.textAlign = "left";
      ctx.fillText("DOPAMINA (PICO DE DÚVIDA)", boardX + 34, boardY + 52);
      ctx.fillStyle = "rgba(255,255,255,0.12)";
      ctx.beginPath(); ctx.roundRect(boardX + 34, boardY + 66, 780, 26, 13); ctx.fill();
      ctx.fillStyle = "#f5b73b";
      ctx.beginPath(); ctx.roundRect(boardX + 34, boardY + 66, 780 * dopaVal, 26, 13); ctx.fill();

      // Cortisol bar
      ctx.fillStyle = "#ff4d6d";
      ctx.fillText("CORTISOL (ANSIEDADE)", boardX + 34, boardY + 132);
      ctx.fillStyle = "rgba(255,255,255,0.12)";
      ctx.beginPath(); ctx.roundRect(boardX + 34, boardY + 146, 780, 26, 13); ctx.fill();
      ctx.fillStyle = "#ff4d6d";
      ctx.beginPath(); ctx.roundRect(boardX + 34, boardY + 146, 780 * cortVal, 26, 13); ctx.fill();
      ctx.restore();

      // Glowing neural synapse nodes floating softly
      const nodes = [[140, 820], [280, 740], [820, 760], [940, 880], [210, 990], [890, 1020]];
      ctx.strokeStyle = "rgba(245, 183, 59, 0.22)";
      ctx.lineWidth = 3;
      for (let i = 0; i < nodes.length - 1; i++) {
        const a = nodes[i], b = nodes[i + 1];
        ctx.beginPath();
        ctx.moveTo(a[0], a[1] + Math.sin(t * 2 + i) * 10);
        ctx.lineTo(b[0], b[1] + Math.cos(t * 2 + i) * 10);
        ctx.stroke();
      }
      nodes.forEach(([nx, ny], i) => {
        const yOff = Math.sin(t * 2 + i) * 10;
        ctx.fillStyle = i % 2 === 0 ? "#f5b73b" : "#38d9f5";
        ctx.beginPath();
        ctx.arc(nx, ny + yOff, 9 + Math.sin(t * 5 + i) * 2.5, 0, Math.PI * 2);
        ctx.fill();
      });

      drawStageFloor(ctx, 1195, "#0f2736", "#07131c", "rgba(56, 217, 245, 0.35)");

    } else if (world === "twist_void") {
      // High-Impact Dramatic Spotlight Stage ("A VIRADA")
      const bg = ctx.createRadialGradient(W * 0.5, 760, 40, W * 0.5, 860, 1060);
      bg.addColorStop(0, "#33223b");
      bg.addColorStop(0.45, "#15111f");
      bg.addColorStop(1, "#07060b");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Dramatic overhead spotlight beam
      const beam = ctx.createLinearGradient(W * 0.5, 0, W * 0.5, 1260);
      beam.addColorStop(0, "rgba(245, 183, 59, 0.34)");
      beam.addColorStop(0.65, "rgba(245, 183, 59, 0.08)");
      beam.addColorStop(1, "rgba(245, 183, 59, 0)");
      ctx.fillStyle = beam;
      ctx.beginPath();
      ctx.moveTo(W * 0.34, 0);
      ctx.lineTo(W * 0.66, 0);
      ctx.lineTo(W * 0.92, 1260);
      ctx.lineTo(W * 0.08, 1260);
      ctx.closePath();
      ctx.fill();

      // Comic impact speedlines bursting outward on first 1.2s
      const burstA = clamp(1 - localT * 0.55, 0.12, 0.45);
      ctx.save();
      ctx.translate(W * 0.5, 840);
      ctx.strokeStyle = `rgba(245, 183, 59, ${burstA})`;
      ctx.lineWidth = 4;
      for (let i = 0; i < 24; i++) {
        const a = (i / 24) * Math.PI * 2 + Math.floor(t * 6) * 0.03;
        const r0 = 260 + (i % 3) * 55;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * r0, Math.sin(a) * r0);
        ctx.lineTo(Math.cos(a) * 840, Math.sin(a) * 840);
        ctx.stroke();
      }
      ctx.restore();

      drawStageFloor(ctx, 1195, "#1d1626", "#0b0910", "rgba(245, 183, 59, 0.42)");
      drawAmbientMotes(ctx, t, "rgba(245, 183, 59, 0.52)", 22);

    } else if (world === "rain_car") {
      // Inside parked car looking through rainy night windshield with glowing neon city bokeh!
      const bg = ctx.createLinearGradient(0, 0, 0, H);
      bg.addColorStop(0, "#0b1324");
      bg.addColorStop(0.58, "#16243d");
      bg.addColorStop(1, "#090d17");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Stylized car windshield frame & wet blurred city headlights outside
      ctx.save();
      ctx.fillStyle = "rgba(255, 78, 108, 0.28)";
      for (let i = 0; i < 6; i++) {
        const bx = 130 + i * 168 + Math.sin(t * 0.5 + i) * 14 + px * 0.6;
        const by = 480 + (i % 3) * 95;
        ctx.beginPath(); ctx.arc(bx, by, 34 + (i % 2) * 16, 0, Math.PI * 2); ctx.fill();
      }
      ctx.fillStyle = "rgba(255, 212, 110, 0.24)";
      for (let i = 0; i < 5; i++) {
        const bx = 200 + i * 175 + px * 0.5;
        const by = 540 + (i % 2) * 110;
        ctx.beginPath(); ctx.arc(bx, by, 26 + (i % 3) * 10, 0, Math.PI * 2); ctx.fill();
      }
      // Heavy animated diagonal rain streaks across windshield
      ctx.strokeStyle = "rgba(175, 222, 255, 0.42)";
      ctx.lineWidth = 3.5;
      ctx.lineCap = "round";
      for (let ri = 0; ri < 44; ri++) {
        const rx = rnd(ri, 1) * W;
        const ry = ((rnd(ri, 2) * 1200 + t * (340 + rnd(ri, 3) * 180)) % 1240) - 40;
        ctx.beginPath(); ctx.moveTo(rx, ry); ctx.lineTo(rx - 14, ry + 42); ctx.stroke();
      }
      // Car roof & side pillars framing scene
      ctx.fillStyle = "#0e111a";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.moveTo(0, 0); ctx.lineTo(135, 0); ctx.lineTo(65, 1195); ctx.lineTo(0, 1195); ctx.closePath();
      ctx.fill(); ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(W, 0); ctx.lineTo(W - 135, 0); ctx.lineTo(W - 65, 1195); ctx.lineTo(W, 1195); ctx.closePath();
      ctx.fill(); ctx.stroke();
      // Steering wheel & glowing dashboard silhouette
      ctx.fillStyle = "#141824";
      ctx.beginPath(); ctx.roundRect(120, 1085, 840, 125, 42); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "rgba(56, 217, 245, 0.65)";
      ctx.beginPath(); ctx.roundRect(210, 1118, 180, 32, 10); ctx.fill();
      ctx.restore();

      drawStageFloor(ctx, 1195, "#141826", "#080a10", "rgba(86, 200, 255, 0.35)");

    } else if (world === "bar_neon") {
      // Stylish Night Lounge / Bar with Warm Neon Signs & Hanging Lights
      const bg = ctx.createLinearGradient(0, 0, 0, H);
      bg.addColorStop(0, "#140d21");
      bg.addColorStop(0.55, "#281433");
      bg.addColorStop(1, "#0d0914");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Hanging amber pendant lamps with soft glow
      [250, 540, 830].forEach((lx, i) => {
        const sway = Math.sin(t * 1.4 + i) * 6;
        const glow = ctx.createRadialGradient(lx + sway, 370, 12, lx + sway, 370, 210);
        glow.addColorStop(0, "rgba(255, 196, 92, 0.34)");
        glow.addColorStop(1, "rgba(255, 196, 92, 0)");
        ctx.fillStyle = glow;
        ctx.beginPath(); ctx.arc(lx + sway, 370, 210, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = INK; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(lx, 0); ctx.lineTo(lx + sway, 330); ctx.stroke();
        ctx.fillStyle = "#2b2038";
        ctx.beginPath(); ctx.moveTo(lx + sway - 42, 368); ctx.lineTo(lx + sway + 42, 368); ctx.lineTo(lx + sway + 18, 328); ctx.lineTo(lx + sway - 18, 328); ctx.closePath();
        ctx.fill(); ctx.stroke();
      });

      // Glowing Neon Sign on Back Wall ("SEXTA • 23H")
      ctx.save();
      ctx.translate(W * 0.5 + px * 0.5, 560);
      ctx.strokeStyle = "rgba(255, 68, 128, 0.72)";
      ctx.lineWidth = 6;
      ctx.beginPath(); ctx.roundRect(-210, -48, 420, 96, 22); ctx.stroke();
      ctx.fillStyle = "rgba(255, 110, 155, 0.9)";
      ctx.font = "900 34px 'JetBrains Mono', monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("OPEN • LOUNGE", 0, 2);
      ctx.restore();

      // Bar counter silhouette
      ctx.fillStyle = "#1d1328";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 9;
      ctx.fillRect(0, 1020, W, 175);
      ctx.strokeRect(-10, 1020, W + 20, 18);

      drawStageFloor(ctx, 1195, "#1f1229", "#0b0710", "rgba(255, 78, 136, 0.38)");
      drawAmbientMotes(ctx, t, "rgba(255, 170, 110, 0.45)", 20);

    } else if (world === "gym_focus") {
      // Modern Dark-Gold Training Studio / Self-Rebuild Focus Environment
      const bg = ctx.createLinearGradient(0, 0, 0, H);
      bg.addColorStop(0, "#10141f");
      bg.addColorStop(0.6, "#1b2333");
      bg.addColorStop(1, "#0b0e15");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Dramatic diagonal motivation gym spotlights
      const beam = ctx.createLinearGradient(180, 0, 680, 1180);
      beam.addColorStop(0, "rgba(245, 183, 59, 0.25)");
      beam.addColorStop(0.7, "rgba(245, 183, 59, 0.05)");
      beam.addColorStop(1, "rgba(245, 183, 59, 0)");
      ctx.fillStyle = beam;
      ctx.beginPath(); ctx.moveTo(120, 0); ctx.lineTo(440, 0); ctx.lineTo(860, 1195); ctx.lineTo(260, 1195); ctx.closePath(); ctx.fill();

      // Stylized wall mirror panels + barbell rack silhouette in background
      ctx.save();
      ctx.translate(px * 0.6, 0);
      ctx.fillStyle = "rgba(180, 210, 240, 0.06)";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 7;
      for (let m = 0; m < 3; m++) {
        ctx.beginPath(); ctx.roundRect(95 + m * 305, 470, 275, 560, 14); ctx.fill(); ctx.stroke();
      }
      // Subtle dumbbell rack silhouette on left
      ctx.fillStyle = "#131824";
      ctx.beginPath(); ctx.roundRect(80, 990, 220, 205, 12); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#f5b73b";
      ctx.fillRect(105, 1020, 170, 10);
      ctx.fillRect(105, 1085, 170, 10);
      ctx.restore();

      drawStageFloor(ctx, 1195, "#19202e", "#0a0d14", "rgba(245, 183, 59, 0.42)");
      drawAmbientMotes(ctx, t, "rgba(245, 183, 59, 0.48)", 18);

    } else {
      // golden_rise — Radiant Golden Sunrise & Emotional Victory!
      const sky = ctx.createLinearGradient(0, 0, 0, 1250);
      sky.addColorStop(0, "#1f1938");
      sky.addColorStop(0.32, "#612c48");
      sky.addColorStop(0.66, "#d46a43");
      sky.addColorStop(0.92, "#f7b955");
      sky.addColorStop(1, "#ffe59c");
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, W, H);

      // Glowing rising sun behind character
      const sunX = W * 0.5 + px * 0.3;
      const sunY = 930 + py * 0.25;
      const sunGlow = ctx.createRadialGradient(sunX, sunY, 50, sunX, sunY, 580);
      sunGlow.addColorStop(0, "rgba(255, 246, 200, 0.95)");
      sunGlow.addColorStop(0.35, "rgba(255, 204, 102, 0.48)");
      sunGlow.addColorStop(1, "rgba(255, 170, 80, 0)");
      ctx.fillStyle = sunGlow;
      ctx.fillRect(0, 200, W, 1150);

      // Rotating volumetric golden sunbeams
      ctx.save();
      ctx.translate(sunX, sunY);
      ctx.rotate(t * 0.08);
      ctx.fillStyle = "rgba(255, 244, 195, 0.14)";
      for (let i = 0; i < 14; i++) {
        ctx.rotate((Math.PI * 2) / 14);
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(-48, -980);
        ctx.lineTo(48, -980);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();

      // Sun disc
      ctx.fillStyle = "#fff5cc";
      ctx.beginPath();
      ctx.arc(sunX, sunY, 138, 0, Math.PI * 2);
      ctx.fill();

      // Soft warm cartoon clouds drifting
      ctx.fillStyle = "rgba(255, 232, 192, 0.32)";
      for (let ci = 0; ci < 4; ci++) {
        const cx = ((t * (18 + ci * 7) + ci * 310) % (W + 320)) - 160;
        const cy = 320 + ci * 110;
        ctx.beginPath();
        ctx.ellipse(cx, cy, 128, 34, 0, 0, Math.PI * 2);
        ctx.ellipse(cx + 55, cy - 16, 76, 28, 0, 0, Math.PI * 2);
        ctx.ellipse(cx - 52, cy - 10, 68, 24, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      // Warm city horizon silhouette
      ctx.fillStyle = "rgba(58, 28, 48, 0.55)";
      for (let b = 0; b < 11; b++) {
        const bx = b * 108 - 20 + px * 0.5;
        const bh = 95 + rnd(b, 4) * 145;
        ctx.fillRect(bx, 1195 - bh, 96, bh);
      }

      drawStageFloor(ctx, 1195, "#2b1d2e", "#120c17", "rgba(255, 214, 120, 0.55)");
      drawAmbientMotes(ctx, t, "rgba(255, 234, 150, 0.65)", 28);
    }

    // Subtle top/bottom cinematic readability gradient (NEVER darkens center characters!)
    const veil = ctx.createLinearGradient(0, 0, 0, H);
    veil.addColorStop(0, "rgba(8, 9, 14, 0.54)");
    veil.addColorStop(0.24, "rgba(8, 9, 14, 0.04)");
    veil.addColorStop(0.60, "rgba(8, 9, 14, 0.02)");
    veil.addColorStop(0.74, "rgba(8, 9, 14, 0.56)");
    veil.addColorStop(1, "rgba(8, 9, 14, 0.88)");
    ctx.fillStyle = veil;
    ctx.fillRect(0, 0, W, H);
  }

  function drawStageFloor(ctx, floorY, colTop, colBot, glowCol) {
    const fg = ctx.createLinearGradient(0, floorY, 0, H);
    fg.addColorStop(0, colTop);
    fg.addColorStop(0.35, colBot);
    fg.addColorStop(1, "#07070c");
    ctx.fillStyle = fg;
    ctx.fillRect(0, floorY, W, H - floorY);

    // Horizon accent rim line
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(0, floorY); ctx.lineTo(W, floorY); ctx.stroke();
    ctx.strokeStyle = glowCol;
    ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(0, floorY + 5); ctx.lineTo(W, floorY + 5); ctx.stroke();
  }

  function drawAmbientMotes(ctx, t, col, count) {
    ctx.save();
    ctx.fillStyle = col;
    for (let i = 0; i < count; i++) {
      const x = (rnd(i, 10) * W + Math.sin(t * 0.8 + i) * 32 + W) % W;
      const y = (rnd(i, 11) * 1250 - t * (26 + rnd(i, 12) * 28) + 1250 * 20) % 1250;
      const r = 2.5 + rnd(i, 13) * 4.5;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  // ── Código Zero PDF Product Prop (Protocolo 14 Dias + 16 Scripts SOS!) ─────
  function drawCodigoZeroPDF(ctx, x, y, scale = 1.0, t = 0, localT = 1) {
    const pop = easeOutBack(clamp(localT / 0.32, 0, 1));
    const floatY = Math.sin(t * 4.2) * 5;
    ctx.save();
    ctx.translate(x, y + floatY);
    ctx.scale(scale * pop, scale * pop);

    // Golden luxury aura behind the PDF book/guide
    const glow = ctx.createRadialGradient(0, 0, 10, 0, 0, 135);
    glow.addColorStop(0, "rgba(245, 183, 59, 0.68)");
    glow.addColorStop(0.55, "rgba(245, 183, 59, 0.22)");
    glow.addColorStop(1, "rgba(245, 183, 59, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath(); ctx.arc(0, 0, 135, 0, Math.PI * 2); ctx.fill();

    // Subtle floating checklist page peeking behind cover
    ctx.save();
    ctx.translate(34, -14);
    ctx.rotate(0.14 + Math.sin(t * 3.2) * 0.04);
    ctx.fillStyle = "#fffcf5";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath(); ctx.roundRect(-34, -46, 68, 92, 10); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#22c55e";
    ctx.font = "900 16px Inter, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("✓ DIA 14", -24, -18);
    ctx.fillText("✓ SOS", -24, 4);
    ctx.fillStyle = "#1b1222";
    ctx.fillRect(-24, 18, 44, 5);
    ctx.fillRect(-24, 30, 36, 5);
    ctx.restore();

    // Main Obsidian & Gold PDF Cover ("CÓDIGO ZERO • PDF")
    ctx.save();
    ctx.rotate(-0.07 + Math.sin(t * 2.8) * 0.025);
    // Cover shadow
    ctx.fillStyle = "rgba(8, 6, 15, 0.55)";
    ctx.beginPath(); ctx.roundRect(-48, -62, 104, 136, 14); ctx.fill();

    // Book spine + front cover
    const cov = ctx.createLinearGradient(-52, -68, 52, 68);
    cov.addColorStop(0, "#1d2233");
    cov.addColorStop(0.55, "#11131e");
    cov.addColorStop(1, "#241d2e");
    ctx.fillStyle = cov;
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8;
    ctx.beginPath(); ctx.roundRect(-52, -68, 104, 136, 14); ctx.fill(); ctx.stroke();

    // Gold border trim
    ctx.strokeStyle = "#f5b73b";
    ctx.lineWidth = 3.5;
    ctx.beginPath(); ctx.roundRect(-43, -59, 86, 118, 9); ctx.stroke();

    // Top PDF badge pill
    ctx.fillStyle = "#ff3b5c";
    ctx.beginPath(); ctx.roundRect(-24, -52, 48, 20, 6); ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = "900 13px 'JetBrains Mono', monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("PDF", 0, -41);

    // Center Gold CZ Seal
    ctx.fillStyle = "#f5b73b";
    ctx.beginPath(); ctx.arc(0, -10, 20, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = INK;
    ctx.font = "900 18px Inter, sans-serif";
    ctx.fillText("CZ", 0, -9);

    // Title on cover
    ctx.fillStyle = "#ffffff";
    ctx.font = "900 15px Inter, sans-serif";
    ctx.fillText("CÓDIGO", 0, 24);
    ctx.fillStyle = "#f5b73b";
    ctx.font = "900 16px Inter, sans-serif";
    ctx.fillText("ZERO", 0, 41);
    ctx.fillStyle = "#cbd5e1";
    ctx.font = "800 10px 'JetBrains Mono', monospace";
    ctx.fillText("16 SCRIPTS", 0, 54);
    ctx.restore();

    // Two orbiting sparkles
    drawFourPointStar(ctx, -64, -58, 11, "#ffe47a");
    drawFourPointStar(ctx, 68, 42, 9, "#ffe47a");
    ctx.restore();
  }

  // ── Expressive Props & Comic Reaction Emblems ──────────────────────────────
  function drawSmartphone(ctx, x, y, angle = 0, glowCol = "#4cc9ff", faceDown = false, alertRed = false) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);

    if (!faceDown) {
      // Soft screen light aura
      const aura = ctx.createRadialGradient(0, -4, 6, 0, -4, 115);
      aura.addColorStop(0, alertRed ? "rgba(255, 68, 102, 0.55)" : "rgba(76, 201, 255, 0.52)");
      aura.addColorStop(1, "rgba(76, 201, 255, 0)");
      ctx.fillStyle = aura;
      ctx.beginPath(); ctx.arc(0, -4, 115, 0, Math.PI * 2); ctx.fill();
    }

    // Phone chassis
    ctx.fillStyle = faceDown ? "#262a38" : "#151924";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.roundRect(-24, -44, 48, 88, 12);
    ctx.fill();
    ctx.stroke();

    if (faceDown) {
      // Back camera bump
      ctx.fillStyle = "#11131a";
      ctx.beginPath(); ctx.roundRect(-14, -34, 18, 22, 5); ctx.fill();
      ctx.fillStyle = "#4b5563";
      ctx.beginPath(); ctx.arc(-5, -27, 4, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(-5, -17, 4, 0, Math.PI * 2); ctx.fill();
    } else {
      // Glowing screen
      ctx.fillStyle = alertRed ? "#ff4d6d" : glowCol;
      ctx.beginPath();
      ctx.roundRect(-17, -34, 34, 68, 6);
      ctx.fill();
      // Tiny chat bubbles on screen
      ctx.fillStyle = "rgba(255,255,255,0.92)";
      ctx.beginPath(); ctx.roundRect(-12, -24, 22, 10, 4); ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,0.75)";
      ctx.beginPath(); ctx.roundRect(-6, -8, 18, 10, 4); ctx.fill();
    }
    ctx.restore();
  }

  function drawReactionEmblem(ctx, fx, x, y, t, localT) {
    if (!fx || fx === "none") return;
    const pop = easeOutBack(clamp(localT / 0.28, 0, 1));
    const pulse = 0.5 + 0.5 * Math.sin(t * 9);

    ctx.save();
    ctx.translate(x, y);
    ctx.scale(pop, pop);

    if (fx === "sweat") {
      const dropY = (t * 42) % 24;
      ctx.translate(0, dropY);
      ctx.fillStyle = "#72dcff";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.moveTo(0, -26);
      ctx.bezierCurveTo(20, 0, 20, 24, 0, 24);
      ctx.bezierCurveTo(-20, 24, -20, 0, 0, -26);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      ctx.fillStyle = WHITE;
      ctx.beginPath(); ctx.ellipse(-5, 6, 4.5, 6.5, -0.25, 0, Math.PI * 2); ctx.fill();

    } else if (fx === "shock") {
      ctx.translate(0, -pulse * 8);
      ctx.scale(1 + pulse * 0.1, 1 + pulse * 0.1);
      ctx.fillStyle = "#ffe047";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 7;
      ctx.beginPath(); ctx.roundRect(-13, -52, 26, 56, 11); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.arc(0, 24, 13, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

    } else if (fx === "anger") {
      ctx.scale(0.92 + pulse * 0.22, 0.92 + pulse * 0.22);
      ctx.strokeStyle = "#ff3b5c";
      ctx.lineWidth = 8;
      ctx.lineCap = "round";
      for (let i = 0; i < 4; i++) {
        ctx.save();
        ctx.rotate(i * Math.PI * 0.5 + 0.35);
        ctx.beginPath();
        ctx.moveTo(6, -20);
        ctx.quadraticCurveTo(9, -6, 20, -6);
        ctx.stroke();
        ctx.restore();
      }

    } else if (fx === "broken_heart") {
      const s = 1 + pulse * 0.08;
      ctx.scale(s, s);
      // Left half
      ctx.save();
      ctx.translate(-5 - pulse * 3, 0);
      ctx.rotate(-0.08);
      ctx.fillStyle = "#ff3b5c";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(0, 34);
      ctx.bezierCurveTo(-46, 8, -48, -32, -16, -34);
      ctx.bezierCurveTo(-4, -34, 0, -22, 0, -16);
      ctx.lineTo(-8, -2); ctx.lineTo(4, 10); ctx.lineTo(-4, 22);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      ctx.restore();
      // Right half
      ctx.save();
      ctx.translate(5 + pulse * 3, 0);
      ctx.rotate(0.08);
      ctx.fillStyle = "#e02447";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 7;
      ctx.beginPath();
      ctx.moveTo(0, 34);
      ctx.bezierCurveTo(46, 8, 48, -32, 16, -34);
      ctx.bezierCurveTo(4, -34, 0, -22, 0, -16);
      ctx.lineTo(-8, -2); ctx.lineTo(4, 10); ctx.lineTo(-4, 22);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      ctx.restore();

    } else if (fx === "ghost_ticks") {
      // Mocking blue WhatsApp ✓✓ drifting up
      ctx.translate(0, Math.sin(t * 4) * 7);
      ctx.fillStyle = "rgba(18, 24, 38, 0.9)";
      ctx.strokeStyle = "#48b6ff";
      ctx.lineWidth = 5;
      ctx.beginPath(); ctx.roundRect(-58, -28, 116, 56, 28); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#48b6ff";
      ctx.font = "900 32px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("✓✓", 0, 2);

    } else if (fx === "red_x") {
      ctx.rotate(-0.08);
      ctx.strokeStyle = INK;
      ctx.lineWidth = 22;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-26, -26); ctx.lineTo(26, 26);
      ctx.moveTo(26, -26); ctx.lineTo(-26, 26);
      ctx.stroke();
      ctx.strokeStyle = "#ff3b5c";
      ctx.lineWidth = 13;
      ctx.stroke();

    } else if (fx === "lightbulb") {
      // Golden insight bulb
      const glow = ctx.createRadialGradient(0, -10, 6, 0, -10, 62);
      glow.addColorStop(0, "rgba(255, 226, 102, 0.72)");
      glow.addColorStop(1, "rgba(255, 226, 102, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath(); ctx.arc(0, -10, 62, 0, Math.PI * 2); ctx.fill();

      ctx.fillStyle = "#ffe159";
      ctx.strokeStyle = INK;
      ctx.lineWidth = 6.5;
      ctx.beginPath(); ctx.arc(0, -14, 24, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#9ca3af";
      ctx.beginPath(); ctx.roundRect(-11, 8, 22, 16, 5); ctx.fill(); ctx.stroke();
      // Rays
      ctx.strokeStyle = "#ffe159";
      ctx.lineWidth = 5;
      for (let i = 0; i < 5; i++) {
        const a = -Math.PI + (i / 4) * Math.PI;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * 32, -14 + Math.sin(a) * 32);
        ctx.lineTo(Math.cos(a) * (44 + pulse * 6), -14 + Math.sin(a) * (44 + pulse * 6));
        ctx.stroke();
      }

    } else if (fx === "golden_aura") {
      // Sparkling victory stars
      for (let i = 0; i < 4; i++) {
        const ang = t * 1.4 + (i * Math.PI) / 2;
        const sx = Math.cos(ang) * 44;
        const sy = Math.sin(ang) * 28;
        drawFourPointStar(ctx, sx, sy, 14 + (i % 2) * 6, "#ffe47a");
      }
    }
    ctx.restore();
  }

  function drawFourPointStar(ctx, x, y, r, col) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = col;
    ctx.strokeStyle = INK;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(0, -r);
    ctx.quadraticCurveTo(r * 0.22, -r * 0.22, r, 0);
    ctx.quadraticCurveTo(r * 0.22, r * 0.22, 0, r);
    ctx.quadraticCurveTo(-r * 0.22, r * 0.22, -r, 0);
    ctx.quadraticCurveTo(-r * 0.22, -r * 0.22, 0, -r);
    ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawImpactBurst(ctx, x, y, r, col = "#f5b73b") {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = col;
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    ctx.beginPath();
    const spikes = 10;
    for (let i = 0; i < spikes * 2; i++) {
      const rr = i % 2 === 0 ? r : r * 0.48;
      const a = (i / (spikes * 2)) * Math.PI * 2;
      if (i === 0) ctx.moveTo(Math.cos(a) * rr, Math.sin(a) * rr);
      else ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr);
    }
    ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  // ── Speech Bubble with Comic Ink Outline & Directional Tail ────────────────
  function drawSpeechBubble(ctx, text, x, y, tailDir = "down", style = "light", pop = 1) {
    if (!text || pop <= 0.02) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(pop, pop);

    ctx.font = "800 30px 'Inter', -apple-system, sans-serif";
    const maxW = 420;
    const words = String(text).split(/\s+/);
    const lines = [];
    let cur = "";
    for (const w of words) {
      const test = cur ? cur + " " + w : w;
      if (ctx.measureText(test).width > maxW && cur) {
        lines.push(cur);
        cur = w;
      } else {
        cur = test;
      }
    }
    if (cur) lines.push(cur);

    let boxW = 0;
    lines.forEach((l) => { boxW = Math.max(boxW, ctx.measureText(l).width); });
    boxW = clamp(boxW + 58, 175, maxW + 58);
    const lineH = 38;
    const boxH = lines.length * lineH + 38;
    const bx = -boxW / 2;
    const by = -boxH / 2;

    // Comic drop shadow
    ctx.fillStyle = "rgba(10, 8, 18, 0.55)";
    ctx.beginPath();
    ctx.roundRect(bx + 8, by + 10, boxW, boxH, 24);
    ctx.fill();

    // Bubble fill
    const isDark = style === "dark";
    const isRed = style === "crimson";
    ctx.fillStyle = isRed ? "#ff3b5c" : isDark ? "#1a1f2e" : "#fffcf5";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8;

    // Tail polygon merged cleanly
    ctx.beginPath();
    ctx.roundRect(bx, by, boxW, boxH, 24);
    ctx.fill();
    ctx.stroke();

    // Directional tail
    ctx.beginPath();
    if (tailDir === "down_left") {
      ctx.moveTo(bx + 42, by + boxH - 4);
      ctx.lineTo(bx + 18, by + boxH + 34);
      ctx.lineTo(bx + 76, by + boxH - 4);
    } else if (tailDir === "down_right") {
      ctx.moveTo(bx + boxW - 76, by + boxH - 4);
      ctx.lineTo(bx + boxW - 18, by + boxH + 34);
      ctx.lineTo(bx + boxW - 42, by + boxH - 4);
    } else {
      ctx.moveTo(-18, by + boxH - 4);
      ctx.lineTo(0, by + boxH + 32);
      ctx.lineTo(18, by + boxH - 4);
    }
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    // Cover inner seam
    ctx.fillRect(bx + 20, by + boxH - 12, boxW - 40, 14);

    // Bubble text
    ctx.fillStyle = isRed || isDark ? "#ffffff" : "#181320";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    lines.forEach((line, idx) => {
      const ly = by + 22 + lineH * (idx + 0.5);
      ctx.fillText(line, 0, ly);
    });
    ctx.restore();
  }

  // ── Cartoon Brain Character (For Neuroscience Scenes!) ─────────────────────
  function drawBrainActor(ctx, x, y, scale, t, localT, mouthOpen, expr) {
    const pop = easeOutBack(clamp(localT / 0.30, 0, 1));
    const hover = Math.sin(t * 3.8) * 14;
    const sq = 1 + Math.sin(t * 7.6) * 0.025;

    ctx.save();
    ctx.translate(x, y + hover);
    ctx.scale(scale * pop * sq, scale * pop / sq);

    // Shadow on floor
    ctx.fillStyle = "rgba(0,0,0,0.34)";
    ctx.beginPath();
    ctx.ellipse(0, 210 - hover * 0.6, 115, 22, 0, 0, Math.PI * 2);
    ctx.fill();

    // Glowing neural halo
    const aura = ctx.createRadialGradient(0, 0, 40, 0, 0, 210);
    aura.addColorStop(0, "rgba(245, 183, 59, 0.32)");
    aura.addColorStop(1, "rgba(245, 183, 59, 0)");
    ctx.fillStyle = aura;
    ctx.beginPath(); ctx.arc(0, 0, 210, 0, Math.PI * 2); ctx.fill();

    // Stickman legs
    drawLimb(ctx, -42, 108, -50, 152, -46, 195, 14, INK);
    drawLimb(ctx, 42, 108, 50, 152, 46, 195, 14, INK);
    // Cute sneakers
    ctx.fillStyle = "#f5b73b"; ctx.strokeStyle = INK; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.ellipse(-54, 198, 22, 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(54, 198, 22, 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

    // Stickman gesturing arms
    const wave = Math.sin(t * 6.5) * 18;
    drawLimb(ctx, -112, 24, -158, -10 + wave, -178, -68 + wave, 14, INK);
    drawLimb(ctx, 112, 24, 158, 12 - wave * 0.6, 178, -42 - wave * 0.6, 14, INK);
    ctx.fillStyle = INK;
    ctx.beginPath(); ctx.arc(-178, -68 + wave, 14, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(178, -42 - wave * 0.6, 14, 0, Math.PI * 2); ctx.fill();

    // Plump scalloped cartoon brain cloud
    ctx.fillStyle = "#ff9bb5";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 11;
    ctx.beginPath();
    ctx.arc(-62, -40, 62, 0, Math.PI * 2);
    ctx.arc(62, -40, 62, 0, Math.PI * 2);
    ctx.arc(0, -68, 66, 0, Math.PI * 2);
    ctx.arc(-74, 24, 58, 0, Math.PI * 2);
    ctx.arc(74, 24, 58, 0, Math.PI * 2);
    ctx.arc(0, 44, 68, 0, Math.PI * 2);
    ctx.fill();

    // Outer scalloped silhouette outline
    const lobes = [[-62, -40, 62], [0, -68, 66], [62, -40, 62], [74, 24, 58], [0, 44, 68], [-74, 24, 58]];
    ctx.save();
    ctx.strokeStyle = INK;
    ctx.lineWidth = 10;
    lobes.forEach(([lx, ly, lr]) => {
      ctx.beginPath(); ctx.arc(lx, ly, lr, 0, Math.PI * 2); ctx.stroke();
    });
    // Refill interior clean pink so inner circles merge into plump brain!
    ctx.fillStyle = "#ff9bb5";
    lobes.forEach(([lx, ly, lr]) => {
      ctx.beginPath(); ctx.arc(lx, ly, lr - 4, 0, Math.PI * 2); ctx.fill();
    });
    // Soft bottom shadow & top gloss
    ctx.fillStyle = "rgba(195, 70, 110, 0.24)";
    ctx.beginPath(); ctx.ellipse(10, 64, 96, 34, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "rgba(255, 232, 240, 0.55)";
    ctx.beginPath(); ctx.ellipse(-38, -86, 30, 14, -0.35, 0, Math.PI * 2); ctx.fill();
    // Stylized brain folds
    ctx.strokeStyle = "#b84568";
    ctx.lineWidth = 6;
    ctx.lineCap = "round";
    ctx.beginPath(); ctx.arc(-44, -46, 22, 0.3, 2.5); ctx.stroke();
    ctx.beginPath(); ctx.arc(46, -50, 22, 0.6, 2.8); ctx.stroke();
    ctx.beginPath(); ctx.arc(78, 12, 18, 2.2, 4.4); ctx.stroke();
    ctx.restore();

    // Expressive eyes + lip-sync mouth on the brain!
    drawExpressiveFace(ctx, 0, 6, 185, expr || "determined", 0, 0, isBlinking(t, 71), mouthOpen, false, false, false, "#ff9bb5");

    // Glowing lightning bolt above brain
    ctx.fillStyle = "#ffe047";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(6, -182); ctx.lineTo(-18, -138); ctx.lineTo(2, -138);
    ctx.lineTo(-10, -104); ctx.lineTo(24, -150); ctx.lineTo(4, -150);
    ctx.closePath();
    ctx.fill(); ctx.stroke();

    ctx.restore();
  }

  // ── Natural Deterministic Blinking ─────────────────────────────────────────
  function isBlinking(t, seed) {
    const period = 3.1 + rnd(seed, 9) * 1.4;
    const ph = (t + rnd(seed, 8) * 3) % period;
    return ph > period - 0.14;
  }

  // ── Expressive Cartoon Face (Lumina Bean-Head + Catchlights + Lip-Sync!) ───
  function drawExpressiveFace(ctx, cx, cy, headW, expr, facing, lookX, blink, mouthOpen, lashes, glasses, phoneGlow, skinCol = "#f6cfa9") {
    const u = headW / 100;
    const fx = cx + facing * 8 * u;
    const ey = cy - 2 * u;
    const exGap = 15.5 * u;

    // Rosy subtle blush cheeks for warmth & appeal
    const blushCol = expr === "heartbreak" || expr === "anxious" ? "rgba(120, 175, 255, 0.22)" : "rgba(255, 118, 138, 0.26)";
    ctx.fillStyle = blushCol;
    ctx.beginPath(); ctx.ellipse(fx - 26 * u, ey + 14 * u, 9 * u, 5.5 * u, 0, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(fx + 26 * u, ey + 14 * u, 9 * u, 5.5 * u, 0, 0, Math.PI * 2); ctx.fill();

    // Eyes
    for (const side of [-1, 1]) {
      const ex = fx + side * exGap;
      const px = ex + lookX * 3.8 * u;

      if (blink && expr !== "shock") {
        ctx.strokeStyle = INK;
        ctx.lineWidth = 4.6 * u;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(ex - 9 * u, ey + 1 * u);
        ctx.quadraticCurveTo(ex, ey + 5 * u, ex + 9 * u, ey + 1 * u);
        ctx.stroke();
      } else if (expr === "shock") {
        // Wide cartoon shock eyes
        ctx.fillStyle = WHITE;
        ctx.strokeStyle = INK;
        ctx.lineWidth = 3.8 * u;
        ctx.beginPath(); ctx.ellipse(ex, ey, 11.5 * u, 13 * u, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = INK;
        ctx.beginPath(); ctx.arc(px, ey + 1 * u, 4.2 * u, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = WHITE;
        ctx.beginPath(); ctx.arc(px - 1.5 * u, ey - 1 * u, 1.8 * u, 0, Math.PI * 2); ctx.fill();
      } else if (expr === "calm" || expr === "confident" && side === 99) {
        // Warm happy curved eyes
        ctx.strokeStyle = INK;
        ctx.lineWidth = 4.8 * u;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(ex, ey + 4 * u, 9.5 * u, Math.PI * 1.12, Math.PI * 1.88);
        ctx.stroke();
      } else if (expr === "wink" && side === 1) {
        ctx.strokeStyle = INK;
        ctx.lineWidth = 4.8 * u;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.arc(ex, ey + 4 * u, 9.5 * u, Math.PI * 1.12, Math.PI * 1.88);
        ctx.stroke();
      } else {
        // Expressive glossy Bean-Head eyes with white sclera rim & catchlight!
        const rY = expr === "smug" || expr === "determined" ? 7.8 * u : expr === "anxious" ? 10.5 * u : 9.4 * u;
        const rX = expr === "anxious" ? 8.2 * u : 7.6 * u;
        ctx.fillStyle = WHITE;
        ctx.strokeStyle = INK;
        ctx.lineWidth = 3.2 * u;
        ctx.beginPath(); ctx.ellipse(ex, ey, rX + 1.8 * u, rY + 1.2 * u, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

        // Pupil
        ctx.fillStyle = INK;
        ctx.beginPath(); ctx.ellipse(px, ey + 0.5 * u, rX * 0.68, rY * 0.72, 0, 0, Math.PI * 2); ctx.fill();

        // Bright specular catchlight (brings characters to life!)
        ctx.fillStyle = phoneGlow ? "#b8ecff" : WHITE;
        ctx.beginPath(); ctx.arc(px - 2.2 * u, ey - 2.6 * u, 2.6 * u, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(px + 2.2 * u, ey + 2.4 * u, 1.2 * u, 0, Math.PI * 2); ctx.fill();

        // Half-lid for smug / determined / heartbreak
        if (expr === "smug" || expr === "determined") {
          ctx.fillStyle = skinCol;
          ctx.beginPath();
          ctx.rect(ex - 11 * u, ey - 14 * u, 22 * u, 11 * u);
          ctx.fill();
          ctx.strokeStyle = INK;
          ctx.lineWidth = 3.8 * u;
          ctx.beginPath();
          ctx.moveTo(ex - 10 * u, ey - 3.2 * u);
          ctx.lineTo(ex + 10 * u, ey - 3.2 * u);
          ctx.stroke();
        }
      }

      // Subtle feminine lashes
      if (lashes) {
        ctx.strokeStyle = INK;
        ctx.lineWidth = 3.2 * u;
        ctx.lineCap = "round";
        const lx = ex + side * 9 * u;
        ctx.beginPath();
        ctx.moveTo(lx, ey - 4 * u);
        ctx.lineTo(lx + side * 5.5 * u, ey - 8 * u);
        ctx.stroke();
      }

      // Dynamic expressive eyebrows
      ctx.strokeStyle = INK;
      ctx.lineWidth = 5.2 * u;
      ctx.lineCap = "round";
      const by = ey - 18 * u;
      let innerDy = 0, outerDy = -1.5;
      if (expr === "angry" || expr === "determined") { innerDy = 5.5; outerDy = -4; }
      else if (expr === "heartbreak" || expr === "anxious") { innerDy = -5; outerDy = 4.5; }
      else if (expr === "shock") { innerDy = -8; outerDy = -7; }
      else if (expr === "smug") { innerDy = side > 0 ? -6 : 2; outerDy = side > 0 ? -5 : -1; }
      else if (expr === "confident" || expr === "calm" || expr === "wink") { innerDy = -2.5; outerDy = -3.5; }
      ctx.beginPath();
      ctx.moveTo(ex - side * 10 * u, by + innerDy * u);
      ctx.quadraticCurveTo(ex, by + ((innerDy + outerDy) * 0.45 - 2) * u, ex + side * 10 * u, by + outerDy * u);
      ctx.stroke();
    }

    // Round Mentor Glasses
    if (glasses) {
      ctx.save();
      ctx.strokeStyle = "#f5b73b";
      ctx.lineWidth = 4.2 * u;
      ctx.fillStyle = "rgba(255, 250, 230, 0.12)";
      for (const side of [-1, 1]) {
        const ex = fx + side * exGap;
        ctx.beginPath(); ctx.arc(ex, ey, 14.5 * u, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        // Lens glare
        ctx.strokeStyle = "rgba(255,255,255,0.6)";
        ctx.lineWidth = 2.4 * u;
        ctx.beginPath(); ctx.moveTo(ex - 7 * u, ey - 6 * u); ctx.lineTo(ex - 2 * u, ey - 9 * u); ctx.stroke();
        ctx.strokeStyle = "#f5b73b";
        ctx.lineWidth = 4.2 * u;
      }
      ctx.beginPath();
      ctx.moveTo(fx - (exGap - 14.5 * u), ey);
      ctx.lineTo(fx + (exGap - 14.5 * u), ey);
      ctx.stroke();
      ctx.restore();
    }

    // Audio-Driven Lip-Sync Mouth!
    const mx = cx + facing * 9 * u;
    const my = cy + 21 * u;
    const open = clamp(mouthOpen, 0, 1);

    if (open > 0.14) {
      if (expr === "heartbreak" || expr === "anxious" || expr === "shock") {
        // Emotional distressed open mouth (never looks like smiling when sad/anxious!)
        const rx = (6.8 + open * 5.2) * u;
        const ry = (5.0 + open * 8.2) * u;
        ctx.save();
        ctx.beginPath();
        ctx.ellipse(mx, my + 3 * u, rx, ry, 0, 0, Math.PI * 2);
        ctx.fillStyle = MOUTH_DARK;
        ctx.fill();
        ctx.strokeStyle = INK;
        ctx.lineWidth = 3.8 * u;
        ctx.stroke();
        ctx.restore();
      } else {
        // Expressive animated open-D mouth with crisp white teeth & pink tongue!
        const rx = (8 + open * 7.5) * u;
        const ry = (4.5 + open * 10.5) * u;
        ctx.save();
        ctx.beginPath();
        ctx.ellipse(mx, my, rx, ry, 0, 0, Math.PI);
        ctx.closePath();
        ctx.fillStyle = MOUTH_DARK;
        ctx.fill();
        ctx.clip();
        // Top teeth strip
        ctx.fillStyle = WHITE;
        ctx.fillRect(mx - rx, my - 1, rx * 2, 4.2 * u);
        // Warm tongue
        ctx.fillStyle = TONGUE_COL;
        ctx.beginPath();
        ctx.ellipse(mx, my + ry * 0.85, rx * 0.58, ry * 0.45, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();

        ctx.strokeStyle = INK;
        ctx.lineWidth = 3.8 * u;
        ctx.beginPath();
        ctx.ellipse(mx, my, rx, ry, 0, 0, Math.PI);
        ctx.closePath();
        ctx.stroke();
      }
    } else {
      // Closed / expressive resting mouth
      ctx.strokeStyle = INK;
      ctx.lineWidth = 4.4 * u;
      ctx.lineCap = "round";
      if (expr === "shock") {
        ctx.fillStyle = MOUTH_DARK;
        ctx.beginPath(); ctx.ellipse(mx, my + 2 * u, 8 * u, 10 * u, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      } else if (expr === "heartbreak" || expr === "angry") {
        ctx.beginPath();
        ctx.arc(mx, my + 8 * u, 10 * u, Math.PI * 1.18, Math.PI * 1.82);
        ctx.stroke();
      } else if (expr === "anxious") {
        ctx.beginPath();
        for (let i = 0; i <= 10; i++) {
          const px = mx - 11 * u + i * 2.2 * u;
          const py = my + Math.sin(i * 1.4) * 2.2 * u;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
      } else if (expr === "smug") {
        ctx.beginPath();
        ctx.moveTo(mx - 8 * u, my + 2 * u);
        ctx.quadraticCurveTo(mx + 4 * u, my + 4 * u, mx + 12 * u, my - 4 * u);
        ctx.stroke();
      } else if (expr === "confident" || expr === "calm" || expr === "wink") {
        ctx.beginPath();
        ctx.arc(mx, my - 4 * u, 12 * u, Math.PI * 0.14, Math.PI * 0.86);
        ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.moveTo(mx - 8 * u, my + 1 * u);
        ctx.lineTo(mx + 8 * u, my);
        ctx.stroke();
      }
    }
  }

  // ── Modern Hair Styles for Bean-Head Characters ────────────────────────────
  function drawHairBehind(ctx, style, hx, hy, rx, ry, col, sway) {
    if (style !== "long_wave" && style !== "bob_sleek") return;
    ctx.save();
    ctx.fillStyle = shade(col, 0.78);
    ctx.strokeStyle = INK;
    ctx.lineWidth = 9;
    if (style === "long_wave") {
      ctx.beginPath();
      ctx.moveTo(hx - rx * 1.04, hy - ry * 0.15);
      ctx.bezierCurveTo(hx - rx * 1.32 + sway, hy + ry * 0.85, hx - rx * 1.05 + sway * 1.4, hy + ry * 1.85, hx - rx * 0.48 + sway, hy + ry * 1.95);
      ctx.lineTo(hx + rx * 0.48 + sway, hy + ry * 1.95);
      ctx.bezierCurveTo(hx + rx * 1.05 + sway * 1.4, hy + ry * 1.85, hx + rx * 1.32 + sway, hy + ry * 0.85, hx + rx * 1.04, hy - ry * 0.15);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    } else if (style === "bob_sleek") {
      ctx.beginPath();
      ctx.moveTo(hx - rx * 1.08, hy - ry * 0.25);
      ctx.quadraticCurveTo(hx - rx * 1.24 + sway * 0.6, hy + ry * 0.95, hx - rx * 0.62, hy + ry * 1.25);
      ctx.lineTo(hx + rx * 0.62, hy + ry * 1.25);
      ctx.quadraticCurveTo(hx + rx * 1.24 + sway * 0.6, hy + ry * 0.95, hx + rx * 1.08, hy - ry * 0.25);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    }
    ctx.restore();
  }

  function drawHairFront(ctx, style, hx, hy, rx, ry, col, hiCol, facing) {
    ctx.save();
    ctx.fillStyle = col;
    ctx.strokeStyle = INK;
    ctx.lineWidth = 8.5;
    ctx.lineJoin = "round";
    const dir = facing < 0 ? -1 : 1;

    if (style === "swept" || style === "clean_part") {
      ctx.beginPath();
      ctx.moveTo(hx - rx * 1.02, hy - ry * 0.18);
      ctx.bezierCurveTo(hx - rx * 1.08, hy - ry * 1.18, hx + rx * 0.96, hy - ry * 1.24, hx + rx * 1.02, hy - ry * 0.16);
      ctx.quadraticCurveTo(hx + rx * 0.55, hy - ry * 0.56, hx + rx * 0.12 * dir, hy - ry * 0.42);
      ctx.quadraticCurveTo(hx - rx * 0.48, hy - ry * 0.66, hx - rx * 1.02, hy - ry * 0.18);
      ctx.closePath();
      ctx.fill(); ctx.stroke();

      // Stylish swept cowlick tuft
      ctx.beginPath();
      ctx.moveTo(hx - rx * 0.15, hy - ry * 0.92);
      ctx.quadraticCurveTo(hx + rx * 0.35 * dir, hy - ry * 1.32, hx + rx * 0.62 * dir, hy - ry * 0.92);
      ctx.quadraticCurveTo(hx + rx * 0.28 * dir, hy - ry * 0.98, hx - rx * 0.15, hy - ry * 0.92);
      ctx.fill(); ctx.stroke();
    } else if (style === "quiff") {
      ctx.beginPath();
      ctx.moveTo(hx - rx * 0.98, hy - ry * 0.15);
      ctx.bezierCurveTo(hx - rx * 1.05, hy - ry * 1.38, hx + rx * 0.95, hy - ry * 1.48, hx + rx * 1.04, hy - ry * 0.25);
      ctx.quadraticCurveTo(hx + rx * 0.42, hy - ry * 0.62, hx - rx * 0.98, hy - ry * 0.15);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    } else {
      // Feminine parted bangs (long_wave / bob_sleek)
      ctx.beginPath();
      ctx.moveTo(hx - rx * 1.06, hy - ry * 0.05);
      ctx.bezierCurveTo(hx - rx * 1.12, hy - ry * 1.18, hx + rx * 1.12, hy - ry * 1.18, hx + rx * 1.06, hy - ry * 0.05);
      ctx.quadraticCurveTo(hx + rx * 0.64, hy - ry * 0.42, hx + rx * 0.15, hy - ry * 0.62);
      ctx.quadraticCurveTo(hx - rx * 0.36, hy - ry * 0.32, hx - rx * 1.06, hy - ry * 0.05);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
    }

    // Subtle cartoon hair highlight arc
    ctx.strokeStyle = hiCol;
    ctx.lineWidth = 6;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.arc(hx - rx * 0.1, hy - ry * 0.56, rx * 0.46, Math.PI * 1.15, Math.PI * 1.62);
    ctx.stroke();
    ctx.restore();
  }

  // ── Full Articulated 2D Bean-Head / Stickman Actor Renderer ────────────────
  function drawBeanActor(ctx, actor, t, localT, mouthOpen, isRiseWorld) {
    const role = actor.role || "protag_m";
    if (role === "brain") {
      drawBrainActor(ctx, actor.x, actor.y - 210, actor.scale || 1.0, t, localT, mouthOpen, actor.expr);
      return;
    }

    const cfg = CAST[role] || CAST.protag_m;
    const anim = actor.anim || "phone_stare";
    const expr = actor.expr || "neutral";
    const facing = actor.facing ?? 0; // -1 left, 0 front, +1 right
    const scale = actor.scale ?? 1.0;

    // 12 Principles: entrance pop-in with squash & stretch + breathing
    const enterT = clamp(localT / 0.34, 0, 1);
    const popScale = easeOutBack(enterT);
    const breath = Math.sin(t * 2.7 + cfg.seed) * 5;
    const walkCycle = anim === "walk_away" ? Math.sin(t * 8.5) : 0;
    const walkBob = anim === "walk_away" ? Math.abs(Math.cos(t * 8.5)) * 18 : 0;
    const panicJitter = anim === "typing_panic" ? Math.sin(t * 28) * 3.5 : 0;
    const slumpY = anim === "heartbreak" ? 26 : anim === "typing_panic" ? 12 : 0;
    const bodyLean = anim === "typing_panic" ? 0.07 : anim === "ego_smirk" ? -0.06 : anim === "walk_away" ? 0.05 * (facing || 1) : 0;

    // Grounded foot anchor at (actor.x, actor.y)
    ctx.save();
    ctx.translate(actor.x + panicJitter, actor.y);
    ctx.scale(scale * (0.94 + 0.06 * popScale), scale * popScale);

    // Soft cast shadow on floor
    ctx.fillStyle = "rgba(7, 6, 15, 0.44)";
    ctx.beginPath();
    ctx.ellipse(0, 4, 118, 22, 0, 0, Math.PI * 2);
    ctx.fill();

    // Victory Golden Aura behind actor on warm rise scenes
    if (isRiseWorld || anim === "confident_rise") {
      const aura = ctx.createRadialGradient(0, -250, 30, 0, -250, 270);
      aura.addColorStop(0, "rgba(255, 224, 120, 0.36)");
      aura.addColorStop(0.6, "rgba(245, 183, 59, 0.12)");
      aura.addColorStop(1, "rgba(245, 183, 59, 0)");
      ctx.fillStyle = aura;
      ctx.beginPath(); ctx.arc(0, -250, 270, 0, Math.PI * 2); ctx.fill();
    }

    // ── Articulated Stickman/Bean Legs ──
    const hipY = -170 - walkBob + slumpY * 0.4;
    const lSwing = walkCycle * 36;
    const rSwing = -walkCycle * 36;
    drawLimb(ctx, -34, hipY, -44 + lSwing * 0.5, -86, -42 + lSwing, -10, 17, INK);
    drawLimb(ctx, 34, hipY, 44 + rSwing * 0.5, -86, 42 + rSwing, -10, 17, INK);
    // Crisp shoes
    ctx.fillStyle = cfg.shoes;
    ctx.strokeStyle = INK;
    ctx.lineWidth = 7;
    const footDir = facing < 0 ? -1 : 1;
    ctx.beginPath(); ctx.ellipse(-42 + lSwing + footDir * 10, -6, 26, 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(42 + rSwing + footDir * 10, -6, 26, 12, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

    // Rotate upper body slightly for lively silhouette
    ctx.save();
    ctx.translate(0, hipY);
    ctx.rotate(bodyLean);

    // ── Bean Torso (Shaded Jacket / Hoodie) ──
    const torsoH = 178;
    const torsoCY = -torsoH * 0.54 + breath * 0.5 + slumpY * 0.3;
    const jacketCol = isRiseWorld ? cfg.jacketRise : cfg.jacket;
    const accentCol = isRiseWorld ? cfg.accentRise : cfg.accent;
    const torsoPts = beanPoints(0, torsoCY, 84, 102, { nTop: 2.1, nBot: 2.4, egg: 0.12, asym: facing * 0.04 });
    fillShadedBlob(ctx, torsoPts, 0, torsoCY, 102, jacketCol, shade(jacketCol, 0.64), -2.1);

    // Collar / Hoodie strings / Mentor CZ lapel badge
    ctx.save();
    tracePoly(ctx, torsoPts, true);
    ctx.clip();
    // Inner V-neck / shirt triangle
    ctx.fillStyle = "#f4f1ea";
    ctx.beginPath();
    ctx.moveTo(-24, torsoCY - 96);
    ctx.lineTo(24, torsoCY - 96);
    ctx.lineTo(0, torsoCY - 52);
    ctx.closePath();
    ctx.fill();
    if (cfg.hoodie && !isRiseWorld) {
      ctx.strokeStyle = accentCol;
      ctx.lineWidth = 6;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(-16, torsoCY - 62); ctx.lineTo(-18, torsoCY - 12);
      ctx.moveTo(16, torsoCY - 62); ctx.lineTo(18, torsoCY - 18);
      ctx.stroke();
    }
    if (cfg.czPin) {
      ctx.fillStyle = "#f5b73b";
      ctx.beginPath(); ctx.arc(34, torsoCY - 38, 16, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = INK;
      ctx.font = "900 14px Inter, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("CZ", 34, torsoCY - 33);
    }
    ctx.restore();
    drawVariableInk(ctx, torsoPts, 10, -2.1, INK);

    // ── Head Coordinates & Hair Behind ──
    const headY = torsoCY - 184 + breath * 0.8 + slumpY * 0.25;
    const headTilt = Math.sin(t * 2.2 + cfg.seed) * 0.035 + (anim === "heartbreak" ? 0.09 : anim === "ego_smirk" ? -0.07 : 0);
    const hairSway = Math.sin(t * 2.8 + cfg.seed - 0.5) * 10;

    // ── Back Arm (drawn behind head/torso if needed) ──
    const shY = torsoCY - 64;

    ctx.save();
    ctx.translate(0, headY);
    ctx.rotate(headTilt);

    // Back hair layer
    drawHairBehind(ctx, cfg.hairStyle, 0, 0, 112, 105, cfg.hair, hairSway);

    // Superellipse Bean Head!
    const headPts = beanPoints(0, 0, 112, 105, { nTop: 1.78, nBot: 2.32, egg: -0.11, asym: facing * 0.06 });
    const phoneLit = anim === "phone_stare" || anim === "typing_panic";
    fillShadedBlob(ctx, headPts, 0, 0, 115, cfg.skin, cfg.skinShadow, phoneLit ? 0.6 : -2.1);

    // Subtle cyan phone light reflection on face during midnight phone scenes!
    if (phoneLit) {
      ctx.save();
      tracePoly(ctx, headPts, true);
      ctx.clip();
      const pGlow = ctx.createRadialGradient(facing * 45 + 35, 30, 10, facing * 45 + 35, 30, 145);
      pGlow.addColorStop(0, "rgba(105, 220, 255, 0.34)");
      pGlow.addColorStop(1, "rgba(105, 220, 255, 0)");
      ctx.fillStyle = pGlow;
      ctx.fillRect(-130, -130, 260, 260);
      ctx.restore();
    }

    // Subtle stubble for ex_m
    if (cfg.stubble) {
      ctx.save();
      tracePoly(ctx, headPts, true);
      ctx.clip();
      ctx.fillStyle = "rgba(45, 32, 26, 0.14)";
      ctx.beginPath(); ctx.ellipse(facing * 8, 52, 74, 48, 0, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }

    // Variable-width plum ink contour around head
    drawVariableInk(ctx, headPts, 10.5, -2.1, INK);

    // Expressive Face with real audio-driven lip-sync!
    const lookX = actor.look ?? (phoneLit ? (facing || 0.7) : facing * 0.6);
    drawExpressiveFace(
      ctx, 0, 2, 220, expr, facing, lookX,
      isBlinking(t, cfg.seed), mouthOpen,
      cfg.lashes, cfg.glasses, phoneLit, cfg.skin
    );

    // Front hair bangs
    drawHairFront(ctx, cfg.hairStyle, 0, 0, 112, 105, cfg.hair, cfg.hairHi, facing);

    ctx.restore(); // end head

    // ── Articulated Foreground Arms & Props by Acting Animation ──
    const handDot = (hx, hy) => {
      ctx.fillStyle = INK;
      ctx.beginPath(); ctx.arc(hx, hy, 14.5, 0, Math.PI * 2); ctx.fill();
    };

    if (anim === "phone_stare") {
      const fDir = facing < 0 ? -1 : 1;
      const phoneX = fDir * 116;
      const phoneY = shY + 2 + Math.sin(t * 3.5) * 6;
      drawLimb(ctx, -64, shY, -82, shY + 58, phoneX - fDir * 16, phoneY + 22, 16, INK);
      drawLimb(ctx, 64, shY, 84, shY + 46, phoneX - fDir * 6, phoneY + 12, 16, INK);
      drawSmartphone(ctx, phoneX, phoneY, fDir * -0.18, "#4cc9ff", false, expr === "shock");
      handDot(phoneX - fDir * 16, phoneY + 22);
      handDot(phoneX - fDir * 6, phoneY + 12);

    } else if (anim === "typing_panic") {
      const fDir = facing < 0 ? -1 : 1;
      const tap = Math.sin(t * 32) * 8;
      const phoneX = fDir * 102;
      const phoneY = shY + 18;
      drawLimb(ctx, -64, shY, -90, shY + 46, phoneX - 18, phoneY + 14 + tap, 16, INK);
      drawLimb(ctx, 64, shY, 92, shY + 46, phoneX + 14, phoneY + 14 - tap, 16, INK);
      drawSmartphone(ctx, phoneX, phoneY, fDir * -0.1, "#ff4d6d", false, true);
      handDot(phoneX - 18, phoneY + 14 + tap);
      handDot(phoneX + 14, phoneY + 14 - tap);

    } else if (anim === "heartbreak") {
      // One hand raised near temple (keeps BOTH eyes 100% clear!), one clutching chest
      drawLimb(ctx, -64, shY, -124, shY - 26, -84, headY - 46, 16, INK);
      drawLimb(ctx, 64, shY, 96, shY + 42, 14, shY + 34, 16, INK);
      handDot(-84, headY - 46);
      handDot(14, shY + 34);

    } else if (anim === "ego_smirk") {
      const fDir = facing < 0 ? -1 : 1;
      // Casual phone hand + hand on hip
      drawLimb(ctx, -fDir * 64, shY, -fDir * 112, shY + 38, -fDir * 64, shY + 86, 16, INK);
      const px = fDir * 124;
      const py = shY - 8 + Math.sin(t * 2.6) * 5;
      drawLimb(ctx, fDir * 64, shY, fDir * 98, shY + 34, px, py + 16, 16, INK);
      drawSmartphone(ctx, px, py, fDir * 0.22, "#f5b73b", false, false);
      handDot(px, py + 16);
      handDot(-fDir * 64, shY + 86);

    } else if (anim === "use_product") {
      // Protagonist opens and actively USES the glowing CÓDIGO ZERO PDF right in their hands!
      const pdfX = 96;
      const pdfY = shY - 12;
      drawLimb(ctx, -64, shY, -98, shY + 42, pdfX - 54, pdfY + 26, 16, INK);
      drawLimb(ctx, 64, shY, 102, shY + 34, pdfX + 44, pdfY + 24, 16, INK);
      if (localT > 0.16 && localT < 1.15) {
        drawImpactBurst(ctx, pdfX, pdfY, 72 * (1 - clamp((localT - 0.18) / 0.95, 0, 0.45)), "#f5b73b");
      }
      drawCodigoZeroPDF(ctx, pdfX, pdfY, 1.05, t, localT);
      handDot(pdfX - 54, pdfY + 26);
      handDot(pdfX + 44, pdfY + 24);

    } else if (anim === "hold_product_cta") {
      // Confidently holds up the CÓDIGO ZERO PDF toward the viewer while inviting CTA!
      const pdfX = 114;
      const pdfY = shY - 46;
      drawLimb(ctx, -64, shY, -104, shY + 42, -84, shY + 94, 16, INK);
      drawLimb(ctx, 64, shY, 114, shY + 18, pdfX - 24, pdfY + 44, 16, INK);
      drawCodigoZeroPDF(ctx, pdfX, pdfY, 1.12, t, localT);
      handDot(-84, shY + 94);
      handDot(pdfX - 24, pdfY + 44);

    } else if (anim === "phone_flip") {
      // Dramatic decisive motion flipping phone face-down with comic impact burst!
      const slamP = easeOutBack(clamp(localT / 0.45, 0, 1));
      const phoneX = 112;
      const phoneY = lerp(shY - 68, shY + 62, slamP);
      drawLimb(ctx, -64, shY, -108, shY + 36, -98, shY + 88, 16, INK);
      drawLimb(ctx, 64, shY, 108, shY - 8, phoneX - 10, phoneY - 6, 16, INK);
      if (localT > 0.22 && localT < 1.15) {
        drawImpactBurst(ctx, phoneX + 8, phoneY + 14, 62 * (1 - clamp((localT - 0.25) / 0.9, 0, 0.5)), "#f5b73b");
      }
      drawSmartphone(ctx, phoneX + 8, phoneY + 10, Math.PI * 0.48, "#222", true, false);
      handDot(phoneX - 10, phoneY - 6);
      handDot(-98, shY + 88);

    } else if (anim === "neuro_explain") {
      const gest = Math.sin(t * 5.8) * 20;
      drawLimb(ctx, -64, shY, -124, shY + 26, -112, shY + 78, 16, INK);
      drawLimb(ctx, 64, shY, 128, shY - 12 + gest * 0.4, 152, shY - 82 + gest, 16, INK);
      handDot(-112, shY + 78);
      handDot(152, shY - 82 + gest);

    } else if (anim === "walk_away") {
      const aSw = walkCycle * 42;
      drawLimb(ctx, -64, shY, -82 - aSw * 0.4, shY + 52, -74 - aSw, shY + 104, 16, INK);
      drawLimb(ctx, 64, shY, 82 + aSw * 0.4, shY + 52, 74 + aSw, shY + 104, 16, INK);
      handDot(-74 - aSw, shY + 104);
      handDot(74 + aSw, shY + 104);

    } else if (anim === "confident_rise") {
      // Calm confident arms crossed / power stance
      drawLimb(ctx, -64, shY, -98, shY + 42, 34, shY + 38, 16, INK);
      drawLimb(ctx, 64, shY, 98, shY + 46, -34, shY + 46, 16, INK);
      handDot(34, shY + 38);
      handDot(-34, shY + 46);

    } else {
      // cta_point — warm friendly gesture toward viewer / CTA
      const bobH = Math.sin(t * 6.0) * 10;
      drawLimb(ctx, -64, shY, -104, shY + 44, -84, shY + 94, 16, INK);
      drawLimb(ctx, 64, shY, 122, shY + 8, 156, shY - 46 + bobH, 16, INK);
      handDot(-84, shY + 94);
      handDot(156, shY - 46 + bobH);
    }

    ctx.restore(); // end upper body lean

    // Comic Reaction Emblem above actor's head
    if (actor.fx && actor.fx !== "none") {
      drawReactionEmblem(ctx, actor.fx, (facing < 0 ? -1 : 1) * 116, -500 + slumpY * 0.5, t, localT);
    }

    ctx.restore(); // end actor root
  }

  // ── Master Frame Renderer (Called Synchronously on Every HyperFrames Seek!) ─
  function createStageRenderer(canvas, scenesMeta, voiceEnv, totalDur, posterAt) {
    const ctx = canvas.getContext("2d");

    function sampleVoiceEnv(t) {
      if (!voiceEnv || !voiceEnv.length) {
        return 0.35 + 0.35 * Math.abs(Math.sin(t * 14));
      }
      const idx = clamp(Math.floor(t * 30), 0, voiceEnv.length - 1);
      return voiceEnv[idx] || 0;
    }

    return function renderFrame(t) {
      ctx.clearRect(0, 0, W, H);

      // Find active scene
      let scIdx = 0;
      for (let i = 0; i < scenesMeta.length; i++) {
        if (t >= scenesMeta[i].start - 0.001) scIdx = i;
      }
      const sc = scenesMeta[scIdx] || scenesMeta[0];
      const localT = Math.max(0, t - sc.start);
      const span = Math.max(0.8, sc.end - sc.start);
      const p = clamp(localT / span, 0, 1);

      // Virtual Cinema Camera Transform (smooth Ken Burns + V9 Micro-Punch Cuts + Loop Match-Cut!)
      const cam = sc.cam || "hook_mcu";
      let zoom = 1.0;
      let camX = 0;
      let camY = 0;
      let camRot = 0;

      if (cam === "hook_mcu") {
        zoom = lerp(1.06, 1.15, easeInOutSine(p));
        camY = lerp(10, -18, p);
        // Micro impact shake nos primeiros 0.18s do hook/loop para travar o scroll
        if (scIdx === 0 && localT < 0.18) {
          const d0 = 1 - localT / 0.18;
          camX += Math.sin(localT * 95) * 9 * d0;
          zoom += 0.04 * d0;
        }
      } else if (cam === "two_shot_debate") {
        zoom = lerp(1.0, 1.07, easeInOutSine(p));
        camX = Math.sin(p * Math.PI) * 16;
      } else if (cam === "standoff_dutch") {
        zoom = lerp(1.03, 1.14, easeInOutSine(p));
        camRot = rad(lerp(-1.9, 1.5, easeInOutSine(p)));
      } else if (cam === "twist_push") {
        zoom = lerp(1.24, 1.07, easeOutCubic(clamp(localT / 0.42, 0, 1))) + p * 0.05;
        if (localT < 0.28) {
          const decay = 1 - localT / 0.28;
          camX = Math.sin(localT * 85) * 16 * decay;
          camY = Math.cos(localT * 72) * 12 * decay;
        }
      } else if (cam === "payoff_pull") {
        zoom = lerp(1.16, 1.03, easeOutCubic(p));
        camY = lerp(-24, 6, p);
      } else {
        zoom = lerp(1.02, 1.10, p);
      }

      // V9 Micro-Punch Cut automático em cenas > 2.8s (mantém cadência de 14–16 batidas visuais em 38s!)
      if (span > 2.8 && localT >= span * 0.52) {
        const beatT = clamp((localT - span * 0.52) / 0.22, 0, 1);
        zoom += 0.055 * easeOutCubic(beatT);
        camX += (scIdx % 2 === 0 ? -12 : 12) * easeOutCubic(beatT);
      }

      // V9 Seamless Loop Match-Cut: últimos 0.36s convergem suavemente ao enquadramento do frame 0.00s
      const loopTail = totalDur - t;
      let loopBlend = 0;
      if (posterAt >= totalDur - 0.05 && loopTail < 0.36 && loopTail >= 0) {
        loopBlend = easeInOutSine(1 - loopTail / 0.36);
        zoom = lerp(zoom, 1.06, loopBlend);
        camX = lerp(camX, 0, loopBlend);
        camY = lerp(camY, 10, loopBlend);
        camRot = lerp(camRot, 0, loopBlend);
      }

      // Apply camera around hero stage pivot (W/2, 840)
      ctx.save();
      ctx.translate(W * 0.5 + camX, 840 + camY);
      ctx.rotate(camRot);
      ctx.scale(zoom, zoom);
      ctx.translate(-W * 0.5, -840);

      // 1. Paint Rich Illustrated 2D World
      const world = sc.world || "bedroom_night";
      const isRise = world === "golden_rise" || sc.grade === "warm_gold";
      drawWorld(ctx, world, t, localT, camX, camY, sc.grade, sc.clock_hint);

      // 2. Render Animated 2D Bean-Head Actors with Real Audio Lip-Sync
      const envVal = sampleVoiceEnv(t);
      const actors = Array.isArray(sc.actors) && sc.actors.length
        ? sc.actors
        : [{ role: "protag_m", x: 540, y: 1185, scale: 1.08, anim: "phone_stare", expr: "anxious", facing: 1, talking: true }];

      const activeSpeaker = sc.speaker_idx ?? 0;
      actors.forEach((act, idx) => {
        const isTalking = act.talking !== false && (idx === activeSpeaker || actors.length === 1);
        const mouthOpen = isTalking ? clamp((envVal - 0.07) * 1.45, 0, 1) : 0;
        drawBeanActor(ctx, act, t, localT, mouthOpen, isRise);
      });

      // 3. Comic Speech Bubble attached cleanly beside actor
      if (sc.bubble && sc.bubble.text) {
        const bPop = easeOutBack(clamp((localT - (sc.bubble.delay || 0.16)) / 0.22, 0, 1));
        drawSpeechBubble(
          ctx,
          sc.bubble.text,
          sc.bubble.x ?? 540,
          sc.bubble.y ?? 575,
          sc.bubble.tail ?? "down",
          sc.bubble.style ?? "light",
          bPop
        );
      }

      ctx.restore(); // end camera

      // Micro-brilho sutil nos cortes de cena (0.09s) para energia cinética de 1M views
      if (scIdx > 0 && localT < 0.09) {
        const flashA = (1 - localT / 0.09) * 0.14;
        ctx.fillStyle = `rgba(255, 244, 214, ${flashA.toFixed(3)})`;
        ctx.fillRect(0, 0, W, H);
      }
      if (loopBlend > 0.05) {
        ctx.fillStyle = `rgba(245, 183, 59, ${(loopBlend * 0.10).toFixed(3)})`;
        ctx.fillRect(0, 0, W, H);
      }
    };
  }

  global.CZBeanStage = { createStageRenderer, drawBeanActor, drawWorld, drawImpactBurst, drawReactionEmblem, drawSmartphone };
})(window);

