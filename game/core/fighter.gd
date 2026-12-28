extends Node3D
# One fighter: a skinned body with cloth that swings, animated from the state of the match.
const Sim = preload("res://core/sim.gd")
const Mats = preload("res://core/mats.gd")
const Ease = preload("res://core/ease.gd")
const Cloth = preload("res://core/cloth.gd")
const SCALE := 1.36
const CREW := [Color("3f8cff"), Color("ff4650")]
const STIFF := {"skirt": 2.2, "over": 2.0, "sash": 1.4, "cape": 1.3, "hair": 1.6, "hairs": 1.8, "rag": 0.5, "hang": 0.5}
var world
var cls := ""
var body: Node3D
var mesh: MeshInstance3D
var skel: Skeleton3D
var anim: AnimationPlayer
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
var sheets := -1 # where this fighter's cloth is worked out, or -1 when the bones in it swing instead
const DASH := 0.15 # a teleport is over at once; the body swims after it for this long
const RISE := 0.27 # it glides on, kicking, and then starts to come up
const STAND := 0.56
const GLIDE := 0.7 # the last stretch, in metres, taken gently
var dash_t := INF
var dash_from := Vector3.ZERO
var dash_yaw := 0.0
var pitch := 0.0 # how far it lies forward in the water
var easer: Ease
var staggered := false
var jumping := false
var tilt := Vector2.ZERO # leaning into a run and out of a stop
var unwind := 0.0 # what is left of the last turn when a spin ends
var lean_to := Vector3.ZERO
static var eased := {} # models whose clips have been evened out; holding them also keeps them loaded
const WAKE := 0.2 # seconds the blade leaves its crescent behind it

func setup(c: String, is_foe: bool, is_me: bool, w) -> void:
	cls = c; foe = is_foe; mine = is_me; world = w
	team_col = CREW[int(foe)]
	var scene: PackedScene = load("res://art/models/%s.glb" % cls)
	body = scene.instantiate(); body.scale = Vector3.ONE * SCALE; add_child(body)
	mesh = body.find_children("*", "MeshInstance3D", true, false)[0]; skel = body.find_children("*", "Skeleton3D", true, false)[0]; anim = body.find_children("*", "AnimationPlayer", true, false)[0]
	for i in mesh.mesh.get_surface_count(): mesh.set_surface_override_material(i, Mats.wear(mesh.mesh.surface_get_material(i).resource_name, cls))
	mesh.layers = 2; mesh.extra_cull_margin = 2.0; mesh.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	mesh.set_instance_shader_parameter("team", team_col)
	if not eased.has(cls):
		eased[cls] = scene; even_out(anim, 6 if cls == "lamp" else 2) # the lamp is thrown in a fifth of a second
		if cls == "mill": # his two great swings are drawn by tools/art/swing.gd
			var own := anim.get_animation_library(""); var drawn: AnimationLibrary = load("res://art/models/mill_swings.res")
			for n in drawn.get_animation_list(): own.remove_animation(n); own.add_animation(n, drawn.get_animation(n))
	for n in ["idle", "run", "whirl", "stun"]:
		if anim.has_animation(n): anim.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	anim.play("idle"); anim.seek(randf() * 2.0)
	tip_bone = skel.find_bone("weapon")
	easer = Ease.new(); skel.add_child(easer); easer.learn(skel) # before the cloth, which hangs from the result
	_cloth(); set_cloth(world == null or world.real_cloth)
	if cls == "mill":
		trail = MeshInstance3D.new(); trail_mesh = ImmediateMesh.new(); trail.mesh = trail_mesh; trail.top_level = true; trail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var t := ShaderMaterial.new(); t.shader = load("res://shaders/trail.gdshader"); t.set_shader_parameter("col", team_col); trail.material_override = t; add_child(trail)

# Some clips swing a hand or an arm most of the way round in one frame. Spread such jumps over the frames on either side:
# the blow still lands at the same moment.
static func even_out(an: AnimationPlayer, passes: int) -> void:
	for n in ["cast", "cast2", "slice", "vault", "tele", "die"]:
		if an.has_animation(n): even_out_one(an.get_animation(n), passes)
