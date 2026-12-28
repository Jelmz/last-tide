extends SceneTree
# Plays whole practice matches with no picture, as every class, to shake out script errors. godot --headless --fixed-fps 60 --path . -s tools/soak.gd
var m
var t := 0
var n := 0
var kinds := {}
var wrong := false
var tail := [9, 9, 9, 9, 9, 9, 9, 9]
func _initialize() -> void:
	m = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(m)
func _process(_d: float) -> bool:
	t += 1
	if t < 3: return false
	if m.screen != "play" and n < 4: load("res://ui/prefs.gd").d.cls = ["mill", "lamp", "sea", "fossil"][n]; m.to_menu(); m.start_local(); n += 1; t = 3
	if m.screen == "play" and t > 6:
		var u = m.local.m.units[0] if m.local else null
		if u and u.alive and t % 40 == 0: # a crude player: hold right click with changing skills, towards the nearest foe
			m.choose("right", (t / 40) % m.my_skills().size()); m.let_go("right"); m.hold = null; m.start_cast("right")
		if m.view.has("u"): # the spin is heard exactly while it is seen
			for i in m.view.u.size():
				var spinning: bool = (m.view.u[i].fl & 2) != 0 and (m.view.u[i].fl & 1) != 0
				tail[i] = 0 if spinning else tail[i] + 1 # it may take a tenth of a second to die away
				if m.sound.whirls[i].playing != spinning and (spinning or tail[i] > 7) and not wrong: wrong = true; print("FAILED spin sound: ", "silent while spinning" if spinning else "still playing after the spin")
				if spinning: kinds["spin"] = kinds.get("spin", 0) + 1
		for e in m.latest.get("ev", []): kinds[e[0]] = kinds.get(e[0], 0) + 1
		if m.finished and (n % 2 == 0 or m.round_no > 1) and t > 60: print("match ", n, " over at frame ", t, " ", kinds); kinds = {}; m.to_menu(); return n >= 4
		if t > 9000: print("too long"); return true
	return false
