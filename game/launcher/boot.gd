extends Control
# The launcher. It always checks GitHub for the newest build and will not start the game without it.
const Kit = preload("res://ui/kit.gd")
const Prefs = preload("res://ui/prefs.gd")
const Cursor = preload("res://ui/cursor.gd")
const LAUNCHER := 2 # raise this when the launcher itself, or the engine, changes: everyone's exe then replaces itself
const FEED := "https://github.com/Jelmz/last-tide/releases/latest/download/"

var feed := FEED
var manifest := {}
var ready_to_play := false
var status: Label
var detail: Label
var bar: ProgressBar
var retry: Button
var online: Label
var play: Array[Button] = []
var code: LineEdit
var http: HTTPRequest
var ping: HTTPRequest
var getting := ""
var done_bytes := 0.0
var all_bytes := 0.0
var speed_t := 0.0
var speed_b := 0.0
var speed := 0.0
var leaves: Leaves
var starting := false

# Leaves drifting across the picture.
class Leaves extends Control:
	var L := []
	const C := [Color("f07a55"), Color("d6425a"), Color("ffb27a")]
	func _ready() -> void:
		mouse_filter = MOUSE_FILTER_IGNORE
		for i in 22: L.append([randf(), randf(), randf_range(0.03, 0.08), randf() * TAU, randf_range(5, 11), C[i % 3]])
	func _process(dt: float) -> void:
		for l in L:
			l[0] -= l[2] * dt * 1.6; l[1] += l[2] * dt; l[3] += dt * (1.0 + l[2] * 12)
			if l[0] < -0.05 or l[1] > 1.05: l[0] = randf_range(0.1, 1.4); l[1] = -0.04
		queue_redraw()
	func _draw() -> void:
		for l in L:
			var p := Vector2(l[0], l[1]) * size + Vector2(0, sin(l[3]) * 8); var a: Vector2 = Vector2.from_angle(l[3] * 0.7) * l[4]; var b: Vector2 = a.orthogonal() * (0.12 + 0.36 * absf(sin(l[3])))
			draw_colored_polygon(PackedVector2Array([p + a, p + b, p - a, p - b]), l[5])

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--feed="): feed = a.substr(7)
	Prefs.load_all()
	DirAccess.make_dir_recursive_absolute("user://builds")
	_sweep()
	theme = Kit.theme(); Kit.fill(self)
	Cursor.fit(DisplayServer.screen_get_size().y)
	_build()
	get_window().title = "Last Tide"
	ping = HTTPRequest.new(); ping.timeout = 90; add_child(ping); ping.request_completed.connect(_on_ping); _ping()
	# Run from the editor or from source: the game is already here.
	if OS.has_feature("editor") and not "--launcher" in OS.get_cmdline_user_args(): _go_ready("Running from source"); return
	check()

func _build() -> void:
	add_child(Kit.key_art()); leaves = Leaves.new(); add_child(Kit.fill(leaves))
	var low := Kit.shade(Color(Kit.INK, 0), Color(Kit.INK, 0.97), true); add_child(Kit.fill(low)); low.anchor_top = 0.42
	var right := Kit.shade(Color(Kit.INK, 0), Color(Kit.INK, 0.92)); add_child(Kit.fill(right)); right.anchor_left = 0.62
	var pad := MarginContainer.new(); add_child(Kit.fill(pad))
	for s in ["left", "right", "top", "bottom"]: pad.add_theme_constant_override("margin_" + s, 36)
	status = Kit.label("Checking for updates", 22); detail = Kit.label("", 16, Kit.DIM)
	bar = ProgressBar.new(); bar.add_theme_stylebox_override("background", Kit.slant(Color("1f1840"), Color("6a5cb0"))); bar.add_theme_stylebox_override("fill", Kit.slant(Kit.BRASS)); bar.show_percentage = false; bar.custom_minimum_size.y = 14; bar.max_value = 1
	retry = Kit.button("Try again", check); retry.hide()
	online = Kit.label("", 16, Kit.DIM)
	var name_box := LineEdit.new(); name_box.placeholder_text = "Castaway"; name_box.max_length = 14; name_box.text = Prefs.d.name; name_box.custom_minimum_size.y = 44
	name_box.text_changed.connect(func(t): Prefs.d.name = t; Prefs.save())
	code = LineEdit.new(); code.placeholder_text = "Room code"; code.max_length = 4; code.custom_minimum_size = Vector2(130, 44)
	code.text_submitted.connect(func(_t): _join())
	play = [Kit.button("Play", start.bind({}), true), Kit.button("Find a match", start.bind({"mode": "quick"})), Kit.button("Make a private room", start.bind({"mode": "create"})), Kit.button("Join", _join)]
	var side := Kit.col([Kit.label("Your name", 16, Kit.DIM), name_box, play[0], play[1], play[2], Kit.row([Kit.grow(code), play[3]]), online], 12)
	side.custom_minimum_size.x = 300; side.alignment = BoxContainer.ALIGNMENT_END
	var foot := Kit.col([Kit.row([Kit.grow(status), retry]), bar, detail], 8); foot.alignment = BoxContainer.ALIGNMENT_END
	var gap := Control.new(); gap.custom_minimum_size.y = 10
	var left := Kit.col([Kit.title(96), Kit.label("Four against four. One life each. The sea takes the rest.", 20), gap, foot], 0); left.alignment = BoxContainer.ALIGNMENT_END
	pad.add_child(Kit.row([Kit.grow(left), side], 48))
	_lock(true)