static func even_out_one(a: Animation, passes: int) -> void:
	const HZ := 60.0
	const W := [0.24, 0.20, 0.12, 0.06]
	var N := int(ceil(a.length * HZ))
	for tr in a.get_track_count():
		if a.track_get_type(tr) != Animation.TYPE_ROTATION_3D: continue
		var q: Array[Quaternion] = []; var worst := 0.0
		for i in N + 1:
			var r := a.rotation_track_interpolate(tr, minf(i / HZ, a.length))
			if i and r.dot(q[i - 1]) < 0: r = -r # a turn has two names: keep to the one that carries on from the last, or the average goes the long way round
			q.append(r)
			if i: worst = maxf(worst, q[i - 1].angle_to(r))
		if worst < 0.3: continue
		for _pass in passes:
			var o: Array[Quaternion] = []
			for i in N + 1:
				var v := Vector4.ZERO
				for d in range(-3, 4):
					var p := q[clampi(i + d, 0, N)]; var w: float = W[absi(d)]
					v += Vector4(p.x, p.y, p.z, p.w) * w
				v = v.normalized(); o.append(Quaternion(v.x, v.y, v.z, v.w))
			q = o
		for k in range(a.track_get_key_count(tr) - 1, -1, -1): a.track_remove_key(tr, k)
		for i in N + 1: a.rotation_track_insert_key(tr, minf(i / HZ, a.length), q[i])

func _cloth() -> void:
	if cloth: skel.remove_child(cloth); cloth.free(); cloth = null
	var ch := []; var real := Cloth.spec(cls).map(func(q): return q.name) if sheets >= 0 else []
	for i in skel.get_bone_count():
		var n := skel.get_bone_name(i)
		var us := n.rfind("_")
		if us < 0 or n.substr(us + 1) != "0": continue
		var b := n.substr(0, us); var e := 0
		while skel.find_bone("%s_%d" % [b, e + 1]) >= 0: e += 1
		if e > 0 and not real.any(func(q): return b.begins_with(q) and b.substr(q.length()).is_valid_int()): ch.append([n, "%s_%d" % [b, e], b.rstrip("0123456789")])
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

# Real cloth (core/cloth.gd) where the card can do it. The springs in the sheets then stand still, so both do not pull at once.
func set_cloth(on: bool) -> void:
	if skel == null: return
	var c = Cloth.get_one() if on else null
	if (sheets >= 0) == (c != null): return
	if c: sheets = c.wear(self, skel, mesh, cls)
	else: _undress()
	_cloth()
	mesh.set_instance_shader_parameter("cloth_at", float(sheets))
func _undress() -> void:
	if sheets >= 0 and Cloth.one: Cloth.one.take_off(sheets)
	sheets = -1
func _exit_tree() -> void: _undress()
func param(k: String, v) -> void: mesh.set_instance_shader_parameter(k, v)
func act(n: String, secs := 0.0, blend := 0.12) -> void:
	if not anim.has_animation(n): return
	var len := anim.get_animation(n).length
	if n != "tele" and dash_t < INF: dash_t = maxf(dash_t, STAND - 0.1) # anything else you do brings you straight up
	anim.speed_scale = 1.0; anim.play(n, 0.0, len / secs if secs > 0 else 1.0); anim.seek(0.0); easer.go(blend); acting = secs if secs > 0 else len
func cast(id: String) -> void:
	var t: float = Sim.CLASSES[cls].skills.filter(func(s): return s.id == id)[0].cast
	match id:
		"whirl", "tele": pass
		"vault": act("vault", 0.84, 0.12); trail_on = 0.8 # comes down as he lands, at 0.62
		"slice": act("slice", 0.92, 0.1); trail_on = 0.8 # the damage lands at 0.44 and shows on them a moment later, as the blade gets there
		"puddle", "levi", "geyser", "storm", "wave", "ammo": act("cast2" if anim.has_animation("cast2") else "cast", t); charge = 1.0
		_: act("cast", t); charge = 1.0
