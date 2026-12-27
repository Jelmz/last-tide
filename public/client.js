{
  const $ = s => document.querySelector(s), { F, B, CLASSES, CLASS_IDS } = Sim, { TW, TH, TEAM, TAU, iso, uniso } = Art;
  const KEYS = ['Left click', 'Right click', 'Q', 'E'], CREWS = ['Gold crew', 'Rose crew'];
  const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let touch = matchMedia('(pointer: coarse)').matches;
  const setTouch = on => { touch = on; document.body.classList.toggle('touch', on); $('#stick').hidden = !on; };

  // ---- State ----
  let cls = CLASS_IDS.includes(store.get('lt-cls')) ? store.get('lt-cls') : 'mill';
  let screen = 'menu', roster = [], me = -1, snaps = [], fx = [], anim = [], shake = 0, delay = 0.1;
  let local = null, demo = false, ws = null, seq = 0, pred = null, hist = new Map(), latest = null, online = false, watch = 0;
  const cam = { x: 0, y: 0, z: 1 };

  // ---- Sound: small synthesised blips, only after a click ----
  let ac = null, muted = store.get('lt-mute') === '1';
  function beep(f0, f1, dur, type = 'triangle', vol = 0.08, noise = false) {
    if (!ac || muted || demo) return;
    const t = ac.currentTime, g = ac.createGain(); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0008, t + dur); g.connect(ac.destination);
    let src;
    if (noise) {
      src = ac.createBufferSource(); const b = ac.createBuffer(1, ac.sampleRate * dur, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; src.buffer = b;
      const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur); src.connect(f); f.connect(g);
    } else { src = ac.createOscillator(); src.type = type; src.frequency.setValueAtTime(f0, t); src.frequency.exponentialRampToValueAtTime(f1, t + dur); src.connect(g); }
    src.start(t); src.stop(t + dur);
  }
  addEventListener('pointerdown', () => { if (!ac && window.AudioContext) { try { ac = new AudioContext(); } catch { /* no sound */ } } ac?.resume?.(); });

  // ---- Match plumbing ----
  function begin(r, you) {
    roster = r; me = you; snaps = []; fx = []; hist.clear(); pred = null; latest = null; seq = 0; watch = 0;
    anim = r.map(() => ({ x: 0, y: 0, move: 0, swing: 0, flash: 0 }));
    $('#feed').textContent = ''; $('#result').hidden = true;
    if (!demo) { buildHud(); show('play'); }
  }
  function startLocal(isDemo) {
    demo = isDemo; delay = 0.05;
    const people = isDemo ? [] : [{ name: myName(), cls, team: 0 }];
    local = { m: new Sim.Match(Sim.fillRoster(people)), acc: 0, n: 0, done: false };
    if (isDemo) local.m.t = -0.5;
    begin(local.m.roster(), isDemo ? -1 : 0);
  }
  function stepLocal(dt) {
    if (!local) return;
    local.acc = Math.min(local.acc + dt, 0.2);
    while (local && local.acc >= Sim.DT) {
      local.acc -= Sim.DT;
      const m = local.m;
      if (me >= 0) { const i = sendInput(); m.units[me].input = i; local.ack = i.s; }
      m.step(); take(m.snapshot(), local.ack || 0);
      if (m.over && !local.done) { local.done = true; const w = m.winner; if (demo) setTimeout(() => demo && startLocal(true), 3500); else finish(w, m.stats()); }
    }
  }
  function take(s, ack) {
    s.at = performance.now() / 1000; snaps.push(s); if (snaps.length > 30) snaps.shift();
    latest = s;
    for (const e of s.ev) event(e, s);
    const u = s.u[me];
    if (!u || !(u[5] & F.ALIVE)) { pred = null; return; }
    // Compare the server's answer with what we predicted for that same input, then ease out the difference.
    const h = hist.get(ack);
    if (!pred || (u[5] & F.VAULT)) { pred = { x: u[0], y: u[1] }; hist.clear(); }
    else if (h) {
      const ex = u[0] - h.x, ey = u[1] - h.y, k = Math.hypot(ex, ey) > 2 ? 1 : 0.25;
      pred.x += ex * k; pred.y += ey * k;
      for (const [n, p] of hist) { if (n < ack) hist.delete(n); else { p.x += ex * k; p.y += ey * k; } }
    }
  }
  function finish(winner, stats) {
    const mine = me >= 0 ? roster[me].team : -1;
    setTimeout(() => {
      if (screen !== 'play') return;
      $('#result').hidden = false;
      $('#result h2').textContent = winner < 0 ? 'The sea takes everyone' : mine < 0 ? CREWS[winner] + ' wins' : winner === mine ? 'Your crew survives' : 'Your crew is lost';
      $('#result p').textContent = ws ? 'Back to the lobby in a few seconds.' : 'Practice match against bots.';
      const tb = $('#result tbody'); tb.textContent = '';
      roster.map((r, i) => [r, stats[i]]).sort((a, b) => b[1].dealt - a[1].dealt).forEach(([r, s]) => {
        const tr = tb.insertRow(); tr.dataset.team = r.team;
        for (const v of [`${r.name}, ${CLASSES[r.cls].name}`, s.kills, s.dealt]) tr.insertCell().textContent = v;
      });
      $('#again').hidden = !!ws; $('#back').textContent = ws ? 'Leave room' : 'Back to menu';
    }, 1400);
    beep(winner === mine ? 330 : 220, winner === mine ? 880 : 90, 0.9, 'triangle', 0.12);
  }
  function event(e, s) {
    const now = performance.now() / 1000, add = o => fx.push({ t0: now, ...o });
    const loud = (x, y) => Math.max(0.15, 1 - Math.hypot(x - cam.wx, y - cam.wy) / 16) || 0.4;
    if (e[0] === 'hit') {
      const [, x, y, amt, who, by] = e; anim[who].flash = now;
      if (demo || by === me || who === me || me < 0) add({ k: 'num', x, y, v: Math.round(amt), d: 0.8, col: who === me ? '#ff8d98' : '#fff', o: Math.random() * 20 - 10 });
      if (who === me) { shake = Math.min(8, shake + amt / 5); beep(160, 70, 0.12, 'square', 0.05); } else if (by === me) beep(520, 300, 0.07, 'triangle', 0.05);
    } else if (e[0] === 'cast') {
      const [, u, slot] = e, c = roster[u].cls, p = s.u[u], v = loud(p[0], p[1]) * 0.07;
      if (slot === 0) anim[u].swing = now;
      if (c === 'mill' && slot === 0) add({ k: 'arc', x: p[0], y: p[1], a: p[4], d: 0.2, team: roster[u].team });
      if (c === 'kite' && slot === 3) add({ k: 'cone', x: p[0], y: p[1], a: p[4], d: 0.4 });
      if (slot === 3 && (c === 'mill' || c === 'fossil')) add({ k: 'ring', x: p[0], y: p[1], r: c === 'mill' ? 5 : 1.6, d: 0.45, col: '#cfe9ff' });
      if (slot === 0) beep({ mill: 500, lamp: 1500, kite: 900, fossil: 300 }[c], 180, 0.13, 'sine', v, c === 'mill' || c === 'kite');
      else beep({ mill: 200, lamp: 700, kite: 400, fossil: 140 }[c], { mill: 420, lamp: 1200, kite: 1400, fossil: 300 }[c], 0.28, 'triangle', v, c === 'kite');
    } else if (e[0] === 'boom') { add({ k: 'boom', kind: e[1], x: e[2], y: e[3], r: e[4], d: 0.45 }); shake = Math.min(8, shake + loud(e[2], e[3]) * 3); beep(260, 50, 0.35, 'sine', 0.13 * loud(e[2], e[3]), true); }
    else if (e[0] === 'zap') { add({ k: 'zap', x: e[1], y: e[2], x1: e[3], y1: e[4], d: 0.16 }); beep(1800, 500, 0.08, 'sawtooth', 0.025 * loud(e[1], e[2])); }
    else if (e[0] === 'puff') add({ k: 'puff', x: e[1], y: e[2], d: 0.3 });
    else if (e[0] === 'block') add({ k: 'num', x: e[1], y: e[2], v: 'blocked', d: 0.6, col: '#cfe9ff', o: 0 });
    else if (e[0] === 'kill') {
      const [, by, who, x, y] = e; add({ k: 'dead', x, y, team: roster[who].team, d: 1e9 }); add({ k: 'splash', x, y, d: 0.7 }); beep(300, 40, 0.6, 'sawtooth', 0.08);
      const p = document.createElement('div'); p.textContent = by >= 0 ? `${roster[by].name} took down ${roster[who].name}` : `The tide took ${roster[who].name}`;
      $('#feed').append(p); while ($('#feed').children.length > 5) $('#feed').firstChild.remove(); setTimeout(() => p.remove(), 7000);
    }
  }

  // ---- Online ----
  function connect(msg) {
    $('#note').textContent = 'Connecting…';
    if (ws) { ws.onclose = null; ws.close(); }
    ws = new WebSocket(location.origin.replace(/^http/, 'ws'));
    ws.onopen = () => ws.send(JSON.stringify({ t: 'join', name: myName(), cls, ...msg }));
    ws.onclose = () => { ws = null; toMenu('Lost the connection to the server.'); };
    ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.t === 's') take(m, m.ack);
      else if (m.t === 'begin') { local = null; demo = false; delay = 0.11; begin(m.roster, m.you); }
      else if (m.t === 'end') finish(m.winner, m.stats);
      else if (m.t === 'err') { const s = ws; s.onclose = null; s.close(); ws = null; toMenu(m.m); }
      else if (m.t === 'room') lobby(m);
    };
  }
  function lobby(m) {
    if (m.phase !== 'lobby') return;
    if (screen !== 'lobby') { $('#note').textContent = ''; $('#result').hidden = true; if (!demo) startLocal(true); show('lobby'); }
    const mine = m.members.find(p => p.you), host = m.members[0].you; cls = mine.cls;
    $('#lobbyTitle').textContent = m.pub ? 'Gathering crews' : `Room ${m.code}`;
    $('#lobbyWait').textContent = m.pub ? `Starting in ${m.wait}. Bots take any empty places.` : host ? 'Share the code, then start when everyone is in. Bots take any empty places.' : 'Waiting for the host to start.';
    $('#crews').replaceChildren(...[0, 1].map(t => {
      const d = document.createElement('div'), h = document.createElement('b'); d.style.setProperty('--c', TEAM[t]); h.textContent = CREWS[t]; d.append(h);
      const list = m.members.filter(p => p.team === t);
      for (let i = 0; i < 4; i++) { const p = document.createElement('p'), q = list[i]; p.textContent = q ? `${q.name}${q.you ? ' (you)' : ''}, ${CLASSES[q.cls].name}` : 'Open place'; if (!q) p.className = 'open'; d.append(p); }
      return d;
    }));
    for (const b of $('#lobbyClasses').children) b.setAttribute('aria-checked', b.dataset.cls === cls);
    $('#start').hidden = m.pub || !host;
  }
  const tell = o => ws?.readyState === 1 && ws.send(JSON.stringify(o));

  // ---- Input ----
  const held = new Set(), mouse = { x: innerWidth / 2 + 60, y: innerHeight / 2, b: 0 }, stick = { x: 0, y: 0, id: null };
  let tapped = 0, skillHeld = 0;
  const wsad = { KeyW: [0, -1], ArrowUp: [0, -1], KeyS: [0, 1], ArrowDown: [0, 1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] };
  const abil = { KeyQ: B.Q, KeyE: B.E, Space: B.SECONDARY };
  addEventListener('keydown', e => {
    if (screen !== 'play' || e.ctrlKey || e.metaKey || e.target.tagName === 'INPUT') return;
    if (wsad[e.code] || abil[e.code]) { e.preventDefault(); held.add(e.code); if (abil[e.code]) tapped |= abil[e.code]; }
    if (e.code === 'KeyM' && !e.repeat) $('#mute').click();
  });
  addEventListener('keyup', e => held.delete(e.code));
  addEventListener('blur', () => { held.clear(); mouse.b = 0; skillHeld = 0; });
  const cv = $('#game');
  cv.addEventListener('contextmenu', e => e.preventDefault());
  addEventListener('pointermove', e => { if (e.pointerType === 'mouse') { mouse.x = e.clientX; mouse.y = e.clientY; } });
  cv.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'mouse') { setTouch(true); return; }
    if (touch) setTouch(false);
    const b = e.button === 0 ? B.PRIMARY : e.button === 2 ? B.SECONDARY : 0; mouse.b |= b; tapped |= b;
    if (me < 0 || !pred) watch++;
  });
  addEventListener('mousedown', e => { if (e.target === cv && e.buttons === 3) { mouse.b = 3; tapped |= 3; } }); // second button while the first is down
  addEventListener('mouseup', e => { mouse.b = (e.buttons & 1 ? B.PRIMARY : 0) | (e.buttons & 2 ? B.SECONDARY : 0); });
  const st = $('#stick'), nub = $('#stick i');
  const moveStick = e => {
    const r = st.getBoundingClientRect(); let x = (e.clientX - r.left - r.width / 2) / 46, y = (e.clientY - r.top - r.height / 2) / 46; const d = Math.hypot(x, y); if (d > 1) { x /= d; y /= d; }
    stick.x = x; stick.y = y; nub.style.transform = `translate(${x * 40}px,${y * 40}px)`;
  };
  st.addEventListener('pointerdown', e => { stick.id = e.pointerId; st.setPointerCapture(e.pointerId); moveStick(e); });
  st.addEventListener('pointermove', e => { if (e.pointerId === stick.id) moveStick(e); });
  for (const t of ['pointerup', 'pointercancel']) st.addEventListener(t, () => { stick.id = null; stick.x = stick.y = 0; nub.style.transform = ''; });

  function readInput() {
    let sx = stick.x, sy = stick.y;
    for (const k of held) if (wsad[k]) { sx += wsad[k][0]; sy += wsad[k][1]; }
    // Screen direction to island direction. Same speed whichever way you walk.
    const d = Math.hypot(sx, sy); let x = 0, y = 0;
    if (d > 0.12) { const k = Math.min(1, d) / d; x = (sx + sy) * k * Math.SQRT1_2; y = (sy - sx) * k * Math.SQRT1_2; }
    let b = mouse.b | tapped | skillHeld; for (const k of held) b |= abil[k] || 0; tapped = 0;
    let [ax, ay] = uniso((mouse.x - innerWidth / 2) / cam.z + cam.x, (mouse.y - innerHeight / 2) / cam.z + cam.y + 18);
    if (touch && pred && latest) {
      let bd = 11; ax = pred.x + (x || 1) * 5; ay = pred.y + y * 5;
      latest.u.forEach((u, i) => { const q = Math.hypot(u[0] - pred.x, u[1] - pred.y); if (roster[i].team !== roster[me].team && u[5] & F.ALIVE && q < bd) { bd = q; ax = u[0]; ay = u[1]; } });
    }
    return { x, y, ax, ay, b };
  }
  // One input per simulation step: remember it, predict with it, send it.
  function sendInput() {
    const i = { ...readInput(), s: ++seq };
    if (pred && latest && latest.k >= 0) {
      const u = latest.u[me];
      Sim.walk(pred, i.x, i.y, u[8], Sim.DT, latest.w.map(w => ({ x: w[1], y: w[2], r: 0.42 })));
      hist.set(i.s, { ...pred });
    }
    return i;
  }
  let netAcc = 0;
  function stepNet(dt) {
    if (!ws || me < 0 || screen !== 'play' || !latest) return;
    netAcc = Math.min(netAcc + dt, 0.15);
    while (netAcc >= Sim.DT) { netAcc -= Sim.DT; const i = sendInput(), r = v => Math.round(v * 1000) / 1000; tell({ t: 'i', s: i.s, x: r(i.x), y: r(i.y), ax: r(i.ax), ay: r(i.ay), b: i.b }); }
  }

  // ---- Drawing ----
  const ctx = cv.getContext('2d'), land = Art.ground(Sim.ARENA);
  let W = 0, H = 0, dpr = 1;
  const size = () => { dpr = Math.min(2, devicePixelRatio || 1); W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; };
  addEventListener('resize', size); size();
  const EMPTY = { k: 0, u: [], p: [], l: [], w: [], f: [] };

  function between(now) {
    const t = now - delay; let a = snaps[0], b = a;
    for (const s of snaps) { if (s.at <= t) { a = s; b = s; } else { b = s; break; } }
    if (!a) return EMPTY;
    const k = b.at > a.at ? Math.max(0, Math.min(1, (t - a.at) / (b.at - a.at))) : 0, mix = (p, q) => p + (q - p) * k;
    const old = new Map(a.p.map(p => [p[0], p]));
    return {
      k: mix(a.k, b.k), l: b.l, w: b.w, f: b.f,
      u: a.u.map((u, i) => { const v = b.u[i], far = Math.hypot(u[0] - v[0], u[1] - v[1]) > 3; return { x: far ? v[0] : mix(u[0], v[0]), y: far ? v[1] : mix(u[1], v[1]), hp: v[2], en: v[3], face: u[4] + Math.atan2(Math.sin(v[4] - u[4]), Math.cos(v[4] - u[4])) * k, fl: v[5], sh: v[6], cd: v[7], sp: v[8], vt: mix(u[9], v[9] || (u[9] ? 1 : 0)) }; }),
      p: b.p.map(p => { const o = old.get(p[0]) || p; return { id: p[0], k: p[1], x: mix(o[2], p[2]), y: mix(o[3], p[3]), a: p[4], team: p[5] }; }),
    };
  }

  function sea(t, R) {
    const c = ctx;
    c.setTransform(dpr, 0, 0, dpr, 0, 0); c.fillStyle = '#14697a'; c.fillRect(0, 0, W, H);
    const sx = shake && !calm ? (Math.random() - .5) * shake : 0, sy = shake && !calm ? (Math.random() - .5) * shake : 0, z = cam.z * dpr;
    c.setTransform(z, 0, 0, z, (W / 2 - cam.x * cam.z + sx) * dpr, (H / 2 - cam.y * cam.z + sy) * dpr);
    // Swell lines
    const x0 = cam.x - W / 2 / cam.z, y0 = cam.y - H / 2 / cam.z, x1 = x0 + W / cam.z, y1 = y0 + H / cam.z;
    c.strokeStyle = '#2b8c99'; c.lineWidth = 3; c.beginPath();
    for (let y = Math.floor(y0 / 46) * 46; y < y1 + 46; y += 46) for (let x = Math.floor(x0 / 150) * 150 + (y / 46 % 2 ? 75 : 0); x < x1 + 150; x += 150) { const o = Math.sin(t + x * .02 + y * .03) * 9; c.moveTo(x + o, y); c.quadraticCurveTo(x + 22 + o, y - 8, x + 46 + o, y); }
    c.stroke();
    c.drawImage(land.cv, land.x, land.y, land.w, land.h);
    // Water over the drowned part of the island, with a wobbling foam edge.
    const edge = (r, w) => { for (let i = 0; i <= 72; i++) { const a = i / 72 * TAU, q = Math.max(0, r + Math.sin(a * 9 + t * 1.6) * w + Math.sin(a * 5 - t) * w); c[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q * Math.SQRT2 * TW, Math.sin(a) * q * Math.SQRT2 * TH); } c.closePath(); };
    c.beginPath(); c.rect(x0 - 50, y0 - 50, x1 - x0 + 100, y1 - y0 + 100);
    edge(R + .35, .12); c.fillStyle = '#14697ab8'; c.fill('evenodd');
    c.lineJoin = 'round';
    for (const [o, col, w] of [[1.3, '#f2fbf855', 3], [.8, '#f2fbf888', 4], [.35, '#f2fbf8', 7]]) { c.beginPath(); edge(R + o + Math.sin(t * 1.3 + o * 3) * .12, .12); c.strokeStyle = col; c.lineWidth = w; c.stroke(); }
    if (R < Sim.ARENA + .1 && R > Sim.TIDE.min + .6 && latest && latest.k > Sim.TIDE.start - 10) { c.setLineDash([12, 12]); c.beginPath(); c.ellipse(0, 0, Sim.TIDE.min * Math.SQRT2 * TW, Sim.TIDE.min * Math.SQRT2 * TH, 0, 0, TAU); c.strokeStyle = '#ffffff99'; c.lineWidth = 3; c.stroke(); c.setLineDash([]); }
  }

  function unit(u, i, t, now) {
    const c = ctx, r = roster[i], an = anim[i]; let [x, y] = iso(u.x, u.y);
    const dx = u.x - an.x, dy = u.y - an.y; an.x = u.x; an.y = u.y;
    an.move = an.move * .8 + (Math.hypot(dx, dy) > 0.012 ? .2 : 0);
    const col = TEAM[r.team], fl = u.fl;
    Art.oval(c, x, y, 21, 10.5, '#4a22304d'); c.lineWidth = i === me ? 4 : 2.5; Art.oval(c, x, y, 21, 10.5, null, i === me ? '#fff' : col);
    if (i === me) { c.lineWidth = 3; Art.oval(c, x, y, 25, 12.5, null, col); const q = Math.atan2(Math.sin(u.face + Math.PI / 4) * .5, Math.cos(u.face + Math.PI / 4)); Art.poly(c, [[x + Math.cos(q) * 42, y + Math.sin(q) * 34], [x + Math.cos(q + .25) * 31, y + Math.sin(q + .25) * 22], [x + Math.cos(q - .25) * 31, y + Math.sin(q - .25) * 22]], '#fff'); }
    if (fl & F.SQUALL) for (let k = 0; k < 9; k++) { const a = t * 5 + k * TAU / 9, q = 3.1 * (.55 + .45 * ((k * 7) % 5) / 4); c.beginPath(); c.ellipse(x, y - 8 - k * 3, q * TW * 1.41, q * TH * 1.41, 0, a, a + .9); c.strokeStyle = k % 2 ? '#ffffffcc' : '#8fdfe4cc'; c.lineWidth = 4; c.stroke(); }
    if (fl & F.VAULT) y -= Math.sin(u.vt * Math.PI) * 90;
    if (fl & F.SPIN) { c.beginPath(); c.ellipse(x, y - 24, 66, 33, 0, t * 17, t * 17 + 4); c.strokeStyle = '#fff8'; c.lineWidth = 7; c.stroke(); }
    const sa = Math.atan2(Math.sin(u.face + Math.PI / 4), Math.cos(u.face + Math.PI / 4)), sw = (now - an.swing) / .22;
    c.save();
    if (now - an.flash < .09) c.filter = 'brightness(1.7)';
    if (fl & F.WET) { c.beginPath(); c.rect(x - 90, y - 170, 180, 162); c.clip(); y += 5; }
    Art.fighter(c, r.cls, x, y, { t: t + i, move: an.move > .3, face: sa, spin: !!(fl & F.SPIN), swing: sw < 1 ? sw : 0, team: r.team });
    c.restore();
    if (fl & F.WET) { c.lineWidth = 2.5; Art.oval(c, x, y - 11, 19, 7, null, '#f2fbf8'); }
    if (fl & F.ROOT) for (let k = 0; k < 6; k++) { const a = k / 6 * TAU; Art.line(c, [[x + Math.cos(a) * 20, y + Math.sin(a) * 10], [x + Math.cos(a) * 9, y - 17]], '#aef0ff', 3); }
    if (u.sh > 0) { Art.oval(c, x, y - 32, 30, 42, '#cfe9ff44', '#e9f6ff'); }
    const w = 52, hy = y - 88; c.fillStyle = '#0c2a35'; c.fillRect(x - w / 2 - 2, hy - 2, w + 4, 9);
    c.fillStyle = i === me ? '#67e08a' : col; c.fillRect(x - w / 2, hy, w * u.hp / r.max, 5);
    c.font = '700 13px Cabin,sans-serif'; c.textAlign = 'center'; c.lineWidth = 3; c.strokeStyle = '#0c2a35'; c.strokeText(r.name, x, hy - 7); c.fillStyle = '#fff'; c.fillText(r.name, x, hy - 7);
  }

  function effect(f, now) {
    const c = ctx, k = (now - f.t0) / f.d, [x, y] = iso(f.x, f.y); if (k >= 1) return;
    c.globalAlpha = f.k === 'dead' ? 1 : 1 - k * k;
    const ring = (r, col, w) => { c.lineWidth = w; Art.oval(c, x, y, r * 1.41 * TW, r * 1.41 * TH, null, col); };
    if (f.k === 'num') { c.font = `700 ${typeof f.v === 'number' ? 18 + Math.min(8, f.v / 5) : 14}px Cabin,sans-serif`; c.textAlign = 'center'; c.lineWidth = 4; c.strokeStyle = '#3a1522'; const Y = y - 72 - k * 34; c.strokeText(f.v, x + f.o, Y); c.fillStyle = f.col; c.fillText(f.v, x + f.o, Y); }
    else if (f.k === 'arc') { c.save(); c.translate(x, y - 22); c.scale(1, .5); c.rotate(f.a + Math.PI / 4); c.beginPath(); c.arc(0, 0, 78, -1.15, -1.15 + 2.3 * Math.min(1, k * 1.6)); c.arc(0, 0, 44, -1.15 + 2.3 * Math.min(1, k * 1.6), -1.15, true); c.fillStyle = '#fff6dfcc'; c.fill(); c.restore(); }
    else if (f.k === 'cone') { c.save(); c.translate(x, y - 10); c.scale(1, .5); c.rotate(f.a + Math.PI / 4); for (let i = 0; i < 4; i++) { c.beginPath(); c.arc(0, 0, 40 + i * 32 + k * 80, -.9, .9); c.strokeStyle = i % 2 ? '#fff' : '#8fdfe4'; c.lineWidth = 9 - i; c.stroke(); } c.restore(); }
    else if (f.k === 'ring') ring(f.r * k, f.col, 6);
    else if (f.k === 'boom') { const col = { land: '#fbe6d2', lamp: '#aef0ff', flare: '#ffe98a' }[f.kind]; c.globalAlpha *= .5; Art.oval(c, x, y, f.r * 1.41 * TW * Math.min(1, k * 2.5), f.r * 1.41 * TH * Math.min(1, k * 2.5), col); c.globalAlpha = 1 - k; ring(f.r * Math.min(1, k * 2), '#fff', 5); for (let i = 0; i < 9; i++) { const a = i * .7, q = f.r * k * 40; Art.poly(c, [[x + Math.cos(a) * q, y - 10 + Math.sin(a) * q * .5 - Math.sin(k * 3) * 40], [x + Math.cos(a) * q + 7, y - 4 + Math.sin(a) * q * .5 - Math.sin(k * 3) * 40], [x + Math.cos(a) * q - 4, y + Math.sin(a) * q * .5 - Math.sin(k * 3) * 40]], col); } }
    else if (f.k === 'zap') { const [X, Y] = iso(f.x1, f.y1), p = []; for (let i = 0; i <= 6; i++) p.push([x + (X - x) * i / 6 + (i % 6 ? Math.random() * 16 - 8 : 0), y - 22 + (Y - y - 8) * i / 6 + (i % 6 ? Math.random() * 16 - 8 : 0)]); Art.line(c, p, '#7be3ff', 7); Art.line(c, p, '#fff', 2.5); }
    else if (f.k === 'puff') { for (let i = 0; i < 5; i++) Art.oval(c, x + Math.cos(i * 1.3) * 18 * k, y - 22 + Math.sin(i * 1.3) * 12 * k, 5 * (1 - k), 5 * (1 - k), '#fbe6d2'); }
    else if (f.k === 'splash') { for (let i = 0; i < 12; i++) { const a = i * .52, q = 46 * k; Art.oval(c, x + Math.cos(a) * q, y - 24 + Math.sin(a) * q * .5 - Math.sin(k * 3) * 30, 6 * (1 - k), 6 * (1 - k), '#f2fbf8'); } }
    c.globalAlpha = 1;
  }

  function draw(now) {
    const t = now, s = between(now), R = Sim.tideRadius(s.k);
    if (me >= 0 && pred && s.u[me]?.fl & F.ALIVE) {
      const u = s.u[me];
      if (!(u.fl & F.VAULT)) { u.x = pred.x; u.y = pred.y; }
      if (!touch) { const [ax, ay] = uniso((mouse.x - W / 2) / cam.z + cam.x, (mouse.y - H / 2) / cam.z + cam.y + 18); u.face = Math.atan2(ay - u.y, ax - u.x); }
    }
    // Camera: you, then a living crewmate once you are down, then the middle.
    const base = Math.max(.62, Math.min(1.35, Math.sqrt(W * H) / 950)); cam.z = demo ? base * .92 : base;
    let tx = 0, ty = 0, f = s.u[me];
    if (me >= 0 || !demo) {
      if (!f || !(f.fl & F.ALIVE)) { const team = me >= 0 ? roster[me].team : -1; let l = s.u.filter((u, i) => u.fl & F.ALIVE && roster[i].team === team); if (!l.length) l = s.u.filter(u => u.fl & F.ALIVE); f = l[watch % l.length]; }
      if (f) { [tx, ty] = iso(f.x, f.y); if (pred && !touch) { tx += (mouse.x - W / 2) * .12; ty += (mouse.y - H / 2) * .12; } ty -= 14; }
    } else { const l = s.u.filter(u => u.fl & F.ALIVE); for (const u of l) { const p = iso(u.x, u.y); tx += p[0] / l.length; ty += p[1] / l.length; } }
    const e = Math.min(1, frame * (demo ? 1.5 : 9)); cam.x += (tx - cam.x) * e; cam.y += (ty - cam.y) * e; [cam.wx, cam.wy] = uniso(cam.x, cam.y);
    shake = Math.max(0, shake - frame * 30);

    sea(t, R);
    fx = fx.filter(q => now - q.t0 < q.d);
    for (const q of fx) if (q.k === 'dead') { const [x, y] = iso(q.x, q.y), c = ctx; Art.oval(c, x, y, 17, 8, '#8d4a4588'); Art.line(c, [[x, y], [x, y - 44]], '#4b3a34', 4); Art.poly(c, [[x + 1, y - 44], [x + 24 + Math.sin(t * 4) * 3, y - 37], [x + 1, y - 29]], TEAM[q.team], Art.INK); }
    for (const [, x, y, team] of s.f) { const [sx, sy] = iso(x, y); ctx.lineWidth = 3; Art.oval(ctx, sx, sy, 2.4 * 1.41 * TW, 2.4 * 1.41 * TH, '#ffe98a44', TEAM[team]); Art.oval(ctx, sx, sy - 6, 7, 7, '#ffe98a', Art.INK); }
    const list = [];
    Sim.ROCKS.forEach((o, i) => list.push([o.x + o.y, () => {
      const [x, y] = iso(o.x, o.y), hide = s.u.some(u => { if (!(u.fl & F.ALIVE)) return false; const [a, b] = iso(u.x, u.y); return b < y && b > y - 95 && Math.abs(a - x) < o.r * 48; });
      ctx.globalAlpha = hide ? .5 : 1; Art.rock(ctx, x, y, o.r, i); ctx.globalAlpha = 1;
    }]));
    for (const w of s.w) list.push([w[1] + w[2], () => Art.rib(ctx, ...iso(w[1], w[2]), w[3], w[0])]);
    for (const l of s.l) list.push([l[1] + l[2], () => Art.lamp(ctx, ...iso(l[1], l[2]), l[3], t, l[0])]);
    for (const p of s.p) list.push([p.x + p.y, () => Art.shot(ctx, p, t)]);
    s.u.forEach((u, i) => { if (u.fl & F.ALIVE) list.push([u.x + u.y, () => unit(u, i, t, now)]); });
    list.sort((a, b) => a[0] - b[0]).forEach(q => q[1]());
    for (const q of fx) if (q.k !== 'dead') effect(q, now);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (demo) { ctx.fillStyle = '#0c3b4a55'; ctx.fillRect(0, 0, W, H); }
    else {
      // Arrows at the screen edge for enemies you cannot see
      if (me >= 0) s.u.forEach((u, i) => {
        if (!(u.fl & F.ALIVE) || roster[i].team === roster[me].team) return;
        const [a, b] = iso(u.x, u.y), x = (a - cam.x) * cam.z, y = (b - cam.y) * cam.z, m = Math.max(Math.abs(x) / (W / 2 - 24), Math.abs(y) / (H / 2 - 24)); if (m < 1.05) return;
        ctx.save(); ctx.translate(W / 2 + x / m, H / 2 + y / m); ctx.rotate(Math.atan2(y, x)); ctx.lineWidth = 2; Art.poly(ctx, [[14, 0], [-9, -11], [-4, 0], [-9, 11]], TEAM[roster[i].team], Art.INK); ctx.restore();
      });
      hud(s, R);
    }
  }

  // ---- HUD ----
  function buildHud() {
    [0, 1].forEach(t => {
      $('#crew' + t).replaceChildren(...roster.map((r, i) => {
        if (r.team !== t) return null;
        const d = document.createElement('div'), n = document.createElement('div'), c = document.createElement('canvas'), h = document.createElement('i');
        d.className = 'mate'; d.id = 'mate' + i; d.style.setProperty('--c', i === me ? '#fff' : TEAM[t]); d.title = `${r.name}, ${CLASSES[r.cls].name}`; n.textContent = r.name; d.append(c, h, n); requestAnimationFrame(() => Art.portrait(c, r.cls, t, true)); return d;
      }).filter(Boolean));
    });
    const box = $('#skills'); box.textContent = ''; $('#bars').hidden = me < 0;
    if (me >= 0) CLASSES[roster[me].cls].skills.forEach((k, i) => {
      const b = document.createElement('button'); b.className = 'skill'; b.title = k.text; b.tabIndex = -1;
      b.innerHTML = '<b></b><span></span><i></i><u></u>'; b.children[0].textContent = touch ? '' : KEYS[i]; b.children[1].textContent = k.name;
      b.addEventListener('pointerdown', e => { e.preventDefault(); b.setPointerCapture(e.pointerId); skillHeld |= 1 << i; tapped |= 1 << i; });
      for (const n of ['pointerup', 'pointercancel']) b.addEventListener(n, () => { skillHeld &= ~(1 << i); });
      b.addEventListener('contextmenu', e => e.preventDefault()); box.append(b);
    });
  }
  const text = (el, v) => { if (el.textContent !== v) el.textContent = v; };
  function hud(s, R) {
    const { start, end } = Sim.TIDE, k = s.k, m = v => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, '0')}`;
    text($('#clock b'), k < start ? m(Math.max(0, Math.min(start, start - k))) : k < end ? m(end - k) : '0:00'); text($('#clock span'), k < start ? 'until the tide' : k < end ? 'tide rising' : 'high tide');
    s.u.forEach((u, i) => { const d = $('#mate' + i); if (!d) return; d.classList.toggle('dead', !(u.fl & F.ALIVE)); d.children[1].style.transform = `scaleX(${u.hp / roster[i].max})`; });
    const u = s.u[me], alive = u && u.fl & F.ALIVE;
    text($('#banner'), !s.u.length || !$('#result').hidden ? '' : k < 0 ? `${Math.ceil(-k)}` : k < 1 ? 'Fight' : me < 0 ? 'Watching this one' : !alive ? '' : u.fl & F.WET ? 'Get out of the water' : k > start - 5 && k < start + 2 ? 'The tide is rising' : '');
    if (!u) return;
    const [hp, en] = $('#bars').children; hp.children[0].style.transform = `scaleX(${u.hp / roster[me].max})`; hp.children[1].style.transform = `scaleX(${Math.min(1, u.sh / roster[me].max)})`;
    text(hp.children[2], alive ? `${u.hp}${u.sh ? ' + ' + u.sh : ''}` : touch ? 'You are down' : 'You are down. Click to follow another crewmate'); en.children[0].style.transform = `scaleX(${u.en / 100})`;
    CLASSES[roster[me].cls].skills.forEach((q, i) => { const b = $('#skills').children[i], c = u.cd[i]; b.children[2].style.transform = `scaleY(${alive ? (q.cd ? c / q.cd : 0) : 1})`; text(b.children[3], c >= 1 ? String(Math.ceil(c)) : ''); b.classList.toggle('poor', u.en < q.cost); });
  }

  // ---- Screens ----
  const myName = () => $('#name').value.trim().slice(0, 14) || 'Castaway';
  function show(s) { screen = s; $('#menu').hidden = s !== 'menu'; $('#lobby').hidden = s !== 'lobby'; $('#hud').hidden = s !== 'play'; if (s !== 'play') $('#result').hidden = true; held.clear(); mouse.b = tapped = skillHeld = 0; }
  function toMenu(note = '') { if (ws) { ws.onclose = null; ws.close(); ws = null; } $('#note').textContent = note; startLocal(true); show('menu'); pickClass(cls); }
  function pickClass(id) {
    cls = id; store.set('lt-cls', id); const c = CLASSES[id];
    for (const b of $('#classes').children) { const on = b.dataset.cls === id; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; }
    const intro = document.createElement('p'); intro.textContent = `${c.blurb} ${touch ? 'Move with the stick. Attacks aim at the nearest enemy.' : 'Move with WASD, aim with the mouse.'}`;
    $('#detail').replaceChildren(intro, ...c.skills.map((k, i) => { const p = document.createElement('p'), key = document.createElement('kbd'), b = document.createElement('b'); key.textContent = KEYS[i]; b.textContent = k.name + ' '; if (!touch) p.append(key); p.append(b, k.text); return p; }));
  }
  for (const id of CLASS_IDS) {
    const c = CLASSES[id], b = document.createElement('button'), n = document.createElement('span'), r = document.createElement('small'); b.className = 'pick'; b.dataset.cls = id; b.style.setProperty('--c', c.color); b.setAttribute('role', 'radio');
    n.textContent = c.name; r.textContent = c.role; b.append(document.createElement('canvas'), n, r); b.onclick = () => pickClass(id); $('#classes').append(b);
    const l = document.createElement('button'); l.textContent = c.name; l.dataset.cls = id; l.setAttribute('role', 'radio'); l.onclick = () => { store.set('lt-cls', id); tell({ t: 'cls', cls: id }); }; $('#lobbyClasses').append(l);
  }
  $('#classes').addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); pickClass(CLASS_IDS[(CLASS_IDS.indexOf(cls) + d + 4) % 4]); $('#classes [aria-checked=true]').focus(); });
  const portraits = () => { for (const b of $('#classes').children) Art.portrait(b.firstChild, b.dataset.cls, 0); };
  $('#name').value = store.get('lt-name') || ''; $('#name').oninput = () => store.set('lt-name', $('#name').value);
  $('#practice').onclick = $('#again').onclick = () => startLocal(false);
  $('#quick').onclick = () => connect({ mode: 'quick' });
  $('#create').onclick = () => connect({ mode: 'create' });
  $('#join').onclick = () => { const code = $('#code').value.trim(); if (code.length === 4) connect({ mode: 'code', code }); else $('#note').textContent = 'Room codes are four letters.'; };
  $('#code').onkeydown = e => { if (e.key === 'Enter') $('#join').click(); };
  $('#start').onclick = () => tell({ t: 'start' }); $('#swap').onclick = () => tell({ t: 'team' });
  $('#leave').onclick = $('#quit').onclick = $('#back').onclick = () => toMenu();
  const muteLabel = () => { $('#mute').textContent = muted ? 'Sound off' : 'Sound on'; $('#mute').setAttribute('aria-pressed', muted); };
  $('#mute').onclick = () => { muted = !muted; store.set('lt-mute', muted ? '1' : '0'); muteLabel(); $('#mute').blur(); }; muteLabel();

  // Online buttons only appear when a game server is really there.
  for (const e of document.querySelectorAll('.net')) e.hidden = true;
  fetch('health').then(r => r.json()).then(j => { online = j.game === 'last-tide'; }).catch(() => {}).finally(() => {
    for (const e of document.querySelectorAll('.net')) e.hidden = !online;
    if (!online && screen === 'menu') $('#note').textContent = 'This copy is practice only. Online matches need the game server.';
  });

  // ---- Main loop ----
  let last = performance.now(), frame = 0.016;
  function loop(ms) { frame = Math.min(.1, Math.max(0, (ms - last) / 1000)); last = ms; stepLocal(frame); stepNet(frame); draw(performance.now() / 1000); requestAnimationFrame(loop); }
  setTouch(touch); toMenu(); portraits(); addEventListener('resize', portraits);
  window.lastTide = { get state() { return { screen, me, pred, latest, roster, online, cam, demo }; } };
  requestAnimationFrame(loop);
}
