// Bots only. Prints how each class does when teams are drawn at random.
const S = require('../public/sim.js');
const N = +process.argv[2] || 400, st = {}, wins = [0, 0, 0]; let time = 0, slow = 0;
for (const c of S.CLASS_IDS) st[c] = { n: 0, win: 0, kills: 0, dealt: 0, live: 0 };
const t0 = Date.now(); let steps = 0;
for (let g = 0; g < N; g++) {
  const r = Array.from({ length: 8 }, (_, i) => ({ name: 'b' + i, cls: S.CLASS_IDS[Math.floor(Math.random() * 4)], team: i % 2, bot: true }));
  const m = new S.Match(r);
  while (!m.over && m.t < 200) { m.step(); m.events.length = 0; steps++; }
  if (!m.over) slow++;
  wins[m.winner < 0 ? 2 : m.winner]++; time += m.t;
  for (const u of m.units) { const s = st[u.cls]; s.n++; s.win += u.team === m.winner; s.kills += u.kills; s.dealt += u.dealt; s.live += u.alive; }
}
console.log('left/right/draw', wins, 'avg length', (time / N).toFixed(1) + 's', 'unfinished', slow, 'us/step', ((Date.now() - t0) * 1000 / steps).toFixed(0));
for (const [c, s] of Object.entries(st)) console.log(c.padEnd(7), 'win', (s.win / s.n * 100).toFixed(1) + '%', 'kills', (s.kills / s.n).toFixed(2), 'dmg', (s.dealt / s.n).toFixed(0), 'survive', (s.live / s.n * 100).toFixed(0) + '%');
