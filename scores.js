// Lifetime kills and damage, for the leaderboard. Everything is kept in memory and written through to a Postgres
// database (DATABASE_URL). Without one the board still works, but starts again whenever the server does.
const crypto = require('crypto');

// A player's id is their only key, so it is never stored or shown: only its hash is.
const keyOf = id => crypto.createHash('sha256').update('last-tide:' + id).digest('hex');
const SAVE = `INSERT INTO players (id, name, cls, kills, damage, rounds) VALUES ($1, $2, $3, $4, $5, $6)
  ON CONFLICT (id) DO UPDATE SET name = $2, cls = $3, kills = players.kills + $4, damage = players.damage + $5, rounds = players.rounds + $6, seen = now()
  RETURNING kills, damage, rounds`;

class Scores {
  constructor({ url, retry = 10000, log = console.error } = {}) {
    this.all = new Map(); this.owed = new Map(); this.order = null; this.retry = retry; this.log = log; this.loaded = !url; this.busy = null; this.timer = null;
    if (url) { const { Pool } = require('pg'); this.db = new Pool({ connectionString: url, max: 2, connectionTimeoutMillis: 8000 }); this.db.on('error', e => log('Scores: ' + e.message)); this.flush(); }
  }
  // What somebody did since they were last credited.
  add(id, name, cls, kills, damage, rounds = 1) {
    if (!id || (!kills && !damage && !rounds)) return;
    const k = keyOf(id);
    this._sum(this.all, k, name, cls, kills, damage, rounds); this.order = null;
    if (this.db) { this._sum(this.owed, k, name, cls, kills, damage, rounds); this.flush(); }
  }
  _sum(map, k, name, cls, kills, damage, rounds) {
    const o = map.get(k) || { kills: 0, damage: 0, rounds: 0 };
    map.set(k, { name, cls, kills: o.kills + kills, damage: o.damage + damage, rounds: o.rounds + rounds });
  }
  // One write at a time. What fails is owed still, and tried again: a database that is away never holds up a match.
  flush() {
    if (!this.db) return Promise.resolve();
    return this.busy ??= this._flush().catch(e => {
      this.log('Scores not saved yet: ' + e.message);
      this.timer ??= setTimeout(() => { this.timer = null; this.flush(); }, this.retry); this.timer.unref();
    }).finally(() => { this.busy = null; });
  }
  async _flush() {
    if (!this.loaded) {
      await this.db.query(`CREATE TABLE IF NOT EXISTS players (id text PRIMARY KEY, name text NOT NULL, cls text NOT NULL,
        kills bigint NOT NULL DEFAULT 0, damage bigint NOT NULL DEFAULT 0, rounds bigint NOT NULL DEFAULT 0, seen timestamptz NOT NULL DEFAULT now())`);
      const { rows } = await this.db.query('SELECT id, name, cls, kills, damage, rounds FROM players');
      const since = this.all; this.all = new Map(rows.map(r => [r.id, { name: r.name, cls: r.cls, kills: +r.kills, damage: +r.damage, rounds: +r.rounds }]));
      for (const [k, o] of since) this._sum(this.all, k, o.name, o.cls, o.kills, o.damage, o.rounds); // played while it was loading
      this.loaded = true; this.order = null;
    }
    while (this.owed.size) {
      const [k, o] = this.owed.entries().next().value; this.owed.delete(k);
      try {
        const { rows: [r] } = await this.db.query(SAVE, [k, o.name, o.cls, o.kills, o.damage, o.rounds]), n = this.owed.get(k);
        // The database has the last word: another server may have written while this one was starting.
        this.all.set(k, { name: n?.name ?? o.name, cls: n?.cls ?? o.cls, kills: +r.kills + (n?.kills || 0), damage: +r.damage + (n?.damage || 0), rounds: +r.rounds + (n?.rounds || 0) }); this.order = null;
      }
      catch (e) { const n = this.owed.get(k); this._sum(this.owed, k, n?.name ?? o.name, n?.cls ?? o.cls, o.kills, o.damage, o.rounds); throw e; }
    }
  }
  // The best by kills, then by damage, and where the one who asks stands.
  board(me, n = 50) {
    this.order ??= [...this.all.entries()].sort(([, a], [, b]) => b.kills - a.kills || b.damage - a.damage || b.rounds - a.rounds);
    const row = ([k, o], i) => ({ rank: i + 1, name: o.name, cls: o.cls, kills: o.kills, damage: o.damage, rounds: o.rounds, you: k === me });
    const at = me ? this.order.findIndex(([k]) => k === me) : -1;
    return { ready: this.loaded, players: this.order.length, top: this.order.slice(0, n).map(row), me: at < 0 ? null : row(this.order[at], at) };
  }
  async close() { while (this.busy) await this.busy; await this.flush(); clearTimeout(this.timer); await this.db?.end(); }
}
module.exports = { Scores, keyOf };
