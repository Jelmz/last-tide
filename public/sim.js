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
  const STORM_R = 4, STORM_TIME = 25;
  const LEASH = 56;           // two screens: a lamp goes out when its owner is farther than this
  const SPAWN = 38;           // each crew starts here on both axes, over 100 tiles from the other
  const SIGHT = 24;           // enemies this close to a living crewmate show on the map
  const LOCK_RANGE = 32;      // a name-lock snaps beyond this
  const TELE_RANGE = 20;
  const TIDE = { start: 60, end: 210, gone: 240, min: 9 };

  // What the mouse is doing
  const RUN = 1, CAST = 2;
  // Unit flags in snapshots
  const F = { ALIVE: 1, SPIN: 2, VAULT: 4, STORM: 8, STUN: 16, WET: 64, BUSY: 128 };

  // cast: seconds the whole action takes. at: when in it the effect happens. Holding the button repeats it.
  const TELEPORT = { id: 'tele', name: 'Teleport', cast: 0.3, at: 0.14, cd: 0, text: 'Appear at your mouse. No cost and no limit. To chase someone, keep your mouse on them.' };
  const CLASSES = {
    mill: {
      name: 'Millwright', role: 'Spinning melee', hp: 1700, speed: 6, left: 3, right: 1,
      blurb: 'He took the blade from a drowned mill and never set it down.',
      skills: [TELEPORT,
        { id: 'whirl', name: 'Mill turn', cast: 0.1, at: 0.05, cd: 0, text: 'Spin in a line to your mouse, tearing apart everyone on the way. Locked on, you spin through your target.' },
        { id: 'vault', name: 'Vault', cast: 0.1, at: 0.05, cd: 4, text: 'Leap to the spot. Landing near enemies hurts and briefly stuns them.' },
        { id: 'slice', name: 'Mill slice', cast: 0.75, at: 0.32, cd: 0, text: 'One slow, enormous swing at close range.' },
      ],
    },
    lamp: {
      name: 'Lampwright', role: 'Trap layer', hp: 1050, speed: 6, left: 2, right: 1,
      blurb: 'Keeps the storm in glass, and lets it out near people.',
      skills: [TELEPORT,
        { id: 'lamp', name: 'Storm lamp', cast: 0.32, at: 0.12, cd: 0, text: 'Plant a lamp that shocks the nearest enemy. Five at most. They go out if you travel two screens away.' },
        { id: 'puddle', name: 'Live puddle', cast: 0.4, at: 0.16, cd: 0, text: 'Spill a small charged pool, three bodies wide. Anyone who touches it is stunned.' },
      ],
    },
    kite: {
      name: 'Kitekeeper', role: 'Storm caster', hp: 1450, speed: 6, left: 2, right: 1,
      blurb: 'What flies at the end of that line is not a toy.',
      skills: [TELEPORT,
        { id: 'spout', name: 'Waterspout', cast: 0.38, at: 0.15, cd: 0, text: 'A wandering column of black water that tears through everyone it touches.' },
        { id: 'storm', name: 'Drowning ring', cast: 0.45, at: 0.2, cd: 0, text: 'A storm of water circles you and batters anyone close. Lasts 25 seconds. Recast it before it ends and it never drops.' },
      ],
    },
    fossil: {
      name: 'Fossilist', role: 'Bone caster', hp: 1100, speed: 6, left: 2, right: 1,
      blurb: 'Everything buried here still answers to her.',
      skills: [TELEPORT,
        { id: 'tusk', name: 'Tusk lance', cast: 0.4, at: 0.15, cd: 0, text: 'A long bone spear. Straight, fast, and it pierces everyone in line.' },
        { id: 'wave', name: 'Shard wave', cast: 0.6, at: 0.22, cd: 0, text: 'A wide front of bone splinters. Lighter damage, but it rolls on for several screens.' },
        { id: 'ammo', name: 'Ammonite', cast: 0.55, at: 0.22, cd: 0, text: 'A slow, heavy shell that hunts enemies down. Up to four at once.' },
      ],
    },
  };
  const CLASS_IDS = Object.keys(CLASSES);

  const hyp = Math.hypot;
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  const angDiff = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));
  const r2 = v => Math.round(v * 100) / 100;
  const seeded = s => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296;

  // ---- Map: a few large things to hide behind, in mirrored pairs so both crews see the same island ----
  // Boxes have half-sizes hw, hh and a turn a; round things have r. h is height, used to decide what is hidden from view.
  const TYPES = { ship: { hw: 7, hh: 2.3, h: 4 }, chapel: { hw: 5.6, hh: 3.6, h: 6.5 }, house: { hw: 3.5, hh: 2.8, h: 4.6 }, crypt: { hw: 2.7, hh: 2.3, h: 3.3 }, tower: { r: 2.6, h: 8.5 }, tree: { r: 0.85, h: 0 } };
  const SOLIDS = (() => {
    const rnd = seeded(90210), out = [], bound = o => o.r || hyp(o.hw, o.hh);
    const plan = [...Array(6).fill('ship'), ...Array(3).fill('chapel'), ...Array(6).fill('house'), ...Array(3).fill('tower'), ...Array(5).fill('crypt'), ...Array(6).fill('tree')];
    for (const kind of plan) for (let tries = 0; tries < 400; tries++) {
      const x = r2((rnd() * 2 - 1) * (ARENA - 10)), y = r2((rnd() * 2 - 1) * (ARENA - 10)), turn = rnd(), d = hyp(x, y);
      const a = kind === 'ship' ? r2(turn * 3.14) : turn < 0.5 ? 0 : r2(Math.PI / 2), o = { kind, x, y, a, ...TYPES[kind] }, b = bound(o);
      if (d < 9 + b || d > ARENA - 6 - b || hyp(Math.abs(x - y) / 2 - SPAWN, (x + y) / 2) < 8 + b) continue;
      if (out.some(q => hyp(q.x - x, q.y - y) < bound(q) + b + 8) || hyp(2 * x, 2 * y) < 2 * b + 8) continue;
      out.push(o, { ...o, x: -x, y: -y, a: a + Math.PI }); break;
    }
    for (const o of out) { o.b = bound(o); o.cos = Math.cos(o.a); o.sin = Math.sin(o.a); }
    return out;
  })();
  // Signed distance from a point to an object's edge, and the direction straight out of it.
  function gap(o, x, y) {
    const dx = x - o.x, dy = y - o.y;
    if (o.r) { const d = hyp(dx, dy) || 1e-6; return { d: d - o.r, nx: dx / d, ny: dy / d }; }
    const lx = dx * o.cos + dy * o.sin, ly = dy * o.cos - dx * o.sin, qx = Math.abs(lx) - o.hw, qy = Math.abs(ly) - o.hh, sx = lx < 0 ? -1 : 1, sy = ly < 0 ? -1 : 1;
    let nx, ny, d;
    if (qx > 0 && qy > 0) { d = hyp(qx, qy); nx = qx / d * sx; ny = qy / d * sy; } else if (qx > qy) { d = qx; nx = sx; ny = 0; } else { d = qy; nx = 0; ny = sy; }
    return { d, nx: nx * o.cos - ny * o.sin, ny: nx * o.sin + ny * o.cos };
  }
  const CELL = 10, grid = new Map(), NONE = [], cellKey = (a, b) => a * 1000 + b;
  for (const o of SOLIDS) for (let a = Math.floor((o.x - o.b - 2) / CELL); a <= Math.floor((o.x + o.b + 2) / CELL); a++) for (let b = Math.floor((o.y - o.b - 2) / CELL); b <= Math.floor((o.y + o.b + 2) / CELL); b++) { const k = cellKey(a, b); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(o); }
  // Everything within two tiles of a point.
  const solidsAt = (x, y) => grid.get(cellKey(Math.floor(x / CELL), Math.floor(y / CELL))) || NONE;

  function tideRadius(t) {
    if (t < TIDE.start) return ARENA;
    if (t < TIDE.end) return ARENA + (TIDE.min - ARENA) * (t - TIDE.start) / (TIDE.end - TIDE.start);
    return Math.max(0, TIDE.min * (1 - (t - TIDE.end) / (TIDE.gone - TIDE.end)));
  }

  // Push a circle out of anything solid and keep it on the island.
  function collide(p) {
    for (let pass = 0; pass < 2; pass++) for (const o of solidsAt(p.x, p.y)) {
      const g = gap(o, p.x, p.y);
      if (g.d < UNIT_R) { p.x += g.nx * (UNIT_R - g.d); p.y += g.ny * (UNIT_R - g.d); }
    }
    const d = hyp(p.x, p.y);
    if (d > ARENA) { p.x *= ARENA / d; p.y *= ARENA / d; }
  }

  // Run toward a point, following walls around to the far side. True on arrival.
  function runTo(p, dest, speed, dt) {
    let dx = dest.x - p.x, dy = dest.y - p.y; const d = hyp(dx, dy), step = speed * dt;
    if (d <= Math.max(step, 0.05)) { p.x = dest.x; p.y = dest.y; p.side = 0; collide(p); return true; }
    dx /= d; dy /= d;
    let touching = false;
    for (const o of solidsAt(p.x, p.y)) {
      const g = gap(o, p.x, p.y);
      if (g.d > UNIT_R + 0.06 || dx * g.nx + dy * g.ny >= 0) continue;
      if (gap(o, dest.x, dest.y).d < UNIT_R && d < 1.5 + UNIT_R) return true; // clicked on the thing itself
      // Pick a way round once and stick to it, or a long wall would have us pacing back and forth.
      touching = true; p.side ||= dx * -g.ny + dy * g.nx >= 0 ? 1 : -1; dx = -g.ny * p.side; dy = g.nx * p.side;
    }
    if (!touching) p.side = 0;
    p.x += dx * step; p.y += dy * step; collide(p);
    return false;
  }

  function blocked(x0, y0, x1, y1) {
    const L = hyp(x1 - x0, y1 - y0), mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
    for (const o of SOLIDS) {
      if (hyp(o.x - mx, o.y - my) > o.b + L / 2) continue;
      for (let k = 0; k <= L;) { const g = gap(o, x0 + (x1 - x0) * k / (L || 1), y0 + (y1 - y0) * k / (L || 1)); if (g.d < 0.05) return true; k += Math.max(0.3, g.d); }
    }
    return false;
  }
  // Is something tall standing between this spot and the camera? The camera looks from +x +y, 30 degrees up.
  function hidden(x, y) {
    for (const o of SOLIDS) {
      if (!o.h || hyp(o.x - x, o.y - y) > o.b + o.h * 1.8) continue;
      for (let k = 0.3; k < (o.h - 1.1) * 1.73; k += 0.5) if (gap(o, x + k * Math.SQRT1_2, y + k * Math.SQRT1_2).d < 0) return o;
    }
    return null;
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
      this.shots = []; this.lamps = []; this.puddles = []; this.events = [];
      const seat = [0, 0];
      this.units = roster.map((r, i) => {
        const c = CLASSES[r.cls], s = seat[r.team]++, side = r.team ? 1 : -1, off = (s - 1.5) * 2;
        // Crews start at the far left and far right of the island as you see it.
        const u = {
          i, name: r.name, cls: r.cls, team: r.team, bot: !!r.bot,
          x: side * spawn + off * 0.7, y: -side * spawn + off * 0.7, face: r.team ? Math.PI * 0.75 : -Math.PI * 0.25,
          hp: c.hp, max: c.hp, cd: c.skills.map(() => 0), alive: true,
          input: idle(), n: 0, press: null, held: null, dest: null, act: null, whirl: null, vault: null,
          stun: 0, stunSafe: 0, storm: 0, stormHit: 0, wet: false, drown: 0,
          kills: 0, dealt: 0, lastBy: -1, ai: {},
        };
        collide(u);
        return u;
      });
    }

    // Feed one input. A skill press keeps the skill and target it began with until the button comes up:
    // that is the name-lock, and it is enforced here rather than trusted to the client.
    setInput(u, i) {
      if (i.b === CAST && i.n !== u.n) {
        u.n = i.n; u.dest = null;
        const sk = i.sk < CLASSES[u.cls].skills.length ? i.sk : 0;
        u.held = u.press = { sk, tg: this.target(u, i.tg), ax: i.ax, ay: i.ay };
      }
      if (i.b === RUN) { u.dest = { x: i.ax, y: i.ay }; u.press = null; }
      u.input = i;
    }
    target(u, tg) { const t = this.units[tg]; return t && t.alive && t.team !== u.team && hyp(t.x - u.x, t.y - u.y) < LOCK_RANGE ? tg : -1; }
    holding(u) { return u.input.b === CAST && u.input.n === u.n && !!u.held; }
    lockOf(u) { return this.holding(u) ? u.held.tg : -1; }

    emit(...e) { this.events.push(e.map(v => (typeof v === 'number' ? r2(v) : v))); }
    foes(team) { return this.units.filter(u => u.alive && u.team !== team); }
    near(x, y, r, team) { return this.foes(team).filter(u => !u.vault && hyp(u.x - x, u.y - y) < r + UNIT_R); }

    hurt(u, amt, by) {
      if (!u.alive || u.vault || this.over) return;
      const src = this.units[by];
      if (src) { src.dealt += Math.min(amt, u.hp); u.lastBy = by; }
      u.hp -= amt;
      this.emit('hit', u.x, u.y, amt, u.i, by);
      if (u.hp <= 0) {
        u.hp = 0; u.alive = false; u.whirl = u.act = u.press = u.held = u.dest = null; u.storm = 0;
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
    shot(u, k, ang, sp, r, dmg, life, extra) {
      this.shots.push({ id: this.nextId++, k, x: u.x + Math.cos(ang) * 0.6, y: u.y + Math.sin(ang) * 0.6, a: ang, sp, r, dmg, life, by: u.i, team: u.team, hit: new Map(), ...extra });
    }

    speedOf(u) { return CLASSES[u.cls].speed * (u.wet ? 0.8 : 1); }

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
          const p = reach(TELE_RANGE), x0 = u.x, y0 = u.y; collide(p);
          u.x = p.x; u.y = p.y;
          act.hold.tg = -1; // a lock is good for one jump; the next needs the mouse on them again
          this.emit('tele', x0, y0, u.x, u.y, u.i);
          break;
        }
        case 'whirl': {
          const d = act.tg >= 0 ? dist + 2.2 : Math.max(1.5, dist), m = Math.min(d, 15);
          u.whirl = { x: u.x + Math.cos(ang) * m, y: u.y + Math.sin(ang) * m, hit: 0, t: m / 10 + 0.15 };
          break;
        }
        case 'slice':
          for (const f of this.near(u.x, u.y, 2.6, u.team)) if (Math.abs(angDiff(Math.atan2(f.y - u.y, f.x - u.x), ang)) < 0.9) this.hurt(f, 330, u.i);
          this.cutThings(u, 2.6, 330);
          break;
        case 'vault': { const p = reach(13); collide(p); u.vault = { t: 0, d: 0.6, x0: u.x, y0: u.y, x1: p.x, y1: p.y }; break; }
        case 'lamp': {
          const p = reach(14), mine = this.lamps.filter(l => l.by === u.i && l.hp > 0); collide(p);
          if (mine.length >= 5) mine[0].hp = 0;
          this.lamps.push({ id: this.nextId++, x: p.x, y: p.y, hp: 160, cd: 0.45, by: u.i, team: u.team });
          break;
        }
        case 'puddle': { const p = reach(16); collide(p); this.puddles.push({ id: this.nextId++, x: p.x, y: p.y, t: 0, by: u.i, team: u.team, hit: new Set() }); break; }
        case 'spout': this.shot(u, 'spout', ang, 9.5, 0.9, 135, 2.3, { pierce: true, rehit: 0.4, base: ang, ph: this.rand() * 6.28 }); break;
        case 'storm': u.storm = STORM_TIME; break;
        case 'tusk': this.shot(u, 'tusk', ang, 24, 0.35, 150, 1.1, { pierce: true }); break;
        // One growing arc rather than many shots: no gaps however far it goes. 80 tiles is about three screens.
        case 'wave': this.shots.push({ id: this.nextId++, k: 'wave', x: u.x, y: u.y, a: ang, sp: 17, rr: 0.8, half: 0.55, dmg: 55, life: 4.7, by: u.i, team: u.team, hit: new Map() }); break;
        case 'ammo': {
          const mine = this.shots.filter(o => o.k === 'ammo' && o.by === u.i);
          if (mine.length >= 4) mine[0].life = 0;
          this.shot(u, 'ammo', ang, 5.4, 0.45, 130, 10, { homing: true, tg: act.tg });
          break;
        }
      }
    }

    cutThings(u, r, dmg) {
      for (const l of this.lamps) if (l.team !== u.team && hyp(l.x - u.x, l.y - u.y) < r + 0.3) l.hp -= dmg;
    }

    step() {
      this.t += DT;
      if (this.t < 0) return;
      // Take turns going first, or one crew would win every close exchange.
      this.flip = !this.flip;
      const order = this.flip ? this.units : [...this.units].reverse();
      for (const u of order) if (u.alive && u.bot) think(this, u);
      for (const u of order) if (u.alive) this.stepUnit(u);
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
      u.stun = Math.max(0, u.stun - DT); u.stunSafe = Math.max(0, u.stunSafe - DT);
      u.wet = !u.vault && hyp(u.x, u.y) > tideRadius(this.t);
      if (u.wet) {
        u.drown += DT;
        if (u.drown >= 0.5) { u.drown = 0; this.hurt(u, 26 + 2 * Math.max(0, this.t - TIDE.end), -1); if (!u.alive) return; }
      } else u.drown = 0;

      if (u.storm > 0) {
        u.storm = Math.max(0, u.storm - DT); u.stormHit -= DT;
        if (u.stormHit <= 0) { u.stormHit = 0.5; for (const f of this.near(u.x, u.y, STORM_R, u.team)) if (!blocked(u.x, u.y, f.x, f.y)) this.hurt(f, 40, u.i); this.cutThings(u, STORM_R, 14); }
      }
      if (u.vault) {
        const v = u.vault; v.t += DT;
        const k = Math.min(1, v.t / v.d);
        u.x = v.x0 + (v.x1 - v.x0) * k; u.y = v.y0 + (v.y1 - v.y0) * k;
        if (k === 1) {
          u.vault = null; collide(u); this.emit('boom', 'land', u.x, u.y, 2.4);
          for (const f of this.near(u.x, u.y, 2.4, u.team)) { this.hurt(f, 110, u.i); this.stun(f, 0.45); }
          this.cutThings(u, 2.4, 160);
        }
        return;
      }
      if (u.stun > 0) return;
      if (u.whirl) {
        const w = u.whirl; w.hit -= DT; w.t -= DT;
        if (w.hit <= 0) { w.hit = 0.16; for (const f of this.near(u.x, u.y, 1.75, u.team)) this.hurt(f, 98, u.i); this.cutThings(u, 1.75, 98); }
        if (runTo(u, w, 10, DT) || w.t <= 0) u.whirl = null;
        return;
      }
      if (!u.act) {
        let p = u.press;
        if (!p && this.holding(u)) {
          p = Object.assign(u.held, { ax: u.input.ax, ay: u.input.ay });
          if (p.sk === 0) p.tg = this.target(u, u.input.tg); // teleport never stays locked: it goes where the mouse is now
        }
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
        if (runTo(u, u.dest, this.speedOf(u), DT)) u.dest = null;
      }
    }

    stepShots() {
      for (const s of this.shots) {
        s.life -= DT;
        if (s.k === 'wave') {
          s.rr += s.sp * DT;
          for (const u of this.foes(s.team)) {
            const d = hyp(u.x - s.x, u.y - s.y);
            if (u.vault || s.hit.has(u.i) || Math.abs(d - s.rr) > 0.9 || Math.abs(angDiff(Math.atan2(u.y - s.y, u.x - s.x), s.a)) > s.half || blocked(s.x, s.y, u.x, u.y)) continue;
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
          if (!s.pierce) { s.life = 0; this.emit('puff', s.x, s.y); break; }
        }
        if (s.life <= 0) continue;
        for (const l of this.lamps) {
          if (l.team === s.team || l.hp <= 0 || s.hit.has(l) || hyp(l.x - s.x, l.y - s.y) > s.r + 0.35) continue;
          s.hit.set(l, 0); l.hp -= s.dmg; if (!s.pierce) { s.life = 0; break; }
        }
        // Walls stop everything. An ammonite rolls along them instead, still hunting.
        for (const o of solidsAt(s.x, s.y)) { const g = gap(o, s.x, s.y); if (s.k === 'ammo') { if (g.d < s.r) { s.x += g.nx * (s.r - g.d); s.y += g.ny * (s.r - g.d); } } else if (g.d < s.r * 0.4) s.life = 0; }
        if (s.life <= 0) this.emit('puff', s.x, s.y);
      }
      this.shots = this.shots.filter(s => s.life > 0);
    }

    stepThings() {
      for (const l of this.lamps) {
        const own = this.units[l.by]; l.cd -= DT;
        if (!own.alive || hyp(own.x - l.x, own.y - l.y) > LEASH) l.hp = 0;
        if (l.hp <= 0 || l.cd > 0) continue;
        let best = null, bd = 10;
        for (const f of this.foes(l.team)) { const d = hyp(f.x - l.x, f.y - l.y); if (!f.vault && d < bd && !blocked(l.x, l.y, f.x, f.y)) { bd = d; best = f; } }
        if (best) { l.cd = 0.75; this.emit('zap', l.x, l.y, best.x, best.y); this.hurt(best, 38, l.by); } else l.cd = 0.1;
      }
      this.lamps = this.lamps.filter(l => { if (l.hp <= 0) this.emit('puff', l.x, l.y); return l.hp > 0; });
      for (const p of this.puddles) {
        p.t += DT;
        if (p.t < 0.15) continue; // spreading
        for (const u of this.near(p.x, p.y, PUDDLE_R - UNIT_R, p.team)) if (!p.hit.has(u.i)) { p.hit.add(u.i); this.hurt(u, 45, p.by); this.stun(u, 0.9); }
      }
      this.puddles = this.puddles.filter(p => p.t < 1.8);
    }

    roster() { return this.units.map(u => ({ name: u.name, cls: u.cls, team: u.team, bot: u.bot, max: u.max })); }
    stats() { return this.units.map(u => ({ kills: u.kills, dealt: Math.round(u.dealt), alive: u.alive })); }

    // Compact state for clients. Hands over (and clears) the events since the last call.
    snapshot() {
      const ev = this.events; this.events = [];
      return {
        k: r2(this.t),
        u: this.units.map(u => [r2(u.x), r2(u.y), Math.ceil(u.hp), r2(u.face),
          (u.alive && F.ALIVE) | (u.whirl && F.SPIN) | (u.vault && F.VAULT) | (u.storm > 0 && F.STORM) | (u.stun > 0 && F.STUN) | (u.wet && F.WET) | ((u.act || u.press) && F.BUSY),
          Math.ceil(u.storm), u.cd.map(c => Math.round(c * 10) / 10), r2(this.speedOf(u)), u.vault ? r2(u.vault.t / u.vault.d) : 0, this.lockOf(u)]),
        p: this.shots.map(s => [s.id, s.k, r2(s.x), r2(s.y), r2(s.a), s.team, r2(s.rr || 0)]),
        l: this.lamps.map(l => [l.id, r2(l.x), r2(l.y), l.team]),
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
    const R = tideRadius(m.t + 3), wall = d => blocked(u.x, u.y, t.x, t.y) && d < 20, rnd = m.rand();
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
    if (wall(d)) return tele(dir + (m.rand() < 0.5 ? 1 : -1) * 0.8, 8); // no shot through a building, so go round it
    const hold = 0.5 + m.rand() * 0.9;
    if (u.cls === 'mill') {
      if (d > 8) return ready('vault') && d < 13 && rnd < 0.5 ? lock('vault', 0.15) : lock('tele', 0.3);
      return lock(d < 2.4 && (t.stun > 0.2 || rnd > 0.8) ? 'slice' : 'whirl', hold);
    }
    if (u.cls === 'lamp') {
      if (t.stunSafe <= 0 && rnd > 0.6) return lock('puddle', 0.42);
      return lock(m.lamps.filter(l => l.by === u.i && hyp(l.x - t.x, l.y - t.y) < 9).length < 5 ? 'lamp' : 'puddle', hold);
    }
    if (u.cls === 'kite') return u.storm < 4 ? go('storm', 0.46, t.x, t.y) : lock('spout', hold);
    if (d > 18) return lock('wave', 0.6);
    return lock(rnd > 0.84 ? 'ammo' : rnd > 0.72 ? 'wave' : 'tusk', hold);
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

  return { DT, ARENA, UNIT_R, PUDDLE_R, STORM_R, STORM_TIME, LEASH, SPAWN, SIGHT, TELE_RANGE, TIDE, RUN, CAST, F, CLASSES, CLASS_IDS, SOLIDS, gap, hidden, blocked, collide, seeded, Match, runTo, tideRadius, cleanInput, fillRoster, idle };
});
