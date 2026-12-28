extends Control
# Main menu, lobby, the Esc menu, settings and the end-of-match table.
const Sim = preload("res://core/sim.gd")
const Kit = preload("res://ui/kit.gd")
const Prefs = preload("res://ui/prefs.gd")
const CREWS := ["Port crew", "Starboard crew"]
var main
var page: Control
var over: Control # Esc menu, settings or result, on top of whatever is showing
var note_l: Label
var pick_l: Label
var pick_box: VBoxContainer
var class_buttons := {}
var lobby_box: Control
var message := ""

func _ready() -> void:
	Kit.fill(self); mouse_filter = MOUSE_FILTER_IGNORE; theme = Kit.theme()
func note(t: String) -> void:
	message = t
	if note_l and is_instance_valid(note_l): note_l.text = t
func clear_over() -> void:
	if over and is_instance_valid(over): over.queue_free()
	over = null; main.paused = false; main.binding = Callable()
func show_screen(s: String) -> void:
	clear_over()
	if page and is_instance_valid(page): page.queue_free()
	page = null; note_l = null; lobby_box = null
	if s == "menu": _menu()
	elif s == "lobby": page = _panel_page(); lobby_box = Kit.col([], 14); page.add_child(lobby_box)
	if page: page.modulate.a = 0.0; page.create_tween().tween_property(page, "modulate:a", 1.0, 0.18)

func _shade(from: Color, to: Color, dir := Vector2(1, 0)) -> TextureRect:
	var g := Gradient.new(); g.colors = [from, to]
	var t := GradientTexture2D.new(); t.gradient = g; t.fill_from = Vector2.ZERO; t.fill_to = dir
	var r := TextureRect.new(); r.texture = t; r.mouse_filter = MOUSE_FILTER_IGNORE; r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	return r
func _margin(all: float) -> MarginContainer:
	var m := MarginContainer.new(); Kit.fill(m); m.mouse_filter = MOUSE_FILTER_IGNORE
	for s in ["left", "right", "top", "bottom"]: m.add_theme_constant_override("margin_" + s, int(all))
	return m
func _panel_page() -> CenterContainer:
	var c := CenterContainer.new(); Kit.fill(c); add_child(c)
	return c

# ---- Main menu ----
func _menu() -> void:
	page = Control.new(); Kit.fill(page); page.mouse_filter = MOUSE_FILTER_IGNORE; add_child(page)
	var l := _shade(Color(0.04, 0.025, 0.12, 0.86), Color(0.04, 0.025, 0.12, 0)); l.set_anchors_preset(PRESET_LEFT_WIDE); l.anchor_right = 0.42; page.add_child(l)
	var l2 := _shade(Color(0.04, 0.025, 0.12, 0), Color(0.04, 0.025, 0.12, 0.88)); l2.set_anchors_preset(PRESET_RIGHT_WIDE); l2.anchor_left = 0.62; page.add_child(l2)
	var r := _shade(Color(0.04, 0.025, 0.12, 0), Color(0.04, 0.025, 0.12, 0.86)); r.set_anchors_preset(PRESET_FULL_RECT); r.anchor_left = 0.6; page.add_child(r)
	var m := _margin(56); page.add_child(m)
	var name_box := LineEdit.new(); name_box.text = Prefs.d.name; name_box.placeholder_text = "Castaway"; name_box.max_length = 14; name_box.custom_minimum_size.y = 44
	name_box.text_changed.connect(func(t): Prefs.d.name = t; Prefs.save())
	var code := LineEdit.new(); code.placeholder_text = "Room code"; code.max_length = 4; code.custom_minimum_size = Vector2(140, 44)
	var join := func() -> void:
		if code.text.strip_edges().length() == 4: main.connect_to({"mode": "code", "code": code.text.strip_edges().to_upper()})
		else: note("Room codes are four letters.")
	code.text_submitted.connect(func(_t): join.call())
	note_l = Kit.para(message, 18, Color("f0c27a"))
	var gap := Control.new(); gap.size_flags_vertical = SIZE_EXPAND_FILL
	var title := Kit.label("Last Tide", 132, Kit.BONE, true); title.add_theme_color_override("font_shadow_color", Color("d8385c")); title.add_theme_constant_override("shadow_offset_y", 6); title.add_theme_constant_override("shadow_offset_x", 5); title.add_theme_color_override("font_outline_color", Color("140c2c")); title.add_theme_constant_override("outline_size", 16)
	var left := Kit.col([title, Kit.para("Four against four. One life each. The sea takes the rest.", 22), gap, Kit.label("Your name", 16, Kit.DIM), name_box,
		Kit.button("Find a match", main.connect_to.bind({"mode": "quick"}), true), Kit.button("Make a private room", main.connect_to.bind({"mode": "create"})), Kit.row([Kit.grow(code), Kit.button("Join", join)]),
		Kit.button("Practice room", main.start_room), Kit.button("Settings", settings), Kit.button("Exit game", main.quit), note_l], 12)
	left.custom_minimum_size.x = 400
	var mid := Control.new(); mid.size_flags_horizontal = SIZE_EXPAND_FILL; mid.mouse_filter = MOUSE_FILTER_IGNORE
	pick_box = Kit.col([], 10); pick_box.custom_minimum_size.x = 500; pick_box.alignment = BoxContainer.ALIGNMENT_END
	var row := Kit.row([left, mid, pick_box], 20); row.mouse_filter = MOUSE_FILTER_IGNORE; m.add_child(row)
	_picker()
	var b: String = Engine.get_meta("build", "")
	if b != "":
		var v := Kit.label("Build " + b, 15, Kit.DIM); v.set_anchors_and_offsets_preset(PRESET_BOTTOM_RIGHT, PRESET_MODE_MINSIZE, 14); page.add_child(v)
		_look_for_update()
