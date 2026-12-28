extends SceneTree
# Two of these play each other through a server, with no picture and real key and mouse events:
#   godot --headless --path . -s tools/net.gd -- http://localhost:3111 FILE host|guest
# The host opens a private room and leaves its code in FILE. Each checks that what it does shows at once, that the server agrees, and that the other is seen.
var m
var a: PackedStringArray
var t0 := 0.0
var said := ""
var st := {"tele": 0, "snaps": 0, "err": 0.0, "cast": 0, "pred_tele": 0, "seen_move": 0.0, "lat": []}
var last_seen := Vector2.INF
var step := 0
var next := 0.0
var started := -1.0
func _initialize() -> void:
	a = OS.get_cmdline_user_args(); m = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(m); t0 = Time.get_ticks_msec() / 1000.0
func key(e: InputEvent, on: bool) -> void: e.pressed = on; root.push_input(e)
func mouse(b: int, on: bool) -> void: var e := InputEventMouseButton.new(); e.button_index = b; e.position = at; e.global_position = at; key(e, on)
func press(k: int, on: bool) -> void: var e := InputEventKey.new(); e.physical_keycode = k; e.keycode = k; key(e, on)
var at := Vector2(900, 300)
func _process(_d: float) -> bool:
	var t := Time.get_ticks_msec() / 1000.0 - t0
	if step == 0 and t > 0.5:
		var P = load("res://ui/prefs.gd"); P.d.server = a[0]; P.d.name = a[2]; P.d.cls = "fossil" if a[2] == "host" else "sea"
		if a[2] == "host": step = 1; m.connect_to({"mode": "create"})
		elif FileAccess.file_exists(a[1]): step = 1; m.connect_to({"mode": "code", "code": FileAccess.get_file_as_string(a[1])})
	if step == 1 and m.screen == "lobby":
		if a[2] == "host":
			if not FileAccess.file_exists(a[1]): var f := FileAccess.open(a[1], FileAccess.WRITE); f.store_string(m.lobby_state.code); f.close(); print("room ", m.lobby_state.code)
			elif t > next and m.lobby_state.members.size() >= 2:
				if a.size() > 3: m.tell({"t": "bots", "on": false})
				m.tell({"t": "ready", "on": true}); step = 2
		elif m.lobby_state.members.any(func(p): return p.ready and not p.you): m.tell({"t": "ready", "on": true}); step = 2
	if m.screen == "play":
		if started < 0: started = t; print(a[2], " in the match as ", m.me, " with ", m.roster.filter(func(r): return not r.get("bot", false)).map(func(r): return r.name))
		if m.latest.has("k") and m.latest.k > 0.2 and m.pred != null and t > next: # teleport about, then throw things
			next = t + 0.5; var n: int = st.cast; st.cast += 1
			at = Vector2(900 if n % 4 < 2 else 380, 300 if n % 2 else 420); var mo := InputEventMouseMotion.new(); mo.position = at; mo.global_position = at; root.push_input(mo)
			press(KEY_Q if n % 3 else KEY_W, true); press(KEY_Q if n % 3 else KEY_W, false)
			mouse(MOUSE_BUTTON_RIGHT, true); create_timer(0.2).timeout.connect(func(): mouse(MOUSE_BUTTON_RIGHT, false))
		if m.pred != null: st.err = max(st.err, Vector2(m.pred.ex, m.pred.ey).length())
		for i in m.roster.size():
			if i != m.me and not m.roster[i].get("bot", false) and m.view.has("u"):
				var p := Vector2(m.view.u[i].x, m.view.u[i].y)
				if last_seen != Vector2.INF: st.seen_move += last_seen.distance_to(p)
				last_seen = p
	if (started >= 0 and t > started + 14) or t > 45 or m.finished:
		print(a[2], " screen=", m.screen, " finished=", m.finished, " casts=", st.cast, " largest correction=%.2f" % st.err, " saw the other move %.0f tiles" % st.seen_move, " ping delay=%.3f" % m.delay, " log=", m.log.size()); return true
	return false