func _lock(on: bool) -> void:
	for b in play: b.disabled = on
func _say(a: String, b := "") -> void: status.text = a; detail.text = b
func _fail(a: String, b: String) -> void:
	_say(a, b); print(a, ". ", b); retry.show(); bar.value = 0; getting = ""

func _request(url: String, file := "") -> Array:
	http = HTTPRequest.new(); http.use_threads = true; http.download_chunk_size = 262144; http.max_redirects = 8
	if file != "": http.download_file = file
	else: http.timeout = 25
	add_child(http)
	var r := [0, 0, PackedStringArray(), PackedByteArray()]
	if http.request(url, ["User-Agent: LastTide-Launcher"]) == OK: r = await http.request_completed
	var h := http; http = null; h.queue_free()
	return r

func check() -> void:
	retry.hide(); _lock(true); bar.value = 0; ready_to_play = false
	_say("Checking for updates")
	var r: Array = await _request(feed + "manifest.json?t=%d" % Time.get_unix_time_from_system())
	if r[0] != HTTPRequest.RESULT_SUCCESS or r[1] != 200:
		_fail("Could not check for updates", "The game only starts on the latest build. Check your internet connection and try again." if r[1] == 0 else "GitHub answered with an error (%d). Try again in a minute." % r[1]); return
	var m = JSON.parse_string(r[3].get_string_from_utf8())
	if not (m is Dictionary and m.has("files") and m.has("build")): _fail("Could not read the update", "Try again in a minute."); return
	manifest = m
	var self_update: bool = int(m.get("launcher", 1)) > LAUNCHER and OS.has_feature("windows") and not OS.has_feature("editor")
	if self_update:
		if await _fetch(m.exe): _replace_self()
		return
	var want: Array = m.files.filter(func(f): return not _have(f))
	all_bytes = 0; done_bytes = 0
	for f in want: all_bytes += f.size
	for f in want:
		if not await _fetch(f): return
	_sweep(m.files)
	_go_ready("Up to date, build %s" % m.build)

# A file is ours to run only if its contents match what the release says. Names carry the hash, so old builds never collide.
func _path(f: Dictionary) -> String: return "user://builds/%s-%s.%s" % [f.name.get_basename(), f.sha256.left(12), f.name.get_extension()]
func _have(f: Dictionary) -> bool:
	return FileAccess.file_exists(_path(f)) and FileAccess.get_size(_path(f)) == int(f.size)
func _fetch(f: Dictionary) -> bool:
	var part := _path(f) + ".part"
	if all_bytes == 0: all_bytes = f.size
	getting = f.name; speed_b = 0; speed_t = 0; speed = 0
	_say("Downloading the update")
	var r: Array = await _request(feed + f.name + "?b=" + f.sha256.left(12), part)
	getting = ""
	if r[0] != HTTPRequest.RESULT_SUCCESS or r[1] != 200:
		DirAccess.remove_absolute(part); _fail("The download stopped", "Check your connection and disk space, then try again."); return false
	_say("Checking the download"); await get_tree().process_frame; await get_tree().process_frame
	if FileAccess.get_sha256(part) != f.sha256:
		DirAccess.remove_absolute(part); _fail("The download was damaged", "Try again. If a new build is being published right now, wait a minute first."); return false
	if FileAccess.file_exists(_path(f)): DirAccess.remove_absolute(_path(f))
	DirAccess.rename_absolute(part, _path(f))
	done_bytes += f.size
	return true

