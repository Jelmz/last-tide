extends Node3D
# Everything that flies, burns, bleeds or bursts. Repeated things are kept in pools and reused.
const Sim = preload("res://core/sim.gd")
const Mats = preload("res://core/mats.gd")
const Dummy = preload("res://core/dummy.gd")
const ALLY := Color("3f8cff") # the same two colours everywhere
const FOE := Color("ff4650")
var world
var live := {} # id -> node, for shots, lamps, pools and creatures
var storms := {}
var swirls := {}
var mills := {}
var clocks := [] # [node, born, life, update]
var decals: Array[Decal] = []
var next_decal := 0
var pools := {}
var pool_at := {}
var bits := [] # flung pieces: {n, v, w, t}
var lights: Array[OmniLight3D] = []
var next_light := 0
var bursts: Array[MeshInstance3D] = []
var burst_at := 0
var wet_steps := 0.0
var white: Texture2D
var t := 0.0
static func col(team: int) -> Color: return FOE if team else ALLY

func _ready() -> void:
	for i in 96:
		var d := Decal.new(); d.texture_albedo = load("res://art/fx/blood_%d.png" % (i % 5)); d.cull_mask = 1; d.size = Vector3(1, 1.2, 1); d.visible = false; d.normal_fade = 0.4; d.distance_fade_enabled = true; d.distance_fade_begin = 45; add_child(d); decals.append(d)
	for i in 14:
		var l := OmniLight3D.new(); l.visible = false; l.shadow_enabled = false; l.omni_attenuation = 1.2; add_child(l); lights.append(l)
	var sh := ShaderMaterial.new(); sh.shader = load("res://shaders/burst.gdshader")
	for i in 40:
		var m := MeshInstance3D.new(); m.mesh = PlaneMesh.new(); m.material_override = sh; m.visible = false; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(m); bursts.append(m)
	# Particle recipes: count, seconds, spread, speed, gravity, size, first and last colour, picture, brightness, stretched along its flight
	_recipe("blood", 14, 34, 0.7, 65, [3, 10], -19, [0.10, 0.30], [Color(0.72, 0.008, 0.035), Color(0.36, 0.0, 0.02)], "dot", 1.0, true)
	_recipe("mist", 10, 7, 0.45, 80, [0.8, 3.0], -2, [0.5, 1.2], [Color(0.62, 0.012, 0.04), Color(0.30, 0.0, 0.02)], "smoke", 1.0)
	_recipe("gush", 5, 110, 1.0, 85, [3, 13], -20, [0.12, 0.42], [Color(0.75, 0.008, 0.035), Color(0.34, 0.0, 0.02)], "dot", 1.0, true)
	_recipe("dust", 8, 16, 0.85, 88, [1.5, 6], 0.6, [0.6, 1.6], [Color(0.42, 0.36, 0.50), Color(0.24, 0.20, 0.36)], "smoke", 1.0)
	_recipe("spark", 12, 22, 0.45, 80, [4, 13], -9, [0.16, 0.42], [Color(1, 1, 1), Color(1, 1, 1)], "star", 1.0)
	_recipe("ash", 12, 26, 0.8, 60, [0.4, 2.8], 2.4, [0.08, 0.22], [Color(1, 1, 1), Color(1, 1, 1)], "star", 1.0)
	_recipe("spray", 12, 26, 0.75, 75, [2, 9], -14, [0.10, 0.36], [Color(0.75, 0.95, 1.0), Color(0.22, 0.55, 0.75)], "dot", 1.0, true)
	_recipe("drops", 24, 7, 0.5, 70, [1.5, 5], -13, [0.07, 0.2], [Color(0.95, 1.0, 1.0), Color(0.35, 0.75, 0.95)], "dot", 1.0, true)
	_recipe("chips", 10, 18, 0.8, 75, [3, 9], -18, [0.08, 0.22], [Color(0.85, 0.74, 0.60), Color(0.45, 0.35, 0.40)], "dot", 1.0)
	_recipe("steam", 24, 30, 0.75, 35, [0.8, 3.6], 3.2, [0.08, 0.26], [Color(0.95, 1.0, 1.0), Color(0.35, 0.72, 0.95)], "dot", 1.0) # water going up
	for q in [["steam", 0.42, 1.0], ["tail", 0.16, 0.6]]:
		if q[0] == "tail": _recipe("tail", 26, 230, 0.9, 180, [0.2, 1.3], -1.6, [0.16, 0.62], [Color(0.85, 0.98, 1.0), Color(0.22, 0.66, 1.0), Color(0.06, 0.30, 0.80)], "dot", 1.0) # what a lance sheds along its way
		for e in pools[q[0]]: e.process_material.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; e.process_material.emission_box_extents = Vector3(q[1], q[2], q[1])
	for e in pools.tail: e.one_shot = false; e.explosiveness = 0.0; e.randomness = 0.2; e.fixed_fps = 60; e.visibility_aabb = AABB(Vector3(-28, -4, -28), Vector3(56, 10, 56))
	_weather()

func _recipe(n: String, copies: int, count: int, life: float, spread: float, sp: Array, grav: float, size: Array, ramp: Array, tex: String, glow: float, streak := false) -> void:
	var p := ParticleProcessMaterial.new(); p.direction = Vector3.UP; p.spread = spread; p.initial_velocity_min = sp[0]; p.initial_velocity_max = sp[1]; p.gravity = Vector3(0, grav, 0); p.scale_min = size[0]; p.scale_max = size[1]; p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE; p.emission_sphere_radius = 0.18; p.damping_min = 0.6; p.damping_max = 2.0; p.angle_max = 360
	var g := Gradient.new(); g.colors = PackedColorArray(ramp); g.offsets = PackedFloat32Array(range(ramp.size()).map(func(i): return i / float(ramp.size() - 1)))
	var gt := GradientTexture1D.new(); gt.gradient = g; p.color_ramp = gt
	var c := Curve.new(); c.add_point(Vector2(0, 0.35)); c.add_point(Vector2(0.18, 1)); c.add_point(Vector2(1, 0)); var ct := CurveTexture.new(); ct.curve = c; p.scale_curve = ct # drawn things shrink away, they do not fade
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR; m.alpha_scissor_threshold = 0.5; m.albedo_texture = load("res://art/fx/%s.png" % tex); m.vertex_color_use_as_albedo = true; m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m.billboard_keep_scale = true; m.albedo_color = Color(glow, glow, glow)
	var q := QuadMesh.new(); q.material = m; q.size = Vector2.ONE if not streak else Vector2(0.45, 1.6)
	if streak: p.particle_flag_align_y = true; m.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED; m.cull_mode = BaseMaterial3D.CULL_DISABLED; p.angle_max = 0
	pools[n] = []; pool_at[n] = 0
	for i in copies:
		var e := GPUParticles3D.new(); e.one_shot = true; e.emitting = false; e.amount = count; e.lifetime = life; e.explosiveness = 0.95; e.process_material = p; e.draw_pass_1 = q; e.randomness = 0.6; e.local_coords = false; e.visibility_aabb = AABB(Vector3(-9, -3, -9), Vector3(18, 14, 18)); e.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if streak: e.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
		add_child(e); pools[n].append(e)
