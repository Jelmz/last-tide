extends Node
# Music on the menu, weather in a match, and the noise of the fight placed round you.
const Sim = preload("res://core/sim.gd")
const Prefs = preload("res://ui/prefs.gd")
const MENU_LEVEL := 0.3 # the song is mastered loud
var streams := {}
var voices: Array[AudioStreamPlayer3D] = []
var flat: Array[AudioStreamPlayer] = []
var at := 0
var fat := 0
var song: AudioStreamPlayer
var air: AudioStreamPlayer
var whirls: Array[AudioStreamPlayer3D] = []
var song_want := 0.0
var air_want := 0.0
var in_front := true
var recent := {}
var last_k := 0.0
func _ready() -> void:
	for b in ["Music", "Sfx"]: AudioServer.add_bus(); AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	var lim := AudioEffectHardLimiter.new(); lim.ceiling_db = -0.5; AudioServer.add_bus_effect(0, lim)
	for i in 28: var v := AudioStreamPlayer3D.new(); v.bus = "Sfx"; v.unit_size = 9; v.max_distance = 60; v.panning_strength = 1.4; v.attenuation_filter_cutoff_hz = 20500; add_child(v); voices.append(v)
	for i in 6: var v := AudioStreamPlayer.new(); v.bus = "Sfx"; add_child(v); flat.append(v)
	song = AudioStreamPlayer.new(); song.bus = "Music"; song.stream = get_stream("menu", ".mp3"); song.stream.loop = true; add_child(song)
	for f in ResourceLoader.list_directory("res://art/snd"): # all of them now, not from the disk in the middle of a fight
		if f.ends_with(".ogg"): get_stream(f.get_basename())
	air = AudioStreamPlayer.new(); air.bus = "Sfx"; air.stream = get_stream("ambience"); air.stream.loop = true; add_child(air)
	for i in 8:
		var v := AudioStreamPlayer3D.new(); v.bus = "Sfx"; v.unit_size = 9; v.max_distance = 50; v.stream = get_stream("whirl"); v.stream.loop = true
		v.pitch_scale = 1.0 / Sim.SPIN_EVERY / 3.5 # recorded at 3.5 turns a second
		add_child(v); whirls.append(v)
	song.volume_db = -60; air.volume_db = -60
func get_stream(n: String, ext := ".ogg") -> AudioStream:
	if not streams.has(n): streams[n] = load("res://art/snd/" + n + ext)
	return streams[n]
func apply() -> void:
	var d := Prefs.d
	AudioServer.set_bus_mute(0, d.mute or not in_front); AudioServer.set_bus_volume_db(0, linear_to_db(maxf(0.0001, d.master)))
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Music"), linear_to_db(maxf(0.0001, d.music))); AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Sfx"), linear_to_db(maxf(0.0001, d.sfx)))
func focus(on: bool) -> void: in_front = on; apply()
func music(on: bool) -> void: song_want = MENU_LEVEL if on else 0.0
func ambience(on: bool) -> void: air_want = 0.5 if on else 0.0
func _fade(p: AudioStreamPlayer, want: float, dt: float) -> void:
	var v := move_toward(db_to_linear(p.volume_db), want, dt * 0.45)
	p.volume_db = linear_to_db(maxf(0.0005, v))
	if want > 0 and not p.playing: p.play()
	elif want > 0 and p.stream_paused: p.stream_paused = false
	elif want == 0 and v <= 0.001 and p.playing and not p.stream_paused: p.stream_paused = true # picks up where it left off
func _process(dt: float) -> void:
	_fade(song, song_want, dt); _fade(air, air_want, dt)
	var m = get_parent()
	if m.screen == "play" and m.view.has("k"): # a drowned bell when the water starts to rise
		if last_k < Sim.TIDE.start and m.view.k >= Sim.TIDE.start and m.view.k < Sim.TIDE.start + 2: play("bell", -5)
		last_k = m.view.k
	for i in 8:
		var on: bool = m.screen == "play" and m.view.has("u") and i < m.view.u.size() and (m.view.u[i].fl & Sim.SPIN) != 0 and (m.view.u[i].fl & Sim.ALIVE) != 0
		if on: # kept on separate lines: squeezed onto one, the elif below belongs to the inner if and stops the sound every other frame
			whirls[i].position = _place(m.view.u[i].x, m.view.u[i].y)
			if not whirls[i].playing: whirls[i].volume_db = -14; whirls[i].play()
			whirls[i].volume_db = move_toward(whirls[i].volume_db, 0.0, dt * 280)
		elif whirls[i].playing: # let the last of it die away: cut dead, it clicks
			whirls[i].volume_db -= dt * 380
			if whirls[i].volume_db < -34: whirls[i].stop()
func _place(x: float, y: float) -> Vector3:
	var w = get_parent().world
	return w.cam.global_position + (Vector3(x, 0, y) - w.focus3) * 0.55 - w.cam.global_basis.z * 4.0
func play(n: String, db := 0.0) -> void:
	var v := flat[fat]; fat = (fat + 1) % flat.size(); v.stream = get_stream(n); v.volume_db = db; v.play()
func at_place(n: String, x: float, y: float, db := 0.0, many := 1) -> void:
	var w = get_parent().world
	if Vector2(x - w.focus3.x, y - w.focus3.z).length() > 42: return
	var now := Time.get_ticks_msec()
	if now - recent.get(n, -999) < 28: return # the same sound twice in a breath is only louder, not better
	recent[n] = now
	var v := voices[at]; at = (at + 1) % voices.size()
	v.stream = get_stream(n if many == 1 else "%s_%d" % [n, randi() % many]); v.volume_db = db; v.pitch_scale = randf_range(0.93, 1.07); v.position = _place(x, y); v.play()
func thunder() -> void:
	if get_parent().screen == "play": get_tree().create_timer(randf_range(0.4, 1.6)).timeout.connect(func(): play("thunder_%d" % (randi() % 3), -9))
func event(e: Array, s: Dictionary, _focus: Vector3) -> void:
	match e[0]:
		"hit":
			if e[3] > 12: at_place("hit", e[1], e[2], clampf(e[3] / 30.0 - 7, -7, 2), 3)
		"phit": at_place("hit", e[1], e[2], -9, 3)
		"kill": at_place("kill", e[3], e[4], 3)
		"tele": at_place("tele", e[3], e[4], -5)
		"swell": at_place("splash", e[1], e[2], -13)
		"boom": at_place("boom", e[2], e[3], -1)
		"zap": at_place("zap", e[1], e[2], -7, 2)
		"stun": var u = s.u[int(e[1])]; at_place("stun", u[0], u[1], -4)
		"burst": at_place({"puddle": "puddle", "geyser": "geyser", "bomb": "splash"}[e[1]], e[2], e[3], -3)
		"puff", "block" when get_parent().world.fx.wet_at(e[1], e[2]): at_place("plop", e[1], e[2], -6)
		"puff": at_place("puff", e[1], e[2], -12)
		"block": at_place("block", e[1], e[2], -5)
		"bite": at_place("bite", e[2], e[3], -8)
		"petdead": at_place("kill", e[1], e[2], -5)
		"cast":
			var id: String = Sim.CLASSES[get_parent().roster[int(e[1])].cls].skills[int(e[2])].id; var u = s.u[int(e[1])]
			if id not in ["tele", "whirl", "puddle", "geyser"]: at_place(id, u[0], u[1], -4)
