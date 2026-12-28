extends RefCounted
# The rules of Last Tide, line for line the same as sim.js, which the online server runs.
# Practice matches run on this; online it predicts your own fighter so nothing waits for the server.
# tools/parity checks both against each other. Change a rule there first, then here.

const DT := 1.0 / 30.0
const EPS := 1e-3
const RUN := 1
const CAST := 2
const ALIVE := 1
const SPIN := 2
const VAULT := 4
const STORM := 8
const STUN := 16
const RECOVER := 32
const WET := 64
const BUSY := 128
const SWIRLING := 256
const UNIT_R := 0.45
const PUDDLE_R := 3.6
const GEYSER_R := 2.9
const BOMB_R := 1.5
const STORM_R := 4.8
const STORM_TIME := 25.0
const LEASH := 56.0
const WHIRL := 10.0
const SPIN_EVERY := 0.16
const STAGGER := 0.3
const SWIRL := 4.0
const SWIRL_K := 1.7
const SWIRL_MIN := 0.2
const TELE_RANGE := 18.0
const SCREEN := {"x": 18.0, "lean": 0.306, "up": 18.2, "down": 10.3}
const STOMP := 0.32
const SWELL_R := 2.0
const SWELL_EVERY := 0.6
const CELL := 10.0
const RANGE := {"mill": 4.0, "lamp": 9.0, "sea": 4.0, "fossil": 12.0}
const BOT_NAMES := ["Bramble", "Cutter", "Dory", "Fathom", "Gannet", "Hollis", "Isobar", "Jetsam", "Kelp", "Limpet", "Marrow", "Nettle", "Oakum", "Pilchard", "Quill", "Rudder"]
const OWN := ["x", "y", "face", "n", "sk", "lock", "spent", "press", "dest", "act", "whirl", "vault", "atk", "spun", "cd", "stun", "stunSafe", "rec", "swirl", "storm", "wet", "input"]

static var CLASSES := {}
static var CLASS_IDS := []
static var SOLIDS := []
static var TIDE := {}
static var REC := {}
static var PETS := {}
static var HIT_DELAY := {}
static var LEAP := {}
static var ARENA := 105.0
static var SPAWN := 38.0
static var SPIN_DMG := 120.0
static var PROTO := 0
static var WIN_AT := 5
static var grid := {}

# Numbers shared with the server come from data.json, written out of sim.js by tools/export_data.js.
static func load_data() -> void:
	if not CLASSES.is_empty(): return
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://core/data.json"))
	CLASSES = d.CLASSES; CLASS_IDS = d.CLASS_IDS; TIDE = d.TIDE; REC = d.REC; PETS = d.PETS; HIT_DELAY = d.HIT_DELAY; LEAP = d.VAULT
	ARENA = d.ARENA; SPAWN = d.SPAWN; SPIN_DMG = d.SPIN_DMG; PROTO = int(d.PROTO); WIN_AT = int(d.WIN_AT); SOLIDS = d.SOLIDS
	for id in CLASS_IDS:
		for s in CLASSES[id].skills:
			s.move = s.get("move", false)
	for o in SOLIDS:
		o.r = o.get("r", 0.0)
		for a in range(int(floor((o.x - o.b - 2) / CELL)), int(floor((o.x + o.b + 2) / CELL)) + 1):
			for b in range(int(floor((o.y - o.b - 2) / CELL)), int(floor((o.y + o.b + 2) / CELL)) + 1):
				var k := a * 1000 + b
				if not grid.has(k): grid[k] = []
				grid[k].append(o)

static func hyp(x: float, y: float) -> float: return sqrt(x * x + y * y)
static func ang_diff(a: float, b: float) -> float: return atan2(sin(a - b), cos(a - b))
static func r2(v: float) -> float: return floor(v * 100.0 + 0.5) / 100.0
static func solids_at(x: float, y: float) -> Array: return grid.get(int(floor(x / CELL)) * 1000 + int(floor(y / CELL)), [])

# Signed distance to an object's edge, and the way straight out of it: [d, nx, ny]
static func gap(o: Dictionary, x: float, y: float) -> Array:
	var dx: float = x - o.x
	var dy: float = y - o.y
	if o.r > 0:
		var d := hyp(dx, dy)
		if d == 0: d = 1e-6
		return [d - o.r, dx / d, dy / d]
	var c: float = o.cos
	var s: float = o.sin
	var lx := dx * c + dy * s
	var ly := dy * c - dx * s
	var qx: float = abs(lx) - o.hw
	var qy: float = abs(ly) - o.hh
	var sx := -1.0 if lx < 0 else 1.0
	var sy := -1.0 if ly < 0 else 1.0
	var nx := 0.0
	var ny := 0.0
	var dd := 0.0
	if qx > 0 and qy > 0:
		dd = hyp(qx, qy); nx = qx / dd * sx; ny = qy / dd * sy
	elif qx > qy: dd = qx; nx = sx
	else: dd = qy; ny = sy
	return [dd, nx * c - ny * s, nx * s + ny * c]

static func tide_radius(t: float) -> float:
	if t < TIDE.start: return ARENA
	if t < TIDE.end: return ARENA + (TIDE.min - ARENA) * (t - TIDE.start) / (TIDE.end - TIDE.start)
	return max(0.0, TIDE.min * (1.0 - (t - TIDE.end) / (TIDE.gone - TIDE.end)))

# Works on anything with x and y: a unit or a dictionary.
static func collide(p) -> void:
	for _pass in 2:
		for o in solids_at(p.x, p.y):
			var g := gap(o, p.x, p.y)
			if g[0] < UNIT_R:
				p.x += g[1] * (UNIT_R - g[0]); p.y += g[2] * (UNIT_R - g[0])
	var d := hyp(p.x, p.y)
	if d > ARENA: p.x *= ARENA / d; p.y *= ARENA / d

