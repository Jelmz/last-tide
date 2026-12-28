extends Control
# Everything drawn over a match: crews, clock, skills, island map, names, damage numbers.
const Sim = preload("res://core/sim.gd")
const Kit = preload("res://ui/kit.gd")
const Prefs = preload("res://ui/prefs.gd")
const YOU := Color("fff3df")
var icons := {}
var main
var nums := [] # floating numbers
var feed := []
var s := {}
var own := false
var title_f: Font
var body_f: Font
var bold_f: Font
var skill_boxes := []
var clock_t := ""
var banner := ""
var banner_a := 0.0
var veil := 0.0 # a new round comes up out of the dark
var soft := {} # health as drawn: [the bar, the pale part that follows it down]
var cds := []
var tally := {} # practice room: what this run of hits adds up to
var pulse := {} # skill -> [when, colour]

func _ready() -> void:
	Kit.fill(self); mouse_filter = MOUSE_FILTER_IGNORE; theme = Kit.theme()
	title_f = Kit.font("grenze-gotisch-latin-500"); body_f = Kit.font("alegreya-sans-latin-500"); bold_f = Kit.font("alegreya-sans-latin-700")
func reset() -> void: nums = []; feed = []; s = {}; banner = ""; banner_a = 0.0; veil = 1.0; soft = {}; cds = []; pulse = {}; tally = {}
func _soft(key, k: float, dt: float) -> void:
	if not soft.has(key): soft[key] = [k, k]; return
	var q: Array = soft[key]; q[0] = lerpf(q[0], k, 1.0 - exp(-dt * 24)); q[1] = maxf(q[0], lerpf(q[1], k, 1.0 - exp(-dt * 5)))
func hp_bar(r: Rect2, key, c: Color) -> void: bar(r, soft[key][0], c, soft[key][1])
func rebuild() -> void: queue_redraw()
func reset_names() -> void: queue_redraw()
func note(msg: String, col := Kit.BONE) -> void:
	feed.append({"t": main.now(), "m": msg, "c": col})
	if feed.size() > 5: feed.pop_front()
func col_of(i: int) -> Color: return YOU if i == main.me else (Kit.FOE if main.side(main.roster[i].team) else Kit.ALLY)

func event(e: Array, _s: Dictionary) -> void:
	var t: float = main.now()
	var me: int = main.me
	match e[0]:
		"cast":
			if int(e[1]) == me: pulse[int(e[2])] = [t, Color.WHITE, 0.16]
		"hit":
			var who := int(e[4])
			if main.room and who != me:
				if tally.is_empty() or t - tally.last > 3.0: tally = {"from": t, "sum": 0.0, "best": 0.0, "n": 0}
				tally.last = t; tally.sum += e[3]; tally.best = maxf(tally.best, e[3]); tally.n += 1
			if int(e[5]) == me or who == me: nums.append({"t": t, "d": 0.8, "x": e[1], "y": e[2], "v": str(roundi(e[3])), "size": 20 + min(20, e[3] / 11.0), "c": Color("ff5b62") if who == me else Color("fff0c8"), "o": randf_range(-14, 14)})
		"phit":
			if int(e[4]) == me: nums.append({"t": t, "d": 0.6, "x": e[1], "y": e[2], "v": str(roundi(e[3])), "size": 18, "c": Color("9fe0f0"), "o": randf_range(-10, 10)})
		"stun":
			var p: Array = _s.u[int(e[1])]
			nums.append({"t": t, "d": 0.9, "x": p[0], "y": p[1], "v": "Stunned", "size": 22, "c": Color("9feaff"), "o": 0})
		"block": nums.append({"t": t, "d": 0.6, "x": e[1], "y": e[2], "v": "Blocked", "size": 20, "c": Color("d9d2ff"), "o": 0})
		"kill":
			var by := int(e[1])
			var who := int(e[2])
			note("%s butchered %s" % [main.roster[by].name, main.roster[who].name] if by >= 0 else "The tide took %s" % main.roster[who].name, col_of(by) if by >= 0 else Kit.DIM)

