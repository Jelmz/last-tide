const test = require('node:test'), assert = require('node:assert');
const WebSocket = require('ws');
const S = require('../public/sim.js');
const { createServer } = require('../server.js');

const duel = (a, b, d = 2) => {
  const m = new S.Match([{ name: 'a', cls: a, team: 0 }, { name: 'b', cls: b, team: 1 }]);
  m.t = 0; Object.assign(m.units[0], { x: 0, y: 0 }); Object.assign(m.units[1], { x: d, y: 0 });
  return m;
};
const press = (m, b, secs) => { for (let i = 0; i < secs * 30; i++) { m.units[0].input = { x: 0, y: 0, ax: m.units[1].x, ay: m.units[1].y, b }; m.step(); } };

test('every offensive skill deals damage', () => {
  for (const [cls, b, d, s] of [['mill', 1, 1.4, .3], ['mill', 2, 1.2, .5], ['mill', 4, 4, 1], ['lamp', 1, 4, 1], ['lamp', 2, 4, 2], ['lamp', 8, 1.5, 1],
    ['kite', 1, 4, 1], ['kite', 2, 4, 2], ['kite', 4, 2, 1], ['kite', 8, 2, .3], ['fossil', 1, 4, 1], ['fossil', 2, 4, 1]]) {
    const m = duel(cls, 'fossil', d); press(m, b, s);
    assert.ok(m.units[1].hp < m.units[1].max, `${cls} button ${b}`);
  }
});
test('Overwick bursts planted lamps', () => { const m = duel('lamp', 'mill', 3); press(m, 2, .1); assert.equal(m.lamps.length, 1); const hp = m.units[1].hp; press(m, 4, .1); assert.equal(m.lamps.length, 0); assert.ok(m.units[1].hp < hp); });
test('ribs block shots', () => { const m = duel('kite', 'fossil', 6); m.ribs.push({ id: 1, x: 3, y: 0, r: .42, hp: 400, life: 9, team: 1 }); press(m, 1, 1); assert.equal(m.units[1].hp, m.units[1].max); });
test('shields soak damage', () => { const m = duel('fossil', 'mill'); press(m, 8, .1); const u = m.units[0], hp = u.hp; m.hurt(u, 50, 1); assert.equal(u.hp, hp); });
test('death is final and ends the match', () => { const m = duel('mill', 'kite'); m.hurt(m.units[1], 9999, 0); m.step(); assert.ok(m.over); assert.equal(m.winner, 0); assert.equal(m.units[0].kills, 1); for (let i = 0; i < 300; i++) m.step(); assert.equal(m.units[1].alive, false); });
test('the tide always ends an idle match', () => { const m = duel('mill', 'mill', 4); let n = 0; while (!m.over && n++ < 30 * 260) m.step(); assert.ok(m.over); });
test('no friendly fire', () => { const m = duel('kite', 'mill'); m.units[1].team = 0; press(m, 1, 1); assert.equal(m.units[1].hp, m.units[1].max); });
test('hostile input is neutralised', () => { const i = S.cleanInput({ x: 1e9, y: 'x', ax: NaN, ay: null, b: 999 }); assert.deepEqual(i, { x: 1, y: 0, ax: 0, ay: 0, b: 999 & 15 }); });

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
  let s = 1; const iv = setInterval(() => c.send({ t: 'i', s: s++, x: 0, y: 1, ax: 0, ay: 0, b: 0 }), 33);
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
  const late = await client(port); late.send({ t: 'join', mode: 'code', code: room.code, name: 'Late' }); assert.equal((await late.until(m => m.t === 'begin')).you, -1);
  b.ws.close(); await new Promise(r => setTimeout(r, 150)); assert.ok(s.rooms.get(room.code).match.units[bg.you].bot);
  a.ws.close(); late.ws.close(); await new Promise(r => setTimeout(r, 150)); assert.equal(s.rooms.size, 0, 'empty rooms are cleaned up');
}));
test('unknown code is refused; only listed files are served', () => withServer({}, async port => {
  const c = await client(port); c.send({ t: 'join', mode: 'code', code: 'ZZZZ' }); assert.match((await c.until(m => m.t === 'err')).m, /No room/);
  assert.equal((await fetch(`http://127.0.0.1:${port}/../server.js`)).status, 404);
  assert.equal((await fetch(`http://127.0.0.1:${port}/health`)).status, 200);
}));