func jumped(a: Vector3, b: Vector3) -> void:
	trail_pts.clear(); dash_t = INF; act("tele", 0.66, 0.06); charge = 1.4; last = Vector3.INF; jumping = true
	if a.distance_to(b) > 1.0 and not spinning: dash_t = 0.0; dash_from = a; dash_yaw = atan2(b.x - a.x, b.z - a.z)
	else: anim.seek(0.36, true); acting = 0.3 # nowhere to swim to: only come up
# Dive in, swim to where you already are, and rise out of it into your stance.
func _swim(dt: float) -> void:
	if spinning or not alive: dash_t = INF
	if dash_t == INF:
		if pitch > 0 or body.position != Vector3.ZERO: pitch = 0.0; body.position = Vector3.ZERO
		return
	var was := dash_t; dash_t += dt
	var k := clampf(dash_t / DASH, 0, 1); pitch = 1.38 * (1.0 - smoothstep(RISE, STAND, dash_t))
	if k < 1: rotation.y = dash_yaw
	# it turns about its middle, a metre up, and dips a little on the way
	var lie := sin(pitch); var way := dash_from - position; var off := way * (1.0 - k) + way.normalized() * minf(GLIDE, way.length()) * k * (1.0 - smoothstep(DASH, RISE + 0.12, dash_t)); off.y = 0.75 * lie - 0.25 * sin(k * PI)
	body.position = Basis(Vector3.UP, -rotation.y) * off + Vector3(0, 0, -1.15 * lie)
	if cloth:
		cloth.active = k >= 1 # springs cannot follow anything this fast: let it lie along the body
		if was < DASH and k >= 1: cloth.reset()
	if was < DASH and k >= 1 and sheets >= 0: Cloth.one.fresh(sheets)
	if was < DASH and k >= 1: world.fx.surface(position, team_col)
	if was < RISE and dash_t >= RISE: world.fx.puff("drops", position + Vector3(0, 0.8, 0))
	if dash_t > STAND: dash_t = INF
func hit(amt: float) -> void:
	flash = clampf(amt / 300.0, 0.25, 1.0)
	lean_to = Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized() * clampf(amt / 700.0, 0.04, 0.22)
	if acting <= 0.05 and not spinning and amt > 40: act("hit", 0.3, 0.1)
func die(_by: int) -> void:
	alive = false; spinning = false; _swim(0.0); body.rotation = Vector3.ZERO; if cloth: cloth.active = true
	param("team", Color(team_col, 0.0)) # the dead belong to nobody
	act("die", 1.1, 0.1); hurt = 1.0; trail_on = 0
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
	elif dt > 0:
		var v := (p - last) / dt; var was_speed := speed; speed = lerpf(speed, v.length(), 1.0 - exp(-dt * 18))
		tilt.x = lerpf(tilt.x, clampf(speed * 0.006 + (speed - was_speed) / dt * 0.0016, -0.12, 0.16), 1.0 - exp(-dt * 10))
	if last != Vector3.INF and last.distance_to(p) > 3.0: jumping = true
	last = p
	if u.fl & Sim.VAULT: p.y = sin(clampf(u.vt, 0, 1) * PI) * 3.2
	position = p
	if jumping: # cloth and hair start afresh here instead of being dragged across the map
		jumping = false
		if cloth: cloth.reset()
		if sheets >= 0: Cloth.one.fresh(sheets)
	hurt = 1.0 - u.hp / u.max
	# Caught by a heavy blow: the body folds and the spell is gone.
	var rec: bool = u.fl & Sim.RECOVER and not u.fl & Sim.SPIN and not u.fl & Sim.STUN
	if rec and not staggered and gone < 0.3: act("hit", 0.45, 0.1); flash = 1.0
	staggered = rec
	var was := spinning
	spinning = (u.fl & Sim.SPIN) != 0
	var yaw: float = PI / 2 - u.face
	if spinning:
		spin = fmod(spin - TAU / Sim.SPIN_EVERY * dt, TAU); trail_on = 0.1
		if not was: act("whirl", 0, 0.1); spin = rotation.y - TAU / Sim.SPIN_EVERY * dt
		rotation.y = spin; acting = 0; unwind = 0.0
	else:
		if was: # come out of the turn the way it was going instead of whipping back
			if acting <= 0: anim.play("run" if speed > 2 else "idle", 0.0); easer.go(0.22)
			unwind = fposmod(rotation.y - yaw, TAU)
		if unwind > 0.02:
			unwind = maxf(0.0, unwind - minf(TAU / Sim.SPIN_EVERY, unwind * 16.0 + 1.0) * dt); rotation.y = yaw + unwind
		else:
			unwind = 0.0; var y0 := rotation.y; rotation.y = lerp_angle(rotation.y, yaw, 1.0 - exp(-dt * 22))
			if dt > 0: tilt.y = lerpf(tilt.y, clampf(-angle_difference(y0, rotation.y) / dt * 0.012 * minf(1.0, speed / 8.0), -0.12, 0.12), 1.0 - exp(-dt * 10))
	pose(dt, speed, u)

