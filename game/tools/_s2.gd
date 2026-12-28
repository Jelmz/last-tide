extends SceneTree
# Both Millwrights spinning, with an enemy Floodmancer, Lampwright and Sea Channeler casting. Only saved frames are drawn.
const SHOTS := [36, 50]
var m
var t := 0
func _initialize() -> void: root.set_meta("fixed", 1); seed(5); m = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(m)
func _process(_d) -> bool:
	t += 1; root.disable_3d = not (t in SHOTS or t + 1 in SHOTS)
	if t == 2:
		var P = load("res://ui/prefs.gd"); P.d.preset = "High"; P.d.gfx = P.PRESETS.High.duplicate(); P.d.cls = "lamp"; m.apply_settings(); m.start_local(); m.local.m.t = 5.0
	if m.local:
		var M = m.local.m; var pos := {"mill0": [-4, 2], "mill1": [4, 2], "fossil1": [8, -4], "lamp1": [1, -6], "sea1": [-7, -5], "sea0": [-9, 6], "lamp0": [0, 5]}
		for u in M.units:
			u.bot = false; u.hp = u.max; var k := "%s%d" % [u.cls, u.team]
			if t == 3: u.x = 50; u.y = 40 + u.i; if pos.has(k): u.x = pos[k][0]; u.y = pos[k][1]
			if absf(u.x) < 30 and t > 5 and (u.cls == "mill" or u.team == 1): M.set_input(u, {"ax": u.x + 1.0 if u.cls == "mill" else 0.0, "ay": u.y if u.cls == "mill" else 3.0, "b": 2, "n": 1 + int(t > 34), "sk": 1 if t < 34 or u.cls == "mill" else {"fossil": 3, "lamp": 2, "sea": 4}[u.cls], "tg": -1})
	if t in SHOTS: root.get_texture().get_image().save_png("/tmp/claude-0/s/971233067352/scratchpad/v/w%d.png" % t)
	return t > SHOTS[-1]