var leaves: GPUParticles3D
func _weather() -> void: # leaves on the wind
	leaves = GPUParticles3D.new(); var p := ParticleProcessMaterial.new(); p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; p.emission_box_extents = Vector3(20, 3, 20); p.direction = Vector3(-1, -0.45, 0.5); p.spread = 18; p.initial_velocity_min = 0.9; p.initial_velocity_max = 2.0; p.gravity = Vector3(0, -0.12, 0); p.scale_min = 0.12; p.scale_max = 0.22; p.particle_flag_rotate_y = true
	p.turbulence_enabled = true; p.turbulence_noise_strength = 0.8; p.turbulence_noise_scale = 3.0; p.turbulence_influence_min = 0.02; p.turbulence_influence_max = 0.08; p.angle_min = 0; p.angle_max = 360; p.angular_velocity_min = -160; p.angular_velocity_max = 160
	var g := Gradient.new(); g.colors = PackedColorArray([Color("f07a55"), Color("d6425a"), Color("ffb27a")]); g.offsets = PackedFloat32Array([0, 0.5, 1]); var gt := GradientTexture1D.new(); gt.gradient = g; p.color_initial_ramp = gt
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.vertex_color_use_as_albedo = true; m.vertex_color_is_srgb = true; m.cull_mode = BaseMaterial3D.CULL_DISABLED
	var q: ArrayMesh = world._leaf_mesh(); q.surface_set_material(0, m); leaves.draw_pass_1 = q; leaves.process_material = p; leaves.amount = 90; leaves.lifetime = 5.0; leaves.preprocess = 5.0; leaves.visibility_aabb = AABB(Vector3(-30, -20, -30), Vector3(60, 40, 60)); leaves.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(leaves)

func puff(n: String, p: Vector3, tint := Color.WHITE, dir := Vector3.UP) -> void:
	if p.distance_squared_to(world.focus3) > 1600: return
	var a: Array = pools[n]; pool_at[n] = (pool_at[n] + 1) % a.size()
	var e: GPUParticles3D = a[pool_at[n]]
	e.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, dir.normalized()) if dir.normalized().dot(Vector3.UP) > -0.99 else Quaternion.IDENTITY), p)
	if n in ["spark", "ash"]:
		var k := n + tint.to_html()
		if not pools.has(k): # glowing particles need their own colour
			var m: QuadMesh = e.draw_pass_1.duplicate(); var sm: StandardMaterial3D = m.material.duplicate(); sm.albedo_color = Color(tint.lerp(Color.WHITE, 0.35) * 1.35, 1.0); m.material = sm; pools[k] = m
		e.draw_pass_1 = pools[k]
	e.restart()
func glow(p: Vector3, c: Color, e: float, r: float, life: float) -> void:
	var l := lights[next_light]; next_light = (next_light + 1) % lights.size()
	l.position = p; l.light_color = c; l.omni_range = r; l.visible = true; l.light_energy = e
	_until(l, life, func(k): l.light_energy = e * (1.0 - k) * (1.0 - k))
func _until(n: Node3D, life: float, f: Callable) -> void:
	for i in range(clocks.size() - 1, -1, -1): if clocks[i][0] == n: clocks.remove_at(i)
	clocks.append([n, t, life, f])
func burst(kind: float, p: Vector3, size: Vector2, c: Color, life: float, basis_ := Basis.IDENTITY, from := 0.0) -> void: # from: skip the flash it opens with
	var m := bursts[burst_at]; burst_at = (burst_at + 1) % bursts.size()
	(m.mesh as PlaneMesh).size = size; m.global_transform = Transform3D(basis_, p); m.visible = true
	m.set_instance_shader_parameter("kind", kind); m.set_instance_shader_parameter("tone", c); m.set_instance_shader_parameter("k", from)
	_until(m, life, func(k): m.set_instance_shader_parameter("k", lerpf(from, 1.0, k)))
func stain(p: Vector3, size: float) -> void:
	var d := decals[next_decal]; next_decal = (next_decal + 1) % decals.size()
	d.position = Vector3(p.x, 0.1, p.z); d.rotation.y = randf() * TAU; d.size = Vector3(size, 1.4, size) * Vector3(1.5, 1, 1.5); d.visible = true
func stump(f, bone: int, p: Vector3) -> void:
	puff("gush", p); puff("mist", p)
	var a := BoneAttachment3D.new(); f.skel.add_child(a); a.bone_idx = f.skel.get_bone_parent(bone)
	var m := MeshInstance3D.new(); m.mesh = _bit(0); m.set_instance_shader_parameter("team", Color(0, 0, 0, 0)); m.scale = Vector3.ONE * 0.75; a.add_child(m); m.position = f.skel.get_bone_rest(bone).origin
var bit_meshes := []
func _bit(i: int) -> Mesh:
	if bit_meshes.is_empty():
		for m: Mesh in _worn("gore").values(): bit_meshes.append(m)
	return bit_meshes[i % bit_meshes.size()]
