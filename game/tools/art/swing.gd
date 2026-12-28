extends SceneTree
# Redraws the Millwright's two great swings over the body and legs of the original clips: the path of the blade is laid down first,
# and both arms are bent to hold it. After changing mill.glb: godot --headless --path . -s tools/art/swing.gd
# Forward is +z, up +y and the fighter's left +x, in metres on the unscaled model.
const F := preload("res://core/fighter.gd")
const OUT := "res://art/models/mill_swings.res"
# when: [here, there]: that moment of the old clip's body. blade: [when, grip, where it points, where its edge looks]; null keeps the old clip's.
const SWINGS := {
	"slice": {"len": 0.6, "when": [[0.0, 0], [0.071, 0.2], [0.122, 0.3], [0.21, 0.41], [0.278, 0.5], [0.36, 0.54], [0.6, 0.8]], "blade": [
		[0.0, null, null, null],
		[0.037, Vector3(-0.30, 1.36, 0.16), Vector3(-0.35, 0.95, 0.05), Vector3(0.1, 0.1, 1)],
		[0.075, Vector3(-0.24, 1.60, 0.02), Vector3(-0.42, 0.60, -0.72), Vector3(0.1, 0.8, 0.6)],
		[0.115, Vector3(-0.24, 1.63, 0.00), Vector3(-0.42, 0.48, -0.80), Vector3(0.1, 0.8, 0.6)],
		[0.159, Vector3(-0.14, 1.66, 0.20), Vector3(-0.22, 0.98, 0.02), Vector3(0.2, 0.0, 1)],
		[0.21, Vector3(0.02, 1.22, 0.50), Vector3(0.12, 0.02, 1.0), Vector3(0.35, -0.95, 0.0)],
		[0.248, Vector3(0.14, 0.98, 0.46), Vector3(0.62, -0.32, 0.72), Vector3(0.6, -0.6, -0.55)],
		[0.299, Vector3(0.24, 0.94, 0.32), Vector3(0.96, -0.24, 0.12), Vector3(0.1, -0.45, -0.9)],
		[0.36, Vector3(0.26, 0.96, 0.28), Vector3(0.98, -0.16, -0.02), Vector3(0.1, -0.45, -0.9)],
		[0.492, Vector3(0.06, 1.10, 0.40), Vector3(0.45, 0.72, 0.55), Vector3(0.6, -0.5, 0.5)],
		[0.6, null, null, null]]},
	"vault": {"len": 0.84, "when": [[0, 0], [0.16, 0.15], [0.46, 0.36], [0.62, 0.5], [0.84, 0.6]], "blade": [
		[0.0, null, null, null],
		[0.14, Vector3(-0.08, 1.52, 0.22), Vector3(-0.22, 0.88, -0.25), Vector3(0.1, 0.4, 0.9)],
		[0.26, Vector3(-0.06, 1.70, 0.0), Vector3(-0.16, 0.42, -0.88), Vector3(0.0, 0.9, 0.42)],
		[0.45, Vector3(-0.04, 1.70, 0.0), Vector3(-0.12, 0.36, -0.92), Vector3(0.0, 0.9, 0.36)],
		[0.535, Vector3(-0.05, 1.66, 0.28), Vector3(-0.04, 1.0, 0.10), Vector3(0.0, 0.0, 1)],
		[0.62, Vector3(0.0, 0.92, 0.60), Vector3(0.04, -0.20, 0.98), Vector3(0.0, -0.98, -0.20)],
		[0.66, Vector3(0.0, 0.86, 0.60), Vector3(0.04, -0.28, 0.96), Vector3(0.0, -0.96, -0.28)],
		[0.72, Vector3(0.0, 0.87, 0.59), Vector3(0.04, -0.27, 0.96), Vector3(0.0, -0.96, -0.27)],
		[0.84, Vector3(0.0, 0.88, 0.57), Vector3(0.05, -0.25, 0.97), Vector3(0.0, -0.97, -0.25)]]},
}
const ARMS := {"R": Vector3(-0.75, -0.62, -0.2), "L": Vector3(0.75, -0.62, -0.2)} # which way the elbows point
var sk: Skeleton3D
func bone(n: String) -> int: return sk.find_bone(n)
func tracks(a: Animation) -> Dictionary:
	var d := {}
	for i in a.get_track_count():
		var k := bone(String(a.track_get_path(i).get_concatenated_subnames()))
		if k < 0: continue
		if not d.has(k): d[k] = [-1, -1]
		if a.track_get_type(i) == Animation.TYPE_ROTATION_3D: d[k][0] = i
		elif a.track_get_type(i) == Animation.TYPE_POSITION_3D: d[k][1] = i
	return d