func frame(state: Dictionary, dt: float, is_own: bool) -> void:
	s = state; own = is_own
	veil = move_toward(veil, 0.0, dt * 2.2)
	for i in s.u.size(): _soft(i, s.u[i].hp / s.u[i].max, dt)
	for q in s.m: _soft("m%d" % q.id, q.hp, dt)
	if own:
		var now_cd: Array = s.u[main.me].cd
		for i in mini(cds.size(), now_cd.size()):
			if cds[i] > 0 and now_cd[i] <= 0 and main.my_skills()[i].cd > 0: pulse[i] = [main.now(), Color("ffe09a"), 0.35] # ready again
		cds = now_cd.duplicate()
	var k: float = s.k
	var me: int = main.me
	var T: Dictionary = Sim.TIDE
	var b := ""
	if main.finished:
		if main.next_round > 0: # between rounds
			b = "Your crew takes the round" if _took_round() else "The round is lost"
			if main.me < 0 or main.won_last < 0: b = "Nobody takes the round" if main.won_last < 0 else "Round over"
	elif main.took != "" and main.now() < main.took_until: b = main.took
	elif main.room: b = "Practice room" if k < 2.5 else ""
	elif k < 0: b = "Round %d in %d" % [main.round_no, int(ceil(-k))]
	elif k < 1: b = "Fight"
	elif me < 0: b = "Watching this one"
	elif own:
		if s.u[me].fl & Sim.WET: b = "Get out of the water"
		elif k < 4: b = "The enemy is far to the " + ("left" if main.roster[me].team else "right")
		elif k > T.start - 5 and k < T.start + 2: b = "The tide is rising"
	if b != "": banner = b
	banner_a = move_toward(banner_a, 1.0 if b != "" else 0.0, dt * (9.0 if b != "" else 4.0))
	queue_redraw()

func _took_round() -> bool: return main.me >= 0 and main.roster[main.me].team == main.won_last
func text(f: Font, p: Vector2, t: String, size: int, c: Color, align := 0, outline := 5) -> void:
	var w := f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	p.x -= w * align / 2.0
	if outline: draw_string_outline(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, size, outline, Color(0, 0, 0, 0.85 * c.a))
	draw_string(f, p, t, HORIZONTAL_ALIGNMENT_LEFT, -1, size, c)
func lean(r: Rect2, c: Color, k := 0.32) -> void: # a slanted slab
	if r.size.x < 0.5 or r.size.y < 0.5: return # nothing to fill, and the engine cannot draw it
	var d := r.size.y * k; draw_colored_polygon(PackedVector2Array([r.position + Vector2(d, 0), r.position + Vector2(r.size.x + d, 0), r.end, r.position + Vector2(0, r.size.y)]), c)
func bar(r: Rect2, k: float, c: Color, trail := 0.0) -> void:
	k = clampf(k, 0, 1); lean(r.grow(2), Color("120c26e6"))
	if trail > k + 0.004: lean(Rect2(r.position, Vector2(r.size.x * minf(1, trail), r.size.y)), Color("ffe6c4"))
	if k <= 0.005: return
	lean(Rect2(r.position, Vector2(r.size.x * k, r.size.y)), c.darkened(0.25)); lean(Rect2(r.position + Vector2(r.size.y * 0.16, 0), Vector2(r.size.x * k, r.size.y * 0.5)), c.lightened(0.12))
func screen_of(x: float, y: float, h: float) -> Vector2: return main.world.screen_of(x, y, h)

func _draw() -> void:
	if s.is_empty() or main.roster.is_empty(): return
	if veil > 0: draw_rect(Rect2(Vector2.ZERO, size), Color(0.07, 0.04, 0.15, veil * veil * (3 - 2 * veil)))
	_plates(); _numbers(); _top(); _map(); _feed(); _skills(); _target()
	var c := size.x / 2
	if banner_a > 0.01: text(title_f, Vector2(c, size.y * 0.27), banner, 52, Color(Kit.BONE, banner_a), 1, 14)
	if main.finished and main.next_round > 0: text(body_f, Vector2(c, size.y * 0.27 + 38), "%d – %d.  Next round in %d" % [main.wins[_ours()], main.wins[1 - _ours()], maxi(0, ceili(main.next_round - main.now()))], 26, Kit.BONE, 1, 8)
	if Prefs.d.fps: text(bold_f, Vector2(14, size.y - 14), "%d frames a second" % Engine.get_frames_per_second(), 16, Kit.BONE)

