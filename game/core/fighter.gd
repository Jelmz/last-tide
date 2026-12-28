extends Node3D
# One fighter: a skinned body with cloth that swings, animated from the state of the match.
const Sim = preload("res://core/sim.gd")
const Mats = preload("res://core/mats.gd")
const SCALE := 1.36
const CREW := [Color("3f8cff"), Color("ff4650")]
const STIFF := {"skirt": 2.2, "over": 2.0, "sash": 1.4, "cape": 1.3, "hair": 1.6, "hairs": 1.8, "rag": 0.5, "hang": 0.5}
var world
var cls := ""
var body: Node3D
var mesh: MeshInstance3D
var skel: Skeleton3D
var anim: AnimationPlayer
var ring: MeshInstance3D
var team_col := Color(0.1, 0.35, 1.0)
var foe := false
var mine := false
var last := Vector3.INF
var speed := 0.0
var acting := 0.0 # an animation that must finish first
var spin := 0.0
var spinning := false
var alive := true
var gone := 0.0
var flash := 0.0
var charge := 0.0
var hurt := 0.0
var lean := Vector3.ZERO
var trail: MeshInstance3D
var trail_mesh: ImmediateMesh
var trail_pts := []
var trail_t := 0.0
var trail_on := 0.0
var tip_bone := -1
var cloth: SpringBoneSimulator3D
var husk: Node3D # a second body, kept ready: what a teleport leaves burning behind it
var husk_skel: Skeleton3D
var husk_mesh: MeshInstance3D
var staggered := false
var jumping := false
const WAKE := 0.2 # seconds the blade leaves its crescent behind it

func setup(c: String, is_foe: bool, is_me: bool, w) -> void:
	cls = c; foe = is_foe; mine = is_me; world = w
	team_col = CREW[int(foe)]
	body = load("res://art/models/%s.glb" % cls).instantiate(); body.scale = Vector3.ONE * SCALE; add_child(body)
	mesh = body.find_children("*", "MeshInstance3D", true, false)[0]; skel = body.find_children("*", "Skeleton3D", true, false)[0]; anim = body.find_children("*", "AnimationPlayer", true, false)[0]
	for i in mesh.mesh.get_surface_count(): mesh.set_surface_override_material(i, Mats.wear(mesh.mesh.surface_get_material(i).resource_name, cls))
	mesh.layers = 2; mesh.extra_cull_margin = 2.0; mesh.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mesh.set_instance_shader_parameter("team", team_col)
	for n in ["idle", "run", "whirl", "stun"]:
		if anim.has_animation(n): anim.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	anim.play("idle"); anim.seek(randf() * 2.0)
	tip_bone = skel.find_bone("weapon")
	_cloth(); _husk()
	ring = MeshInstance3D.new(); var q := PlaneMesh.new(); q.size = Vector2(2.7, 2.7); ring.mesh = q
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/ring.gdshader"); m.set_shader_parameter("col", team_col); m.set_shader_parameter("me", 1.0 if mine else 0.0); ring.material_override = m; ring.position.y = 0.07; ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(ring)
	if cls == "mill":
		trail = MeshInstance3D.new(); trail_mesh = ImmediateMesh.new(); trail.mesh = trail_mesh; trail.top_level = true; trail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var t := ShaderMaterial.new(); t.shader = load("res://shaders/trail.gdshader"); t.set_shader_parameter("col", team_col); trail.material_override = t; add_child(trail)

func _cloth() -> void:
	var ch := []
	for i in skel.get_bone_count():
		var n := skel.get_bone_name(i)
		var us := n.rfind("_")
		if us < 0 or n.substr(us + 1) != "0": continue
		var b := n.substr(0, us); var e := 0
		while skel.find_bone("%s_%d" % [b, e + 1]) >= 0: e += 1
		if e > 0: ch.append([n, "%s_%d" % [b, e], b.rstrip("0123456789")])
	if ch.is_empty(): return
	var s := SpringBoneSimulator3D.new(); cloth = s; skel.add_child(s); s.setting_count = ch.size()
	for i in ch.size():
		s.set_root_bone_name(i, ch[i][0]); s.set_end_bone_name(i, ch[i][1])
		s.set_stiffness(i, STIFF.get(ch[i][2], 1.0)); s.set_drag(i, 0.45); s.set_gravity(i, 0.6 if ch[i][2] == "hang" else 0.22); s.set_gravity_direction(i, Vector3.DOWN); s.set_radius(i, 0.03); s.set_enable_all_child_collisions(i, not ch[i][2] in ["rag", "hang", "hair", "hairs"])
	for q in [["L_Thigh", 0.085, 0.5], ["R_Thigh", 0.085, 0.5], ["L_Calf", 0.065, 0.48], ["R_Calf", 0.065, 0.48]]:
		var b := skel.find_bone(q[0])
		if b < 0: continue
		var c := SpringBoneCollisionCapsule3D.new(); c.radius = q[1]; c.height = q[2]; c.bone_name = q[0]; s.add_child(c)
		# lie the capsule along the bone
		var kid := -1
		for k in skel.get_bone_children(b):
			if not "_0" in skel.get_bone_name(k): kid = k; break
		if kid >= 0:
			var d := skel.get_bone_rest(kid).origin
			c.position_offset = d * 0.5; c.rotation_offset = Quaternion(Vector3.UP, d.normalized())