static func run_to(p, dest: Dictionary, speed: float, dt: float) -> bool:
	var dx: float = dest.x - p.x
	var dy: float = dest.y - p.y
	var d := hyp(dx, dy)
	var step := speed * dt
	if d <= max(step, 0.05):
		p.x = dest.x; p.y = dest.y; p.side = 0; collide(p); return true
	dx /= d; dy /= d
	var touching := false
	for o in solids_at(p.x, p.y):
		var g := gap(o, p.x, p.y)
		if g[0] > UNIT_R + 0.06 or dx * g[1] + dy * g[2] >= 0: continue
		if gap(o, dest.x, dest.y)[0] < UNIT_R and d < 1.5 + UNIT_R: return true
		touching = true
		if p.side == 0: p.side = 1 if dx * -g[2] + dy * g[1] >= 0 else -1
		dx = -g[2] * p.side; dy = g[1] * p.side
	if not touching: p.side = 0
	p.x += dx * step; p.y += dy * step; collide(p)
	return false

# What a player sees at once, measured from the middle of their screen.
static func on_screen(dx: float, dy: float) -> bool:
	var up := -(dx + dy) * sqrt(0.5)
	return up < SCREEN.up and -up < SCREEN.down and abs(dx - dy) * sqrt(0.5) < SCREEN.x + SCREEN.lean * up
static func blocked(x0: float, y0: float, x1: float, y1: float) -> bool:
	var L := hyp(x1 - x0, y1 - y0)
	var mx := (x0 + x1) / 2
	var my := (y0 + y1) / 2
	var div := L if L > 0 else 1.0
	for o in SOLIDS:
		if hyp(o.x - mx, o.y - my) > o.b + L / 2: continue
		var k := 0.0
		while k <= L:
			var g: float = gap(o, x0 + (x1 - x0) * k / div, y0 + (y1 - y0) * k / div)[0]
			if g < 0.05: return true
			k += max(0.3, g)
	return false

static func idle() -> Dictionary: return {"ax": 0.0, "ay": 0.0, "b": 0, "n": 0, "sk": 0, "tg": -1}

class Unit:
	var i := 0
	var name := ""
	var cls := ""
	var team := 0
	var bot := false
	var x := 0.0
	var y := 0.0
	var face := 0.0
	var hp := 0.0
	var max := 0.0
	var cd := []
	var alive := true
	var input := {}
	var n := 0
	var sk := 0
	var lock := -1
	var spent := false
	var press = null
	var dest = null
	var act = null
	var whirl = null
	var vault = null
	var atk := 0.0
	var delays := {}
	var spun := 0.0
	var stun := 0.0
	var stunSafe := 0.0
	var rec := 0.0
	var swirl := 0.0
	var storm := 0.0
	var stormHit := 0.0
	var wet := false
	var drown := 0.0
	var kills := 0
	var dealt := 0.0
	var lastBy := -1
	var side := 0
	var ai := {}
	var skills := []
	var speed := 18.0

var rand: Callable
var t := -3.0
var next_id := 1
var over := false
var winner := -1
var shots := []
var lamps := []
var fields := []
var pets := []
var events := []
var units: Array[Unit] = []
var flip := false
var ghost := false

func _init(roster: Array, rnd := Callable(), spawn := -1.0) -> void:
	load_data()
	rand = rnd if rnd.is_valid() else func(): return randf()
	if spawn < 0: spawn = SPAWN
	var seat := [0, 0]
	for i in roster.size():
		var r: Dictionary = roster[i]
		var c: Dictionary = CLASSES[r.cls]
		var team := int(r.team)
		var s: int = seat[team]
		seat[team] += 1
		var side := 1.0 if team else -1.0
		var off := (s - 1.5) * 2
		var u := Unit.new()
		u.i = i; u.name = r.name; u.cls = r.cls; u.team = team; u.bot = r.get("bot", false)
		u.x = side * spawn + off * 0.7; u.y = -side * spawn + off * 0.7
		u.face = PI * 0.75 if team else -PI * 0.25
		u.hp = c.hp; u.max = c.hp; u.skills = c.skills; u.speed = c.speed
		for _k in c.skills: u.cd.append(0.0)
		u.input = idle()
		collide(u)
		units.append(u)

func set_input(u: Unit, i: Dictionary) -> void:
	if i.b == CAST:
		var sk: int = i.sk if i.sk < u.skills.size() else 0
		if i.n != u.n:
			u.n = i.n; u.dest = null
			u.lock = -1 if u.skills[sk].id == "whirl" else target(u, i.tg)
			u.spent = false; u.press = {"sk": sk, "ax": i.ax, "ay": i.ay}
		elif sk != u.sk:
			u.spent = false
			if u.press != null: u.press.sk = sk
		u.sk = sk
	elif i.b == RUN:
		u.dest = {"x": i.ax, "y": i.ay}; u.press = null
	u.input = i

# What a target number means: 0 to 7 is a fighter, 8 and up a sea creature. Null once dead or gone.
func mark(tg: int):
	if tg < 0: return null
	if tg < 8:
		if tg < units.size() and units[tg].alive: return units[tg]
		return null
	for q in pets:
		if q.id == tg - 8 and q.hp > 0: return q
	return null
func target(u: Unit, tg: int) -> int:
	var f = mark(tg)
	return tg if f != null and f.team != u.team and hyp(f.x - u.x, f.y - u.y) < LEASH else -1
