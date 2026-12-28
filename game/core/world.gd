extends Node3D
# The island and everything on it: light, weather, ruins, sea, fighters and their magic.
const Sim = preload("res://core/sim.gd")
const Prefs = preload("res://ui/prefs.gd")
const Mats = preload("res://core/mats.gd")
const Fighter = preload("res://core/fighter.gd")
const Fx = preload("res://core/fx.gd")
const CAM_DIR := Vector3(0.4545, 0.766, 0.4545) # from the ground up to the camera: 50 degrees

var main
var cam: Camera3D
var env: Environment
var moon: DirectionalLight3D
var fill: DirectionalLight3D
var sea: ShaderMaterial
var sky: ShaderMaterial
var ground: ShaderMaterial
var hero_light: OmniLight3D
var fx: Fx
var fighters: Array = []
var side: Callable
var me := -1
var focus3 := Vector3.ZERO
var zoom := 31.5
var shake := 0.0
var lamps: Array[OmniLight3D] = []
var scatter: Array = [] # [MultiMeshInstance3D, detail level it needs]
var stage_f: Fighter = null
var stage_t := 0.0
var flash := 0.0
var next_flash := 9.0
var drawn := []
var pets_drawn := []
var wide := 1.0

func _ready() -> void:
	_light(); _ground(); _solids(); _decor()
	fx = Fx.new(); fx.world = self; add_child(fx)
	cam = Camera3D.new(); cam.fov = 30; cam.near = 1.0; cam.far = 260; add_child(cam); cam.make_current()

func _light() -> void:
	env = Environment.new()
	sky = ShaderMaterial.new(); sky.shader = load("res://shaders/sky.gdshader")
	var s := Sky.new(); s.sky_material = sky; s.radiance_size = Sky.RADIANCE_SIZE_256; s.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY; env.sky = s
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.42, 0.52, 0.68); env.ambient_light_energy = 0.3; env.ambient_light_sky_contribution = 0.3
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX; env.tonemap_exposure = 1.5; env.tonemap_white = 8.0
	env.glow_intensity = 0.55; env.glow_strength = 1.0; env.glow_bloom = 0.03; env.glow_hdr_threshold = 1.1; env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.fog_enabled = true; env.fog_light_color = Color(0.09, 0.12, 0.16); env.fog_density = 0.0025; env.fog_height = 0.2; env.fog_height_density = 0.12; env.fog_sky_affect = 0.2
	env.volumetric_fog_density = 0.009; env.volumetric_fog_albedo = Color(0.6, 0.7, 0.8); env.volumetric_fog_length = 70; env.volumetric_fog_anisotropy = 0.35; env.volumetric_fog_ambient_inject = 0.25
	env.ssao_radius = 1.4; env.ssao_intensity = 2.6; env.ssao_power = 1.6; env.ssil_radius = 6; env.ssil_intensity = 1.1
	env.ssr_max_steps = 48; env.ssr_fade_in = 0.1; env.ssr_fade_out = 2.0; env.ssr_depth_tolerance = 0.4
	env.sdfgi_min_cell_size = 0.4; env.sdfgi_cascades = 4; env.sdfgi_use_occlusion = true; env.sdfgi_energy = 1.2
	env.adjustment_enabled = true; env.adjustment_contrast = 1.08; env.adjustment_saturation = 1.05
	var w := WorldEnvironment.new(); w.environment = env; add_child(w)
	moon = DirectionalLight3D.new(); moon.light_color = Color(0.66, 0.79, 1.0); moon.light_energy = 1.0; moon.light_angular_distance = 0.8
	moon.look_at_from_position(Vector3(-0.62, 0.8, -0.12) * 10, Vector3.ZERO); moon.directional_shadow_max_distance = 62; moon.directional_shadow_split_1 = 0.45; moon.shadow_bias = 0.04; moon.shadow_normal_bias = 1.2; moon.light_volumetric_fog_energy = 0.8; add_child(moon)
	fill = DirectionalLight3D.new(); fill.light_color = Color(0.75, 0.74, 0.82); fill.light_energy = 0.22; fill.light_specular = 0.2; fill.look_at_from_position(Vector3(0.7, 0.75, 0.2) * 10, Vector3.ZERO); fill.light_volumetric_fog_energy = 0; add_child(fill)
	hero_light = OmniLight3D.new(); hero_light.light_color = Color(1.0, 0.82, 0.62); hero_light.light_energy = 2.4; hero_light.omni_range = 12; hero_light.omni_attenuation = 1.3; hero_light.light_specular = 0.3; hero_light.light_volumetric_fog_energy = 0.15; add_child(hero_light)

