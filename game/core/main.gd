extends Node3D
# The game itself: menus, matches (practice or online), input, and prediction of your own fighter.
const Sim = preload("res://core/sim.gd")
const Kit = preload("res://ui/kit.gd")
const Prefs = preload("res://ui/prefs.gd")
const World = preload("res://core/world.gd")
const Cloth = preload("res://core/cloth.gd")
const Hud = preload("res://core/hud.gd")
const Menu = preload("res://core/menu.gd")
const Sound = preload("res://core/sound.gd")
const Cursor = preload("res://ui/cursor.gd")
const TIPS := ["Hold a skill on an enemy to lock on. The pointer gains a ring while you are locked.", "Teleport can carry you out of hit recovery.", "Leviathan's body stops an Undertow.", "A swirl over an enemy's head means every hit holds them longer.", "Buildings and wrecks stop shots. Fight from behind them.", "Storm lamps go out if you travel two screens away.", "A waterbomb lands sooner the closer you throw it."]

var world: World
var hud: Hud
var menu: Menu
var sound: Sound
var screen := "menu" # menu, lobby, play
var paused := false # the Esc menu is open. Online the match goes on without waiting.

# Match state. me is our place in the roster, -1 when only watching.
var roster := []
var me := -1
var latest := {}
var snaps := []
var local = null
var room := false # the practice room: you, a dummy that cannot be killed, and no tide
var tide_from := 0.0
var ws: WebSocketPeer = null
var ws_hello := {}
var ws_open := false
var finished := false
var took := ""
var took_until := 0.0
var lobby_state := {}

# Prediction: a private copy of the rules runs your fighter ahead of the server.
var ghost: Sim = null
var pred = null # {x, y, px, py, ex, ey}
var log := []
var seq := 0
var net_acc := 0.0
var clock = null
var delay := 0.09
var glide := Vector2.ZERO # how far the camera still trails behind you after a teleport
var glide_v := Vector2.ZERO
var shown = null # the moment others are drawn at. It runs with the frames and is only ever nudged, so they never lurch.
var trust := 0.0 # until when to believe our own teleport while the server still says we are where we were
var waiting := [] # what happened to others, shown when their picture gets there: [moment, event, state]
var wins := [0, 0]
var goal := 5
var round_no := 1
var next_round := 0.0
var won_last := -1

# Input
var hold = null # {side, n, tg, up, sent}
var press := 0
var running := false
var run_tap := false
var hover := -1
var lock := -1
var watch := 0
var binding := Callable()
var view := {}
var down := {} # bindings held right now

func _ready() -> void:
	print("Last Tide, build ", Engine.get_meta("build", "from source"))
	Prefs.load_all(); Sim.load_data(); tide_from = Sim.TIDE.start
	get_tree().auto_accept_quit = true
	Prefs.apply_window(get_window())
	var cover: CanvasLayer = null
	if Engine.has_meta("build"): # started by the launcher: keep its picture up while the island is built
		cover = CanvasLayer.new(); cover.layer = 9; add_child(cover); cover.add_child(Kit.cover("Raising the island", TIPS.pick_random())); set_process(false); set_process_unhandled_input(false)
		get_window().content_scale_factor = clampf(get_window().size.y / 1080.0, 0.6, 3.0)
		for i in 3: await get_tree().process_frame
	sound = Sound.new(); add_child(sound)
	world = World.new(); world.main = self; add_child(world)
	var ui := CanvasLayer.new(); add_child(ui)
	hud = Hud.new(); hud.main = self; ui.add_child(hud)
	menu = Menu.new(); menu.main = self; ui.add_child(menu)
	apply_settings()
	to_menu(); world.fx.warm()
	for a in OS.get_cmdline_user_args():
		if a == "--practice": start_room.call_deferred()
	if cover:
		set_process(true); set_process_unhandled_input(true)
		for i in 8: await get_tree().process_frame # the first frames prepare the materials
		var tw := create_tween(); tw.tween_property(cover.get_child(0), "modulate:a", 0.0, 0.4); tw.tween_callback(cover.queue_free)

func apply_settings() -> void:
	world.apply_quality(Prefs.d.gfx); sound.apply(); confine()
	get_window().content_scale_factor = Prefs.d.ui_scale * clampf(get_window().size.y / 1080.0, 0.6, 3.0)
	hud.rebuild()
