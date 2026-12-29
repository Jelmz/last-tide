// The real server, on this computer only, behind a slow and uneven connection, with friends who join whoever turns up and fight.
// Nothing here ever reaches the server the players use.
// node Tools/testserver.js SERVER_FOLDER [port=3100] [lag=45] [jit=15] [winAt=2] [endAfter=0] [friends=1] [late=0] [dropAfter=0] [quickWait=45] [seed=60] [life=240]
const path = require('path'), net = require('net'), home = path.resolve(process.argv[2]), need = f => require(path.join(home, f));
const { createServer } = need('server.js'), Sim = need('sim.js'), WebSocket = need('node_modules/ws');
const o = { port: 3100, lag: 45, jit: 15, winAt: 2, endAfter: 0, friends: 1, late: 0, dropAfter: 0, quickWait: 45, seed: 60, life: 240, endWait: 6 };
for (const a of process.argv.slice(3)) { const [k, v] = a.split('='); if (!(k in o)) throw new Error('No option ' + k); o[k] = +v; }
const now = () => performance.now(), say = (...a) => console.log((now() / 1000).toFixed(1).padStart(6), ...a);
const server = createServer({ winAt: o.winAt, quickWait: o.quickWait, endWait: o.endWait });
const names = ['Saltbeard', 'Mira', 'Old Hob', 'Tamsin', 'Wreckling', 'Bess', 'Corvin', 'Pell', 'Undertow', 'Gwen'];
for (let i = 0; i < o.seed; i++) server.scores.add('seeded_player_' + i, names[i % 10] + (i > 9 ? ' ' + i : ''), Sim.CLASS_IDS[i % 4], Math.round(900 / (i + 2)), Math.round(2.1e6 / (i + 2)), 40 - i % 30);
const friends = new Set(), open = new Set();

server.listen(0, '127.0.0.1', () => {
  const inner = server.address().port;
  // Bytes arrive late, but never out of order.
  const slow = (from, to) => { let at = 0; from.on('data', d => { const t = Math.max(at, now() + o.lag + Math.random() * o.jit); at = t; setTimeout(() => { if (!to.destroyed) to.write(d); }, t - now()); }); from.on('close', () => setTimeout(() => to.destroy(), o.lag + o.jit + 5)); from.on('error', () => {}); };
  net.createServer(a => { const b = net.connect(inner, '127.0.0.1'); a.setNoDelay(true); b.setNoDelay(true); open.add(a); a.on('close', () => open.delete(a)); slow(a, b); slow(b, a); }).listen(o.port, '127.0.0.1', () => say('up on', o.port));

  function friend(i, mode, code) {
    const id = 'friend_number_' + i, ws = new WebSocket('ws://127.0.0.1:' + inner); friends.add(id); let me = -1, n = 0, s = 0, k = 0, timer; const tell = m => ws.readyState === 1 && ws.send(JSON.stringify(m)), aim = { x: 0, y: 0 }; let b = 0, sk = 0;
    ws.on('open', () => tell({ t: 'join', id, name: names[i], cls: Sim.CLASS_IDS[(i + 1) % 4], v: Sim.PROTO, mode, code }));
    ws.on('message', d => {
      const m = JSON.parse(d);
      if (m.t === 'room' && m.phase === 'lobby') { me = -1; const mine = m.members.find(q => q.you); if (!mine.ready && !timer) timer = setTimeout(() => { timer = null; tell({ t: 'ready', on: true }); }, 2500); }
      if (m.t === 'begin') { me = m.you; s = 0; say(names[i], 'plays', me, 'in round', m.round); }
      if (m.t === 'end') say('round', m.round, 'winner', m.winner, 'wins', m.wins.join('-'), m.final ? 'final' : '');
      if (m.t === 'err') say(names[i], 'was told', m.m);
      if (m.t === 's' && me >= 0) {
        if (++k % 20 === 0) { const u = m.u[me], f = m.u.map((q, j) => [q, j]).filter(([q, j]) => q[4] & Sim.ALIVE && (j !== me)).sort((x, y) => Math.hypot(x[0][0] - u[0], x[0][1] - u[1]) - Math.hypot(y[0][0] - u[0], y[0][1] - u[1]))[0]; if (f) { aim.x = f[0][0]; aim.y = f[0][1]; } b = Math.random() < .6 ? Sim.CAST : Sim.RUN; sk = Math.floor(Math.random() * 4); if (b === Sim.CAST) n++; }
        tell({ t: 'i', s: ++s, ax: aim.x, ay: aim.y, b, n, sk, tg: -1 });
      }
    });
    ws.on('close', () => { clearTimeout(timer); say(names[i], 'left'); });
  }
  if (o.late) for (let i = 0; i < o.friends; i++) friend(i, '', '');
  const been = new Map(), sent = new Set();
  setInterval(() => {
    for (const r of server.rooms.values()) {
      if (!o.late && r.phase === 'lobby' && !sent.has(r.code) && r.clients.length) { sent.add(r.code); say('room', r.code, r.pub ? 'public' : 'private'); for (let i = 0; i < o.friends; i++) setTimeout(friend, 1500 + i * 600, i, r.pub ? '' : 'code', r.code); }
      const key = r.code + r.round; if (r.phase !== 'play') continue; if (!been.has(key)) been.set(key, now()); const t = (now() - been.get(key)) / 1000;
      if (o.endAfter && t > o.endAfter && !r.match.over) for (const u of r.match.units) if (u.team === 1 && u.alive) r.match.forfeit(u);
      if (o.dropAfter && t > o.dropAfter) { o.dropAfter = 0; say('the line is cut'); for (const a of open) a.destroy(); }
    }
  }, 200);
  setTimeout(() => process.exit(0), o.life * 1000);
});