func _ground() -> void:
	ground = ShaderMaterial.new(); ground.shader = load("res://shaders/ground.gdshader")
	ground.set_shader_parameter("splat", load("res://art/splat.png"))
	for p in [["cob", "cobble"], ["mud", "mud"], ["turf", "turf"], ["shore", "shore"]]:
		for k in ["d", "n", "a"]: ground.set_shader_parameter("%s_%s" % [p[0], k], Mats.tex("%s_%s" % [p[1], k]))
	var pm := PlaneMesh.new(); pm.size = Vector2(280, 280); pm.subdivide_width = 279; pm.subdivide_depth = 279; pm.material = ground
	var g := MeshInstance3D.new(); g.mesh = pm; g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(g)
	sea = ShaderMaterial.new(); sea.shader = load("res://shaders/sea.gdshader")
	var sm := PlaneMesh.new(); sm.size = Vector2(700, 700); sm.subdivide_width = 349; sm.subdivide_depth = 349; sm.material = sea
	var q := MeshInstance3D.new(); q.mesh = sm; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; q.position.y = 0.02; add_child(q)

func lamp(p: Vector3, c: Color, e: float, r: float, fog := 1.0) -> OmniLight3D:
	var l := OmniLight3D.new(); l.position = p; l.light_color = c; l.light_energy = e; l.omni_range = r; l.omni_attenuation = 1.4; l.light_volumetric_fog_energy = fog; l.set_meta("e", e)
	l.distance_fade_enabled = true; l.distance_fade_begin = 48; l.distance_fade_length = 14; l.distance_fade_shadow = 40; l.shadow_bias = 0.06
	add_child(l); lamps.append(l); return l
static func at3(o: Dictionary, lx: float, h: float, ly: float) -> Vector3: return Vector3(o.x + lx * o.cos - ly * o.sin, h, o.y + lx * o.sin + ly * o.cos)
func _solids() -> void:
	var n := {}
	for o in Sim.SOLIDS:
		if not o.has("cos"): o.cos = 1.0; o.sin = 0.0
		var v: int = n.get(o.kind, 0); n[o.kind] = v + 1
		var file := "%s_%d" % [o.kind, (v / 2) % (3 if o.kind == "tree" else 2)] # mirrored pairs match, so neither crew has better cover
		for mesh in Mats.model(file).values():
			var m := MeshInstance3D.new(); m.mesh = mesh; m.position = Vector3(o.x, 0, o.y); m.rotation.y = -o.get("a", 0.0) + (o.x * 1.7 if o.kind == "tree" else 0.0)
			if o.kind == "tree": m.scale = Vector3.ONE * (1.25 + 0.12 * sin(o.x * 3.0))
			m.gi_mode = GeometryInstance3D.GI_MODE_STATIC; add_child(m)
		var warm := Color(1.0, 0.52, 0.2)
		match o.kind:
			"chapel": lamp(at3(o, -2, 2.2, 0), warm, 5.0, 9); lamp(at3(o, -hw(o) - 1.6, 2.4, 0), warm, 2.2, 7)
			"house": lamp(at3(o, -1.2, 1.7, 0), warm, 3.4, 7)
			"crypt": lamp(at3(o, 0, 1.6, -hh(o) - 0.7), Color(0.55, 0.9, 0.75), 2.4, 6.5)
			"tower":
				if (v / 2) % 2 == 0: lamp(at3(o, 0, 9.8, 0), Color(1.0, 0.42, 0.12), 13.0, 19, 2.0)
				else: lamp(at3(o, 0, 1.4, 0), warm, 3.0, 7)
			"ship": lamp(at3(o, 5.0, 3.6, 0), warm, 3.0, 8)
