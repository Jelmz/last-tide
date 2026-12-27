{
  const $ = s => document.querySelector(s), { F, RUN, CAST, CLASSES, CLASS_IDS } = Sim, { TW, TH, TEAM, TAU, iso, uniso } = Art;
  const CREWS = ['Gold crew', 'Rose crew'];
  const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
  // A random tag for this browser, so the server can tell a late arrival from someone who already died.
  let myId = store.get('lt-id'); if (!myId) { myId = [...crypto.getRandomValues(new Uint8Array(12))].map(b => b.toString(16).padStart(2, '0')).join(''); store.set('lt-id', myId); }
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let touch = matchMedia('(pointer: coarse)').matches;
  const setTouch = on => { touch = on; document.body.classList.toggle('touch', on); };

  // ---- State ----
  let cls = CLASS_IDS.includes(store.get('lt-cls')) ? store.get('lt-cls') : 'mill';
  let screen = 'menu', roster = [], me = -1, snaps = [], fx = [], anim = [], shake = 0, delay = 0.1;
  let local = null, demo = false, ws = null, seq = 0, pred = null, hist = new Map(), latest = null, online = false, watch = 0, dest = null, shown = null, drawn = [], took = null;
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
    roster = r; me = you; snaps = []; fx = []; hist.clear(); pred = null; latest = null; seq = 0; watch = 0; took = null; dest = shown = hold = null; press = 0; running = false;
    anim = r.map(() => ({ x: 0, y: 0, move: 0, swing: 0, flash: 0 }));
    $('#feed').textContent = ''; $('#result').hidden = true;
    if (!demo) { buildHud(); show('play'); }
  }
  function startLocal(isDemo) {
    demo = isDemo; delay = 0.05;
    const people = isDemo ? [] : [{ name: myName(), cls, team: 0 }];
    local = { m: new Sim.Match(Sim.fillRoster(people), Math.random, isDemo ? 7 : undefined), acc: 0, n: 0, done: false };
    if (isDemo) local.m.t = -0.5;
    begin(local.m.roster(), isDemo ? -1 : 0);
  }
  function stepLocal(dt) {
    if (!local) return;
    local.acc = Math.min(local.acc + dt, 0.2);
    while (local && local.acc >= Sim.DT) {
      local.acc -= Sim.DT;
      const m = local.m;
      if (me >= 0) { const i = sendInput(); m.setInput(m.units[me], i); local.ack = i.s; }
      m.step(); take(m.snapshot(), local.ack || 0);
      if (m.over && !local.done) { local.done = true; const w = m.winner; if (demo) setTimeout(() => demo && startLocal(true), 3500); else finish(w, m.stats()); }
    }
  }
  function take(s, ack) {
    s.at = performance.now() / 1000; snaps.push(s); if (snaps.length > 30) snaps.shift();
    latest = s;
    for (const e of s.ev) event(e, s);
    const u = s.u[me];
    if (!u || !(u[4] & F.ALIVE)) { pred = null; return; }
    if (u[4] & F.STUN) dest = null;
    // Compare the server's answer with what we predicted for that same input, then ease out the difference.
    const h = hist.get(ack);
    if (!pred || (u[4] & (F.VAULT | F.SPIN))) { pred = { x: u[0], y: u[1] }; hist.clear(); }
    else if (h) {
      const ex = u[0] - h.x, ey = u[1] - h.y, k = Math.hypot(ex, ey) > 1.5 ? 1 : 0.25;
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
  function note(msg) { const p = document.createElement('div'); p.textContent = msg; $('#feed').append(p); while ($('#feed').children.length > 5) $('#feed').firstChild.remove(); setTimeout(() => p.remove(), 7000); }
  function event(e, s) {
    const now = performance.now() / 1000, add = o => fx.push({ t0: now, ...o });
    const loud = (x, y) => Math.max(0.15, 1 - Math.hypot(x - cam.wx, y - cam.wy) / 16) || 0.4;
    if (e[0] === 'hit') {
      const [, x, y, amt, who, by] = e; anim[who].flash = now;
      if (demo || by === me || who === me || me < 0) add({ k: 'num', x, y, v: Math.round(amt), d: 0.8, col: who === me ? '#ff8d98' : '#fff', o: Math.random() * 20 - 10 });
      if (who === me) { shake = Math.min(8, shake + amt / 5); beep(160, 70, 0.12, 'square', 0.05); } else if (by === me) beep(520, 300, 0.07, 'triangle', 0.05);
    } else if (e[0] === 'cast') {
      const [, u, slot] = e, id = CLASSES[roster[u].cls].skills[slot].id, p = s.u[u], v = loud(p[0], p[1]) * 0.07, at = { x: p[0], y: p[1], a: p[3] };
      if (id !== 'tele') anim[u].swing = now;
      if (id === 'cut') add({ k: 'arc', ...at, d: 0.25 });
      if (id === 'draft') add({ k: 'cone', ...at, d: 0.4 });
      if (id === 'brace' || id === 'ward') add({ k: 'ring', ...at, r: id === 'brace' ? 7 : 1.6, d: 0.45, col: '#cfe9ff' });
      const snd = { whirl: [300, 700, .16, 1], cut: [500, 160, .16, 1], stone: [120, 60, .3, 0], vault: [200, 420, .3, 0], brace: [260, 390, .4, 0], lamp: [700, 1200, .15, 0], puddle: [900, 200, .25, 0], dart: [1500, 600, .1, 0], wick: [200, 900, .2, 0], spout: [400, 1200, .3, 1], gust: [900, 300, .15, 1], squall: [200, 900, .7, 1], draft: [700, 150, .35, 1], tusk: [420, 130, .16, 0], wave: [2400, 500, .4, 1], ammo: [140, 260, .35, 0], fence: [90, 180, .3, 0], ward: [260, 390, .4, 0] }[id];
      if (snd) beep(snd[0], snd[1], snd[2], 'triangle', v, !!snd[3]);
    } else if (e[0] === 'tele') {
      const [, x, y, x1, y1, u] = e; add({ k: 'tele', x, y, d: 0.35, team: roster[u].team }); add({ k: 'tele', x: x1, y: y1, d: 0.45, team: roster[u].team, in: 1 }); beep(600, 1900, 0.14, 'sine', 0.06 * loud(x1, y1));
    } else if (e[0] === 'stun') { const p = s.u[e[1]]; add({ k: 'num', x: p[0], y: p[1], v: 'stunned', d: 0.8, col: '#8ff0ff', o: 0 }); beep(1200, 200, 0.25, 'sawtooth', 0.04 * loud(p[0], p[1]));
    } else if (e[0] === 'boom') { add({ k: 'boom', kind: e[1], x: e[2], y: e[3], r: e[4], d: 0.45 }); shake = Math.min(8, shake + loud(e[2], e[3]) * 3); beep(260, 50, 0.35, 'sine', 0.13 * loud(e[2], e[3]), true); }
    else if (e[0] === 'zap') { add({ k: 'zap', x: e[1], y: e[2], x1: e[3], y1: e[4], d: 0.16 }); beep(1800, 500, 0.08, 'sawtooth', 0.025 * loud(e[1], e[2])); }
    else if (e[0] === 'puff') add({ k: 'puff', x: e[1], y: e[2], d: 0.3 });
    else if (e[0] === 'block') add({ k: 'num', x: e[1], y: e[2], v: 'blocked', d: 0.6, col: '#cfe9ff', o: 0 });
    else if (e[0] === 'kill') {
      const [, by, who, x, y] = e; add({ k: 'dead', x, y, team: roster[who].team, d: 1e9 }); add({ k: 'splash', x, y, d: 0.7 }); beep(300, 40, 0.6, 'sawtooth', 0.08);
      note(by >= 0 ? `${roster[by].name} took down ${roster[who].name}` : `The tide took ${roster[who].name}`);
    }
  }

  // ---- Online ----
  function connect(msg) {
    $('#note').textContent = 'Connecting…';
    if (ws) { ws.onclose = null; ws.close(); }
    ws = new WebSocket(location.origin.replace(/^http/, 'ws'));
    ws.onopen = () => ws.send(JSON.stringify({ t: 'join', id: myId, name: myName(), cls, ...msg }));
    ws.onclose = () => { ws = null; toMenu('Lost the connection to the server.'); };
    ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.t === 's') take(m, m.ack);
      else if (m.t === 'begin') { local = null; demo = false; delay = 0.11; begin(m.roster, m.you); if (m.was) { took = { text: `You took over ${m.was}, a ${CLASSES[m.roster[m.you].cls].name}`, until: performance.now() + 4000 }; } }
      else if (m.t === 'roster') { roster = m.roster; roster.forEach((r, i) => { const d = $('#mate' + i); if (d) { d.children[2].textContent = r.name; d.title = `${r.name}, ${CLASSES[r.cls].name}`; } }); note(`${roster[m.joined].name} joined the fight`); }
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

  // ---- Input: the mouse does everything, keys only choose which skill each button holds ----
  const SIDES = ['left', 'right'], DEFKEYS = { left: ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6'], right: ['KeyQ', 'KeyW', 'KeyE', 'KeyR', 'KeyA', 'KeyS'] };
  const parse = (k, d) => { try { return JSON.parse(store.get(k)) || d; } catch { return d; } };
  const keys = { left: [...DEFKEYS.left], right: [...DEFKEYS.right] }, slots = {};
  { const k = parse('lt-keys', {}); for (const d of SIDES) if (Array.isArray(k[d]) && k[d].length === 6 && k[d].every(v => typeof v === 'string')) keys[d] = k[d]; }
  { const k = parse('lt-slots', {}); for (const c of CLASS_IDS) { const n = CLASSES[c].skills.length, ok = v => Number.isInteger(v) && v >= 0 && v < n; slots[c] = { left: ok(k[c]?.left) ? k[c].left : CLASSES[c].left, right: ok(k[c]?.right) ? k[c].right : CLASSES[c].right }; } }
  const keyName = c => c.replace(/^(Digit|Key|Numpad)/, '');
  const mouse = { x: innerWidth / 2 + 60, y: innerHeight / 2 };
  let hold = null, press = 0, running = false, runTap = false, binding = null, hover = -1;

  const mySlots = () => slots[me >= 0 ? roster[me].cls : cls];
  function choose(side, i) { if (me < 0 || i >= CLASSES[roster[me].cls].skills.length) return; mySlots()[side] = i; store.set('lt-slots', JSON.stringify(slots)); beep(700, 900, 0.05, 'sine', 0.03); }
  // Begin a cast. Skill and target are fixed here and stay fixed until the button comes up.
  function startCast(side, sk, tg, at) { if (hold && !hold.up) return; hold = { side, n: ++press, sk, tg, at, up: false, sent: false }; }
  const letGo = side => { if (hold && hold.side === side) hold.up = true; };

  addEventListener('keydown', e => {
    if (screen !== 'play' || e.target.tagName === 'INPUT') return;
    if (binding) {
      e.preventDefault();
      if (e.code !== 'Escape' && !/^(Shift|Control|Alt|Meta|Tab)/.test(e.code)) {
        for (const d of SIDES) keys[d] = keys[d].map(k => (k === e.code ? '' : k)); // one job per key
        keys[binding.side][binding.i] = e.code; store.set('lt-keys', JSON.stringify(keys));
      }
      binding = null; buildSkills(); return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
    for (const d of SIDES) { const i = keys[d].indexOf(e.code); if (i >= 0) { e.preventDefault(); choose(d, i); return; } }
    if (e.code === 'KeyM') $('#mute').click();
  });
  const drop = () => { if (hold) hold.up = true; running = false; };
  addEventListener('blur', drop);
  const cv = $('#game');
  addEventListener('contextmenu', e => { if (screen === 'play') e.preventDefault(); });
  addEventListener('pointermove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });
  // Mouse events rather than pointer events: a second button pressed while the first is down must still count.
  let lastTouch = -1e9;
  cv.addEventListener('mousedown', e => {
    if (performance.now() - lastTouch < 800) return; // the echo of a tap
    if (touch) { setTouch(false); if (screen === 'play') buildSkills(); }
    if (screen !== 'play') return;
    e.preventDefault(); document.activeElement?.blur?.(); mouse.x = e.clientX; mouse.y = e.clientY;
    if (!pred) { watch++; return; }
    if (e.button === 2) startCast('right', mySlots().right, pick());
    else if (e.button === 0) { if (e.shiftKey) startCast('left', mySlots().left, pick()); else { running = runTap = true; } }
  });
  addEventListener('mouseup', e => { if (e.button === 2) letGo('right'); if (e.button === 0) { letGo('left'); running = false; } });
  cv.addEventListener('pointerdown', e => {
    if (e.pointerType === 'mouse') return;
    lastTouch = performance.now(); if (!touch) { setTouch(true); if (screen === 'play') buildSkills(); }
    mouse.x = e.clientX; mouse.y = e.clientY; if (screen === 'play') { if (pred) running = runTap = true; else watch++; }
  });
  for (const t of ['pointerup', 'pointercancel']) cv.addEventListener(t, e => { if (e.pointerType !== 'mouse') { running = false; lastTouch = performance.now(); } });

  const mouseWorld = () => uniso((mouse.x - W / 2) / cam.z + cam.x, (mouse.y - H / 2) / cam.z + cam.y);
  // The enemy under the mouse, judged by the body you see and a little forgiving around it.
  function pick() {
    let best = -1, bd = 1;
    for (const d of drawn) {
      if (me < 0 || roster[d.i].team === roster[me].team) continue;
      const q = Math.hypot((mouse.x - d.x) / (30 * cam.z), (mouse.y - (d.y - 34 * cam.z)) / (50 * cam.z));
      if (q < bd) { bd = q; best = d.i; }
    }
    return best;
  }
  function nearestFoe() {
    let best = -1, bd = 18;
    latest?.u.forEach((u, i) => { const d = pred ? Math.hypot(u[0] - pred.x, u[1] - pred.y) : 99; if (u[4] & F.ALIVE && roster[i].team !== roster[me].team && d < bd) { bd = d; best = i; } });
    return best;
  }
  function readInput() {
    const [ax, ay] = mouseWorld(), i = { ax, ay, b: 0, n: press, sk: 0, tg: -1 };
    if (hold && hold.up && hold.sent) hold = null;
    if (hold) { hold.sent = true; i.b = CAST; i.n = hold.n; i.sk = hold.sk; i.tg = hold.tg; if (hold.at) { i.ax = hold.at[0]; i.ay = hold.at[1]; } runTap = false; }
    else if (running || runTap) { i.b = RUN; runTap = false; }
    return i;
  }
  // One input per simulation step: remember it, predict our own running with it, send it.
  function sendInput() {
    const i = { ...readInput(), s: ++seq };
    if (pred && latest && latest.k >= 0) {
      const u = latest.u[me];
      if (i.b === CAST) dest = null; else if (i.b === RUN) dest = { x: i.ax, y: i.ay };
      if (dest && !(u[4] & (F.BUSY | F.SPIN | F.VAULT | F.STUN)) && Sim.runTo(pred, dest, u[7], Sim.DT, latest.w.map(w => ({ x: w[1], y: w[2], r: 0.42 })))) dest = null;
      hist.set(i.s, { ...pred });
    }
    return i;
  }
  let netAcc = 0;
  function stepNet(dt) {
    if (!ws || me < 0 || screen !== 'play' || !latest) return;
    netAcc = Math.min(netAcc + dt, 0.15);
    while (netAcc >= Sim.DT) { netAcc -= Sim.DT; const i = sendInput(), r = v => Math.round(v * 100) / 100; tell({ t: 'i', ...i, ax: r(i.ax), ay: r(i.ay) }); }
  }

  // ---- Drawing ----
  const ctx = cv.getContext('2d'), s0 = { lock: -1 };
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
      // A jump of more than two tiles between updates is a teleport: do not slide across it.
      u: a.u.map((u, i) => { const v = b.u[i], far = Math.hypot(u[0] - v[0], u[1] - v[1]) > 2; return { x: far ? u[0] : mix(u[0], v[0]), y: far ? u[1] : mix(u[1], v[1]), hp: v[2], face: u[3] + Math.atan2(Math.sin(v[3] - u[3]), Math.cos(v[3] - u[3])) * k, fl: v[4], sh: v[5], cd: v[6], vt: mix(u[8], v[8] || (u[8] ? 1 : 0)) }; }),
      p: b.p.map(p => { const o = old.get(p[0]) || p; return { id: p[0], k: p[1], x: mix(o[2], p[2]), y: mix(o[3], p[3]), a: p[4], team: p[5], rr: mix(o[6], p[6]) }; }),
    };
  }

  let vx0 = 0, vy0 = 0, vx1 = 0, vy1 = 0;
  const seen = (x, y, m = 90) => x > vx0 - m && x < vx1 + m && y > vy0 - m && y < vy1 + m * 1.6;
  function sea(t, R) {
    const c = ctx, sx = shake && !calm ? (Math.random() - .5) * shake : 0, sy = shake && !calm ? (Math.random() - .5) * shake : 0, z = cam.z * dpr;
    c.setTransform(dpr, 0, 0, dpr, 0, 0); c.fillStyle = '#14697a'; c.fillRect(0, 0, W, H);
    c.setTransform(z, 0, 0, z, (W / 2 - cam.x * cam.z + sx) * dpr, (H / 2 - cam.y * cam.z + sy) * dpr);
    vx0 = cam.x - W / 2 / cam.z; vy0 = cam.y - H / 2 / cam.z; vx1 = vx0 + W / cam.z; vy1 = vy0 + H / cam.z;
    const swell = () => { c.strokeStyle = '#2b8c99'; c.lineWidth = 3; c.beginPath(); for (let y = Math.floor(vy0 / 46) * 46; y < vy1 + 46; y += 46) for (let x = Math.floor(vx0 / 150) * 150 + (y / 46 % 2 ? 75 : 0); x < vx1 + 150; x += 150) { const o = Math.sin(t + x * .02 + y * .03) * 9; c.moveTo(x + o, y); c.quadraticCurveTo(x + 22 + o, y - 8, x + 46 + o, y); } c.stroke(); };
    swell();
    Art.ground(c, vx0, vy0, vx1, vy1);
    // Is any corner of the screen past the waterline? If not there is no sea to draw.
    const far = Math.max(...[[vx0, vy0], [vx1, vy0], [vx0, vy1], [vx1, vy1]].map(p => Math.hypot(...uniso(...p))));
    if (far < R - 1.5) return;
    const N = 360, edge = (r, w) => { for (let i = 0; i <= N; i++) { const a = i / N * TAU, q = Math.max(0, r + Math.sin(a * 40 + t * 1.6) * w + Math.sin(a * 23 - t) * w); c[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q * Math.SQRT2 * TW, Math.sin(a) * q * Math.SQRT2 * TH); } c.closePath(); };
    c.beginPath(); c.rect(vx0 - 50, vy0 - 50, vx1 - vx0 + 100, vy1 - vy0 + 100); edge(R + .35, .14); c.fillStyle = '#14697ab8'; c.fill('evenodd');
    c.lineJoin = 'round';
    for (const [o, col, w] of [[1.3, '#f2fbf855', 3], [.8, '#f2fbf888', 4], [.35, '#f2fbf8', 7]]) { c.beginPath(); edge(R + o + Math.sin(t * 1.3 + o * 3) * .12, .14); c.strokeStyle = col; c.lineWidth = w; c.stroke(); }
  }

  function unit(u, i, t, now) {
    const c = ctx, r = roster[i], an = anim[i]; let [x, y] = iso(u.x, u.y);
    const locked = s0.lock === i;
    if (locked || hover === i) { c.save(); c.translate(x, y); c.scale(1, .5); c.rotate(locked ? t * 2.5 : Math.PI / 4); c.strokeStyle = '#fff'; c.lineWidth = locked ? 7 : 4; for (let k = 0; k < 4; k++) { c.beginPath(); c.arc(0, 0, locked ? 36 : 33, k * TAU / 4, k * TAU / 4 + 1); c.stroke(); } c.restore(); }
    const dx = u.x - an.x, dy = u.y - an.y; an.x = u.x; an.y = u.y;
    an.move = an.move * .8 + (Math.hypot(dx, dy) > 0.012 ? .2 : 0);
    const col = TEAM[r.team], fl = u.fl;
    Art.oval(c, x, y, 21, 10.5, '#4a22304d'); c.lineWidth = i === me ? 4 : 2.5; Art.oval(c, x, y, 21, 10.5, null, i === me ? '#fff' : col);
    if (i === me) { c.lineWidth = 3; Art.oval(c, x, y, 25, 12.5, null, col); const q = Math.atan2(Math.sin(u.face + Math.PI / 4) * .5, Math.cos(u.face + Math.PI / 4)); Art.poly(c, [[x + Math.cos(q) * 42, y + Math.sin(q) * 34], [x + Math.cos(q + .25) * 31, y + Math.sin(q + .25) * 22], [x + Math.cos(q - .25) * 31, y + Math.sin(q - .25) * 22]], '#fff'); }
    if (fl & F.SQUALL) for (let k = 0; k < 9; k++) { const a = t * 5 + k * TAU / 9, q = 4 * (.55 + .45 * ((k * 7) % 5) / 4); c.beginPath(); c.ellipse(x, y - 8 - k * 3, q * TW * 1.41, q * TH * 1.41, 0, a, a + .9); c.strokeStyle = k % 2 ? '#ffffffcc' : '#8fdfe4cc'; c.lineWidth = 4; c.stroke(); }
    if (fl & F.VAULT) y -= Math.sin(u.vt * Math.PI) * 90;
    if (fl & F.SPIN) { c.beginPath(); c.ellipse(x, y - 24, 66, 33, 0, t * 17, t * 17 + 4); c.strokeStyle = '#fff8'; c.lineWidth = 7; c.stroke(); }
    const sa = Math.atan2(Math.sin(u.face + Math.PI / 4), Math.cos(u.face + Math.PI / 4)), sw = (now - an.swing) / .22;
    c.save();
    if (now - an.flash < .09) c.filter = 'brightness(1.7)';
    if (fl & F.WET) { c.beginPath(); c.rect(x - 90, y - 170, 180, 162); c.clip(); y += 5; }
    Art.fighter(c, r.cls, x, y, { t: t + i, move: an.move > .3 && !(fl & F.STUN), face: sa, spin: !!(fl & F.SPIN), swing: sw < 1 ? sw : 0, team: r.team });
    c.restore();
    if (fl & F.WET) { c.lineWidth = 2.5; Art.oval(c, x, y - 11, 19, 7, null, '#f2fbf8'); }
    if (fl & F.STUN) for (let k = 0; k < 6; k++) { const a = k / 6 * TAU; Art.line(c, [[x + Math.cos(a) * 20, y + Math.sin(a) * 10], [x + Math.cos(a) * 9, y - 17]], '#aef0ff', 3); }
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
    else if (f.k === 'boom') { const col = { land: '#fbe6d2', lamp: '#aef0ff' }[f.kind]; c.globalAlpha *= .5; Art.oval(c, x, y, f.r * 1.41 * TW * Math.min(1, k * 2.5), f.r * 1.41 * TH * Math.min(1, k * 2.5), col); c.globalAlpha = 1 - k; ring(f.r * Math.min(1, k * 2), '#fff', 5); for (let i = 0; i < 9; i++) { const a = i * .7, q = f.r * k * 40; Art.poly(c, [[x + Math.cos(a) * q, y - 10 + Math.sin(a) * q * .5 - Math.sin(k * 3) * 40], [x + Math.cos(a) * q + 7, y - 4 + Math.sin(a) * q * .5 - Math.sin(k * 3) * 40], [x + Math.cos(a) * q - 4, y + Math.sin(a) * q * .5 - Math.sin(k * 3) * 40]], col); } }
    else if (f.k === 'zap') { const [X, Y] = iso(f.x1, f.y1), p = []; for (let i = 0; i <= 6; i++) p.push([x + (X - x) * i / 6 + (i % 6 ? Math.random() * 16 - 8 : 0), y - 22 + (Y - y - 8) * i / 6 + (i % 6 ? Math.random() * 16 - 8 : 0)]); Art.line(c, p, '#7be3ff', 7); Art.line(c, p, '#fff', 2.5); }
    else if (f.k === 'puff') { for (let i = 0; i < 5; i++) Art.oval(c, x + Math.cos(i * 1.3) * 18 * k, y - 22 + Math.sin(i * 1.3) * 12 * k, 5 * (1 - k), 5 * (1 - k), '#fbe6d2'); }
    else if (f.k === 'splash') { for (let i = 0; i < 12; i++) { const a = i * .52, q = 46 * k; Art.oval(c, x + Math.cos(a) * q, y - 24 + Math.sin(a) * q * .5 - Math.sin(k * 3) * 30, 6 * (1 - k), 6 * (1 - k), '#f2fbf8'); } }
    else if (f.k === 'tele') { const h = 96 * (f.in ? 1 : 1 - k), w = 24 * (1 - k); Art.oval(c, x, y, 30 * (1 - k) + 6, 15 * (1 - k) + 3, '#bff5ff99', TEAM[f.team]); const g = c.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, '#bff5ff00'); g.addColorStop(1, '#eaffff'); c.fillStyle = g; c.fillRect(x - w / 2, y - h, w, h); for (let i = 0; i < 6; i++) Art.oval(c, x + Math.cos(i * 1.05) * 26 * (f.in ? 1 - k : k), y - 20 - k * 40 + Math.sin(i * 2.1) * 12, 3, 3, '#fff'); }
    c.globalAlpha = 1;
  }

  function draw(now) {
    const t = now, s = between(now), R = Sim.tideRadius(s.k);
    s0.lock = hold && !hold.up ? latest?.u[me]?.[9] ?? -1 : -1;
    if (me >= 0 && pred && s.u[me]?.fl & F.ALIVE) {
      const u = s.u[me], srv = latest.u[me];
      if (!(srv[4] & (F.VAULT | F.SPIN)) && !(u.fl & (F.VAULT | F.SPIN))) {
        // Inputs step 30 times a second; glide between them, but never across a teleport.
        if (!shown || Math.hypot(pred.x - shown.x, pred.y - shown.y) > 1.5) shown = { ...pred };
        const q = Math.min(1, frame * 24); shown.x += (pred.x - shown.x) * q; shown.y += (pred.y - shown.y) * q; u.x = shown.x; u.y = shown.y;
        if (dest) u.face = Math.atan2(dest.y - u.y, dest.x - u.x); else u.face = srv[3];
      } else shown = { x: u.x, y: u.y };
    }
    // Camera: locked to you, so the mouse always points where you expect. Once you are down it follows a living crewmate.
    cam.z = Math.max(.6, Math.min(1.35, Math.sqrt(W * H) / 1000));
    let f = s.u[me], own = f && f.fl & F.ALIVE;
    if (!own) { const team = me >= 0 ? roster[me].team : -1; let l = s.u.filter((u, i) => u.fl & F.ALIVE && roster[i].team === team); if (!l.length) l = s.u.filter(u => u.fl & F.ALIVE); f = l[watch % (l.length || 1)]; }
    if (f) { let [tx, ty] = iso(f.x, f.y); ty -= 14; const e = own || Math.hypot(tx - cam.x, ty - cam.y) > 1200 ? 1 : Math.min(1, frame * (demo ? 2 : 10)); cam.x += (tx - cam.x) * e; cam.y += (ty - cam.y) * e; }
    [cam.wx, cam.wy] = uniso(cam.x, cam.y); shake = Math.max(0, shake - frame * 30);

    sea(t, R);
    fx = fx.filter(q => now - q.t0 < q.d);
    const vis = fx.filter(q => seen(...iso(q.x, q.y), 260));
    for (const q of vis) if (q.k === 'dead') { const [x, y] = iso(q.x, q.y), c = ctx; Art.oval(c, x, y, 17, 8, '#8d4a4588'); Art.line(c, [[x, y], [x, y - 44]], '#4b3a34', 4); c.lineWidth = 1.5; Art.poly(c, [[x + 1, y - 44], [x + 24 + Math.sin(t * 4) * 3, y - 37], [x + 1, y - 29]], TEAM[q.team], Art.INK); }
    for (const [, x, y, team, age] of s.f) { const [a, b] = iso(x, y); if (seen(a, b)) Art.puddle(ctx, a, b, team, age, t); }
    if (own && dest && !hold) { const [a, b] = iso(dest.x, dest.y), q = 1 + Math.sin(t * 9) * .15; ctx.lineWidth = 2.5; Art.oval(ctx, a, b, 12 * q, 6 * q, null, '#fffc'); }
    const list = [], put = (x, y, fn) => { const [a, b] = iso(x, y); if (seen(a, b)) list.push([x + y, fn, a, b]); };
    drawn = []; s.u.forEach((u, i) => { if (!(u.fl & F.ALIVE)) return; const [a, b] = iso(u.x, u.y); if (seen(a, b, 40)) drawn.push({ i, a, b, x: (a - cam.x) * cam.z + W / 2, y: (b - cam.y) * cam.z + H / 2 }); });
    hover = own && !touch ? pick() : -1;
    const [wx, wy] = uniso(cam.x, cam.y);
    for (const o of Sim.rocksNear(wx, wy, Math.hypot(W, H * 2) / cam.z / 2 / 45 + 4)) put(o.x, o.y, (x, y) => {
      ctx.globalAlpha = drawn.some(u => u.b < y && u.b > y - (o.kind === 1 ? 45 : 100) && Math.abs(u.a - x) < o.r * 50) ? .45 : 1; Art.rock(ctx, x, y, o.r, Math.abs(Math.round(o.x * 31 + o.y * 17)), o.kind); ctx.globalAlpha = 1;
    });
    for (const w of s.w) put(w[1], w[2], (x, y) => Art.rib(ctx, x, y, w[3], w[0]));
    for (const l of s.l) put(l[1], l[2], (x, y) => Art.lamp(ctx, x, y, l[3], t, l[0]));
    for (const p of s.p) if (p.k === 'wave') Art.wave(ctx, p, t, seen); else put(p.x, p.y, () => Art.shot(ctx, p, t));
    s.u.forEach((u, i) => { if (u.fl & F.ALIVE) put(u.x, u.y, () => unit(u, i, t, now)); });
    list.sort((a, b) => a[0] - b[0]).forEach(q => q[1](q[2], q[3]));
    for (const q of vis) if (q.k !== 'dead') effect(q, now);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (demo) { ctx.fillStyle = '#0c3b4a55'; ctx.fillRect(0, 0, W, H); } else hud(s, R);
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
    $('#bars').hidden = me < 0; buildSkills();
  }
  function buildSkills() {
    const box = $('#skills'); box.textContent = ''; if (me < 0) return;
    CLASSES[roster[me].cls].skills.forEach((k, i) => {
      const w = document.createElement('div'), b = document.createElement('button'), caps = document.createElement('div'), tag = document.createElement('div');
      b.className = 'skill'; b.title = `${k.text} Left or right click here to put it on that button.`; b.tabIndex = -1;
      b.innerHTML = '<span></span><i></i><u></u>'; b.children[0].textContent = k.name;
      b.addEventListener('pointerdown', e => {
        e.preventDefault();
        if (e.pointerType === 'mouse') { if (e.button === 0) choose('left', i); if (e.button === 2) choose('right', i); return; }
        b.setPointerCapture(e.pointerId); if (!pred) return;
        // Touch: hold a skill to lock the nearest enemy. Teleport goes toward the last place you tapped.
        const [mx, my] = mouseWorld(), a = Math.atan2(my - pred.y, mx - pred.x), tg = i ? nearestFoe() : -1;
        startCast('touch' + i, i, tg, tg < 0 ? [pred.x + Math.cos(a) * 11, pred.y + Math.sin(a) * 11] : null);
      });
      for (const n of ['pointerup', 'pointercancel']) b.addEventListener(n, () => letGo('touch' + i));
      caps.className = 'caps';
      for (const side of SIDES) { const c = document.createElement('button'); c.className = 'cap'; c.tabIndex = -1; c.textContent = keyName(keys[side][i]) || '–'; c.title = `Puts ${k.name} on the ${side} button. Click, then press a new key.`; c.onclick = () => { for (const o of document.querySelectorAll('.cap.wait')) { o.classList.remove('wait'); } binding = { side, i }; c.classList.add('wait'); c.textContent = 'key?'; }; caps.append(c); }
      tag.className = 'tag'; w.append(tag, b, caps); box.append(w);
    });
  }
  const text = (el, v) => { if (el.textContent !== v) el.textContent = v; };
  function hud(s, R) {
    const { start, end } = Sim.TIDE, k = s.k, m = v => `${Math.floor(v / 60)}:${String(Math.floor(v % 60)).padStart(2, '0')}`;
    text($('#clock b'), k < start ? m(Math.max(0, Math.min(start, start - k))) : k < end ? m(end - k) : '0:00'); text($('#clock span'), k < start ? 'until the tide' : k < end ? 'tide rising' : 'high tide');
    s.u.forEach((u, i) => { const d = $('#mate' + i); if (!d) return; d.classList.toggle('dead', !(u.fl & F.ALIVE)); d.children[1].style.transform = `scaleX(${u.hp / roster[i].max})`; });
    map(s, R);
    const u = s.u[me], alive = u && u.fl & F.ALIVE;
    text($('#banner'), !s.u.length || !$('#result').hidden ? '' : took && performance.now() < took.until ? took.text : k < 0 ? `${Math.ceil(-k)}` : k < 1 ? 'Fight' : me < 0 ? 'Watching this one' : !alive ? '' : u.fl & F.WET ? 'Get out of the water' : k > 1 && k < 4 ? `${CREWS[1 - roster[me].team]} is far to the ${roster[me].team ? 'left' : 'right'}` : k > start - 5 && k < start + 2 ? 'The tide is rising' : '');
    const look = s0.lock >= 0 ? s0.lock : hover, tp = $('#target'); tp.hidden = look < 0 || !s.u[look];
    if (!tp.hidden) { tp.classList.toggle('locked', s0.lock >= 0); text(tp.children[0], `${s0.lock >= 0 ? 'Locked: ' : ''}${roster[look].name}, ${CLASSES[roster[look].cls].name}`); tp.children[1].children[0].style.transform = `scaleX(${s.u[look].hp / roster[look].max})`; }
    if (!u) return;
    const hp = $('#bars').children[0]; hp.children[0].style.transform = `scaleX(${u.hp / roster[me].max})`; hp.children[1].style.transform = `scaleX(${Math.min(1, u.sh / roster[me].max)})`;
    text(hp.children[2], alive ? `${u.hp}${u.sh ? ' + ' + u.sh : ''}` : touch ? 'You are down' : 'You are down. Click to follow another crewmate');
    const sl = mySlots();
    CLASSES[roster[me].cls].skills.forEach((q, i) => {
      const [tag, b] = $('#skills').children[i].children, c = u.cd[i], l = sl.left === i, r = sl.right === i; b.classList.toggle('l', l && !touch); b.classList.toggle('r', r && !touch);
      text(tag, l && r ? 'Both buttons' : l ? 'Shift + left' : r ? 'Right click' : ''); b.children[1].style.transform = `scaleY(${alive ? (q.cd ? c / q.cd : 0) : 1})`; text(b.children[2], c >= 1 ? String(Math.ceil(c)) : '');
    });
  }
  // Island map. Crewmates always show; enemies only while one of your crew is near enough to see them.
  const mc = $('#map'), mx = mc.getContext('2d');
  function map(s, R) {
    const w = mc.clientWidth, h = mc.clientHeight; if (mc.width !== Math.round(w * dpr) || mc.height !== Math.round(h * dpr)) { mc.width = Math.round(w * dpr); mc.height = Math.round(h * dpr); }
    mx.setTransform(dpr, 0, 0, dpr, 0, 0); mx.clearRect(0, 0, w, h);
    const k = (w / 2 - 3) / (Sim.ARENA * Math.SQRT2 * TW), at = (x, y) => { const p = iso(x, y); return [w / 2 + p[0] * k, h / 2 + p[1] * k]; }, el = r => [w / 2, h / 2, r * Math.SQRT2 * TW * k, r * Math.SQRT2 * TH * k];
    mx.lineWidth = 2; Art.oval(mx, ...el(Sim.ARENA), '#14697ae6', '#0c3b4a'); Art.oval(mx, ...el(R), '#eca47ce6', '#f2fbf8'); if (R > Sim.TIDE.min + 1) { mx.setLineDash([3, 3]); mx.lineWidth = 1.5; Art.oval(mx, ...el(Sim.TIDE.min), null, '#fff'); mx.setLineDash([]); }
    const mine = me >= 0 ? roster[me].team : -1;
    s.u.forEach((u, i) => {
      if (!(u.fl & F.ALIVE)) return; const t = roster[i].team;
      if (mine >= 0 && t !== mine && !s.u.some((v, j) => roster[j].team === mine && v.fl & F.ALIVE && Math.hypot(v.x - u.x, v.y - u.y) < Sim.SIGHT)) return;
      mx.lineWidth = 1.5; Art.oval(mx, ...at(u.x, u.y), i === me ? 5 : 4, i === me ? 5 : 4, i === me ? '#fff' : TEAM[t], '#12242b');
    });
    const c = at(...uniso(cam.x, cam.y)); mx.strokeStyle = '#12242b99'; mx.lineWidth = 1; mx.strokeRect(c[0] - W / cam.z / 2 * k, c[1] - H / cam.z / 2 * k, W / cam.z * k, H / cam.z * k);
  }

  // ---- Screens ----
  const myName = () => $('#name').value.trim().slice(0, 14) || 'Castaway';
  function show(s) { screen = s; $('#menu').hidden = s !== 'menu'; $('#lobby').hidden = s !== 'lobby'; $('#hud').hidden = s !== 'play'; if (s !== 'play') $('#result').hidden = true; document.body.classList.toggle('play', s === 'play'); hold = null; running = runTap = false; binding = null; }
  function toMenu(note = '') { if (ws) { ws.onclose = null; ws.close(); ws = null; } $('#note').textContent = note; startLocal(true); show('menu'); pickClass(cls); }
  function pickClass(id) {
    cls = id; store.set('lt-cls', id); const c = CLASSES[id];
    for (const b of $('#classes').children) { const on = b.dataset.cls === id; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; }
    const intro = document.createElement('p'); intro.textContent = c.blurb;
    const how = document.createElement('p'); how.className = 'how'; how.textContent = touch ? 'Tap or drag to run. Hold a skill to lock the nearest enemy. Teleport takes you toward your last tap.' : 'Left click runs. Shift + left click and right click each use one skill; hotkeys swap which. Press a skill on an enemy and hold to stay locked on. You cannot run or teleport until you let go.';
    $('#detail').replaceChildren(intro, ...c.skills.map((k, i) => { const p = document.createElement('p'), b = document.createElement('b'); b.textContent = k.name + ' '; if (!touch) { const key = document.createElement('kbd'); key.textContent = keyName(keys.right[i]) || '–'; p.append(key); } p.append(b, k.text); return p; }), how);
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

  // The game server marks the page it serves. A copy hosted anywhere else is practice only.
  online = 'online' in document.documentElement.dataset;
  for (const e of document.querySelectorAll('.net')) e.hidden = !online;
  const idleNote = online ? '' : 'This copy is practice only. Online matches need the game server.';

  // ---- Main loop ----
  let last = performance.now(), frame = 0.016;
  function loop(ms) { frame = Math.min(.1, Math.max(0, (ms - last) / 1000)); last = ms; stepLocal(frame); stepNet(frame); draw(performance.now() / 1000); requestAnimationFrame(loop); }
  setTouch(touch); toMenu(idleNote); portraits(); addEventListener('resize', portraits);
  window.lastTide = { get state() { return { screen, me, pred, latest, roster, online, cam, demo, drawn, hold, slots, W, H }; } };
  requestAnimationFrame(loop);
}
