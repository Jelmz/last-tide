const test = require('node:test'), assert = require('node:assert');
const WebSocket = require('ws');
const S = require('../public/sim.js');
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
  for (const [cls, id, d, s] of [['mill', 'whirl', 4, 1], ['mill', 'slice', 1.5, .8], ['mill', 'vault', 5, 1], ['lamp', 'lamp', 4, 1.5], ['lamp', 'puddle', 4, 1],
    ['sea', 'spout', 4, 1.5], ['sea', 'storm', 3, 1], ['sea', 'levi', 1.5, 3], ['sea', 'angler', 1.5, 3], ['fossil', 'tusk', 6, 1], ['fossil', 'wave', 6, 1], ['fossil', 'ammo', 5, 1.6]]) {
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
  hold(m, 'tele', 8, 0, .3); release(m); assert.ok(Math.hypot(u.x - 8, u.y) < 2.5, `${u.x},${u.y}`);
  for (let i = 0; i < 20; i++) { const x = u.x, y = u.y; hold(m, 'tele', i % 2 ? 8 : -8, 4, .45); if (Math.hypot(u.x - x, u.y - y) > 5) jumps++; }
  assert.equal(jumps, 20);
});
test('clicking the ground runs there and stops', () => {
  const m = duel('sea', 'mill', 60), u = m.units[0]; m.setInput(u, { ...S.idle(), b: S.RUN, ax: 5, ay: 1 }); m.setInput(u, S.idle());
  run(m, .2); assert.ok(u.x > 3 && u.x < 4.5, 'three times the old pace'); run(m, 1); assert.deepEqual([u.x, u.y], [5, 1]);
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
test('one lock: teleport, lamps, then teleport again, all without letting go', () => {
  const m = duel('lamp', 'mill', 10), [u, t] = m.units, n = N++, L = idx('lamp', 'lamp'), inp = (sk, tg = -1) => ({ ax: -8, ay: 0, b: S.CAST, n, sk, tg }), near = () => Math.hypot(u.x - t.x, u.y - t.y);
  run(m, .1, () => m.setInput(u, inp(0, 1))); assert.ok(near() < 1.1, 'first jump follows the lock');
  t.x = 6; t.y = 9; run(m, 1.1, () => m.setInput(u, inp(L))); assert.equal(m.lockOf(u), 1); assert.ok(m.lamps.length >= 2); assert.ok(m.lamps.every(l => Math.hypot(l.x - t.x, l.y - t.y) < .1), 'lamps land on the target');
  t.x = -6; t.y = 9; run(m, .5, () => m.setInput(u, inp(0))); assert.ok(near() < 1.1, 'swapping back to teleport uses the lock again');
  t.x = 9; t.y = -9; run(m, .9, () => m.setInput(u, inp(0))); assert.ok(near() > 8, 'but only for one jump while the mouse is elsewhere');
  run(m, .5, () => m.setInput(u, inp(0, 1))); assert.ok(near() < 1.1, 'mouse on them: keeps chasing');
});
test('a held button switches to the newly chosen skill', () => {
  const m = duel('fossil', 'mill', 8), u = m.units[0], n = hold(m, 'tusk', 8, 0, .1, 1); let k = new Set();
  run(m, 1, () => { m.setInput(u, { ax: 8, ay: 0, b: S.CAST, n, sk: idx('fossil', 'ammo'), tg: -1 }); for (const s of m.shots) if (s.t0 === undefined) { s.t0 = 1; k.add(s.k); } });
  assert.ok(k.has('ammo')); assert.ok(m.shots.some(s => s.k === 'ammo')); assert.equal(m.lockOf(u), 1);
});
test('teleport flows into a spin at once, and out of it again', () => {
  const m = duel('mill', 'sea', 15), [u, t] = m.units, n = N++, inp = sk => ({ ax: t.x, ay: t.y, b: S.CAST, n, sk, tg: 1 });
  let i = 0; while (t.hp === t.max && i++ < 30) { m.setInput(u, inp(u.x > 10 ? 1 : 0)); m.step(); } assert.ok(i <= 5, `first cut after ${i} steps`);
  run(m, .15, () => m.setInput(u, inp(1))); assert.ok(u.whirl); t.x = 0; t.y = 14; i = 0; while (Math.hypot(u.x - t.x, u.y - t.y) > 1.2 && i++ < 30) { m.setInput(u, inp(0)); m.step(); } assert.ok(i <= 6, `out in ${i} steps`);
});
test('the spin cannot be locked, and small circles beat sitting on someone or beside them', () => {
  const spin = aim => { const m = duel('mill', 'sea', 1.3), [u, t] = m.units, n = N++; t.hp = t.max = 1e5; let k = 0; run(m, 2, () => { m.setInput(u, { ...aim(k++ / 30, u, t), b: S.CAST, n, sk: 1, tg: 1 }); assert.equal(m.lockOf(u), -1); }); return t.max - t.hp; };
  const circle = spin((k, u, t) => { const a = Math.atan2(u.y - t.y, u.x - t.x) + .75; return { ax: t.x + 1.4 * Math.cos(a), ay: t.y + 1.4 * Math.sin(a) }; }), on = spin((k, u, t) => ({ ax: t.x, ay: t.y })), beside = spin((k, u) => ({ ax: u.x, ay: u.y }));
  assert.ok(circle > on * 2 && circle > beside * 2, `circling ${circle | 0}, on top ${on | 0}, beside ${beside | 0}`);
});
test('hit recovery: holds back skills and slows running, core skills most, but teleport always gets out', () => {
  for (const k of ['whirl', 'tusk', 'spout']) for (const o of ['graze', 'wave', 'storm', 'ammo']) assert.ok(S.REC[k] > S.REC[o]);
  const m = duel('fossil', 'sea', 30), [u] = m.units, T = idx('fossil', 'tusk'); m.hurt(u, 10, 1, .3);
  m.setInput(u, { ax: 9, ay: 0, b: S.CAST, n: 1, sk: T, tg: -1 }); run(m, .2); assert.equal(u.act, null); assert.equal(m.shots.length, 0); run(m, .35, () => m.setInput(u, { ax: 9, ay: 0, b: S.CAST, n: 1, sk: T, tg: -1 })); assert.equal(m.shots.length, 1, 'the held skill goes off once recovered');
  let i = 0; m.setInput(u, { ax: -9, ay: 0, b: S.CAST, n: 2, sk: 0, tg: -1 }); while (u.x === 0 && i++ < 30) { m.hurt(u, 1, 1, .3); m.step(); } assert.ok(i <= 8, `teleported out after ${i} steps while being hit every step`);
});
test('casting speed: every class keeps its own count of 25ths of a second, for every cast it has', () => {
  const want = { mill: 9, lamp: 10, sea: 10, fossil: 9 };
  for (const cls of S.CLASS_IDS) S.CLASSES[cls].skills.forEach((s, sk) => {
    if (s.move || s.swing || s.cd) return; // the spin and vault are not casts, the slice is a slow swing, the leviathan has a wait
    const m = duel(cls, 'mill', 60), u = m.units[0], n = N++; let c = 0; run(m, 36, () => { m.t = 1; u.hp = u.max; m.setInput(u, { ax: u.x > 0 ? -6 : 6, ay: 0, b: S.CAST, n, sk, tg: -1 }); c += m.events.filter(e => e[0] === 'cast').length; m.events = []; });
    assert.ok(Math.abs(36 / c * 25 - want[cls]) < .1, `${cls} ${s.id}: ${36 / c * 25} frames`);
  });
});
test('all casts share one clock, so a teleport and a spell cannot be squeezed into one', () => {
  const m = duel('fossil', 'mill', 30), u = m.units[0], at = [], n = N++; let i = 0; run(m, 1.5, () => { m.setInput(u, { ax: 5, ay: 0, b: S.CAST, n, sk: i++ % 2 ? 1 : 0, tg: -1 }); if (m.events.some(e => e[0] === 'cast')) at.push(i * S.DT); m.events = []; });
  for (let k = 1; k < at.length; k++) assert.ok(at[k] - at[k - 1] > .32, at.map(v => v.toFixed(2)).join(' '));
});
test('sea creatures can be locked and killed, and barely scratch', () => {
  const m = duel('fossil', 'sea', 12), [u, t] = m.units; m.summon(t, 'levi'); const q = m.pets[0], n = N++; let on = 0; run(m, 4, () => { m.setInput(u, { ax: 0, ay: 9, b: S.CAST, n, sk: 1, tg: 8 + q.id }); on = Math.max(on, m.lockOf(u)); }); assert.equal(on, 8 + q.id); assert.ok(q.hp <= 0 && !m.pets.length, 'killed'); assert.equal(m.lockOf(u), -1, 'lock ends with it');
  const b = duel('sea', 'mill', 1.5); b.summon(b.units[0], 'levi'); run(b, 5); const lost = b.units[1].max - b.units[1].hp; assert.ok(lost > 0 && lost < 80, `${lost} in five seconds`);
});
test('a lock breaks for good two screens away', () => {
  const m = duel('fossil', 'mill', 50), [u, t] = m.units, n = N++, go = () => m.setInput(u, { ax: 9, ay: 0, b: S.CAST, n, sk: 1, tg: 1 }); run(m, .2, go); assert.equal(m.lockOf(u), 1); t.x = 57; run(m, .1, go); assert.equal(m.lockOf(u), -1); t.x = 20; run(m, .2, go); assert.equal(m.lockOf(u), -1);
});
test('vault has no cooldown', () => { const m = duel('mill', 'sea', 60), u = m.units[0], n = N++; let c = 0; run(m, 3, () => { m.setInput(u, { ax: u.x + (u.x > 5 ? -9 : 9), ay: 0, b: S.CAST, n, sk: 2, tg: -1 }); c += m.events.filter(e => e[0] === 'boom').length; m.events = []; }); assert.ok(c >= 6, `${c} landings`); });
test('sea creatures: one kind at a time, five anglers at most, and they follow a teleport', () => {
  const m = duel('sea', 'mill', 60), u = m.units[0]; hold(m, 'angler', 5, 0, 3); assert.equal(m.pets.length, 5); hold(m, 'levi', 5, 0, .9); assert.deepEqual(m.pets.map(q => q.k), ['levi']);
  hold(m, 'tele', 15, 0, .1); release(m); run(m, .5); assert.ok(Math.hypot(m.pets[0].x - u.x, m.pets[0].y - u.y) < 2); hold(m, 'angler', 5, 0, .5); assert.deepEqual(m.pets.map(q => q.k), ['angler']);
  m.hurt(u, 1e6, 1); m.step(); assert.equal(m.pets.length, 0);
});
test('the leviathan stops ammonites and mill slices; lances pierce it; anglers soak spins', () => {
  const set = (cls, k, d = 2.4) => { const m = duel(cls, 'sea', d), t = m.units[1]; m.summon(t, k); return [m, m.units[0], t, m.pets[0]]; };
  let [m, u, t, q] = set('fossil', 'levi', 8); m.stepThings = () => {}; q.x = 6.5; hold(m, 'ammo', 8, 0, .3, 1); release(m); run(m, 2); assert.equal(t.hp, t.max); assert.ok(q.hp < q.max);
  [m, u, t, q] = set('fossil', 'levi', 8); m.stepThings = () => {}; q.x = 6.5; hold(m, 'tusk', 8, 0, .2, 1); release(m); run(m, 1); assert.ok(t.hp < t.max && q.hp < q.max);
  for (const [side, hit] of [[1.2, false], [3.8, true]]) { [m, u, t, q] = set('mill', 'levi'); m.stepThings = () => {}; q.x = side; hold(m, 'slice', 2.4, 0, .4, 1); assert.equal(t.hp < t.max, hit, `leviathan at ${side}`); }
  [m, u, t, q] = set('mill', 'angler', 1.5); assert.ok(m.shielded(u, t, 'angler') === null || q.x === t.x); q.x = .8; q.y = 0; assert.equal(m.shielded(u, t, 'angler'), q);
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
test('vault stuns briefly, no defensive skills remain, ammonite sits just under the lance', () => {
  const m = duel('mill', 'sea', 6), t = m.units[1]; hold(m, 'vault', 6, 0, .1); release(m); run(m, .4); assert.ok(t.stun > 0 && t.stun < .5);
  assert.deepEqual(S.CLASS_IDS.map(c => S.CLASSES[c].skills.map(k => k.id).join()), ['tele,whirl,vault,slice', 'tele,lamp,puddle', 'tele,spout,storm,levi,angler', 'tele,tusk,wave,ammo']);
  const hit = (id) => { const d = duel('fossil', 'mill', 5), n = N++; d.setInput(d.units[0], { ax: 5, ay: 0, b: S.CAST, n, sk: idx('fossil', id), tg: 1 }); d.setInput(d.units[0], S.idle()); run(d, 3); return d.units[1].max - d.units[1].hp; };
  assert.ok(hit('ammo') < hit('tusk') && hit('ammo') > hit('tusk') * .8);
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
  m.setInput(u, { ...S.idle(), b: S.RUN, ax: -5, ay: 0 }); run(m, .3); assert.ok(u.x < -2);
});
test('you cannot lock crewmates or the dead', () => {
  const m = duel('fossil', 'mill', 8); m.units[1].team = 0; hold(m, 'tusk', 8, 0, .1, 1); assert.equal(m.lockOf(m.units[0]), -1);
});
test('the puddle is wide; a stunned fighter cannot cast but can walk out', () => {
  assert.ok(S.PUDDLE_R > 2);
  const m = duel('lamp', 'mill', 5), t = m.units[1]; hold(m, 'puddle', 5, 0, .4, 1); release(m); assert.ok(t.stun > 0);
  m.setInput(t, { ax: 20, ay: 0, b: S.CAST, n: 5, sk: 0, tg: -1 }); run(m, .1); assert.ok(t.x < 6, 'no teleport while stunned');
  m.setInput(t, { ...S.idle(), b: S.RUN, ax: 20, ay: 0 }); run(m, .4); assert.ok(t.x > 5 + S.PUDDLE_R, 'walked out'); 
  run(m, 1); assert.equal(t.stun, 0); t.stunSafe = .5; m.stun(t, .9); assert.equal(t.stun, 0, 'grace');
});
test('the shard wave is wide, light and crosses several screens', () => {
  const m = duel('fossil', 'mill', 70), t = m.units[1]; let a = 0; while (S.blocked(0, 0, 72 * Math.cos(a), 72 * Math.sin(a))) a += .05;
  t.x = 70 * Math.cos(a); t.y = 70 * Math.sin(a); hold(m, 'wave', 20 * Math.cos(a + .3), 20 * Math.sin(a + .3), .3); release(m); run(m, 5); const lost = t.max - t.hp; assert.ok(lost > 0 && lost < 75, `lost ${lost}`);
});
test('the ammonite is slower than a runner and hunts its target', () => {
  const m = duel('fossil', 'mill', 10), t = m.units[1]; hold(m, 'ammo', 10, 0, .3, 1); release(m); t.x = 0; t.y = 10; run(m, 4); assert.ok(t.hp < t.max); assert.ok(8.5 < S.CLASSES.mill.speed);
});
test('death is final and ends the match', () => { const m = duel('mill', 'sea'); m.hurt(m.units[1], 9999, 0); m.step(); assert.ok(m.over); assert.equal(m.winner, 0); assert.equal(m.units[0].kills, 1); run(m, 5); assert.equal(m.units[1].alive, false); });
test('the tide always ends an idle match', () => { const m = duel('mill', 'mill', 4); let n = 0; while (!m.over && n++ < 30 * 400) m.step(); assert.ok(m.over); });
test('hostile input is neutralised', () => { assert.deepEqual(S.cleanInput({ ax: NaN, ay: 1e9, b: 7, n: -4, sk: 99, tg: 'x' }), { ax: 0, ay: 200, b: 0, n: 0, sk: 0, tg: -1 }); });

// ---- network ----
const client = port => new Promise(ok => {
  const ws = new WebSocket(`ws://127.0.0.1:${port}`), c = { ws, log: [], waits: [] };
  c.send = o => ws.send(typeof o === 'string' ? o : JSON.stringify(o));
  c.until = f => new Promise((res, rej) => { const hit = c.log.find(f); if (hit) return res(hit); const to = setTimeout(() => rej(new Error('timed out waiting for ' + f)), 8000); c.waits.push([f, m => { clearTimeout(to); res(m); }]); });
  ws.on('message', d => { const m = JSON.parse(d); c.log.push(m); c.waits = c.waits.filter(([f, r]) => { if (f(m)) { r(m); return false; } return true; }); });
  ws.on('open', () => ok(c));
});
async function withServer(opts, fn) {
  const s = createServer(opts); await new Promise(r => s.listen(0, r));
  try { await fn(s.address().port, s); } finally { for (const w of s.wss.clients) w.terminate(); await new Promise(r => s.close(r)); }
}

test('eight people get one balanced 4v4 and their inputs move them', () => withServer({ quickWait: 5, fullWait: .2 }, async port => {
  const cs = []; for (let i = 0; i < 8; i++) { const c = await client(port); c.send({ t: 'join', mode: 'quick', name: 'P' + i, cls: S.CLASS_IDS[i % 4] }); await c.until(m => m.t === 'room'); cs.push(c); }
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
test('private rooms: code, host start, bots fill, leaver becomes a bot', () => withServer({}, async (port, s) => {
  const a = await client(port); a.send({ t: 'join', mode: 'create', name: 'Host', cls: 'lamp' }); const room = await a.until(m => m.t === 'room');
  const b = await client(port); b.send({ t: 'join', mode: 'code', code: room.code.toLowerCase(), name: '<b>x</b>', cls: 'nope' });
  const seen = await b.until(m => m.t === 'room'); assert.equal(seen.members[1].name, 'bxb'); assert.equal(seen.members[1].cls, 'mill');
  b.send({ t: 'start' }); b.send('garbage'); b.send('null'); a.send({ t: 'start' });
  const bg = await b.until(m => m.t === 'begin'); assert.equal(bg.roster.length, 8); assert.equal(bg.roster.filter(r => r.bot).length, 6);
  const late = await client(port); late.send({ t: 'join', mode: 'code', code: room.code, name: 'Late' }); const lb = await late.until(m => m.t === 'begin'); assert.ok(lb.you >= 0 && lb.was && !lb.roster[lb.you].bot); assert.equal(lb.roster[lb.you].name, 'Late'); assert.equal((await a.until(m => m.t === 'roster')).joined, lb.you);
  b.ws.close(); await new Promise(r => setTimeout(r, 150)); assert.ok(s.rooms.get(room.code).match.units[bg.you].bot);
  a.ws.close(); late.ws.close(); await new Promise(r => setTimeout(r, 150)); assert.equal(s.rooms.size, 0, 'empty rooms are cleaned up');
}));
test('late arrivals fill all eight places, control their fighter, and cannot buy a second life', () => withServer({ quickWait: .2 }, async (port, s) => {
  const join = async (o) => { const c = await client(port); c.send({ t: 'join', mode: 'quick', name: 'L', cls: 'sea', ...o }); c.b = await c.until(m => m.t === 'begin'); return c; };
  const first = await join({ id: 'player-000' }), room = [...s.rooms.values()][0], cs = [first];
  for (let i = 1; i < 8; i++) cs.push(await join({ id: 'player-00' + i }));
  assert.equal(s.rooms.size, 1); assert.equal(new Set(cs.map(c => c.b.you)).size, 8); assert.ok(room.match.units.every(u => !u.bot));
  const l = cs[7], me = l.b.you; room.match.t = 0; const x = room.match.units[me]; l.send({ t: 'i', s: 1, ax: 0, ay: 0, b: S.CAST, n: 1, sk: 0, tg: -1 });
  const d0 = Math.hypot(x.x, x.y); await new Promise(r => setTimeout(r, 500)); assert.ok(d0 - Math.hypot(x.x, x.y) > 10, 'late player teleported');
  cs[1].ws.close(); await new Promise(r => setTimeout(r, 100)); const back = await join({ id: 'player-001' }); assert.equal(back.b.you, cs[1].b.you, 'gets the same fighter back');
  room.match.hurt(room.match.units[me], 1e6, 0); l.ws.close(); cs[2].ws.close(); await new Promise(r => setTimeout(r, 100));
  const cheat = await client(port); cheat.send({ t: 'join', mode: 'code', code: room.code, id: 'player-007', name: 'X' }); assert.equal((await cheat.until(m => m.t === 'begin')).you, -1, 'dead players only watch');
}));
test('unknown code is refused; only listed files are served', () => withServer({}, async port => {
  const c = await client(port); c.send({ t: 'join', mode: 'code', code: 'ZZZZ' }); assert.match((await c.until(m => m.t === 'err')).m, /No room/);
  assert.equal((await fetch(`http://127.0.0.1:${port}/../server.js`)).status, 404);
  assert.equal((await fetch(`http://127.0.0.1:${port}/health`)).status, 200);
  const bit = await fetch(`http://127.0.0.1:${port}/menu.mp3`, { headers: { range: 'bytes=10-19' } }); assert.equal(bit.status, 206); assert.equal((await bit.arrayBuffer()).byteLength, 10); assert.match(bit.headers.get('content-range'), /^bytes 10-19\/\d+$/);
  assert.match(await (await fetch(`http://127.0.0.1:${port}/`)).text(), /<html lang="en" data-online>/);
}));