static func hw(o) -> float: return o.get("hw", o.r)
static func hh(o) -> float: return o.get("hh", o.r)

func _decor() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://art/decor.json"))
	for k in d:
		var file := k as String
		var mesh: Mesh
		if k.begins_with("grave") or k.begins_with("bone"): mesh = Mats.model("small")[k]
		else:
			if not ResourceLoader.exists("res://art/models/%s.glb" % file.to_lower()): file = k.substr(0, k.rfind("_"))
			var all := Mats.model(file.to_lower()); mesh = all[k] if all.has(k) else all.values()[0]
		var plant: bool = k.begins_with("grass") or k.begins_with("nettle") or k.begins_with("fern")
		var small: bool = plant or k.begins_with("rock_moss") or k.begins_with("dry") or k.begins_with("bone")
		var cells := {}
		for i in d[k].size():
			var p: Array = d[k][i]
			var c := Vector2i(floori(p[0] / 24.0), floori(p[2] / 24.0)) if small else Vector2i.ZERO
			var lv: int = 1 + i % 3 if plant else 0 # lower ground detail leaves out a third of the plants at a time
			var key := [c, lv]
			if not cells.has(key): cells[key] = []
			var b := Basis(Vector3.UP, p[3]).rotated(Vector3(1, 0, 0), p[5]).scaled(Vector3.ONE * p[4])
			cells[key].append(Transform3D(b, Vector3(p[0], p[1], p[2])))
			if k == "street_lamp_01": var l := lamp(Vector3(p[0], 3.5, p[2]), Color(1.0, 0.58, 0.26), 6.0, 11.5, 1.6); l.set_meta("street", true)
			elif k.begins_with("brass_candle"): if i % 2 == 0: lamp(Vector3(p[0], 0.8, p[2]), Color(1.0, 0.5, 0.18), 0.9, 3.5, 0.5)
		for key in cells:
			var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = mesh; mm.instance_count = cells[key].size()
			for i in cells[key].size(): mm.set_instance_transform(i, cells[key][i])
			var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED if small else GeometryInstance3D.GI_MODE_STATIC
			if plant or k.begins_with("bone"): n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(n); scatter.append([n, key[1]])

# ---- Quality ----
func apply_brightness() -> void: env.adjustment_brightness = Prefs.d.bright
func apply_quality(q: Dictionary) -> void:
	apply_brightness()
	var v := get_viewport()
	var fsr2: bool = q.aa == 4
	v.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2 if fsr2 else (Viewport.SCALING_3D_MODE_FSR if q.scale < 1.0 else Viewport.SCALING_3D_MODE_BILINEAR)
	v.scaling_3d_scale = q.scale; v.fsr_sharpness = 0.3
	v.use_taa = q.aa == 3; v.screen_space_aa = [Viewport.SCREEN_SPACE_AA_DISABLED, Viewport.SCREEN_SPACE_AA_FXAA, Viewport.SCREEN_SPACE_AA_SMAA, Viewport.SCREEN_SPACE_AA_DISABLED, Viewport.SCREEN_SPACE_AA_DISABLED, Viewport.SCREEN_SPACE_AA_SMAA][q.aa]; v.msaa_3d = Viewport.MSAA_4X if q.aa == 5 else Viewport.MSAA_DISABLED
	v.mesh_lod_threshold = [4.0, 2.5, 1.6, 1.0][q.detail]; v.use_debanding = true; v.anisotropic_filtering_level = q.tex + 1
	v.positional_shadow_atlas_size = [0, 1024, 2048, 4096, 8192][q.shadows]
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 4096, 4096, 8192][q.shadows], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([0, 1, 2, 3, 4][q.shadows]); RenderingServer.positional_soft_shadow_filter_set_quality([0, 1, 2, 3, 4][q.shadows])
	moon.shadow_enabled = q.shadows > 0; moon.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS if q.shadows < 4 else DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	for l in lamps: l.shadow_enabled = q.shadows >= 3 and (l.has_meta("street") or l.light_energy > 4)
	hero_light.shadow_enabled = q.shadows >= 4
	env.ssil_enabled = q.gi >= 1; env.sdfgi_enabled = q.gi >= 2
	env.ssao_enabled = q.ao > 0; RenderingServer.environment_set_ssao_quality([1, 1, 2, 3][q.ao], q.ao < 3, 0.5, 2, 50, 300)
	env.volumetric_fog_enabled = q.fog > 0; RenderingServer.environment_set_volumetric_fog_volume_size(96 if q.fog == 2 else 64, 96 if q.fog == 2 else 64)
	env.fog_density = 0.0025 if q.fog else 0.006
	env.ssr_enabled = q.ssr > 0; env.ssr_max_steps = 48 if q.ssr == 1 else 96
	env.glow_enabled = q.glow > 0
	for s in scatter: s[0].visible = s[1] <= q.detail
	ground.set_shader_parameter("parallax", 1.0 if q.detail >= 2 else 0.0)