func pose(dt: float, sp: float, u: Dictionary) -> void:
	acting = max(0.0, acting - dt)
	if sp > 2.0 and anim.current_animation == "tele" and dash_t > RISE + 0.12: acting = 0.0; dash_t = maxf(dash_t, STAND - 0.1) if dash_t < INF else INF # already running: get up and run
	# Free to run again and already moving: let the legs go, or the body skates along in the end of the last skill.
	if acting > 0 and not (anim.assigned_animation == "slice" and acting > 0.32) and dash_t == INF and sp > 4.0 and not alive_busy(u.fl) and anim.assigned_animation in ["cast", "cast2", "slice", "vault", "hit", "tele"]: acting = 0.0
	if acting <= 0 and not spinning:
		var going := sp > (1.4 if anim.assigned_animation == "run" else 2.4) # two limits, so a slow step does not flicker between them
		var n := "stun" if u.fl & Sim.STUN and sp < 2 else ("run" if going else "idle")
		if anim.current_animation != n: anim.play(n, 0.0); easer.go(0.2)
		anim.speed_scale = clampf(sp / 8.5, 0.8, 1.75) if n == "run" else 1.0
	else: anim.speed_scale = 1.0
	lean_to = lean_to.lerp(Vector3.ZERO, 1.0 - exp(-dt * 10)); lean = lean.lerp(lean_to, 1.0 - exp(-dt * 30))
	if spinning: tilt = tilt.lerp(Vector2.ZERO, 1.0 - exp(-dt * 10))
	_swim(dt); body.rotation = Vector3(lean.x + tilt.x + pitch, 0, lean.z + tilt.y)
	fade(dt); _trail(dt)
func alive_busy(fl: int) -> bool: return (fl & (Sim.BUSY | Sim.VAULT | Sim.STUN | Sim.RECOVER | Sim.SPIN)) != 0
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
	var last_i := trail_pts.size() - 1; var fine := 1 if spinning else 4 # round between the frames, however few there are
	for i in last_i * fine + 1:
		var j := mini(i / fine, last_i - 1); var w := float(i - j * fine) / fine
		var o: Array = trail_pts[maxi(j - 1, 0)]; var p: Array = trail_pts[j]; var q: Array = trail_pts[j + 1]; var r: Array = trail_pts[mini(j + 2, last_i)]
		var k: float = 1.0 - (now - lerpf(p[2], q[2], w)) / wake
		for e in 2:
			trail_mesh.surface_set_color(Color(1, 1, 1, k)); trail_mesh.surface_set_uv(Vector2(k, e)); trail_mesh.surface_add_vertex(p[e].cubic_interpolate(q[e], o[e], r[e], w))
	trail_mesh.surface_end()