func confine() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED if Prefs.d.lock_cursor and get_window().has_focus() else Input.MOUSE_MODE_VISIBLE
	Cursor.fit(get_window().size.y)
func _notification(what: int) -> void:
	if world == null: return
	if what == NOTIFICATION_APPLICATION_FOCUS_IN: confine(); sound.focus(true)
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT: drop(); down.clear(); sound.focus(false)
	elif what == NOTIFICATION_WM_SIZE_CHANGED and hud: Cursor.fit(get_window().size.y); get_window().content_scale_factor = Prefs.d.ui_scale * clampf(get_window().size.y / 1080.0, 0.6, 3.0)

static var film := -1.0 # tools/clips.gd turns the clock by hand
static func now() -> float: return film if film >= 0.0 else Time.get_ticks_usec() / 1e6
# Colours follow you, not the crew: your side is always blue, the enemy always red.
func side(t: int) -> int: return 1 - t if me >= 0 and roster[me].team == 1 else t

# ---- Screens ----
func show_screen(s: String) -> void:
	screen = s; paused = false; drop(); hold = null; running = false; run_tap = false
	Cursor.show("arrow"); hud.visible = s == "play"; menu.show_screen(s); sound.music(s == "menu"); sound.ambience(s == "play")
func to_menu(note := "") -> void:
	if ws: ws.close(); ws = null
	local = null; me = -1; roster = []; latest = {}; snaps = []; pred = null
	world.stage(Prefs.d.cls); show_screen("menu"); menu.note(note)
func _exit_tree() -> void: if Cloth.one: Cloth.one.finish()
func quit() -> void:
	if ws: ws.close()
	Prefs.save(); get_tree().quit()

# ---- Matches ----
func begin(r: Array, you: int, practice := false) -> void:
	room = practice; Sim.TIDE.start = INF if room else tide_from
	roster = r; me = you; snaps = []; latest = {}; log = []; pred = null; clock = null; shown = null; glide = Vector2.ZERO; glide_v = Vector2.ZERO; trust = 0; waiting = []
	press = 0; seq = 0; hold = null; running = false; watch = 0; finished = false; took = ""; net_acc = 0
	for q in roster: q.team = int(q.team)
	ghost = Sim.new(roster); ghost.ghost = true
	world.reset(roster, me, side); hud.reset(); show_screen("play")
func start_room() -> void:
	if ws: ws.close(); ws = null
	wins = [0, 0]; round_no = 1
	var m := Sim.new([{"name": Prefs.player_name(), "cls": Prefs.d.cls, "team": 0}, {"name": "Target dummy", "cls": "mill", "team": 1}])
	m.t = 0.0; m.units[1].max = 1e6; m.units[1].hp = 1e6
	for q in [[0, -4.5, 4.5], [1, 2.5, -2.5]]: m.units[q[0]].x = q[1]; m.units[q[0]].y = q[2]
	local = {"m": m, "acc": 0.0, "ack": 0, "done": false, "rest": 0.0}
	var r: Array = m.roster(); r[1].dummy = true; begin(r, 0, true)
# A whole match against bots with no server. Players practise in the room above; tools/soak plays these to test every class.
func start_local() -> void:
	if ws: ws.close(); ws = null
	wins = [0, 0]; round_no = 0; _local_round(Sim.fill_roster([{"name": Prefs.player_name(), "cls": Prefs.d.cls, "team": 0}]))
func _local_round(r: Array) -> void:
	round_no += 1; local = {"m": Sim.new(r), "acc": 0.0, "ack": 0, "done": false, "rest": 0.0}
	begin(local.m.roster(), 0)
func step_local(dt: float) -> void:
	if paused: clock = null; return
	local.acc = min(local.acc + dt, 0.2)
	while local != null and local.acc >= Sim.DT:
		local.acc -= Sim.DT
		var m: Sim = local.m
		var i := send_input()
		m.set_input(m.units[me], i.duplicate())
		m.step()
		if room:
			for u in m.units: u.hp = u.max
		var s := m.snapshot()
		if m.units[me].alive: s.me = m.own(m.units[me]).duplicate(true)
		take(s, i.s)
		if m.over and not local.done:
			local.done = true
			if m.winner >= 0: wins[m.winner] += 1
			var last: bool = max(wins[0], wins[1]) >= Sim.WIN_AT
			local.rest = INF if last else 5.0; goal = Sim.WIN_AT
			finish({"winner": m.winner, "stats": m.stats(), "wins": wins, "final": last, "wait": 5.0})
		if local.done:
			local.rest -= Sim.DT
			if local.rest <= 0: _local_round(roster.map(func(q): return {"name": q.name, "cls": q.cls, "team": q.team, "bot": q.get("bot", false)})); return