func holding(u: Unit) -> bool: return u.input.b == CAST and u.input.n == u.n
func lock_of(u: Unit) -> int: return u.lock if holding(u) and u.skills[u.sk].id != "whirl" else -1

func emit(e: Array) -> void:
	for k in e.size():
		if e[k] is float: e[k] = r2(e[k])
	events.append(e)
func foes(team: int) -> Array: return units.filter(func(u): return u.alive and u.team != team)
func near(x: float, y: float, r: float, team: int) -> Array:
	var out := []
	for u in units:
		if u.alive and u.team != team and hyp(u.x - x, u.y - y) < r + UNIT_R: out.append(u)
	return out

func wound(q: Dictionary, amt: float, by: int) -> void:
	if ghost or q.hp <= 0: return
	q.hp -= amt
	emit(["phit", q.x, q.y, amt, by, 1 if q.k == "levi" else 0])

func hurt(u: Unit, amt: float, by: int, rec := 0.0) -> void:
	if ghost or not u.alive or over: return
	if by >= 0:
		units[by].dealt += min(amt, u.hp); u.lastBy = by
	u.hp -= amt
	if u.swirl > 0 and rec >= 0: rec = max(SWIRL_MIN, rec * SWIRL_K)
	if rec > 0 and u.vault == null and u.whirl == null:
		u.rec = max(u.rec, rec)
		if rec >= STAGGER and u.act != null and u.act.sk != 0: u.act = null; u.atk = 0.0
	emit(["hit", u.x, u.y, amt, u.i, by])
	if u.hp <= 0:
		u.hp = 0; u.alive = false; u.whirl = null; u.act = null; u.press = null; u.dest = null; u.storm = 0
		if u.lastBy >= 0: units[u.lastBy].kills += 1
		emit(["kill", u.lastBy, u.i, u.x, u.y])

func stun(u: Unit, secs: float, always := false) -> void:
	if ghost or (u.stunSafe > 0 and not always) or u.vault != null or u.whirl != null or not u.alive: return
	u.stun = secs; u.stunSafe = secs + 0.8
	u.act = null; u.whirl = null; u.press = null
	emit(["stun", u.i])

# A light push away from somebody, with a moment of hit recovery and no damage.
func shove(u: Unit, from: Unit, far: float, rec: float) -> void:
	if ghost or not u.alive or u.vault != null or u.whirl != null: return
	var dx := u.x - from.x
	var dy := u.y - from.y
	var a := atan2(dy, dx) if hyp(dx, dy) > 0.01 else from.face
	u.x += cos(a) * far; u.y += sin(a) * far; collide(u)
	u.rec = max(u.rec, max(SWIRL_MIN, rec * SWIRL_K) if u.swirl > 0 else rec)
# May this shot hit that target now? If so the hit is noted: once per shot, or by the skill's next hit delay if it has one.
func lands(s: Dictionary, v, key: int) -> bool:
	var wait: float = HIT_DELAY.get(s.k, 0.0)
	if wait == 0.0:
		if s.hit.has(key): return false
		s.hit[key] = 1; return true
	if v.delays.get(s.k, -INF) > t + EPS: return false
	v.delays[s.k] = t + wait; return true

func shot(u: Unit, k: String, ang: float, sp: float, r: float, dmg: float, life: float, extra := {}) -> void:
	var s := {"id": next_id, "k": k, "x": u.x + cos(ang) * 0.6, "y": u.y + sin(ang) * 0.6, "a": ang, "sp": sp, "r": r, "dmg": dmg, "life": life, "by": u.i, "team": u.team, "hit": {}, "pierce": false, "homing": false, "tg": -1, "rr": 0.0}
	next_id += 1
	s.merge(extra, true)
	shots.append(s)

func speed_of(u: Unit) -> float:
	return u.speed * (0.8 if u.wet else 1.0) * (0.5 if u.stun > 0 else 0.35 if u.rec > 0 else 1.0)

func aim_of(u: Unit, a: Dictionary) -> Dictionary:
	var f = mark(a.tg)
	if f != null and hyp(f.x - u.x, f.y - u.y) < LEASH: return {"x": f.x, "y": f.y}
	a.tg = -1
	return {"x": a.ax, "y": a.ay}
func turn(u: Unit, a: Dictionary) -> void:
	if hyp(a.x - u.x, a.y - u.y) > 0.6: u.face = atan2(a.y - u.y, a.x - u.x)

func start(u: Unit, p: Dictionary) -> void:
	var s: Dictionary = u.skills[p.sk]
	var a := {"sk": p.sk, "tg": u.lock, "ax": p.ax, "ay": p.ay, "t": 0.0, "n": u.n}
	if s.id == "tele": u.atk = floorf(s.cast / DT + 1e-6) * DT
	elif not s.move: u.atk = min(0.0, u.atk) + s.cast
	if s.id == "whirl": a.tg = -1; u.stun = 0.0; u.rec = 0.0
	turn(u, aim_of(u, a))
	u.act = a; u.press = null
	emit(["cast", u.i, p.sk])
	if s.cd > 0: u.cd[p.sk] = s.cd

static func reach(u: Unit, ang: float, dist: float, m: float) -> Dictionary:
	var d: float = min(dist, m)
	return {"x": u.x + cos(ang) * d, "y": u.y + sin(ang) * d}

