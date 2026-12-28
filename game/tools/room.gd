extends SceneTree
# The practice room, as every class with every skill: the dummy takes it all, never dies, never moves, and the tide stays out.
# godot --headless --fixed-fps 60 --path . -s tools/room.gd
var m
var t := 0
var n := -1
var bad := 0
var at := Vector2.ZERO
var dealt := {}
var over := 0.0 # how high the blade goes, and how far in front it is as the blow lands
var ahead := -9.0
func ok(what: String, v: bool) -> void:
	print("ok - " if v else "FAILED - ", what)
	if not v: bad += 1
func _initialize() -> void: m = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(m)
func _process(_d: float) -> bool:
	t += 1
	if t < 3: return false
	if n < 0 or t > 800:
		if n >= 0:
			var d = m.local.m.units[1]; var c: String = m.roster[0].cls
			ok("%s: skills that hurt it %s, %d damage" % [c, dealt.keys(), m.local.m.units[0].dealt], m.local.m.units[0].dealt > 300)
			ok("%s: dummy whole and where it was" % c, d.alive and d.hp == d.max and Vector2(d.x, d.y).distance_to(at) < 0.01)
			if c == "mill": ok("mill: the swing goes over the head and down in front (%.1f, %.1f)" % [over, ahead], over > 3.0 and ahead > 1.8)
			ok("%s: damage is counted" % c, not m.hud.tally.is_empty())
			m.local.m.t = 900.0; for i in 40: m.local.m.step()
			ok("%s: no tide, no end" % c, not m.local.m.over and not m.local.m.units[0].wet and m.local.m.units[0].alive)
		n += 1
		if n > 3:
			m.start_local(); ok("a real match gets its tide back", m.Sim.TIDE.start < 1000 and not m.room and m.roster.size() == 8)
			print("room: ", bad, " failed"); return true
		load("res://ui/prefs.gd").d.cls = ["mill", "lamp", "sea", "fossil"][n]; m.start_room(); t = 3; dealt = {}
		at = Vector2(m.local.m.units[1].x, m.local.m.units[1].y); return false
	var sk: int = (t / 150) % m.my_skills().size()
	if n == 0 and t % 150 == 1 and m.pred: var u = m.local.m.units[0]; u.vault = null; u.whirl = null; u.x = at.x - 2.0; u.y = at.y # the blade is short
	if t % 30 == 0: m.choose("right", sk); m.let_go("right"); m.hold = null; m.start_cast("right"); m.hold.tg = 1
	var f = m.world.fighters[0]
	if n == 0 and f.anim.assigned_animation == "slice":
		var tip: Vector3 = f.skel.get_bone_global_pose(f.tip_bone) * Vector3(0, 0, 2); var when: float = f.anim.current_animation_position
		if when > 0.09 and when < 0.18: over = maxf(over, tip.y)
		if when > 0.19 and when < 0.23: ahead = maxf(ahead, tip.z)
	for e in m.latest.get("ev", []): if e[0] == "hit": dealt[m.my_skills()[sk].id] = true
	return false