# Others are drawn a moment in the past so they move evenly. How far depends on how steady the connection is.
func keep_time(s: Dictionary, t: float) -> void:
	var o: float = t - s.k
	if clock == null: clock = {"seen": [], "base": o}
	clock.seen.append(o)
	if clock.seen.size() > 90: clock.seen.pop_front()
	var q: Array = clock.seen.duplicate(); q.sort()
	var base: float = q[0]
	var late: float = q[int(q.size() * 0.95)] - base
	clock.base += (base - clock.base) * (1.0 if abs(base - clock.base) > 0.5 else 0.1)
	delay += (min(0.2, 0.045 + late) - delay) * 0.1
func take(s: Dictionary, ack: int) -> void:
	keep_time(s, now()); snaps.append(s)
	if snaps.size() > 40: snaps.pop_front()
	latest = s
	for e in s.ev:
		if mine_already(e): continue
		if about_me(e): event(e, s)
		else: waiting.append([s.k, e, s])
	if not s.has("me") or s.me == null: pred = null; return
	# Start from the server's answer, then replay every input it has not seen yet. A difference is eased out, not snapped.
	var old = pred
	log = log.filter(func(i): return i.s > ack)
	ghost.adopt(s, me)
	for i in log: ghost.foresee(me, i)
	var u := ghost.units[me]
	if old == null: pred = {"x": u.x, "y": u.y, "px": u.x, "py": u.y, "ex": 0.0, "ey": 0.0, "vt": _vt(u), "pvt": _vt(u), "face": u.face, "pface": u.face}
	else:
		var dx: float = u.x - pred.x
		var dy: float = u.y - pred.y
		pred.x = u.x; pred.y = u.y; pred.px += dx; pred.py += dy; pred.ex -= dx; pred.ey -= dy
		# Hit in the middle of a teleport? The server holds you a moment longer than we guessed, then lets you go. Stay where
		# you landed until it has caught up, instead of being thrown back and jumping again.
		if Vector2(dx, dy).length() > 2.5: trust = now() + 0.4 if Vector2(pred.ex, pred.ey).length() > 2.5 else 0.0
static func _vt(u) -> float: return u.vault.t / u.vault.d if u.vault != null else 0.0
# Our own casts and landings were already shown the instant we made them.
func mine_already(e: Array) -> bool:
	return pred != null and ((e[0] == "cast" and int(e[1]) == me) or (e[0] in ["tele", "boom"] and int(e[5]) == me))
# What happens to you is shown at once. The rest waits until the others are drawn as they were at that moment.
func about_me(e: Array) -> bool:
	return me >= 0 and ((e[0] in ["hit"] and int(e[4]) == me) or (e[0] == "stun" and int(e[1]) == me) or (e[0] == "kill" and int(e[2]) == me))
func finish(end: Dictionary) -> void:
	var winner := int(end.winner)
	won_last = winner; wins = end.wins; next_round = 0.0 if end.final else now() + float(end.wait)
	finished = true
	await get_tree().create_timer(1.6).timeout
	if screen == "play" and finished:
		sound.play("win" if me < 0 or roster[me].team == winner else "lose", -6); 
		if end.final: menu.result(winner, end.stats)
func event(e: Array, s: Dictionary) -> void:
	world.event(e, s); hud.event(e, s)

# ---- Online ----
func connect_to(msg: Dictionary) -> void:
	if ws: ws.close()
	local = null
	menu.note("Connecting. A sleeping server can take up to a minute to wake.")
	ws = WebSocketPeer.new(); ws.inbound_buffer_size = 1 << 20; ws_open = false
	ws_hello = {"t": "join", "id": Prefs.d.id, "name": Prefs.player_name(), "cls": Prefs.d.cls, "v": Sim.PROTO}
	ws_hello.merge(msg)
	if ws.connect_to_url(Prefs.ws_url()) != OK: ws = null; to_menu("That server address does not work. Check it in Settings.")
func tell(o: Dictionary) -> void:
	if ws and ws_open: ws.send_text(JSON.stringify(o))