func fire(u: Unit, a: Dictionary) -> void:
	var s: Dictionary = u.skills[a.sk]
	if a.tg < 0 and holding(u): a.ax = u.input.ax; a.ay = u.input.ay
	var aim := aim_of(u, a)
	var dist := hyp(aim.x - u.x, aim.y - u.y)
	turn(u, aim)
	var ang := atan2(aim.y - u.y, aim.x - u.x) if dist > 0.6 else u.face
	match s.id:
		"tele":
			var locked: bool = a.tg >= 0
			var onto := locked and (dist <= TELE_RANGE or on_screen(aim.x - u.x, aim.y - u.y))
			var p := {"x": aim.x - STOMP, "y": aim.y - STOMP} if onto else reach(u, ang, dist, TELE_RANGE)
			var x0 := u.x
			var y0 := u.y
			collide(p)
			if onto and blocked(p.x, p.y, aim.x, aim.y): p.x = aim.x; p.y = aim.y
			u.x = p.x; u.y = p.y
			if onto: u.face = PI / 4
			if a.n == u.n: u.lock = -1; u.spent = locked
			emit(["tele", x0, y0, u.x, u.y, u.i])
			for q in pets:
				if q.by == u.i: crash(q, u)
		"whirl":
			var m: float = min(max(1.2, dist), 20.0)
			u.whirl = {"x": u.x + cos(ang) * m, "y": u.y + sin(ang) * m, "t": m / WHIRL + 0.1, "age": 0.0, "n": u.n if holding(u) else -1}
		"slice":
			for f in near(u.x, u.y, 2.9, u.team):
				if hyp(f.x - u.x, f.y - u.y) > 0.9 and abs(ang_diff(atan2(f.y - u.y, f.x - u.x), ang)) > 0.95: continue
				if shielded(u, f, "levi"): emit(["block", f.x, f.y])
				else: hurt(f, 225, u.i, REC.slice)
			cut_things(u, 2.9, 225)
		"vault":
			var p := reach(u, ang, dist, LEAP.range)
			collide(p)
			var k: float = min(1.0, hyp(p.x - u.x, p.y - u.y) / LEAP.range)
			u.vault = {"t": 0.0, "d": LEAP.quick + LEAP.slow * k, "h": LEAP.low + LEAP.high * k, "x0": u.x, "y0": u.y, "x1": p.x, "y1": p.y}
		"lamp":
			var p := reach(u, ang, dist, 14)
			var mine := lamps.filter(func(l): return l.by == u.i and l.hp > 0)
			collide(p)
			if mine.size() >= 5: mine[0].hp = 0
			lamps.append({"id": next_id, "x": p.x, "y": p.y, "hp": 260.0, "cd": 0.4, "by": u.i, "team": u.team}); next_id += 1
		"puddle": field(u, "puddle", reach(u, ang, dist, 16), 0.12)
		"geyser": field(u, "geyser", reach(u, ang, dist, 16), 0.45)
		"bomb": field(u, "bomb", reach(u, ang, dist, 16), 0.4 + 0.07 * min(dist, 16.0))
		"spout": shot(u, "spout", ang, 3.6, 1.05, 300, 1.9, {"pierce": true, "base": ang, "turn": 0.0, "veer": 0.0, "tick": DT})
		"storm": u.storm = STORM_TIME
		"levi": summon(u)
		"tusk": shot(u, "tusk", ang, 32, 0.4, 350, 0.9, {"pierce": true})
		"wave":
			shot(u, "wave", ang, 9.6, 0, 45, 5.75, {"x": u.x, "y": u.y, "rr": 0.8, "half": 0.55})
		"ammo": shot(u, "ammo", ang, 7.5, 0.5, 125, 13.5, {"homing": true, "tg": a.tg})

# Something that goes off at a spot after d seconds: a charged puddle, a geyser, a bomb in the air.
func field(u: Unit, k: String, p: Dictionary, d: float) -> void:
	collide(p)
	fields.append({"id": next_id, "k": k, "x": p.x, "y": p.y, "t": 0.0, "d": d, "x0": u.x, "y0": u.y, "by": u.i, "team": u.team, "done": false}); next_id += 1

func summon(u: Unit) -> void:
	pets = pets.filter(func(q): return q.by != u.i)
	var hp: float = PETS.levi.hp
	pets.append({"id": next_id, "k": "levi", "x": u.x, "y": u.y, "hp": hp, "max": hp, "by": u.i, "team": u.team, "bite": 0.5, "stomp": 0.0, "stay": 1.5, "side": 0, "delays": {}}); next_id += 1
	emit(["pet", u.x, u.y, 1])

func crash(q: Dictionary, u: Unit) -> void:
	q.x = u.x; q.y = u.y; q.stay = 3.0
	if q.stomp > 0: return
	var P: Dictionary = PETS[q.k]
	var hit := near(q.x, q.y, P.r + 0.6, q.team)
	emit(["pet", q.x, q.y, 1 if q.k == "levi" else 0])
	if hit.size():
		q.stomp = 0.9
		for f in hit: hurt(f, P.stomp, q.by)

func shielded(u: Unit, f: Unit, k: String) -> bool:
	var dx := f.x - u.x
	var dy := f.y - u.y
	var L := dx * dx + dy * dy
	if L < 0.2: return false
	for q in pets:
		if q.k != k or q.team != f.team or q.hp <= 0: continue
		var w: float = clamp(((q.x - u.x) * dx + (q.y - u.y) * dy) / L, 0.0, 1.0)
		if w > 0.05 and hyp(u.x + dx * w - q.x, u.y + dy * w - q.y) < PETS[k].r: return true
	return false

func cut_things(u: Unit, r: float, dmg: float, x := INF, y := 0.0) -> void:
	if x == INF: x = u.x; y = u.y
	for q in pets:
		if q.team != u.team and hyp(q.x - x, q.y - y) < r + PETS[q.k].r: wound(q, dmg, u.i)
	for l in lamps:
		if l.team != u.team and hyp(l.x - x, l.y - y) < r + 0.3: l.hp -= dmg

