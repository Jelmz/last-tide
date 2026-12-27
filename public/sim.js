// Last Tide: the whole ruleset. Runs unchanged in Node (server) and the browser
// (practice mode, movement prediction). No DOM, no network, no timers in here.
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make();
  else root.Sim = make();
})(typeof self !== 'undefined' ? self : this, function () {
  const DT = 1 / 30;
  const ARENA = 21;
  const UNIT_R = 0.45;
  const TIDE = { start: 45, end: 125, gone: 145, min: 3.5 };

  // Button bits
  const B = { PRIMARY: 1, SECONDARY: 2, Q: 4, E: 8 };
  // Unit flags in snapshots
  const F = { ALIVE: 1, SPIN: 2, VAULT: 4, SQUALL: 8, ROOT: 16, SLOW: 32, WET: 64 };

  const CLASSES = {
    mill: {
      name: 'Millwright', role: 'Spinning melee', hp: 620, speed: 5.1, color: '#c8622d',
      blurb: 'Carries the sails of a wrecked windmill and turns with them.',
      skills: [
        { name: 'Sail cut', cd: 0.5, cost: 0, text: 'Sweep the sails across everyone in front of you.' },
        { name: 'Mill turn', cd: 0, cost: 0, text: 'Hold to spin. You move faster, shrug off slows and cut everyone you pass through. Drains energy.' },
        { name: 'Vault', cd: 7, cost: 15, text: 'Leap to the target spot. The landing hurts and slows.' },
        { name: 'Brace', cd: 14, cost: 20, text: 'Shield yourself and nearby allies.' },
      ],
    },
    lamp: {
      name: 'Lampwright', role: 'Trap layer', hp: 460, speed: 4.9, color: '#5b4b9a',
      blurb: 'Plants storm lamps that do the fighting, then breaks them.',
      skills: [
        { name: 'Glass dart', cd: 0.42, cost: 0, text: 'A quick, sharp throw.' },
        { name: 'Storm lamp', cd: 0.5, cost: 24, text: 'Plant a lamp that shocks the nearest enemy. Up to four at once.' },
        { name: 'Overwick', cd: 9, cost: 10, text: 'Burst all your lamps at once.' },
        { name: 'Slip', cd: 8, cost: 10, text: 'Dash away and leave a flare that pins enemies in place.' },
      ],
    },
    kite: {
      name: 'Kitekeeper', role: 'Wind caster', hp: 580, speed: 4.8, color: '#16808a',
      blurb: 'Flies a red kite and lets the weather off its string.',
      skills: [
        { name: 'Gust', cd: 0.48, cost: 0, text: 'A blade of air that nudges its target back.' },
        { name: 'Waterspout', cd: 0.4, cost: 19, text: 'A wandering column that passes through everything it hits.' },
        { name: 'Squall', cd: 13, cost: 25, text: 'A storm circles you, slowing and battering anyone close.' },
        { name: 'Backdraft', cd: 8, cost: 15, text: 'Blow enemies away and swat their shots out of the air.' },
      ],
    },
    fossil: {
      name: 'Fossilist', role: 'Bone caster', hp: 480, speed: 4.6, color: '#8a3c64',
      blurb: 'Digs old bones from the cliff and throws them back at the living.',
      skills: [
        { name: 'Tusk', cd: 0.6, cost: 0, text: 'A long bone lance that pierces everyone in line.' },
        { name: 'Ammonite', cd: 0.7, cost: 27, text: 'A spinning shell that hunts the nearest enemy.' },
        { name: 'Rib fence', cd: 11, cost: 20, text: 'Raise a curved wall of whale ribs that blocks bodies and shots.' },
        { name: 'Shell ward', cd: 13, cost: 15, text: 'Harden your shell to soak up damage.' },
      ],
    },
  };
  const CLASS_IDS = Object.keys(CLASSES);

  // Sea stacks. Every stack has a twin through the centre so both crews see the same map.
  const HALF = [[6.5, -1.5, 1.2], [1.5, 7.5, 1.4], [11, 6, 1.5], [4, -11.5, 1.3], [13.5, -3.5, 1.1], [-6.5, -7, 1.1], [7, 14, 1.2]];
  const ROCKS = HALF.flatMap(([x, y, r]) => [{ x, y, r }, { x: -x, y: -y, r }]);

  const hyp = Math.hypot;
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  const angDiff = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));
  const r2 = v => Math.round(v * 100) / 100;

  function tideRadius(t) {
    if (t < TIDE.start) return ARENA;
    if (t < TIDE.end) return ARENA + (TIDE.min - ARENA) * (t - TIDE.start) / (TIDE.end - TIDE.start);
    return Math.max(0, TIDE.min * (1 - (t - TIDE.end) / (TIDE.gone - TIDE.end)));
  }

  // Push a circle out of rocks and ribs and keep it on the island.
  function collide(p, ribs) {
    for (let pass = 0; pass < 2; pass++) {
      for (const list of [ROCKS, ribs]) {
        for (const o of list) {
          const dx = p.x - o.x, dy = p.y - o.y, min = o.r + UNIT_R, d = hyp(dx, dy);
          if (d >= min) continue;
          if (d < 1e-6) { p.x += min; continue; }
          p.x = o.x + dx / d * min; p.y = o.y + dy / d * min;
        }
      }
    }
    const d = hyp(p.x, p.y);
    if (d > ARENA) { p.x *= ARENA / d; p.y *= ARENA / d; }
  }

  function walk(p, mx, my, speed, dt, ribs) {
    const m = hyp(mx, my);
    if (m > 1) { mx /= m; my /= m; }
    p.x += mx * speed * dt; p.y += my * speed * dt;
    collide(p, ribs);
  }

  function blocked(x0, y0, x1, y1, ribs) {
    const dx = x1 - x0, dy = y1 - y0, L = dx * dx + dy * dy || 1;
    for (const list of [ROCKS, ribs]) for (const o of list) {
      const k = clamp(((o.x - x0) * dx + (o.y - y0) * dy) / L, 0, 1);
      if (hyp(x0 + dx * k - o.x, y0 + dy * k - o.y) < o.r + 0.15) return true;
    }
    return false;
  }

  const idle = () => ({ x: 0, y: 0, ax: 0, ay: 0, b: 0 });

  function cleanInput(m) {
    const n = (v, lim) => (typeof v === 'number' && Number.isFinite(v) ? clamp(v, -lim, lim) : 0);
    return { x: n(m.x, 1), y: n(m.y, 1), ax: n(m.ax, 99), ay: n(m.ay, 99), b: (m.b | 0) & 15 };
  }

  class Match {
    // roster: [{ name, cls, team: 0|1, bot }]
    constructor(roster, rand = Math.random) {
      this.rand = rand; this.t = -3; this.nextId = 1; this.over = false; this.winner = -1;
      this.shots = []; this.lamps = []; this.ribs = []; this.flares = []; this.events = [];
      const seat = [0, 0];
      this.units = roster.map((r, i) => {
        const c = CLASSES[r.cls], s = seat[r.team]++, side = r.team ? 1 : -1, off = (s - 1.5) * 1.9;
        // Crews start at the left and right of the screen, facing each other.
        return {
          i, name: r.name, cls: r.cls, team: r.team, bot: !!r.bot,
          x: side * 12 + off * 0.7, y: -side * 12 + off * 0.7, face: r.team ? Math.PI * 0.75 : -Math.PI * 0.25,
          hp: c.hp, max: c.hp, en: 100, cd: [0, 0, 0, 0], alive: true, spin: false, spinHit: 0,
          vault: null, dash: null, root: 0, slow: 0, shield: 0, shieldT: 0, squall: 0, squallHit: 0,
          kx: 0, ky: 0, wet: false, kills: 0, dealt: 0, lastBy: -1, input: idle(), ai: {},
        };
      });
    }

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
        u.hp = 0; u.alive = false; u.spin = false; u.squall = 0; u.dash = null;
        const k = this.units[u.lastBy];
        if (k) k.kills++;
        this.emit('kill', u.lastBy, u.i, u.x, u.y);
      }
    }
    push(u, dx, dy, force) { const d = hyp(dx, dy) || 1; u.kx += dx / d * force; u.ky += dy / d * force; }

    shot(u, kind, ang, speed, r, dmg, life, extra) {
      this.shots.push({
        id: this.nextId++, k: kind, x: u.x + Math.cos(ang) * 0.6, y: u.y + Math.sin(ang) * 0.6, a: ang, sp: speed,
        r, dmg, life, by: u.i, team: u.team, hit: new Map(), ...extra,
      });
    }

    speedOf(u) {
      let s = CLASSES[u.cls].speed;
      if (u.spin) return s * 1.18;
      if (u.root > 0) return 0;
      if (u.slow > 0) s *= 0.65;
      if (u.wet) s *= 0.8;
      return s;
    }

    cast(u, slot) {
      const sk = CLASSES[u.cls].skills[slot];
      if (u.cd[slot] > 0 || u.en < sk.cost) return;
      const inp = u.input, dx = inp.ax - u.x, dy = inp.ay - u.y, ang = u.face, dist = hyp(dx, dy);
      const reach = m => { const d = Math.min(dist, m); return { x: u.x + Math.cos(ang) * d, y: u.y + Math.sin(ang) * d }; };
      switch (u.cls + slot) {
        case 'mill0':
          for (const f of this.near(u.x, u.y, 1.9, u.team))
            if (Math.abs(angDiff(Math.atan2(f.y - u.y, f.x - u.x), ang)) < 1.15) this.hurt(f, 17, u.i);
          this.cutThings(u, 1.9, 17);
          break;
        case 'mill2': {
          const p = reach(7.5); collide(p, this.ribs);
          u.vault = { t: 0, d: 0.55, x0: u.x, y0: u.y, x1: p.x, y1: p.y }; u.spin = false;
          break;
        }
        case 'mill3':
          for (const a of this.units) if (a.alive && a.team === u.team && hyp(a.x - u.x, a.y - u.y) < 5) { a.shield = Math.max(a.shield, a === u ? 105 : 70); a.shieldT = 5; }
          break;
        case 'lamp0': this.shot(u, 'dart', ang, 15, 0.2, 12, 0.65); break;
        case 'lamp1': {
          const p = reach(6), mine = this.lamps.filter(l => l.by === u.i);
          collide(p, this.ribs);
          if (mine.length >= 4) mine[0].hp = 0;
          this.lamps.push({ id: this.nextId++, x: p.x, y: p.y, hp: 45, life: 13, cd: 0.6, by: u.i, team: u.team });
          break;
        }
        case 'lamp2': {
          const mine = this.lamps.filter(l => l.by === u.i && l.hp > 0);
          if (!mine.length) return;
          for (const l of mine) { l.hp = 0; l.burst = true; this.boom('lamp', l.x, l.y, 2.5, 24, u); }
          break;
        }
        case 'lamp3': {
          this.flares.push({ id: this.nextId++, x: u.x, y: u.y, t: 0.45, by: u.i, team: u.team });
          const mv = hyp(inp.x, inp.y) > 0.1 ? Math.atan2(inp.y, inp.x) : ang + Math.PI;
          u.dash = { t: 0.22, vx: Math.cos(mv) * 22, vy: Math.sin(mv) * 22 };
          u.root = 0;
          break;
        }
        case 'kite0': this.shot(u, 'gust', ang, 13, 0.4, 12, 0.6, { push: 3.5 }); break;
        case 'kite1': this.shot(u, 'spout', ang, 5.6, 0.75, 15, 2, { pierce: true, rehit: 0.45, base: ang, ph: this.rand() * 6.28 }); break;
        case 'kite2': u.squall = 6; u.squallHit = 0; break;
        case 'kite3':
          for (const f of this.near(u.x, u.y, 4.6, u.team))
            if (Math.abs(angDiff(Math.atan2(f.y - u.y, f.x - u.x), ang)) < 0.95) { this.hurt(f, 12, u.i); this.push(f, f.x - u.x, f.y - u.y, 17); f.slow = Math.max(f.slow, 1); }
          for (const s of this.shots)
            if (s.team !== u.team && hyp(s.x - u.x, s.y - u.y) < 5 && Math.abs(angDiff(Math.atan2(s.y - u.y, s.x - u.x), ang)) < 1.1) s.life = 0;
          break;
        case 'fossil0': this.shot(u, 'tusk', ang, 17, 0.25, 15, 0.62, { pierce: true }); break;
        case 'fossil1': this.shot(u, 'ammo', ang, 8, 0.35, 26, 1.7, { homing: true }); break;
        case 'fossil2': {
          const p = reach(6.5);
          for (let n = -3; n <= 3; n++) {
            const a = ang + n * 0.27, rx = p.x + (Math.cos(a) - Math.cos(ang)) * 3, ry = p.y + (Math.sin(a) - Math.sin(ang)) * 3;
            // Never raise a rib on top of somebody, so nobody can be shoved through a rock.
            if (this.units.some(o => o.alive && hyp(o.x - rx, o.y - ry) < 0.85) || hyp(rx, ry) > ARENA) continue;
            this.ribs.push({ id: this.nextId++, x: rx, y: ry, r: 0.42, hp: 40, life: 5, team: u.team });
          }
          break;
        }
        case 'fossil3': u.shield = Math.max(u.shield, 125); u.shieldT = 5; break;
      }
      u.en -= sk.cost; u.cd[slot] = sk.cd;
      this.emit('cast', u.i, slot);
    }

    boom(kind, x, y, r, dmg, by) { this.emit('boom', kind, x, y, r); for (const f of this.near(x, y, r, by.team)) this.hurt(f, dmg, by.i); }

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
      const c = CLASSES[u.cls], inp = u.input;
      for (let n = 0; n < 4; n++) u.cd[n] = Math.max(0, u.cd[n] - DT);
      u.root = Math.max(0, u.root - DT); u.slow = Math.max(0, u.slow - DT);
      u.shieldT -= DT; if (u.shieldT <= 0) u.shield = 0;
      const R = tideRadius(this.t);
      u.wet = !u.vault && hyp(u.x, u.y) > R;
      if (u.wet) {
        u.drown = (u.drown || 0) + DT;
        if (u.drown >= 0.5) { u.drown = 0; this.hurt(u, 12 + Math.max(0, this.t - TIDE.end) * 0.8, -1); if (!u.alive) return; }
      } else u.drown = 0;

      if (u.vault) {
        const v = u.vault; v.t += DT;
        const k = Math.min(1, v.t / v.d);
        u.x = v.x0 + (v.x1 - v.x0) * k; u.y = v.y0 + (v.y1 - v.y0) * k;
        if (k === 1) {
          u.vault = null; collide(u, this.ribs);
          this.emit('boom', 'land', u.x, u.y, 2.2);
          for (const f of this.near(u.x, u.y, 2.2, u.team)) { this.hurt(f, 18, u.i); f.slow = Math.max(f.slow, 1.6); }
          this.cutThings(u, 2.2, 30);
        }
        return;
      }
      if (hyp(inp.ax - u.x, inp.ay - u.y) > 0.05) u.face = Math.atan2(inp.ay - u.y, inp.ax - u.x);

      // Mill turn is a channel, so it lives here rather than in cast().
      if (u.cls === 'mill') {
        const want = !!(inp.b & B.SECONDARY);
        if (!u.spin && want && u.en >= 15) { u.spin = true; u.spinHit = 0; this.emit('cast', u.i, 1); }
        if (u.spin && (!want || u.en <= 0)) u.spin = false;
      }
      if (u.spin) {
        u.en = Math.max(0, u.en - 25 * DT); u.spinHit -= DT;
        if (u.spinHit <= 0) {
          u.spinHit = 0.25;
          for (const f of this.near(u.x, u.y, 1.7, u.team)) this.hurt(f, 9.5, u.i);
          this.cutThings(u, 1.7, 9.5);
        }
      } else u.en = Math.min(100, u.en + 13 * DT);

      if (u.dash) {
        u.x += u.dash.vx * DT; u.y += u.dash.vy * DT; collide(u, this.ribs);
        if ((u.dash.t -= DT) <= 0) u.dash = null;
      } else walk(u, inp.x, inp.y, this.speedOf(u), DT, this.ribs);
      if (u.kx || u.ky) {
        u.x += u.kx * DT; u.y += u.ky * DT; collide(u, this.ribs);
        u.kx *= 0.86; u.ky *= 0.86; if (hyp(u.kx, u.ky) < 0.3) u.kx = u.ky = 0;
      }

      if (u.squall > 0) {
        u.squall -= DT; u.squallHit -= DT;
        if (u.squallHit <= 0) { u.squallHit = 0.5; for (const f of this.near(u.x, u.y, 3.1, u.team)) { this.hurt(f, 7, u.i); f.slow = Math.max(f.slow, 0.7); } }
      }
      if (!u.spin) {
        if (inp.b & B.E) this.cast(u, 3);
        if (inp.b & B.Q) this.cast(u, 2);
        if (!u.vault && !u.dash) {
          if (inp.b & B.SECONDARY && u.cls !== 'mill') this.cast(u, 1);
          if (inp.b & B.PRIMARY) this.cast(u, 0);
        }
      } else if (inp.b & B.Q) this.cast(u, 2);
    }

    stepShots() {
      for (const s of this.shots) {
        s.life -= DT;
        if (s.homing) {
          let best = null, bd = 8;
          for (const f of this.foes(s.team)) { const d = hyp(f.x - s.x, f.y - s.y); if (!f.vault && d < bd) { bd = d; best = f; } }
          if (best) s.a += clamp(angDiff(Math.atan2(best.y - s.y, best.x - s.x), s.a), -3.4 * DT, 3.4 * DT);
        }
        if (s.k === 'spout') s.a = s.base + Math.sin(s.ph + s.life * 4.5) * 0.7;
        s.x += Math.cos(s.a) * s.sp * DT; s.y += Math.sin(s.a) * s.sp * DT;
        for (const u of this.foes(s.team)) {
          if (u.vault || hyp(u.x - s.x, u.y - s.y) > s.r + UNIT_R) continue;
          const last = s.hit.get(u.i);
          if (last !== undefined && (!s.rehit || last - s.life < s.rehit)) continue;
          s.hit.set(u.i, s.life);
          this.hurt(u, s.dmg, s.by);
          if (s.push) this.push(u, Math.cos(s.a), Math.sin(s.a), s.push);
          if (!s.pierce) { s.life = 0; break; }
        }
        if (s.life <= 0) continue;
        for (const l of this.lamps) {
          if (l.team === s.team || l.hp <= 0 || s.hit.has(l) || hyp(l.x - s.x, l.y - s.y) > s.r + 0.35) continue;
          s.hit.set(l, 0); l.hp -= s.dmg; if (!s.pierce) { s.life = 0; break; }
        }
        // Spouts drift over stone. Everything else breaks on it.
        if (s.k === 'spout') continue;
        for (const o of ROCKS) if (hyp(o.x - s.x, o.y - s.y) < o.r + s.r * 0.5) s.life = 0;
        for (const w of this.ribs) if (w.team !== s.team && hyp(w.x - s.x, w.y - s.y) < w.r + s.r) { w.hp -= s.dmg; s.life = 0; }
        if (s.life <= 0) this.emit('puff', s.x, s.y);
      }
      this.shots = this.shots.filter(s => s.life > 0);
    }

    stepThings() {
      for (const l of this.lamps) {
        l.life -= DT; l.cd -= DT;
        if (l.hp <= 0 || l.life <= 0 || l.cd > 0) continue;
        let best = null, bd = 6.2;
        for (const f of this.foes(l.team)) { const d = hyp(f.x - l.x, f.y - l.y); if (!f.vault && d < bd && !blocked(l.x, l.y, f.x, f.y, [])) { bd = d; best = f; } }
        if (best) { l.cd = 0.85; this.emit('zap', l.x, l.y, best.x, best.y); this.hurt(best, 7, l.by); } else l.cd = 0.1;
      }
      this.lamps = this.lamps.filter(l => { const ok = l.hp > 0 && l.life > 0; if (!ok && !l.burst) this.emit('puff', l.x, l.y); return ok; });
      for (const f of this.flares) if ((f.t -= DT) <= 0) {
        this.emit('boom', 'flare', f.x, f.y, 2.4);
        for (const u of this.near(f.x, f.y, 2.4, f.team)) { this.hurt(u, 10, f.by); u.root = Math.max(u.root, 1.1); }
      }
      this.flares = this.flares.filter(f => f.t > 0);
      this.ribs = this.ribs.filter(w => (w.life -= DT) > 0 && w.hp > 0);
    }

    roster() { return this.units.map(u => ({ name: u.name, cls: u.cls, team: u.team, bot: u.bot, max: u.max })); }
    stats() { return this.units.map(u => ({ kills: u.kills, dealt: Math.round(u.dealt), alive: u.alive })); }

    // Compact state for clients. Hands over (and clears) the events since the last call.
    snapshot() {
      const ev = this.events; this.events = [];
      return {
        k: r2(this.t),
        u: this.units.map(u => [r2(u.x), r2(u.y), Math.ceil(u.hp), Math.round(u.en), r2(u.face),
          (u.alive && F.ALIVE) | (u.spin && F.SPIN) | (u.vault && F.VAULT) | (u.squall > 0 && F.SQUALL) | (u.root > 0 && F.ROOT) | (u.slow > 0 && F.SLOW) | (u.wet && F.WET),
          Math.ceil(u.shield), u.cd.map(c => Math.round(c * 10) / 10), r2(u.vault || u.dash ? 0 : this.speedOf(u)), u.vault ? r2(u.vault.t / u.vault.d) : 0]),
        p: this.shots.map(s => [s.id, s.k, r2(s.x), r2(s.y), r2(s.a), s.team]),
        l: this.lamps.map(l => [l.id, r2(l.x), r2(l.y), l.team, Math.ceil(l.hp)]),
        w: this.ribs.map(w => [w.id, r2(w.x), r2(w.y), r2(w.life), w.team]),
        f: this.flares.map(f => [f.id, r2(f.x), r2(f.y), f.team]),
        ev,
      };
    }
  }

  // ---- Bots -------------------------------------------------------------
  const RANGE = { mill: 0.9, lamp: 5.5, kite: 4, fossil: 7 };
  const LEAD = { mill: 0, lamp: 15, kite: 11, fossil: 17 };

  function think(m, u) {
    const ai = u.ai, foes = m.foes(u.team);
    if (!foes.length) { u.input = idle(); return; }
    ai.t = (ai.t || 0) - DT;
    if (ai.t <= 0 || !m.units[ai.target]?.alive) {
      ai.t = 0.6 + m.rand() * 0.8;
      let best = foes[0], bs = 1e9;
      for (const f of foes) { const s = hyp(f.x - u.x, f.y - u.y) + f.hp / f.max * 4 + m.rand() * 2; if (s < bs) { bs = s; best = f; } }
      ai.target = best.i; ai.err = (m.rand() - 0.5) * 0.3; ai.side = m.rand() < 0.5 ? -1 : 1; ai.go = m.rand();
    }
    const f = m.units[ai.target], dx = f.x - u.x, dy = f.y - u.y, d = hyp(dx, dy) || 1, dir = Math.atan2(dy, dx);
    const sees = !blocked(u.x, u.y, f.x, f.y, m.ribs), want = RANGE[u.cls], low = u.hp / u.max < 0.35;

    // Aim with a rough lead and a little human error.
    const lead = LEAD[u.cls] ? d / LEAD[u.cls] : 0, fs = m.speedOf(f);
    const tx = f.x + f.input.x * fs * lead * 0.7, ty = f.y + f.input.y * fs * lead * 0.7;
    const aim = Math.atan2(ty - u.y, tx - u.x) + ai.err, ad = hyp(tx - u.x, ty - u.y);

    let mv = dir, sp = 1;
    if (u.cls === 'mill') { if (d < 0.7 && !u.spin) sp = 0.2; }
    else if (!sees || d > want + 1.5) mv = dir + ai.side * 0.25;
    else if (d < want - 1.5) mv = dir + Math.PI + ai.side * 0.6;
    else mv = dir + ai.side * 1.5;
    let x = Math.cos(mv) * sp, y = Math.sin(mv) * sp;
    for (const list of [ROCKS, m.ribs]) for (const o of list) {
      const ox = u.x - o.x, oy = u.y - o.y, od = hyp(ox, oy) || 1, gap = od - o.r - UNIT_R;
      if (gap > 1.2 || x * ox + y * oy > 0) continue;
      const w = (1.2 - gap) * 1.1, turn = Math.sign(ox * y - oy * x) || ai.side;
      x += (ox / od * 0.5 - oy / od * turn) * w; y += (oy / od * 0.5 + ox / od * turn) * w;
    }
    const R = tideRadius(m.t), out = hyp(u.x, u.y);
    if (out > R - 2) { const w = clamp((out - R + 2) * 1.2, 0, 4) / (out || 1); x -= u.x * w; y -= u.y * w; }
    const mm = Math.max(1, hyp(x, y));

    let b = 0;
    const close = foes.filter(o => hyp(o.x - u.x, o.y - u.y) < 3).length;
    if (u.cls === 'mill') {
      if (u.spin ? d < 5 : d < 2.6 && u.en > 45) b |= B.SECONDARY;
      else if (d < 2.3) b |= B.PRIMARY;
      if (d > 3.5 && d < 8) b |= B.Q;
      if (d < 4) b |= B.E;
    } else if (u.cls === 'lamp') {
      if (sees && d < 9) b |= B.PRIMARY;
      if (d < 8 && ai.go < 0.75) b |= B.SECONDARY;
      if (m.lamps.some(l => l.by === u.i && hyp(l.x - f.x, l.y - f.y) < 2) && (f.hp < 120 || ai.go > 0.7)) b |= B.Q;
      if (d < 2.4) b |= B.E;
    } else if (u.cls === 'kite') {
      if (sees && d < 7.5) b |= B.PRIMARY;
      if (d < 7 && ai.go < 0.85) b |= B.SECONDARY;
      if (close) b |= B.Q;
      if (d < 3.2 && (low || ai.go > 0.4)) b |= B.E;
    } else {
      if (sees && d < 10) b |= B.PRIMARY;
      if (sees && d < 9 && ai.go < 0.85) b |= B.SECONDARY;
      if (d < 4 && d > 1.8) b |= B.Q;
      if (close || low) b |= B.E;
    }
    const ax = u.cls === 'fossil' && b & B.Q ? 2 : ad;
    u.input = { x: x / mm, y: y / mm, ax: u.x + Math.cos(aim) * ax, ay: u.y + Math.sin(aim) * ax, b };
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

  return { DT, ARENA, UNIT_R, TIDE, B, F, CLASSES, CLASS_IDS, ROCKS, Match, walk, tideRadius, cleanInput, fillRoster, idle };
});
