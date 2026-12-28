// Plays seeded bot matches with the server's rules and writes what happened, for parity.gd to repeat.
const fs = require('fs'), S = require('../../public/sim.js'), out = [];
for (let g = 0; g < 23; g++) {
  const rnd = S.seeded(4000 + g * 31), m = new S.Match(S.fillRoster([], rnd), rnd, g % 2 ? 7 : undefined), log = [];
  const roster = m.roster();
  while (!m.over && m.t < 40) { m.step(); const s = m.snapshot(); log.push([s.u.map(u => [u[0], u[1], u[2], u[4]]), s.p.length, s.l.length, s.m.length, s.ev.length]); }
  out.push({ seed: 4000 + g * 31, spawn: g % 2 ? 7 : -1, roster, log, stats: m.stats(), winner: m.winner });
}
fs.writeFileSync(process.argv[2], JSON.stringify(out)); console.log('matches', out.length, 'steps', out.map(o => o.log.length).join(' '));