# ---- Matches ----
func clear() -> void:
	for f in fighters: f.queue_free()
	fighters = []; fx.clear()
	if stage_f: stage_f.queue_free(); stage_f = null
func reset(roster: Array, you: int, s: Callable) -> void:
	clear(); side = s; me = you; shake = 0
	for i in roster.size():
		var f := Fighter.new(); add_child(f); f.setup(roster[i].cls, side.call(roster[i].team) == 1, i == you, self); fighters.append(f)
# The menu: one fighter, close up, by lamplight before a chapel.
func stage(cls: String) -> void:
	clear(); me = -1
	var o: Dictionary = {}
	for q in Sim.SOLIDS:
		if q.kind == "chapel": o = q; break
	var d := at3(o, -hw(o) - 5.0, 0, 0.4)
	stage_f = Fighter.new(); add_child(stage_f); stage_f.setup(cls, false, false, self); stage_f.ring.visible = false
	stage_f.position = d; stage_f.rotation.y = 0; stage_t = 0
	hero_light.position = d + Vector3(1.6, 3.2, 2.2)
	focus3 = d
func idle(dt: float) -> void:
	weather(dt); fx.tick(dt)
	if stage_f == null: return
	stage_t += dt
	stage_f.pose(dt, 0.0, {"fl": Sim.ALIVE})
	stage_f.rotation.y = 0.35 + sin(stage_t * 0.25) * 0.25
	var t := stage_f.position + Vector3(0, 1.45, 0)
	cam.fov = 30; cam.position = t + Vector3(0.2 + sin(stage_t * 0.13) * 0.25, 0.35, 6.4); cam.look_at(t)
	hero_light.light_energy = 3.0; hero_light.omni_range = 9
	Mats.set_all("hero_pos", Vector3(0, -99, 0)); fx.clear_state(); sea.set_shader_parameter("radius", 106.0)

func weather(dt: float) -> void:
	next_flash -= dt; flash = max(0.0, flash - dt * 2.8)
	if next_flash < 0: next_flash = randf_range(9, 26); flash = 1.0; main.sound.thunder()
	var f := flash * (0.6 + 0.4 * sin(flash * 40))
	sky.set_shader_parameter("flash", f); moon.light_energy = 1.0 + f * 2.2
	var t: float = main.now()
	for i in lamps.size():
		var l := lamps[i]
		if l.position.distance_squared_to(focus3) < 3000: l.light_energy = l.get_meta("e") * (0.86 + 0.1 * sin(t * 7.0 + i * 2.1) + 0.08 * sin(t * 17.0 + i))

