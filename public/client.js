// Input, prediction, menus and the 2D overlay (names, numbers, HUD). scene.js draws the world underneath.
import { createScene, TW, TH, TEAM, iso, uniso } from './scene.js';
{
  const Sim = globalThis.Sim, TAU = Math.PI * 2, $ = s => document.querySelector(s), { F, RUN, CAST, CLASSES, CLASS_IDS } = Sim;
  let world; try { world = createScene($('#game')); } catch (e) { $('#note').textContent = 'This game needs 3D graphics (WebGL), and this browser has it turned off or missing.'; throw e; }
  const CREWS = ['Harbour crew', 'Reef crew'], NEUTRAL = ['#b9a77c', '#8f9aa6'];
  const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } } };
  // A random tag for this browser, so the server can tell a late arrival from someone who already died.
  const glide = { x: 0, y: 0 };
  let myId = store.get('lt-id'); if (!myId) { myId = [...crypto.getRandomValues(new Uint8Array(12))].map(b => b.toString(16).padStart(2, '0')).join(''); store.set('lt-id', myId); }
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let touch = matchMedia('(pointer: coarse)').matches;
  const setTouch = on => { touch = on; document.body.classList.toggle('touch', on); };

  // ---- State ----
  if (store.get('lt-cls') === 'kite') store.set('lt-cls', 'sea');
  let cls = CLASS_IDS.includes(store.get('lt-cls')) ? store.get('lt-cls') : 'mill';
  let screen = 'menu', roster = [], me = -1, snaps = [], fx = [], anim = [], shake = 0, delay = 0.05;
  let local = null, demo = false, ws = null, seq = 0, pred = null, ghost = null, log = [], latest = null, online = false, watch = 0, drawn = [], petsDrawn = [], took = null, trust = 0, waiting = [], wins = [0, 0], goal = 5, round = 1, next = 0, wonLast = -1;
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
  // Music plays on the main menu only. Browsers stay silent until the first click or key, so it starts then at the latest.
  const song = new Audio(); song.loop = true; song.preload = 'none'; song.src = 'menu.mp3'; let fade = 0;
  function music() {
    const on = screen === 'menu' && !muted && !document.hidden; clearInterval(fade);
    if (on && song.paused) { song.volume = 0; song.play().catch(() => {}); }
    if (muted) return song.pause();
    let t = performance.now(); fade = setInterval(() => { const n = performance.now(), v = song.volume + (n - t) * (on ? .0003 : -.001); t = n; song.volume = Math.min(.3, Math.max(0, v)); if (on ? v >= .3 : v <= 0) { clearInterval(fade); if (!on) song.pause(); } }, 50);
  }
  for (const e of ['pointerup', 'keyup', 'visibilitychange']) document.addEventListener(e, () => { if (e[0] === 'v' || song.paused) music(); });
  addEventListener('pointerdown', () => { if (!ac && window.AudioContext) { try { ac = new AudioContext(); } catch { /* no sound */ } } ac?.resume?.(); });

  // Colours follow you, not the crew: your side is always blue, the enemy always red.
  const side = t => (me >= 0 && roster[me].team === 1 ? 1 - t : t);

  // ---- Match plumbing ----
  function begin(r, you) {
    roster = r; me = you; snaps = []; fx = []; log = []; pred = null; latest = null; seq = 0; watch = 0; took = null; hold = null; clock = null; glide.x = glide.y = 0; trust = 0; waiting = []; next = 0;
    ghost = new Sim.Match(r); ghost.ghost = true; press = 0; running = false;
    anim = r.map(() => ({ swing: -9, cast: -9 })); world.reset(r.map(q => ({ ...q, team: side(q.team) })));
    $('#feed').textContent = ''; $('#result').hidden = true;
    if (!demo) { buildHud(); show('play'); }
  }
  function startLocal(isDemo) {
    demo = isDemo;
    const people = isDemo ? [] : [{ name: myName(), cls, team: 0 }];
    local = { m: new Sim.Match(Sim.fillRoster(people), Math.random, isDemo ? 7 : undefined), acc: 0, n: 0, done: false };
    if (isDemo) local.m.t = -0.5;
    wins = [0, 0]; round = 1; goal = Sim.WIN_AT; begin(local.m.roster(), isDemo ? -1 : 0);
  }
  function nextRound() { round++; local = { m: new Sim.Match(roster.map(q => ({ name: q.name, cls: q.cls, team: q.team, bot: q.bot })), Math.random), acc: 0, n: 0, done: false }; begin(local.m.roster(), 0); }
  function stepLocal(dt) {
    if (!local) return;
    local.acc = Math.min(local.acc + dt, 0.2);
    while (local && local.acc >= Sim.DT) {
      local.acc -= Sim.DT;
      const m = local.m;
      if (me >= 0) { const i = sendInput(); m.setInput(m.units[me], i); local.ack = i.s; }
      m.step(); const s = m.snapshot(); if (me >= 0 && m.units[me].alive) s.me = m.own(m.units[me]); take(s, local.ack || 0);
      if (m.over && !local.done) { local.done = true; const w = m.winner; if (demo) setTimeout(() => demo && startLocal(true), 3500); else { if (w >= 0) wins[w]++; const final = Math.max(...wins) >= goal; finish({ winner: w, stats: m.stats(), wins, final, wait: 5 }); if (!final) { const l = local; setTimeout(() => local === l && nextRound(), 5000); } } }
    }
  }
  // Other fighters are drawn a moment in the past so they move evenly. How far depends on how steady the connection is.
  let clock = null;
  function keepTime(s, now) {
    const o = now - s.k; clock ??= { seen: [], base: o }; clock.seen.push(o); if (clock.seen.length > 90) clock.seen.shift();
    const sorted = [...clock.seen].sort((a, b) => a - b), base = sorted[0], late = sorted[Math.floor(sorted.length * .95)] - base;
    clock.base += (base - clock.base) * (Math.abs(base - clock.base) > .5 ? 1 : .1); delay += (Math.min(.2, .045 + late) - delay) * .1;
  }
  function take(s, ack) {
    s.at = s.k; keepTime(s, performance.now() / 1000); snaps.push(s); if (snaps.length > 40) snaps.shift();
    latest = s;
    for (const e of s.ev) if (!mineAlready(e)) { if (aboutMe(e)) event(e, s); else waiting.push([s.k, e, s]); }
    if (!s.me) { pred = null; return; }
    // Start from the server's answer, then replay every input it has not seen yet. Any difference is eased out, not snapped.
    const old = pred && { x: pred.x, y: pred.y }; log = log.filter(i => i.s > ack); ghost.adopt(s, me); for (const i of log) ghost.foresee(me, i);
    const u = ghost.units[me];
    if (!old) pred = { x: u.x, y: u.y, px: u.x, py: u.y, ex: 0, ey: 0 };
    else { const dx = u.x - old.x, dy = u.y - old.y; pred.x = u.x; pred.y = u.y; pred.px += dx; pred.py += dy; pred.ex -= dx; pred.ey -= dy; 
      // Hit in the middle of a teleport? The server lets go a moment later than we guessed. Stay where you landed until it has.
      if (Math.hypot(dx, dy) > 2.5) trust = Math.hypot(pred.ex, pred.ey) > 2.5 ? performance.now() + 400 : 0; }
  }
  // Our own casts and landings were already shown the instant we made them.
  const mineAlready = e => pred && (e[0] === 'cast' && e[1] === me || e[0] === 'tele' && e[5] === me || e[0] === 'boom' && e[5] === me);
  // What happens to you shows at once; the rest waits until the others are drawn as they were at that moment.
  const aboutMe = e => me >= 0 && (e[0] === 'hit' && e[4] === me || e[0] === 'stun' && e[1] === me || e[0] === 'kill' && e[2] === me);
  function finish(end) {
    const { winner, stats } = end, mine = me >= 0 ? roster[me].team : -1; wins = end.wins; wonLast = winner; beep(winner === mine ? 330 : 220, winner === mine ? 880 : 90, 0.9, 'triangle', 0.12);
    if (!end.final) { next = performance.now() + end.wait * 1000; return; }
    setTimeout(() => {
      if (screen !== 'play') return;
      $('#result').hidden = false;
      $('#result h2').textContent = winner < 0 ? 'The sea takes everyone' : mine < 0 ? CREWS[winner] + ' wins' : winner === mine ? 'Your crew wins the match' : 'Your crew is lost';
      $('#result p').textContent = `${wins[Math.max(mine, 0)]} – ${wins[1 - Math.max(mine, 0)]}. Kills and damage below are from the last round.${ws ? ' Back to the lobby in a few seconds.' : ''}`;
      const tb = $('#result tbody'); tb.textContent = '';
      roster.map((r, i) => [r, stats[i]]).sort((a, b) => b[1].dealt - a[1].dealt).forEach(([r, s]) => {
        const tr = tb.insertRow(); tr.dataset.team = side(r.team);
        for (const v of [`${r.name}, ${CLASSES[r.cls].name}`, s.kills, s.dealt]) tr.insertCell().textContent = v;
      });
      $('#again').hidden = !!ws; $('#back').textContent = ws ? 'Leave room' : 'Back to menu';
    }, 1400);
  }
  function note(msg) { const p = document.createElement('div'); p.textContent = msg; $('#feed').append(p); while ($('#feed').children.length > 5) $('#feed').firstChild.remove(); setTimeout(() => p.remove(), 7000); }
  function event(e, s) {
    world.event(e, s);
    const now = performance.now() / 1000, add = o => fx.push({ t0: now, ...o });
    const loud = (x, y) => Math.max(0.15, 1 - Math.hypot(x - cam.wx, y - cam.wy) / 16) || 0.4;
    if (e[0] === 'phit') { const [, x, y, amt, by] = e; if (by === me) { add({ k: 'num', x, y, v: Math.round(amt), d: .6, col: '#a9c4c8', o: Math.random() * 20 - 10 }); beep(420, 240, 0.07, 'triangle', 0.04); } }
    else if (e[0] === 'hit') {
      const [, x, y, amt, who, by] = e;
      if (demo || by === me || who === me || me < 0) add({ k: 'num', x, y, v: Math.round(amt), d: 0.8, col: who === me ? '#ff5a4c' : '#efe6d2', o: Math.random() * 20 - 10 });
      if (who === me) { shake = Math.min(8, shake + amt / 25); beep(160, 70, 0.12, 'square', 0.05); } else if (by === me) beep(520, 300, 0.07, 'triangle', 0.05);
    } else if (e[0] === 'cast') {
      const [, u, slot] = e, id = CLASSES[roster[u].cls].skills[slot].id, p = s.u[u], v = loud(p[0], p[1]) * 0.07, at = { x: p[0], y: p[1], a: p[3] };
      if (id === 'slice') anim[u].swing = now; else if (id !== 'whirl' && id !== 'vault') { anim[u].cast = now; anim[u].tele = id === 'tele'; }
      const snd = { whirl: [220, 620, .18, 1], vault: [180, 60, .35, 0], slice: [700, 90, .5, 1], lamp: [500, 1000, .16, 0], puddle: [900, 160, .28, 1], spout: [260, 800, .4, 1], storm: [120, 700, 1, 1], tusk: [340, 90, .2, 0], wave: [1800, 300, .5, 1], ammo: [90, 160, .5, 0], levi: [50, 130, 1.1, 0], geyser: [90, 300, .4, 1], bomb: [300, 500, .3, 1] }[id];
      if (snd) beep(snd[0], snd[1], snd[2], 'triangle', v, !!snd[3]);
    } else if (e[0] === 'tele') {
      const [, , , x1, y1] = e; beep(900, 140, 0.2, 'sine', 0.06 * loud(x1, y1)); beep(2400, 400, 0.18, 'sine', 0.05 * loud(x1, y1), true);
    } else if (e[0] === 'stun') { const p = s.u[e[1]]; add({ k: 'num', x: p[0], y: p[1], v: 'stunned', d: 0.8, col: '#8ff0ff', o: 0 }); beep(1200, 200, 0.25, 'sawtooth', 0.04 * loud(p[0], p[1]));
    } else if (e[0] === 'burst') { const v = loud(e[2], e[3]); if (e[1] !== 'puddle') shake = Math.min(8, shake + v * 4); beep(...({ puddle: [1400, 200, .25, 'sawtooth', .05 * v], geyser: [120, 1500, .6, 'sine', .14 * v, true], bomb: [500, 60, .45, 'sine', .16 * v, true] })[e[1]]); }
    else if (e[0] === 'boom') { shake = Math.min(8, shake + loud(e[2], e[3]) * 3); beep(260, 50, 0.35, 'sine', 0.13 * loud(e[2], e[3]), true); }
    else if (e[0] === 'zap') { add({ k: 'zap', x: e[1], y: e[2], x1: e[3], y1: e[4], d: 0.16, foe: side(e[5]) }); beep(1800, 500, 0.08, 'sawtooth', 0.025 * loud(e[1], e[2])); }
    else if (e[0] === 'block') { add({ k: 'num', x: e[1], y: e[2], v: 'blocked', d: 0.6, col: '#cbd6dc', o: 0 }); beep(260, 120, 0.1, 'square', 0.04 * loud(e[1], e[2])); }
    else if (e[0] === 'pet' && e[3]) { shake = Math.min(8, shake + loud(e[1], e[2]) * 2); beep(130, 40, 0.35, 'sine', 0.1 * loud(e[1], e[2]), true); }
    else if (e[0] === 'kill') {
      const [, by, who, x, y] = e; shake = Math.min(8, shake + loud(x, y) * 5); beep(700, 90, 0.4, 'sine', 0.16 * loud(x, y), true); beep(120, 35, 0.7, 'sawtooth', 0.07 * loud(x, y));
      note(by >= 0 ? `${roster[by].name} butchered ${roster[who].name}` : `The tide took ${roster[who].name}`);
    }
  }

  // ---- Online ----
  function connect(msg) {
    $('#note').textContent = 'Connecting…';
    if (ws) { ws.onclose = null; ws.close(); }
    ws = new WebSocket(location.origin.replace(/^http/, 'ws'));
    ws.onopen = () => ws.send(JSON.stringify({ t: 'join', id: myId, name: myName(), cls, v: Sim.PROTO, ...msg }));
    ws.onclose = () => { ws = null; toMenu('Lost the connection to the server.'); };
    ws.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.t === 's') take(m, m.ack);
      else if (m.t === 'begin') { local = null; demo = false; wins = m.wins; goal = m.goal; round = m.round; begin(m.roster, m.you); delay = 0.09; if (m.was) { took = { text: `You took over ${m.was}, a ${CLASSES[m.roster[m.you].cls].name}`, until: performance.now() + 4000 }; } }
      else if (m.t === 'roster') { roster = m.roster; roster.forEach((r, i) => { const d = $('#mate' + i); if (d) { d.children[2].textContent = r.name; d.title = `${r.name}, ${CLASSES[r.cls].name}`; } }); note(`${roster[m.joined].name} joined the fight`); }
      else if (m.t === 'end') finish(m);
      else if (m.t === 'err') { const s = ws; s.onclose = null; s.close(); ws = null; toMenu(m.m); }
      else if (m.t === 'room') lobby(m);
    };
  }
  function lobby(m) {
    if (m.phase !== 'lobby') return;
    if (screen !== 'lobby') { $('#note').textContent = ''; $('#result').hidden = true; if (!demo) startLocal(true); show('lobby'); }
    const mine = m.members.find(p => p.you), host = m.members[0].you; cls = mine.cls;
    $('#lobbyTitle').textContent = m.pub ? 'Gathering crews' : `Room ${m.code}`;
    const ready = m.members.filter(p => p.ready).length, of = `${ready} of ${m.members.length} ready.`;
    $('#lobbyWait').textContent = (m.go ? `Everyone is ready. Starting in ${m.wait}.` : !m.able ? 'Without bots, both crews need at least one person.' : m.pub ? `${of} Starts when everyone is, or in ${m.wait} for those who are.` : `${of} It starts when everyone is.${host ? ' Share the code first.' : ''}`) + ` First crew to win ${m.goal} rounds takes the match. ${m.bots ? 'Bots fill the empty places.' : 'No bots: only the people here fight.'}`;
    $('#crews').replaceChildren(...[0, 1].map(t => {
      const d = document.createElement('div'), h = document.createElement('b'); d.style.setProperty('--c', NEUTRAL[t]); h.textContent = CREWS[t]; d.append(h);
      const list = m.members.filter(p => p.team === t);
      for (let i = 0; i < 4; i++) { const p = document.createElement('p'), q = list[i]; p.textContent = q ? `${q.name}${q.you ? ' (you)' : ''}, ${CLASSES[q.cls].name}: ${q.ready ? 'ready' : 'not ready'}` : m.bots ? 'Bot' : 'Open place'; if (q?.ready) p.className = 'ready'; if (!q) p.className = 'open'; d.append(p); }
      return d;
    }));
    for (const b of $('#lobbyClasses').children) b.setAttribute('aria-checked', b.dataset.cls === cls);
    const st = $('#start'); st.textContent = mine.ready ? 'Not ready' : 'Ready'; st.onclick = () => tell({ t: 'ready', on: !mine.ready }); st.classList.toggle('big', !mine.ready);
    const bt = $('#bots'); bt.hidden = m.pub || !host; bt.textContent = m.bots ? 'Bots: on' : 'Bots: off'; bt.onclick = () => tell({ t: 'bots', on: !m.bots });
  }
  const tell = o => ws?.readyState === 1 && ws.send(JSON.stringify(o));

  // ---- Input: the mouse does everything, keys only choose which skill each button uses ----
  const SIDES = ['left', 'right'], DEFKEYS = { left: ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6'], right: ['KeyQ', 'KeyW', 'KeyE', 'KeyR', 'KeyA', 'KeyS'] };
  const parse = (k, d) => { try { return JSON.parse(store.get(k)) || d; } catch { return d; } };
  const keys = { left: [...DEFKEYS.left], right: [...DEFKEYS.right] }, slots = {};
  { const k = parse('lt-keys', {}); for (const d of SIDES) if (Array.isArray(k[d]) && k[d].length === 6 && k[d].every(v => typeof v === 'string')) keys[d] = k[d]; }
  { const k = parse('lt-slots2', {}); for (const c of CLASS_IDS) { const n = CLASSES[c].skills.length, ok = v => Number.isInteger(v) && v >= 0 && v < n; slots[c] = { left: ok(k[c]?.left) ? k[c].left : CLASSES[c].left, right: ok(k[c]?.right) ? k[c].right : CLASSES[c].right }; } }
  const keyName = c => c.replace(/^(Digit|Key|Numpad)/, '');
  const mouse = { x: innerWidth / 2 + 60, y: innerHeight / 2 };
  let hold = null, press = 0, running = false, runTap = false, binding = null, hover = -1;

  const mySlots = () => slots[me >= 0 ? roster[me].cls : cls];
  function choose(side, i) { if (me < 0 || i >= CLASSES[roster[me].cls].skills.length) return; mySlots()[side] = i; store.set('lt-slots2', JSON.stringify(slots)); beep(700, 900, 0.05, 'sine', 0.03); }
  // Begin a cast. The target is fixed here until the button comes up; the skill is whatever that button holds right now.
  function startCast(from, tg, touchSkill, at) { if (hold && !hold.up) return; hold = { side: from, n: ++press, sk: touchSkill, tg, at, up: false, sent: false }; }
  const heldSkill = () => (hold.side in keys ? mySlots()[hold.side] : hold.sk);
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
  const cv = $('#over');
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
    if (e.button === 2) startCast('right', pick());
    else if (e.button === 0) { if (e.shiftKey) startCast('left', pick()); else { running = runTap = true; } }
  });
  addEventListener('mouseup', e => { if (e.button === 2) letGo('right'); if (e.button === 0) { letGo('left'); running = false; } });
  cv.addEventListener('pointerdown', e => {
    if (e.pointerType === 'mouse') return;
    lastTouch = performance.now(); if (!touch) { setTouch(true); if (screen === 'play') buildSkills(); }
    mouse.x = e.clientX; mouse.y = e.clientY; if (screen === 'play') { if (pred) running = runTap = true; else watch++; }
  });
  for (const t of ['pointerup', 'pointercancel']) cv.addEventListener(t, e => { if (e.pointerType !== 'mouse') { running = false; lastTouch = performance.now(); } });

  // Aim is measured from where you are, not from the camera, which may still be gliding after you.
  const mouseWorld = () => uniso((mouse.x - W / 2) / cam.z + cam.x - glide.x, (mouse.y - H / 2) / cam.z + cam.y - glide.y);
  // The enemy under the mouse, judged by the body you see and a little forgiving around it.
  function pick() {
    let best = -1, bd = 1;
    for (const d of drawn) {
      if (me < 0 || roster[d.i].team === roster[me].team) continue;
      const q = Math.hypot((mouse.x - d.x) / (42 * cam.z), (mouse.y - (d.y - 48 * cam.z)) / (72 * cam.z));
      if (q < bd) { bd = q; best = d.i; }
    }
    // Enemy sea creatures too; a fighter wins when both are under the mouse.
    for (const d of petsDrawn) { if (!d.p.team) continue; const q = .1 + Math.hypot((mouse.x - d.x) / (56 * cam.z), (mouse.y - (d.y - 100 * cam.z)) / (115 * cam.z)); if (q < bd) { bd = q; best = 8 + d.p.id; } }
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
    const stunned = pred && ghost.units[me].stun > 0;
    if (hold && !(stunned && running)) { hold.was = hold.sent; hold.sent = true; i.b = CAST; i.n = hold.n; i.sk = heldSkill(); i.tg = hold.was ? pick() : hold.tg; if (hold.at) { i.ax = hold.at[0]; i.ay = hold.at[1]; } runTap = false; }
    else if (running || runTap) { i.b = RUN; runTap = false; }
    return i;
  }
  // One input per simulation step: act on it here at once, keep it for replay, and send it.
  function sendInput() {
    const i = { ...readInput(), s: ++seq }, q = v => Math.round(v * 100) / 100; i.ax = q(i.ax); i.ay = q(i.ay);
    if (pred && latest) {
      log.push(i); if (log.length > 90) log.shift();
      const u = ghost.units[me], ev = ghost.foresee(me, i), jumped = ev.some(e => e[0] === 'tele');
      if (jumped) { const fx = pred.x + pred.ex, fy = pred.y + pred.ey, a = iso(fx, fy), b = iso(u.x, u.y); if (Math.hypot(fx - u.x, fy - u.y) < 2.5 && Math.hypot(pred.ex, pred.ey) > 2.5) ev.splice(0, ev.length, ...ev.filter(e => e[0] !== 'tele')); trust = 0; glide.x += a[0] - b[0]; glide.y += a[1] - b[1]; pred.ex = pred.ey = 0; }
      pred.px = jumped ? u.x : pred.x; pred.py = jumped ? u.y : pred.y; pred.x = u.x; pred.y = u.y;
      if (ev.length) { const v = { u: latest.u.map((w, n) => (n === me ? ghost.row(u) : w)) }; for (const e of ev) if (mineAlready(e)) event(e, v); }
    }
    return i;
  }
  let netAcc = 0;
  function stepNet(dt) {
    if (!ws || me < 0 || screen !== 'play' || !latest) return;
    netAcc = Math.min(netAcc + dt, 0.15);
    while (netAcc >= Sim.DT) { netAcc -= Sim.DT; tell({ t: 'i', ...sendInput() }); }
  }

  // ---- Drawing ----
  const ctx = cv.getContext('2d'), s0 = { lock: -1 };
  let W = 0, H = 0, dpr = 1;
  const size = () => { dpr = Math.min(2, devicePixelRatio || 1); W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; world.resize(W, H); };
  addEventListener('resize', size); size();
  const EMPTY = { k: 0, u: [], p: [], l: [], f: [], m: [] };

  function between(now) {
    const t = clock ? now - clock.base - delay : 0; let a = snaps[0], b = a;
    for (const s of snaps) { if (s.at <= t) { a = s; b = s; } else { b = s; break; } }
    while (waiting.length && waiting[0][0] <= t) { const [, e, s] = waiting.shift(); event(e, s); }
    if (!a) return EMPTY;
    const k = b.at > a.at ? Math.max(0, Math.min(1, (t - a.at) / (b.at - a.at))) : 0, mix = (p, q) => p + (q - p) * k;
    const old = new Map(a.p.map(p => [p[0], p])), was = new Map(a.m.map(p => [p[0], p]));
    return {
      k: mix(a.k, b.k), l: b.l.map(l => ({ id: l[0], x: l[1], y: l[2], team: side(l[3]), by: l[4] })), f: b.f.map(p => ({ id: p[0], f: p[1], x: p[2], y: p[3], team: side(p[4]), t: p[5] - (b.k - mix(a.k, b.k)), d: p[6], x0: p[7], y0: p[8] })),
      m: b.m.map(p => { let o = was.get(p[0]) || p; if (Math.hypot(o[2] - p[2], o[3] - p[3]) > 2.5) o = p; return { id: p[0], k: p[1], x: mix(o[2], p[2]), y: mix(o[3], p[3]), team: side(p[4]), hp: p[5], by: p[6] }; }),
      // A jump of more than two tiles between updates is a teleport: do not slide across it.
      u: a.u.map((u, i) => { const v = b.u[i], far = Math.hypot(u[0] - v[0], u[1] - v[1]) > 2.5; return { x: far ? u[0] : mix(u[0], v[0]), y: far ? u[1] : mix(u[1], v[1]), hp: v[2], face: u[3] + Math.atan2(Math.sin(v[3] - u[3]), Math.cos(v[3] - u[3])) * k, fl: v[4], st: v[5], max: roster[i].max, cd: v[6], vt: mix(u[7], v[7] || (u[7] ? 1 : 0)) }; }),
      p: b.p.map(p => { const o = old.get(p[0]) || p; return { id: p[0], k: p[1], x: mix(o[2], p[2]), y: mix(o[3], p[3]), a: p[4], team: side(p[5]), rr: mix(o[6], p[6]) }; }),
    };
  }

  function plate(u, i) {
    const c = ctx, r = roster[i], x = (iso(u.x, u.y)[0] - cam.x) * cam.z + W / 2, y = (iso(u.x, u.y)[1] - cam.y) * cam.z + H / 2 - (122 + (u.fl & F.VAULT ? Math.sin(u.vt * Math.PI) * 100 : 0)) * cam.z, w = i === me ? 64 : 54;
    c.fillStyle = '#000c'; c.fillRect(x - w / 2 - 1, y - 1, w + 2, 6); const col = i === me ? '#f2e6c4' : TEAM[side(r.team)]; c.fillStyle = col; c.fillRect(x - w / 2, y, w * u.hp / r.max, 4);
    c.font = '600 13px "Alegreya Sans",sans-serif'; c.textAlign = 'center'; c.lineWidth = 3; c.strokeStyle = '#000c'; c.strokeText(r.name, x, y - 6); c.fillStyle = side(r.team) ? '#ff9a8c' : i === me ? '#fff6dc' : '#a9d4ff'; c.fillText(r.name, x, y - 6);
  }
  function effect(f, now) {
    const c = ctx, k = (now - f.t0) / f.d; if (k >= 1) return; const at = (x, y, h) => { const p = iso(x, y); return [(p[0] - cam.x) * cam.z + W / 2, (p[1] - cam.y - h) * cam.z + H / 2]; };
    c.globalAlpha = 1 - k * k;
    if (f.k === 'num') { const [x, y] = at(f.x, f.y, 96 + k * 40); c.font = `700 ${typeof f.v === 'number' ? 18 + Math.min(16, f.v / 14) : 15}px "Grenze Gotisch",serif`; c.textAlign = 'center'; c.lineWidth = 4; c.strokeStyle = '#120507'; c.strokeText(f.v, x + f.o, y); c.fillStyle = f.col; c.fillText(f.v, x + f.o, y); }
    else if (f.k === 'zap') { const [x, y] = at(f.x, f.y, 62), [X, Y] = at(f.x1, f.y1, 50); c.lineJoin = 'round'; for (const [col, w, j] of [[f.foe ? '#d0301f66' : '#3f8fd066', 11, 14], [f.foe ? '#ff7a5c' : '#8fd8ff', 3, 14], ['#fff', 1.5, 9]]) { c.beginPath(); c.moveTo(x, y); for (let i = 1; i < 9; i++) c.lineTo(x + (X - x) * i / 9 + (Math.random() - .5) * j * 2, y + (Y - y) * i / 9 + (Math.random() - .5) * j * 2); c.lineTo(X, Y); c.strokeStyle = col; c.lineWidth = w; c.stroke(); } }
    c.globalAlpha = 1;
  }

  function draw(now) {
    const t = now, s = between(now), R = Sim.tideRadius(s.k);
    s0.lock = hold && !hold.up ? latest?.u[me]?.[8] ?? -1 : -1;
    if (pred) {
      // Your own fighter comes from the prediction: glide between its 30 steps a second and melt away any correction.
      const g = ghost.units[me], u = s.u[me], q = Math.min(1, (ws ? netAcc : local.acc) / Sim.DT), e = Math.exp(-frame * 14), row = ghost.row(g);
      if (performance.now() < trust); else if (Math.hypot(pred.ex, pred.ey) > 2.5) { const a = iso(pred.ex, pred.ey), b = iso(0, 0); glide.x += a[0] - b[0]; glide.y += a[1] - b[1]; pred.ex = pred.ey = 0; } else { pred.ex *= e; pred.ey *= e; }
      if (u) { u.x = pred.px + (pred.x - pred.px) * q + pred.ex; u.y = pred.py + (pred.y - pred.py) * q + pred.ey; u.face = row[3]; u.fl = row[4] | F.ALIVE; u.st = row[5]; u.cd = row[6]; u.vt = row[7]; }
      s0.lock = hold && !hold.up ? row[8] : -1;
      // Your sea creatures keep up with you rather than with the server's older picture of you.
      const old = latest.u[me]; for (const p of s.m) if (p.by === me && u) { const d = Math.hypot(u.x - old[0], u.y - old[1]); if (d < 30 && Math.hypot(p.x - old[0], p.y - old[1]) < 2.5) { p.x += u.x - old[0]; p.y += u.y - old[1]; } }
    }
    // Camera: locked to you, so the mouse always points where you expect. Once you are down it follows a living crewmate.
    cam.z = Math.max(.6, Math.min(1.5, Math.sqrt(W * H) / 1020));
    let f = s.u[me], own = f && f.fl & F.ALIVE;
    if (!own) { const team = me >= 0 ? roster[me].team : -1; let l = s.u.filter((u, i) => u.fl & F.ALIVE && roster[i].team === team); if (!l.length) l = s.u.filter(u => u.fl & F.ALIVE); f = l[watch % (l.length || 1)]; }
    if (f) { let [tx, ty] = iso(f.x, f.y); ty -= 24; const e = own || Math.hypot(tx - cam.x, ty - cam.y) > 1200 ? 1 : Math.min(1, frame * (demo ? 2 : 10)); cam.x += (tx - cam.x) * e; cam.y += (ty - cam.y) * e; if (own) { const k = Math.exp(-frame * 14); glide.x *= k; glide.y *= k; cam.x = tx + glide.x; cam.y = ty + glide.y; } }
    [cam.wx, cam.wy] = uniso(cam.x, cam.y); shake = Math.max(0, shake - frame * 30);

    fx = fx.filter(q => now - q.t0 < q.d);
    drawn = []; s.u.forEach((u, i) => { if (!(u.fl & F.ALIVE)) return; const [a, b] = iso(u.x, u.y), x = (a - cam.x) * cam.z + W / 2, y = (b - cam.y) * cam.z + H / 2; if (x > -60 && x < W + 60 && y > -60 && y < H + 160) drawn.push({ i, x, y }); });
    petsDrawn = s.m.map(p => { const [a, b] = iso(p.x, p.y); return { p, x: (a - cam.x) * cam.z + W / 2, y: (b - cam.y) * cam.z + H / 2 }; });
    hover = own && !touch ? pick() : -1;
    const j = shake && !calm ? shake : 0;
    world.render({ t, dt: frame, cx: cam.x + (Math.random() - .5) * j, cy: cam.y + (Math.random() - .5) * j, zoom: cam.z, R, units: s.u, shots: s.p, lamps: s.l, puddles: s.f, pets: s.m, me, lock: s0.lock, hover, focus: f, behind: own ? Sim.hidden(f.x, f.y) : null,
      // How far through a swing or a cast each fighter is. A cast's motion lasts exactly as long as the cast.
      swing: i => { const q = now - anim[i].swing; return q < 1 ? q : 0; }, cast: i => { const q = (now - anim[i].cast) / CLASSES[roster[i].cls].cast; return q < 1 ? q + .001 : 0; }, tele: i => anim[i].tele });
    const c = ctx; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
    const dest = own && pred && ghost.units[me].dest;
    if (dest && !hold) { const [a, b] = iso(dest.x, dest.y), q = (1 + Math.sin(t * 9) * .15) * cam.z; c.beginPath(); c.ellipse((a - cam.x) * cam.z + W / 2, (b - cam.y) * cam.z + H / 2, 13 * q, 6.5 * q, 0, 0, TAU); c.strokeStyle = '#e6dcc6aa'; c.lineWidth = 2; c.stroke(); }
    if (!demo) { for (const { p, x, y } of petsDrawn) if (p.hp < .995 || hover === 8 + p.id || s0.lock === 8 + p.id) { const w = 62 * Math.max(.85, cam.z), Y = y - 190 * cam.z; c.fillStyle = '#000c'; c.fillRect(x - w / 2 - 1, Y - 1, w + 2, 6); c.fillStyle = TEAM[p.team]; c.fillRect(x - w / 2, Y, w * Math.max(0, p.hp), 4); } for (const d of drawn) plate(s.u[d.i], d.i); }
    for (const q of fx) effect(q, now);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!demo) hud(s, R);
  }

  // ---- HUD ----
  function buildHud() {
    [0, 1].forEach(t => {
      $('#crew' + side(t)).replaceChildren(...roster.map((r, i) => {
        if (r.team !== t) return null;
        const d = document.createElement('div'), n = document.createElement('div'), c = document.createElement('canvas'), h = document.createElement('i');
        d.className = 'mate'; d.id = 'mate' + i; d.style.setProperty('--c', i === me ? '#fff' : TEAM[side(t)]); d.title = `${r.name}, ${CLASSES[r.cls].name}`; n.textContent = r.name; d.append(c, h, n); face(c, faces[r.cls + side(t) + 'b']); return d;
      }).filter(Boolean));
    });
    $('#bars').hidden = me < 0; buildSkills();
  }
  function buildSkills() {
    const box = $('#skills'); box.textContent = ''; if (me < 0) return;
    CLASSES[roster[me].cls].skills.forEach((k, i) => {
      const w = document.createElement('div'), b = document.createElement('button'), caps = document.createElement('div'), tag = document.createElement('div');
      b.className = 'skill'; b.title = `${k.text} Left or right click here to put it on that button.`; b.tabIndex = -1;
      b.innerHTML = '<span></span><i></i><u></u><small></small>'; b.children[0].textContent = k.name;
      b.addEventListener('pointerdown', e => {
        e.preventDefault();
        if (e.pointerType === 'mouse') { if (e.button === 0) choose('left', i); if (e.button === 2) choose('right', i); return; }
        b.setPointerCapture(e.pointerId); if (!pred) return;
        // Touch: hold a skill to lock the nearest enemy. Teleport goes toward the last place you tapped.
        const [mx, my] = mouseWorld(), a = Math.atan2(my - pred.y, mx - pred.x), tg = i ? nearestFoe() : -1;
        startCast('touch' + i, tg, i, tg < 0 ? [pred.x + Math.cos(a) * 11, pred.y + Math.sin(a) * 11] : null);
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
    const us = me >= 0 ? roster[me].team : 0; text($('#score'), `${wins[us]} – ${wins[1 - us]}, first to ${goal}`);
    map(s, R);
    const u = s.u[me], alive = u && u.fl & F.ALIVE;
    text($('#banner'), !s.u.length || !$('#result').hidden ? '' : next ? `${wonLast < 0 ? 'Nobody takes the round' : me < 0 ? 'Round over' : wonLast === roster[me].team ? 'Your crew takes the round' : 'The round is lost'}. Next in ${Math.max(0, Math.ceil((next - performance.now()) / 1000))}` : took && performance.now() < took.until ? took.text : k < 0 ? `Round ${round} in ${Math.ceil(-k)}` : k < 1 ? 'Fight' : me < 0 ? 'Watching this one' : !alive ? '' : u.fl & F.WET ? 'Get out of the water' : k > 1 && k < 4 ? `The enemy is far to the ${roster[me].team ? 'left' : 'right'}` : k > start - 5 && k < start + 2 ? 'The tide is rising' : '');
    const look = s0.lock >= 0 ? s0.lock : hover, tp = $('#target'), sea = look > 7 && s.m.find(p => p.id === look - 8); tp.hidden = look < 0 || !(sea || s.u[look]);
    if (!tp.hidden) { tp.classList.toggle('locked', s0.lock >= 0); text(tp.children[0], (s0.lock >= 0 ? 'Locked: ' : '') + (sea ? `${roster[sea.by].name}’s Leviathan` : `${roster[look].name}, ${CLASSES[roster[look].cls].name}`)); tp.children[1].children[0].style.transform = `scaleX(${sea ? sea.hp : s.u[look].hp / roster[look].max})`; }
    if (!u) return;
    const hp = $('#bars').children[0]; hp.children[0].style.transform = `scaleX(${u.hp / roster[me].max})`; text(hp.children[1], alive ? String(u.hp) : touch ? 'You are down' : 'You are down. Click to follow another crewmate');
    const sl = mySlots();
    CLASSES[roster[me].cls].skills.forEach((q, i) => {
      const [tag, b] = $('#skills').children[i].children, tag2 = b.children[3], c = u.cd[i], l = sl.left === i, r = sl.right === i; b.classList.toggle('l', l && !touch); b.classList.toggle('r', r && !touch);
      text(tag, l && r ? 'Both buttons' : l ? 'Shift + left' : r ? 'Right click' : ''); b.children[1].style.transform = `scaleY(${alive ? (q.cd ? c / q.cd : 0) : 1})`; const ring = q.id === 'storm' && alive; const n = q.id === 'lamp' ? s.l.filter(l => l.by === me).length : 0; text(tag2, q.id === 'storm' ? (u.st && alive ? `${u.st}s` : '') : n ? `${n}/5` : q.id === 'levi' && s.m.some(p => p.by === me && p.k) ? `${Math.round(s.m.find(p => p.by === me && p.k).hp * 100)}%` : ''); text(b.children[2], c >= 1 ? String(Math.ceil(c)) : ''); b.classList.toggle('low', ring && u.st < 5);
    });
  }
  // Island map: everyone, all the time, with names.
  const mc = $('#map'), mx = mc.getContext('2d');
  function map(s, R) {
    const w = mc.clientWidth, h = mc.clientHeight; if (mc.width !== Math.round(w * dpr) || mc.height !== Math.round(h * dpr)) { mc.width = Math.round(w * dpr); mc.height = Math.round(h * dpr); }
    mx.setTransform(dpr, 0, 0, dpr, 0, 0); mx.clearRect(0, 0, w, h);
    const top = 14, k = Math.min(w / 2 - 3, h - top - 3) / (Sim.ARENA * Math.SQRT2 * TW), at = (x, y) => { const p = iso(x, y); return [w / 2 + p[0] * k, (h + top) / 2 + p[1] * k]; }, el = r => [w / 2, (h + top) / 2, r * Math.SQRT2 * TW * k, r * Math.SQRT2 * TH * k];
    const oval = (x, y, a, b, fill, line) => { mx.beginPath(); mx.ellipse(x, y, a, b, 0, 0, TAU); if (fill) { mx.fillStyle = fill; mx.fill(); } if (line) { mx.strokeStyle = line; mx.stroke(); } };
    mx.lineWidth = 2; oval(...el(Sim.ARENA), '#071318e6', '#000'); oval(...el(R), '#3a332ce6', '#8fa3a5');
    for (const o of Sim.SOLIDS) { const [x, y] = at(o.x, o.y); mx.fillStyle = o.kind === 'tree' ? '#1d2119' : '#8c8378'; mx.fillRect(x - (o.kind === 'tree' ? 1 : 2), y - (o.kind === 'tree' ? 1 : 1.5), o.kind === 'tree' ? 2 : 4, o.kind === 'tree' ? 2 : 3); }
    if (R > Sim.TIDE.min + 1) { mx.setLineDash([3, 3]); mx.lineWidth = 1.5; oval(...el(Sim.TIDE.min), null, '#c9bfa8'); mx.setLineDash([]); }
    const spots = []; s.u.forEach((u, i) => { if (u.fl & F.ALIVE) { const [x, y] = at(u.x, u.y); spots.push({ i, x, y, ty: y - 7 }); } });
    // Names sit above their dots; where a crew is bunched up, stack them so each can be read.
    spots.sort((a, b) => b.y - a.y); spots.forEach((p, n) => { for (let again = 1, g = 0; again && g < 9; g++) { again = 0; for (const q of spots.slice(0, n)) if (Math.abs(q.x - p.x) < 46 && Math.abs(q.ty - p.ty) < 10) { p.ty = q.ty - 10; again = 1; } } });
    mx.font = '700 11px "Alegreya Sans",sans-serif'; mx.textAlign = 'center'; mx.lineJoin = 'round';
    for (const p of spots) { mx.lineWidth = 1.5; oval(p.x, p.y, p.i === me ? 5 : 4, p.i === me ? 5 : 4, p.i === me ? '#fff' : TEAM[side(roster[p.i].team)], '#000'); }
    for (const p of spots) { const x = Math.max(24, Math.min(w - 24, p.x)), y = Math.max(9, p.ty); mx.lineWidth = 3; mx.strokeStyle = '#000d'; mx.strokeText(roster[p.i].name, x, y); mx.fillStyle = p.i === me ? '#fff' : side(roster[p.i].team) ? '#ff9a8c' : '#a9d4ff'; mx.fillText(roster[p.i].name, x, y); }
    const c = at(...uniso(cam.x, cam.y)); mx.strokeStyle = '#c9bfa899'; mx.lineWidth = 1; mx.strokeRect(c[0] - W / cam.z / 2 * k, c[1] - H / cam.z / 2 * k, W / cam.z * k, H / cam.z * k);
  }

  // ---- Screens ----
  const face = (c, from) => { c.width = from.width; c.height = from.height; c.getContext('2d').drawImage(from, 0, 0); };
  const myName = () => $('#name').value.trim().slice(0, 14) || 'Castaway';
  function show(s) { screen = s; $('#menu').hidden = s !== 'menu'; $('#lobby').hidden = s !== 'lobby'; $('#hud').hidden = s !== 'play'; if (s !== 'play') $('#result').hidden = true; document.body.classList.toggle('play', s === 'play'); hold = null; running = runTap = false; binding = null; music(); }
  function toMenu(note = '') { if (ws) { ws.onclose = null; ws.close(); ws = null; } $('#note').textContent = note; startLocal(true); show('menu'); pickClass(cls); }
  function pickClass(id) {
    cls = id; store.set('lt-cls', id); const c = CLASSES[id];
    for (const b of $('#classes').children) { const on = b.dataset.cls === id; b.setAttribute('aria-checked', on); b.tabIndex = on ? 0 : -1; }
    const intro = document.createElement('p'); intro.textContent = `${c.blurb} Casting speed: ${c.frames} frames.`;
    const how = document.createElement('p'); how.className = 'how'; how.textContent = touch ? 'Tap or drag to run. Hold a skill to lock the nearest enemy. Teleport takes you toward your last tap.' : 'Left click runs. Shift + left click and right click each use one skill; hotkeys swap which. Press a skill on an enemy and hold to stay locked on. Swap skills with the hotkeys without losing the lock. Let go to run.';
    $('#detail').replaceChildren(intro, ...c.skills.map((k, i) => { const p = document.createElement('p'), b = document.createElement('b'); b.textContent = k.name + ' '; if (!touch) { const key = document.createElement('kbd'); key.textContent = keyName(keys.right[i]) || '–'; p.append(key); } p.append(b, k.text); return p; }), how);
  }
  const faces = world.portraits();
  for (const id of CLASS_IDS) {
    const c = CLASSES[id], b = document.createElement('button'), n = document.createElement('span'), r = document.createElement('small'); b.className = 'pick'; b.dataset.cls = id; b.style.setProperty('--c', c.color); b.setAttribute('role', 'radio');
    n.textContent = c.name; r.textContent = c.role; b.append(document.createElement('canvas'), n, r); b.onclick = () => pickClass(id); $('#classes').append(b);
    const l = document.createElement('button'); l.textContent = c.name; l.dataset.cls = id; l.setAttribute('role', 'radio'); l.onclick = () => { store.set('lt-cls', id); tell({ t: 'cls', cls: id }); }; $('#lobbyClasses').append(l);
  }
  $('#classes').addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); pickClass(CLASS_IDS[(CLASS_IDS.indexOf(cls) + d + 4) % 4]); $('#classes [aria-checked=true]').focus(); });
  for (const b of $('#classes').children) face(b.firstChild, faces[b.dataset.cls + 0]);
  $('#name').value = store.get('lt-name') || ''; $('#name').oninput = () => store.set('lt-name', $('#name').value);
  $('#practice').onclick = $('#again').onclick = () => startLocal(false);
  $('#quick').onclick = () => connect({ mode: 'quick' });
  $('#create').onclick = () => connect({ mode: 'create' });
  $('#join').onclick = () => { const code = $('#code').value.trim(); if (code.length === 4) connect({ mode: 'code', code }); else $('#note').textContent = 'Room codes are four letters.'; };
  $('#code').onkeydown = e => { if (e.key === 'Enter') $('#join').click(); };
  $('#swap').onclick = () => tell({ t: 'team' });
  $('#leave').onclick = $('#quit').onclick = $('#back').onclick = () => toMenu();
  const muteLabel = () => { for (const b of [$('#mute'), $('#tune')]) { b.textContent = muted ? 'Sound off' : 'Sound on'; b.setAttribute('aria-pressed', muted); } };
  $('#mute').onclick = $('#tune').onclick = e => { muted = !muted; store.set('lt-mute', muted ? '1' : '0'); muteLabel(); music(); e.currentTarget.blur(); }; muteLabel();

  // The game server marks the page it serves. A copy hosted anywhere else is practice only.
  online = 'online' in document.documentElement.dataset;
  for (const e of document.querySelectorAll('.net')) e.hidden = !online;
  const idleNote = online ? '' : 'This copy is practice only. Online matches need the game server.';

  // Graphics quality: automatic unless you pick one. If the machine cannot keep up, effects go first and sharpness last.
  // A slow patch (loading, another program) is forgiven: it steps back up once things run well, unless that failed before.
  const GFX = ['Low', 'Medium', 'High'], SMOOTH = 21; let gfx = store.get('lt-gfx'), level = gfx === null || !GFX[+gfx] ? 1 : +gfx, auto = gfx === null, times = [], good = 0, scale = 1, warm = 0; const failed = {};
  const setGfx = () => { world.setQuality(level); world.setScale(scale); $('#gfx').textContent = `Graphics: ${GFX[level]}`; times = []; good = 0; warm = performance.now() + 2500; };
  $('#gfx').onclick = () => { auto = false; scale = 1; level = (level + 2) % 3; store.set('lt-gfx', level); setGfx(); $('#gfx').blur(); }; setGfx();
  function watchSpeed(ms) {
    if (!auto || document.hidden || performance.now() < warm) return;
    times.push(ms); if (times.length < 90) return;
    const mid = times.sort((a, b) => a - b)[45]; times = [];
    if (mid > SMOOTH) { failed[level + '/' + scale] = 1; if (level) level--; else if (scale > .8) scale = +(scale - .1).toFixed(1); else return; setGfx(); }
    else if (++good >= 3) { good = 0; const s = scale < 1 ? +(scale + .1).toFixed(1) : 1, l = scale < 1 ? level : Math.min(2, level + 1); if (!failed[l + '/' + s] && (l !== level || s !== scale)) { level = l; scale = s; setGfx(); } }
  }

  // ---- Main loop ----
  let last = performance.now(), frame = 0.016;
  function loop(ms) { frame = Math.min(.1, Math.max(0, (ms - last) / 1000)); watchSpeed(Math.min(200, ms - last)); last = ms; stepLocal(frame); stepNet(frame); draw(performance.now() / 1000); requestAnimationFrame(loop); }
  setTouch(touch); toMenu(idleNote);
  window.lastTide = { get state() { return { screen, me, pred, latest, roster, online, cam, demo, drawn, hold, slots, W, H, ghost, glide, delay, log }; } };
  requestAnimationFrame(loop);
}