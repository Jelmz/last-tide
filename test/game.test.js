const test = require('node:test'), assert = require('node:assert');
const WebSocket = require('ws');
const S = require('../sim.js');
const { createServer } = require('../server.js');

const duel = (a, b, d = 4) => {
  const m = new S.Match([{ name: 'a', cls: a, team: 0 }, { name: 'b', cls: b, team: 1 }]);
  m.t = 0; Object.assign(m.units[0], { x: 0, y: 0 }); Object.assign(m.units[1], { x: d, y: 0 });
  return m;
};
const idx = (cls, id) => S.CLASSES[cls].skills.findIndex(s => s.id === id);
let N = 1;
const run = (m, secs, each) => { for (let i = 0; i < Math.round(secs * 30); i++) { each?.(m); m.step(); } };
// Press a skill at a point (or locked on target tg) and hold it.
const hold = (m, id, x, y, secs, tg = -1) => { const u = m.units[0], n = N++; run(m, secs, () => m.setInput(u, { ax: x, ay: y, b: S.CAST, n, sk: idx(u.cls, id), tg })); return n; };
const release = m => m.setInput(m.units[0], S.idle());

test('every offensive skill deals damage', () => {
  for (const [cls, id, d, s] of [['mill', 'whirl', 4, 1], ['mill', 'slice', 1.5, .8], ['mill', 'vault', 5, 1], ['lamp', 'lamp', 4, 1.5], ['lamp', 'puddle', 4, 1], ['lamp', 'bomb', 4, 1.5],
    ['sea', 'spout', 4, 1.5], ['sea', 'storm', 3, 1], ['sea', 'levi', 1.5, 3], ['sea', 'geyser', 4, 1.2], ['fossil', 'tusk', 6, 1], ['fossil', 'wave', 6, 1], ['fossil', 'ammo', 5, 1.6]]) {
    const m = duel(cls, 'fossil', d); hold(m, id, d, 0, s, 1);
    assert.ok(m.units[1].hp < m.units[1].max, `${cls} ${id}`);
  }
});
test('the island is about 25 times larger and crews start several screens apart', () => {
  assert.equal(S.ARENA ** 2 / 21 ** 2, 25);
  const m = new S.Match(S.fillRoster([]));
  for (const a of m.units) for (const b of m.units) if (a.team !== b.team) assert.ok(Math.abs((a.x - a.y) - (b.x - b.y)) * 32 > 1920 * 2);
});
test('the map is the same for both crews', () => { for (const o of S.SOLIDS) assert.ok(S.SOLIDS.some(p => p.x === -o.x && p.y === -o.y && p.kind === o.kind)); });
test('cover is large, sparse, and trees are rare', () => {
  const big = S.SOLIDS.filter(o => o.kind !== 'tree'); assert.ok(big.length >= 36 && big.length <= 50, `${big.length}`); assert.ok(S.SOLIDS.length - big.length <= 14);
  for (const o of big) assert.ok(o.b > 2.5); for (const a of S.SOLIDS) for (const b of S.SOLIDS) if (a !== b) assert.ok(Math.hypot(a.x - b.x, a.y - b.y) - a.b - b.b > 7.9);
});
test('teleport goes to the mouse, free, as often as you like', () => {
  const m = duel('fossil', 'mill', 60), u = m.units[0]; let jumps = 0;
  hold(m, 'tele', 8, 0, .3); release(m); assert.ok(Math.hypot(u.x - 8, u.y) < .01, `lands exactly on the mouse: ${u.x},${u.y}`);
  for (let i = 0; i < 20; i++) { const x = u.x, y = u.y; hold(m, 'tele', i % 2 ? 6 : -6, 4, .6); if (Math.hypot(u.x - x, u.y - y) > 5) jumps++; }
  assert.equal(jumps, 20);
});
test('clicking the ground runs there and stops', () => {
  const m = duel('sea', 'mill', 60), u = m.units[0]; m.setInput(u, { ...S.idle(), b: S.RUN, ax: 5, ay: 1 }); m.setInput(u, S.idle());
  run(m, .2); assert.ok(u.x > 1.7 && u.x < 2.7, `ran ${u.x} in a fifth of a second`); run(m, 1); assert.deepEqual([u.x, u.y], [5, 1]);
});
test('running goes around every building, ship and tree', () => {
  for (const o of S.SOLIDS) for (const a of [0, .8, 1.57, 2.6]) { const k = o.b + 1.2, p = { x: o.x - Math.cos(a) * k, y: o.y - Math.sin(a) * k }, d = { x: o.x + Math.cos(a) * k, y: o.y + Math.sin(a) * k }; let n = 0; while (!S.runTo(p, d, 6, S.DT) && n++ < 240); assert.ok(n < 240 && Math.hypot(p.x - d.x, p.y - d.y) < .3, o.kind + a); }
});
test('buildings give cover from every shot', () => {
  const o = S.SOLIDS.find(o => o.kind === 'chapel'), off = o.b + 1.5;
  for (const [cls, id] of [['sea', 'spout'], ['fossil', 'tusk'], ['fossil', 'wave'], ['lamp', 'lamp']]) {
    const m = duel(cls, 'mill'), [u, t] = m.units; u.x = o.x - off; t.x = o.x + off; u.y = t.y = o.y;
    if (id === 'lamp') { m.lamps.push({ id: 1, x: u.x, y: u.y, hp: 9e4, cd: 0, by: 0, team: 0 }); run(m, 2); } else hold(m, id, t.x, t.y, 2, 1);
    assert.equal(t.hp, t.max, id);
  }
});
test('a teleport ends its lock; every other skill keeps one', () => {
  const m = duel('lamp', 'mill', 10), [u, t] = m.units, n = N++, L = idx('lamp', 'lamp'), inp = (sk, tg = -1, k = n) => ({ ax: -8, ay: 0, b: S.CAST, n: k, sk, tg }), near = () => Math.hypot(u.x - t.x, u.y - t.y);
  run(m, .3, () => m.setInput(u, inp(0, 1))); assert.ok(near() < .6, 'the jump follows the lock'); assert.equal(m.lockOf(u), -1);
  t.x = 6; t.y = 9; const { x, y } = u; run(m, 1.5, () => m.setInput(u, inp(0, 1))); assert.deepEqual([u.x, u.y], [x, y], 'holding on, mouse on them or not, does nothing more');
  run(m, .6, () => m.setInput(u, inp(L))); assert.equal(m.lockOf(u), -1); assert.ok(m.lamps.length && m.lamps.every(l => Math.hypot(l.x - t.x, l.y - t.y) > 5), 'another skill does not bring the lock back');
  run(m, .6, () => m.setInput(u, inp(0))); assert.ok(near() > 5, 'nor does swapping back to teleport');
  const k = N++; run(m, .5, () => m.setInput(u, inp(L, 1, k))); assert.equal(m.lockOf(u), 1); t.x = -4; run(m, .8, () => m.setInput(u, inp(L, -1, k))); assert.equal(m.lockOf(u), 1, 'lamps keep theirs'); assert.ok(m.lamps.some(l => Math.hypot(l.x - t.x, l.y - t.y) < .1));
  run(m, .5, () => m.setInput(u, inp(0, -1, k))); assert.ok(near() < .6, 'a lock caught with a lamp is good for one jump'); assert.equal(m.lockOf(u), -1);
});
test('clicking them again after each teleport chains the jumps on the same even beat', () => {
  for (const cls of S.CLASS_IDS) {
    const m = duel(cls, 'mill', 10), [u, t] = m.units, at = [], beat = Math.floor(S.CLASSES[cls].cast / S.DT); let n = N; N += 40;
    for (let i = 0; i < 200; i++) {
      if (i % 5 === 0) n++; // clicking away, sooner than it can jump
      m.setInput(u, i % 5 < 3 ? { ax: u.x, ay: u.y, b: S.CAST, n, sk: 0, tg: 1 } : S.idle()); m.step();
      if (m.events.some(e => e[0] === 'tele')) { at.push(i); assert.ok(Math.hypot(u.x - t.x, u.y - t.y) < .6); t.x = 9 * Math.cos(i); t.y = 9 * Math.sin(i); } m.events = [];
    }
    assert.ok(at.length > 10); for (let k = 1; k < at.length; k++) assert.equal(at[k] - at[k - 1], beat, `${cls}, jump ${k + 1}`);
  }
});
test('a locked teleport always lands on the same spot, just behind them, wherever it came from', () => {
  for (let i = 0; i < 40; i++) {
    const m = duel('sea', 'mill', 0), [u, t] = m.units, a = i * .77, d = .3 + i % 9 * 2; u.x = d * Math.cos(a); u.y = d * Math.sin(a);
    hold(m, 'tele', u.x, u.y, .2, 1); assert.ok(Math.abs(u.x - t.x + S.STOMP) < 1e-9 && Math.abs(u.y - t.y + S.STOMP) < 1e-9, `${u.x} ${u.y}`); assert.equal(u.face, Math.PI / 4, 'facing down at them');
  }
  for (const o of S.SOLIDS) for (let a = 0; a < 6.28; a += .4) { // against a wall: never on its far side
    const m = duel('sea', 'mill', 0), [u, t] = m.units; Object.assign(t, { x: o.x + Math.cos(a) * o.b, y: o.y + Math.sin(a) * o.b }); S.collide(t); Object.assign(u, { x: o.x + Math.cos(a) * (o.b + 8), y: o.y + Math.sin(a) * (o.b + 8) }); S.collide(u);
    hold(m, 'tele', 0, 0, .2, 1); assert.ok(!S.blocked(u.x, u.y, t.x, t.y) && Math.hypot(u.x - t.x, u.y - t.y) < 1.7, `${o.kind} ${a}: ${Math.hypot(u.x - t.x, u.y - t.y)}`);
  }
});
test('nobody teleports farther than a standard screen, however far out their mouse can go', () => {
  let full = 0;
  for (let a = 0; a < 6.28; a += .5) { const m = duel('sea', 'mill', 60), u = m.units[0]; hold(m, 'tele', 60 * Math.cos(a), 60 * Math.sin(a), .2); const d = Math.hypot(u.x, u.y); assert.ok(d < S.TELE_RANGE + 1e-6 || S.SOLIDS.some(o => Math.hypot(o.x - u.x, o.y - u.y) < o.b + 1), `${d}`); full += d > S.TELE_RANGE - 1e-6; } assert.ok(full > 6, `${full} went the whole way`);
  const m = duel('sea', 'mill', 40), u = m.units[0]; hold(m, 'tele', 0, 0, .2, 1); assert.ok(u.x <= S.TELE_RANGE + .8, 'a lock reaches no farther'); assert.equal(m.lockOf(u), -1);
  assert.ok(S.onScreen(-12, -12) && !S.onScreen(12, 12) && S.onScreen(12, -12) && !S.onScreen(14, -14));
});
test('a held button switches to the newly chosen skill', () => {
  const m = duel('fossil', 'mill', 8), u = m.units[0], n = hold(m, 'tusk', 8, 0, .1, 1); let k = new Set();
  run(m, 1, () => { m.setInput(u, { ax: 8, ay: 0, b: S.CAST, n, sk: idx('fossil', 'ammo'), tg: -1 }); for (const s of m.shots) if (s.t0 === undefined) { s.t0 = 1; k.add(s.k); } });
  assert.ok(k.has('ammo')); assert.ok(m.shots.some(s => s.k === 'ammo')); assert.equal(m.lockOf(u), 1);
});
test('teleport flows into a spin at once, and out of it again', () => {
  const m = duel('mill', 'sea', 15), [u, t] = m.units, n = N++, inp = sk => ({ ax: t.x, ay: t.y, b: S.CAST, n, sk, tg: 1 });
  let i = 0; while (t.hp === t.max && i++ < 30) { m.setInput(u, inp(u.x > 10 ? 1 : 0)); m.step(); } assert.ok(i <= 7, `first cut after ${i} steps`);
  run(m, .15, () => m.setInput(u, inp(1))); assert.ok(u.whirl); t.x = 0; t.y = 14; i = 0; while (Math.hypot(u.x - t.x, u.y - t.y) > 1.2 && i++ < 30) { m.setInput(u, inp(0)); m.step(); } assert.ok(i <= 24, `out in ${i} steps`);
});
test('the spin cannot be locked, and cuts 6.25 times a second for the same damage wherever you stand', () => {
  const spin = aim => { const m = duel('mill', 'sea', 1.3), [u, t] = m.units, n = N++, cuts = []; t.hp = t.max = 1e5; let k = 0; run(m, 8, () => { m.t = 1; m.setInput(u, { ...aim(k++ / 30, u, t), b: S.CAST, n, sk: 1, tg: 1 }); assert.equal(m.lockOf(u), -1); cuts.push(...m.events.filter(e => e[0] === 'hit').map(e => e[3])); m.events = []; }); return cuts; };
  for (const [how, aim] of Object.entries({ circling: (k, u, t) => { const a = Math.atan2(u.y - t.y, u.x - t.x) + .75; return { ax: t.x + 1.4 * Math.cos(a), ay: t.y + 1.4 * Math.sin(a) }; }, 'on top': (k, u, t) => ({ ax: t.x, ay: t.y }), beside: (k, u) => ({ ax: u.x, ay: u.y }) })) {
    const cuts = spin(aim); assert.ok(Math.abs(cuts.length / 8 - 6.25) < .15, `${how}: ${cuts.length / 8} a second`); assert.ok(cuts.every(d => d === S.SPIN_DMG), how);
  }
  assert.ok(S.WHIRL < S.CLASSES.mill.speed, 'slower than running');
});
test('nothing stuns or staggers a spinning Millwright, and starting to spin breaks out of both', () => {
  const m = duel('mill', 'sea', 30), [u, t] = m.units, spin = n => m.setInput(u, { ax: 5, ay: 5, b: S.CAST, n, sk: 1, tg: -1 });
  run(m, .2, () => spin(1)); assert.ok(u.whirl); m.stun(u, 1, true); m.hurt(u, 10, 1, .5); assert.ok(u.whirl); assert.deepEqual([u.stun, u.rec], [0, 0]); assert.ok(u.hp < u.max, 'still takes damage');
  release(m); run(m, .5); assert.equal(u.whirl, null); m.hurt(u, 10, 1, .5); m.stun(u, 1, true); assert.ok(u.stun > 0 && u.rec > 0);
  for (const sk of [0, 2, 3]) { m.setInput(u, { ax: 5, ay: 5, b: S.CAST, n: 10 + sk, sk, tg: -1 }); m.step(); assert.ok(!u.act && !u.vault && u.stun > 0, 'only the spin gets out'); }
  spin(20); m.step(); assert.ok(u.whirl); assert.deepEqual([u.stun, u.rec], [0, 0]);
  m.stun(t, 1, true); m.setInput(t, { ax: 0, ay: 0, b: S.CAST, n: 1, sk: 1, tg: -1 }); run(m, .3); assert.equal(m.shots.length, 0, 'other fighters stay stunned');
});
test('hit recovery: holds back skills and slows running, core skills most, but teleport always gets out', () => {
  for (const k of ['whirl', 'tusk', 'spout']) for (const o of ['wave', 'storm', 'ammo']) assert.ok(S.REC[k] > S.REC[o]);
  const m = duel('fossil', 'sea', 30), [u] = m.units, T = idx('fossil', 'tusk'); m.hurt(u, 10, 1, .3);
  m.setInput(u, { ax: 9, ay: 0, b: S.CAST, n: 1, sk: T, tg: -1 }); run(m, .2); assert.equal(u.act, null); assert.equal(m.shots.length, 0); run(m, .35, () => m.setInput(u, { ax: 9, ay: 0, b: S.CAST, n: 1, sk: T, tg: -1 })); assert.equal(m.shots.length, 1, 'the held skill goes off once recovered');
  let i = 0; m.setInput(u, { ax: -9, ay: 0, b: S.CAST, n: 2, sk: 0, tg: -1 }); while (u.x === 0 && i++ < 30) { m.hurt(u, 1, 1, .3); m.step(); } assert.ok(i <= 13, `teleported out after ${i} steps while being hit every step`);
});
test('casting speed: every class keeps its own count of 25ths of a second, for every cast it has', () => {
  const want = { mill: 12, lamp: 13, sea: 13, fossil: 12 }, own = { lamp: 6, slice: 9 }; // storm lamps and the mill slice are much faster
  for (const cls of S.CLASS_IDS) S.CLASSES[cls].skills.forEach((s, sk) => {
    if (s.move || s.cd) return; // the spin and vault are not casts, the leviathan has a wait
    const m = duel(cls, 'mill', 60), u = m.units[0], n = N++; let c = 0; run(m, 36, () => { m.t = 1; u.hp = u.max; m.setInput(u, { ax: u.x > 0 ? -6 : 6, ay: 0, b: S.CAST, n, sk, tg: -1 }); c += m.events.filter(e => e[0] === 'cast').length; m.events = []; });
    assert.ok(Math.abs(36 / c * 25 - (s.id === 'tele' ? Math.floor(want[cls] * 30 / 25) * 25 / 30 : own[s.id] || want[cls])) < .2, `${cls} ${s.id}: ${36 / c * 25} frames`);
  });
});
test('teleports in a row keep a perfectly even beat, on the server and on the screen of somebody far away from it', () => {
  for (const cls of S.CLASS_IDS) for (const lag of [1, 3, 5, 8]) {
    const sv = duel(cls, 'sea', 90), g = duel(cls, 'sea', 90), real = [], seen = [], up = [], back = []; g.ghost = true; let log = [];
    for (let i = 0; i < 400; i++) {
      while (back[0]?.at <= i) { const { s, ack } = back.shift(), { x, y } = g.units[0]; log = log.filter(q => q.s > ack); g.adopt(s, 0); for (const q of log) g.foresee(0, q); assert.ok(Math.hypot(g.units[0].x - x, g.units[0].y - y) < .1, 'never thrown back'); }
      const q = { s: i, ax: Math.floor(i / 7) % 2 ? -6 : 6, ay: 0, b: S.CAST, n: 1, sk: 0, tg: -1 }; log.push(q); up.push(q); if (g.foresee(0, q).some(e => e[0] === 'tele')) seen.push(i);
      if (i < lag) continue;
      const p = up.shift(); sv.setInput(sv.units[0], p); sv.step(); const s = sv.snapshot(); if (s.ev.some(e => e[0] === 'tele')) real.push(p.s); s.me = JSON.parse(JSON.stringify(sv.own(sv.units[0]))); back.push({ at: i + lag, s, ack: p.s });
    }
    const beat = Math.floor(S.CLASSES[cls].cast / S.DT); for (const a of [real, seen]) { assert.ok(a.length > 20); for (let k = 1; k < a.length; k++) assert.equal(a[k] - a[k - 1], beat, `${cls}, lag ${lag}, jump ${k + 1}`); }
  }
});
test('all casts share one clock, so a teleport and a spell cannot be squeezed into one', () => {
  const m = duel('fossil', 'mill', 30), u = m.units[0], at = [], n = N++; let i = 0; run(m, 1.5, () => { m.setInput(u, { ax: 5, ay: 0, b: S.CAST, n, sk: i++ % 2 ? 1 : 0, tg: -1 }); if (m.events.some(e => e[0] === 'cast')) at.push(i * S.DT); m.events = []; });
  for (let k = 1; k < at.length; k++) assert.ok(at[k] - at[k - 1] > .45, at.map(v => v.toFixed(2)).join(' '));
});
test('sea creatures can be locked and killed, and barely scratch', () => {
  const m = duel('fossil', 'sea', 12), [u, t] = m.units; m.summon(t); const q = m.pets[0], n = N++; let on = 0; run(m, 4, () => { m.setInput(u, { ax: 0, ay: 9, b: S.CAST, n, sk: 1, tg: 8 + q.id }); on = Math.max(on, m.lockOf(u)); }); assert.equal(on, 8 + q.id); assert.ok(q.hp <= 0 && !m.pets.length, 'killed'); assert.equal(m.lockOf(u), -1, 'lock ends with it');
  const b = duel('sea', 'mill', 1.5); b.summon(b.units[0]); run(b, 5); const lost = b.units[1].max - b.units[1].hp; assert.ok(lost > 0 && lost < 80, `${lost} in five seconds`);
});
test('a lock breaks for good two screens away', () => {
  const m = duel('fossil', 'mill', 50), [u, t] = m.units, n = N++, go = () => m.setInput(u, { ax: 9, ay: 0, b: S.CAST, n, sk: 1, tg: 1 }); run(m, .2, go); assert.equal(m.lockOf(u), 1); t.x = 57; run(m, .1, go); assert.equal(m.lockOf(u), -1); t.x = 20; run(m, .2, go); assert.equal(m.lockOf(u), -1);
});
test('vault: no wait; quick and low on the spot, slow and high over a distance; its landing jolts the whole screen without stunning', () => {
  const leap = d => { const m = duel('mill', 'sea', 60), u = m.units[0]; hold(m, 'vault', 0, d, .05); release(m); const h = u.vault.h; let t = 0; while (u.vault) { m.step(); t += S.DT; } return { t, h, y: u.y }; };
  const a = leap(0), b = leap(5), c = leap(11); assert.ok(a.t < .42 && c.t > 1.2 && a.t < b.t && b.t < c.t, `${a.t} ${b.t} ${c.t}`); assert.ok(a.h < 1 && c.h > 5 && b.h > a.h && b.h < c.h); assert.ok(11 / c.t < 10, 'slower than running there');
  const m = duel('mill', 'sea', 60), u = m.units[0], n = N++; let hops = 0; run(m, 4, () => { m.setInput(u, { ax: u.x, ay: u.y, b: S.CAST, n, sk: 2, tg: -1 }); hops += m.events.filter(e => e[0] === 'boom').length; m.events = []; }); assert.ok(hops >= 8, `${hops} hops`); assert.equal(m.units[1].rec, 0, 'nothing beyond the screen');
  const q = duel('mill', 'sea', 12), t = q.units[1]; hold(q, 'vault', 0, 0, .1); release(q); let rec = 0, stun = 0; run(q, .6, () => { rec = Math.max(rec, t.rec); stun = Math.max(stun, t.stun); });
  assert.equal(stun, 0); assert.ok(rec > .1 && rec <= .2, `held ${rec}`); assert.ok(Math.abs(t.x - 12 - .4) < .01, `pushed ${t.x - 12}`); assert.equal(t.hp, t.max, 'too far to be hurt');
});
test('mill slice: 2.77 swings a second, 225 each', () => {
  const m = duel('mill', 'mill', 1.5), [u, t] = m.units, n = N++; let c = 0; run(m, 36, () => { m.t = 1; t.hp = t.max; m.setInput(u, { ax: 1.5, ay: 0, b: S.CAST, n, sk: 3, tg: 1 }); for (const e of m.events) if (e[0] === 'hit') { c++; assert.equal(e[3], 225); } m.events = []; }); assert.ok(Math.abs(c / 36 - 25 / 9) < .05, `${c / 36} a second`);
});
test('a waterspout: a burst every 0.6 seconds from its first moment, and a touch once a second whoever threw it', () => {
  const m = duel('sea', 'mill', 60), t = m.units[1]; t.max = t.hp = 1e6; const s = m.shot(m.units[0], 'spout', 0, 0, 1.05, 300, 3.1, { pierce: true, base: 0, turn: 0, veer: 9, tick: S.DT }) || m.shots[0]; Object.assign(s, { x: t.x, y: t.y }); const at = []; for (let i = 0; i < 89; i++) { m.events = []; m.step(); for (const e of m.events) if (e[0] === 'hit') { assert.equal(e[3], 300); at.push(i); } }
  assert.deepEqual(at, [0, 0, 18, 30, 36, 54, 60, 72], 'bursts at 0 18 36 54 72, touches at 0 30 60');
  const two = duel('sea', 'mill', 60), v = two.units[1]; v.max = v.hp = 1e6; for (let i = 0; i < 3; i++) two.shot(two.units[0], 'spout', 0, 0, 1.05, 300, 3, { pierce: true, base: 0, turn: 0, veer: 9, tick: 9 }); for (const q of two.shots) Object.assign(q, { x: v.x, y: v.y }); run(two, .9); assert.equal(v.max - v.hp, 300, 'three at once touch only once');
  assert.deepEqual(Object.keys(S.HIT_DELAY), ['spout'], 'for now only here');
});
test('stomp and waterspout: jump onto them, aim down, and it lands at least three times, every time', () => {
  for (let k = 0; k < 60; k++) { const m = duel('sea', 'mill', 9), [u, t] = m.units; t.max = t.hp = 1e6; hold(m, 'tele', 0, 0, .5, 1); hold(m, 'spout', u.x + 4, u.y + 4, .1); release(m); run(m, 2.2); assert.ok(t.max - t.hp >= 900, `${t.max - t.hp}`); }
});
test('waterspouts wander, and no two the same way', () => {
  const end = new Set(); let off = 0; for (let k = 0; k < 40; k++) { const m = duel('sea', 'mill', 60); m.shot(m.units[0], 'spout', 0, 3.6, 1.05, 300, 1.9, { pierce: true, base: 0, turn: 0, veer: 0, tick: S.DT }); let q = m.shots[0], y = q.y, w = 0; while (m.shots.length) { m.step(); w = Math.max(w, Math.abs(q.y - y)); } off += w / 40; end.add(q.y.toFixed(2)); } assert.ok(end.size > 20); assert.ok(off > .6, `strays ${off} tiles`);
});
test('restarting the spin gives no extra cuts', () => {
  const cuts = tap => { const m = duel('mill', 'sea', 1.9), [u, t] = m.units; let n = N++, k = 0, c = 0, best = 0; run(m, 4, () => { u.x = 0; u.y = 0; t.hp = t.max; m.setInput(u, { ax: 6 * Math.cos(k / 5), ay: 6 * Math.sin(k / 5), b: tap && k % 6 === 5 ? 0 : S.CAST, n: tap ? n + Math.floor(k / 6) : n, sk: 1, tg: -1 }); k++; const h = m.events.filter(e => e[0] === 'hit'); c += h.length; for (const e of h) best = Math.max(best, e[3]); m.events = []; }); return [c, best]; };
  const [c, best] = cuts(false); assert.ok(c >= 24 && c <= 26, `${c} cuts`); assert.equal(best, S.SPIN_DMG); assert.ok(cuts(true)[0] <= 26);
});
test('one leviathan at a time: it follows a teleport, then goes hunting, and comes back at the next one', () => {
  const m = duel('sea', 'mill', 60), [u, t] = m.units; hold(m, 'levi', 5, 0, .9); release(m); run(m, 5); hold(m, 'levi', 5, 0, .9); assert.equal(m.pets.length, 1); const near = p => Math.hypot(m.pets[0].x - p.x, m.pets[0].y - p.y);
  t.x = 12; t.y = 0; hold(m, 'tele', 2, 0, .3); release(m); run(m, 1.5); assert.ok(near(u) < 2.5, 'stays close at first'); run(m, 3); assert.ok(near(t) < 2.5 && Math.hypot(m.pets[0].x - u.x, m.pets[0].y - u.y) < Math.hypot(t.x - u.x, t.y - u.y), 'stands between them');
  hold(m, 'tele', 2, 6, .3); release(m); run(m, .2); assert.ok(near(u) < 2.5, 'back with its owner'); m.hurt(u, 1e6, 1); m.step(); assert.equal(m.pets.length, 0);
});
test('the leviathan stops ammonites and mill slices; lances pierce it', () => {
  const set = (cls, d = 2.4) => { const m = duel(cls, 'sea', d), t = m.units[1]; m.summon(t); m.stepThings = () => {}; return [m, m.units[0], t, m.pets[0]]; };
  let [m, u, t, q] = set('fossil', 8); q.x = 6.5; hold(m, 'ammo', 8, 0, .3, 1); release(m); run(m, 2); assert.equal(t.hp, t.max); assert.ok(q.hp < q.max);
  [m, u, t, q] = set('fossil', 8); q.x = 6.5; hold(m, 'tusk', 8, 0, .25, 1); release(m); run(m, 1); assert.ok(t.hp < t.max && q.hp < q.max);
  for (const [side, hit] of [[1.2, false], [3.8, true]]) { [m, u, t, q] = set('mill'); q.x = side; hold(m, 'slice', 2.4, 0, .6, 1); assert.equal(t.hp < t.max, hit, `leviathan at ${side}`); }
});
test('prediction: a browser replaying its own inputs lands exactly where the server does', () => {
  for (const cls of S.CLASS_IDS) {
    const m = duel(cls, 'sea', 60), g = duel(cls, 'sea', 60), u = m.units[0]; g.ghost = true; const wire = o => JSON.parse(JSON.stringify(o)); let n = 1; const log = [];
    for (let i = 0; i < 400; i++) {
      const sk = Math.floor(i / 37) % S.CLASSES[cls].skills.length, b = i % 23 < 5 ? S.RUN : i % 23 < 19 ? S.CAST : 0; if (i % 23 === 5) n++;
      const inp = { ax: 12 * Math.cos(i / 9), ay: 12 * Math.sin(i / 7), b, n, sk, tg: -1 }; log.push(inp); m.setInput(u, inp); m.step();
      if (i >= 8 && i % 5 === 0) { g.adopt(snap, 0); for (const q of log.slice(at + 1)) g.foresee(0, q); assert.ok(Math.hypot(g.units[0].x - u.x, g.units[0].y - u.y) < .05, `${cls} step ${i}`); }
      if (i % 5 === 2) { var snap = wire({ ...m.snapshot(), me: m.own(u) }), at = i; }
    }
  }
});
test('lamps last until their owner is two screens away', () => {
  const m = duel('lamp', 'mill', 60), u = m.units[0]; hold(m, 'lamp', 3, 0, .2); release(m); run(m, 25); assert.equal(m.lamps.length, 1, 'no time limit');
  u.x = -50; run(m, .1); assert.equal(m.lamps.length, 1); u.x = -58; run(m, .1); assert.equal(m.lamps.length, 0);
});
test('the drowning ring lasts 25 seconds, follows, and can be kept up forever', () => {
  const m = duel('sea', 'mill', 60), u = m.units[0]; hold(m, 'storm', 5, 0, .3); release(m); run(m, 24); assert.ok(u.storm > 0);
  hold(m, 'storm', 5, 0, .3); release(m); run(m, 24); assert.ok(u.storm > 0, 'recast in time'); run(m, 2); assert.equal(u.storm, 0);
  hold(m, 'storm', 5, 0, .5); release(m); const t = m.units[1]; u.x = t.x - 3; run(m, .6); assert.ok(t.hp < t.max);
});
test('no defensive skills or anglers remain; the lance is the Floodmancer\'s big hit', () => {
  assert.deepEqual(S.CLASS_IDS.map(c => S.CLASSES[c].skills.map(k => k.id).join()), ['tele,whirl,vault,slice', 'tele,lamp,puddle,bomb', 'tele,spout,storm,levi,geyser', 'tele,tusk,wave,ammo']); assert.equal(S.CLASSES.fossil.name, 'Floodmancer');
  const hit = id => { const d = duel('fossil', 'mill', 5), n = N++; d.setInput(d.units[0], { ax: 5, ay: 0, b: S.CAST, n, sk: idx('fossil', id), tg: 1 }); d.setInput(d.units[0], S.idle()); run(d, 3); return d.units[1].max - d.units[1].hp; };
  assert.ok(hit('tusk') > hit('ammo') * 2 && hit('ammo') > hit('wave') * 2);
});
test('ammonites have no cap, fly about 100 tiles and then vanish', () => {
  const m = duel('fossil', 'mill', 60); hold(m, 'ammo', 5, 0, 4); release(m); assert.ok(m.shots.filter(s => s.k === 'ammo').length > 6); run(m, 14); assert.equal(m.shots.length, 0);
});
test('a name-lock follows its target until the button comes up', () => {
  const m = duel('fossil', 'mill', 8), [u, t] = m.units;
  const n = hold(m, 'tusk', 8, 0, .1, 1); assert.equal(m.lockOf(u), 1);
  t.x = 0; t.y = 9; // the target teleports; the mouse stays where it was
  run(m, 1.2, () => m.setInput(u, { ax: 8, ay: 0, b: S.CAST, n, sk: idx('fossil', 'tusk'), tg: 1 }));
  assert.ok(t.hp < t.max, 'later spears turned to follow'); assert.ok(Math.abs(u.face - Math.PI / 2) < .1);
  release(m); m.step(); assert.equal(m.lockOf(u), -1);
});
test('a missed lock is not gained by sweeping over someone, and a lock cannot jump to another enemy', () => {
  const m = duel('fossil', 'mill', 8), u = m.units[0], n = hold(m, 'tusk', 0, 8, .1, -1);
  run(m, 1, () => m.setInput(u, { ax: 0, ay: 8, b: S.CAST, n, sk: 1, tg: 1 })); assert.equal(m.lockOf(u), -1); assert.equal(m.units[1].hp, m.units[1].max);
});
test('holding a lock roots you; letting go frees you', () => {
  const m = duel('fossil', 'mill', 8), u = m.units[0]; hold(m, 'tusk', 8, 0, 1, 1); assert.deepEqual([u.x, u.y], [0, 0]);
  m.setInput(u, { ...S.idle(), b: S.RUN, ax: -5, ay: 0 }); run(m, .5); assert.ok(u.x < -2, `${u.x}`);
});
test('you cannot lock crewmates or the dead', () => {
  const m = duel('fossil', 'mill', 8); m.units[1].team = 0; hold(m, 'tusk', 8, 0, .1, 1); assert.equal(m.lockOf(m.units[0]), -1);
});
test('the puddle stuns, swirls and is gone; a stunned fighter cannot cast but can walk', () => {
  assert.ok(S.PUDDLE_R > 3);
  const m = duel('lamp', 'mill', 5), t = m.units[1]; hold(m, 'puddle', 5, 0, .4, 1); release(m); assert.ok(t.stun > 0 && t.swirl > 3); assert.ok(t.max - t.hp <= 25, 'very light'); run(m, .3);
  m.setInput(t, { ax: 20, ay: 0, b: S.CAST, n: 5, sk: 0, tg: -1 }); run(m, .1); assert.ok(t.x < 6, 'no teleport while stunned');
  m.setInput(t, { ...S.idle(), b: S.RUN, ax: 20, ay: 0 }); run(m, .3); assert.ok(t.x > 6, 'walks'); run(m, .7); assert.equal(m.fields.length, 0, 'nothing stays on the ground');
  run(m, 1); assert.equal(t.stun, 0); t.stunSafe = .5; m.stun(t, .9); assert.equal(t.stun, 0, 'grace'); run(m, 3); assert.equal(t.swirl, 0);
});
test('swirling makes every hit hold longer, except the shard wave, which never holds', () => {
  const held = (rec, swirl) => { const m = duel('lamp', 'mill'), t = m.units[1]; t.swirl = swirl; m.hurt(t, 5, 0, rec); return t.rec; };
  assert.ok(held(S.REC.tusk, 3) > held(S.REC.tusk, 0) * 1.6); assert.ok(held(S.REC.storm, 3) >= .2); assert.equal(held(S.REC.wave, 0), 0); assert.equal(held(S.REC.wave, 3), 0);
});
test('a heavy hit knocks a spell out of their hands, but never a teleport', () => {
  for (const [sk, kept] of [[1, false], [0, true]]) { const m = duel('fossil', 'mill', 30), u = m.units[0]; m.setInput(u, { ax: 9, ay: 0, b: S.CAST, n: N++, sk, tg: -1 }); m.step(); assert.ok(u.act); m.hurt(u, 5, 1, S.REC.tusk); assert.equal(!!u.act, kept); }
});
test('the geyser only holds; on a swirling target it stuns, even right after another stun', () => {
  for (const swirl of [0, 3]) { const m = duel('sea', 'mill', 5), t = m.units[1]; t.swirl = swirl; t.stunSafe = swirl ? 1 : 0; let most = 0, rec = 0; const n = N++; run(m, 1.5, () => { m.setInput(m.units[0], { ax: 5, ay: 0, b: S.CAST, n, sk: idx('sea', 'geyser'), tg: 1 }); most = Math.max(most, t.stun); rec = Math.max(rec, t.rec); }); assert.equal(most > .8, swirl > 0); assert.ok(rec > .3); assert.ok(m.units[0].cd[4] > 8); }
});
test('a waterbomb takes longer to land the farther it is thrown', () => {
  const time = d => { const m = duel('lamp', 'mill', d), t = m.units[1]; let i = 0; const n = N++; while (t.hp === t.max && i++ < 90) { m.setInput(m.units[0], { ax: d, ay: 0, b: S.CAST, n, sk: idx('lamp', 'bomb'), tg: 1 }); m.step(); } return i * S.DT; };
  assert.ok(time(14) > time(2) + .7, `${time(2)} near, ${time(14)} far`);
});
test('a waterbomb only catches people close to where it lands', () => {
  for (const [off, hit] of [[1.8, true], [2.2, false]]) { const m = duel('lamp', 'mill', 6), t = m.units[1]; t.y = off; hold(m, 'bomb', 6, 0, .3); release(m); run(m, 1.5); assert.equal(t.hp < t.max, hit, `${off} away`); }
});
test('the shard wave is wide, light and stops after two screens', () => {
  for (const [d, reaches] of [[50, true], [62, false]]) {
    const m = duel('fossil', 'mill', 70), t = m.units[1]; let a = 0; while (S.blocked(0, 0, 66 * Math.cos(a), 66 * Math.sin(a))) a += .05;
    t.x = d * Math.cos(a); t.y = d * Math.sin(a); hold(m, 'wave', 20 * Math.cos(a + .3), 20 * Math.sin(a + .3), .3); release(m); run(m, 7); const lost = t.max - t.hp; assert.equal(lost > 0, reaches, `at ${d}`); assert.ok(lost < 65); assert.equal(t.rec, 0);
  }
});
test('the ammonite is slower than a runner and hunts its target', () => {
  const m = duel('fossil', 'mill', 10), t = m.units[1]; hold(m, 'ammo', 10, 0, .3, 1); release(m); t.x = 0; t.y = 10; run(m, 4); assert.ok(t.hp < t.max); assert.ok(8.5 < S.CLASSES.mill.speed);
});
test('death is final and ends the match', () => { const m = duel('mill', 'sea'); m.hurt(m.units[1], 9999, 0, 0); m.step(); assert.ok(m.over); assert.equal(m.winner, 0); assert.equal(m.units[0].kills, 1); run(m, 5); assert.equal(m.units[1].alive, false); });
test('the tide always ends an idle match', () => { const m = duel('mill', 'mill', 4); let n = 0; while (!m.over && n++ < 30 * 400) m.step(); assert.ok(m.over); });
test('hostile input is neutralised', () => { assert.deepEqual(S.cleanInput({ ax: NaN, ay: 1e9, b: 7, n: -4, sk: 99, tg: 'x' }), { ax: 0, ay: 200, b: 0, n: 0, sk: 0, tg: -1 }); });

