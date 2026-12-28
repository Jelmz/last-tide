extends SceneTree
# Films every skill for the main menu, in the practice room, by the game's own rules. Run tools/clips.sh, which also makes the videos.
# godot --path . --resolution 1280x720 --fixed-fps 30 -s tools/clips.gd -- OUT_DIR [cls_skill ...]
const PRE := 20 # frames before the camera rolls
var out := ""
var Q := "Medium"
var todo := []
var m
var t := 0
var roll := -1
var sc := {}
var F := Vector2.ZERO
# Places are in metres on the picture: right, then down, from its middle. do: [second, skill, place, on the dummy]. The hand rests at the last place given.
const TELE := {"wide": 15.0, "secs": 2.3, "me": [-4.6, 1.0], "foe": [0.0, -0.6], "do": [[0.2, "tele", [4.2, 1.4]], [0.9, "tele", [1.4, -2.6]], [1.6, "tele", [-4.6, 1.0]]]}
const SCENES := {
	"mill_tele": TELE, "lamp_tele": TELE, "sea_tele": TELE, "fossil_tele": TELE,
	"mill_whirl": {"wide": 12.5, "secs": 2.6, "me": [-4.4, 1.2], "foe": [0.6, -0.2], "spin": [0.2, 2.2]},
	"mill_vault": {"wide": 15.0, "secs": 2.7, "me": [-5.0, 1.4], "foe": [2.4, -0.4], "do": [[0.2, "vault", [1.5, 0.3]], [1.35, "vault", [2.4, -0.4]], [1.65, "vault", [2.4, -0.4]], [1.95, "", [2.4, -0.4]]]},
	"mill_slice": {"wide": 10.0, "secs": 1.8, "me": [-1.4, 0.5], "foe": [0.9, -0.3], "do": [[0.2, "slice", [0.9, -0.3], true], [0.5, "slice", [0.9, -0.3], true], [0.8, "slice", [0.9, -0.3], true], [1.0, "slice", [0.9, -0.3], true]]},
	"lamp_lamp": {"wide": 12.5, "secs": 3.0, "me": [-4.0, 1.2], "foe": [1.4, -0.4], "do": [[0.15, "lamp", [-0.4, -1.8]], [0.5, "lamp", [3.4, -1.6]], [0.85, "lamp", [3.0, 1.6]], [1.2, "lamp", [-0.4, 1.8]]]},
	"lamp_puddle": {"wide": 13.0, "secs": 1.9, "me": [-4.2, 1.2], "foe": [2.0, -0.4], "do": [[0.2, "puddle", [2.0, -0.4], true]]},
	"lamp_bomb": {"wide": 13.0, "secs": 2.0, "me": [-4.2, 1.6], "foe": [2.0, 0.6], "do": [[0.2, "bomb", [2.0, 0.6], true]]},
	"sea_spout": {"wide": 13.5, "secs": 3.2, "me": [-4.6, 0.8], "foe": [0.4, -0.8], "do": [[0.2, "tele", [0.4, -0.8], true], [0.75, "spout", [0.4, 2.0]], [1.3, "spout", [0.4, 2.0]]]},
	"sea_storm": {"wide": 12.5, "secs": 2.8, "me": [-0.8, 0.4], "foe": [1.4, -0.4], "do": [[0.2, "storm", [1.4, -0.4]]]},
	"sea_levi": {"wide": 15.0, "secs": 3.4, "me": [-4.8, 1.2], "foe": [2.4, 0.4], "do": [[0.2, "levi", [2.4, 0.4]], [1.1, "tele", [0.8, 1.2]]]},
	"sea_geyser": {"wide": 13.0, "secs": 2.2, "me": [-4.2, 1.6], "foe": [2.0, 0.8], "do": [[0.2, "geyser", [2.0, 0.8], true]]},
	"fossil_tusk": {"wide": 16.0, "secs": 1.7, "me": [-6.2, 1.0], "foe": [2.6, -0.4], "do": [[0.2, "tusk", [2.6, -0.4], true], [0.5, "tusk", [2.6, -0.4], true]]},
	"fossil_wave": {"wide": 15.0, "secs": 2.3, "me": [-5.2, 1.0], "foe": [1.6, -0.2], "do": [[0.2, "wave", [1.6, -0.2], true]]},
	"fossil_ammo": {"wide": 14.0, "secs": 2.0, "me": [-4.8, 1.0], "foe": [2.4, -0.4], "do": [[0.2, "ammo", [2.4, -0.4], true]]},
}
# The game, played by the script above, on the film's own clock.
class Actor extends "res://core/main.gd":
	var says := {}
	func read_input() -> Dictionary: return says.duplicate()