func poll() -> void:
	if ws == null: return
	ws.poll()
	var st := ws.get_ready_state()
	if st == WebSocketPeer.STATE_OPEN and not ws_open: ws_open = true; ws.set_no_delay(true); tell(ws_hello)
	while ws and ws.get_available_packet_count() > 0:
		var m = JSON.parse_string(ws.get_packet().get_string_from_utf8())
		if m is Dictionary: hear(m)
	if ws and st == WebSocketPeer.STATE_CLOSED:
		var was := ws_open; ws = null
		to_menu("Lost the connection to the server." if was else "Could not reach the game server. Try again in a minute.")
func hear(m: Dictionary) -> void:
	match m.t:
		"s": if ghost and screen == "play": take(m, int(m.ack) if m.get("ack") != null else 0)
		"begin":
			local = null; wins = m.wins; goal = int(m.goal); round_no = int(m.round); begin(m.roster, int(m.you)); delay = 0.09
			if m.get("was"): took = "You took over %s, a %s" % [m.was, Sim.CLASSES[roster[me].cls].name]; took_until = now() + 4
		"roster":
			for i in roster.size(): roster[i].name = m.roster[i].name; roster[i].bot = m.roster[i].get("bot", false)
			hud.reset_names(); hud.note("%s joined the fight" % roster[int(m.joined)].name)
		"end": finish(m)
		"err": to_menu(m.m)
		"room":
			lobby_state = m
			if m.phase == "lobby":
				if screen != "lobby": finished = false; world.stage(Prefs.d.cls); show_screen("lobby")
				menu.lobby(m)

# ---- Input: the mouse does everything, keys only choose which skill each button uses ----
func my_skills() -> Array: return Sim.CLASSES[roster[me].cls].skills if me >= 0 else []
func slots() -> Dictionary:
	var c: String = roster[me].cls if me >= 0 else Prefs.d.cls
	var n: int = Sim.CLASSES[c].skills.size()
	var s = Prefs.d.slots.get(c)
	if not (s is Dictionary and s.get("left", 99) < n and s.get("right", 99) < n):
		s = {"left": int(Sim.CLASSES[c].left), "right": int(Sim.CLASSES[c].right)}; Prefs.d.slots[c] = s
	return s
func choose(which: String, i: int) -> void:
	if me < 0 or i >= my_skills().size(): return
	slots()[which] = i; sound.play("select", -8); Prefs.save()
func start_cast(from: String) -> void:
	if hold != null and not hold.up: return
	press += 1; hold = {"side": from, "n": press, "tg": pick(), "up": false, "sent": false}
func let_go(from: String) -> void:
	if hold != null and hold.side == from: hold.up = true
func drop() -> void:
	if hold != null: hold.up = true
	running = false

func _unhandled_input(e: InputEvent) -> void:
	var b := Prefs.bind_of(e)
	if b == "" or (e is InputEventKey and e.echo): return
	if binding.is_valid():
		if e.is_pressed():
			get_viewport().set_input_as_handled()
			var f := binding; binding = Callable(); f.call(b if not (e is InputEventKey and e.physical_keycode == KEY_ESCAPE) else "")
		return
	if e is InputEventKey and e.pressed and e.physical_keycode == KEY_ESCAPE: menu.escape(); return
	if e.is_pressed(): down[b] = true
	else: down.erase(b)
	var K: Dictionary = Prefs.d.keys
	if e.is_pressed() and b == K.mute: Prefs.d.mute = not Prefs.d.mute; sound.apply(); Prefs.save()
	if e.is_pressed() and b == K.fps: Prefs.d.fps = not Prefs.d.fps
	if screen != "play" or paused: return
	if e.is_pressed():
		if pred == null and b in [K.run, K.right]: watch += 1; return
		if b == K.run:
			if K.left != "" and down.has(K.left): start_cast("left")
			else: running = true; run_tap = true
		elif b == K.right: start_cast("right")
		elif b == K.left_direct: start_cast("direct")
		for i in 5:
			if b == K["r%d" % i]: choose("right", i)
			if b == K["l%d" % i]: choose("left", i)
	else:
		if b == K.run: let_go("left"); running = false
		if b == K.right: let_go("right")
		if b == K.left_direct: let_go("direct")

