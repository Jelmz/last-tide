extends RefCounted
# Every surface in the game by name. Scans bring their own textures; these are the overrides and the tiling ones.
# d: texture set, s: tiles per metre of UV, then grading.
const SET := {
	"stone": {"d": "rock", "sat": 0.16, "bright": 0.42, "moss": 0.75, "wet": 0.55, "see": true, "bump": 1.4, "s": 1.0},
	"trim": {"d": "rock", "sat": 0.1, "bright": 0.52, "moss": 0.35, "wet": 0.5, "see": true, "s": 1.3},
	"slate": {"d": "stone", "sat": 0.2, "bright": 0.95, "wet": 0.8, "moss": 0.5, "see": true, "s": 1.0, "tint": Color(0.75, 0.85, 1.0)},
	"wood": {"d": "wood", "sat": 0.6, "bright": 0.7, "see": true, "s": 1.0},
	"iron": {"d": "rust", "sat": 0.5, "bright": 0.55, "see": true, "s": 1.0},
	"brass": {"d": "iron", "sat": 0.9, "bright": 1.0, "see": true, "s": 1.0, "tint": Color(1.0, 0.75, 0.4)},
	"bark": {"d": "bark", "sat": 0.3, "bright": 0.85, "moss": 0.5, "see": true, "bump": 1.6, "s": 1.0},
	"bone": {"d": "stone", "sat": 0.25, "bright": 2.6, "s": 3.0, "wet": 0.3, "tint": Color(1.0, 0.92, 0.76)},
	"dutch_ship_medium_hull": {"sat": 0.4, "bright": 0.62, "see": true, "moss": 0.7, "wet": 0.6}, "dutch_ship_medium_rigging": {"sat": 0.35, "bright": 0.6, "see": true}, "dutch_ship_medium_sails": {"cut": true, "sat": 0.3, "bright": 0.42, "see": true},
	"gothic_statue": {"sat": 0.12, "bright": 0.42, "moss": 0.5, "metal": 0.25, "see": true}, "cannon_01": {"sat": 0.5, "bright": 0.7},
	"grass_medium_01": {"cut": true, "sway": 0.8, "sat": 0.5, "bright": 0.62}, "grass_medium_02": {"cut": true, "sway": 0.8, "sat": 0.45, "bright": 0.45}, "nettle_plant": {"cut": true, "sway": 0.8, "sat": 0.4, "bright": 0.5}, "fern_02": {"cut": true, "sway": 0.5, "sat": 0.42, "bright": 0.42},
	"rock_moss_set_02": {"sat": 0.35, "bright": 0.62}, "boulder_03": {"sat": 0.12, "bright": 0.45, "moss": 0.5}, "coast_land_rocks_03": {"sat": 0.25, "bright": 0.45, "wet": 0.8}, "coastal_cliff_02": {"sat": 0.3, "bright": 0.6, "wet": 0.7},
	"brass_candleholders_flame": {"flame": Color(1.0, 0.5, 0.16), "e": 9.0}, "street_lamp_01_bulb": {"flame": Color(1.0, 0.56, 0.2), "e": 14.0}, "street_lamp_01_glass": {"glass": Color(1.0, 0.55, 0.2), "e": 1.6}, "Lantern_01_glass": {"glass": Color(1.0, 0.55, 0.2), "e": 1.0},
	"coal": {"flame": Color(1.0, 0.32, 0.07), "e": 7.0}, "glass": {"window": true},
}
# What fighters wear. d: texture set, s: tiles per metre of cloth.
const WEAR := {
	"skin": {"av": "body", "skin": 1.0, "sat": 0.55, "bright": 0.62, "wet": 0.5, "tint": Color(0.95, 0.97, 1.0)}, "face": {"av": "head", "skin": 1.0, "sat": 0.55, "bright": 0.66, "wet": 0.35, "tint": Color(0.95, 0.97, 1.0)},
	"linen_dark": {"d": "linen", "s": 2.6, "sat": 0.2, "bright": 0.22, "sheen": 0.2}, "hessian": {"d": "linen", "s": 2.2, "sat": 0.45, "bright": 0.36, "sheen": 0.2},
	"team_cloth": {"d": "linen", "s": 2.6, "sat": 0.05, "bright": 0.42, "sheen": 0.25}, "robe": {"d": "linen", "s": 2.8, "sat": 0.1, "bright": 0.2, "sheen": 0.3, "tint": Color(0.8, 0.95, 1.1)},
	"leather": {"d": "leather", "s": 1.0, "sat": 0.45, "bright": 0.32, "rough": 1.0, "wet": 0.12, "wear": 0.35, "wear_col": Color(0.3, 0.2, 0.13)}, "hide": {"d": "hide", "s": 1.0, "sat": 0.5, "bright": 0.4, "wear": 0.3, "wear_col": Color(0.4, 0.28, 0.18)},
	"iron": {"d": "iron", "s": 0.8, "sat": 0.3, "bright": 0.42, "rough": 1.0, "metal_add": 0.75, "rough_add": 0.05, "bump": 1.5, "wear": 0.8, "wear_col": Color(0.72, 0.72, 0.74)}, "iron_bright": {"rim": 0.0, "d": "iron", "s": 0.7, "sat": 0.15, "bright": 0.72, "rough": 0.7, "metal_add": 0.9, "bump": 1.6, "wear": 0.9, "wear_col": Color(0.85, 0.86, 0.88)},
	"edge": {"d": "iron", "s": 1.0, "sat": 0.0, "bright": 1.5, "rough": 0.3, "metal_add": 1.0, "wear": 1.0, "wear_col": Color(0.95, 0.95, 0.97)}, "rust": {"d": "rust", "s": 0.8, "sat": 0.75, "bright": 0.5, "metal_add": 0.45, "bump": 1.4, "wear": 0.5, "wear_col": Color(0.6, 0.55, 0.5)},
	"mail": {"mail": true, "d": "iron", "s": 1.0, "sat": 0.1, "bright": 0.5, "metal_add": 0.8, "wear": 0.2}, "brass": {"d": "iron", "s": 1.0, "sat": 0.9, "bright": 0.62, "metal_add": 0.9, "rough": 0.8, "tint": Color(1.0, 0.72, 0.38), "wear": 0.8, "wear_col": Color(1.0, 0.8, 0.45)},
	"wood": {"rim": 0.0, "d": "wood", "s": 1.4, "sat": 0.6, "bright": 0.45, "wear": 0.25, "wear_col": Color(0.4, 0.3, 0.2)}, "fur": {"d": "fur", "s": 2.0, "sat": 0.5, "bright": 0.2, "wet": 0.3, "sheen": 0.4, "tint": Color(1.0, 0.85, 0.7)}, "hair_dark": {"d": "fur", "s": 2.0, "sat": 0.2, "bright": 0.1, "wet": 0.5, "sheen": 0.3, "rough": 0.7}, "hair_pale": {"d": "fur", "s": 2.0, "sat": 0.1, "bright": 0.32, "wet": 0.6, "sheen": 0.3, "rough": 0.6, "tint": Color(0.75, 0.9, 0.88)},
	"bone": {"d": "stone", "s": 1.5, "sat": 0.25, "bright": 2.0, "rough": 0.75, "bump": 0.7, "tint": Color(1.0, 0.88, 0.68), "wear": 0.35, "wear_col": Color(0.85, 0.76, 0.58), "wet": 0.2}, "bone_dark": {"d": "stone", "s": 1.5, "sat": 0.25, "bright": 0.6, "rough": 0.7, "tint": Color(1.0, 0.86, 0.66), "wear": 0.5, "wear_col": Color(0.62, 0.52, 0.36)},
	"coral": {"d": "rock", "s": 2.0, "sat": 0.1, "bright": 1.0, "bump": 1.6, "tint": Color(0.95, 0.34, 0.26), "skin": 0.4, "wear": 0.6, "wear_col": Color(0.95, 0.72, 0.6), "wet": 0.7}, "shell": {"d": "stone", "s": 1.0, "sat": 0.1, "bright": 1.35, "rough": 0.35, "bump": 0.5, "tint": Color(0.72, 0.84, 0.86), "wear": 0.5, "wear_col": Color(0.9, 0.86, 0.8), "wet": 0.8},
	"scale": {"scale": true, "d": "stone", "s": 1.0, "sat": 0.2, "bright": 0.6, "rough": 0.4, "tint": Color(0.5, 0.8, 0.8), "metal_add": 0.35, "wet": 0.9}, "weed": {"d": "leather", "s": 1.0, "sat": 0.2, "bright": 0.42, "tint": Color(0.5, 0.75, 0.55), "wet": 0.6, "rough": 0.8},
	"flesh": {"rim": 0.3, "d": "hide", "s": 1.0, "sat": 0.1, "bright": 0.5, "tint": Color(0.5, 0.72, 0.78), "wet": 1.0, "rough": 0.45, "skin": 0.7, "bump": 1.4}, "gum": {"d": "hide", "s": 1.0, "sat": 0.1, "bright": 0.7, "tint": Color(0.9, 0.22, 0.2), "wet": 1.0, "skin": 0.6}, "gore": {"d": "hide", "s": 2.0, "sat": 0.1, "bright": 0.7, "tint": Color(0.75, 0.05, 0.04), "wet": 1.0, "skin": 0.5},
	"lampglow": {"d": "stone", "s": 1.0, "bright": 0.4, "e": 3.2, "team": 1.0}, "warmglow": {"d": "stone", "s": 1.0, "bright": 0.4, "e": 3.5, "glow": Color(1.0, 0.55, 0.18)}, "eye": {"d": "stone", "s": 1.0, "bright": 0.3, "e": 5.0, "team": 1.0}, "black": {"d": "leather", "s": 1.0, "bright": 0.05},
}
static var worn := {}
static func wear(name: String, g := "m") -> Material:
	var key := name + (g if WEAR.get(name, {}).has("av") else "")
	if worn.has(key): return worn[key]
	var q: Dictionary = WEAR.get(name, WEAR.leather)
	var s := ShaderMaterial.new(); s.shader = load("res://shaders/fighter.gdshader"); s.resource_name = name
	var d: String = "%s_%s" % [g, q.av] if q.has("av") else q.d
	s.set_shader_parameter("tex_d", tex(d + "_d")); s.set_shader_parameter("tex_n", tex(("mail" if q.has("mail") else "scales" if q.has("scale") else d) + "_n")); s.set_shader_parameter("tex_a", tex(("mail" if q.has("mail") else "scales" if q.has("scale") else d) + "_a"))
	for k in [["s", "tile"], ["sat", "sat"], ["bright", "bright"], ["rough", "rough"], ["rough_add", "rough_add"], ["metal", "metal"], ["metal_add", "metal_add"], ["bump", "bump"], ["wear", "wear"], ["wear_col", "wear_col"], ["skin", "skin"], ["wet", "wet"], ["sheen", "sheen"], ["tint", "tint"], ["glow", "glow"], ["e", "glow_e"], ["team", "glow_team"], ["rim", "rimlit"]]:
		if q.has(k[0]): s.set_shader_parameter(k[1], q[k[0]])
	worn[key] = s
	return s