// ---- network ----
const client = port => new Promise(ok => {
  const ws = new WebSocket(`ws://127.0.0.1:${port}`), c = { ws, log: [], waits: [] };
  c.send = o => ws.send(typeof o === 'string' ? o : JSON.stringify(o.t === 'join' ? { v: S.PROTO, ...o } : o));
  c.next = (f, ms = 8000) => { c.log = []; return c.until(f, ms); };
  c.until = f => new Promise((res, rej) => { const hit = c.log.find(f); if (hit) return res(hit); const to = setTimeout(() => rej(new Error('timed out waiting for ' + f)), 8000); c.waits.push([f, m => { clearTimeout(to); res(m); }]); });
  ws.on('message', d => { const m = JSON.parse(d); c.log.push(m); c.waits = c.waits.filter(([f, r]) => { if (f(m)) { r(m); return false; } return true; }); });
  ws.on('open', () => ok(c));
});
async function withServer(opts, fn) {
  const s = createServer(opts); await new Promise(r => s.listen(0, r));
  try { await fn(s.address().port, s); } finally { for (const w of s.wss.clients) w.terminate(); await new Promise(r => s.close(r)); }
}

test('eight people get one balanced 4v4 and their inputs move them', () => withServer({ quickWait: 30, goWait: .2 }, async port => {
  const cs = []; for (let i = 0; i < 8; i++) { const c = await client(port); c.send({ t: 'join', mode: 'quick', name: 'P' + i, cls: S.CLASS_IDS[i % 4] }); await c.until(m => m.t === 'room'); cs.push(c); }
  for (const c of cs) c.send({ t: 'ready', on: true });
  const bs = await Promise.all(cs.map(c => c.until(m => m.t === 'begin')));
  assert.equal(new Set(bs.map(b => b.you)).size, 8);
  assert.equal(bs[0].roster.filter(r => r.team === 0).length, 4);
  assert.ok(bs[0].roster.every(r => !r.bot));
  const c = cs[0], me = bs[0].you, a = await c.until(m => m.t === 's' && m.k >= 0);
  let s = 1; const iv = setInterval(() => c.send({ t: 'i', s: s++, ax: a.u[me][0], ay: a.u[me][1] + 12, b: S.RUN, n: 0, sk: 0, tg: -1 }), 33);
  const b = await c.until(m => m.t === 's' && m.k >= a.k + 1); clearInterval(iv);
  assert.ok(b.ack > 5); assert.ok(b.u[me][1] - a.u[me][1] > 2, 'moved');
  const other = await cs[5].until(m => m.t === 's' && m.k === b.k);
  assert.deepEqual(other.u[me], b.u[me], 'everyone sees the same thing');
}));
test('private rooms: code, host start, bots fill, leaver becomes a bot', () => withServer({ goWait: .2 }, async (port, s) => {
  const a = await client(port); a.send({ t: 'join', mode: 'create', name: 'Host', cls: 'lamp' }); const room = await a.until(m => m.t === 'room');
  const b = await client(port); b.send({ t: 'join', mode: 'code', code: room.code.toLowerCase(), name: '<b>x</b>', cls: 'nope' });
  const seen = await b.until(m => m.t === 'room'); assert.equal(seen.members[1].name, 'bxb'); assert.equal(seen.members[1].cls, 'mill');
  b.send('garbage'); b.send('null'); b.send({ t: 'bots', on: false }); b.send({ t: 'ready', on: true }); await new Promise(r => setTimeout(r, 400)); assert.equal(s.rooms.get(room.code).phase, 'lobby', 'waits until everybody is ready'); assert.equal(s.rooms.get(room.code).bots, true, 'only the host decides'); a.send({ t: 'ready', on: true });
  const bg = await b.until(m => m.t === 'begin'); assert.equal(bg.roster.length, 8); assert.equal(bg.goal, 5); assert.equal(bg.roster.filter(r => r.bot).length, 6);
  const late = await client(port); late.send({ t: 'join', mode: 'code', code: room.code, name: 'Late' }); const lb = await late.until(m => m.t === 'begin'); assert.ok(lb.you >= 0 && lb.was && !lb.roster[lb.you].bot); assert.equal(lb.roster[lb.you].name, 'Late'); assert.equal((await a.until(m => m.t === 'roster')).joined, lb.you);
  b.ws.close(); await new Promise(r => setTimeout(r, 150)); assert.ok(s.rooms.get(room.code).match.units[bg.you].bot);
  a.ws.close(); late.ws.close(); await new Promise(r => setTimeout(r, 150)); assert.equal(s.rooms.size, 0, 'empty rooms are cleaned up');
}));
test('late arrivals fill all eight places, control their fighter, and cannot buy a second life', () => withServer({ quickWait: 9, goWait: .1 }, async (port, s) => {
  const join = async (o) => { const c = await client(port); c.send({ t: 'join', mode: 'quick', name: 'L', cls: 'sea', ...o }); c.b = await c.until(m => m.t === 'begin'); return c; };
  const f = await client(port); f.send({ t: 'join', mode: 'quick', name: 'L', cls: 'sea', id: 'player-000' }); await f.until(m => m.t === 'room'); f.send({ t: 'ready', on: true }); f.b = await f.until(m => m.t === 'begin'); const first = f, room = [...s.rooms.values()][0], cs = [first];
  for (let i = 1; i < 8; i++) cs.push(await join({ id: 'player-00' + i }));
  assert.equal(s.rooms.size, 1); assert.equal(new Set(cs.map(c => c.b.you)).size, 8); assert.ok(room.match.units.every(u => !u.bot));
  const l = cs[7], me = l.b.you; room.match.t = 0; const x = room.match.units[me]; l.send({ t: 'i', s: 1, ax: 0, ay: 0, b: S.CAST, n: 1, sk: 0, tg: -1 });
  const d0 = Math.hypot(x.x, x.y); await new Promise(r => setTimeout(r, 600)); assert.ok(d0 - Math.hypot(x.x, x.y) > 8, 'late player teleported');
  cs[1].ws.close(); await new Promise(r => setTimeout(r, 100)); const back = await join({ id: 'player-001' }); assert.equal(back.b.you, cs[1].b.you, 'gets the same fighter back');
  room.match.hurt(room.match.units[me], 1e6, 0); l.ws.close(); cs[2].ws.close(); await new Promise(r => setTimeout(r, 100));
  const cheat = await client(port); cheat.send({ t: 'join', mode: 'code', code: room.code, id: 'player-007', name: 'X' }); assert.equal((await cheat.until(m => m.t === 'begin')).you, -1, 'dead players only watch');
}));
test('unknown code is refused; the server answers its health check and serves no pages', () => withServer({}, async port => {
  const c = await client(port); c.send({ t: 'join', mode: 'code', code: 'ZZZZ' }); assert.match((await c.until(m => m.t === 'err')).m, /No room/);
  assert.equal((await fetch(`http://127.0.0.1:${port}/../server.js`)).status, 404);
  assert.equal((await fetch(`http://127.0.0.1:${port}/health`)).status, 200);
  for (const p of ['/', '/index.html', '/sim.js']) assert.equal((await fetch(`http://127.0.0.1:${port}${p}`)).status, 404);
}));
test('1v1 without bots: needs both crews, first to the goal wins, then everyone is asked again', () => withServer({ goWait: .1, roundWait: .1, endWait: .2, winAt: 2 }, async (port, s) => {
  const a = await client(port); a.send({ t: 'join', mode: 'create', name: 'A', cls: 'mill' }); const { code } = await a.until(m => m.t === 'room'), r = s.rooms.get(code);
  a.send({ t: 'bots', on: false }); a.send({ t: 'ready', on: true }); await new Promise(q => setTimeout(q, 300)); assert.equal(r.phase, 'lobby', 'nobody to fight');
  const b = await client(port); b.send({ t: 'join', mode: 'code', code, name: 'B', cls: 'sea' }); await b.until(m => m.t === 'room'); b.send({ t: 'ready', on: true });
  for (let n = 1; n <= 3; n++) { // B takes the first round, A the next two
    const g = await a.until(m => m.t === 'begin' && m.round === n); assert.equal(g.roster.length, 2); await new Promise(q => setTimeout(q, 50)); r.match.hurt(r.match.units.find(u => u.team === (n > 1 ? 1 : 0)), 1e6, -1);
    const e = await a.until(m => m.t === 'end' && m.round === n); assert.deepEqual(e.wins, [n - 1, 1]); assert.equal(e.final, n === 3);
    if (n === 1) { const c = await client(port); c.send({ t: 'join', mode: 'code', code, name: 'C' }); await c.until(m => m.t === 'room'); c.ws.close(); }
  }
  await a.until(m => m.t === 'room' && m.phase === 'lobby' && m.wins[0] === 2); await new Promise(q => setTimeout(q, 300)); assert.equal(r.phase, 'lobby'); assert.ok(r.clients.every(c => !c.ready), 'ready again first');
}));
test('without bots, leaving hands the match to the other crew', () => withServer({ goWait: .1, roundWait: .1, endWait: 5 }, async (port, s) => {
  const a = await client(port), b = await client(port); a.send({ t: 'join', mode: 'create', name: 'A' }); const { code } = await a.until(m => m.t === 'room'); a.send({ t: 'bots', on: false }); b.send({ t: 'join', mode: 'code', code, name: 'B' }); await b.until(m => m.t === 'room'); await new Promise(q => setTimeout(q, 50)); for (const c of [a, b]) c.send({ t: 'ready', on: true });
  await a.until(m => m.t === 'begin'); b.ws.close(); const e = await a.until(m => m.t === 'end'); assert.equal(e.winner, 0); assert.equal(e.final, true);
}));
test('a public match leaves people behind who are not ready, and old copies are told to update', () => withServer({ quickWait: .6, goWait: .1 }, async port => {
  const a = await client(port), b = await client(port); for (const c of [a, b]) { c.send({ t: 'join', mode: 'quick', name: 'Q' }); await c.until(m => m.t === 'room'); } a.send({ t: 'ready', on: true });
  assert.match((await b.until(m => m.t === 'err')).m, /not ready/); await a.until(m => m.t === 'begin');
  const old = await client(port); old.send({ t: 'join', mode: 'quick', v: 1 }); assert.match((await old.until(m => m.t === 'err')).m, /out of date/);
}));