func step() -> void:
	t += DT
	if t < 0: return
	flip = not flip
	var order := units.duplicate()
	if not flip: order.reverse()
	for u in order:
		if u.alive and u.bot: think(u)
	for u in order:
		if u.alive: step_unit(u)
	step_shots()
	step_things()
	if not over:
		var left := [0, 0]
		for u in units:
			if u.alive: left[u.team] += 1
		if left[0] == 0 or left[1] == 0:
			over = true; winner = 0 if left[0] else 1 if left[1] else -1

func step_unit(u: Unit) -> void:
	for n in u.cd.size(): u.cd[n] = max(0.0, u.cd[n] - DT)
	u.atk = max(-DT, u.atk - DT); u.rec = max(0.0, u.rec - DT); u.spun = max(-DT, u.spun - DT); u.swirl = max(0.0, u.swirl - DT)
	u.stun = max(0.0, u.stun - DT); u.stunSafe = max(0.0, u.stunSafe - DT)
	u.wet = u.vault == null and hyp(u.x, u.y) > tide_radius(t)
	if u.wet:
		u.drown += DT
		if u.drown >= 0.5:
			u.drown = 0; hurt(u, 26 + 2 * max(0.0, t - TIDE.end), -1)
			if not u.alive: return
	else: u.drown = 0
	if u.storm > 0:
		u.storm = max(0.0, u.storm - DT); u.stormHit -= DT
		if u.stormHit <= 0:
			u.stormHit = 0.5
			for f in near(u.x, u.y, STORM_R, u.team):
				if not blocked(u.x, u.y, f.x, f.y): hurt(f, 36, u.i, REC.storm)
			cut_things(u, STORM_R, 14)
	if u.vault != null:
		var v: Dictionary = u.vault
		v.t += DT
		var k: float = min(1.0, v.t / v.d)
		u.x = v.x0 + (v.x1 - v.x0) * k; u.y = v.y0 + (v.y1 - v.y0) * k
		if k < 1: return
		u.vault = null; collide(u); emit(["boom", "land", u.x, u.y, 2.4, u.i])
		for f in near(u.x, u.y, 2.4, u.team): hurt(f, 130, u.i)
		for f in foes(u.team):
			if on_screen(f.x - u.x, f.y - u.y): shove(f, u, LEAP.push, REC.vault)
		cut_things(u, 2.4, 160)
	var held := holding(u)
	if u.lock >= 0 and target(u, u.lock) < 0: u.lock = -1
	var want = {"sk": u.sk, "ax": u.input.ax, "ay": u.input.ay} if held else u.press
	if held and u.spent and u.skills[u.sk].id == "tele": want = null
	if want != null and u.stun > 0 and u.skills[want.sk].id != "whirl": want = null
	if u.whirl != null:
		var w: Dictionary = u.whirl
		w.t -= DT; w.age += DT
		var steer: bool = held and w.n == u.n and u.skills[u.sk].id == "whirl"
		var quit: bool = u.skills[want.sk].id != "whirl" if want != null else (u.input.b == RUN or (w.n >= 0 and w.age > 0.25))
		if w.age > 0.1 and quit: u.whirl = null
		else:
			if steer: w.x = u.input.ax; w.y = u.input.ay; w.t = 0.1
			var d := hyp(w.x - u.x, w.y - u.y)
			var x0 := u.x
			var y0 := u.y
			var sp: float = min(WHIRL, d * 8) if steer else WHIRL
			var there := d < 0.05 or run_to(u, w, sp, DT)
			if d > 0.3: u.face = atan2(w.y - y0, w.x - x0)
			if u.spun <= 1e-6:
				u.spun = min(0.0, u.spun) + SPIN_EVERY
				for f in near(u.x, u.y, 1.9, u.team): hurt(f, SPIN_DMG, u.i, REC.whirl)
				cut_things(u, 1.9, SPIN_DMG)
			if not steer and (there or w.t <= 0): u.whirl = null
			if u.whirl != null: return
	if u.act == null and want != null:
		var s: Dictionary = u.skills[want.sk]
		if u.cd[want.sk] > 0: u.press = null
		elif (s.move or u.atk <= EPS) and (s.id == "tele" or s.id == "whirl" or u.rec <= 0): start(u, want)
	if u.act != null:
		var a: Dictionary = u.act
		a.t += DT
		if a.t >= u.skills[a.sk].at - EPS: u.act = null; fire(u, a)
		return
	if u.dest != null and not (held and u.stun <= 0):
		if hyp(u.dest.x - u.x, u.dest.y - u.y) > 0.1: u.face = atan2(u.dest.y - u.y, u.dest.x - u.x)
		if run_to(u, u.dest, speed_of(u), DT): u.dest = null

