extends RefCounted
# Capes, coats and skirts as real cloth, worked out on the graphics card for every fighter at once (shaders/cloth.glsl).
# Without a card that can do it, or with the setting off, the bones in the cloth swing instead (core/fighter.gd).
const WEARERS := 16
const EACH := 4 # sheets a fighter may wear
const KNOTS := 512 # 32 across, 16 down
const WF := 104 # floats that describe a wearer
const CAPS := [["L_Thigh", "L_Calf", 0.080], ["R_Thigh", "R_Calf", 0.080], ["L_Calf", "L_Foot", 0.074], ["R_Calf", "R_Foot", 0.074], ["Pelvis", "Spine2", 0.105], ["L_Thigh", "R_Thigh", 0.085], ["L_Foot", "L_Toe0", 0.076], ["R_Foot", "R_Toe0", 0.076]]
# How strongly each kind keeps the shape it was cut to, and how much the air holds it.
const KIND := {"skirt": [0.0045, 1.0], "over": [0.0035, 1.1], "sash": [0.0130, 1.6], "cape": [0.0032, 0.75]}
static var one = null # shared by everything that is drawn
static var dead := false # this machine cannot
static func get_one():
	if one == null and not dead:
		var c = load("res://core/cloth.gd").new()
		if c._start(): one = c
		else: dead = true
	return one
var rd: RenderingDevice
var shader: RID
var pipe: RID
var bufs := {}
var tex: RID
var picture: Texture2DRD
var uset: RID
var worn := {} # place -> wearer
var data := PackedFloat32Array()
var last_t := 0
var inner_n := 0
var outer_n := 0
static var specs := {}
static func spec(cls: String) -> Array:
	if not specs.has(cls):
		var p := "res://art/cloth_%s.json" % cls
		specs[cls] = JSON.parse_string(FileAccess.get_file_as_string(p)) if FileAccess.file_exists(p) else []
	return specs[cls]
func _start() -> bool:
	rd = RenderingServer.get_rendering_device()
	if rd == null or rd.limit_get(RenderingDevice.LIMIT_MAX_COMPUTE_WORKGROUP_INVOCATIONS) < KNOTS or rd.limit_get(RenderingDevice.LIMIT_MAX_COMPUTE_WORKGROUP_SIZE_X) < KNOTS or rd.limit_get(RenderingDevice.LIMIT_MAX_COMPUTE_SHARED_MEMORY_SIZE) < KNOTS * 48 or not ResourceLoader.exists("res://shaders/cloth.glsl"): return false
	var spirv: RDShaderSPIRV = load("res://shaders/cloth.glsl").get_spirv()
	if spirv.compile_error_compute != "": push_warning("Cloth: " + spirv.compile_error_compute); return false
	shader = rd.shader_create_from_spirv(spirv)
	if not shader.is_valid(): return false
	pipe = rd.compute_pipeline_create(shader)
	if not pipe.is_valid(): return false
	var n := WEARERS * EACH
	for q in [["rest", n * KNOTS * 16], ["state", n * KNOTS * 48], ["sheet", n * 32], ["wearer", WEARERS * WF * 4], ["order", n * 4]]:
		var z := PackedByteArray(); z.resize(q[1]); bufs[q[0]] = rd.storage_buffer_create(q[1], z)
	data.resize(WEARERS * WF)
	var f := RDTextureFormat.new(); f.format = RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT; f.width = KNOTS * 3; f.height = n; f.usage_bits = RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT
	tex = rd.texture_create(f, RDTextureView.new()); rd.texture_clear(tex, Color(0, 0, 0, 0), 0, 1, 0, 1)
	picture = Texture2DRD.new(); picture.texture_rd_rid = tex
	var u := []
	for q in [["rest", 0], ["state", 1], ["sheet", 2], ["wearer", 3], ["order", 5]]: var x := RDUniform.new(); x.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER; x.binding = q[1]; x.add_id(bufs[q[0]]); u.append(x)
	var im := RDUniform.new(); im.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE; im.binding = 4; im.add_id(tex); u.append(im)
	uset = rd.uniform_set_create(u, shader, 0)
	RenderingServer.frame_pre_draw.connect(_step); return true
# Closing the game: give everything back.
func finish() -> void:
	if RenderingServer.frame_pre_draw.is_connected(_step): RenderingServer.frame_pre_draw.disconnect(_step)
	picture.texture_rd_rid = RID()
	for r in [uset, tex, pipe, shader] + bufs.values(): if r.is_valid(): rd.free_rid(r)
	worn.clear(); one = null; dead = true