func _worn(file: String) -> Dictionary: # models made of the same stuff fighters are made of
	var out := {}
	var s: Node = load("res://art/models/%s.glb" % file).instantiate()
	for n in s.find_children("*", "MeshInstance3D", true, false):
		for i in n.mesh.get_surface_count(): n.mesh.surface_set_material(i, Mats.wear(n.mesh.surface_get_material(i).resource_name if n.mesh.surface_get_material(i).resource_name != "" else "bone"))
		out[String(n.name)] = n.mesh
	s.free(); return out
func fling(p: Vector3, dir: Vector3, n: int) -> void:
	for i in n:
		var m := MeshInstance3D.new(); m.mesh = _bit(randi()); m.layers = 2; m.set_instance_shader_parameter("team", Color(0, 0, 0, 0)); add_child(m); m.position = p + Vector3(randf() - 0.5, randf() * 0.8, randf() - 0.5); m.scale = Vector3.ONE * randf_range(0.9, 1.7)
		bits.append({"n": m, "v": dir * randf_range(1, 6) + Vector3(randfn(0, 3.4), randf_range(3, 10), randfn(0, 3.4)), "w": Vector3(randfn(0, 9), randfn(0, 9), randfn(0, 9)), "t": 0.0, "d": false})
	while bits.size() > 70: bits.pop_front().n.queue_free()

# Gone from the match: let it shrink away in a breath instead of blinking out.
func _bye(n: Node3D, life: float) -> void:
	if n.has_meta("tail"): n.get_meta("tail").emitting = false
	n.set_meta("free", true); var s := n.scale; var at := n.position; var v: Vector3 = n.get_meta("v", Vector3.ZERO); var flat: bool = n.has_meta("flat")
	var glows := n.find_children("*", "OmniLight3D", true, false).map(func(l): return [l, l.light_energy]); var born := t
	_until(n, life, func(k):
		var e: float = 1.0 - k * k
		n.scale = Vector3(s.x, s.y * maxf(0.01, e), s.z) if flat else s * maxf(0.01, e)
		n.position = at + v * minf(t - born, Sim.DT)
		for g in glows: g[0].light_energy = g[1] * (1.0 - k))
# Growing into the world the same way.
func _grow(n: Node3D, secs: float) -> float:
	if not n.has_meta("since"): n.set_meta("since", t)
	var k := clampf((t - n.get_meta("since")) / secs, 0.0, 1.0); return 0.35 + 0.65 * (1.0 - (1.0 - k) * (1.0 - k))
# Draw one of everything while the screen is still covered, so nothing has to be prepared in the middle of a fight.
var kept := []
func warm() -> void:
	for f in ["trap", "levi", "gore"]: kept.append(load("res://art/models/%s.glb" % f))
	var far: Vector3 = world.focus3 + Vector3(0, -2.5, -20); var q := {"p": [], "l": [], "f": [], "m": [], "u": []}; var id := -1
	for tm in 2:
		for k in ["tusk", "ammo", "wave", "spout"]: q.p.append({"id": id, "k": k, "x": far.x, "y": far.z, "a": 0.0, "team": tm, "rr": 2.0}); id -= 1
		for k in ["puddle", "geyser", "bomb"]: q.f.append({"id": id, "k": k, "x": far.x, "y": far.z, "team": tm, "t": 0.2, "d": 0.4, "x0": far.x, "y0": far.z}); id -= 1
		q.l.append({"id": id, "x": far.x, "y": far.z, "team": tm, "by": 0}); q.m.append({"id": id, "k": 1, "x": far.x, "y": far.z, "team": tm, "hp": 1.0, "by": 0}); id -= 1
		for k in ["storm", "storm2"]: var m := _mi(funnel(k), _mat("water", tm, {"swirl": 2.2 if k == "storm" else 3.4, "density": 0.34, "twist": 1.5}), false); add_child(m); m.position = far; m.set_meta("free", true); _until(m, 0.1, func(_k): pass)
		for k in ["mill", "mill2"]: var m := _mi(funnel(k), _mat("water", tm, {"swirl": 3.0, "density": 0.45, "twist": 1.2} if tm else {"swirl": 3.0, "density": 0.45, "twist": 1.2, "col": Color("35c4f0")}), false); add_child(m); m.position = far; m.set_meta("free", true); _until(m, 0.1, func(_k): pass)
		vapor(far, tm, false); vapor(far, tm, true)
		puff("spark", far, col(tm)); puff("ash", far, col(tm))
	var sw := _mi(funnel("swirl"), _swirl_mat(), false); add_child(sw); sw.position = far; sw.set_meta("free", true); _until(sw, 0.1, func(_k): pass)
	for n in ["blood", "mist", "gush", "dust", "spray", "drops", "chips", "steam", "tail"]: puff(n, far)
	burst(0, far, Vector2.ONE, ALLY, 0.1); glow(far, ALLY, 0.1, 1, 0.1)
	frame(q, 0.0)

func clear_state() -> void:
	for s in [live, storms, swirls, mills]:
		for n in s.values(): n.queue_free()
		s.clear()
func clear() -> void:
	clear_state()
	for d in decals: d.visible = false
	for b in bits: b.n.queue_free()
	bits = []
	for c in clocks:
		if c[0].has_meta("free"): c[0].queue_free()
		else: c[0].visible = false
	clocks = []
func tick(dt: float) -> void:
	t += dt
	leaves.position = world.focus3 + Vector3(3, 5, -2)
	for i in range(clocks.size() - 1, -1, -1):
		var c: Array = clocks[i]; var k: float = (t - c[1]) / c[2]
		if k >= 1.0:
			clocks.remove_at(i)
			if c[0].has_meta("free"): c[0].queue_free()
			else: c[0].visible = false
		else: c[3].call(k)
	for b in bits:
		b.t += dt
		if b.d: continue
		b.v.y -= 22 * dt; b.n.position += b.v * dt; b.n.rotation += b.w * dt
		if b.n.position.y < 0.06 and b.v.y < 0:
			b.n.position.y = 0.06; b.v.y *= -0.28; b.v.x *= 0.5; b.v.z *= 0.5; b.w *= 0.4
			if b.v.length() < 1.4: b.d = true
			if randf() < 0.6: stain(b.n.position, randf_range(0.6, 1.3))

# ---- What the state of the match says is out there ----
func _keep(seen: Dictionary, key, make: Callable) -> Node3D:
	seen[key] = true
	if not live.has(key): var n: Node3D = make.call(); add_child(n); live[key] = n
	return live[key]