func step_shots() -> void:
	for s in shots.duplicate():
		s.life -= DT
		if s.k == "wave":
			s.rr += s.sp * DT
			for u in foes(s.team):
				var d := hyp(u.x - s.x, u.y - s.y)
				if abs(d - s.rr) > 0.9 or abs(ang_diff(atan2(u.y - s.y, u.x - s.x), s.a)) > s.half or blocked(s.x, s.y, u.x, u.y) or not lands(s, u, u.i): continue
				hurt(u, s.dmg, s.by, REC.wave)
			for q in pets:
				if q.team != s.team and abs(hyp(q.x - s.x, q.y - s.y) - s.rr) < 0.9 and abs(ang_diff(atan2(q.y - s.y, q.x - s.x), s.a)) < s.half and lands(s, q, q.id + 1000):
					wound(q, s.dmg, s.by)
			continue
		if s.homing:
			var best = mark(s.tg)
			if best == null:
				s.tg = -1
				var bd := 18.0
				for f in foes(s.team):
					var d := hyp(f.x - s.x, f.y - s.y)
					if d < bd: bd = d; best = f
			if best != null: s.a += clamp(ang_diff(atan2(best.y - s.y, best.x - s.x), s.a), -3 * DT, 3 * DT)
		if s.k == "spout":
			s.tick -= DT
			if s.tick <= EPS: s.tick += SWELL_EVERY; swell(s)
			s.veer -= DT
			if s.veer <= 0: s.veer = 0.12 + rand.call() * 0.25; s.turn = (rand.call() - 0.5) * 16
			s.a += (s.turn + ang_diff(s.base, s.a) * 2) * DT
		var n := 2 if s.sp > 20 else 1
		for _k in n:
			if s.life <= 0: break
			s.x += cos(s.a) * s.sp * DT / n; s.y += sin(s.a) * s.sp * DT / n
			strike(s)
		if s.life <= 0: emit(["puff", s.x, s.y])
	shots = shots.filter(func(s): return s.life > 0)

# Everyone around a waterspout, every time.
func swell(s: Dictionary) -> void:
	emit(["swell", s.x, s.y, s.team])
	for f in near(s.x, s.y, SWELL_R, s.team):
		if not blocked(s.x, s.y, f.x, f.y): hurt(f, s.dmg, s.by, REC.spout)
	cut_things(units[s.by], SWELL_R, s.dmg, s.x, s.y)

func strike(s: Dictionary) -> void:
	for q in pets:
		if q.team == s.team or q.hp <= 0 or hyp(q.x - s.x, q.y - s.y) >= s.r + PETS[q.k].r: continue
		if not lands(s, q, q.id + 1000): continue
		wound(q, s.dmg, s.by)
		if s.k == "ammo": s.life = 0.0; emit(["block", s.x, s.y]); return
	for u in foes(s.team):
		if hyp(u.x - s.x, u.y - s.y) > s.r + UNIT_R or not lands(s, u, u.i): continue
		hurt(u, s.dmg, s.by, REC[s.k])
		if not s.pierce: s.life = 0.0; break
	if s.life <= 0: return
	for l in lamps:
		if l.team == s.team or l.hp <= 0 or s.hit.has(l.id + 1000) or hyp(l.x - s.x, l.y - s.y) > s.r + 0.36: continue
		s.hit[l.id + 1000] = 0; l.hp -= s.dmg
		if not s.pierce: s.life = 0.0; break
	for o in solids_at(s.x, s.y):
		var g := gap(o, s.x, s.y)
		if s.k == "ammo":
			if g[0] < s.r: s.x += g[1] * (s.r - g[0]); s.y += g[2] * (s.r - g[0])
		elif g[0] < s.r * 0.4: s.life = 0.0

func step_things() -> void:
	for l in lamps:
		var own := units[l.by]
		l.cd -= DT
		if not own.alive or hyp(own.x - l.x, own.y - l.y) > LEASH: l.hp = 0
		if l.hp <= 0 or l.cd > 0: continue
		var best = null
		var bd := 10.0
		for f in foes(l.team):
			var d := hyp(f.x - l.x, f.y - l.y)
			if d < bd and not blocked(l.x, l.y, f.x, f.y): bd = d; best = f
		if best == null:
			for q in pets:
				var d := hyp(q.x - l.x, q.y - l.y)
				if q.team != l.team and q.hp > 0 and d < bd: bd = d; best = q
		if best != null:
			l.cd = 0.75; emit(["zap", l.x, l.y, best.x, best.y, l.team])
			if best is Dictionary: wound(best, 50, l.by)
			else: hurt(best, 50, l.by, REC.zap)
		else: l.cd = 0.1
	for l in lamps:
		if l.hp <= 0: emit(["puff", l.x, l.y])
	lamps = lamps.filter(func(l): return l.hp > 0)
	for p in fields:
		p.t += DT
		if p.done or p.t < p.d: continue
		p.done = true
		var u := units[p.by]
		var R: float = {"puddle": PUDDLE_R, "geyser": GEYSER_R, "bomb": BOMB_R}[p.k]
		emit(["burst", p.k, p.x, p.y, p.team])
		for f in near(p.x, p.y, R, p.team):
			if f.vault != null: continue
			match p.k:
				"puddle": hurt(f, 25, p.by); f.swirl = SWIRL; stun(f, 0.7)
				"geyser":
					var caught: bool = f.swirl > 0
					hurt(f, 45, p.by, REC.geyser)
					if caught: stun(f, 1, true)
				"bomb": hurt(f, 175, p.by, REC.bomb)
		cut_things(u, R, {"puddle": 25, "geyser": 45, "bomb": 175}[p.k], p.x, p.y)
	fields = fields.filter(func(p): return p.t < p.d + (0.1 if p.k == "bomb" else 0.9))
	for q in pets:
		var own := units[q.by]
		var P: Dictionary = PETS[q.k]
		if not own.alive: q.hp = 0
		if q.hp <= 0: continue
		q.bite -= DT; q.stomp -= DT
		q.stay -= DT
		var prey = null
		var bd := 15.0
		if q.stay <= 0:
			for f in foes(q.team):
				var d := hyp(f.x - own.x, f.y - own.y)
				if d < bd: bd = d; prey = f
		if prey != null:
			var dx: float = own.x - prey.x
			var dy: float = own.y - prey.y
			var d := hyp(dx, dy)
			if d == 0: d = 1.0
			var k: float = min(1.6, d) / d
			run_to(q, {"x": prey.x + dx * k, "y": prey.y + dy * k}, 8, DT)
		else:
			var a := t * 1.5
			var x: float = own.x + cos(a) * P.orbit
			var y: float = own.y + sin(a) * P.orbit
			var d := hyp(x - q.x, y - q.y)
			var m: float = min(d, 14 * DT)
			if d > 22: q.x = own.x; q.y = own.y
			elif d > 1e-4: q.x += (x - q.x) / d * m; q.y += (y - q.y) / d * m
		if q.bite <= 0:
			var f := near(q.x, q.y, P.reach, q.team)
			if f.size(): q.bite = P.every; emit(["bite", q.id, f[0].x, f[0].y]); hurt(f[0], P.bite, q.by)
			else: q.bite = 0.1
	for q in pets:
		if q.hp <= 0: emit(["petdead", q.x, q.y, 1 if q.k == "levi" else 0])
	pets = pets.filter(func(q): return q.hp > 0)

