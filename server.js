// Last Tide server: an authoritative WebSocket game host for the Windows game, and a health check.
// Clients only ever send intentions (move, aim, buttons); all outcomes are decided here.
const http = require('http');
const crypto = require('crypto');
const { WebSocketServer } = require('ws');
const Sim = require('./sim.js');
const { Scores } = require('./scores.js');

const MAX_ROOMS = 100, MAX_CLIENTS = 500, LETTERS = 'BCDFGHJKLMNPQRSTVWXZ';

function createServer(opts = {}) {
  // Seconds: gathering a public match, the last count once all are ready, between rounds, after a match.
  const cfg = { quickWait: 45, goWait: 3, roundWait: 5, endWait: 10, winAt: Sim.WIN_AT, ...opts };
  const rooms = new Map(), scores = opts.scores || new Scores();

  const server = http.createServer((req, res) => {
    const url = req.url.split('?')[0];
    if (url === '/health') {
      res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store' });
      return res.end(JSON.stringify({ game: 'last-tide', ok: true, proto: Sim.PROTO, rooms: rooms.size, players: wss.clients.size }));
    }
    if (url === '/top') { // ?me= the hash of a player's id
      const me = /[?&]me=([0-9a-f]{64})(&|$)/.exec(req.url)?.[1];
      res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store' });
      return res.end(JSON.stringify(scores.board(me)));
    }
    res.writeHead(404); res.end('Not found');
  });
  const wss = new WebSocketServer({ server, maxPayload: 1024 });

  const send = (c, o) => { if (c.ws.readyState === 1) c.ws.send(typeof o === 'string' ? o : JSON.stringify(o)); };

  class Room {
    constructor(code, pub) { this.code = code; this.pub = pub; this.clients = []; this.phase = 'lobby'; this.wait = pub ? cfg.quickWait : -1; this.timer = null; this.bots = true; this.wins = [0, 0]; this.round = 0; this.crew = []; this.seats = new Map(); this.go = false; }

    add(c) {
      const n = [0, 1].map(t => this.clients.filter(o => o.team === t).length);
      c.room = this; c.unit = -1; c.ready = false; c.team = n[0] <= n[1] ? 0 : 1;
      this.clients.push(c);
      this.run();
      this.announce();
      if (this.phase === 'lobby') return;
      const u = this.phase === 'play' ? this.seatFor(c) : null, was = u?.name;
      if (u) this.takeOver(c, u);
      this.begin(c, was); // nobody left to take over: watch until the next match
    }
    // Free to begin: everybody is ready and, without bots, both crews have someone.
    get able() { return this.bots || [0, 1].every(t => this.clients.some(c => c.team === t)); }
    // The living bot a late arrival would play, or null. Their own abandoned fighter first, then the crew
    // with fewer people, then the class they picked, then the healthiest.
    seatFor(c) {
      if (!this.bots) return null; // no bots here: join in at the next round
      const units = this.match.units, mine = units[this.seats.get(c.id)];
      if (mine && !mine.alive) return null; // one life each, even if you leave and come back
      if (mine?.bot) return mine;
      const people = [0, 1].map(t => units.filter(u => u.team === t && !u.bot).length);
      const score = u => -people[u.team] * 100 + (u.cls === c.cls ? 10 : 0) + u.hp / u.max;
      return units.filter(u => u.bot && u.alive).sort((a, b) => score(b) - score(a))[0] || null;
    }
    takeOver(c, u) {
      Object.assign(u, { name: c.name, bot: false, input: Sim.idle(), n: 0, press: null, dest: null, act: null, whirl: null });
      c.unit = u.i; c.team = u.team; c.queue = []; c.ack = 0; c.from = { kills: u.kills, dealt: u.dealt }; // what the bot did is not theirs
      this.seats.set(c.id, u.i);
      for (const o of this.clients) if (o !== c) send(o, { t: 'roster', roster: this.match.roster(), joined: u.i });
    }
    // Put what somebody did in this round on the leaderboard, once.
    credit(c) {
      const u = this.match?.units[c.unit], from = c.from; c.from = null;
      if (u && from && c.known) scores.add(c.id, c.name, u.cls, u.kills - from.kills, Math.round(u.dealt - from.dealt));
    }
    remove(c) {
      this.credit(c);
      this.clients = this.clients.filter(o => o !== c);
      // Somebody who leaves mid-fight is replaced by a bot so the crew is not a body short.
      const u = this.match?.units[c.unit];
      if (u && this.phase !== 'lobby') { if (this.bots) { u.bot = true; u.input = Sim.idle(); } else this.match.forfeit(u); }
      c.room = null; c.unit = -1;
      if (!this.clients.length) { clearInterval(this.timer); this.timer = null; rooms.delete(this.code); } else this.announce();
    }
    announce() {
      for (const c of this.clients) send(c, {
        t: 'room', code: this.code, pub: this.pub, phase: this.phase, wait: Math.ceil(this.wait), bots: this.bots, able: this.able, go: this.go, wins: this.wins, goal: cfg.winAt,
        members: this.clients.map((o, i) => ({ name: o.name, cls: o.cls, team: o.team, host: i === 0, you: o === c, ready: o.ready })),
      });
    }
    run() {
      if (this.timer) return;
      let last = performance.now(), acc = 0;
      this.timer = setInterval(() => {
        const now = performance.now();
        acc = Math.min(acc + (now - last) / 1000, 0.25); last = now;
        while (acc >= Sim.DT) { acc -= Sim.DT; this.tick(); }
      }, 1000 / 60);
    }
    tick() {
      if (this.phase === 'lobby') {
        // Everybody ready: a short count, and it is off if anyone changes their mind or somebody new walks in.
        const go = this.clients.every(c => c.ready) && this.able;
        if (go !== this.go) { this.go = go; this.wait = go ? cfg.goWait : this.pub ? cfg.quickWait : -1; this.announce(); }
        if (this.wait < 0) return;
        const was = Math.ceil(this.wait); this.wait -= Sim.DT;
        if (this.wait <= 0) {
          if (this.go) { this.wins = [0, 0]; this.round = 0; this.crew = []; return this.start(); }
          // A public match does not wait for people who walked away from their screen. If nobody is ready, keep gathering.
          if (this.clients.some(c => c.ready)) for (const c of this.clients.filter(c => !c.ready)) { this.remove(c); send(c, { t: 'err', m: 'The match started without you because you were not ready.' }); }
          else { this.wait = cfg.quickWait; this.announce(); }
          return;
        }
        if (Math.ceil(this.wait) !== was) this.announce();
        return;
      }
      const m = this.match;
      for (const c of this.clients) {
        const u = m.units[c.unit];
        if (!u || !c.queue.length) continue;
        // Fell behind: catch up, but let every press register on the way.
        while (c.queue.length > 3) m.setInput(u, c.queue.shift());
        const next = c.queue.shift(); c.ack = next.s; m.setInput(u, next);
      }
      m.step();
      // Everyone gets the same picture, plus their own fighter's full state so their game can run ahead of us.
      // That part is never rounded: a timer off by a hair makes their next cast show a step late, or not at all.
      const body = JSON.stringify(m.snapshot()).slice(1);
      for (const c of this.clients) if (c.ws.bufferedAmount < 65536) { const u = m.units[c.unit]; send(c, `{"t":"s","ack":${c.ack},${u?.alive ? `"me":${JSON.stringify(m.own(u))},` : ''}${body}`); }
      if (m.over && this.phase === 'play') {
        for (const c of this.clients) this.credit(c);
        this.phase = 'over'; if (m.winner >= 0) this.wins[m.winner]++;
        // Without bots a crew can empty out. The other one has won.
        this.final = Math.max(...this.wins) >= cfg.winAt || !this.able; this.endT = this.final ? cfg.endWait : cfg.roundWait;
        for (const c of this.clients) send(c, { t: 'end', winner: m.winner, stats: m.stats(), wins: this.wins, goal: cfg.winAt, round: this.round, final: this.final, wait: this.endT });
      }
      if (this.phase === 'over' && (this.endT -= Sim.DT) <= 0) {
        if (!this.final && this.able) return this.start();
        this.phase = 'lobby'; this.match = null; this.go = false; this.wait = this.pub ? cfg.quickWait : -1;
        for (const c of this.clients) { c.unit = -1; c.ready = false; }
        this.announce();
      }
    }
    // One round. People keep their crews, and the same bots come back beside them.
    start() {
      const people = this.clients.slice(0, 8), roster = people.map(c => ({ name: c.name, cls: c.cls, team: c.team }));
      if (this.bots) for (const b of this.crew) if (roster.filter(r => r.team === b.team).length < 4) roster.push(b);
      const full = this.bots ? Sim.fillRoster(roster) : roster.map(r => ({ ...r, bot: false }));
      this.crew = full.filter(r => r.bot); this.round++; this.match = new Sim.Match(full);
      this.phase = 'play'; this.wait = 0; this.seats = new Map(people.map((c, i) => [c.id, i]));
      this.clients.forEach((c, i) => { c.unit = i < people.length ? i : -1; c.queue = []; c.ack = 0; c.from = c.unit < 0 ? null : { kills: 0, dealt: 0 }; this.begin(c); });
      this.announce();
    }
    begin(c, was) { send(c, { t: 'begin', you: c.unit, was, roster: this.match.roster(), wins: this.wins, goal: cfg.winAt, round: this.round }); }
  }

  function newRoom(pub) {
    if (rooms.size >= MAX_ROOMS) return null;
    let code;
    do code = Array.from({ length: 4 }, () => LETTERS[crypto.randomInt(LETTERS.length)]).join(''); while (rooms.has(code));
    const r = new Room(code, pub); rooms.set(code, r); return r;
  }

  const cleanName = n => (typeof n === 'string' ? n.replace(/[^\p{L}\p{N} _.'-]/gu, '').trim().slice(0, 14) : '') || 'Castaway';
  const cleanCls = c => (Sim.CLASS_IDS.includes(c) ? c : 'mill');

  function handle(c, m) {
    const r = c.room;
    if (m.t === 'i') {
      if (r?.phase !== 'play' || c.unit < 0) return;
      c.queue.push({ ...Sim.cleanInput(m), s: Number.isSafeInteger(m.s) ? m.s : 0 });
      if (c.queue.length > 30) c.queue.shift();
      return;
    }
    if (m.t === 'join') {
      if (r) r.remove(c);
      if (m.v !== Sim.PROTO) return send(c, { t: 'err', m: 'This copy of the game is out of date. Close it and start it again to update.' });
      c.name = cleanName(m.name); c.cls = cleanCls(m.cls);
      c.known = typeof m.id === 'string' && /^[\w-]{8,40}$/.test(m.id); c.id = c.known ? m.id : crypto.randomUUID();
      let room;
      if (m.mode === 'code') {
        room = rooms.get(String(m.code || '').toUpperCase());
        if (!room) return send(c, { t: 'err', m: 'No room has that code.' });
        if (room.clients.length >= 8) return send(c, { t: 'err', m: 'That room is full.' });
      } else if (m.mode === 'create') room = newRoom(false);
      else {
        // A lobby that is filling up, else a match under way with a bot to replace, else a new lobby.
        const open = [...rooms.values()].filter(o => o.pub && o.clients.length < 8);
        room = open.find(o => o.phase === 'lobby') || open.find(o => o.phase === 'play' && !o.match.over && o.seatFor(c)) || newRoom(true);
      }
      if (!room) return send(c, { t: 'err', m: 'The server is full. Try again in a minute.' });
      return room.add(c);
    }
    if (!r) return;
    if (m.t === 'leave') { r.remove(c); return; }
    if (r.phase !== 'lobby') return;
    const host = !r.pub && r.clients[0] === c;
    if (m.t === 'cls' && Sim.CLASS_IDS.includes(m.cls)) { c.cls = m.cls; r.announce(); }
    if (m.t === 'team' && r.clients.filter(o => o.team !== c.team).length < 4) { c.team = 1 - c.team; c.ready = false; r.announce(); }
    if (m.t === 'ready') { c.ready = m.on === true; r.announce(); }
    if (m.t === 'bots' && host) { r.bots = m.on === true; for (const o of r.clients) o.ready = false; r.announce(); } // the match changed: ask again
  }

  wss.on('connection', ws => {
    if (wss.clients.size > MAX_CLIENTS) return ws.close(1013, 'full');
    const c = { ws, room: null, unit: -1, team: 0, queue: [], ack: 0, ready: false, name: '', cls: 'mill', budget: 120, at: Date.now() };
    ws.alive = true;
    ws.on('pong', () => { ws.alive = true; });
    ws.on('error', () => {});
    ws.on('close', () => c.room?.remove(c));
    ws.on('message', (data, bin) => {
      const now = Date.now();
      c.budget = Math.min(120, c.budget + (now - c.at) * 0.06); c.at = now; // about 60 messages a second
      if (--c.budget < 0) { if (c.budget < -300) ws.close(1008, 'flood'); return; }
      if (bin) return;
      let m; try { m = JSON.parse(data); } catch { return; }
      if (m && typeof m === 'object') handle(c, m);
    });
  });
  const beat = setInterval(() => { for (const ws of wss.clients) { if (!ws.alive) { ws.terminate(); continue; } ws.alive = false; ws.ping(); } }, 15000);
  server.on('close', () => { clearInterval(beat); for (const r of rooms.values()) clearInterval(r.timer); });
  server.rooms = rooms; server.wss = wss; server.scores = scores;
  // About to be shut down: what people did in the round they are in still counts.
  server.settle = () => { for (const r of rooms.values()) if (r.phase === 'play') for (const c of r.clients) r.credit(c); return scores.close(); };
  return server;
}

module.exports = { createServer };
if (require.main === module) {
  const port = +process.env.PORT || 3000;
  const url = process.env.DATABASE_URL, server = createServer({ scores: new Scores({ url }) });
  if (!url) console.log('No DATABASE_URL: the leaderboard starts again whenever this server does.');
  server.listen(port, () => console.log(`Last Tide is up on http://localhost:${port}`));
  process.on('SIGTERM', () => { Promise.race([server.settle(), new Promise(r => setTimeout(r, 8000))]).catch(() => {}).finally(() => process.exit(0)); });
}