func _picker() -> void:
	for c in pick_box.get_children(): c.queue_free()
	var id: String = Prefs.d.cls
	var c: Dictionary = Sim.CLASSES[id]
	pick_box.add_child(Kit.label(c.name, 58, Kit.BONE, true))
	pick_box.add_child(Kit.para(c.blurb, 20))
	pick_box.add_child(Kit.label("%s. Casts in %d frames." % [c.role, c.frames], 18, Color("d6cfe8")))
	for i in c.skills.size():
		var q: Dictionary = c.skills[i]
		var ic := TextureRect.new(); ic.custom_minimum_size = Vector2(52, 52); ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; ic.size_flags_vertical = SIZE_SHRINK_BEGIN
		var path := "res://art/icons/%s.png" % q.id
		if ResourceLoader.exists(path): ic.texture = load(path)
		pick_box.add_child(Kit.row([ic, Kit.grow(Kit.col([Kit.label("%s   [%s]" % [q.name, Prefs.key_name(Prefs.d.keys["r%d" % i])], 19), Kit.para(q.text, 18, Color("d6cfe8"))], 2))], 12))
	var g := GridContainer.new(); g.columns = 2
	for k in Sim.CLASS_IDS:
		var b := Kit.grow(Kit.button(Sim.CLASSES[k].name, func(): Prefs.d.cls = k; Prefs.save(); main.world.stage(k); _picker())); _face(b, k)
		if k == id: b.add_theme_stylebox_override("normal", Kit.slant(Kit.PICKED, Kit.BRASS, 2))
		g.add_child(b)
	pick_box.add_child(g)

func _face(b: Button, k: String) -> void:
	b.icon = load("res://art/icons/card_%s.png" % k); b.expand_icon = true; b.custom_minimum_size.y = 64; b.alignment = HORIZONTAL_ALIGNMENT_LEFT; b.add_theme_constant_override("icon_max_width", 60)

# A build can come out while you play. Say so here; the launcher fetches it.
func _look_for_update() -> void:
	var h := HTTPRequest.new(); h.timeout = 15; page.add_child(h)
	h.request_completed.connect(func(res, code, _h, body):
		var m = JSON.parse_string(body.get_string_from_utf8()) if res == 0 and code == 200 else null
		if m is Dictionary and str(m.get("build", "")) != Engine.get_meta("build", "") and OS.has_feature("windows"):
			note("A newer build is out."); var b := Kit.button("Restart and update", func(): OS.create_process(OS.get_executable_path(), []); main.quit(), true)
			note_l.get_parent().add_child(b))
	h.request(Engine.get_meta("feed", "") + "manifest.json?t=%d" % Time.get_unix_time_from_system())