func _husk() -> void:
	husk = load("res://art/models/%s.glb" % cls).instantiate(); husk.top_level = true; husk.visible = false
	for a in husk.find_children("*", "AnimationPlayer", true, false): a.free()
	add_child(husk); husk_mesh = husk.find_children("*", "MeshInstance3D", true, false)[0]; husk_skel = husk.find_children("*", "Skeleton3D", true, false)[0]
	for i in husk_mesh.mesh.get_surface_count(): husk_mesh.set_surface_override_material(i, mesh.get_surface_override_material(i))
	husk_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; husk_mesh.layers = 2; husk_mesh.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; husk_mesh.set_instance_shader_parameter("team", team_col)
func leave_husk(at: Vector3) -> void:
	for i in skel.get_bone_count(): husk_skel.set_bone_pose(i, skel.get_bone_pose(i))
	husk.global_transform = Transform3D(Basis(Vector3.UP, rotation.y).scaled(Vector3.ONE * SCALE), at); husk.visible = true; husk_mesh.set_instance_shader_parameter("hurt", hurt)
	world.fx._until(husk, 0.3, func(k): husk_mesh.set_instance_shader_parameter("gone", 0.12 + k))
func param(k: String, v) -> void: mesh.set_instance_shader_parameter(k, v)
func act(n: String, secs := 0.0, blend := 0.06) -> void:
	if not anim.has_animation(n): return
	var len := anim.get_animation(n).length
	anim.stop(true); anim.play(n, blend, len / secs if secs > 0 else 1.0); acting = secs if secs > 0 else len
func cast(id: String) -> void:
	var t: float = Sim.CLASSES[cls].skills.filter(func(s): return s.id == id)[0].cast
	match id:
		"whirl", "tele": pass
		"vault": act("vault", 0.72, 0.05)
		"slice": act("slice", 1.0, 0.05); trail_on = 0.8
		"puddle", "levi", "geyser", "storm", "wave", "ammo": act("cast2" if anim.has_animation("cast2") else "cast", t); charge = 1.0
		_: act("cast", t); charge = 1.0
func jumped(a: Vector3, _b: Vector3) -> void:
	trail_pts.clear()
	if a.distance_squared_to(world.focus3) < 2500: leave_husk(a)
	gone = 0.85; act("tele", Sim.CLASSES[cls].cast * 0.95, 0.0); charge = 1.4; last = Vector3.INF; jumping = true
func hit(amt: float) -> void:
	flash = clampf(amt / 120.0, 0.35, 1.0)
	lean = Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized() * clampf(amt / 700.0, 0.04, 0.22)
	if acting <= 0.05 and not spinning and amt > 40: act("hit", 0.3, 0.03)
func die(_by: int) -> void:
	alive = false; spinning = false; body.rotation.y = 0; act("die", 1.1, 0.05); ring.visible = false; hurt = 1.0; trail_on = 0
	# they do not leave in one piece
	var limb: Array = [["Head"], ["L_UpperArm"], ["R_Forearm"], ["L_Calf"], ["Head", "L_UpperArm"]][randi() % 5]
	for l in limb:
		var b := skel.find_bone(l)
		if b >= 0: world.fx.stump(self, b, skel.global_transform * skel.get_bone_global_pose(b).origin); skel.set_bone_pose_scale(b, Vector3.ONE * 0.001)

