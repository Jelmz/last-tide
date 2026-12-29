// Plays seeded bot matches with the server's own rules and writes every step, for parity.cpp to repeat.
// node Tools/golden.js path/to/sim.js OUT.txt [matches]
const fs = require('fs'), path = require('path'), S = require(path.resolve(process.argv[2])), out = [], N = +(process.argv[4] || 23);
out.push(N);
for (let g = 0; g < N; g++) {
  const seed = 4000 + g * 31, rnd = S.seeded(seed), m = new S.Match(S.fillRoster([], rnd), rnd, g % 2 ? 7 : undefined), log = [];
  while (!m.over && m.t < 60) {
    m.step(); const s = m.snapshot();
    log.push(s.u.map(u => [u[0], u[1], u[2], u[3], u[4], u[5], u[7], u[8], u[9]].join(' ')).join(' ') + ` ${s.p.length} ${s.l.length} ${s.f.length} ${s.m.length} ${s.ev.length}`);
  }
  out.push(`${seed} ${g % 2 ? 7 : -1} ${log.length} ${m.winner}`, m.roster().map(r => `${r.name} ${r.cls} ${r.team}`).join(' '), ...log, m.stats().map(x => `${x.kills} ${x.dealt}`).join(' '));
}
fs.writeFileSync(process.argv[3], out.join('\n') + '\n'); console.log('matches', N);