class Lens extends Node: # after everybody else has moved
	var film
	func _process(_d: float) -> void: film.shoot()

func g(p: Array) -> Vector2: return F + Vector2(0.70711, -0.70711) * p[0] + Vector2(0.70711, 0.70711) * p[1] * 1.3
func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); out = a[0]
	for s in a.slice(1):
		if s.begins_with("quality="): Q = s.substr(8)
		else: todo.append(s)
	if todo.is_empty(): todo = SCENES.keys()
	m = load("res://core/main.tscn").instantiate(); m.set_script(Actor); m.says = {"ax": 0.0, "ay": 0.0, "b": 0, "n": 0, "sk": 0, "tg": -1}
	root.disable_3d = true; root.add_child.call_deferred(m); var l := Lens.new(); l.film = self; l.process_priority = 1000; root.add_child.call_deferred(l)
func _process(_d: float) -> bool:
	t += 1; m.film += 1.0 / 30
	if t == 2: var P = load("res://ui/prefs.gd"); P.d.preset = Q; P.d.gfx = P.PRESETS[Q].duplicate(); P.d.shake = false; m.apply_settings()
	if t < 3: return false
	if roll >= int(sc.get("secs", 0.0) * 30):
		if todo.is_empty(): return true
		sc = SCENES[todo[0]]; roll = -PRE - 1; load("res://ui/prefs.gd").d.cls = todo[0].get_slice("_", 0); seed(7); m.start_room(); m.hud.modulate.a = 0.0; m.menu.hide()
		F = Vector2(-1, 1); var u = m.local.m.units
		for q in [[0, sc.me], [1, sc.foe]]: var p := g(q[1]); u[q[0]].x = p.x; u[q[0]].y = p.y
		u[0].face = (g(sc.foe) - g(sc.me)).angle(); aim(sc.foe); m.says.b = 0
	roll += 1
	var s := roll / 30.0; var on := false
	for q in sc.get("do", []):
		if s >= q[0] - 0.001 and s < q[0] + 0.3:
			if s < q[0] + 0.032: m.press += 1; aim(q[2])
			if q[1] == "": continue # only the hand moves
			m.says.sk = m.my_skills().find_custom(func(k): return k.id == q[1]); m.says.tg = 1 if q.size() > 3 else -1; on = true
	if sc.has("spin") and s >= sc.spin[0] and s < sc.spin[1]:
		if s < sc.spin[0] + 0.032: m.press += 1
		on = true; m.says.sk = 1; var k: float = (s - sc.spin[0]) / (sc.spin[1] - sc.spin[0]); aim([-4.4 + 9.0 * k, 1.2 - 2.4 * sin(k * PI)])
	m.says.b = m.Sim.CAST if on else 0; m.says.n = m.press
	root.disable_3d = roll < -2
	return false
func aim(p: Array) -> void: var q := g(p); m.says.ax = q.x; m.says.ay = q.y
func shoot() -> void:
	if sc.is_empty(): return
	var w = m.world; var at := Vector3(F.x, 0.9, F.y); w.cam.fov = 26; w.cam.position = at + w.CAM_DIR * (sc.wide / 2 / 1.7778 / tan(deg_to_rad(13))); w.cam.look_at(at)
	if roll < 0 or todo.is_empty(): return
	var n: int = roll; var who: String = todo[0]
	if n < int(sc.secs * 30): save.call_deferred(who, n)
	if n == int(sc.secs * 30) - 1: todo.pop_front()
func save(who: String, n: int) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s_%03d.png" % [out, who, n])
