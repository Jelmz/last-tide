extends SceneTree
# Photographs the game's own models for the skill bar, the app icon and the class cards. godto --path . -s tools/icons.gd -- OUT_DIR
const Mats = preload("res://core/mats.gd")
const L := [["tele", "lamp", "tele@0.16", 2.2, 1.0], ["whirl", "mill", "whirl@0.1", 2.4, 1.0], ["vault", "mill", "vault@0.25", 2.2, 1.25], ["slice", "mill", "slice@0.28", 2.2, 1.3], ["lamp", "trap", "idle@0", 1.9, 0.7], ["puddle", "", "pool", 3.0, 0.0], ["spout", "", "spout", 6.0, 2.2], ["storm", "sea", "cast2@0.2", 4.6, 1.0], ["levi", "levi", "bite@0.06", 3.4, 3.3], ["geyser", "", "geyser", 7.0, 3.0], ["bomb", "", "bomb", 1.8, 0.0], ["tusk", "", "tusk", 1.9, 0.1], ["wave", "", "wave", 3.0, 0.3], ["ammo", "", "ammo", 2.0, 0.0], ["app", "levi", "bite@0.06", 2.7, 3.3], ["card_mill", "mill", "idle@0.5", 1.5, 1.5], ["card_lamp", "lamp", "idle@0.5", 1.5, 1.5], ["card_sea", "sea", "idle@0.5", 1.5, 1.45], ["card_fossil", "fossil", "idle@0.5", 1.5, 1.45]]
var i := -1
var w := 0
var n: Node3D
var cam := Camera3D.new()
var fxs
func _initialize() -> void:
	root.size = Vector2i(320, 320)
	var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.012, 0.016, 0.022); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.45, 0.6, 0.8); e.ambient_light_energy = 0.7; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 2.2; e.glow_enabled = true; e.glow_intensity = 0.9; e.adjustment_enabled = true; e.adjustment_contrast = 1.15
	var we := WorldEnvironment.new(); we.environment = e; root.add_child(we)
	for q in [[Vector3(3, 4, 4), Color(1, 0.78, 0.52), 3.2], [Vector3(-5, 3, -4), Color(0.5, 0.75, 1), 4.5], [Vector3(4, 1, -4), Color(0.4, 0.6, 1), 1.6]]: var l := DirectionalLight3D.new(); l.look_at_from_position(q[0], Vector3.ZERO); l.light_color = q[1]; l.light_energy = q[2]; root.add_child(l)
	cam.fov = 28; root.add_child(cam); cam.make_current()
func mi(m: Mesh, mat: Material = null) -> MeshInstance3D: var q := MeshInstance3D.new(); q.mesh = m; q.material_override = mat; n.add_child(q); return q
func _process(_d: float) -> bool:
	w -= 1
	if w > 0: return false
	if i >= 0:
		var im := root.get_texture().get_image(); im.resize(256 if L[i][0] in ["app"] else 160, 256 if L[i][0] in ["app"] else 160, Image.INTERPOLATE_LANCZOS); im.save_png(OS.get_cmdline_user_args()[0] + "/" + L[i][0] + ".png")
	i += 1; w = 4
	if i >= L.size(): return true
	if n: n.queue_free()
	n = Node3D.new(); root.add_child(n)
	var q: Array = L[i]
	var d: float = q[3] / tan(deg_to_rad(14)) / 2
	if q[1] != "":
		var f: Node3D = load("res://art/models/%s.glb" % q[1]).instantiate(); n.add_child(f)
		for m in f.find_children("*", "MeshInstance3D", true, false):
			for s in m.mesh.get_surface_count(): m.set_surface_override_material(s, Mats.wear(m.mesh.surface_get_material(s).resource_name, "f" if q[1] == "sea" else "m"))
			m.set_instance_shader_parameter("team", Color(0.15, 0.45, 1.0))
			if q[0] == "tele": m.set_instance_shader_parameter("gone", 0.42)
		var p: AnimationPlayer = f.find_children("*", "AnimationPlayer", true, false)[0]; p.play(q[2].get_slice("@", 0)); p.seek(float(q[2].get_slice("@", 1)), true); p.pause(); f.rotation.y = 0.5
	var fx = load("res://core/fx.gd").new()
	if q[2] == "pool": var pm := PlaneMesh.new(); pm.size = Vector2(3, 3); mi(pm, fx._mat("pool", 0)).set_instance_shader_parameter("life", 1.0)
	elif q[2] == "spout" or q[0] == "storm":
		for k in (["in", "out"] if q[2] == "spout" else ["storm", "storm2"]): var m := mi(fx.funnel(k), fx._mat("water", 0, {"density": 1.0})); m.scale = Vector3.ONE * (1.0 if q[2] == "spout" else 0.5)
	elif q[2] == "geyser": mi(fx.funnel("geyser"), fx._mat("water", 0, {"swirl": 1.2, "twist": 1.0, "density": 1.4})); var gp := PlaneMesh.new(); gp.size = Vector2(6, 6); mi(gp, fx._mat("basin", 0))
	elif q[2] == "bomb": var sm := SphereMesh.new(); sm.radius = 0.7; sm.height = 1.4; mi(sm, fx._mat("water", 0, {"swirl": 2.0, "twist": 3.0, "density": 2.4})); var co := SphereMesh.new(); co.radius = 0.38; co.height = 0.76; mi(co, fx._bead())
	elif q[2] in ["tusk", "ammo"]: var m := mi(fx._worn("shots")[q[2]]); m.rotation = Vector3(-0.5, 0.9, 0) if q[2] == "tusk" else Vector3(0, 1.2, 0.2)
	elif q[2] == "wave":
		var s: Dictionary = fx._worn("shots")
		for k in 9: var m := mi(s["shard_%d" % (k % 2)]); m.position = Vector3((k - 4) * 0.34, -0.4 - absf(k - 4) * 0.07, 0); m.rotation = Vector3(-0.25, 0, (4 - k) * 0.1); m.scale = Vector3.ONE * 1.5
	fx.free()
	cam.look_at_from_position(Vector3(0, q[4] + d * (0.5 if q[2] in ["pool"] else 0.12), d), Vector3(0, q[4], 0)); return false