static var cache := {}
static var plain: Shader
static var cut: Shader
static func tex(n: String) -> Texture2D:
	for e in [".jpg", ".webp", ".png"]:
		if ResourceLoader.exists("res://art/tex/" + n + e): return load("res://art/tex/" + n + e)
	return null
static func get_mat(name: String) -> Material:
	if cache.has(name): return cache[name]
	var q: Dictionary = SET.get(name, {})
	var m: Material
	if q.has("flame") or q.has("glass"):
		var b := StandardMaterial3D.new()
		var c: Color = q.get("flame", q.get("glass"))
		b.albedo_color = Color(c.r * 0.3, c.g * 0.3, c.b * 0.3, 0.35 if q.has("glass") else 1.0); b.emission_enabled = true; b.emission = c; b.emission_energy_multiplier = q.e
		if q.has("glass"): b.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; b.roughness = 0.1
		m = b
	elif q.has("window"):
		var w := ShaderMaterial.new(); w.shader = load("res://shaders/window.gdshader"); m = w
	else:
		if plain == null:
			plain = load("res://shaders/scan.gdshader")
			cut = Shader.new(); cut.code = plain.code.replace("shader_type spatial;", "shader_type spatial;\n#define CUTOUT")
		var s := ShaderMaterial.new(); s.shader = cut if q.get("cut", false) else plain
		var d: String = q.get("d", name)
		s.set_shader_parameter("tex_d", tex(d + "_d")); s.set_shader_parameter("tex_n", tex(d + "_n")); s.set_shader_parameter("tex_a", tex(d + "_a"))
		for k in [["sat", "sat"], ["bright", "bright"], ["moss", "moss"], ["wet", "wet"], ["bump", "bump"], ["metal", "metal"], ["sway", "sway"], ["see", "see_through"]]:
			if q.has(k[0]): s.set_shader_parameter(k[1], q[k[0]])
		if q.has("s"): s.set_shader_parameter("uv_scale", Vector2(q.s, q.s))
		if q.has("tint"): s.set_shader_parameter("tint", q.tint)
		m = s
	cache[name] = m
	return m
# Dress a mesh from our own files. Import keeps the material names; everything else is decided here.
static func dress(mesh: Mesh) -> Mesh:
	for i in mesh.get_surface_count():
		var o := mesh.surface_get_material(i)
		if o and not o.has_meta("dressed"): var m := get_mat(o.resource_name); m.set_meta("dressed", true); mesh.surface_set_material(i, m)
	return mesh
static var meshes := {}
# All meshes in a file, by node name.
static func model(file: String) -> Dictionary:
	if meshes.has(file): return meshes[file]
	var out := {}
	var s: Node = load("res://art/models/%s.glb" % file).instantiate()
	for n in s.find_children("*", "MeshInstance3D", true, false): out[String(n.name)] = dress(n.mesh)
	if s is MeshInstance3D: out[String(s.name)] = dress(s.mesh)
	s.free(); meshes[file] = out
	return out
static func set_all(k: String, v) -> void:
	for m in cache.values():
		if m is ShaderMaterial: m.set_shader_parameter(k, v)