# Somebody left and nobody takes their place.
func forfeit(u: Unit) -> void:
	if u.alive and not over: u.lastBy = -1; hurt(u, 1e9, -1, -1.0)
func roster() -> Array: return units.map(func(u): return {"name": u.name, "cls": u.cls, "team": u.team, "bot": u.bot, "max": u.max})
func stats() -> Array: return units.map(func(u): return {"kills": u.kills, "dealt": roundi(u.dealt), "alive": u.alive})

func row(u: Unit) -> Array:
	var fl := (ALIVE if u.alive else 0) | (SPIN if u.whirl != null else 0) | (VAULT if u.vault != null else 0) | (STORM if u.storm > 0 else 0) | (STUN if u.stun > 0 else 0) | (RECOVER if u.rec > 0 else 0) | (WET if u.wet else 0) | (SWIRLING if u.swirl > 0 else 0) | (BUSY if u.act != null or u.press != null else 0)
	return [r2(u.x), r2(u.y), ceil(u.hp), r2(u.face), fl, ceil(u.storm), u.cd.map(func(c): return floor(c * 10 + 0.5) / 10), r2(u.vault.t / u.vault.d) if u.vault != null else 0.0, lock_of(u), r2(u.vault.h) if u.vault != null else 0.0]

func own(u: Unit) -> Dictionary:
	var o := {}
	for k in OWN: o[k] = u.get(k)
	return o

# The player's side of prediction: a match in which only one fighter moves and nobody can be hurt.
func adopt(s: Dictionary, me: int) -> void:
	t = s.k
	for i in s.u.size():
		units[i].x = s.u[i][0]; units[i].y = s.u[i][1]; units[i].alive = (int(s.u[i][4]) & ALIVE) != 0
	pets = s.m.map(func(q): return {"id": int(q[0]), "k": "levi", "x": q[2], "y": q[3], "team": int(q[4]), "hp": q[5], "by": int(q[6]), "stomp": 1.0, "delays": {}})
	var u := units[me]
	for k in s.me:
		if not k in OWN: continue
		var v = s.me[k]
		if v is Dictionary:
			v = v.duplicate()
			for q in ["b", "n", "sk", "tg"]:
				if v.has(q): v[q] = int(v[q])
		elif v is Array: v = v.duplicate()
		u.set(k, v)

func foresee(me: int, input: Dictionary) -> Array:
	var u := units[me]
	t += DT
	set_input(u, input)
	if t >= 0: step_unit(u)
	var ev := events
	events = []; shots = []; lamps = []; fields = []
	return ev

func snapshot() -> Dictionary:
	var ev := events
	events = []
	return {
		"k": floor(t * 1000 + 0.5) / 1000,
		"u": units.map(row),
		"p": shots.map(func(s): return [s.id, s.k, r2(s.x), r2(s.y), r2(s.a), s.team, r2(s.rr)]),
		"l": lamps.map(func(l): return [l.id, r2(l.x), r2(l.y), l.team, l.by]),
		"f": fields.map(func(p): return [p.id, p.k, r2(p.x), r2(p.y), p.team, r2(p.t), r2(p.d), r2(p.x0), r2(p.y0)]),
		"m": pets.map(func(q): return [q.id, 1 if q.k == "levi" else 0, r2(q.x), r2(q.y), q.team, r2(q.hp / q.max), q.by]),
		"ev": ev,
	}

# ---- Bots play by the same rules: pressing, holding a lock, letting go, teleporting ----
func _go(u: Unit, id: String, secs: float, x: float, y: float, tg := -1, press := -1.0) -> void:
	var ai := u.ai
	ai.t = secs; ai.press = secs if press < 0 else press
	var sk := 0
	for k in u.skills.size():
		if u.skills[k].id == id: sk = k
	ai.i = {"ax": x, "ay": y, "b": CAST, "n": u.n + 1, "sk": sk, "tg": tg}
	set_input(u, ai.i.duplicate())
func _lock(u: Unit, f: Unit, id: String, secs: float) -> void:
	var a: float = f.x + (rand.call() - 0.5)
	var b: float = f.y + (rand.call() - 0.5)
	_go(u, id, secs, a, b, f.i)
func _tele(u: Unit, R: float, a: float, dist: float, rest := -1.0) -> void:
	if rest < 0: rest = 0.3 + rand.call() * 0.12
	var x := u.x + cos(a) * dist
	var y := u.y + sin(a) * dist
	var o := hyp(x, y)
	var lim: float = max(1.0, R - 3)
	if o > lim: x *= lim / o; y *= lim / o
	_go(u, "tele", rest, x, y, -1, 0.05)
func _ready_skill(u: Unit, id: String) -> bool:
	for k in u.skills.size():
		if u.skills[k].id == id: return u.cd[k] <= 0
	return false

