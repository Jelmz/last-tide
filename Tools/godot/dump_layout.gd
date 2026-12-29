extends SceneTree
# Reads the finished island out of the running Godot game: every model, plant, light and clump of leaves, where it stands.
# godot --path GAME -s dump_layout.gd -- OUT.json      (writes nothing into the game)
var m
var t := 0
func r(v: float) -> float: return snappedf(v, 0.0001)
func xf(a: Transform3D) -> Array: return [r(a.basis.x.x), r(a.basis.x.y), r(a.basis.x.z), r(a.basis.y.x), r(a.basis.y.y), r(a.basis.y.z), r(a.basis.z.x), r(a.basis.z.y), r(a.basis.z.z), r(a.origin.x), r(a.origin.y), r(a.origin.z)]
func called(q: Mesh, n: Node) -> String: return (q.resource_name if q.resource_name != "" else String(n.name)) + "|" + q.resource_path.get_file()
func _initialize() -> void: m = load("res://core/main.tscn").instantiate(); root.disable_3d = true; root.add_child.call_deferred(m)
func _process(_d: float) -> bool:
	t += 1
	if t < 6: return false
	var w = m.world; var out := {"models": {}, "lights": [], "clumps": [], "skipped": {}}
	for l in w.find_children("*", "OmniLight3D", true, false):
		if l == w.hero_light: continue
		out.lights.append({"at": [r(l.global_position.x), r(l.global_position.y), r(l.global_position.z)], "color": l.light_color.to_html(false), "energy": r(l.light_energy), "range": r(l.omni_range), "street": l.has_meta("street")})
	for n in w.find_children("*", "MultiMeshInstance3D", true, false):
		var mm: MultiMesh = n.multimesh; var k := called(mm.mesh, n)
		if mm.instance_count == 4500: # a tree's leaves: 15 clumps of 300
			for c in 15:
				var mid := Vector3.ZERO; for i in 300: mid += mm.get_instance_transform(c * 300 + i).origin / 300.0
				var far := 0.0; for i in 300: far += (mm.get_instance_transform(c * 300 + i).origin - mid).length() / 300.0
				out.clumps.append([r(mid.x), r(mid.y), r(mid.z), r(far)])
			continue
		var list := []
		for i in mm.instance_count: list.append(xf(n.global_transform * mm.get_instance_transform(i)))
		var mat := ""; if n.material_override and n.material_override is ShaderMaterial: mat = n.material_override.shader.resource_path.get_file()
		if not out.models.has(k): out.models[k] = {"many": true, "shader": mat, "tris": mm.mesh.get_faces().size() / 3, "at": []}
		out.models[k].at.append_array(list)
	for n in w.find_children("*", "MeshInstance3D", true, false):
		if n.mesh == null: continue
		var k := called(n.mesh, n)
		if n.mesh is PrimitiveMesh: out.skipped[k + n.mesh.get_class()] = xf(n.global_transform); continue
		var src := ""; var p: Node = n
		while p and p != w and p.scene_file_path == "": p = p.get_parent()
		if p and p != w: src = p.scene_file_path.get_file()
		if not out.models.has(k): out.models[k] = {"many": false, "src": src, "tris": n.mesh.get_faces().size() / 3, "at": []}
		out.models[k].at.append(xf(n.global_transform))
	var f := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE); f.store_string(JSON.stringify(out)); f.close()
	for k in out.models: print("MODEL ", k, " x", out.models[k].at.size(), " tris ", out.models[k].tris, " ", out.models[k].get("src", ""), " ", out.models[k].get("shader", ""))
	print("LIGHTS ", out.lights.size(), " CLUMPS ", out.clumps.size(), " SKIPPED ", out.skipped.keys()); return true