# Aim is measured from where you are, not from the camera, which may still be gliding after you.
func mouse_world() -> Vector2: return world.ground_at(get_viewport().get_mouse_position()) - glide
func pick() -> int: return world.pick(get_viewport().get_mouse_position())
func read_input() -> Dictionary:
	var a := mouse_world()
	var i := {"ax": a.x, "ay": a.y, "b": 0, "n": press, "sk": 0, "tg": -1}
	if hold != null and hold.up and hold.sent: hold = null
	var stunned: bool = pred != null and ghost.units[me].stun > 0
	if hold != null and not (stunned and running):
		var first: bool = not hold.sent
		hold.sent = true; i.b = Sim.CAST; i.n = hold.n; i.sk = slots()["right" if hold.side == "right" else "left"]
		i.tg = hold.tg if first else pick(); run_tap = false
	elif running or run_tap: i.b = Sim.RUN; run_tap = false
	return i
# One input per simulation step: act on it here at once, keep it for replay, and send it.
func send_input() -> Dictionary:
	var i := read_input()
	seq += 1; i.s = seq
	i.ax = clampf(Sim.r2(i.ax), -200, 200); i.ay = clampf(Sim.r2(i.ay), -200, 200)
	if pred != null and not latest.is_empty():
		log.append(i)
		if log.size() > 90: log.pop_front()
		var u := ghost.units[me]
		var ev := ghost.foresee(me, i.duplicate())
		var jumped := ev.any(func(e): return e[0] == "tele")
		if jumped:
			var from := Vector2(pred.x + pred.ex, pred.y + pred.ey)
			# The server has let us go after a wait and we were already drawn there: nothing more to show.
			if from.distance_to(Vector2(u.x, u.y)) < 2.5 and Vector2(pred.ex, pred.ey).length() > 2.5: ev = ev.filter(func(e): return e[0] != "tele")
			glide += from - Vector2(u.x, u.y); pred.ex = 0.0; pred.ey = 0.0; trust = 0.0
		pred.pvt = 0.0 if jumped else pred.vt; pred.vt = _vt(u); pred.pface = u.face if jumped else pred.face; pred.face = u.face
		pred.px = u.x if jumped else pred.x; pred.py = u.y if jumped else pred.y; pred.x = u.x; pred.y = u.y
		if ev.size():
			var v := {"u": latest.u.duplicate()}
			v.u[me] = ghost.row(u)
			for e in ev:
				if mine_already(e): event(e, v)
	return i
func step_net(dt: float) -> void:
	if ws == null or me < 0 or screen != "play" or latest.is_empty(): return
	net_acc = min(net_acc + dt, 0.15)
	while net_acc >= Sim.DT:
		net_acc -= Sim.DT
		var i := send_input(); i.t = "i"; tell(i)

# ---- What to draw this frame ----
func between(t: float, dt: float) -> Dictionary:
	if snaps.is_empty(): return {}
	if clock != null:
		var want: float = t - clock.base - delay
		if shown == null or absf(want - shown) > 0.3: shown = want
		else: shown += dt + clampf((want - shown) * 4.0, -0.12, 0.12) * dt
	if shown != null: t = shown
	while waiting.size() and waiting[0][0] <= t: var w: Array = waiting.pop_front(); event(w[1], w[2])
	var a: Dictionary = snaps[0]
	var b: Dictionary = a
	for s in snaps:
		if s.k <= t: a = s; b = s
		else: b = s; break
	var k := clampf((t - a.k) / (b.k - a.k), 0, 1) if b.k > a.k else 0.0
	var old := {}
	var was := {}
	for p in a.p: old[int(p[0])] = p
	for p in a.m: was[int(p[0])] = p
	var out := {"k": lerpf(a.k, b.k, k), "u": [], "p": [], "l": [], "f": [], "m": []}
	for i in a.u.size():
		var u: Array = a.u[i]
		var v: Array = b.u[i]
		var far: bool = Vector2(u[0] - v[0], u[1] - v[1]).length() > 2.5 # a teleport: do not slide across it
		out.u.append({"x": u[0] if far else lerpf(u[0], v[0], k), "y": u[1] if far else lerpf(u[1], v[1], k), "hp": v[2], "face": lerp_angle(u[3], v[3], k), "fl": int(v[4]) | (Sim.VAULT if u[7] and int(v[4]) & Sim.ALIVE else 0), "st": v[5], "cd": v[6], "vt": lerpf(u[7], v[7] if v[7] else (1.0 if u[7] else 0.0), k), "lock": int(v[8]), "max": roster[i].max})
	for p in b.p:
		var o: Array = old.get(int(p[0]), p)
		out.p.append({"id": int(p[0]), "k": p[1], "x": lerpf(o[2], p[2], k), "y": lerpf(o[3], p[3], k), "a": lerp_angle(o[4], p[4], k), "team": side(int(p[5])), "rr": lerpf(o[6], p[6], k)})
	for l in b.l: out.l.append({"id": int(l[0]), "x": l[1], "y": l[2], "team": side(int(l[3])), "by": int(l[4])})
	for p in b.f: out.f.append({"id": int(p[0]), "k": p[1], "x": p[2], "y": p[3], "team": side(int(p[4])), "t": p[5] - (b.k - out.k), "d": p[6], "x0": p[7], "y0": p[8]})
	for p in b.m:
		var o: Array = was.get(int(p[0]), p)
		if Vector2(o[2] - p[2], o[3] - p[3]).length() > 2.5: o = p
		out.m.append({"id": int(p[0]), "k": int(p[1]), "x": lerpf(o[2], p[2], k), "y": lerpf(o[3], p[3], k), "team": side(int(p[4])), "hp": p[5], "by": int(p[6])})
	return out

