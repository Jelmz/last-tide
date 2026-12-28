extends SkeletonModifier3D
# Carries a body from one animation into the next. It remembers how far the new pose is from the one on screen and lets that
# difference melt away, so nothing ever snaps. The engine's own blend can turn a limb the long way round halfway through.
var bones := PackedInt32Array()
var turn: Array[Quaternion] = [] # as last drawn
var place: Array[Vector3] = []
var d_turn: Array[Quaternion] = [] # what is still to melt
var d_place: Array[Vector3] = []
var secs := 0.0
var left := 0.0
var fresh := false
func learn(s: Skeleton3D) -> void: # cloth and hair look after themselves
	for i in s.get_bone_count():
		var n := s.get_bone_name(i); var us := n.rfind("_")
		if us >= 0 and n.substr(us + 1).is_valid_int(): continue
		bones.append(i); turn.append(Quaternion.IDENTITY); place.append(Vector3.ZERO); d_turn.append(Quaternion.IDENTITY); d_place.append(Vector3.ZERO)
	left = -1.0
func go(t: float) -> void:
	if left < 0: return # nothing drawn yet to come from
	secs = t; left = t; fresh = t > 0
func _process_modification_with_delta(dt: float) -> void:
	var s := get_skeleton()
	if s == null: return
	if fresh:
		fresh = false
		for j in bones.size():
			var q := turn[j] * s.get_bone_pose_rotation(bones[j]).inverse()
			d_turn[j] = q if q.w >= 0 else -q; d_place[j] = place[j] - s.get_bone_pose_position(bones[j])
	var w := 0.0
	if left > 0:
		left = maxf(0.0, left - dt); var k := left / secs; w = k * k * (3.0 - 2.0 * k)
	else: left = 0.0
	for j in bones.size():
		var b := bones[j]; var r := s.get_bone_pose_rotation(b); var p := s.get_bone_pose_position(b)
		if w > 0.0:
			r = (Quaternion.IDENTITY.slerp(d_turn[j], w) * r).normalized(); p += d_place[j] * w
			s.set_bone_pose_rotation(b, r); s.set_bone_pose_position(b, p)
		turn[j] = r; place[j] = p