func _mi(m: Mesh, mat: Material = null, shadow := true) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = m
	n.layers = 2
	if mat: n.material_override = mat
	if not shadow: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n
var mats := {}
func _mat(shader: String, team: int, extra := {}) -> ShaderMaterial:
	var k := "%s%d%s" % [shader, team, extra]
	if not mats.has(k):
		var m := ShaderMaterial.new(); m.shader = load("res://shaders/%s.gdshader" % shader); m.set_shader_parameter("col", col(team)); m.set_shader_parameter("foe", float(team))
		for q in extra: m.set_shader_parameter(q, extra[q])
		mats[k] = m
	return mats[k]
func _light(n: Node3D, team: int, e: float, r: float, y: float, shadow := false) -> OmniLight3D:
	var l := OmniLight3D.new(); l.light_color = col(team).lerp(Color.WHITE, 0.15); l.light_energy = e; l.omni_range = r; l.position.y = y; l.shadow_enabled = shadow; l.omni_attenuation = 1.3; n.add_child(l); return l
func _team(n: Node, team: int) -> void:
	for m in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []): m.set_instance_shader_parameter("team", col(team))
func _funnel(r0: float, r1: float, h: float, bulge: float) -> ArrayMesh: # an open column, wider at the top
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var nu := 28; var nv := 18
	for v in nv + 1:
		for u in nu + 1:
			var k := v / float(nv); var a := u / float(nu) * TAU; var r := lerpf(r0, r1, pow(k, 1.6)) + bulge * sin(k * PI)
			st.set_uv(Vector2(u / float(nu), k)); st.set_normal(Vector3(cos(a), 0.3, sin(a)).normalized()); st.add_vertex(Vector3(cos(a) * r, k * h, sin(a) * r))
	for v in nv:
		for u in nu:
			var i := v * (nu + 1) + u
			for q in [i, i + nu + 1, i + 1, i + 1, i + nu + 1, i + nu + 2]: st.add_index(q)
	return st.commit()
var funnels := {}
func funnel(k: String) -> ArrayMesh:
	if not funnels.has(k): funnels[k] = {"in": _funnel(0.3, 1.0, 4.2, -0.15), "out": _funnel(0.65, 1.7, 4.8, -0.2), "storm": _funnel(4.1, 4.7, 1.9, 0.3), "storm2": _funnel(3.2, 3.6, 1.2, 0.2), "mill": _funnel(2.8, 3.4, 0.95, 0.15), "mill2": _funnel(2.2, 2.5, 0.5, 0.08), "swirl": _funnel(0.18, 0.75, 0.85, 0.0), "geyser": _funnel(1.1, 1.9, 6.0, -0.5), "splash": _funnel(1.6, 2.6, 2.4, 0.2)}[k]
	return funnels[k]
func _spout(team: int) -> Node3D:
	var n := Node3D.new()
	for k in ["in", "out"]: var m := _mi(funnel(k), _mat("water", team, {"swirl": 4.0 if k == "in" else 2.6, "density": 0.8 if k == "in" else 0.38}), false); m.set_instance_shader_parameter("seed", randf() * 9); n.add_child(m)
	_light(n, team, 2.6, 6.5, 1.5); return n
# The Floodmancer's water. Its own functions so tools/icons can draw the same things.
var bodies := {}
func _body(k: String) -> ArrayMesh: # turned about Z, nose forward: [how far along, how thick] from tail to nose
	if bodies.has(k): return bodies[k]
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var nu := 20; var nv := 22
	for v in nv + 1:
		for u in nu + 1:
			var f := v / float(nv); var a := u / float(nu) * TAU; var z := lerpf(-2.3, 0.75, f); var r := 0.38 * pow(f, 0.6) * sqrt(maxf(0.0, 1.0 - pow(f, 7.0)))
			if k == "ball": z = -cos(f * PI) * 0.58; r = sin(f * PI) * 0.58
			st.set_uv(Vector2(u / float(nu), f)); st.set_normal(Vector3(cos(a), sin(a), 0.0) if k != "ball" else Vector3(cos(a) * r, sin(a) * r, z).normalized()); st.add_vertex(Vector3(cos(a) * r, sin(a) * r, z))
	for v in nv:
		for u in nu:
			var i := v * (nu + 1) + u
			for q in [i, i + 1, i + nu + 1, i + 1, i + nu + 2, i + nu + 1]: st.add_index(q)
	bodies[k] = st.commit(); return bodies[k]
func lance(team: int) -> Node3D:
	var n := Node3D.new(); var m := _mi(_body("jet"), _mat("flow", team, {"torn": 0.34, "wind": 2.6, "speed": 5.0}), false); m.set_instance_shader_parameter("seed", randf() * 9); n.add_child(m); return n
func orb(team: int) -> Node3D:
	var n := Node3D.new(); n.add_child(_mi(_body("ball"), _mat("flow", team, {"wind": 3.0, "speed": 1.6}), false))
	var sm := SphereMesh.new(); sm.radius = 0.8; sm.height = 1.6; var m := _mi(sm, _mat("water", team, {"swirl": 5.0, "twist": 4.0, "density": 0.55}), false); m.rotation.z = 0.5; n.add_child(m); return n
func crest(team: int) -> MeshInstance3D:
	if not bodies.has("crest"):
		var pm := PlaneMesh.new(); pm.size = Vector2(1, 1); pm.subdivide_width = 110; pm.subdivide_depth = 16; pm.custom_aabb = AABB(Vector3(-62, -1, -62), Vector3(124, 5, 124)); bodies.crest = pm
	var m := _mi(bodies.crest, _mat("crest", team), false); m.set_instance_shader_parameter("seed", randf()); return m
# Was it the Floodmancer's water that just ended here?
func wet_at(x: float, y: float) -> bool: return live.values().any(func(n): return n.has_meta("wet") and Vector2(n.position.x - x, n.position.z - y).length() < 3.0)
# The long trail of water behind a lance. It is left hanging in the air when the lance is gone.
func _tail(p: Vector3) -> GPUParticles3D:
	var a: Array = pools.tail; pool_at.tail = (pool_at.tail + 1) % a.size(); var e: GPUParticles3D = a[pool_at.tail]; e.global_position = p; e.restart(); e.emitting = true; return e