func pose(a: Animation, tr: Dictionary, t: float) -> Array:
	var g := []; g.resize(sk.get_bone_count())
	for k in g.size():
		var x := sk.get_bone_rest(k)
		if tr.has(k): x = Transform3D(Basis(a.rotation_track_interpolate(tr[k][0], t)) if tr[k][0] >= 0 else x.basis, a.position_track_interpolate(tr[k][1], t) if tr[k][1] >= 0 else x.origin)
		var p := sk.get_bone_parent(k); g[k] = x if p < 0 else g[p] * x
	return g
static func lerp_keys(q: Array, t: float) -> float:
	for i in q.size() - 1: if t <= q[i + 1][0]: return remap(t, q[i][0], q[i + 1][0], q[i][1], q[i + 1][1])
	return q[-1][1]
static func hold(dir: Vector3, edge: Vector3) -> Basis: # the blade runs along its own z, its edge along x
	var z := dir.normalized(); var x := (edge - z * edge.dot(z)).normalized(); return Basis(x, z.cross(x), z)
static func frame(d: Vector3, n: Vector3) -> Basis: var y := d.normalized(); var x := (n - y * n.dot(y)).normalized(); return Basis(x, y, x.cross(y))
func _initialize() -> void:
	var b: Node3D = load("res://art/models/mill.glb").instantiate(); root.add_child(b)
	var an: AnimationPlayer = b.find_children("*", "AnimationPlayer", true, false)[0]; sk = b.find_children("*", "Skeleton3D", true, false)[0]
	var lib := AnimationLibrary.new(); var w := bone("weapon"); var bad := false
	for clip in SWINGS:
		var S: Dictionary = SWINGS[clip]; var old := an.get_animation(clip); var to := tracks(old); var first := pose(old, to, 0.0); var last := pose(old, to, old.length)
		var grip := sk.get_bone_rest(w); var left: Transform3D = first[w].affine_inverse() * first[bone("L_Hand")] # how each hand sits on the handle
		var K := []
		for q in S.blade: K.append([q[0], q[1], hold(q[2], q[3]).get_rotation_quaternion()] if q[1] != null else [q[0], (first if q[0] == 0.0 else last)[w].origin, (first if q[0] == 0.0 else last)[w].basis.get_rotation_quaternion()])
		for i in range(1, K.size()): if K[i][2].dot(K[i - 1][2]) < 0: K[i][2] = -K[i][2]
		var a := Animation.new(); a.length = S.len; var tn := {}
		for i in old.get_track_count():
			var k := bone(String(old.track_get_path(i).get_concatenated_subnames())); var ty := old.track_get_type(i); var j := a.add_track(ty); a.track_set_path(j, old.track_get_path(i)); tn[i] = j
			for f in int(S.len * 60) + 1:
				var t := minf(f / 60.0, S.len); var u := lerp_keys(S.when, t)
				match ty:
					Animation.TYPE_ROTATION_3D: a.rotation_track_insert_key(j, t, old.rotation_track_interpolate(i, u))
					Animation.TYPE_POSITION_3D: a.position_track_insert_key(j, t, old.position_track_interpolate(i, u))
					Animation.TYPE_SCALE_3D: a.scale_track_insert_key(j, t, old.scale_track_interpolate(i, u))
		F.even_out_one(a, 2)
		var tr := tracks(a); var slip := 0.0; var turn := 0.0; var prev := {}; var elbows := {}; var worst := ""; var off := ""; var fast := 0.0; var tip := Vector3.INF; var low := 9.0; var log := ""
		for f in int(S.len * 60) + 1:
			var t := minf(f / 60.0, S.len); var i := 0
			while i < K.size() - 2 and t > K[i + 1][0]: i += 1
			var h: float = K[i + 1][0] - K[i][0]; var s := clampf((t - K[i][0]) / h, 0, 1)
			var P: Array = K[maxi(i - 1, 0)]; var N: Array = K[mini(i + 2, K.size() - 1)]
			var pre: float = P[0] - K[i][0]; var post: float = N[0] - K[i][0]
			var at: Vector3 = K[i][1].cubic_interpolate_in_time(K[i + 1][1], P[1], N[1], s, h, pre if pre < 0 else -h, post if post > h else h * 2)
			var rot: Quaternion = K[i][2].spherical_cubic_interpolate_in_time(K[i + 1][2], P[2], N[2], s, h, pre if pre < 0 else -h, post if post > h else h * 2)
			var W := Transform3D(Basis(rot), at); var g := pose(a, tr, t)
			for side in ["R", "L"]:
				var hand: Transform3D = W * (grip.affine_inverse() if side == "R" else left)
				var ku := bone(side + "_UpperArm"); var kf := bone(side + "_Forearm"); var kh := bone(side + "_Hand")
				var A: Vector3 = g[ku].origin; var l1 := sk.get_bone_rest(kf).origin.length(); var l2 := sk.get_bone_rest(kh).origin.length()
				var D := hand.origin - A; var d := clampf(D.length(), absf(l1 - l2) + 0.02, (l1 + l2) * 0.995); if t > 0.15 and D.length() - d > slip: slip = D.length() - d; off = "%s at %.2f" % [side, t]
				D = D.normalized()
				var pole: Vector3 = g[bone("Spine2")].basis.get_rotation_quaternion().slerp(Quaternion.IDENTITY, 0.5) * ARMS[side]; pole -= D * pole.dot(D)
				# The elbow drifts towards its place instead of jumping there when the arm points straight along it.
				var was: Vector3 = elbows.get(side, g[kf].origin - A); was = (was - D * was.dot(D)).normalized(); pole = (was + pole * 0.22).normalized(); elbows[side] = pole
				var c := (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); var E := A + D * l1 * c + pole * l1 * sqrt(maxf(0, 1 - c * c)); var H := A + D * d
				# Turn each bone as a hinge: the rest pose's own bend tells which way round it sits.
				var ra := sk.get_bone_global_rest(ku); var re := sk.get_bone_global_rest(kf); var rh := sk.get_bone_global_rest(kh)
				var n0 := (re.origin - ra.origin).cross(rh.origin - re.origin); var n1 := (E - A).cross(H - E)
				var gu := frame(E - A, n1) * frame(re.origin - ra.origin, n0).inverse() * ra.basis; var gf := frame(H - E, n1) * frame(rh.origin - re.origin, n0).inverse() * re.basis
				var pb: Basis = g[sk.get_bone_parent(ku)].basis.orthonormalized()
				for q in [[ku, pb.inverse() * gu], [kf, gu.inverse() * gf], [kh, gf.inverse() * hand.basis]]:
					var r: Quaternion = q[1].orthonormalized().get_rotation_quaternion()
					if prev.has(q[0]) and rad_to_deg(prev[q[0]].angle_to(r)) > turn: turn = rad_to_deg(prev[q[0]].angle_to(r)); worst = "%s at %.2f" % [sk.get_bone_name(q[0]), t]
					prev[q[0]] = r; a.track_set_key_value(tr[q[0]][0], f, r)
			var p := W * Vector3(0, 0, 2.0); if tip != Vector3.INF: fast = maxf(fast, p.distance_to(tip))
			tip = p; low = minf(low, p.y)
			if false: log += "\n  %.2f tip %s" % [t, p.snapped(Vector3.ONE * 0.1)]
		print(clip, ": hands off the handle by at most %.2f m (%s), arms turn %d degrees a frame (%s), tip %.2f m a frame, lowest %.2f" % [slip, off, turn, worst, fast, low], log)
		bad = bad or slip > 0.15; lib.add_animation(clip, a)
	ResourceSaver.save(lib, OUT, ResourceSaver.FLAG_COMPRESS); print("saved" if not bad else "LOOK: a hand leaves the handle"); quit()