func frame(s: Dictionary, dt: float, focus: Dictionary, own: bool) -> void:
	weather(dt)
	drawn = []; pets_drawn = s.m
	for i in s.u.size():
		var u: Dictionary = s.u[i]
		var f: Fighter = fighters[i]
		f.show_state(u, dt, i == me and own)
		if u.fl & Sim.ALIVE: drawn.append(i)
	var g: Vector2 = main.glide
	if not focus.is_empty():
		var t := Vector3(focus.x, 0, focus.y)
		if own: focus3 = t + Vector3(g.x, 0, g.y)
		else: focus3 = t if focus3.distance_to(t) > 40 else focus3.lerp(t, min(1.0, dt * 10))
	var asp := get_viewport().get_visible_rect().size
	zoom = 15.0 / (tan(deg_to_rad(15)) * clampf(asp.x / max(1.0, asp.y), 1.2, 2.0))
	shake = max(0.0, shake - dt * 3.2)
	var j: Vector3 = Vector3(randf() - 0.5, 0, randf() - 0.5) * shake * 0.55 if Prefs.d.shake and shake > 0 else Vector3.ZERO
	cam.fov = 30; cam.position = focus3 + Vector3(0, 0.9, 0) + CAM_DIR * zoom + j; cam.look_at(focus3 + Vector3(0, 0.9, 0) + j)
	hero_light.position = focus3 + Vector3(0.8, 4.2, 0.8); hero_light.light_energy = 2.4; hero_light.omni_range = 12
	Mats.set_all("hero_pos", focus3 if not focus.is_empty() else Vector3(0, -99, 0))
	sea.set_shader_parameter("radius", Sim.tide_radius(s.k) + (0.0 if s.k > Sim.TIDE.start else 1.5))
	fx.frame(s, dt)

# ---- Between the screen and the ground ----
func ground_at(p: Vector2) -> Vector2:
	var o := cam.project_ray_origin(p)
	var d := cam.project_ray_normal(p)
	if d.y > -0.01: return Vector2(focus3.x, focus3.z)
	var h := o + d * (o.y / -d.y)
	return Vector2(h.x, h.z)
func screen_of(x: float, y: float, h: float) -> Vector2: return cam.unproject_position(Vector3(x, h, y))
# The enemy under the mouse, judged by the body you see and a little forgiving around it.
func pick(p: Vector2) -> int:
	if me < 0 or main.view.is_empty(): return -1
	var best := -1
	var bd := 1.0
	for i in drawn:
		if main.roster[i].team == main.roster[me].team: continue
		var u: Dictionary = main.view.u[i]
		var q := _near(p, u.x, u.y, 2.3, 0.85)
		if q < bd: bd = q; best = i
	for m in pets_drawn:
		if not m.team: continue
		var q := 0.1 + (_near(p, m.x, m.y, 3.8, 1.5))
		if q < bd: bd = q; best = 8 + m.id
	return best
func _near(p: Vector2, x: float, y: float, h: float, r: float) -> float:
	var a := screen_of(x, y, 0.2)
	var b := screen_of(x, y, h)
	var px := a.distance_to(cam.unproject_position(Vector3(x, 0.2, y) + cam.global_basis.x)) * r
	return Geometry2D.get_closest_point_to_segment(p, a, b).distance_to(p) / max(1.0, px)

func event(e: Array, s: Dictionary) -> void:
	fx.event(e, s)
	main.sound.event(e, s, focus3)
	match e[0]:
		"cast": fighters[int(e[1])].cast(Sim.CLASSES[main.roster[int(e[1])].cls].skills[int(e[2])].id)
		"tele": fighters[int(e[5])].jumped(Vector3(e[1], 0, e[2]), Vector3(e[3], 0, e[4]))
		"hit":
			fighters[int(e[4])].hit(e[3])
			if int(e[4]) == me: shake = min(1.0, shake + e[3] / 260.0)
		"kill":
			fighters[int(e[2])].die(int(e[1])); shake = min(1.0, shake + 0.5 * near(e[3], e[4]))
		"boom": shake = min(1.0, shake + 0.5 * near(e[2], e[3]))
		"burst": if e[1] != "puddle": shake = min(1.0, shake + 0.4 * near(e[2], e[3]))
		"pet": if e[3]: shake = min(1.0, shake + 0.25 * near(e[1], e[2]))
func near(x: float, y: float) -> float: return max(0.0, 1.0 - Vector2(x - focus3.x, y - focus3.z).length() / 20.0)