func _shot(q: Dictionary) -> Node3D:
	var n := Node3D.new()
	match q.k:
		"spout": n.free(); return _spout(q.team)
		"tusk": n.add_child(lance(q.team)); n.set_meta("wet", true); _light(n, q.team, 2.2, 5, 0.2); n.set_meta("tail", _tail(Vector3(q.x, 1.35, q.y)))
		"ammo": n.add_child(orb(q.team)); n.set_meta("wet", true); _light(n, q.team, 2.4, 6, 0.4)
		"wave":
			n.add_child(crest(q.team)); n.set_meta("flat", true); _light(n, q.team, 1.6, 7, 0.8)
	_team(n, q.team); return n
func _creature(q: Dictionary) -> Node3D:
	var n := Node3D.new(); var b: Node3D = load("res://art/models/%s.glb" % "levi").instantiate(); n.add_child(b); b.scale = Vector3.ONE * 1.25
	var m: MeshInstance3D = b.find_children("*", "MeshInstance3D", true, false)[0]; m.layers = 2
	for i in m.mesh.get_surface_count(): m.set_surface_override_material(i, Mats.wear(m.mesh.surface_get_material(i).resource_name))
	var an: AnimationPlayer = b.find_children("*", "AnimationPlayer", true, false)[0]; an.get_animation("idle").loop_mode = Animation.LOOP_LINEAR; an.play("idle"); an.seek(randf())
	n.set_meta("an", an); n.set_meta("m", m); n.set_meta("up", 0.0); _team(n, q.team); _light(n, q.team, 1.4, 5, 3.6)
	# It rises out of its own patch of deep water.
	var pm := PlaneMesh.new(); pm.size = Vector2(5.2, 5.2); var w := _mi(pm, _mat("basin", q.team), false); w.set_meta("water", true); w.position.y = 0.09; n.add_child(w); n.set_meta("w", w)
	puff("spray", Vector3(q.x, 0.4, q.y)); return n
func frame(s: Dictionary, dt: float) -> void:
	tick(dt)
	var seen := {}
	for q in s.p:
		var n := _keep(seen, "p%d" % q.id, _shot.bind(q)); var p := Vector3(q.x, 0, q.y)
		if n.has_meta("was") and dt > 0: n.set_meta("v", (p - n.get_meta("was")) / dt)
		n.set_meta("was", p)
		if n.has_meta("tail"): n.get_meta("tail").global_transform = Transform3D(Basis(Vector3.UP, PI / 2 - q.a) * Basis(Vector3.RIGHT, PI / 2), p + Vector3(0, 1.35, 0) - Vector3(cos(q.a), 0, sin(q.a)) * 1.5)
		var big := _grow(n, 0.1); n.scale = Vector3(1, big, 1) if q.k == "wave" else Vector3.ONE * big
		match q.k:
			"spout": n.position = p; n.rotation.y = 0
			"tusk":
				n.position = p + Vector3(0, 1.35, 0); n.rotation = Vector3(0, PI / 2 - q.a, 0); n.get_child(0).rotation.z += dt * 14
				if randf() < dt * 40: puff("drops", n.position - Vector3(cos(q.a), 0, sin(q.a)) * 1.4)
			"ammo":
				n.position = p + Vector3(0, 0.75 + 0.08 * sin(t * 6), 0); n.rotation.y = PI / 2 - q.a; n.get_child(0).rotation.x += dt * 7
				if randf() < dt * 14: puff("drops", p + Vector3(0, 0.4, 0) - Vector3(cos(q.a), 0, sin(q.a)) * 0.6)
			"wave":
				n.position = p; n.rotation.y = PI / 2 - q.a; n.get_child(0).set_instance_shader_parameter("rr", q.rr); n.get_child(1).position = Vector3(0, 0.8, q.rr)
				if randf() < dt * 45: var a: float = q.a + randf_range(-0.52, 0.52); puff("drops", Vector3(q.x + cos(a) * (q.rr + 0.3), 0.9, q.y + sin(a) * (q.rr + 0.3)))
	for q in s.l:
		var n := _keep(seen, "l%d" % q.id, func():
			var b: Node3D = load("res://art/models/trap.glb").instantiate(); var m: MeshInstance3D = b.find_children("*", "MeshInstance3D", true, false)[0]
			for i in m.mesh.get_surface_count(): m.set_surface_override_material(i, Mats.wear(m.mesh.surface_get_material(i).resource_name))
			_team(b, q.team); _light(b, q.team, 3.4, 7.5, 1.1); puff("dust", Vector3(q.x, 0.2, q.y)); b.set_meta("born", t); return b)
		var k: float = clampf((t - n.get_meta("born")) / 0.16, 0, 1); n.position = Vector3(q.x, (1 - k) * 1.2, q.y); n.scale = Vector3.ONE * (1.15 + 0.2 * sin(k * PI)); n.get_child(n.get_child_count() - 1).light_energy = 2.8 + sin(t * 31 + q.id) * 0.7
	for q in s.f: _field(q, seen)
	for q in s.m:
		var n := _keep(seen, "m%d" % q.id, _creature.bind(q)); var p := Vector3(q.x, 0, q.y); var up: float = min(1.0, n.get_meta("up") + dt * 3.2); n.set_meta("up", up); var d := p - n.position
		if d.length() > 6 and up >= 1: up = 0.3; n.set_meta("up", up); puff("spray", p + Vector3(0, 0.5, 0)); puff("dust", p)
		if d.length() > 0.02 and d.length() < 4: n.rotation.y = lerp_angle(n.rotation.y, atan2(d.x, d.z), min(1.0, dt * 9))
		n.position = p; n.get_child(0).position.y = -1.0 - (1 - up) * (1 - up) * 4.0 + 0.07 * sin(t * 1.7); n.get_meta("w").scale = Vector3.ONE * clampf(0.2 + up, 0.2, 1.0); n.get_meta("w").rotation.y = -n.rotation.y
		if d.length() > 0.01 and randf() < dt * 12: puff("spray", p + Vector3(randfn(0, 0.8), 0.1, randfn(0, 0.8)))
		n.get_meta("m").set_instance_shader_parameter("hurt", 1.0 - q.hp)
		var an: AnimationPlayer = n.get_meta("an")
		if not an.is_playing(): an.play("idle", 0.15)
	for i in s.u.size(): # the mark a live puddle leaves on you: water turning over your head
		var u: Dictionary = s.u[i]; var on: bool = u.fl & Sim.SWIRLING and u.fl & Sim.ALIVE
		if on and not swirls.has(i):
			var n := Node3D.new(); var m := _mi(funnel("swirl"), _swirl_mat(), false); n.add_child(m)
			for j in 3: var b := SphereMesh.new(); b.radius = 0.07; b.height = 0.14; b.radial_segments = 10; b.rings = 6; var o := _mi(b, _bead(), false); o.position = Vector3(cos(j * TAU / 3) * 0.9, 0.45 + j * 0.09, sin(j * TAU / 3) * 0.9); n.add_child(o)
			add_child(n); swirls[i] = n
		elif not on and swirls.has(i): _bye(swirls[i], 0.18); swirls.erase(i)
		if swirls.has(i): var n: Node3D = swirls[i]; n.scale = Vector3.ONE * _grow(n, 0.18); n.position = Vector3(u.x, 2.65 + 0.05 * sin(t * 5) + (sin(u.vt * PI) * u.vh if u.fl & Sim.VAULT else 0.0), u.y); n.rotation.y -= dt * 9.0
	for k in live.keys():
		if not seen.has(k): _bye(live[k], 0.3 if k[0] == "m" else 0.12); live.erase(k)
	for i in s.u.size():
		var u: Dictionary = s.u[i]; var on: bool = u.fl & Sim.STORM and u.fl & Sim.ALIVE
		if on and not storms.has(i):
			var n := Node3D.new(); var tm: int = world.side.call(world.main.roster[i].team)
			for k in ["storm", "storm2"]: var m := _mi(funnel(k), _mat("water", tm, {"swirl": 2.2 if k == "storm" else 3.4, "density": 0.34, "twist": 1.5}), false); m.set_instance_shader_parameter("seed", randf() * 9); n.add_child(m)
			_light(n, tm, 1.3, 6.5, 0.7); add_child(n); storms[i] = n; n.scale = Vector3.ONE * 0.2
		elif not on and storms.has(i): _bye(storms[i], 0.3); storms.erase(i)
		if storms.has(i): var n: Node3D = storms[i]; n.position = Vector3(u.x, 0.05, u.y); n.rotation.y -= dt * 2.6; n.scale = n.scale.lerp(Vector3.ONE * (1.0 if u.st > 3 else 0.86 + 0.08 * sin(t * 9)), 1.0 - exp(-dt * 7))
		_mill(i, u, dt)
		if u.fl & Sim.ALIVE and u.fl & Sim.WET and randf() < dt * 14: puff("spray", Vector3(u.x, 0.2, u.y))
		if u.fl & Sim.ALIVE and u.hp / u.max < 0.4 and randf() < dt * 3.0: stain(Vector3(u.x + randfn(0, 0.2), 0, u.y + randfn(0, 0.2)), randf_range(0.25, 0.6))
		if u.fl & Sim.STUN and u.fl & Sim.ALIVE and randf() < dt * 16: puff("spark", Vector3(u.x, 1.4, u.y), Color(1.0, 0.86, 0.35))