func think(u: Unit) -> void:
	var ai := u.ai
	var fs := foes(u.team)
	ai.t = ai.get("t", 0.0) - DT
	if fs.is_empty(): set_input(u, idle()); return
	var f = units[ai.tg] if ai.has("tg") else null
	if ai.t > 0 and (f == null or f.alive):
		ai.press = ai.get("press", 0.0) - DT
		if f != null and ai.i.b == CAST and u.skills[ai.i.sk].id == "whirl":
			ai.fix = ai.get("fix", 0.0) - DT
			if ai.fix <= 0:
				ai.fix = 0.13
				var a := atan2(u.y - f.y, u.x - f.x) + 0.75
				var q: float = 1.4 + rand.call() * 0.3
				ai.i.ax = f.x + cos(a) * q; ai.i.ay = f.y + sin(a) * q
		set_input(u, idle() if ai.i.b == CAST and ai.press <= 0 else ai.i.duplicate())
		return
	var g: Unit = fs[0]
	var bs := 1e9
	for o in fs:
		var s: float = hyp(o.x - u.x, o.y - u.y) + o.hp / o.max * 5 + rand.call() * 4
		if s < bs: bs = s; g = o
	ai.tg = g.i
	var d := hyp(g.x - u.x, g.y - u.y)
	var dir := atan2(g.y - u.y, g.x - u.x)
	var low := u.hp / u.max < 0.35
	var R := tide_radius(t + 3)
	var rnd: float = rand.call()
	if hyp(u.x, u.y) > R - 1: _tele(u, R, atan2(-u.y, -u.x), 12); return
	if d > 26:
		if rnd < 0.3:
			ai.t = 0.5; ai.i = {"ax": g.x, "ay": g.y, "b": RUN, "n": u.n, "sk": 0, "tg": -1}
			set_input(u, ai.i.duplicate()); return
		var a: float = dir + (rand.call() - 0.5) * 0.7
		var b: float = 9 + rand.call() * 4
		_tele(u, R, a, b, 0.6 + rand.call() * 0.5); return
	var want: float = RANGE[u.cls]
	if not ai.get("moved", false) and (rnd < 0.45 or low and rnd < 0.65):
		ai.moved = true
		if u.cls == "mill":
			if d > 5: _lock(u, g, "tele", 0.2)
			else: _tele(u, R, rand.call() * 6.28, 7)
			return
		if d > want + 4: _tele(u, R, dir + (rand.call() - 0.5) * 0.8, d - want); return
		var side := 1 if rand.call() < 0.5 else -1
		_tele(u, R, dir + side * (2.2 if d < want else 1.4), 6 + rand.call() * 5); return
	ai.moved = false
	if blocked(u.x, u.y, g.x, g.y) and d < 20: _tele(u, R, dir + (1 if rand.call() < 0.5 else -1) * 0.8, 8); return
	var hold: float = 0.5 + rand.call() * 0.9
	match u.cls:
		"mill":
			if d > 8:
				if _ready_skill(u, "vault") and d < 13 and rnd < 0.5: _lock(u, g, "vault", 0.3)
				else: _lock(u, g, "tele", 0.2)
			elif rnd > 0.8 and _ready_skill(u, "vault"): _lock(u, g, "vault", 0.3)
			else: _lock(u, g, "slice" if d < 2.4 and rnd > 0.68 else "whirl", hold)
		"lamp":
			var n := 0
			for l in lamps:
				if l.by == u.i and hyp(l.x - g.x, l.y - g.y) < 9: n += 1
			if n >= 2 and g.stunSafe <= 0 and rnd > 0.3: _lock(u, g, "puddle", 0.3)
			elif g.stun > 0 or g.swirl > 1:
				if d > 4: _lock(u, g, "tele", 0.2)
				else: _lock(u, g, "bomb", 0.5)
			elif n < 4: _lock(u, g, "lamp", hold)
			elif d > 5 and rnd < 0.4: _lock(u, g, "tele", 0.2)
			else: _lock(u, g, "bomb" if rnd < 0.75 else "puddle", 0.5)
		"sea":
			if u.storm < 4: _go(u, "storm", 0.3, g.x, g.y); return
			if _ready_skill(u, "levi") and not pets.any(func(q): return q.by == u.i): _go(u, "levi", 0.35, g.x, g.y); return
			if _ready_skill(u, "geyser") and (g.swirl > 0.5 or rnd > 0.7): _lock(u, g, "geyser", 0.3); return
			if d > 5: _lock(u, g, "tele", 0.2)
			else: _lock(u, g, "spout", hold)
		_:
			if d > 18: _lock(u, g, "wave", 0.6)
			else: _lock(u, g, "ammo" if rnd > 0.84 else "wave" if rnd > 0.72 else "tusk", hold)

static func fill_roster(people: Array, rnd := Callable()) -> Array:
	load_data()
	if not rnd.is_valid(): rnd = func(): return randf()
	var out := []
	for p in people:
		var q: Dictionary = p.duplicate(); q.bot = p.get("bot", false); out.append(q)
	var names := BOT_NAMES.map(func(n): return [rnd.call(), n])
	names.sort_custom(func(a, b): return a[0] < b[0])
	for team in 2:
		while true:
			var have := out.filter(func(p): return p.team == team).map(func(p): return p.cls)
			if have.size() >= 4: break
			var miss := CLASS_IDS.filter(func(c): return not have.has(c))
			var pool := miss if miss.size() else CLASS_IDS
			out.append({"name": names.pop_back()[1], "cls": pool[int(rnd.call() * pool.size())], "team": team, "bot": true})
	return out