func show_state(u: Dictionary, dt: float, _own: bool) -> void:
	if not alive: finish(dt); return
	if not (u.fl & Sim.ALIVE):
		visible = u.fl & Sim.ALIVE or last != Vector3.INF
		finish(dt); return
	visible = true
	var p := Vector3(u.x, 0, u.y)
	if last == Vector3.INF or last.distance_to(p) > 3.0: speed = 0.0 if last == Vector3.INF else speed
	elif dt > 0: speed = lerpf(speed, last.distance_to(p) / dt, min(1.0, dt * 18))
	if last != Vector3.INF and last.distance_to(p) > 3.0: jumping = true
	last = p
	if u.fl & Sim.VAULT: p.y = sin(clampf(u.vt, 0, 1) * PI) * 3.2
	position = p
	if jumping: # cloth and hair start afresh here instead of being dragged across the map
		jumping = false
		if cloth: cloth.reset()
	hurt = 1.0 - u.hp / u.max
	# Caught by a heavy blow: the body folds and the spell is gone.
	var rec: bool = u.fl & Sim.RECOVER and not u.fl & Sim.SPIN and not u.fl & Sim.STUN
	if rec and not staggered and gone < 0.3: act("hit", 0.45, 0.03); flash = 1.0
	staggered = rec
	var was := spinning
	spinning = (u.fl & Sim.SPIN) != 0
	var yaw: float = PI / 2 - u.face
	if spinning:
		spin = fmod(spin - TAU / Sim.SPIN_EVERY * dt, TAU); trail_on = 0.1
		if not was: act("whirl", 0, 0.08); spin = rotation.y
		rotation.y = spin; acting = 0
	else:
		if was: anim.play("run" if speed > 2 else "idle", 0.14)
		rotation.y = lerp_angle(rotation.y, yaw, min(1.0, dt * 26))
	pose(dt, speed, u)

func pose(dt: float, sp: float, u: Dictionary) -> void:
	acting = max(0.0, acting - dt)
	if acting <= 0 and not spinning:
		var n := "stun" if u.fl & Sim.STUN and sp < 2 else ("run" if sp > 2.0 else "idle")
		if anim.current_animation != n: anim.play(n, 0.12)
		anim.speed_scale = clampf(sp / 8.5, 0.8, 1.75) if n == "run" else 1.0
	else: anim.speed_scale = 1.0
	lean = lean.lerp(Vector3.ZERO, min(1.0, dt * 9))
	body.rotation = Vector3(lean.x, 0, lean.z)
	fade(dt); _trail(dt)
func fade(dt: float) -> void:
	gone = max(0.0, gone - dt * 4.6); flash = max(0.0, flash - dt * 5.5); charge = max(0.0, charge - dt * 3.2)
	param("gone", gone); param("flash", flash); param("charge", charge); param("hurt", hurt)
func finish(dt: float) -> void: fade(dt); _trail(dt)
func _trail(dt: float) -> void:
	if trail == null: return
	trail_on = max(0.0, trail_on - dt); trail_t += dt
	var now: float = trail_t
	var wake := minf(WAKE, Sim.SPIN_EVERY * 0.7) if spinning else WAKE # a crescent, never a closed disc
	if trail_on > 0:
		var t := skel.global_transform * skel.get_bone_global_pose(tip_bone)
		var a := t * Vector3(0, 0, 2.0)
		var b := t * Vector3(0, 0, 0.5)
		if spinning: # the blade covers a lot of ground between frames: fill in the arc so the trail stays round
			for j in range(3, 0, -1):
				var back := Basis(Vector3.UP, TAU / Sim.SPIN_EVERY * dt * j / 4.0)
				trail_pts.append([position + back * (a - position), position + back * (b - position), now - dt * j / 4.0])
		trail_pts.append([a, b, now])
	while trail_pts.size() and now - trail_pts[0][2] > wake: trail_pts.pop_front()
	trail_mesh.clear_surfaces()
	if trail_pts.size() < 2: return
	trail_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in trail_pts.size():
		var q: Array = trail_pts[i]
		var k: float = 1.0 - (now - q[2]) / wake
		trail_mesh.surface_set_color(Color(1, 1, 1, k)); trail_mesh.surface_set_uv(Vector2(k, 0)); trail_mesh.surface_add_vertex(q[0])
		trail_mesh.surface_set_color(Color(1, 1, 1, k)); trail_mesh.surface_set_uv(Vector2(k, 1)); trail_mesh.surface_add_vertex(q[1])
	trail_mesh.surface_end()