func _plates() -> void:
	for i in s.u.size():
		var u: Dictionary = s.u[i]
		if not (u.fl & Sim.ALIVE): continue
		var p := screen_of(u.x, u.y, 2.95 + (sin(u.vt * PI) * u.vh if u.fl & Sim.VAULT else 0.0))
		if p.x < -80 or p.x > size.x + 80 or p.y < -40 or p.y > size.y + 60: continue
		var w := 74.0 if i == main.me else 62.0
		hp_bar(Rect2(p.x - w / 2, p.y, w, 5), i, col_of(i))
		text(bold_f, p - Vector2(0, 7), main.roster[i].name, 16, YOU if i == main.me else (Color("ffa0a4") if main.side(main.roster[i].team) else Color("a8d2ff")), 1)
	for q in s.m:
		if q.hp > 0.995 and main.hover != 8 + q.id and main.lock != 8 + q.id: continue
		var p := screen_of(q.x, q.y, 5.1)
		if p.x < -80 or p.x > size.x + 80 or p.y < -40 or p.y > size.y + 60: continue
		var w := 70.0
		hp_bar(Rect2(p.x - w / 2, p.y, w, 4), "m%d" % q.id, Kit.FOE if q.team else Kit.ALLY)

func _numbers() -> void:
	var t: float = main.now()
	nums = nums.filter(func(n): return t - n.t < n.d)
	for n in nums:
		var k: float = (t - n.t) / n.d
		var c: Color = n.c
		c.a = 1 - k * k * k
		text(title_f, screen_of(n.x, n.y, 2.4) + Vector2(n.o * (1 + k), -46 * (1 - pow(1 - k, 2.5))), n.v, int(n.size * (1.35 - 0.35 * min(1.0, k * 6))), c, 1, 7)

func _ours() -> int: return main.roster[main.me].team if main.me >= 0 else 0
func _top() -> void:
	var c := size.x / 2
	if main.room:
		draw_colored_polygon(PackedVector2Array([Vector2(c - 190, 0), Vector2(c + 190, 0), Vector2(c + 166, 72), Vector2(c - 166, 72)]), Kit.PANEL); draw_line(Vector2(c - 166, 72), Vector2(c + 166, 72), Kit.BRASS, 3)
		if tally.is_empty(): text(title_f, Vector2(c, 34), "Hit the dummy", 32, Kit.BONE, 1, 0); text(body_f, Vector2(c, 58), "It never dies. Esc to change fighter or leave", 16, Kit.DIM, 1, 0)
		else:
			text(title_f, Vector2(c, 34), "%d a second" % roundi(tally.sum / maxf(1.0, tally.last - tally.from)), 34, Kit.BONE, 1, 0)
			text(body_f, Vector2(c, 58), "%d damage in %d hit%s. Hardest %d" % [roundi(tally.sum), tally.n, "" if tally.n == 1 else "s", roundi(tally.best)], 16, Kit.DIM, 1, 0)
		return
	# Rounds won: a mark for each, filling towards the middle.
	for t in 2:
		var won: int = main.wins[_ours() if t == 0 else 1 - _ours()]
		for i in main.goal: var x: float = c + (-100.0 - i * 18 if t == 0 else 100.0 + i * 18); draw_circle(Vector2(x, 52), 6.5, Color(0, 0, 0, 0.85)); draw_circle(Vector2(x, 52), 4.5, (Kit.ALLY if t == 0 else Kit.FOE) if i < won else Color("3b3368"))
	var T: Dictionary = Sim.TIDE
	var k: float = s.k
	var v: float = clampf(T.start - k, 0, T.start) if k < T.start else max(0.0, T.end - k)
	draw_colored_polygon(PackedVector2Array([Vector2(c - 90, 0), Vector2(c + 90, 0), Vector2(c + 66, 68), Vector2(c - 66, 68)]), Kit.PANEL); draw_line(Vector2(c - 66, 68), Vector2(c + 66, 68), Kit.BRASS, 3)
	text(title_f, Vector2(c, 36), "%d:%02d" % [int(v) / 60, int(v) % 60], 34, Kit.BONE, 1, 0)
	text(body_f, Vector2(c, 57), "until the tide" if k < T.start else "tide rising" if k < T.end else "high tide", 15, Kit.DIM, 1, 0)
	var n := [0, 0]
	for i in s.u.size():
		var t: int = main.side(main.roster[i].team)
		var x: float = c - 92 - 8 - (n[0] + 1) * 92 + 4 if t == 0 else c + 92 + 8 + n[1] * 92 - 4
		n[t] += 1
		var alive: bool = (s.u[i].fl & Sim.ALIVE) != 0
		draw_rect(Rect2(x, 0, 88, 40), Kit.PANEL); draw_rect(Rect2(x, 38, 88, 2), col_of(i) if alive else Kit.LINE)
		text(bold_f, Vector2(x + 44, 18), main.roster[i].name.left(10), 15, (col_of(i) if alive else Color("7d759f")), 1, 0)
		if alive: hp_bar(Rect2(x + 6, 28, 76, 5), i, col_of(i))
		else: text(body_f, Vector2(x + 44, 34), "dead", 13, Color("ff5560"), 1, 0)