// ---- the leaderboard ----
const { Scores, keyOf } = require('../scores.js');
test('kills and damage reach the leaderboard once, and a bot\'s work before you took over is not yours', () => withServer({ goWait: .1, roundWait: .1, endWait: .3, winAt: 9 }, async (port, s) => {
  const top = async id => (await fetch(`http://127.0.0.1:${port}/top${id ? '?me=' + keyOf(id) : ''}`)).json();
  assert.deepEqual((await top()).top, []);
  const a = await client(port); a.send({ t: 'join', mode: 'create', name: 'Ann', cls: 'mill', id: 'secret-ann-1' }); const { code } = await a.until(m => m.t === 'room'); a.send({ t: 'ready', on: true });
  const g = await a.until(m => m.t === 'begin'), r = s.rooms.get(code), foes = () => r.match.units.filter(u => u.team !== r.match.units[g.you].team);
  r.match.hurt(foes()[0], 1e6, g.you); const hp0 = foes()[0].max; assert.equal((await top()).players, 0, 'counted at the end of the round');
  const bot = r.match.units.find(u => u.bot && u.team === 1 - r.match.units[g.you].team && u.alive); for (const u of r.match.units) if (u.bot) u.kills = 7;
  const b = await client(port); b.send({ t: 'join', mode: 'code', code, name: 'Bob', cls: 'sea', id: 'secret-bob-1' }); const bb = await b.until(m => m.t === 'begin'); assert.ok(bb.you >= 0 && bot);
  r.match.hurt(r.match.units.find(u => u.alive && u.team !== r.match.units[bb.you].team && u.i !== g.you && u.i !== bb.you), 100, bb.you);
  b.ws.close(); await new Promise(q => setTimeout(q, 150)); let t = await top('secret-bob-1'); assert.equal(t.me.kills, 0, 'not the bot\'s seven'); assert.ok(t.me.damage >= 100 && t.me.you, 'leaving early still counts');
  for (const u of foes()) r.match.hurt(u, 1e6, g.you); await a.until(m => m.t === 'end'); t = await top('secret-ann-1');
  assert.equal(t.top[0].name, 'Ann'); assert.ok(t.top[0].kills >= 3 && t.top[0].damage >= hp0 && t.top[0].you && t.me.rank === 1); assert.equal(t.top[0].rounds, 1); const k = t.me.kills;
  a.ws.close(); await new Promise(q => setTimeout(q, 150)); t = await top(); assert.equal(t.top[0].kills, k, 'never twice'); assert.ok(!JSON.stringify(t).includes('secret') && !JSON.stringify(t).includes(keyOf('secret-ann-1')), 'ids stay private'); assert.equal(t.me, null);
}));
test('the leaderboard adds up, sorts by kills then damage, and finds you far down', () => {
  const s = new Scores(); for (let i = 0; i < 80; i++) s.add('p-' + i, 'P' + i, 'sea', i, 1000 - i); s.add('p-3', 'New name', 'mill', 500, 5); s.add('p-x', 'X', 'lamp', 79, 9999); s.add(null, 'No id', 'mill', 9, 9);
  const b = s.board(keyOf('p-0')); assert.equal(b.players, 81); assert.equal(b.top.length, 50); assert.deepEqual(b.top.slice(0, 3).map(r => r.name), ['New name', 'X', 'P79']); assert.deepEqual(b.top[0], { rank: 1, name: 'New name', cls: 'mill', kills: 503, damage: 1002, rounds: 2, you: false }); assert.equal(b.me.rank, 81); assert.ok(b.me.you);
});
test('scores are kept in a database, survive a restart, and wait for one that is away', { skip: !process.env.TEST_DATABASE_URL && 'set TEST_DATABASE_URL to a scratch database' }, async () => {
  const url = process.env.TEST_DATABASE_URL, id = 'db-' + Date.now(), log = () => {}, one = new Scores({ url, log }), two = new Scores({ url, log });
  one.add(id, "O'Neil; DROP", 'mill', 2, 3000); await one.close(); two.add(id, 'Dee', 'sea', 1, 500); await two.close(); // an old and a new server at once
  const three = new Scores({ url, log }); await three.flush(); const me = three.board(keyOf(id)).me; assert.deepEqual([me.name, me.kills, me.damage, me.rounds], ['Dee', 3, 3500, 2]);
  const q = three.db.query; three.db.query = () => Promise.reject(new Error('away')); three.add(id, 'Dee', 'sea', 4, 10); await three.flush(); assert.equal(three.board(keyOf(id)).me.kills, 7); three.db.query = q; await three.close();
  const four = new Scores({ url, log }); await four.flush(); assert.equal(four.board(keyOf(id)).me.kills, 7); await four.close();
});