# ---- Lobby ----
func lobby(m: Dictionary) -> void:
	if lobby_box == null: return
	for c in lobby_box.get_children(): c.queue_free()
	var host: bool = m.members[0].you
	var mine := ""
	for p in m.members:
		if p.you: mine = p.cls
	if mine != Prefs.d.cls and mine != "": Prefs.d.cls = mine
	var inner := Kit.col([], 16); inner.custom_minimum_size.x = 760
	inner.add_child(Kit.label("Gathering crews" if m.pub else "Room " + m.code, 54, Kit.BONE, true))
	var ready_n: int = m.members.filter(func(p): return p.ready).size()
	var say := ""
	if m.go: say = "Everyone is ready. Starting in %d." % int(m.wait)
	elif not m.able: say = "Without bots, both crews need at least one person."
	elif m.pub: say = "%d of %d ready. Starts when everyone is, or in %d for those who are. Bots take the empty places." % [ready_n, m.members.size(), int(m.wait)]
	else: say = "%d of %d ready. It starts when everyone is.%s" % [ready_n, m.members.size(), " Share the code first." if host else ""]
	inner.add_child(Kit.para(say, 19)); inner.add_child(Kit.para("First crew to win %d rounds takes the match. %s" % [int(m.goal), "Bots fill the empty places." if m.bots else "No bots: only the people here fight."], 17, Kit.DIM))
	var crews := Kit.row([], 18)
	for t in 2:
		var l := Kit.col([Kit.label(CREWS[t], 28, Kit.BONE, true)], 6)
		var list: Array = m.members.filter(func(p): return int(p.team) == t)
		for i in 4:
			if i >= list.size(): l.add_child(Kit.label("Bot" if m.bots else "Open place", 19, Kit.DIM)); continue
			l.add_child(Kit.row([Kit.grow(Kit.label("%s%s, %s" % [list[i].name, " (you)" if list[i].you else "", Sim.CLASSES[list[i].cls].name], 19)), Kit.label("Ready" if list[i].ready else "Not ready", 17, Color("7fe8b0") if list[i].ready else Color("ffab5e"))]))
		var p := PanelContainer.new(); p.add_child(l); crews.add_child(Kit.grow(p))
	inner.add_child(crews)
	var g := Kit.row([])
	for k in Sim.CLASS_IDS:
		var b := Kit.grow(Kit.button(Sim.CLASSES[k].name, func(): Prefs.d.cls = k; Prefs.save(); main.tell({"t": "cls", "cls": k}))); _face(b, k)
		if k == mine: b.add_theme_stylebox_override("normal", Kit.slant(Kit.PICKED, Kit.BRASS, 2))
		g.add_child(b)
	inner.add_child(g)
	var foot := Kit.row([])
	var me_ready: bool = m.members.any(func(p): return p.you and p.ready)
	foot.add_child(Kit.button("Not ready" if me_ready else "Ready", func(): main.tell({"t": "ready", "on": not me_ready}), not me_ready))
	if host and not m.pub: foot.add_child(Kit.button("Bots: on" if m.bots else "Bots: off", func(): main.tell({"t": "bots", "on": not m.bots})))
	foot.add_child(Kit.button("Switch crew", func(): main.tell({"t": "team"})))
	if not m.pub: foot.add_child(Kit.button("Copy the code", func(): DisplayServer.clipboard_set(m.code)))
	foot.add_child(Kit.button("Leave", main.to_menu))
	inner.add_child(foot)
	var pc := PanelContainer.new(); pc.add_child(inner); lobby_box.add_child(pc)

# ---- Esc menu ----
func escape() -> void:
	if over != null: # one step back: settings returns to the Esc menu it came from
		if over.has_meta("back"): (over.get_meta("back") as Callable).call()
		return
	if main.screen == "menu": settings()
	else: pause()
func _overlay(content: Control, back: Callable) -> void:
	if over and is_instance_valid(over): over.queue_free()
	over = ColorRect.new(); over.color = Color(0.04, 0.025, 0.12, 0.68); Kit.fill(over); over.set_meta("back", back)
	var c := CenterContainer.new(); Kit.fill(c); over.add_child(c)
	var p := PanelContainer.new(); p.add_child(content); c.add_child(p); add_child(over)
func pause() -> void:
	main.paused = true; main.drop()
	var b := Kit.col([Kit.label("Last Tide", 54, Kit.BONE, true)], 12); b.custom_minimum_size.x = 340
	if main.ws and main.screen == "play": b.add_child(Kit.para("The match goes on while this is open.", 16, Kit.DIM))
	var res := Kit.button("Resume", clear_over, true); b.add_child(res)
	if main.room and main.screen == "play":
		var g := GridContainer.new(); g.columns = 2; b.add_child(Kit.label("Practise as", 16, Kit.DIM)); b.add_child(g)
		for c in main.Sim.CLASS_IDS: g.add_child(Kit.grow(Kit.button(main.Sim.CLASSES[c].name, func(): Prefs.d.cls = c; Prefs.save(); main.start_room())))
	b.add_child(Kit.button("Settings", settings)); b.add_child(Kit.button("Leave to main menu", main.to_menu)); b.add_child(Kit.button("Exit game", main.quit))
	_overlay(b, clear_over); res.grab_focus()