func _feed() -> void:
	var t: float = main.now()
	feed = feed.filter(func(f): return t - f.t < 7)
	var y := 330.0
	for f in feed:
		var c: Color = f.c; var fresh := clampf((t - f.t) / 0.18, 0, 1)
		c.a = clampf(7 - (t - f.t), 0, 1) * fresh; f.y = lerpf(f.get("y", y), y, 0.25)
		text(bold_f, Vector2(size.x - 16 + 30 * (1 - fresh) * (1 - fresh), f.y), f.m, 17, c, 2); y += 24

func _skills() -> void:
	if main.me < 0: return
	var u: Dictionary = s.u[main.me]
	var list: Array = main.my_skills()
	var sl: Dictionary = main.slots()
	var K: Dictionary = Prefs.d.keys
	var S := 74.0
	var gap := 12.0
	var W := list.size() * S + (list.size() - 1) * gap
	var x0 := (size.x - W) / 2
	var y := size.y - S - 34
	hp_bar(Rect2(x0, y - 50, W, 17), main.me, Color("e2385a"))
	text(bold_f, Vector2(size.x / 2, y - 36), str(int(u.hp)) if own else "You are down. Click to follow another crewmate", 15, Color.WHITE, 1, 4)
	for i in list.size():
		var q: Dictionary = list[i]
		var r := Rect2(x0 + i * (S + gap), y, S, S)
		var L: bool = sl.left == i
		var R: bool = sl.right == i
		draw_rect(r, Color("171132"))
		if not icons.has(q.id): icons[q.id] = load("res://art/icons/%s.png" % q.id) # kept: a texture let go inside _draw is drawn white
		if icons[q.id]: draw_texture_rect(icons[q.id], r.grow(-2), false, Color.WHITE if own else Color(0.35, 0.35, 0.35))
		var cd: float = u.cd[i] if i < u.cd.size() else 0.0
		if q.cd > 0 and cd > 0:
			draw_rect(Rect2(r.position, Vector2(S, S * cd / q.cd)), Color(0, 0, 0, 0.72))
			text(title_f, r.position + Vector2(S / 2, S / 2 + 12), str(int(ceil(cd))), 34, Kit.BONE, 1)
		if pulse.has(i):
			var g: float = 1.0 - (main.now() - pulse[i][0]) / pulse[i][2]
			if g > 0: draw_rect(r, Color(pulse[i][1], 0.5 * g * g))
		var edge: Color = Kit.LINE
		if R or L: edge = Color("ffc264") if R else Color("9fdcff")
		draw_rect(r, edge, false, 3 if R or L else 1.5)
		var tag := ""
		var hot := Kit.BONE
		match q.id:
			"storm":
				if u.st > 0: tag = "%ds" % u.st
				if own and u.st < 5: hot = Color("ff5b62"); draw_rect(r.grow(2), Color(1, 0.25, 0.2, 0.55 + 0.45 * sin(main.now() * 8)), false, 3)
			"lamp": tag = "%d/5" % s.l.filter(func(l): return l.by == main.me).size()
			"levi":
				for p in s.m:
					if p.by == main.me: tag = "%d%%" % roundi(p.hp * 100)
		if tag != "": text(bold_f, r.position + Vector2(S - 6, S - 8), tag, 17, hot, 2)
		if R or L:
			var t := "Both" if L and R else "Right" if R else "Left"
			text(bold_f, r.position + Vector2(S / 2, -9), t, 15, edge, 1)
		text(bold_f, r.position + Vector2(6, 19), Prefs.key_name(K["r%d" % i]), 16, Color("ffe09a"), 0)
		text(body_f, r.position + Vector2(S / 2, S + 18), q.name, 15, Kit.BONE if own else Kit.DIM, 1)

