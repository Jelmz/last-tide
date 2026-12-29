extends SceneTree
# Every fighter's movements exactly as the Godot game plays them: jumps evened out, and the Millwright's redrawn swings.
# godot --headless --path GAME -s dump_clips.gd -- OUT.json      (writes nothing into the game)
var t := 0
func _process(_d: float) -> bool:
	t += 1
	if t < 2: return false
	var F = load("res://core/fighter.gd"); var out := {}
	for c in ["mill", "lamp", "sea", "fossil"]:
		var f = F.new(); root.add_child(f); f.setup(c, false, false, null); out[c] = {}
		for n in f.anim.get_animation_list():
			var a: Animation = f.anim.get_animation(n); var tr := []; var N := int(round(a.length * 60)) + 1
			for i in a.get_track_count():
				var b := String(a.track_get_path(i).get_concatenated_subnames()); var ty := a.track_get_type(i); var v := []
				if b == "" or not ty in [Animation.TYPE_ROTATION_3D, Animation.TYPE_POSITION_3D, Animation.TYPE_SCALE_3D]: print("LEFT OUT ", c, " ", n, " ", a.track_get_path(i)); continue
				for k in N:
					var s := minf(k / 60.0, a.length)
					match ty:
						Animation.TYPE_ROTATION_3D: var q := a.rotation_track_interpolate(i, s); v.append_array([q.x, q.y, q.z, q.w])
						Animation.TYPE_POSITION_3D: var p := a.position_track_interpolate(i, s); v.append_array([p.x, p.y, p.z])
						_: var p := a.scale_track_interpolate(i, s); v.append_array([p.x, p.y, p.z])
				tr.append([b, {Animation.TYPE_ROTATION_3D: "rotation", Animation.TYPE_POSITION_3D: "translation", Animation.TYPE_SCALE_3D: "scale"}[ty], v])
			out[c][n] = {"len": a.length, "n": N, "tracks": tr}
		print(c, " ", out[c].keys())
	var g := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE); g.store_string(JSON.stringify(out, "", true, true)); g.close(); return true