# ---- Settings ----
func settings(tab := 0) -> void:
	var back: Callable = clear_over if main.screen == "menu" else pause
	main.paused = true; main.drop()
	var tabs := TabContainer.new(); tabs.custom_minimum_size = Vector2(860, 620)
	for t in [["Graphics", _graphics()], ["Keys", _keys()], ["Sound", _sound()], ["Game", _game()]]:
		var sc := ScrollContainer.new(); sc.name = t[0]; sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED; sc.add_child(Kit.grow(t[1])); tabs.add_child(sc)
	tabs.current_tab = tab; tabs.set_meta("tabs", true)
	_overlay(Kit.col([Kit.label("Settings", 46, Kit.BONE, true), tabs, Kit.row([Kit.button("Done", func(): Prefs.save(); back.call(), true)])], 12), func(): Prefs.save(); back.call())
func _reopen(tab: int) -> void: Prefs.save(); main.apply_settings(); settings(tab)
func _line(text: String, c: Control) -> HBoxContainer:
	c.custom_minimum_size.x = 380; return Kit.row([Kit.grow(Kit.label(text, 19)), c])
func _choice(labels: Array, at: int, on: Callable) -> OptionButton:
	var o := OptionButton.new(); o.custom_minimum_size.y = 42
	for l in labels: o.add_item(l)
	o.select(at); o.item_selected.connect(on); return o
func _slide(v: float, lo: float, hi: float, on: Callable) -> Control:
	var h := HSlider.new(); h.min_value = lo; h.max_value = hi; h.step = 0.05; h.value = v; h.custom_minimum_size.y = 42; Kit.grow(h)
	var l := Kit.label("%d%%" % roundi(v * 100), 18); l.custom_minimum_size.x = 60
	h.value_changed.connect(func(x): l.text = "%d%%" % roundi(x * 100); on.call(x)); h.drag_ended.connect(func(_c): Prefs.save())
	return Kit.row([h, l])
func _graphics() -> Control:
	var names: Array = Prefs.PRESETS.keys()
	var v := Kit.col([
		_line("Window", _choice(["Fullscreen", "Borderless fullscreen", "Window"], Prefs.d.window, func(i): Prefs.d.window = i; Prefs.apply_window(get_window()); Prefs.save())),
		_line("Vertical sync", _choice(["Off", "On", "Adaptive"], Prefs.d.vsync, func(i): Prefs.d.vsync = i; Prefs.apply_vsync(); Prefs.save())),
		_line("Frame rate limit", _choice(["None", "60", "120", "144", "165", "240"], max(0, [0, 60, 120, 144, 165, 240].find(Prefs.d.max_fps)), func(i): Prefs.d.max_fps = [0, 60, 120, 144, 165, 240][i]; Prefs.apply_vsync(); Prefs.save())),
		_line("Brightness", _slide(Prefs.d.bright, 0.6, 1.6, func(x): Prefs.d.bright = x; main.world.apply_brightness())),
		_line("Quality", _choice(names + ["Custom"], names.find(Prefs.d.preset) if Prefs.d.preset in names else names.size(), func(i):
			if i < names.size(): Prefs.d.preset = names[i]; Prefs.d.gfx = Prefs.PRESETS[names[i]].duplicate()
			else: Prefs.d.preset = "Custom"
			_reopen(0))), HSeparator.new()], 8)
	for g in Prefs.GFX:
		v.add_child(_line(g[1], _choice(g[3], max(0, g[2].find(Prefs.d.gfx[g[0]])), func(i): Prefs.d.gfx[g[0]] = g[2][i]; Prefs.d.preset = "Custom"; _reopen(0))))
	return v