func _target() -> void:
	var look: int = main.lock if main.lock >= 0 else main.hover
	if look < 0: return
	var t := ""
	var k := 0.0
	if look < 8 and main.roster[look].get("dummy"): t = main.roster[look].name; k = 1.0
	elif look < 8: t = "%s, %s" % [main.roster[look].name, Sim.CLASSES[main.roster[look].cls].name]; k = s.u[look].hp / s.u[look].max
	else:
		for p in s.m:
			if p.id == look - 8: t = "%s’s Leviathan" % main.roster[p.by].name; k = p.hp
	if t == "": return
	var c := size.x / 2
	var y := 116.0 if main.room else 92.0
	bar(Rect2(c - 150, y, 300, 10), k, Kit.FOE)
	text(bold_f, Vector2(c, y - 6), ("Locked: " if main.lock >= 0 else "") + t, 18, Color("ffd9a0") if main.lock >= 0 else Kit.BONE, 1)

# The island map: everyone, all the time, with names. Turned the same way as your view.
func _map() -> void:
	var W := 330.0
	var H := 250.0
	var o := Vector2(size.x - W - 14, 14)
	var mid := o + Vector2(W / 2, H / 2 + 8)
	var k := (W / 2 - 6) / Sim.ARENA
	var sq := 0.68
	var at := func(x: float, y: float) -> Vector2: return mid + Vector2((x - y) * 0.7071, (x + y) * 0.7071 * sq) * k
	draw_set_transform(mid, 0, Vector2(1, sq))
	draw_circle(Vector2.ZERO, Sim.ARENA * k + 3, Color(0.05, 0.05, 0.17, 0.92))
	var R := Sim.tide_radius(s.k)
	draw_circle(Vector2.ZERO, R * k, Color("2f3a5c"))
	draw_arc(Vector2.ZERO, R * k, 0, TAU, 96, Color("9fe0f0"), 2, true)
	if R > Sim.TIDE.min + 1: draw_arc(Vector2.ZERO, Sim.TIDE.min * k, 0, TAU, 32, Color("ffc26488"), 1, true)
	draw_set_transform(Vector2.ZERO)
	for q in Sim.SOLIDS:
		if q.kind == "tree": draw_circle(at.call(q.x, q.y), 1.5, Color("e0647a")); continue
		if q.r > 0: draw_circle(at.call(q.x, q.y), q.r * k * 1.1, Color("a99fd0")); continue
		var pts := PackedVector2Array()
		for c in [[-1, -1], [1, -1], [1, 1], [-1, 1]]:
			var a: float = c[0] * q.hw
			var b: float = c[1] * q.hh
			pts.append(at.call(q.x + a * q.cos - b * q.sin, q.y + a * q.sin + b * q.cos))
		draw_colored_polygon(pts, Color("a99fd0"))
	var spots := []
	for i in s.u.size():
		if s.u[i].fl & Sim.ALIVE:
			var p: Vector2 = at.call(s.u[i].x, s.u[i].y)
			spots.append({"i": i, "p": p, "ty": p.y - 8})
	spots.sort_custom(func(a, b): return a.p.y > b.p.y)
	for n in spots.size(): # names sit above their dots; where a crew is bunched up, stack them so each can be read
		var again := true
		var g := 0
		while again and g < 9:
			again = false; g += 1
			for m in n:
				if abs(spots[m].p.x - spots[n].p.x) < 54 and abs(spots[m].ty - spots[n].ty) < 13: spots[n].ty = spots[m].ty - 13; again = true
	for q in spots: draw_circle(q.p, 6.5 if q.i == main.me else 5.5, Color.BLACK, true, -1, true); draw_circle(q.p, 5.0 if q.i == main.me else 4.0, Color.WHITE if q.i == main.me else col_of(q.i), true, -1, true)
	for q in spots: text(bold_f, Vector2(clampf(q.p.x, o.x + 26, o.x + W - 26), max(13.0, q.ty)), main.roster[q.i].name, 13, Color.WHITE if q.i == main.me else (Color("ffa0a4") if main.side(main.roster[q.i].team) else Color("a8d2ff")), 1, 4)