# A Millwright's spin drags a little water round with it, low enough to see the fight over.
func _mill(i: int, u: Dictionary, dt: float) -> void:
	var on: bool = u.fl & Sim.SPIN and u.fl & Sim.ALIVE
	if on and not mills.has(i):
		var n := Node3D.new(); var tm: int = world.side.call(world.main.roster[i].team)
		for k in ["mill", "mill2"]: var m := _mi(funnel(k), _mat("water", tm, {"swirl": 3.0, "density": 0.45, "twist": 1.2} if tm else {"swirl": 3.0, "density": 0.45, "twist": 1.2, "col": Color("35c4f0")}), false); m.set_instance_shader_parameter("seed", randf() * 9); n.add_child(m)
		n.scale = Vector3.ONE * 0.3; add_child(n); mills[i] = n
	if not mills.has(i): return
	var n: Node3D = mills[i]; n.position = Vector3(u.x, 0.06, u.y); n.rotation.y -= dt * 11.0; n.scale = n.scale.lerp(Vector3.ONE * (1.0 if on else 0.2), min(1.0, dt * 14)); n.visible = on or n.scale.x > 0.3
	if on and randf() < dt * 26: var a := randf() * TAU; puff("drops", n.position + Vector3(cos(a) * 3.0, 0.6, sin(a) * 3.0), Color.WHITE, Vector3(sin(a), 0.7, -cos(a)))
# A teleport's water: a figure of it where somebody left, tearing away upwards, and one drawn together where they arrive.
func vapor(p: Vector3, team: int, come: bool) -> void:
	if not bodies.has("figure"): bodies.figure = _funnel(0.44, 0.17, 2.75, 0.1)
	var m := _mi(bodies.figure, _mat("vapor", team), false); m.set_meta("free", true); m.position = Vector3(p.x, 0.05, p.z); m.extra_cull_margin = 3.0; add_child(m)
	m.set_instance_shader_parameter("come", float(come)); m.set_instance_shader_parameter("seed", randf() * TAU); m.set_instance_shader_parameter("k", 0.0)
	_until(m, 0.26 if come else 0.55, func(k): m.set_instance_shader_parameter("k", k))
var _sm: ShaderMaterial
func _swirl_mat() -> ShaderMaterial:
	if _sm == null: _sm = ShaderMaterial.new(); _sm.shader = load("res://shaders/water.gdshader"); _sm.set_shader_parameter("col", Color(0.45, 1.0, 0.85)); _sm.set_shader_parameter("swirl", 5.0); _sm.set_shader_parameter("twist", 2.0); _sm.set_shader_parameter("density", 2.2)
	return _sm
