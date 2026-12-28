extends SceneTree
# Looks at one fighter: godot --path . -s tools/view.gd -- OUT.png CLASS "anim@time,anim@time" [iso|front|side|back|face]
const Mats = preload("res://core/mats.gd")
var a: PackedStringArray
var t := 0
func _initialize() -> void:
	a = OS.get_cmdline_user_args(); root.size = Vector2i(1500, 900)
	var an: PackedStringArray = a[2].split(","); var how: String = a[3] if a.size() > 3 else "front"
	var w := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.05, 0.06, 0.07); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.5, 0.6, 0.75); e.ambient_light_energy = 0.55; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 1.6; e.ssao_enabled = true; w.environment = e; root.add_child(w)
	var k := DirectionalLight3D.new(); k.light_energy = 2.2; k.light_color = Color(1, 0.9, 0.78); k.look_at_from_position(Vector3(3, 5, 5), Vector3.ZERO); k.shadow_enabled = true; root.add_child(k)
	var b := DirectionalLight3D.new(); b.light_energy = 1.6; b.light_color = Color(0.6, 0.75, 1); b.look_at_from_position(Vector3(-5, 4, -4), Vector3.ZERO); root.add_child(b)
	var pm := PlaneMesh.new(); pm.size = Vector2(60, 60); var g := MeshInstance3D.new(); g.mesh = pm; var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.1, 0.1, 0.11); pm.material = gm; root.add_child(g)
	var gap := 2.0 if how != "face" else 1.15
	if how == "big": gap = 4.2
	for i in an.size():
		var c0: String = a[1]
		if ":" in an[i]: c0 = an[i].get_slice(":", 0); an[i] = an[i].get_slice(":", 1)
		var f: Node3D = load("res://art/models/%s.glb" % c0).instantiate(); root.add_child(f)
		for m in f.find_children("*", "MeshInstance3D", true, false):
			for s in m.mesh.get_surface_count(): m.set_surface_override_material(s, Mats.wear(m.mesh.surface_get_material(s).resource_name, "m" if c0 in ["mill", "lamp", "fossil"] else "f"))
			m.set_instance_shader_parameter("team", Color(0.1, 0.35, 0.95) if i % 2 == 0 else Color(0.9, 0.08, 0.05))
		var p: AnimationPlayer = f.find_children("*", "AnimationPlayer", true, false)[0]; p.play(an[i].get_slice("@", 0)); p.seek(float(an[i].get_slice("@", 1)), true); p.pause()
		f.position.x = (i - (an.size() - 1) / 2.0) * gap; f.rotation.y = {"front": 0.35, "back": PI - 0.4, "side": PI / 2, "iso": 0.6, "face": 0.4, "big": 0.5}[how]
	var c := Camera3D.new(); root.add_child(c); c.fov = 30; c.make_current()
	if how == "iso": c.look_at_from_position(Vector3(0, 6.4, 5.4), Vector3(0, 0.8, 0))
	elif how == "big": c.look_at_from_position(Vector3(0, 4.6, 13.0), Vector3(0, 2.2, 0))
	elif how == "face": c.look_at_from_position(Vector3(0, 1.6, 2.6), Vector3(0, 1.3, 0))
	else: c.look_at_from_position(Vector3(0, 1.3, maxf(4.0, an.size() * 1.75)), Vector3(0, 1.0, 0))
func _process(_d: float) -> bool:
	t += 1
	if t == 5: root.get_texture().get_image().save_png(a[0]); return true
	return false