func _process(dt: float) -> void:
	dt = min(dt, 0.1)
	poll()
	if local != null and screen == "play": step_local(dt)
	step_net(dt)
	if screen != "play" or latest.is_empty(): world.idle(dt); return
	var s := between(now(), dt)
	if s.is_empty(): world.idle(dt); return
	lock = -1
	if pred != null:
		# Your own fighter comes from the prediction: glide between its 30 steps a second and melt away any correction.
		var g := ghost.units[me]
		var u: Dictionary = s.u[me]
		var q := clampf((net_acc if ws else local.acc) / Sim.DT, 0, 1)
		var row := ghost.row(g)
		var e := exp(-dt * 14)
		if now() < trust: pass
		elif Vector2(pred.ex, pred.ey).length() > 2.5: glide += Vector2(pred.ex, pred.ey); pred.ex = 0.0; pred.ey = 0.0 # it never happened: go back, smoothly for the camera
		else: pred.ex *= e; pred.ey *= e
		u.x = lerpf(pred.px, pred.x, q) + pred.ex; u.y = lerpf(pred.py, pred.y, q) + pred.ey
		u.face = lerp_angle(pred.pface, pred.face, q); u.fl = row[4] | Sim.ALIVE; u.st = row[5]; u.cd = g.cd.map(func(c): return maxf(0.0, c - q * Sim.DT))
		u.vt = lerpf(pred.pvt, pred.vt if pred.vt > 0 else (1.0 if pred.pvt > 0 else 0.0), q)
		if pred.pvt > 0: u.fl |= Sim.VAULT # still coming down until this step is drawn
		if hold != null and not hold.up: lock = row[8]
		var o: Array = latest.u[me]
		for p in s.m: # your sea creatures keep up with you, not with the server's older picture of you
			if p.by == me and Vector2(u.x - o[0], u.y - o[1]).length() < 30 and Vector2(p.x - o[0], p.y - o[1]).length() < 2.5: p.x += u.x - o[0]; p.y += u.y - o[1]
	view = s
	var own: bool = me >= 0 and (s.u[me].fl & Sim.ALIVE) != 0
	var focus: Dictionary = {}
	if own: focus = s.u[me]
	else:
		var team: int = roster[me].team if me >= 0 else -1
		var l := []
		for i in s.u.size():
			if s.u[i].fl & Sim.ALIVE and roster[i].team == team: l.append(s.u[i])
		if l.is_empty(): l = s.u.filter(func(u): return u.fl & Sim.ALIVE)
		if l.size(): focus = l[watch % l.size()]
	# The camera sets off gently, sweeps after you and settles, all in about a third of a second.
	var w := 15.0
	var c := glide_v + glide * w
	glide_v = (glide_v - c * w * dt) * exp(-w * dt); glide = (glide + c * dt) * exp(-w * dt)
	world.frame(s, dt, focus, own)
	hover = pick() if own and not paused else -1
	Cursor.show("arrow" if paused or not own else ("locked" if lock >= 0 else ("enemy" if hover >= 0 else "arrow")))
	hud.frame(s, dt, own)
