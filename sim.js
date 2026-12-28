// Last Tide: the whole ruleset, run by the server. The Windows game has its own copy in game/core/sim.gd.
// No network and no timers in here.
module.exports = (function () {
  const DT = 1 / 30;
  const EPS = 1e-3;           // timers this close to done are done: never let rounding cost somebody a whole step
  const ARENA = 105;          // island radius in tiles
  const PROTO = 11;            // raised whenever game and server must be updated together
  const WIN_AT = 5;           // rounds a crew needs to take the match
  const SPIN_DMG = 120, SPIN_EVERY = 0.16; // the spin cuts everyone in reach once per turn of the blade, 6.25 times a second, always for the same
  const WHIRL = 10;           // tiles a second at full spin; the nearer the mouse, the slower and tighter you turn
  // Leviathan: body radius, how far out it circles, and its bite and landing damage
  const PETS = { levi: { hp: 900, r: 0.95, orbit: 1.35, bite: 12, every: 1, reach: 2.2, stomp: 20 } };
  // Hit recovery: how long a hit keeps its victim from starting a skill, by what hit them. Core skills hold longest, and
  // a hit of STAGGER or more also knocks a spell out of their hands. Running is slowed meanwhile. Teleport always works
  // and always takes exactly as long. Below zero: never, not even on a swirling target.
  const REC = { whirl: 0.42, slice: 0.7, tusk: 0.5, spout: 0.45, zap: 0.15, ammo: 0.3, wave: -1, storm: 0.06, bomb: 0.5, geyser: 0.4, vault: 0.16 }, STAGGER = 0.3;
  // Next hit delay: once one of these skills touches somebody, that skill cannot touch them again for this many seconds,
  // however many of its shots are on them and whoever threw them. To give it to another shot, add its name here.
  const HIT_DELAY = { spout: 1 };
  const SWELL_R = 2, SWELL_EVERY = 0.6; // a waterspout also bursts outward this often, with no delay between them
  // Swirling, from a live puddle: every hit holds its victim much longer, and even a scratch holds them a little.
  const SWIRL = 4, SWIRL_K = 1.7, SWIRL_MIN = 0.2;
  const UNIT_R = 0.45;        // a character is 0.9 tiles across
  const PUDDLE_R = 3.6, GEYSER_R = 2.9, BOMB_R = 1.5;
  const STORM_R = 4.8, STORM_TIME = 25;
  const LEASH = 56;           // two screens: a lamp goes out when its owner is farther than this
  const SPAWN = 38;           // each crew starts here on both axes, over 100 tiles from the other
  const SIGHT = 24;           // enemies this close to a living crewmate show on the map
  const LOCK_RANGE = LEASH;    // a name-lock snaps two screens away
  const SCREEN = { x: 18, lean: 0.306, up: 18.2, down: 10.3 }; // what a standard 16:9 screen shows around you, in tiles: x to each side, a little more up the screen where it is farther off, and so far up and down
  const TELE_RANGE = SCREEN.x; // from the middle of that screen to its side: the same for everyone and in every direction, whatever shape their own screen is
  const STOMP = 0.32;         // a locked teleport lands this far up the screen from its target on both axes: always just behind them, never to one side
  const VAULT = { range: 11, quick: 0.36, slow: 0.94, low: 0.9, high: 4.6, push: 0.4 }; // seconds and height on the spot, and what the longest leap adds
  const TIDE = { start: 60, end: 210, gone: 240, min: 9 };

  // What the mouse is doing
  const RUN = 1, CAST = 2;
  // Unit flags in snapshots
  const F = { ALIVE: 1, SPIN: 2, VAULT: 4, STORM: 8, STUN: 16, REC: 32, WET: 64, BUSY: 128, SWIRL: 256 };

  // Casting speed, counted the old way: in frames of a 25-frame second. Each class has one value (frames, below) and
  // every cast it makes, Teleport included, takes exactly that long before the next cast can start. A skill with its own
  // frames (the storm lamp, the Mill slice) uses those instead.
  // at: when in the cast the effect happens. The game itself still runs at 30 steps a second; the remainder carries over.
  // Skills marked move (spin, vault) are not casts: they chain out of anything.
  const FPS = 25, frames = n => n / FPS;
  const TELEPORT = { id: 'tele', name: 'Teleport', at: frames(2), cd: 0, text: 'Melt into water and appear at your mouse. No cost and no limit. On a locked enemy you always land right behind them, and the lock ends: click them again to follow.' };
  const CLASSES = {
    mill: {
      name: 'Millwright', role: 'Spinning melee', frames: 12, hp: 2350, speed: 11, left: 3, right: 1,
      blurb: 'He took the blade from a drowned mill and never set it down.',
      skills: [TELEPORT,
        { id: 'whirl', name: 'Mill turn', at: 0, cd: 0, move: true, text: 'Hold and steer the spin with your mouse. The blade cuts everyone in reach just over six times a second, always just as hard. Nothing can stun or stagger you while you spin, and starting to spin breaks you out of both. You travel a little slower than you run. Cannot be locked.' },
        { id: 'vault', name: 'Vault', at: 0, cd: 0, move: true, text: 'Leap to the spot: slow and high over a distance, quick and low where you stand. The landing hurts anyone close, and jolts every enemy on the screen back a step.' },
        { id: 'slice', name: 'Mill slice', frames: 9, cd: 0, text: 'Heavy overhead swings at close range, almost three a second.' },
      ],
    },
    lamp: {
      name: 'Lampwright', role: 'Trap layer', frames: 13, hp: 2300, speed: 11, left: 2, right: 1,
      blurb: 'Keeps the storm in glass, and lets it out near people.',
      skills: [TELEPORT,
        { id: 'lamp', name: 'Storm lamp', frames: 6, at: frames(2), cd: 0, text: 'Plant a lamp that shocks the nearest enemy. Five at most. They go out if you travel 56 tiles away.' },
        { id: 'puddle', name: 'Live puddle', cd: 0, text: 'A wide burst of charged water, as often as you like. Barely hurts, but stuns, and leaves enemies swirling for 4 seconds: every hit then holds them far longer.' },
        { id: 'bomb', name: 'Waterbomb', cd: 0, text: 'Lob a heavy shell of water into the air. The farther you throw it, the longer it takes to come down, so stand close.' },
      ],
    },
    sea: {
      name: 'Sea Channeler', role: 'Storm caster', frames: 13, hp: 2750, speed: 11, left: 2, right: 1,
      blurb: 'The drowned taught her their prayers. The sea answers them.',
      skills: [TELEPORT,
        { id: 'spout', name: 'Waterspout', cd: 0, text: 'A slow, wandering column of black water. It tears at anyone it touches once a second, and bursts outward every 0.6 seconds, hitting everyone around it.' },
        { id: 'storm', name: 'Drowning ring', cd: 0, text: 'A storm of water circles you and batters anyone close. Lasts 25 seconds. Recast it before it ends and it never drops.' },
        { id: 'levi', name: 'Leviathan', cd: 5, text: 'Raise a sea monster twice your size. It crashes down wherever you teleport, then after a few seconds goes hunting nearby. Its body stops an Undertow and gets in the way of a Mill slice.' },
        { id: 'geyser', name: 'Geyser', cd: 10, text: 'The ground bursts under them. Light damage, but it holds them in place. Anyone still swirling from a live puddle is stunned outright.' },
      ],
    },
    fossil: {
      name: 'Floodmancer', role: 'Water caster', frames: 12, hp: 1950, speed: 11, left: 2, right: 1,
      blurb: 'The flood took his whole parish. He taught it to give them back.',
      skills: [TELEPORT,
        { id: 'tusk', name: 'Tide lance', cd: 0, text: 'A long jet of water that hits brutally hard. Straight, and it pierces everyone in line.' },
        { id: 'wave', name: 'Tidal wave', cd: 0, text: 'A wide, breaking wave. Light damage, no recovery. It rolls slowly, and a very long way.' },
        { id: 'ammo', name: 'Undertow', cd: 0, text: 'A slow, heavy ball of churning water that hunts enemies for about 100 tiles, then bursts.' },
      ],
    },
  };
  for (const c of Object.values(CLASSES)) { c.cast = frames(c.frames); c.skills = c.skills.map(s => ({ ...s, cast: s.move ? 0 : s.frames ? frames(s.frames) : c.cast, at: s.at ?? frames(5) })); }
  const CLASS_IDS = Object.keys(CLASSES);
  const OWN = ['x', 'y', 'face', 'n', 'sk', 'lock', 'spent', 'press', 'dest', 'act', 'whirl', 'vault', 'atk', 'spun', 'cd', 'stun', 'stunSafe', 'rec', 'swirl', 'storm', 'wet', 'input'];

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

  // What a player sees at once, measured from the middle of their screen.
  const onScreen = (dx, dy) => { const up = -(dx + dy) * Math.SQRT1_2; return up < SCREEN.up && -up < SCREEN.down && Math.abs(dx - dy) * Math.SQRT1_2 < SCREEN.x + SCREEN.lean * up; };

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
    return { ax: n(m.ax), ay: n(m.ay), b: int(m.b, 0, 2, 0), n: int(m.n, 0, 1e9, 0), sk: int(m.sk, 0, 5, 0), tg: int(m.tg, -1, 1e7, -1) };
  }

  class Match {
    // roster: [{ name, cls, team: 0|1, bot }]
    constructor(roster, rand = Math.random, spawn = SPAWN) {
      this.rand = rand; this.t = -3; this.nextId = 1; this.over = false; this.winner = -1;
      this.shots = []; this.lamps = []; this.fields = []; this.pets = []; this.events = [];
      const seat = [0, 0];
      this.units = roster.map((r, i) => {
        const c = CLASSES[r.cls], s = seat[r.team]++, side = r.team ? 1 : -1, off = (s - 1.5) * 2;
        // Crews start at the far left and far right of the island as you see it.
        const u = {
          i, name: r.name, cls: r.cls, team: r.team, bot: !!r.bot,
          x: side * spawn + off * 0.7, y: -side * spawn + off * 0.7, face: r.team ? Math.PI * 0.75 : -Math.PI * 0.25,
          hp: c.hp, max: c.hp, cd: c.skills.map(() => 0), alive: true,
          input: idle(), n: 0, sk: 0, lock: -1, spent: false, press: null, dest: null, act: null, atk: 0, spun: 0, delays: {}, whirl: null, vault: null,
          stun: 0, stunSafe: 0, rec: 0, swirl: 0, storm: 0, stormHit: 0, wet: false, drown: 0,
          kills: 0, dealt: 0, lastBy: -1, ai: {},
        };
        collide(u);
        return u;
      });
    }

    // Feed one input. Pressing on an enemy locks them until the button comes up: that is the name-lock, and it is
    // enforced here rather than trusted to the client. The skill may be swapped freely while the lock is held.
    setInput(u, i) {
      if (i.b === CAST) {
        const sk = i.sk < CLASSES[u.cls].skills.length ? i.sk : 0;
        if (i.n !== u.n) { u.n = i.n; u.dest = null; u.lock = CLASSES[u.cls].skills[sk].id === 'whirl' ? -1 : this.target(u, i.tg); u.spent = false; u.press = { sk, ax: i.ax, ay: i.ay }; }
        else if (sk !== u.sk) { u.spent = false; if (u.press) u.press.sk = sk; }
        u.sk = sk;
      } else if (i.b === RUN) { u.dest = { x: i.ax, y: i.ay }; u.press = null; }
      u.input = i;
    }
    // What a target number means: 0 to 7 is a fighter, 8 and up a sea creature. Null once it is dead or gone.
    mark(tg) { if (tg < 0) return null; if (tg < 8) { const t = this.units[tg]; return t && t.alive ? t : null; } return this.pets.find(q => q.id === tg - 8 && q.hp > 0) || null; }
    target(u, tg) { const t = this.mark(tg); return t && t.team !== u.team && hyp(t.x - u.x, t.y - u.y) < LOCK_RANGE ? tg : -1; }
    holding(u) { return u.input.b === CAST && u.input.n === u.n; }
    lockOf(u) { return this.holding(u) && CLASSES[u.cls].skills[u.sk].id !== 'whirl' ? u.lock : -1; }

    emit(...e) { this.events.push(e.map(v => (typeof v === 'number' ? r2(v) : v))); }
    foes(team) { return this.units.filter(u => u.alive && u.team !== team); }
    near(x, y, r, team) { return this.foes(team).filter(u => hyp(u.x - x, u.y - y) < r + UNIT_R); }

    // A sea creature takes damage.
    wound(q, amt, by) { if (this.ghost || q.hp <= 0) return; q.hp -= amt; this.emit('phit', q.x, q.y, amt, by, q.k === 'levi' ? 1 : 0); }
    hurt(u, amt, by, rec = 0) {
      if (this.ghost || !u.alive || this.over) return;
      const src = this.units[by];
      if (src) { src.dealt += Math.min(amt, u.hp); u.lastBy = by; }
      u.hp -= amt;
      if (u.swirl > 0 && rec >= 0) rec = Math.max(SWIRL_MIN, rec * SWIRL_K);
      if (rec > 0 && !u.vault && !u.whirl) { // nothing holds back a spinning Millwright
        u.rec = Math.max(u.rec, rec);
        if (rec >= STAGGER && u.act && u.act.sk) { u.act = null; u.atk = 0; }
      }
      this.emit('hit', u.x, u.y, amt, u.i, by);
      if (u.hp <= 0) {
        u.hp = 0; u.alive = false; u.whirl = u.act = u.press = u.dest = null; u.storm = 0;
        const k = this.units[u.lastBy];
        if (k) k.kills++;
        this.emit('kill', u.lastBy, u.i, u.x, u.y);
      }
    }
    // Stunned: no skills and half speed, but you can always walk out, and a Millwright can spin out. A short grace follows each stun.
    stun(u, secs, always = false) {
      if (this.ghost || (u.stunSafe > 0 && !always) || u.vault || u.whirl || !u.alive) return;
      u.stun = secs; u.stunSafe = secs + 0.8; u.act = u.whirl = u.press = null;
      this.emit('stun', u.i);
    }
    // A light push away from somebody, with a moment of hit recovery and no damage.
    shove(u, from, far, rec) {
      if (this.ghost || !u.alive || u.vault || u.whirl) return;
      const dx = u.x - from.x, dy = u.y - from.y, d = hyp(dx, dy), a = d > 0.01 ? Math.atan2(dy, dx) : from.face;
      u.x += Math.cos(a) * far; u.y += Math.sin(a) * far; collide(u);
      u.rec = Math.max(u.rec, u.swirl > 0 ? Math.max(SWIRL_MIN, rec * SWIRL_K) : rec);
    }
    // May this shot hit that target now? If so the hit is noted: once per shot, or by the skill's next hit delay if it has one.
    lands(s, v, key) {
      const wait = HIT_DELAY[s.k];
      if (!wait) { if (s.hit.has(key)) return false; s.hit.set(key, 1); return true; }
      if (v.delays[s.k] > this.t + EPS) return false;
      v.delays[s.k] = this.t + wait; return true;
    }
    shot(u, k, ang, sp, r, dmg, life, extra) {
      this.shots.push({ id: this.nextId++, k, x: u.x + Math.cos(ang) * 0.6, y: u.y + Math.sin(ang) * 0.6, a: ang, sp, r, dmg, life, by: u.i, team: u.team, hit: new Map(), ...extra });
    }

    speedOf(u) { return CLASSES[u.cls].speed * (u.wet ? 0.8 : 1) * (u.stun > 0 ? 0.5 : u.rec > 0 ? 0.35 : 1); }

    // Where a skill lands: the locked target wherever it is now, else the point aimed at.
    aimOf(u, a) {
      const t = this.mark(a.tg);
      if (t && hyp(t.x - u.x, t.y - u.y) < LOCK_RANGE) return { x: t.x, y: t.y };
      a.tg = -1;
      return { x: a.ax, y: a.ay };
    }
    // Turn toward a point, but not for a point under our own feet: that would spin us at random.
    turn(u, a) { if (hyp(a.x - u.x, a.y - u.y) > 0.6) u.face = Math.atan2(a.y - u.y, a.x - u.x); }

    start(u, p) {
      const s = CLASSES[u.cls].skills[p.sk];
      const act = { sk: p.sk, tg: u.lock, ax: p.ax, ay: p.ay, t: 0, n: u.n };
      // Teleport always takes the same whole number of steps, so jumps in a row keep a perfectly even beat.
      if (s.id === 'tele') u.atk = Math.floor(s.cast / DT + 1e-6) * DT;
      else if (!s.move) u.atk = Math.min(0, u.atk) + s.cast;
      if (s.id === 'whirl') { act.tg = -1; u.stun = u.rec = 0; } // the spin breaks out of stuns and hit recovery
      this.turn(u, this.aimOf(u, act));
      u.act = act; u.press = null;
      this.emit('cast', u.i, p.sk);
      if (s.cd) u.cd[p.sk] = s.cd;
    }

    fire(u, act) {
      const s = CLASSES[u.cls].skills[act.sk];
      if (act.tg < 0 && this.holding(u)) { act.ax = u.input.ax; act.ay = u.input.ay; }
      const a = this.aimOf(u, act), dist = hyp(a.x - u.x, a.y - u.y); this.turn(u, a);
      const ang = dist > 0.6 ? Math.atan2(a.y - u.y, a.x - u.x) : u.face, reach = m => { const d = Math.min(dist, m); return { x: u.x + Math.cos(ang) * d, y: u.y + Math.sin(ang) * d }; };
      switch (s.id) {
        case 'tele': {
          // Onto a person: always the same spot, just behind them as you see it, so that down is always where they are.
          const locked = act.tg >= 0, onto = locked && (dist <= TELE_RANGE || onScreen(a.x - u.x, a.y - u.y)), p = onto ? { x: a.x - STOMP, y: a.y - STOMP } : reach(TELE_RANGE), x0 = u.x, y0 = u.y; collide(p);
          if (onto && blocked(p.x, p.y, a.x, a.y)) { p.x = a.x; p.y = a.y; } // never on the far side of a wall from them
          u.x = p.x; u.y = p.y; if (onto) u.face = Math.PI / 4;
          // The lock that brought you here ends, and the button does nothing more until it is pressed again. A press made since keeps its own lock.
          if (act.n === u.n) { u.lock = -1; u.spent = locked; }
          this.emit('tele', x0, y0, u.x, u.y, u.i);
          for (const q of this.pets) if (q.by === u.i) this.crash(q, u);
          break;
        }
        case 'whirl': {
          const m = Math.min(Math.max(1.2, dist), 20);
          u.whirl = { x: u.x + Math.cos(ang) * m, y: u.y + Math.sin(ang) * m, t: m / WHIRL + 0.1, age: 0, n: this.holding(u) ? u.n : -1 };
          break;
        }
        case 'slice':
          for (const f of this.near(u.x, u.y, 2.9, u.team)) {
            if (hyp(f.x - u.x, f.y - u.y) > 0.9 && Math.abs(angDiff(Math.atan2(f.y - u.y, f.x - u.x), ang)) > 0.95) continue;
            if (this.shielded(u, f, 'levi')) this.emit('block', f.x, f.y); else this.hurt(f, 225, u.i, REC.slice);
          }
          this.cutThings(u, 2.9, 225);
          break;
        case 'vault': { const p = reach(VAULT.range); collide(p); const k = Math.min(1, hyp(p.x - u.x, p.y - u.y) / VAULT.range); u.vault = { t: 0, d: VAULT.quick + VAULT.slow * k, h: VAULT.low + VAULT.high * k, x0: u.x, y0: u.y, x1: p.x, y1: p.y }; break; }
        case 'lamp': {
          const p = reach(14), mine = this.lamps.filter(l => l.by === u.i && l.hp > 0); collide(p);
          if (mine.length >= 5) mine[0].hp = 0;
          this.lamps.push({ id: this.nextId++, x: p.x, y: p.y, hp: 260, cd: 0.4, by: u.i, team: u.team });
          break;
        }
        case 'puddle': this.field(u, 'puddle', reach(16), 0.12); break;
        case 'geyser': this.field(u, 'geyser', reach(16), 0.45); break;
        case 'bomb': this.field(u, 'bomb', reach(16), 0.4 + 0.07 * Math.min(dist, 16)); break;
        case 'spout': this.shot(u, 'spout', ang, 3.6, 1.05, 300, 1.9, { pierce: true, base: ang, turn: 0, veer: 0, tick: DT }); break;
        case 'storm': u.storm = STORM_TIME; break;
        case 'levi': this.summon(u); break;
        case 'tusk': this.shot(u, 'tusk', ang, 32, 0.4, 350, 0.9, { pierce: true }); break;
        // One growing arc rather than many shots: no gaps however far it goes. It goes 55 tiles.
        case 'wave': this.shots.push({ id: this.nextId++, k: 'wave', x: u.x, y: u.y, a: ang, sp: 9.6, rr: 0.8, half: 0.55, dmg: 45, life: 5.75, by: u.i, team: u.team, hit: new Map() }); break;
        case 'ammo': this.shot(u, 'ammo', ang, 7.5, 0.5, 125, 13.5, { homing: true, tg: act.tg }); break; // about 100 tiles
      }
    }

    // Something that goes off at a spot after d seconds: a charged puddle, a geyser, a bomb in the air.
    field(u, k, p, d) { collide(p); this.fields.push({ id: this.nextId++, k, x: p.x, y: p.y, t: 0, d, x0: u.x, y0: u.y, by: u.i, team: u.team, done: false }); }

    // ---- The Sea Channeler's leviathan ----
    summon(u) {
      this.pets = this.pets.filter(q => q.by !== u.i); const P = PETS.levi;
      this.pets.push({ id: this.nextId++, k: 'levi', x: u.x, y: u.y, hp: P.hp, max: P.hp, by: u.i, team: u.team, bite: 0.5, stomp: 0, stay: 1.5, side: 0, delays: {} }); this.emit('pet', u.x, u.y, 1);
    }
    // The owner teleported: land on top of them, and on whoever is standing there.
    crash(q, u) {
      q.x = u.x; q.y = u.y; q.stay = 3; if (q.stomp > 0) return;
      const P = PETS[q.k], hit = this.near(q.x, q.y, P.r + 0.6, q.team); this.emit('pet', q.x, q.y, q.k === 'levi' ? 1 : 0);
      if (hit.length) { q.stomp = 0.9; for (const f of hit) this.hurt(f, P.stomp, q.by); }
    }
    // Does a creature of this kind stand between the attacker and this target?
    shielded(u, f, k) {
      const dx = f.x - u.x, dy = f.y - u.y, L = dx * dx + dy * dy; if (L < 0.2) return null;
      return this.pets.find(q => { if (q.k !== k || q.team !== f.team || q.hp <= 0) return false; const w = clamp(((q.x - u.x) * dx + (q.y - u.y) * dy) / L, 0, 1); return w > 0.05 && hyp(u.x + dx * w - q.x, u.y + dy * w - q.y) < PETS[k].r; }) || null;
    }

    cutThings(u, r, dmg, x = u.x, y = u.y) {
      for (const q of this.pets) if (q.team !== u.team && hyp(q.x - x, q.y - y) < r + PETS[q.k].r) this.wound(q, dmg, u.i);
      for (const l of this.lamps) if (l.team !== u.team && hyp(l.x - x, l.y - y) < r + 0.3) l.hp -= dmg;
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
      u.atk = Math.max(-DT, u.atk - DT); u.rec = Math.max(0, u.rec - DT); u.spun = Math.max(-DT, u.spun - DT); u.swirl = Math.max(0, u.swirl - DT);
      u.stun = Math.max(0, u.stun - DT); u.stunSafe = Math.max(0, u.stunSafe - DT);
      u.wet = !u.vault && hyp(u.x, u.y) > tideRadius(this.t);
      if (u.wet) {
        u.drown += DT;
        if (u.drown >= 0.5) { u.drown = 0; this.hurt(u, 26 + 2 * Math.max(0, this.t - TIDE.end), -1); if (!u.alive) return; }
      } else u.drown = 0;

      if (u.storm > 0) {
        u.storm = Math.max(0, u.storm - DT); u.stormHit -= DT;
        if (u.stormHit <= 0) { u.stormHit = 0.5; for (const f of this.near(u.x, u.y, STORM_R, u.team)) if (!blocked(u.x, u.y, f.x, f.y)) this.hurt(f, 36, u.i, REC.storm); this.cutThings(u, STORM_R, 14); }
      }
      if (u.vault) {
        const v = u.vault; v.t += DT;
        const k = Math.min(1, v.t / v.d);
        u.x = v.x0 + (v.x1 - v.x0) * k; u.y = v.y0 + (v.y1 - v.y0) * k;
        if (k === 1) {
          u.vault = null; collide(u); this.emit('boom', 'land', u.x, u.y, 2.4, u.i);
          for (const f of this.near(u.x, u.y, 2.4, u.team)) this.hurt(f, 130, u.i);
          for (const f of this.foes(u.team)) if (onScreen(f.x - u.x, f.y - u.y)) this.shove(f, u, VAULT.push, REC.vault);
          this.cutThings(u, 2.4, 160);
        } else return;
      }
      const skills = CLASSES[u.cls].skills, held = this.holding(u);
      if (u.lock >= 0 && this.target(u, u.lock) < 0) u.lock = -1; // dead, or two screens away
      let want = held ? { sk: u.sk, ax: u.input.ax, ay: u.input.ay } : u.press;
      if (held && u.spent && skills[u.sk].id === 'tele') want = null; // that click has had its jump
      if (want && u.stun > 0 && skills[want.sk].id !== 'whirl') want = null;
      if (u.whirl) {
        const w = u.whirl; w.t -= DT; w.age += DT;
        const steer = held && w.n === u.n && skills[u.sk].id === 'whirl';
        // Another skill, a click to run, or letting go after steering breaks out of the spin at once. A tap runs its course.
        if (w.age > 0.1 && (want ? skills[want.sk].id !== 'whirl' : u.input.b === RUN || (w.n >= 0 && w.age > 0.25))) u.whirl = null;
        else {
          if (steer) { w.x = u.input.ax; w.y = u.input.ay; w.t = 0.1; }
          const d = hyp(w.x - u.x, w.y - u.y), x0 = u.x, y0 = u.y, sp = steer ? Math.min(WHIRL, d * 8) : WHIRL, there = d < 0.05 || runTo(u, w, sp, DT);
          if (d > 0.3) u.face = Math.atan2(w.y - y0, w.x - x0);
          if (u.spun <= 1e-6) {
            u.spun = Math.min(0, u.spun) + SPIN_EVERY; // the remainder carries over, so the rate is exact
            for (const f of this.near(u.x, u.y, 1.9, u.team)) this.hurt(f, SPIN_DMG, u.i, REC.whirl);
            this.cutThings(u, 1.9, SPIN_DMG);
          }
          if (!steer && (there || w.t <= 0)) u.whirl = null;
          if (u.whirl) return;
        }
      }
      if (!u.act && want) {
        const s = skills[want.sk];
        if (u.cd[want.sk] > 0) u.press = null;
        else if ((s.move || u.atk <= EPS) && (s.id === 'tele' || s.id === 'whirl' || u.rec <= 0)) this.start(u, want);
      }
      if (u.act) {
        const a = u.act, s = skills[a.sk]; a.t += DT;
        if (a.t >= s.at - EPS) { u.act = null; this.fire(u, a); }
        return; // rooted only during the wind-up
      }
      if (u.dest && !(held && u.stun <= 0)) {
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
            if (Math.abs(d - s.rr) > 0.9 || Math.abs(angDiff(Math.atan2(u.y - s.y, u.x - s.x), s.a)) > s.half || blocked(s.x, s.y, u.x, u.y) || !this.lands(s, u, u.i)) continue;
            this.hurt(u, s.dmg, s.by, REC.wave);
          }
          for (const q of this.pets) if (q.team !== s.team && Math.abs(hyp(q.x - s.x, q.y - s.y) - s.rr) < 0.9 && Math.abs(angDiff(Math.atan2(q.y - s.y, q.x - s.x), s.a)) < s.half && this.lands(s, q, q)) this.wound(q, s.dmg, s.by);
          continue;
        }
        if (s.homing) {
          let best = this.mark(s.tg);
          if (!best) {
            best = null; s.tg = -1; let bd = 18;
            for (const f of this.foes(s.team)) { const d = hyp(f.x - s.x, f.y - s.y); if (d < bd) { bd = d; best = f; } }
          }
          if (best) s.a += clamp(angDiff(Math.atan2(best.y - s.y, best.x - s.x), s.a), -3 * DT, 3 * DT);
        }
        if (s.k === 'spout') { // it bursts, then staggers on: a new swerve every moment, drawn back toward the way it was sent
          s.tick -= DT; if (s.tick <= EPS) { s.tick += SWELL_EVERY; this.swell(s); }
          s.veer -= DT; if (s.veer <= 0) { s.veer = 0.12 + this.rand() * 0.25; s.turn = (this.rand() - 0.5) * 16; }
          s.a += (s.turn + angDiff(s.base, s.a) * 2) * DT;
        }
        // Fast shots move in two halves so they cannot skip over anyone.
        for (let n = s.sp > 20 ? 2 : 1, k = n; k > 0 && s.life > 0; k--) { s.x += Math.cos(s.a) * s.sp * DT / n; s.y += Math.sin(s.a) * s.sp * DT / n; this.strike(s); }
        if (s.life <= 0) this.emit('puff', s.x, s.y);
      }
      this.shots = this.shots.filter(s => s.life > 0);
    }
    // Everyone around a waterspout, every time.
    swell(s) {
      this.emit('swell', s.x, s.y, s.team);
      for (const f of this.near(s.x, s.y, SWELL_R, s.team)) if (!blocked(s.x, s.y, f.x, f.y)) this.hurt(f, s.dmg, s.by, REC.spout);
      this.cutThings(this.units[s.by], SWELL_R, s.dmg, s.x, s.y);
    }
    strike(s) {
        // Sea creatures stop an Undertow dead. Everything else passes through them, wounding as it goes.
        for (const q of this.pets) if (q.team !== s.team && q.hp > 0 && hyp(q.x - s.x, q.y - s.y) < s.r + PETS[q.k].r) {
          if (!this.lands(s, q, q)) continue;
          this.wound(q, s.dmg, s.by); if (s.k === 'ammo') { s.life = 0; this.emit('block', s.x, s.y); return; }
        }
        for (const u of this.foes(s.team)) {
          if (hyp(u.x - s.x, u.y - s.y) > s.r + UNIT_R || !this.lands(s, u, u.i)) continue;
          this.hurt(u, s.dmg, s.by, REC[s.k]);
          if (!s.pierce) { s.life = 0; break; }
        }
        if (s.life <= 0) return;
        for (const l of this.lamps) {
          if (l.team === s.team || l.hp <= 0 || s.hit.has(l) || hyp(l.x - s.x, l.y - s.y) > s.r + 0.36) continue;
          s.hit.set(l, 0); l.hp -= s.dmg; if (!s.pierce) { s.life = 0; break; }
        }
        // Walls stop everything. An Undertow rolls along them instead, still hunting.
        for (const o of solidsAt(s.x, s.y)) { const g = gap(o, s.x, s.y); if (s.k === 'ammo') { if (g.d < s.r) { s.x += g.nx * (s.r - g.d); s.y += g.ny * (s.r - g.d); } } else if (g.d < s.r * 0.4) s.life = 0; }
    }

    stepThings() {
      for (const l of this.lamps) {
        const own = this.units[l.by]; l.cd -= DT;
        if (!own.alive || hyp(own.x - l.x, own.y - l.y) > LEASH) l.hp = 0;
        if (l.hp <= 0 || l.cd > 0) continue;
        let best = null, bd = 10;
        for (const f of this.foes(l.team)) { const d = hyp(f.x - l.x, f.y - l.y); if (d < bd && !blocked(l.x, l.y, f.x, f.y)) { bd = d; best = f; } }
        if (!best) for (const q of this.pets) { const d = hyp(q.x - l.x, q.y - l.y); if (q.team !== l.team && q.hp > 0 && d < bd) { bd = d; best = q; } } // nobody near: shock a sea creature
        if (best) { l.cd = 0.75; this.emit('zap', l.x, l.y, best.x, best.y, l.team); if (best.k) this.wound(best, 50, l.by); else this.hurt(best, 50, l.by, REC.zap); } else l.cd = 0.1;
      }
      this.lamps = this.lamps.filter(l => { if (l.hp <= 0) this.emit('puff', l.x, l.y); return l.hp > 0; });
      for (const p of this.fields) {
        p.t += DT; if (p.done || p.t < p.d) continue;
        p.done = true; const u = this.units[p.by], R = p.k === 'puddle' ? PUDDLE_R : p.k === 'geyser' ? GEYSER_R : BOMB_R; this.emit('burst', p.k, p.x, p.y, p.team);
        for (const f of this.near(p.x, p.y, R, p.team)) {
          if (f.vault) continue; // sailing over it
          if (p.k === 'puddle') { this.hurt(f, 25, p.by); f.swirl = SWIRL; this.stun(f, 0.7); }
          else if (p.k === 'geyser') { const caught = f.swirl > 0; this.hurt(f, 45, p.by, REC.geyser); if (caught) this.stun(f, 1, true); } else this.hurt(f, 175, p.by, REC.bomb);
        }
        this.cutThings(u, R, p.k === 'puddle' ? 25 : p.k === 'geyser' ? 45 : 175, p.x, p.y);
      }
      this.fields = this.fields.filter(p => p.t < p.d + (p.k === 'bomb' ? 0.1 : 0.9));
      for (const q of this.pets) {
        const own = this.units[q.by], P = PETS[q.k]; if (!own.alive) q.hp = 0; if (q.hp <= 0) continue;
        q.bite -= DT; q.stomp -= DT;
        q.stay -= DT;
        // A few seconds after a teleport it goes for the nearest enemy, putting itself between them and its owner.
        let prey = null, bd = 15; if (q.stay <= 0) for (const f of this.foes(q.team)) { const d = hyp(f.x - own.x, f.y - own.y); if (d < bd) { bd = d; prey = f; } }
        if (prey) { const dx = own.x - prey.x, dy = own.y - prey.y, d = hyp(dx, dy) || 1, k = Math.min(1.6, d) / d; runTo(q, { x: prey.x + dx * k, y: prey.y + dy * k }, 8, DT); }
        else {
          const a = this.t * 1.5, x = own.x + Math.cos(a) * P.orbit, y = own.y + Math.sin(a) * P.orbit, d = hyp(x - q.x, y - q.y), m = Math.min(d, 14 * DT);
          if (d > 22) { q.x = own.x; q.y = own.y; } else if (d > 1e-4) { q.x += (x - q.x) / d * m; q.y += (y - q.y) / d * m; }
        }
        if (q.bite <= 0) { const f = this.near(q.x, q.y, P.reach, q.team)[0]; if (f) { q.bite = P.every; this.emit('bite', q.id, f.x, f.y); this.hurt(f, P.bite, q.by); } else q.bite = 0.1; }
      }
      this.pets = this.pets.filter(q => { if (q.hp <= 0) this.emit('petdead', q.x, q.y, q.k === 'levi' ? 1 : 0); return q.hp > 0; });
    }

    // Somebody left and nobody takes their place.
    forfeit(u) { if (u.alive && !this.over) { u.lastBy = -1; this.hurt(u, 1e9, -1, -1); } }
    roster() { return this.units.map(u => ({ name: u.name, cls: u.cls, team: u.team, bot: u.bot, max: u.max })); }
    stats() { return this.units.map(u => ({ kills: u.kills, dealt: Math.round(u.dealt), alive: u.alive })); }

    // One fighter as sent to clients.
    row(u) {
      return [r2(u.x), r2(u.y), Math.ceil(u.hp), r2(u.face),
        (u.alive && F.ALIVE) | (u.whirl && F.SPIN) | (u.vault && F.VAULT) | (u.storm > 0 && F.STORM) | (u.stun > 0 && F.STUN) | (u.rec > 0 && F.REC) | (u.wet && F.WET) | (u.swirl > 0 && F.SWIRL) | ((u.act || u.press) && F.BUSY),
        Math.ceil(u.storm), u.cd.map(c => Math.round(c * 10) / 10), u.vault ? r2(u.vault.t / u.vault.d) : 0, this.lockOf(u), u.vault ? r2(u.vault.h) : 0];
    }
    // Everything a player's own game needs to carry on simulating their fighter ahead of the server.
    own(u) { return Object.fromEntries(OWN.map(k => [k, u[k]])); }
    // The player's side of that, as the Windows game does it: a match in which only one fighter moves and nobody can be hurt.
    adopt(s, me) {
      this.t = s.k; s.u.forEach((r, i) => { const u = this.units[i]; u.x = r[0]; u.y = r[1]; u.alive = !!(r[4] & F.ALIVE); });
      this.pets = s.m.map(q => ({ id: q[0], k: 'levi', x: q[2], y: q[3], team: q[4], hp: q[5], by: q[6], stomp: 1, delays: {} }));
      Object.assign(this.units[me], structuredClone(s.me));
    }
    foresee(me, input) {
      const u = this.units[me]; this.t += DT; this.setInput(u, input); if (this.t >= 0) this.stepUnit(u);
      const ev = this.events; this.events = []; this.shots = []; this.lamps = []; this.fields = []; return ev;
    }

    // Compact state for clients. Hands over (and clears) the events since the last call.
    snapshot() {
      const ev = this.events; this.events = [];
      return {
        k: Math.round(this.t * 1000) / 1000,
        u: this.units.map(u => this.row(u)),
        p: this.shots.map(s => [s.id, s.k, r2(s.x), r2(s.y), r2(s.a), s.team, r2(s.rr || 0)]),
        l: this.lamps.map(l => [l.id, r2(l.x), r2(l.y), l.team, l.by]),
        f: this.fields.map(p => [p.id, p.k, r2(p.x), r2(p.y), p.team, r2(p.t), r2(p.d), r2(p.x0), r2(p.y0)]),
        m: this.pets.map(q => [q.id, q.k === 'levi' ? 1 : 0, r2(q.x), r2(q.y), q.team, r2(q.hp / q.max), q.by]),
        ev,
      };
    }
  }

  // ---- Bots: they play by the same rules, pressing, holding a lock, letting go, teleporting ----
  const RANGE = { mill: 4, lamp: 9, sea: 4, fossil: 12 };

  const S0 = (u, i) => CLASSES[u.cls].skills[i.sk].id;
  function think(m, u) {
    const ai = u.ai, foes = m.foes(u.team);
    ai.t = (ai.t || 0) - DT;
    if (!foes.length) { m.setInput(u, idle()); return; }
    const f = m.units[ai.tg];
    if (ai.t > 0 && (!f || f.alive)) {
      ai.press -= DT;
      // Spinning: steer small circles around the target, correcting a few times a second as a person would.
      if (f && ai.i.b === CAST && S0(u, ai.i) === 'whirl' && (ai.fix = (ai.fix || 0) - DT) <= 0) { ai.fix = 0.13; const a = Math.atan2(u.y - f.y, u.x - f.x) + 0.75, q = 1.4 + m.rand() * 0.3; ai.i.ax = f.x + Math.cos(a) * q; ai.i.ay = f.y + Math.sin(a) * q; }
      m.setInput(u, ai.i.b === CAST && ai.press <= 0 ? idle() : { ...ai.i }); return; }

    // The last plan is finished: let go and choose the next one.
    let t = foes[0], bs = 1e9;
    for (const o of foes) { const s = hyp(o.x - u.x, o.y - u.y) + o.hp / o.max * 5 + m.rand() * 4; if (s < bs) { bs = s; t = o; } }
    ai.tg = t.i;
    const S = CLASSES[u.cls].skills, d = hyp(t.x - u.x, t.y - u.y), dir = Math.atan2(t.y - u.y, t.x - u.x), low = u.hp / u.max < 0.35;
    const R = tideRadius(m.t + 3), wall = d => blocked(u.x, u.y, t.x, t.y) && d < 20, rnd = m.rand();
    const go = (id, secs, x, y, tg = -1, press = secs) => { ai.t = secs; ai.press = press; ai.i = { ax: x, ay: y, b: CAST, n: u.n + 1, sk: S.findIndex(s => s.id === id), tg }; m.setInput(u, { ...ai.i }); };
    const lock = (id, secs) => go(id, secs, t.x + (m.rand() - 0.5), t.y + (m.rand() - 0.5), t.i);
    const tele = (a, dist, rest = 0.3 + m.rand() * 0.12) => {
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
      if (u.cls === 'mill') return d > 5 ? lock('tele', 0.2) : tele(m.rand() * 6.28, 7);
      if (d > want + 4) return tele(dir + (m.rand() - 0.5) * 0.8, d - want);
      const side = m.rand() < 0.5 ? 1 : -1;
      return tele(dir + side * (d < want ? 2.2 : 1.4), 6 + m.rand() * 5);
    }
    ai.moved = false;
    if (wall(d)) return tele(dir + (m.rand() < 0.5 ? 1 : -1) * 0.8, 8); // no shot through a building, so go round it
    const hold = 0.5 + m.rand() * 0.9;
    if (u.cls === 'mill') {
      if (d > 8) return ready('vault') && d < 13 && rnd < 0.5 ? lock('vault', 0.3) : lock('tele', 0.2);
      return rnd > 0.8 && ready('vault') ? lock('vault', 0.3) : lock(d < 2.4 && rnd > 0.68 ? 'slice' : 'whirl', hold);
    }
    if (u.cls === 'lamp') {
      const near = m.lamps.filter(l => l.by === u.i && hyp(l.x - t.x, l.y - t.y) < 9).length;
      if (near >= 2 && t.stunSafe <= 0 && rnd > 0.3) return lock('puddle', 0.3);
      if (t.stun > 0 || t.swirl > 1) return d > 4 ? lock('tele', 0.2) : lock('bomb', 0.5);
      if (near < 4) return lock('lamp', hold);
      return d > 5 && rnd < 0.4 ? lock('tele', 0.2) : lock(rnd < 0.75 ? 'bomb' : 'puddle', 0.5);
    }
    if (u.cls === 'sea') {
      if (u.storm < 4) return go('storm', 0.3, t.x, t.y);
      if (ready('levi') && !m.pets.some(q => q.by === u.i)) return go('levi', 0.35, t.x, t.y);
      if (ready('geyser') && (t.swirl > 0.5 || rnd > 0.7)) return lock('geyser', 0.3);
      return d > 5 ? lock('tele', 0.2) : lock('spout', hold); // drop on top of them, creature and all
    }
    if (d > 18) return lock('wave', 0.6);
    return lock(rnd > 0.84 ? 'ammo' : rnd > 0.72 ? 'wave' : 'tusk', hold);
  }

  const BOT_NAMES = ['Bramble', 'Cutter', 'Dory', 'Fathom', 'Gannet', 'Hollis', 'Isobar', 'Jetsam', 'Kelp', 'Limpet', 'Marrow', 'Nettle', 'Oakum', 'Pilchard', 'Quill', 'Rudder'];

  // Tops both crews up to four, giving bots whichever classes that crew is missing.
  function fillRoster(people, rand = Math.random) {
    const out = people.map(p => ({ ...p, bot: !!p.bot }));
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

  return { DT, PROTO, WIN_AT, ARENA, SPIN_DMG, WHIRL, SPIN_EVERY, SWIRL, UNIT_R, PUDDLE_R, GEYSER_R, BOMB_R, onScreen, PETS, STORM_R, STORM_TIME, LEASH, REC, FPS, LOCK_RANGE, SPAWN, SIGHT, SCREEN, TELE_RANGE, STOMP, VAULT, HIT_DELAY, SWELL_R, SWELL_EVERY, TIDE, RUN, CAST, F, CLASSES, CLASS_IDS, SOLIDS, gap, hidden, blocked, collide, seeded, Match, runTo, tideRadius, cleanInput, fillRoster, idle };
})();
