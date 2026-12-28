extends SceneTree
# The picture behind the launcher and the loading screen: all four fighters on the shore, with the Leviathan out at sea.
#   godot --path . --fixed-fps 60 --resolution 1680x960 -s tools/keyart.gd -- OUT.png
# Only the last frames are drawn; hair and cloth settle on the ones before.
var m
var t := 0
var F := []
const CAST := [["lamp", -1.62, -0.75, 0.42, "idle"], ["mill", -0.55, 0.25, 0.30, "fight"], ["sea", 0.62, 0.05, -0.12, "idle"], ["fossil", 1.72, -0.85, -0.30, "idle"]]
func _initialize() -> void: seed(5); m = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(m)
func _process(_d) -> bool:
	t += 1; root.disable_3d = t < 58
	if t == 2:
		var P = load("res://ui/prefs.gd"); P.d.gfx = P.PRESETS.Ultra.duplicate(); m.apply_settings(); m.to_menu(); m.menu.visible = false; m.set_process(false)
		var w = m.world; var o: Vector3 = w.stage_f.position; w.stage_f.visible = false
		for c in CAST:
			var f = load("res://core/fighter.gd").new(); w.add_child(f); f.setup(c[0], false, false, w); f.ring.visible = false; f.position = o + Vector3(c[1], 0, c[2]); f.rotation.y = c[3]; f.set_meta("p", c[4]); F.append(f)
		var l: Node3D = load("res://art/models/levi.glb").instantiate(); w.add_child(l); l.position = o + Vector3(18.5, 0.0, -42); l.scale = Vector3.ONE * 3.5; l.rotation.y = -0.7
		for q in l.find_children("*", "MeshInstance3D", true, false):
			for s in q.mesh.get_surface_count(): q.set_surface_override_material(s, load("res://core/mats.gd").wear(q.mesh.surface_get_material(s).resource_name))
			q.set_instance_shader_parameter("team", Color("3f8cff"))
	if t > 2:
		for f in F: f.pose(1.0 / 60, 0.0, {"fl": 1})
		var w = m.world; w.weather(1.0 / 60); w.env.tonemap_exposure = 1.0; w.sky.set_shader_parameter("flash", 0.0); w.fx.tick(1.0 / 60)
		var c: Vector3 = w.stage_f.position + Vector3(0.05, 1.35, 0); w.cam.fov = 30; w.cam.position = c + Vector3(0, -0.35, 7.2); w.cam.look_at(c + Vector3(0.45, 0.12, 0))
	if t == 60: root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]); return true
	return false