func _keys() -> Control:
	var v := Kit.col([Kit.para("Click a key, then press the new key or mouse button. Esc clears it. The left and right skills are the two you have ready: these keys choose which.", 17, Kit.DIM)], 6)
	for a in Prefs.ACTIONS:
		var b := Button.new(); b.text = Prefs.key_name(Prefs.d.keys[a[0]]); b.custom_minimum_size.y = 40
		b.pressed.connect(func():
			b.text = "Press a key"; b.release_focus(); over.mouse_filter = MOUSE_FILTER_STOP
			var cover := Control.new(); Kit.fill(cover); over.add_child(cover) # catches the next click wherever it lands
			cover.gui_input.connect(func(e):
				if e is InputEventMouseButton and e.pressed: cover.accept_event(); _bound(a[0], Prefs.bind_of(e)))
			main.binding = func(k): _bound(a[0], k))
		v.add_child(_line(a[1], b))
	v.add_child(Kit.button("Put every key back", func(): Prefs.d.keys = Prefs.defaults().keys; _reopen(1)))
	return v
func _bound(action: String, k: String) -> void:
	main.binding = Callable()
	if k != "":
		for q in Prefs.d.keys: # one job per key
			if Prefs.d.keys[q] == k: Prefs.d.keys[q] = ""
	Prefs.d.keys[action] = k
	_reopen(1)
func _sound() -> Control:
	return Kit.col([
		_line("Sound", _choice(["On", "Off"], int(Prefs.d.mute), func(i): Prefs.d.mute = i == 1; main.sound.apply(); Prefs.save())),
		_line("Master volume", _slide(Prefs.d.master, 0, 1, func(x): Prefs.d.master = x; main.sound.apply())),
		_line("Menu music", _slide(Prefs.d.music, 0, 1, func(x): Prefs.d.music = x; main.sound.apply())),
		_line("Effects", _slide(Prefs.d.sfx, 0, 1, func(x): Prefs.d.sfx = x; main.sound.apply()))], 8)
func _game() -> Control:
	var srv := LineEdit.new(); srv.text = Prefs.d.server; srv.custom_minimum_size.y = 42; srv.text_changed.connect(func(t): Prefs.d.server = t if t.strip_edges() != "" else Prefs.SERVER)
	return Kit.col([
		_line("Keep the cursor inside the game", _choice(["On", "Off"], int(not Prefs.d.lock_cursor), func(i): Prefs.d.lock_cursor = i == 0; main.confine(); Prefs.save())),
		_line("Screen shake", _choice(["On", "Off"], int(not Prefs.d.shake), func(i): Prefs.d.shake = i == 0; Prefs.save())),
		_line("Show frame rate", _choice(["On", "Off"], int(not Prefs.d.fps), func(i): Prefs.d.fps = i == 0; Prefs.save())),
		_line("Interface size", _slide(Prefs.d.ui_scale, 0.7, 1.4, func(x): Prefs.d.ui_scale = x)),
		_line("Game server", srv),
		Kit.para("Leave the server as it is to play with everyone. To host a match on your own network, run the server there and put its address here, such as http://192.168.1.20:3000.", 16, Kit.DIM)], 8)

# ---- End of a match ----
func result(winner: int, stats: Array) -> void:
	var r: Array = main.roster
	var mine: int = r[main.me].team if main.me >= 0 else -1
	var g := GridContainer.new(); g.columns = 4; g.add_theme_constant_override("h_separation", 34)
	for h in ["Fighter", "Class", "Kills", "Damage"]: g.add_child(Kit.label(h, 16, Kit.DIM))
	var order := range(r.size()); order.sort_custom(func(a, b): return stats[a].dealt > stats[b].dealt)
	for i in order:
		for t in [r[i].name, Sim.CLASSES[r[i].cls].name, str(int(stats[i].kills)), str(int(stats[i].dealt))]: g.add_child(Kit.label(t, 19, main.hud.col_of(i)))
	var v := Kit.col([Kit.label("The sea takes everyone" if winner < 0 else CREWS[winner] + " wins" if mine < 0 else "Your crew wins the match" if winner == mine else "Your crew is lost", 56, Kit.BONE, true), Kit.label("%d – %d" % [main.wins[maxi(mine, 0)], main.wins[1 - maxi(mine, 0)]], 34, Kit.BONE, true), Kit.para("Kills and damage in the last round", 16, Kit.DIM), g], 16)
	if main.ws: v.add_child(Kit.para("Back to the lobby in a few seconds.", 17, Kit.DIM)); v.add_child(Kit.row([Kit.button("Leave room", main.to_menu)]))
	else: v.add_child(Kit.row([Kit.button("Fight again", main.start_local, true), Kit.button("Back to menu", main.to_menu)]))
	_overlay(v, pause if main.ws else main.to_menu)
	main.paused = false
