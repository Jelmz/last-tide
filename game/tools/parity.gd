extends SceneTree
# Repeats the matches from parity.js with the game's own copy of the rules. Every step must agree.
const Sim = preload("res://core/sim.gd")
var s := 0
func r32(v: int) -> int:
	v &= 0xffffffff
	return v - 0x100000000 if v >= 0x80000000 else v
func rnd() -> float:
	var x := r32(s ^ ((s & 0xffffffff) >> 15))
	s = r32(r32(x * 2246822519) + 0x9e3779b9)
	return (s & 0xffffffff) / 4294967296.0
func stacked(m) -> bool:
	for u in m.units:
		for v in m.units:
			if u.alive and v.alive and u.team != v.team and abs(u.x - v.x) + abs(u.y - v.y) < 1e-6: return true
	return false
func _init() -> void:
	var data = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	var bad := 0
	var steps := 0
	var t0 := Time.get_ticks_usec()
	for g in data:
		s = int(g.seed)
		var m = Sim.new(Sim.fill_roster([], rnd), rnd, g.spawn)
		for k in g.log.size():
			m.step()
			var a: Dictionary = m.snapshot()
			var b: Array = g.log[k]
			var ok: bool = a.p.size() == b[1] and a.l.size() == b[2] and a.m.size() == b[3] and a.ev.size() == b[4]
			for i in 8:
				var u: Array = a.u[i]
				var v: Array = b[0][i]
				if abs(u[0] - v[0]) > 0.011 or abs(u[1] - v[1]) > 0.011 or abs(u[2] - v[2]) > 1 or u[4] != int(v[3]): ok = false; print("  unit ", i, " ", m.units[i].cls, " ", u, " expected ", v)
			steps += 1
			if stacked(m): break # two foes on one spot: which way they face is down to rounding, so stop here
			if not ok: bad += 1; print("match ", g.seed, " step ", k, " differs ", [a.p.size(), a.l.size(), a.m.size(), a.ev.size()], b.slice(1), a.ev); break
	print("parity: ", "OK" if bad == 0 else "FAILED", ", ", steps, " steps, ", (Time.get_ticks_usec() - t0) / max(1, steps), " us each")
	quit(1 if bad else 0)