var _bm: StandardMaterial3D
func _bead() -> StandardMaterial3D:
	if _bm == null: _bm = StandardMaterial3D.new(); _bm.albedo_color = Color(0.1, 0.3, 0.28); _bm.roughness = 0.1; _bm.emission_enabled = true; _bm.emission = Color(0.4, 1.0, 0.85); _bm.emission_energy_multiplier = 3.0
	return _bm
# Puddles, geysers and bombs: first the warning, then the burst, then nothing.
func _field(q: Dictionary, seen: Dictionary) -> void:
	var R: float = {"puddle": Sim.PUDDLE_R, "geyser": Sim.GEYSER_R, "bomb": Sim.BOMB_R}[q.k]
	var n := _keep(seen, "f%d" % q.id, func():
		var b := Node3D.new(); b.position = Vector3(q.x, 0, q.y)
		var pm := PlaneMesh.new(); pm.size = Vector2.ONE * R * 2.08; var g := _mi(pm, _mat("pool" if q.k == "puddle" else "basin", q.team), false); g.position.y = 0.09; b.add_child(g); _light(b, q.team, 2.0, R * 2.0, 0.9)
		var rm := PlaneMesh.new(); rm.size = Vector2.ONE * R * 2.38; var ring := _mi(rm, _mat("ring", q.team), false); ring.position.y = 0.1; b.add_child(ring)
		if q.k == "geyser": var c := _mi(funnel("geyser"), _mat("water", q.team, {"swirl": 1.2, "twist": 1.0, "density": 1.0}), false); c.scale = Vector3(1, 0.01, 1); b.add_child(c); b.set_meta("col", c)
		if q.k == "bomb":
			var sm := SphereMesh.new(); sm.radius = 0.55; sm.height = 1.1; var c := _mi(sm, _mat("water", q.team, {"swirl": 2.0, "twist": 3.0, "density": 1.8}), true); var core := SphereMesh.new(); core.radius = 0.3; core.height = 0.6; c.add_child(_mi(core, _bead(), false)); b.add_child(c); b.set_meta("ball", c)
		return b)
	var k: float = clampf(q.t / q.d, 0, 1); var after: float = maxf(0.0, q.t - q.d); var ring: Node3D = n.get_child(2)
	match q.k:
		"puddle": var e := clampf(after / 0.14, 0.12, 1); n.scale = Vector3(e, 1, e); n.get_child(0).set_instance_shader_parameter("life", 0.55 - after); ring.visible = after < 0.3; n.get_child(1).light_energy = (4.5 + 1.0 * sin(t * 37.0) + 0.6 * sin(t * 61.0)) * clampf(1 - after / 0.55, 0, 1)
		"geyser":
			n.get_child(0).scale = Vector3.ONE * (0.35 + 0.65 * k); n.get_child(0).set_instance_shader_parameter("life", 0.8 - after); var c: Node3D = n.get_meta("col"); ring.visible = after < 0.2
			c.visible = after > 0; c.scale = Vector3(1, clampf(sin(minf(1.0, after / 0.8) * PI) * 1.15, 0.01, 1.0), 1); n.get_child(1).light_energy = 2.0 + 3.0 * k * clampf(1 - after / 0.8, 0, 1)
			if after == 0 and randf() < 0.35: puff("spray", Vector3(q.x + randfn(0, 0.9), 0.1, q.y + randfn(0, 0.9)))
		"bomb":
			n.get_child(0).visible = false; var c: Node3D = n.get_meta("ball"); c.visible = after == 0; ring.scale = Vector3.ONE * (1.25 - 0.25 * k)
			c.global_position = Vector3(lerpf(q.x0, q.x, k), 1.6 * (1 - k) + 0.3 + sin(k * PI) * (1.5 + 5.5 * (q.d - 0.4)), lerpf(q.y0, q.y, k)); c.rotation = Vector3(q.t * 6.6, q.t * 4.2, 0)

func bolt(a: Vector3, b: Vector3, c: Color) -> void:
	var n := maxi(3, int(a.distance_to(b) / 0.9)); var prev := a; var side := (b - a).cross(Vector3.UP).normalized()
	for i in range(1, n + 1):
		var p := a.lerp(b, i / float(n))
		if i < n: p += side * randfn(0, 0.4) + Vector3(0, randfn(0, 0.3), 0)
		_streak(prev, p, 0.42, c, 0.17); prev = p
func _streak(a: Vector3, b: Vector3, w: float, c: Color, life: float, kind := 1.0) -> void:
	var x := b - a
	if x.length() < 0.05: return
	var mid := (a + b) / 2; var y: Vector3 = (world.cam.global_position - mid).normalized(); var z := x.normalized().cross(y).normalized(); y = z.cross(x.normalized())
	burst(kind, mid, Vector2(x.length() * 1.06, w), c, life, Basis(x.normalized(), y, z))
