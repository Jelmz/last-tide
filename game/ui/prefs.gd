extends RefCounted
# Everything the player can set, saved in one file. The launcher and the game share it.
const PATH := "user://settings.cfg"
const SERVER := "https://last-tide.onrender.com"
const PRESETS := {
	"Low": {"scale": 0.77, "aa": 1, "shadows": 1, "ink": 1, "pbr": 0, "cloth": 1, "mirror": 0, "lights": 0, "fog": 0, "glow": 1, "detail": 0, "tex": 1},
	"Medium": {"scale": 1.0, "aa": 2, "shadows": 2, "ink": 1, "pbr": 1, "cloth": 1, "mirror": 0, "lights": 0, "fog": 0, "glow": 1, "detail": 1, "tex": 2},
	"High": {"scale": 1.0, "aa": 5, "shadows": 3, "ink": 1, "pbr": 1, "cloth": 1, "mirror": 1, "lights": 0, "fog": 1, "glow": 1, "detail": 2, "tex": 3},
	"Ultra": {"scale": 1.0, "aa": 5, "shadows": 4, "ink": 1, "pbr": 1, "cloth": 1, "mirror": 2, "lights": 1, "fog": 2, "glow": 1, "detail": 3, "tex": 3},
}
# Name, the values it can take, and their labels.
const GFX := [
	["scale", "Render resolution", [0.5, 0.59, 0.67, 0.77, 0.9, 1.0], ["50%", "59%", "67%", "77%", "90%", "100%"]],
	["aa", "Anti-aliasing", [0, 1, 2, 5, 3, 4], ["Off", "FXAA", "SMAA", "MSAA 4x and SMAA", "TAA", "FSR 2 upscaling"]],
	["shadows", "Shadows", [0, 1, 2, 3, 4], ["Off", "Low", "Medium", "High", "Ultra, soft with distance"]],
	["pbr", "Surface detail and shine", [0, 1], ["Off", "On"]],
	["mirror", "Reflections in water", [0, 1, 2], ["Sky only", "On", "Full resolution"]],
	["cloth", "Capes and skirts", [0, 1], ["Simple", "Real cloth"]],
	["ink", "Drawn outlines", [0, 1], ["Off", "On"]],
	["lights", "Shadows from lamps", [0, 1, 2], ["Off", "Large lamps", "Everything"]],
	["fog", "Mist", [0, 1, 2], ["Off", "On", "High"]],
	["glow", "Bloom", [0, 1], ["Off", "On"]],
	["detail", "Ground detail", [0, 1, 2, 3], ["Low", "Medium", "High", "Ultra"]],
	["tex", "Texture filtering", [0, 1, 2, 3], ["2x", "4x", "8x", "16x"]],
]
# Action, label, default. Mouse buttons are written m1 to m9, keys by their physical code.
const ACTIONS := [
	["run", "Run", "m1"], ["right", "Use right skill", "m2"], ["left", "Use left skill: hold with Run", "k%d" % KEY_SHIFT], ["left_direct", "Use left skill: single button", ""],
	["r0", "Right skill 1 (Teleport)", "k%d" % KEY_Q], ["r1", "Right skill 2", "k%d" % KEY_W], ["r2", "Right skill 3", "k%d" % KEY_E], ["r3", "Right skill 4", "k%d" % KEY_R], ["r4", "Right skill 5", "k%d" % KEY_A],
	["l0", "Left skill 1 (Teleport)", "k%d" % KEY_1], ["l1", "Left skill 2", "k%d" % KEY_2], ["l2", "Left skill 3", "k%d" % KEY_3], ["l3", "Left skill 4", "k%d" % KEY_4], ["l4", "Left skill 5", "k%d" % KEY_5],
	["mute", "Sound on or off", "k%d" % KEY_M], ["fps", "Show frame rate", "k%d" % KEY_F3],
]
static var d := {}
static func defaults() -> Dictionary:
	var keys := {}
	for a in ACTIONS: keys[a[0]] = a[2]
	return {"name": "", "id": "", "cls": "mill", "slots": {}, "keys": keys, "preset": "High", "gfx": PRESETS.High.duplicate(), "window": 0, "vsync": 1, "max_fps": 0, "bright": 1.0, "lock_cursor": true, "shake": true, "fps": false, "ui_scale": 1.0, "master": 1.0, "music": 1.0, "sfx": 1.0, "mute": false, "server": SERVER}
static func load_all() -> void:
	if not d.is_empty(): return
	d = defaults()
	var c := ConfigFile.new()
	if c.load(PATH) == OK:
		for k in d:
			var v = c.get_value("p", k, d[k])
			if typeof(v) != typeof(d[k]): continue
			if v is Dictionary and k in ["keys", "gfx"]:
				for q in d[k]:
					if v.has(q) and typeof(v[q]) in [typeof(d[k][q]), TYPE_INT, TYPE_FLOAT]: d[k][q] = v[q]
			else: d[k] = v
	if PRESETS.has(d.preset): d.gfx = PRESETS[d.preset].duplicate() # what a preset means can change between builds
	if d.id == "":
		d.id = Marshalls.raw_to_base64(Crypto.new().generate_random_bytes(12)).replace("+", "a").replace("/", "b")
		save()
static func save() -> void:
	var c := ConfigFile.new()
	for k in d: c.set_value("p", k, d[k])
	c.save(PATH)
static func player_name() -> String:
	var n: String = d.name.strip_edges().left(14)
	return n if n != "" else "Castaway"
static func ws_url() -> String: return d.server.strip_edges().trim_suffix("/").replace("https://", "wss://").replace("http://", "ws://")

static func key_name(b: String) -> String:
	if b == "": return "None"
	if b[0] == "m": return {"1": "Left click", "2": "Right click", "3": "Middle click", "4": "Wheel up", "5": "Wheel down", "8": "Mouse 4", "9": "Mouse 5"}.get(b.substr(1), "Mouse " + b.substr(1))
	var code := int(b.substr(1))
	var shown := DisplayServer.keyboard_get_label_from_physical(code) if DisplayServer.get_name() != "headless" else code
	return OS.get_keycode_string(shown if shown else code)
static func bind_of(e: InputEvent) -> String:
	if e is InputEventKey: return "k%d" % (e.physical_keycode if e.physical_keycode else e.keycode)
	if e is InputEventMouseButton: return "m%d" % e.button_index
	return ""

static func apply_window(w: Window) -> void:
	w.mode = [Window.MODE_EXCLUSIVE_FULLSCREEN, Window.MODE_FULLSCREEN, Window.MODE_WINDOWED][d.window]
	if d.window == 2:
		w.borderless = false; w.unresizable = false
		var s := DisplayServer.screen_get_usable_rect(w.current_screen)
		w.size = Vector2i(Vector2(s.size) * 0.8); w.position = s.position + (s.size - w.size) / 2
	apply_vsync()
static func apply_vsync() -> void:
	DisplayServer.window_set_vsync_mode([DisplayServer.VSYNC_DISABLED, DisplayServer.VSYNC_ENABLED, DisplayServer.VSYNC_ADAPTIVE][d.vsync])
	Engine.max_fps = d.max_fps