# Someone puts their clothes on. Returns the number of their first sheet, or -1 if there is nothing to simulate.
func wear(f: Node3D, skel: Skeleton3D, mesh: MeshInstance3D, cls: String) -> int:
	var sp := spec(cls); var at := 0
	while worn.has(at): at += 1
	if sp.is_empty() or at >= WEARERS: return -1
	var w := {"skel": skel, "mesh": mesh, "fresh": true, "bones": [], "caps": [], "sheets": sp.size(), "inner": [], "outer": [], "wind": 1.0}
	for b in ["Pelvis", "Spine2"]: var i := skel.find_bone(b); w.bones.append([i, skel.get_bone_global_rest(i).affine_inverse(), Transform3D.IDENTITY])
	for c in CAPS: w.caps.append([skel.find_bone(c[0]), skel.find_bone(c[1]), c[2], Vector3.ZERO, Vector3.ZERO])
	var under := -1
	for j in sp.size():
		var q: Dictionary = sp[j]; var id := at * EACH + j; var kind: Array = KIND.get(q.kind, KIND.cape); var R := PackedFloat32Array(); R.resize(KNOTS * 4)
		# A bone at every other knot, and a smooth curve through them for the ones between.
		var C := int(q.cols); var N := int(q.rows); var round_ := bool(q.closed); var W := C * 2 if round_ else C * 2 - 1; var H := N * 2 - 1
		var at_ := func(c: int, r: int) -> Vector3: return skel.get_bone_global_rest(skel.find_bone("%s%d_%d" % [q.name, posmod(c, C) if round_ else clampi(c, 0, C - 1), clampi(r, 0, N - 1)])).origin
		var row := func(x: int, r: int) -> Vector3: var c := x / 2; return at_.call(c, r) if x % 2 == 0 else at_.call(c, r).cubic_interpolate(at_.call(c + 1, r), at_.call(c - 1, r), at_.call(c + 2, r), 0.5)
		for x in W:
			for y in H:
				var r := y / 2; var p: Vector3 = row.call(x, r) if y % 2 == 0 else row.call(x, r).cubic_interpolate(row.call(x, r + 1), row.call(x, r - 1), row.call(x, r + 2), 0.5)
				var k := (y * 32 + x) * 4; R[k] = p.x; R[k + 1] = p.y; R[k + 2] = p.z
		rd.buffer_update(bufs.rest, id * KNOTS * 16, KNOTS * 16, R.to_byte_array())
		var inner: bool = q.kind == "skirt"
		if inner: under = id
		w["inner" if inner else "outer"].append(id)
		rd.buffer_update(bufs.sheet, id * 32, 32, PackedInt32Array([at + 256 * int(q.parent == "Spine2"), W, H, int(q.closed)]).to_byte_array() + PackedFloat32Array([kind[0], kind[1], -1.0 if inner else float(under), 0.0]).to_byte_array())
	worn[at] = w; w.on = _pose.bind(w); skel.skeleton_updated.connect(w.on); _order()
	return at * EACH
func take_off(at: int) -> void:
	var w = worn.get(at / EACH); if w == null: return
	if is_instance_valid(w.skel) and w.skel.skeleton_updated.is_connected(w.on): w.skel.skeleton_updated.disconnect(w.on)
	worn.erase(at / EACH); _order()
func fresh(at: int) -> void: if worn.has(at / EACH): worn[at / EACH].fresh = true
func _order() -> void: # what is worn underneath goes first
	var a := []; var b := []
	for w in worn.values(): a.append_array(w.inner); b.append_array(w.outer)
	inner_n = a.size(); outer_n = b.size(); var o := PackedInt32Array(a + b)
	if o.size(): rd.buffer_update(bufs.order, 0, o.size() * 4, o.to_byte_array())
# The finished pose only exists at this moment: read what the cloth hangs from and hits.
func _pose(w: Dictionary) -> void:
	var s: Skeleton3D = w.skel
	for q in w.bones: q[2] = s.get_bone_global_pose(q[0]) * q[1]
	for q in w.caps: q[3] = s.get_bone_global_pose(q[0]).origin; q[4] = s.get_bone_global_pose(q[1]).origin
	for i in [6, 7]: var q: Array = w.caps[i]; q[3] += (q[3] - q[4]).normalized() * 0.055 # the heel
func _row(k: int, t: Transform3D) -> void:
	var b := t.basis; var o := t.origin
	data[k] = b.x.x; data[k + 1] = b.y.x; data[k + 2] = b.z.x; data[k + 3] = o.x; data[k + 4] = b.x.y; data[k + 5] = b.y.y; data[k + 6] = b.z.y; data[k + 7] = o.y; data[k + 8] = b.x.z; data[k + 9] = b.y.z; data[k + 10] = b.z.z; data[k + 11] = o.z
func _step() -> void:
	var t := Time.get_ticks_usec(); var dt := (t - last_t) / 1e6; last_t = t
	if Engine.get_main_loop().root.has_meta("fixed"): dt = 1.0 / 60 # pictures taken frame by frame
	if worn.is_empty() or dt < 1e-4: return
	for at in worn:
		var w: Dictionary = worn[at]; if not is_instance_valid(w.skel) or not w.skel.is_inside_tree(): continue
		var k: int = at * WF; var g: Transform3D = w.skel.global_transform; var size := g.basis.x.length()
		_row(k, g); _row(k + 12, g * w.bones[0][2]); _row(k + 24, g * w.bones[1][2])
		for i in w.caps.size(): var q: Array = w.caps[i]; var a: Vector3 = g * q[3]; var b: Vector3 = g * q[4]; var j: int = k + 36 + i * 8; data[j] = a.x; data[j + 1] = a.y; data[j + 2] = a.z; data[j + 3] = q[2] * size; data[j + 4] = b.x; data[j + 5] = b.y; data[j + 6] = b.z; data[j + 7] = 0.0
		data[k + 100] = 0.55 * w.wind; data[k + 101] = 0.0; data[k + 102] = 0.30 * w.wind; data[k + 103] = 1.0 if w.fresh or dt > 0.25 else 0.0; w.fresh = false
	rd.buffer_update(bufs.wearer, 0, data.size() * 4, data.to_byte_array())
	var l := rd.compute_list_begin(); rd.compute_list_bind_compute_pipeline(l, pipe); rd.compute_list_bind_uniform_set(l, uset, 0)
	for q in [[0, inner_n], [inner_n, outer_n]]:
		if q[1] == 0: continue
		var pc := PackedInt32Array([q[0]]).to_byte_array() + PackedFloat32Array([clampf(dt, 0.002, 0.034), fmod(t / 1e6, 1000.0)]).to_byte_array() + PackedInt32Array([0]).to_byte_array()
		rd.compute_list_set_push_constant(l, pc, 16); rd.compute_list_dispatch(l, q[1], 1, 1); rd.compute_list_add_barrier(l)
	rd.compute_list_end()