func event(e: Array, s: Dictionary) -> void:
	match e[0]:
		"hit":
			var p := Vector3(e[1], 1.35, e[2]); var amt: float = e[3]; var by := int(e[5]); var dir := Vector3.UP
			if by >= 0 and by < s.u.size(): dir = (Vector3(e[1] - s.u[by][0], 0.9, e[2] - s.u[by][1]).normalized() + Vector3(0, 0.5, 0))
			if world.fighters[int(e[4])] is Dummy: # straw, not blood
				puff("chips", p, Color.WHITE, dir)
				if amt > 80: puff("dust", p)
				if by >= 0 and by < s.u.size() and world.main.roster[by].cls == "fossil": puff("spray", p, Color.WHITE, dir)
				return
			if amt > 25: puff("blood", p, Color.WHITE, dir); stain(p + dir * randf_range(0.3, 1.6), clampf(amt / 95.0, 0.7, 2.4))
			if amt > 80: puff("mist", p)
			if by >= 0 and by < s.u.size() and world.main.roster[by].cls == "fossil": puff("spray", p, Color.WHITE, dir)
			if amt > 200: puff("gush", p, Color.WHITE, dir); fling(p, dir, 2)
		"phit": puff("blood", Vector3(e[1], 1.6 if e[5] else 0.7, e[2])); puff("spray", Vector3(e[1], 1.0, e[2]))
		"kill":
			var p := Vector3(e[3], 1.2, e[4]); puff("gush", p); puff("gush", p + Vector3(0, 0.6, 0)); puff("mist", p); puff("mist", p + Vector3(0.3, 0.3, 0)); fling(p, Vector3.UP, 9)
			for i in 7: stain(p + Vector3(randfn(0, 1.2), 0, randfn(0, 1.2)), randf_range(1.2, 3.4))
		"tele":
			var tm: int = world.side.call(world.main.roster[int(e[5])].team); var c := col(tm); var a := Vector3(e[1], 0.5, e[2]); var b := Vector3(e[3], 0.5, e[4])
			puff("steam", a + Vector3(0, 1.0, 0)); vapor(b, tm, true); puff("drops", b); glow(b + Vector3(0, 1.4, 0), c, 2.0, 6, 0.3)
			burst(0, b * Vector3(1, 0, 1) + Vector3(0, 0.12, 0), Vector2(3.0, 3.0), c, 0.3, Basis.IDENTITY, 0.3)
		"swell":
			var c := col(world.side.call(int(e[3]))); var p := Vector3(e[1], 0.3, e[2]); burst(0, p * Vector3(1, 0, 1) + Vector3(0, 0.12, 0), Vector2.ONE * Sim.SWELL_R * 2.3, c, 0.45)
			for i in 3: var a := i * TAU / 3 + randf(); puff("spray", p + Vector3(cos(a), 0, sin(a)) * 1.1, Color.WHITE, Vector3(cos(a), 0.9, sin(a)))
		"cast":
			var i := int(e[1]); var u = s.u[i]; var c := col(world.side.call(world.main.roster[i].team)); var id: String = Sim.CLASSES[world.main.roster[i].cls].skills[int(e[2])].id
			if id == "tele": vapor(Vector3(u[0], 0, u[1]), world.side.call(world.main.roster[i].team), false); puff("steam", Vector3(u[0], 0.7, u[1])) # the water is there before the body has gone
			if id in ["tusk", "wave", "ammo", "spout", "storm", "levi", "geyser", "bomb", "lamp", "puddle"]:
				var p := Vector3(u[0] + cos(u[3]) * 0.8, 1.6, u[1] + sin(u[3]) * 0.8); glow(p, c, 4, 6, 0.3); puff({"spout": "spray", "storm": "spray", "levi": "spray", "geyser": "spray", "bomb": "spray", "lamp": "spark", "puddle": "spark"}.get(id, "spray"), p, c)
		"zap":
			var c := col(world.side.call(int(e[5]))); var a := Vector3(e[1], 1.5, e[2]); var b := Vector3(e[3], 1.3, e[4]); bolt(a, b, c.lerp(Color.WHITE, 0.25)); bolt(a, b, c); puff("spark", b, c.lerp(Color.WHITE, 0.4)); glow(b, c, 3.5, 7, 0.16)
		"boom":
			var p := Vector3(e[2], 0.14, e[3]); burst(0, p, Vector2.ONE * float(e[4]) * 2.6, Color(1, 0.72, 0.42), 0.5); burst(3, p, Vector2(40, 40), Color(1.0, 0.8, 0.5), 0.6); puff("dust", p); puff("dust", p + Vector3(0.6, 0, 0.3)); puff("chips", p)
		"burst":
			var c := col(world.side.call(int(e[4]))); var p := Vector3(e[2], 0.3, e[3])
			match e[1]:
				"puddle":
					glow(p + Vector3(0, 0.8, 0), c, 5, 8, 0.3); burst(0, p * Vector3(1, 0, 1) + Vector3(0, 0.12, 0), Vector2.ONE * Sim.PUDDLE_R * 2.3, c, 0.4)
					for i in 5: var a := i * TAU / 5 + randf(); var q := p + Vector3(cos(a), 0, sin(a)) * Sim.PUDDLE_R * 0.8; bolt(p, q, c); puff("spray", q)
				"geyser": glow(p + Vector3(0, 2, 0), c, 5, 9, 0.5); burst(0, p * Vector3(1, 0, 1) + Vector3(0, 0.12, 0), Vector2.ONE * Sim.GEYSER_R * 2.4, c, 0.5); for i in 5: puff("spray", p + Vector3(randfn(0, 0.8), i * 0.9, randfn(0, 0.8)))
				"bomb":
					glow(p + Vector3(0, 1, 0), c, 6, 9, 0.35); burst(0, p * Vector3(1, 0, 1) + Vector3(0, 0.12, 0), Vector2.ONE * Sim.BOMB_R * 2.5, c.lerp(Color.WHITE, 0.3), 0.45); puff("dust", p); puff("spark", p, c)
					for i in 6: var a := i * TAU / 6; puff("spray", p + Vector3(cos(a), 0.2, sin(a)) * 1.2, Color.WHITE, Vector3(cos(a), 1.2, sin(a)))
		"stun": var u = s.u[int(e[1])]; puff("spark", Vector3(u[0], 1.6, u[1]), Color(1.0, 0.86, 0.35))
		"puff" when wet_at(e[1], e[2]): puff("spray", Vector3(e[1], 0.9, e[2])); puff("spray", Vector3(e[1], 0.4, e[2])); puff("drops", Vector3(e[1], 1.2, e[2]))
		"puff": puff("dust", Vector3(e[1], 0.6, e[2])); puff("spray", Vector3(e[1], 0.6, e[2]))
		"block" when wet_at(e[1], e[2]): puff("spray", Vector3(e[1], 1.2, e[2])); puff("drops", Vector3(e[1], 1.2, e[2]))
		"block": puff("chips", Vector3(e[1], 1.2, e[2])); puff("spark", Vector3(e[1], 1.2, e[2]), Color(1, 0.8, 0.5))
		"bite":
			var n = live.get("m%d" % int(e[1]))
			if n: n.rotation.y = atan2(e[2] - n.position.x, e[3] - n.position.z); n.get_meta("an").stop(); n.get_meta("an").play("bite", 0.05)
		"pet": var p := Vector3(e[1], 0.15, e[2]); puff("spray", p); burst(0, p, Vector2(6, 6), Color(0.5, 0.7, 0.8), 0.5)
		"petdead": var p := Vector3(e[1], 0.8, e[2]); puff("gush", p); puff("spray", p); stain(p, 2.6); fling(p, Vector3.UP, 6)