# Windows lets a running program be renamed but not overwritten: step aside, put the new one in place, restart.
func _replace_self() -> void:
	var exe := OS.get_executable_path()
	var old := exe + ".old"
	if FileAccess.file_exists(old): DirAccess.remove_absolute(old)
	if DirAccess.rename_absolute(exe, old) != OK or DirAccess.copy_absolute(ProjectSettings.globalize_path(_path(manifest.exe)), exe) != OK:
		if FileAccess.file_exists(old) and not FileAccess.file_exists(exe): DirAccess.rename_absolute(old, exe)
		_fail("The launcher could not update itself", "Move LastTide.exe to a folder you can write to, such as your Desktop, or download it again from GitHub."); return
	print("The launcher updated itself")
	var args := PackedStringArray(["--headless"] if DisplayServer.get_name() == "headless" else [])
	args.append("--"); args.append_array(OS.get_cmdline_user_args())
	OS.create_process(exe, args); get_tree().quit()

func _sweep(keep := []) -> void:
	var exe := OS.get_executable_path() + ".old"
	if OS.has_feature("windows") and FileAccess.file_exists(exe): DirAccess.remove_absolute(exe)
	var names := keep.map(func(f): return _path(f).get_file())
	for f in DirAccess.get_files_at("user://builds"):
		if f.ends_with(".part") or (names.size() and not f in names): DirAccess.remove_absolute("user://builds/" + f)

func _go_ready(text: String) -> void:
	ready_to_play = true; bar.value = 1; _say(text); _lock(false); play[0].grab_focus()
	print(text)
	if "--play" in OS.get_cmdline_user_args(): start({}) # for a shortcut that skips the button

func _process(dt: float) -> void:
	if getting == "" or http == null: return
	var got := float(http.get_downloaded_bytes())
	speed_t += dt
	if speed_t >= 0.5: speed = (got - speed_b) / speed_t; speed_b = got; speed_t = 0
	bar.value = (done_bytes + got) / max(1.0, all_bytes)
	detail.text = "%d of %d MB%s" % [(done_bytes + got) / 1e6, all_bytes / 1e6, "  ·  %.1f MB a second" % (speed / 1e6) if speed > 0 else ""]

# The free game server sleeps when nobody plays. Asking after it here wakes it while the update runs.
func _ping() -> void:
	online.text = "Waking the game server"; ping.request(Prefs.d.server.strip_edges().trim_suffix("/") + "/health")
func _on_ping(result: int, status_code: int, _h, body: PackedByteArray) -> void:
	var m = JSON.parse_string(body.get_string_from_utf8()) if result == HTTPRequest.RESULT_SUCCESS and status_code == 200 else null
	online.text = ("Server online, %d playing" % int(m.get("players", 0))) if m is Dictionary else "Game server not answering"
	get_tree().create_timer(20).timeout.connect(_ping)

func _join() -> void:
	if code.text.strip_edges().length() != 4: _say("Room codes are four letters"); return
	start({"mode": "code", "code": code.text.strip_edges().to_upper()})
func start(how: Dictionary) -> void:
	if not ready_to_play or starting: return
	starting = true
	if not manifest.is_empty():
		for f in manifest.files:
			if not ProjectSettings.load_resource_pack(_path(f), true):
				DirAccess.remove_absolute(_path(f)); _fail("The game files are damaged", "Try again to download them afresh."); _lock(true); starting = false; return
	Engine.set_meta("join", how); Engine.set_meta("build", manifest.get("build", "")); Engine.set_meta("feed", feed)
	Prefs.save()
	add_child(Kit.cover("Setting out", "")); await get_tree().process_frame; await get_tree().process_frame # let the picture appear before loading holds everything up
	get_tree().change_scene_to_file("res://core/main.tscn")
