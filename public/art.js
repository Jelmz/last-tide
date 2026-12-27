// Everything drawn on the canvas. Shapes are code, there are no image files.
const Art = (() => {
  const TW = 32, TH = 16; // half a tile, in pixels, at zoom 1
  const TEAM = ['#ffc83d', '#ff5c6c'], TAU = Math.PI * 2;
  const iso = (x, y) => [(x - y) * TW, (x + y) * TH];
  const uniso = (sx, sy) => [(sx / TW + sy / TH) / 2, (sy / TH - sx / TW) / 2];
  const INK = '#1a2329';

  const poly = (c, pts, fill, stroke) => { c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.stroke(); } };
  const oval = (c, x, y, rx, ry, fill, stroke) => { c.beginPath(); c.ellipse(x, y, Math.max(0, rx), Math.max(0, ry), 0, 0, TAU); if (fill) { c.fillStyle = fill; c.fill(); } if (stroke) { c.strokeStyle = stroke; c.stroke(); } };
  const line = (c, pts, col, w) => { const was = c.lineWidth; c.beginPath(); pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.strokeStyle = col; c.lineWidth = w; c.stroke(); c.lineWidth = was; };
  const seeded = s => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296;

  function spiral(c, x, y, r, rot, fill, col) {
    oval(c, x, y, r, r, fill, INK);
    c.beginPath();
    for (let a = 0; a < 15; a += 0.3) { const q = r * (1 - a / 16); c[a ? 'lineTo' : 'moveTo'](x + Math.cos(a + rot) * q, y + Math.sin(a + rot) * q); }
    c.strokeStyle = col; c.lineWidth = 2; c.stroke();
  }

  // ---- Ground: painted in square chunks as the camera reaches them, the island is far too big for one image ----
  const CH = 512, SC = Math.min(1.25, devicePixelRatio || 1), chunks = new Map();
  const PLAZAS = [[0, 0, 6.5, 1], [Sim.SPAWN, -Sim.SPAWN, 5, 0], [-Sim.SPAWN, Sim.SPAWN, 5, 0], [48, 48, 5, 0], [-48, -48, 5, 0], [74, -4, 4, 0], [-74, 4, 4, 0]];
  const hash = (x, y, k) => { let h = Math.imul(x + 911, 374761393) ^ Math.imul(y + 577, 668265263) ^ Math.imul(k + 1, 1274126177); h = Math.imul(h ^ (h >>> 13), 1103515245); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  const SAND = [['#ea9f77', '#eca47c'], ['#f3b184', '#f1ab7d'], ['#dc8b6b', '#e09170']], FLAT = [['#c98d86', '#cc928a'], ['#d29a8f', '#d59e92'], ['#b97c7c', '#bd8180']], DUNE = [['#efbf86', '#f1c38b'], ['#f6cd97', '#f4c890'], ['#e3ad78', '#e6b17c']];
  // Three kinds of country, so you can tell where you are: open sand, mauve tide flats and pale grassy dunes.
  const country = (x, y) => { const n = Math.sin(x * .061 + 1.3) + Math.sin(y * .053 - x * .02) + Math.sin((x + y) * .035 + 2); return n > .9 ? 2 : n < -.9 ? 1 : 0; };
  function chunk(cx, cy) {
    const cv = document.createElement('canvas'); cv.width = cv.height = CH * SC;
    const c = cv.getContext('2d'), X = cx * CH, Y = cy * CH, R = Sim.ARENA;
    c.setTransform(SC, 0, 0, SC, -X * SC, -Y * SC);
    const ring = (r, col) => oval(c, 0, 0, r * Math.SQRT2 * TW, r * Math.SQRT2 * TH, col);
    ring(R + .8, '#b9654f'); ring(R + .3, '#e59a74');
    c.beginPath(); c.ellipse(0, 0, R * Math.SQRT2 * TW, R * Math.SQRT2 * TH, 0, 0, TAU); c.clip();
    const tiles = [];
    for (let v = Math.floor(Y / TH) - 5; v <= (Y + CH) / TH + 4; v++) for (let u = Math.floor(X / TW) - 3; u <= (X + CH) / TW + 3; u++) if (!((u + v) & 1)) tiles.push([(u + v) / 2, (v - u) / 2]);
    for (const [x, y] of tiles) {
      const n = hash(x, y, 0), [sx, sy] = iso(x, y), k = country(x, y), wave = Math.sin(x * .55 + y * .2) + Math.sin(y * .5 - x * .15);
      const paved = n > .12 && PLAZAS.some(p => Math.hypot(x + .5 - p[0], y + .5 - p[1]) < p[2] + wave * .5);
      const cols = paved ? ['#8fa3a0', '#9db0aa', '#86999b'] : (k === 1 ? FLAT : k === 2 ? DUNE : SAND)[wave > .7 ? 1 : wave < -.8 ? 2 : 0];
      poly(c, [[sx, sy - .5], [sx + TW + .5, sy + TH], [sx, sy + TH * 2 + .5], [sx - TW - .5, sy + TH]], cols[Math.floor(n * 97) % cols.length]);
      if (paved) { c.lineWidth = 1.5; poly(c, [[sx, sy + 1], [sx + TW - 2, sy + TH], [sx, sy + TH * 2 - 1], [sx - TW + 2, sy + TH]], null, '#6c7f82'); }
      else if (n > .85) { c.beginPath(); c.moveTo(sx - 16, sy + 16); c.quadraticCurveTo(sx - 6, sy + 10, sx + 2, sy + 16); c.quadraticCurveTo(sx + 9, sy + 21, sx + 17, sy + 15); c.strokeStyle = k === 1 ? '#a56a70' : k === 2 ? '#cf9a68' : '#c97a5c'; c.lineWidth = 1.5; c.stroke(); }
    }
    for (const [px, py, pr, main] of PLAZAS) {
      const [x, y] = iso(px, py); if (x < X - 200 || x > X + CH + 200 || y < Y - 120 || y > Y + CH + 120) continue;
      c.save(); c.translate(x, y); c.scale(1, .5); const q = main ? 1 : .7; c.scale(q, q);
      c.lineWidth = 5; oval(c, 0, 0, 118, 118, null, '#5d7073'); c.lineWidth = 2; oval(c, 0, 0, 104, 104, null, '#5d7073');
      for (let i = 0; i < 8; i++) { c.rotate(TAU / 8); const l = i % 2 ? 100 : 60; if (!main && i % 2) continue; poly(c, [[0, -l], [11, -14], [0, 0]], '#f1ead2'); poly(c, [[0, -l], [-11, -14], [0, 0]], '#3f5b66'); }
      c.restore();
    }
    for (const [x0, y0] of tiles) {
      const n = hash(x0, y0, 1), k = country(x0, y0); if (n > (k === 0 ? .12 : .2) || PLAZAS.some(p => Math.hypot(x0 - p[0], y0 - p[1]) < p[2] + 1)) continue;
      const [x, y] = iso(x0 + hash(x0, y0, 2), y0 + hash(x0, y0, 3)), q = hash(x0, y0, 4);
      if (k === 1 && q < .4) { const w = 18 + q * 60; oval(c, x, y, w + 3, w * .45 + 2, '#a56a70'); oval(c, x, y, w, w * .45, '#4a9aa5'); oval(c, x - w * .2, y - w * .1, w * .4, w * .12, '#8fd0d2'); }
      else if (k === 2 && q < .75 || q < .2) for (let j = -2; j < 3; j++) line(c, [[x + j * 2, y], [x + j * 5, y - 9 - hash(x0, y0, 6 + j) * 9]], k === 2 ? '#8a9a4e' : '#5c7a4a', 2);
      else if (q < .5) { oval(c, x, y, 5, 3, '#fbe6d2'); line(c, [[x - 3, y], [x + 3, y - 1]], '#c97a5c', 1); }
      else if (q < .8) { oval(c, x, y + 2, 9, 4, '#a85c49'); oval(c, x, y, 8, 5, '#7d8c90'); }
      else for (let j = 0; j < 5; j++) { const a = j / 5 * TAU; line(c, [[x, y], [x + Math.cos(a) * 7, y + Math.sin(a) * 4]], '#c43f57', 4); }
    }
    return cv;
  }
  function ground(c, x0, y0, x1, y1) {
    const R = Sim.ARENA; oval(c, 0, 0, R * Math.SQRT2 * TW, R * Math.SQRT2 * TH, '#ea9f77');
    let budget = 5;
    const get = (a, b) => { const k = a + ',' + b; let v = chunks.get(k); if (v) { chunks.delete(k); chunks.set(k, v); return v; } if (budget-- <= 0) return null; v = chunk(a, b); chunks.set(k, v); if (chunks.size > 70) chunks.delete(chunks.keys().next().value); return v; };
    const X0 = Math.floor(x0 / CH), X1 = Math.floor(x1 / CH), Y0 = Math.floor(y0 / CH), Y1 = Math.floor(y1 / CH);
    for (let a = X0; a <= X1; a++) for (let b = Y0; b <= Y1; b++) { const v = get(a, b); if (v) c.drawImage(v, a * CH, b * CH, CH + .5, CH + .5); }
    // Paint one chunk just out of view each frame, ready for the next teleport.
    budget = Math.min(budget, 1);
    for (let a = X0 - 1; a <= X1 + 1 && budget > 0; a++) for (let b = Y0 - 1; b <= Y1 + 1 && budget > 0; b++) if (!chunks.has(a + ',' + b)) get(a, b);
  }

  function rock(c, x, y, r, seed, kind) {
    const rnd = seeded(seed * 991 + 7), w = r * TW * 1.3;
    oval(c, x + 8, y + 5, w * 1.12, w * .56, '#5b2f3a55');
    if (kind === 2) { // coral tree
      const col = seed % 4 < 2 ? ['#a93452', '#d9506b'] : ['#b3622b', '#e58a44'];
      const grow = (bx, by, a, l, d) => { const ex = bx + Math.cos(a) * l, ey = by + Math.sin(a) * l; line(c, [[bx, by], [ex, ey]], col[0], d * 4 + 3); line(c, [[bx - 1, by], [ex - 1, ey]], col[1], d * 4 - 1); if (d > 1) { grow(ex, ey, a - .35 - rnd() * .3, l * .74, d - 1); grow(ex, ey, a + .35 + rnd() * .3, l * .74, d - 1); } else oval(c, ex, ey, 5, 5, '#f7d9c0'); };
      c.lineCap = 'round'; oval(c, x, y, w * .7, w * .35, '#8d7389'); grow(x, y, -Math.PI / 2, 34, 4); c.lineCap = 'butt';
      return;
    }
    const h = kind === 1 ? 20 + r * 12 : 46 + r * 34, n = 7, top = [], bot = [], k0 = kind === 1 ? .78 : .7;
    for (let i = 0; i <= n; i++) { const a = Math.PI * i / n; bot.push([x + Math.cos(a) * w, y + Math.sin(a) * w * .5]); top.push([x + Math.cos(a) * w * k0, y - h + Math.sin(a) * w * .33 + rnd() * 9]); }
    const cols = kind === 1 ? ['#56696f', '#617680', '#6d838b', '#7b9197', '#8a9fa3', '#99adaf', '#a7b9b9'] : ['#6b5a72', '#7b6680', '#8d7389', '#a08092', '#b98f97', '#cda09c', '#d8aca1'];
    for (let i = 0; i < n; i++) poly(c, [bot[i], bot[i + 1], top[i + 1], top[i]], cols[i], cols[i]);
    if (!kind) for (const k of [.3, .58]) line(c, bot.map((b, i) => [b[0] + (top[i][0] - b[0]) * k, b[1] + (top[i][1] - b[1]) * k]), '#5b4a6455', 3);
    poly(c, [...top, [x - w * .4, y - h - w * .24], [x + w * .3, y - h - w * .3]], kind === 1 ? '#c3d0cb' : '#efc7ae');
    if (rnd() > .3) oval(c, x - w * .1, y - h - 1, w * .4, w * .15, '#7f9a5e');
    c.lineWidth = 1.5;
    for (let i = 0; i < 6; i++) { const b = bot[1 + Math.floor(rnd() * (n - 1))]; oval(c, b[0], b[1] - 4 - rnd() * 8, 4, 3, '#f1e3d3', '#6b5a72'); }
  }
  function puddle(c, x, y, team, age, t) {
    const k = Math.min(1, age / .15) * Math.min(1, (1.8 - age) * 4), w = Sim.PUDDLE_R * Math.SQRT2 * TW * k, h = w / 2;
    c.lineWidth = 3; oval(c, x, y, w, h, '#39c6e8bb', TEAM[team]); oval(c, x - w * .15, y - h * .2, w * .6, h * .5, '#a8f1ff99');
    for (let i = 0; i < 4; i++) { const a = t * 9 + i * 1.7, p = [x + Math.cos(a) * w * .7, y + Math.sin(a) * h * .7]; line(c, [p, [p[0] + Math.sin(t * 31 + i) * 9, p[1] - 9], [p[0] + Math.sin(t * 23 + i) * 7, p[1] - 20]], '#fff', 2); }
  }
  function rib(c, x, y, life, i) {
    const k = Math.min(1, (5 - life) * 6, life * 3), h = 56 * k;
    oval(c, x, y, 13, 6, '#5b2f3a55');
    c.lineCap = 'round';
    const bend = i % 2 ? 9 : -9;
    for (const [col, w] of [[INK, 13], ['#f0e6cd', 9]]) { c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x - bend, y - h * .6, x + bend, y - h); c.strokeStyle = col; c.lineWidth = w; c.stroke(); }
    c.lineCap = 'butt';
  }
  function lamp(c, x, y, team, t, id) {
    const g = .7 + Math.sin(t * 7 + id) * .3;
    oval(c, x, y, 17, 8, TEAM[team] + '66');
    c.lineWidth = 1.5;
    poly(c, [[x - 9, y + 2], [x + 9, y + 2], [x + 6, y - 6], [x - 6, y - 6]], '#4b3a34', INK);
    oval(c, x, y - 19, 26, 26, `rgba(160,235,255,${.16 * g})`);
    poly(c, [[x - 7, y - 6], [x + 7, y - 6], [x + 10, y - 20], [x + 5, y - 30], [x - 5, y - 30], [x - 10, y - 20]], '#aef0ff', INK);
    line(c, [[x - 4, y - 9], [x + 2, y - 16], [x - 2, y - 19], [x + 3, y - 27]], '#5b4b9a', 2.5);
    poly(c, [[x - 7, y - 30], [x + 7, y - 30], [x, y - 39]], TEAM[team], INK);
  }

  // Characters: feet at 0,0, about 60 px tall. o = {t, move, face (screen angle), spin, team}
  function legs(c, o, col, gap = 7) {
    const s = o.move ? Math.sin(o.t * 13) * 6 : 0;
    line(c, [[-gap, -20], [-gap + s * .5, -Math.max(0, s) * .6]], INK, 10); line(c, [[gap, -20], [gap - s * .5, -Math.max(0, -s) * .6]], INK, 10);
    line(c, [[-gap, -20], [-gap + s * .5, -1 - Math.max(0, s) * .6]], col, 6); line(c, [[gap, -20], [gap - s * .5, -1 - Math.max(0, -s) * .6]], col, 6);
  }
  const head = (c, x, y, r, skin, f, back) => { c.lineWidth = 2; oval(c, x, y, r, r, skin, INK); if (!back) { c.lineWidth = 0.5; oval(c, x + f * 2 - 0.5, y, 1.5, 2, INK); oval(c, x + f * 6.5, y, 1.5, 2, INK); } c.lineWidth = 2; };
  function sail(c, x, y, a, len, sq, team) {
    const p = (l, w) => [x + Math.cos(a) * l - Math.sin(a) * w, y + (Math.sin(a) * l + Math.cos(a) * w) * sq];
    line(c, [p(-6, 0), p(len, 0)], '#4b2f22', 5);
    c.lineWidth = 1.5; poly(c, [p(len * .3, 0), p(len, 0), p(len * .97, 15), p(len * .33, 13)], '#fbeed8', INK);
    poly(c, [p(len * .78, 0), p(len, 0), p(len * .97, 15), p(len * .77, 14.4)], team);
    for (const k of [.5, .7]) line(c, [p(len * k, 0), p(len * k, 14)], '#9a7b62', 1.5);
  }

  const CHAR = {
    mill(c, o) {
      const f = o.f, T = TEAM[o.team];
      const spin = o.spin ? o.t * 17 : 0;
      if (o.spin) { for (let i = 0; i < 4; i++) if (Math.sin(spin + i * TAU / 4) < 0) sail(c, 0, -27, spin + i * TAU / 4, 62, .5, T); }
      else if (o.back) sail(c, f * 14, -34, o.swing ? o.face - 1.2 + o.swing * 2.4 : -Math.PI / 2 + f * .5, 46, 1, T);
      legs(c, o, '#4f5f74', 9);
      c.lineWidth = 2;
      poly(c, [[-17, -44], [17, -44], [14, -17], [-14, -17]], '#c8622d', INK);
      poly(c, [[-9, -42], [9, -42], [12, -13], [-12, -13]], '#7a4a30', INK);
      line(c, [[-15, -24], [15, -24]], T, 4);
      oval(c, -19, -40, 8, 8, '#d9985f', INK); oval(c, 19, -40, 8, 8, '#d9985f', INK);
      line(c, [[f * 19, -38], [f * 17, -28]], '#d9985f', 7);
      head(c, f * 2, -53, 9, '#d9985f', f, o.back);
      if (!o.back) poly(c, [[f * 2 - 8, -51], [f * 2 + 8, -51], [f * 5, -36]], '#8f2f1d', INK);
      poly(c, [[-9, -57], [12, -57], [8, -66], [-6, -66]], '#e9d6b4', INK);
      if (o.spin) { for (let i = 0; i < 4; i++) if (Math.sin(spin + i * TAU / 4) >= 0) sail(c, 0, -27, spin + i * TAU / 4, 62, .5, T); }
      else if (!o.back) sail(c, f * 17, -30, o.swing ? o.face - 1.2 + o.swing * 2.4 : -Math.PI / 2 + f * .5, 46, 1, T);
    },
    lamp(c, o) {
      const f = o.f, T = TEAM[o.team], g = .5 + Math.sin(o.t * 6) * .2;
      legs(c, o, '#2f3850', 5); c.lineWidth = 2;
      poly(c, [[-9, -46], [9, -46], [15, -10], [4, -14], [-4, -8], [-15, -11]], '#5b4b9a', INK);
      poly(c, [[-9, -46], [9, -46], [11, -38], [-11, -38]], T, INK);
      line(c, [[-12, -23], [12, -23]], '#2f2856', 4);
      for (const x of [-7, 0, 7]) { poly(c, [[x - 3, -22], [x + 3, -22], [x + 3, -15], [x - 3, -15]], '#aef0ff', INK); }
      line(c, [[f * 9, -40], [f * 20, -34]], '#5b4b9a', 6); line(c, [[f * 20, -8], [f * 20, -62]], '#4b3a34', 4);
      head(c, f, -52, 8, '#7d5138', f, o.back);
      poly(c, [[-13, -56], [13, -56], [7, -61], [6, -76], [-6, -76], [-7, -61]], '#2f2856', INK);
      poly(c, [[-5, -63], [5, -63], [5, -73], [-5, -73]], '#ffe98a');
      oval(c, f * 20, -68, 15, 15, `rgba(174,240,255,${g * .6})`); oval(c, f * 20, -68, 6, 7, '#d8f9ff', INK);
    },
    kite(c, o) {
      const f = o.f, T = TEAM[o.team], sw = Math.sin(o.t * 3), kx = -f * 26 + sw * 7, ky = -104 + Math.cos(o.t * 2.3) * 6;
      line(c, [[f * 12, -34], [kx, ky + 12]], '#fff9', 1.5);
      legs(c, o, '#e7d2ae', 5); c.lineWidth = 2;
      const w = (o.move ? 12 : 5) + sw * 3;
      poly(c, [[-9, -46], [9, -46], [13 - f * w * .4, -9], [-f * w, -5], [-13 - f * w * .4, -10]], '#16808a', INK);
      poly(c, [[-6, -44], [6, -44], [6, -16], [-6, -16]], '#e9f4ea', INK);
      line(c, [[-7, -26], [7, -26]], T, 4);
      line(c, [[f * 8, -41], [f * 13, -34]], '#16808a', 6);
      head(c, f, -53, 8.5, '#c78d63', f, o.back);
      poly(c, [[-10, -53], [-8, -63], [4, -66], [11, -57], [4, -59], [-f * 20, -50 + sw * 4]], '#e8ecf0', INK);
      const r = Math.sin(o.t * 1.7) * .25;
      c.save(); c.translate(kx, ky); c.rotate(r); c.lineWidth = 2;
      poly(c, [[0, -19], [14, -2], [0, 19], [-14, -2]], '#d63a3a', INK); poly(c, [[0, -19], [14, -2], [0, -2]], T); line(c, [[0, -19], [0, 19]], INK, 1.5); line(c, [[-14, -2], [14, -2]], INK, 1.5);
      line(c, [[0, 19], [5, 27], [-4, 34], [4, 42]], '#fff', 2); c.restore();
    },
    fossil(c, o) {
      const f = o.f, T = TEAM[o.team];
      legs(c, o, '#574a3c', 6); c.lineWidth = 2;
      if (!o.back) spiral(c, -f * 11, -36, 17, o.t * .2 * 0 + (f > 0 ? 0 : Math.PI), '#d9c49a', '#8a6a48');
      poly(c, [[-9, -44], [11, -44], [14, -9], [5, -12], [-3, -7], [-13, -11]], '#8a3c64', INK);
      for (const y of [-37, -31, -25]) line(c, [[-6, y], [8, y]], '#f0e6cd', 3);
      line(c, [[-11, -19], [12, -19]], T, 4);
      line(c, [[f * 9, -39], [f * 19, -32]], '#8a3c64', 6);
      c.beginPath(); c.moveTo(f * 19, -3); c.quadraticCurveTo(f * 25, -40, f * 11, -76); c.lineTo(f * 17, -40); c.closePath(); c.fillStyle = '#f0e6cd'; c.fill(); c.strokeStyle = INK; c.lineWidth = 1.5; c.stroke();
      c.lineWidth = 2; head(c, f * 4, -50, 8, '#eac5a4', f, o.back);
      poly(c, [[f * 4 - 11, -50], [f * 4 - 8, -62], [f * 4 + 6, -63], [f * 4 + 11, -53], [f * 4, -56]], '#5f2745', INK);
      if (o.back) spiral(c, -f * 3, -34, 17, 0, '#d9c49a', '#8a6a48');
    },
  };
  function fighter(c, cls, x, y, o) {
    o.f = Math.cos(o.face) < 0 ? -1 : 1; o.back = Math.sin(o.face) < -.45;
    c.save(); c.translate(x, y); c.scale(1.06, 1.06);
    if (o.move && !o.spin) c.translate(0, -Math.abs(Math.sin(o.t * 13)) * 3);
    c.lineJoin = 'round';
    CHAR[cls](c, o); c.restore();
  }
  function portrait(cv, cls, team, bust) {
    const r = Math.min(2, devicePixelRatio || 1), w = cv.clientWidth || cv.width, h = cv.clientHeight || cv.height;
    cv.width = w * r; cv.height = h * r;
    const c = cv.getContext('2d'), k = (bust ? h / 40 : h / (cls === 'kite' ? 140 : 108)) * r;
    c.setTransform(k, 0, 0, k, cv.width / 2, cv.height - (bust ? -34 * k : 8 * k));
    fighter(c, cls, 0, 0, { t: 1.1, face: .5, team });
  }

  // The shard wave: one arc of splinters, drawn only where the screen can see it.
  function wave(c, s, t, view) {
    const n = Math.max(6, Math.ceil(s.rr * 1.1 / .8)), T = TEAM[s.team]; c.lineWidth = 1.5;
    for (let i = 0; i <= n; i++) {
      const a = s.a - .55 + 1.1 * i / n, [x, y] = iso(s.x + Math.cos(a) * s.rr, s.y + Math.sin(a) * s.rr); if (!view(x, y)) continue;
      const q = Math.atan2(Math.sin(a + Math.PI / 4) * .5, Math.cos(a + Math.PI / 4)), h = 13 + (i * 7 % 5) * 3 + Math.sin(t * 12 + i) * 3;
      oval(c, x, y, 11, 5, '#5b2f3a44');
      c.save(); c.translate(x, y - 12); c.rotate(q); poly(c, [[h, 0], [-9, -6], [-5, 0], [-9, 6]], '#fff6df', INK); line(c, [[-10, 0], [-26, 0]], i % 3 ? '#fff6df88' : T, 3); c.restore();
    }
  }
  function shot(c, s, t) {
    const [x, y0] = iso(s.x, s.y), y = y0 - 26, a = Math.atan2(Math.sin(s.a + Math.PI / 4), Math.cos(s.a + Math.PI / 4) * 2), T = TEAM[s.team];
    if (s.k !== 'spout') oval(c, x, y0, 9, 4, '#5b2f3a55');
    c.save(); c.translate(x, y); c.lineWidth = 1.5;
    if (s.k === 'dart') { c.rotate(a); poly(c, [[14, 0], [-6, -5], [-12, 0], [-6, 5]], '#d8f9ff', INK); line(c, [[-12, 0], [-26, 0]], T, 3); }
    else if (s.k === 'stone') { oval(c, 0, 4, 21, 21, '#a7a29a', INK); c.lineWidth = 2; oval(c, 0, 4, 6, 6, '#4b3a34', T); for (let i = 0; i < 6; i++) { const q = t * 11 + i * TAU / 6; line(c, [[Math.cos(q) * 9, 4 + Math.sin(q) * 9], [Math.cos(q + .3) * 18, 4 + Math.sin(q + .3) * 18]], '#6f6a64', 3); } }
    else if (s.k === 'gust') { c.rotate(a); for (const k of [0, 7, 14]) { c.beginPath(); c.arc(-14 - k, 0, 17 - k * .4, -1, 1); c.strokeStyle = k ? '#ffffff99' : T; c.lineWidth = 4 - k * .1; c.stroke(); } }
    else if (s.k === 'tusk') { c.rotate(a); c.beginPath(); c.moveTo(44, 0); c.quadraticCurveTo(4, -10, -44, -5); c.lineTo(-40, 6); c.quadraticCurveTo(4, 4, 44, 0); c.fillStyle = '#fff6df'; c.fill(); c.strokeStyle = INK; c.stroke(); line(c, [[-38, 0], [-26, 1]], T, 9); line(c, [[-48, 0], [-90, 0]], '#fff6df66', 5); }
    else if (s.k === 'ammo') { oval(c, 0, 0, 17, 17, T + '55'); spiral(c, 0, 0, 12, t * 14, '#e9c98d', '#8a3c64'); }
    else {
      for (let i = 8; i >= 0; i--) { const r = 6 + i * 3.1, w = Math.sin(t * 9 + i * .8) * (3 + i * .4), yy = 24 - i * 9; oval(c, w, yy, r, r * .42, i % 2 ? '#bff0ee99' : '#4db5bfaa'); c.lineWidth = 2; c.beginPath(); c.ellipse(w, yy, r, r * .42, 0, t * 12 + i, t * 12 + i + 3.6); c.strokeStyle = i === 8 ? T : '#ffffffcc'; c.stroke(); }
      oval(c, 0, 27, 16, 7, null, '#fff');
    }
    c.restore();
  }

  return { TW, TH, TEAM, TAU, INK, iso, uniso, ground, rock, puddle, wave, rib, lamp, fighter, portrait, shot, oval, line, poly };
})();
