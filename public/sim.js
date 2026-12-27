// Last Tide: the whole ruleset. Runs unchanged in Node (server) and the browser
// (practice mode, movement prediction). No DOM, no network, no timers in here.
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make();
  else root.Sim = make();
})(typeof self !== 'undefined' ? self : this, function () {
  const DT = 1 / 30;
  const ARENA = 105;          // island radius in tiles
  const UNIT_R = 0.45;        // a character is 0.9 tiles across
  const PUDDLE_R = 1.35;      // three characters across
  const SPAWN = 38;           // each crew starts here on both axes, over 100 tiles from the other
  const SIGHT = 24;           // enemies this close to a living crewmate show on the map
  const LOCK_RANGE = 32;      // a name-lock snaps beyond this
  const TELE_RANGE = 20;
  const TIDE = { start: 60, end: 210, gone: 240, min: 9 };

  // What the mouse is doing
  const RUN = 1, CAST = 2;
  // Unit flags in snapshots
  const F = { ALIVE: 1, SPIN: 2, VAULT: 4, SQUALL: 8, STUN: 16, SLOW: 32, WET: 64, BUSY: 128 };

  // cast: seconds the whole action takes. at: when in it the effect happens. Holding the button repeats it.
  const TELEPORT = { id: 'tele', name: 'Teleport', cast: 0.3, at: 0.14, cd: 0, text: 'Appear at your mouse. No cost and no limit.' };
  const CLASSES = {
    mill: {
      name: 'Millwright', role: 'Spinning melee', hp: 1500, speed: 6, color: '#c8622d', left: 2, right: 1,
      blurb: 'Carries the sails of a wrecked windmill and turns with them.',
      skills: [TELEPORT,
        { id: 'whirl', name: 'Mill turn', cast: 0.1, at: 0.05, cd: 0, text: 'Spin in a line to your mouse, cutting everyone on the way. Locked on, you spin through your target.' },
        { id: 'cut', name: 'Sail cut', cast: 0.42, at: 0.16, cd: 0, text: 'A heavy sweep at close range.' },
        { id: 'stone', name: 'Millstone', cast: 0.5, at: 0.22, cd: 0, text: 'Bowl a stone that rolls through everyone in line.' },
        { id: 'vault', name: 'Vault', cast: 0.1, at: 0.05, cd: 4, text: 'Leap to the spot. The landing hurts and slows.' },
        { id: 'brace', name: 'Brace', cast: 0.3, at: 0.1, cd: 14, text: 'Shield yourself and nearby allies.' },
      ],
    },
    lamp: {
      name: 'Lampwright', role: 'Trap layer', hp: 940, speed: 6, color: '#5b4b9a', left: 2, right: 1,
      blurb: 'Plants storm lamps that do the fighting, then breaks them.',
      skills: [TELEPORT,
        { id: 'lamp', name: 'Storm lamp', cast: 0.32, at: 0.12, cd: 0, text: 'Plant a lamp that shocks the nearest enemy. Up to five at once.' },
        { id: 'puddle', name: 'Live puddle', cast: 0.4, at: 0.16, cd: 0, text: 'Spill a small charged pool, three bodies wide. Anyone who touches it is stunned.' },
        { id: 'dart', name: 'Glass dart', cast: 0.34, at: 0.12, cd: 0, text: 'A quick, sharp throw.' },
        { id: 'wick', name: 'Overwick', cast: 0.3, at: 0.1, cd: 6, text: 'Burst all your lamps at once.' },
      ],
    },
    kite: {
      name: 'Kitekeeper', role: 'Wind caster', hp: 1450, speed: 6, color: '#16808a', left: 2, right: 1,
      blurb: 'Flies a red kite and lets the weather off its string.',
      skills: [TELEPORT,
        { id: 'spout', name: 'Waterspout', cast: 0.38, at: 0.15, cd: 0, text: 'A wandering column that passes through everything it hits.' },
        { id: 'gust', name: 'Gust', cast: 0.36, at: 0.13, cd: 0, text: 'A fast blade of air that nudges its target back.' },
        { id: 'squall', name: 'Squall', cast: 0.4, at: 0.2, cd: 12, text: 'A storm circles you for ten seconds, slowing and battering anyone close.' },
        { id: 'draft', name: 'Backdraft', cast: 0.36, at: 0.12, cd: 5, text: 'Blow enemies away and swat their shots out of the air.' },
      ],
    },
    fossil: {
      name: 'Fossilist', role: 'Bone caster', hp: 1000, speed: 6, color: '#8a3c64', left: 2, right: 1,
      blurb: 'Digs old bones from the cliff and throws them back at the living.',
      skills: [TELEPORT,
        { id: 'tusk', name: 'Tusk lance', cast: 0.4, at: 0.15, cd: 0, text: 'A long bone spear. Straight, fast and it pierces everyone in line.' },
        { id: 'wave', name: 'Shard wave', cast: 0.6, at: 0.22, cd: 0, text: 'A wide front of bone splinters. Light damage, but it rolls on for several screens.' },
        { id: 'ammo', name: 'Ammonite', cast: 0.55, at: 0.22, cd: 0, text: 'A slow, heavy shell that hunts enemies down. Up to four at once.' },
        { id: 'fence', name: 'Rib fence', cast: 0.4, at: 0.15, cd: 8, text: 'Raise a curved wall of whale ribs that blocks bodies and shots.' },
        { id: 'ward', name: 'Shell ward', cast: 0.3, at: 0.1, cd: 12, text: 'Harden your shell to soak up damage.' },
      ],
    },
  };
  const CLASS_IDS = Object.keys(CLASSES);

  const hyp = Math.hypot;
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  const angDiff = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));
  const r2 = v => Math.round(v * 100) / 100;
  const seeded = s => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296;

  // ---- Map: obstacles in mirrored pairs so both crews see the same island ----
  const ROCKS = (() => {
    const rnd = seeded(4127), out = [];
    for (let tries = 0; out.length < 340 && tries < 9000; tries++) {
      const x = (rnd() * 2 - 1) * (ARENA - 4), y = (rnd() * 2 - 1) * (ARENA - 4), k = rnd(), d = hyp(x, y);
      const kind = k < 0.5 ? 0 : k < 0.78 ? 1 : 2, r = kind === 0 ? 1 + rnd() * 0.6 : kind === 1 ? 0.8 + rnd() * 0.5 : 0.6;
      if (d < 7 || d > ARENA - 4 || hyp(Math.abs(x - y) / 2 - SPAWN, (x + y) / 2) < 7) continue;
      if (out.some(o => hyp(o.x - x, o.y - y) < o.r + r + 2.4) || hyp(2 * x, 2 * y) < r * 2 + 2.4) continue;
      out.push({ x: r2(x), y: r2(y), r: r2(r), kind }, { x: -r2(x), y: -r2(y), r: r2(r), kind });
    }
    return out;
  })();
  const CELL = 8, grid = new Map(), cellKey = (a, b) => a * 1000 + b;
  for (const o of ROCKS) { const k = cellKey(Math.floor(o.x / CELL), Math.floor(o.y / CELL)); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(o); }
  function rocksNear(x, y, rad) {
    const out = [];
    for (let a = Math.floor((x - rad - 2) / CELL); a <= Math.floor((x + rad + 2) / CELL); a++)
      for (let b = Math.floor((y - rad - 2) / CELL); b <= Math.floor((y + rad + 2) / CELL); b++) { const l = grid.get(cellKey(a, b)); if (l) out.push(...l); }
    return out;
  }

  function tideRadius(t) {
    if (t < TIDE.start) return ARENA;
    if (t < TIDE.end) return ARENA + (TIDE.min - ARENA) * (t - TIDE.start) / (TIDE.end - TIDE.start);
    return Math.max(0, TIDE.min * (1 - (t - TIDE.end) / (TIDE.gone - TIDE.end)));
  }

  // Push a circle out of rocks and ribs and keep it on the island.
  function collide(p, ribs) {
    for (let pass = 0; pass < 2; pass++) {
      for (const list of [rocksNear(p.x, p.y, 1), ribs]) for (const o of list) {
        const dx = p.x - o.x, dy = p.y - o.y, min = o.r + UNIT_R, d = hyp(dx, dy);
        if (d >= min) continue;
        if (d < 1e-6) { p.x += min; continue; }
        p.x = o.x + dx / d * min; p.y = o.y + dy / d * min;
      }
    }
    const d = hyp(p.x, p.y);
    if (d > ARENA) { p.x *= ARENA / d; p.y *= ARENA / d; }
  }

  // Run toward a point, sliding around whatever is in the way. True on arrival.
  function runTo(p, dest, speed, dt, ribs) {
    let dx = dest.x - p.x, dy = dest.y - p.y; const d = hyp(dx, dy), step = speed * dt;
    if (d <= Math.max(step, 0.05)) { p.x = dest.x; p.y = dest.y; collide(p, ribs); return true; }
    dx /= d; dy /= d;
    for (const list of [rocksNear(p.x, p.y, 1), ribs]) for (const o of list) {
      const ox = o.x - p.x, oy = o.y - p.y, od = hyp(ox, oy) || 1;
      if (od > o.r + UNIT_R + 0.06 || dx * ox + dy * oy <= 0) continue;
      if (hyp(dest.x - o.x, dest.y - o.y) < o.r + UNIT_R) return true; // clicked on the rock itself
      const s = dx * -oy + dy * ox >= 0 ? 1 : -1; dx = -oy / od * s; dy = ox / od * s;
    }
    p.x += dx * step; p.y += dy * step; collide(p, ribs);
    return false;
  }

  function blocked(x0, y0, x1, y1) {
    const dx = x1 - x0, dy = y1 - y0, L = dx * dx + dy * dy || 1;
    for (const o of rocksNear((x0 + x1) / 2, (y0 + y1) / 2, Math.sqrt(L) / 2)) {
      const k = clamp(((o.x - x0) * dx + (o.y - y0) * dy) / L, 0, 1);
      if (hyp(x0 + dx * k - o.x, y0 + dy * k - o.y) < o.r + 0.1) return true;
    }
    return false;
  }

  // Input: mouse point, what the button is doing, a press counter, and the skill and target latched at that press.
  const idle = () => ({ ax: 0, ay: 0, b: 0, n: 0, sk: 0, tg: -1 });
  function cleanInput(m) {
    const n = v => (typeof v === 'number' && Number.isFinite(v) ? clamp(v, -200, 200) : 0);
    const int = (v, lo, hi, def) => (Number.isInteger(v) && v >= lo && v <= hi ? v : def);
    return { ax: n(m.ax), ay: n(m.ay), b: int(m.b, 0, 2, 0), n: int(m.n, 0, 1e9, 0), sk: int(m.sk, 0, 5, 0), tg: int(m.tg, -1, 7, -1) };
  }

  class Match {
    // roster: [{ name, cls, team: 0|1, bot }]
    constructor(roster, rand = Math.random, spawn = SPAWN) {
      this.rand = rand; this.t = -3; this.nextId = 1; this.over = false; this.winner = -1;
      this.shots = []; this.lamps = []; this.ribs = []; this.puddles = []; this.events = [];
      const seat = [0, 0];
      this.units = roster.map((r, i) => {
        const c = CLASSES[r.cls], s = seat[r.team]++, side = r.team ? 1 : -1, off = (s - 1.5) * 2;
        // Crews start at the far left and far right of the island as you see it.
        const u = {
          i, name: r.name, cls: r.cls, team: r.team, bot: !!r.bot,
          x: side * spawn + off * 0.7, y: -side * spawn + off * 0.7, face: r.team ? Math.PI * 0.75 : -Math.PI * 0.25,
          hp: c.hp, max: c.hp, cd: c.skills.map(() => 0), alive: true,
          input: idle(), n: 0, press: null, held: null, dest: null, act: null, whirl: null, vault: null,
          stun: 0, stunSafe: 0, slow: 0, shield: 0, shieldT: 0, squall: 0, squallHit: 0, kx: 0, ky: 0, wet: false, drown: 0,
          kills: 0, dealt: 0, lastBy: -1, ai: {},
        };
        collide(u, []);
        return u;
      });
    }

    // Feed one input. A skill press keeps the skill and target it began with until the button comes up:
    // that is the name-lock, and it is enforced here rather than trusted to the client.
    setInput(u, i) {
      if (i.b === CAST && i.n !== u.n) {
        u.n = i.n; u.dest = null;
        const t = this.units[i.tg], sk = i.sk < CLASSES[u.cls].skills.length ? i.sk : 0;
        u.held = u.press = { sk, tg: t && t.alive && t.team !== u.team && hyp(t.x - u.x, t.y - u.y) < LOCK_RANGE ? i.tg : -1, ax: i.ax, ay: i.ay };
      }
      if (i.b === RUN) { u.dest = { x: i.ax, y: i.ay }; u.press = null; }
      u.input = i;
    }
    holding(u) { return u.input.b === CAST && u.input.n === u.n && !!u.held; }
    lockOf(u) { return this.holding(u) ? u.held.tg : -1; }

    emit(...e) { this.events.push(e.map(v => (typeof v === 'number' ? r2(v) : v))); }
    foes(team) { return this.units.filter(u => u.alive && u.team !== team); }
    near(x, y, r, team) { return this.foes(team).filter(u => !u.vault && hyp(u.x - x, u.y - y) < r + UNIT_R); }

    hurt(u, amt, by) {
      if (!u.alive || u.vault || this.over) return;
      if (u.shield > 0) { const s = Math.min(u.shield, amt); u.shield -= s; amt -= s; if (amt <= 0) { this.emit('block', u.x, u.y); return; } }
      const src = this.units[by];
      if (src) { src.dealt += Math.min(amt, u.hp); u.lastBy = by; }
      u.hp -= amt;
      this.emit('hit', u.x, u.y, amt, u.i, by);
      if (u.hp <= 0) {
        u.hp = 0; u.alive = false; u.whirl = u.act = u.press = u.held = u.dest = null; u.squall = 0;
        const k = this.units[u.lastBy];
        if (k) k.kills++;
        this.emit('kill', u.lastBy, u.i, u.x, u.y);
      }
    }
    // A short grace after each stun, so nobody can be held still until they die.
    stun(u, secs) {
      if (u.stunSafe > 0 || u.vault || !u.alive) return;
      u.stun = secs; u.stunSafe = secs + 1; u.act = u.whirl = u.press = u.dest = null;
      this.emit('stun', u.i);
    }
    push(u, dx, dy, force) { const d = hyp(dx, dy) || 1; u.kx += dx / d * force; u.ky += dy / d * force; }

    shot(u, k, ang, sp, r, dmg, life, extra) {
      this.shots.push({ id: this.nextId++, k, x: u.x + Math.cos(ang) * 0.6, y: u.y + Math.sin(ang) * 0.6, a: ang, sp, r, dmg, life, by: u.i, team: u.team, hit: new Map(), ...extra });
    }

    speedOf(u) { return CLASSES[u.cls].speed * (u.slow > 0 ? 0.6 : 1) * (u.wet ? 0.8 : 1); }

    // Where a skill lands: the locked target wherever it is now, else the point aimed at.
    aimOf(u, a) {
      const t = this.units[a.tg];
      if (t && t.alive && hyp(t.x - u.x, t.y - u.y) < LOCK_RANGE) return { x: t.x, y: t.y };
      a.tg = -1;
      return { x: a.ax, y: a.ay };
    }

    start(u, p) {
      const s = CLASSES[u.cls].skills[p.sk];
      if (u.cd[p.sk] > 0) return;
      const a = this.aimOf(u, p);
      if (hyp(a.x - u.x, a.y - u.y) > 0.05) u.face = Math.atan2(a.y - u.y, a.x - u.x);
      u.act = { ...p, t: 0, done: false, hold: p };
      this.emit('cast', u.i, p.sk);
      if (s.cd) u.cd[p.sk] = s.cd;
    }

    fire(u, act) {
      const s = CLASSES[u.cls].skills[act.sk], a = this.aimOf(u, act);
      if (act.tg < 0) act.hold.tg = -1; // the lock broke
      const dist = hyp(a.x - u.x, a.y - u.y);
      if (dist > 0.05) u.face = Math.atan2(a.y - u.y, a.x - u.x);
      const ang = u.face, reach = m => { const d = Math.min(dist, m); return { x: u.x + Math.cos(ang) * d, y: u.y + Math.sin(ang) * d }; };
      switch (s.id) {
        case 'tele': {
          const p = reach(TELE_RANGE), x0 = u.x, y0 = u.y; collide(p, this.ribs);
          u.x = p.x; u.y = p.y; u.kx = u.ky = 0;
          this.emit('tele', x0, y0, u.x, u.y, u.i);
          break;
        }
        case 'whirl': {
          const d = act.tg >= 0 ? dist + 2.2 : Math.max(1.5, dist), m = Math.min(d, 15);
          u.whirl = { x: u.x + Math.cos(ang) * m, y: u.y + Math.sin(ang) * m, hit: 0, t: m / 10 + 0.15 };
          break;
        }
        case 'cut':
          for (const f of this.near(u.x, u.y, 2, u.team)) if (Math.abs(angDiff(Math.atan2(f.y - u.y, f.x - u.x), ang)) < 1.15) this.hurt(f, 58, u.i);
          this.cutThings(u, 2, 58);
          break;
        case 'stone': this.shot(u, 'stone', ang, 15, 0.6, 44, 1.4, { pierce: true }); break;
        case 'vault': { const p = reach(13); collide(p, this.ribs); u.vault = { t: 0, d: 0.6, x0: u.x, y0: u.y, x1: p.x, y1: p.y }; break; }
        case 'brace':
          for (const f of this.units) if (f.alive && f.team === u.team && hyp(f.x - u.x, f.y - u.y) < 7) { f.shield = Math.max(f.shield, f === u ? 220 : 140); f.shieldT = 6; }
          break;
        case 'lamp': {
          const p = reach(14), mine = this.lamps.filter(l => l.by === u.i && l.hp > 0); collide(p, this.ribs);
          if (mine.length >= 5) mine[0].hp = 0;
          this.lamps.push({ id: this.nextId++, x: p.x, y: p.y, hp: 90, life: 16, cd: 0.45, by: u.i, team: u.team });
          break;
        }
        case 'puddle': { const p = reach(16); this.puddles.push({ id: this.nextId++, x: p.x, y: p.y, t: 0, by: u.i, team: u.team, hit: new Set() }); break; }
        case 'dart': this.shot(u, 'dart', ang, 24, 0.25, 34, 0.9); break;
        case 'wick':
          for (const l of this.lamps) if (l.by === u.i && l.hp > 0) { l.hp = 0; l.burst = true; this.emit('boom', 'lamp', l.x, l.y, 2.8); for (const f of this.near(l.x, l.y, 2.8, u.team)) this.hurt(f, 55, u.i); }
          break;
        case 'spout': this.shot(u, 'spout', ang, 9.5, 0.8, 55, 2.3, { pierce: true, rehit: 0.4, base: ang, ph: this.rand() * 6.28 }); break;
        case 'gust': this.shot(u, 'gust', ang, 19, 0.45, 33, 1, { push: 3.5 }); break;
        case 'squall': u.squall = 10; u.squallHit = 0; break;
        case 'draft':
          for (const f of this.near(u.x, u.y, 6, u.team))
            if (Math.abs(angDiff(Math.atan2(f.y - u.y, f.x - u.x), ang)) < 0.95) { this.hurt(f, 34, u.i); this.push(f, f.x - u.x, f.y - u.y, 24); f.slow = Math.max(f.slow, 1.2); }
          for (const o of this.shots) if (o.team !== u.team && o.k !== 'wave' && hyp(o.x - u.x, o.y - u.y) < 7 && Math.abs(angDiff(Math.atan2(o.y - u.y, o.x - u.x), ang)) < 1.1) o.life = 0;
          break;
        case 'tusk': this.shot(u, 'tusk', ang, 24, 0.35, 52, 1.1, { pierce: true }); break;
        // One growing arc rather than many shots: no gaps however far it goes. 80 tiles is about three screens.
        case 'wave': this.shots.push({ id: this.nextId++, k: 'wave', x: u.x, y: u.y, a: ang, sp: 17, rr: 0.8, half: 0.55, dmg: 17, life: 4.7, by: u.i, team: u.team, hit: new Map() }); break;
        case 'ammo': {
          const mine = this.shots.filter(o => o.k === 'ammo' && o.by === u.i);
          if (mine.length >= 4) mine[0].life = 0;
          this.shot(u, 'ammo', ang, 5.4, 0.45, 72, 10, { homing: true, tg: act.tg });
          break;
        }
        case 'fence': {
          const p = reach(14);
          for (let n = -4; n <= 4; n++) {
            const b = ang + n * 0.24, rx = p.x + (Math.cos(b) - Math.cos(ang)) * 3.4, ry = p.y + (Math.sin(b) - Math.sin(ang)) * 3.4;
            // Never raise a rib on top of somebody, so nobody can be shoved through a rock.
            if (this.units.some(o => o.alive && hyp(o.x - rx, o.y - ry) < 0.9) || hyp(rx, ry) > ARENA) continue;
            this.ribs.push({ id: this.nextId++, x: rx, y: ry, r: 0.42, hp: 110, life: 5, team: u.team });
          }
          break;
        }
        case 'ward': u.shield = Math.max(u.shield, 260); u.shieldT = 6; break;
      }
    }

    cutThings(u, r, dmg) {
      for (const l of this.lamps) if (l.team !== u.team && hyp(l.x - u.x, l.y - u.y) < r + 0.3) l.hp -= dmg;
      for (const w of this.ribs) if (w.team !== u.team && hyp(w.x - u.x, w.y - u.y) < r + w.r) w.hp -= dmg;
    }

    step() {
      this.t += DT;
      if (this.t < 0) return;
      for (const u of this.units) if (u.alive) { if (u.bot) think(this, u); this.stepUnit(u); }
      this.stepShots();
      this.stepThings();
      if (!this.over) {
        const left = [0, 0];
        for (const u of this.units) if (u.alive) left[u.team]++;
        if (!left[0] || !left[1]) { this.over = true; this.winner = left[0] ? 0 : left[1] ? 1 : -1; }
      }
    }

    stepUnit(u) {
      for (let n = 0; n < u.cd.length; n++) u.cd[n] = Math.max(0, u.cd[n] - DT);
      u.stun = Math.max(0, u.stun - DT); u.stunSafe = Math.max(0, u.stunSafe - DT); u.slow = Math.max(0, u.slow - DT);
      u.shieldT -= DT; if (u.shieldT <= 0) u.shield = 0;
      u.wet = !u.vault && hyp(u.x, u.y) > tideRadius(this.t);
      if (u.wet) {
        u.drown += DT;
        if (u.drown >= 0.5) { u.drown = 0; this.hurt(u, 26 + 2 * Math.max(0, this.t - TIDE.end), -1); if (!u.alive) return; }
      } else u.drown = 0;

      if (u.kx || u.ky) {
        u.x += u.kx * DT; u.y += u.ky * DT; collide(u, this.ribs);
        u.kx *= 0.86; u.ky *= 0.86; if (hyp(u.kx, u.ky) < 0.3) u.kx = u.ky = 0;
      }
      if (u.squall > 0) {
        u.squall -= DT; u.squallHit -= DT;
        if (u.squallHit <= 0) { u.squallHit = 0.5; for (const f of this.near(u.x, u.y, 4, u.team)) { this.hurt(f, 17, u.i); f.slow = Math.max(f.slow, 0.7); } }
      }
      if (u.vault) {
        const v = u.vault; v.t += DT;
        const k = Math.min(1, v.t / v.d);
        u.x = v.x0 + (v.x1 - v.x0) * k; u.y = v.y0 + (v.y1 - v.y0) * k;
        if (k === 1) {
          u.vault = null; collide(u, this.ribs); this.emit('boom', 'land', u.x, u.y, 2.4);
          for (const f of this.near(u.x, u.y, 2.4, u.team)) { this.hurt(f, 55, u.i); f.slow = Math.max(f.slow, 1.8); }
          this.cutThings(u, 2.4, 70);
        }
        return;
      }
      if (u.stun > 0) return;
      if (u.whirl) {
        const w = u.whirl; w.hit -= DT; w.t -= DT;
        if (w.hit <= 0) { w.hit = 0.16; for (const f of this.near(u.x, u.y, 1.75, u.team)) this.hurt(f, 27, u.i); this.cutThings(u, 1.75, 27); }
        if (runTo(u, w, 10, DT, this.ribs) || w.t <= 0) u.whirl = null;
        return;
      }
      if (!u.act) {
        const p = u.press || (this.holding(u) ? Object.assign(u.held, { ax: u.input.ax, ay: u.input.ay }) : null);
        u.press = null;
        if (p) this.start(u, p);
      }
      if (u.act) {
        const a = u.act, s = CLASSES[u.cls].skills[a.sk]; a.t += DT;
        if (!a.done && a.t >= s.at) { a.done = true; this.fire(u, a); }
        if (u.act && a.t >= s.cast - 1e-6) u.act = null;
        return; // rooted to the spot while casting
      }
      if (u.dest) {
        if (hyp(u.dest.x - u.x, u.dest.y - u.y) > 0.1) u.face = Math.atan2(u.dest.y - u.y, u.dest.x - u.x);
        if (runTo(u, u.dest, this.speedOf(u), DT, this.ribs)) u.dest = null;
      }
    }

    stepShots() {
      for (const s of this.shots) {
        s.life -= DT;
        if (s.k === 'wave') {
          s.rr += s.sp * DT;
          for (const u of this.foes(s.team)) {
            const d = hyp(u.x - s.x, u.y - s.y);
            if (u.vault || s.hit.has(u.i) || Math.abs(d - s.rr) > 0.9 || Math.abs(angDiff(Math.atan2(u.y - s.y, u.x - s.x), s.a)) > s.half) continue;
            s.hit.set(u.i, 1); this.hurt(u, s.dmg, s.by);
          }
          continue;
        }
        if (s.homing) {
          let best = this.units[s.tg];
          if (!best || !best.alive) {
            best = null; s.tg = -1; let bd = 18;
            for (const f of this.foes(s.team)) { const d = hyp(f.x - s.x, f.y - s.y); if (d < bd) { bd = d; best = f; } }
          }
          if (best) s.a += clamp(angDiff(Math.atan2(best.y - s.y, best.x - s.x), s.a), -4 * DT, 4 * DT);
        }
        if (s.k === 'spout') s.a = s.base + Math.sin(s.ph + s.life * 5) * 0.55;
        s.x += Math.cos(s.a) * s.sp * DT; s.y += Math.sin(s.a) * s.sp * DT;
        for (const u of this.foes(s.team)) {
          if (u.vault || hyp(u.x - s.x, u.y - s.y) > s.r + UNIT_R) continue;
          const last = s.hit.get(u.i);
          if (last !== undefined && (!s.rehit || last - s.life < s.rehit)) continue;
          s.hit.set(u.i, s.life);
          this.hurt(u, s.dmg, s.by);
          if (s.push) this.push(u, Math.cos(s.a), Math.sin(s.a), s.push);
          if (!s.pierce) { s.life = 0; this.emit('puff', s.x, s.y); break; }
        }
        if (s.life <= 0) continue;
        for (const l of this.lamps) {
          if (l.team === s.team || l.hp <= 0 || s.hit.has(l) || hyp(l.x - s.x, l.y - s.y) > s.r + 0.35) continue;
          s.hit.set(l, 0); l.hp -= s.dmg; if (!s.pierce) { s.life = 0; break; }
        }
        // Spouts and ammonites drift over stone. Everything else breaks on it.
        if (s.k === 'spout') continue;
        if (s.k !== 'ammo') for (const o of rocksNear(s.x, s.y, 1)) if (hyp(o.x - s.x, o.y - s.y) < o.r + s.r * 0.4) s.life = 0;
        for (const w of this.ribs) if (w.team !== s.team && hyp(w.x - s.x, w.y - s.y) < w.r + s.r) { w.hp -= s.dmg; s.life = 0; }
        if (s.life <= 0) this.emit('puff', s.x, s.y);
      }
      this.shots = this.shots.filter(s => s.life > 0);
    }

    stepThings() {
      for (const l of this.lamps) {
        l.life -= DT; l.cd -= DT;
        if (l.hp <= 0 || l.life <= 0 || l.cd > 0) continue;
        let best = null, bd = 10;
        for (const f of this.foes(l.team)) { const d = hyp(f.x - l.x, f.y - l.y); if (!f.vault && d < bd && !blocked(l.x, l.y, f.x, f.y)) { bd = d; best = f; } }
        if (best) { l.cd = 0.75; this.emit('zap', l.x, l.y, best.x, best.y); this.hurt(best, 12, l.by); } else l.cd = 0.1;
      }
      this.lamps = this.lamps.filter(l => { const ok = l.hp > 0 && l.life > 0; if (!ok && !l.burst) this.emit('puff', l.x, l.y); return ok; });
      for (const p of this.puddles) {
        p.t += DT;
        if (p.t < 0.15) continue; // spreading
        for (const u of this.near(p.x, p.y, PUDDLE_R - UNIT_R, p.team)) if (!p.hit.has(u.i)) { p.hit.add(u.i); this.hurt(u, 10, p.by); this.stun(u, 0.9); }
      }
      this.puddles = this.puddles.filter(p => p.t < 1.8);
      this.ribs = this.ribs.filter(w => (w.life -= DT) > 0 && w.hp > 0);
    }

    roster() { return this.units.map(u => ({ name: u.name, cls: u.cls, team: u.team, bot: u.bot, max: u.max })); }
    stats() { return this.units.map(u => ({ kills: u.kills, dealt: Math.round(u.dealt), alive: u.alive })); }

    // Compact state for clients. Hands over (and clears) the events since the last call.
    snapshot() {
      const ev = this.events; this.events = [];
      return {
        k: r2(this.t),
        u: this.units.map(u => [r2(u.x), r2(u.y), Math.ceil(u.hp), r2(u.face),
          (u.alive && F.ALIVE) | (u.whirl && F.SPIN) | (u.vault && F.VAULT) | (u.squall > 0 && F.SQUALL) | (u.stun > 0 && F.STUN) | (u.slow > 0 && F.SLOW) | (u.wet && F.WET) | ((u.act || u.press) && F.BUSY),
          Math.ceil(u.shield), u.cd.map(c => Math.round(c * 10) / 10), r2(this.speedOf(u)), u.vault ? r2(u.vault.t / u.vault.d) : 0, this.lockOf(u)]),
        p: this.shots.map(s => [s.id, s.k, r2(s.x), r2(s.y), r2(s.a), s.team, r2(s.rr || 0)]),
        l: this.lamps.map(l => [l.id, r2(l.x), r2(l.y), l.team]),
        w: this.ribs.map(w => [w.id, r2(w.x), r2(w.y), r2(w.life), w.team]),
        f: this.puddles.map(p => [p.id, r2(p.x), r2(p.y), p.team, r2(p.t)]),
        ev,
      };
    }
  }

  // ---- Bots: they play by the same rules, pressing, holding a lock, letting go, teleporting ----
  const RANGE = { mill: 7, lamp: 10, kite: 9, fossil: 13 };

  function think(m, u) {
    const ai = u.ai, foes = m.foes(u.team);
    ai.t = (ai.t || 0) - DT;
    if (!foes.length) { m.setInput(u, idle()); return; }
    const f = m.units[ai.tg];
    if (ai.t > 0 && (!f || f.alive)) { ai.press -= DT; m.setInput(u, ai.i.b === CAST && ai.press <= 0 ? idle() : { ...ai.i }); return; }

    // The last plan is finished: let go and choose the next one.
    let t = foes[0], bs = 1e9;
    for (const o of foes) { const s = hyp(o.x - u.x, o.y - u.y) + o.hp / o.max * 5 + m.rand() * 4; if (s < bs) { bs = s; t = o; } }
    ai.tg = t.i;
    const S = CLASSES[u.cls].skills, d = hyp(t.x - u.x, t.y - u.y), dir = Math.atan2(t.y - u.y, t.x - u.x), low = u.hp / u.max < 0.35;
    const R = tideRadius(m.t + 3), rnd = m.rand();
    const go = (id, secs, x, y, tg = -1, press = secs) => { ai.t = secs; ai.press = press; ai.i = { ax: x, ay: y, b: CAST, n: u.n + 1, sk: S.findIndex(s => s.id === id), tg }; m.setInput(u, { ...ai.i }); };
    const lock = (id, secs) => go(id, secs, t.x + (m.rand() - 0.5), t.y + (m.rand() - 0.5), t.i);
    const tele = (a, dist, rest = 0.31 + m.rand() * 0.12) => {
      let x = u.x + Math.cos(a) * dist, y = u.y + Math.sin(a) * dist; const o = hyp(x, y), lim = Math.max(1, R - 3);
      if (o > lim) { x *= lim / o; y *= lim / o; }
      go('tele', rest, x, y, -1, 0.05); // a tap, not a hold
    };
    const ready = id => u.cd[S.findIndex(s => s.id === id)] <= 0;
    if (hyp(u.x, u.y) > R - 1) return tele(Math.atan2(-u.y, -u.x), 12);
    if (d > 26) { // travel: mostly teleport, sometimes run
      if (rnd < 0.3) { ai.t = 0.5; ai.i = { ...idle(), n: u.n, ax: t.x, ay: t.y, b: RUN }; m.setInput(u, { ...ai.i }); return; }
      return tele(dir + (m.rand() - 0.5) * 0.7, 9 + m.rand() * 4, 0.6 + m.rand() * 0.5); // about the pace of a person clicking
    }
    const want = RANGE[u.cls];
    // Keep moving. Getting out of a lock to dodge is half the game.
    if (!ai.moved && (rnd < 0.45 || low && rnd < 0.65)) {
      ai.moved = true;
      if (u.cls === 'mill') return d > 5 ? lock('tele', 0.3) : tele(m.rand() * 6.28, 7);
      if (d > want + 4) return tele(dir + (m.rand() - 0.5) * 0.8, d - want);
      const side = m.rand() < 0.5 ? 1 : -1;
      return tele(dir + side * (d < want ? 2.2 : 1.4), 6 + m.rand() * 5);
    }
    ai.moved = false;
    const hold = 0.5 + m.rand() * 0.9;
    if (u.cls === 'mill') {
      if (d < 8 && ready('brace')) return go('brace', 0.3, t.x, t.y);
      if (d > 8) return rnd < 0.75 ? lock('tele', 0.3) : ready('vault') && d < 13 ? lock('vault', 0.15) : lock('stone', 0.5);
      return lock(d < 2 && rnd > 0.7 ? 'cut' : 'whirl', hold);
    }
    if (u.cls === 'lamp') {
      const near = m.lamps.filter(l => l.by === u.i && hyp(l.x - t.x, l.y - t.y) < 2.6).length;
      if (near && ready('wick') && (near > 1 || t.hp < 160)) return go('wick', 0.3, t.x, t.y);
      if (rnd > 0.72 && t.stunSafe <= 0) return lock('puddle', 0.42);
      return lock(m.lamps.filter(l => l.by === u.i).length < 5 ? 'lamp' : 'dart', hold);
    }
    if (u.cls === 'kite') {
      if (d < 9 && ready('squall')) return go('squall', 0.4, t.x, t.y);
      if (d < 5 && ready('draft') && rnd > 0.6) return lock('draft', 0.36);
      return lock(d < 14 && rnd < 0.88 ? 'spout' : 'gust', hold);
    }
    if ((low || d < 6) && ready('ward')) return go('ward', 0.3, t.x, t.y);
    if (d < 7 && d > 3 && ready('fence') && rnd > 0.75) return go('fence', 0.4, u.x + Math.cos(dir) * 2.4, u.y + Math.sin(dir) * 2.4);
    if (d > 18) return lock('wave', 0.6);
    return lock(rnd > 0.82 ? 'ammo' : rnd > 0.72 ? 'wave' : 'tusk', hold);
  }

  const BOT_NAMES = ['Bramble', 'Cutter', 'Dory', 'Fathom', 'Gannet', 'Hollis', 'Isobar', 'Jetsam', 'Kelp', 'Limpet', 'Marrow', 'Nettle', 'Oakum', 'Pilchard', 'Quill', 'Rudder'];

  // Tops both crews up to four, giving bots whichever classes that crew is missing.
  function fillRoster(people, rand = Math.random) {
    const out = people.map(p => ({ ...p, bot: false }));
    const names = BOT_NAMES.map(n => [rand(), n]).sort((a, b) => a[0] - b[0]).map(n => n[1]);
    for (const team of [0, 1]) {
      while (out.filter(p => p.team === team).length < 4) {
        const have = out.filter(p => p.team === team).map(p => p.cls), miss = CLASS_IDS.filter(c => !have.includes(c));
        const pool = miss.length ? miss : CLASS_IDS;
        out.push({ name: names.pop(), cls: pool[Math.floor(rand() * pool.length)], team, bot: true });
      }
    }
    return out;
  }

  return { DT, ARENA, UNIT_R, PUDDLE_R, SPAWN, SIGHT, TELE_RANGE, TIDE, RUN, CAST, F, CLASSES, CLASS_IDS, ROCKS, rocksNear, seeded, Match, runTo, tideRadius, cleanInput, fillRoster, idle };
});
