extends SceneTree
# Where does each hanging thing end up once the physics settles? Prints any that do not hang down.
var fs := []
var t := 0
var w
func _initialize() -> void:
	w = load("res://core/main.tscn").instantiate(); root.add_child.call_deferred(w)
func _process(_d: float) -> bool:
	t += 1
	if t == 3:
		for c in ["mill", "lamp", "sea", "fossil"]: var f = load("res://core/fighter.gd").new(); w.world.add_child(f); f.setup(c, false, false, w.world); fs.append(f)
	if t > 3: for f in fs: f.pose(1.0 / 60, 0, {"fl": 1})
	if t == 120:
		for f in fs:
			var s: SpringBoneSimulator3D = f.skel.find_children("*", "SpringBoneSimulator3D", true, false)[0]
			for i in s.setting_count:
				var a: Transform3D = f.skel.get_bone_global_pose(f.skel.find_bone(s.get_root_bone_name(i))); var b: Transform3D = f.skel.get_bone_global_pose(f.skel.find_bone(s.get_end_bone_name(i)))
				var ra: Vector3 = f.skel.get_bone_global_rest(f.skel.find_bone(s.get_root_bone_name(i))).origin; var rb: Vector3 = f.skel.get_bone_global_rest(f.skel.find_bone(s.get_end_bone_name(i))).origin
				var d := (b.origin - a.origin); print(f.cls, " ", s.get_root_bone_name(i), " parent ", f.skel.get_bone_name(f.skel.get_bone_parent(f.skel.find_bone(s.get_root_bone_name(i)))), " length %.2f rest %.2f down %.2f rest down %.2f at %s" % [d.length(), (rb - ra).length(), -d.normalized().y, -(rb - ra).normalized().y, a.origin.snapped(Vector3.ONE * 0.1)])
		return true
	return false
