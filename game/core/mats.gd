extends RefCounted
const Cloth = preload("res://core/cloth.gd")
# Every surface in the game by name: a lit colour, a shaded colour, and how it is drawn.
# ink: width of the drawn outline. pic: a scan read as three flat tones, for grain and planks. s: how often it repeats.
const SET := {
	"stone": {"c": ["8f84a6", "40386a"], "fade": 0.7, "rim": 0.15, "pic": "rock", "s": 0.7, "see": true}, "trim": {"c": ["b9a9bd", "594c7a"], "rim": 0.3, "see": true}, "slate": {"c": ["3c4a80", "1d214c"], "fade": 1.0, "rim": 0.25, "see": true},
	"wood": {"c": ["75504a", "36263f"], "pic": "wood", "see": true}, "iron": {"c": ["56617c", "262848"], "see": true}, "brass": {"c": ["e6b04a", "7d4a35"], "metal": 1.0, "see": true}, "bark": {"c": ["57405f", "281d40"], "pic": "bark", "ink": 0.9, "rim": 0.4, "see": true},
	"bone": {"c": ["efe3cd", "9c87a0"], "ink": 0.8}, "coal": {"c": ["ff9a4a", "ff7030"], "glow": 1.0, "rim": 0.0}, "glass": {"window": true},
	"dutch_ship_medium_hull": {"c": ["80504a", "3a2642"], "pic": "dutch_ship_medium_hull", "rim": 0.3, "see": true}, "dutch_ship_medium_rigging": {"c": ["5c4250", "2c2140"], "pic": "dutch_ship_medium_rigging", "rim": 0.1, "see": true}, "dutch_ship_medium_sails": {"c": ["d3c2c0", "7c6790"], "pic": "dutch_ship_medium_sails", "cut": true, "rim": 0.1, "see": true},
	"gothic_statue": {"c": ["a79fbd", "4c4476"], "pic": "gothic_statue", "ink": 0.9, "see": true}, "cannon_01": {"c": ["4f5a78", "20223f"], "pic": "cannon_01", "ink": 1.2},
	"rock_moss_set_02": {"c": ["6f7a94", "2f3260"], "pic": "rock_moss_set_02", "ink": 0.9}, "boulder_03": {"c": ["857da0", "3a3364"], "pic": "boulder_03", "ink": 1.2}, "coast_land_rocks_03": {"c": ["7a7396", "2f2b58"], "pic": "coast_land_rocks_03"}, "coastal_cliff_02": {"c": ["8b7f9f", "3a3266"], "pic": "coastal_cliff_02"},
	"dead_tree_trunk_02": {"c": ["6d5268", "302246"], "pic": "dead_tree_trunk_02", "ink": 1.0}, "root_cluster_02": {"c": ["5f465c", "2a1e40"], "pic": "root_cluster_02"}, "dry_branches_medium_01": {"c": ["6a5062", "2c2040"], "pic": "dry_branches_medium_01"},
	"street_lamp_01": {"c": ["444c6c", "1c1d38"], "pic": "street_lamp_01", "ink": 0.9}, "street_lamp_01_glass": {"flame": "ffcf80", "a": 0.45}, "street_lamp_01_bulb": {"flame": "fff0c0"}, "Lantern_01_brass": {"c": ["e6b04a", "7d4a35"], "metal": 1.0}, "Lantern_01_glass": {"flame": "ffcf80", "a": 0.45},
	"treasure_chest": {"c": ["a06a48", "4c2c44"], "pic": "treasure_chest", "ink": 1.2}, "wooden_crate_02": {"c": ["97705a", "46304c"], "pic": "wooden_crate_02", "ink": 1.2}, "wooden_barrels_01_barrel01": {"c": ["8d604c", "3f2a46"], "pic": "wooden_barrels_01_barrel01", "ink": 1.2}, "wooden_barrels_01_barrel02": {"c": ["7d5a54", "382846"], "pic": "wooden_barrels_01_barrel02", "ink": 1.2}, "wooden_barrels_01_pieces": {"c": ["8d604c", "3f2a46"], "pic": "wooden_barrels_01_pieces", "ink": 1.0},
	"large_castle_door": {"c": ["7a5450", "38263f"], "pic": "large_castle_door", "see": true}, "large_iron_gate": {"c": ["4f5a78", "20223f"], "pic": "large_iron_gate", "see": true},
	"brass_candleholders_01": {"c": ["e6b04a", "7d4a35"], "pic": "brass_candleholders_01"}, "brass_candleholders_02": {"c": ["e6b04a", "7d4a35"], "pic": "brass_candleholders_02"}, "brass_candleholders_03": {"c": ["e6b04a", "7d4a35"], "pic": "brass_candleholders_03"}, "brass_candleholders_candles": {"c": ["f6e6cc", "b48a96"]}, "brass_candleholders_flame": {"flame": "ffd27a"},
}
# What fighters and creatures are made of. Third and fourth values: the colour of hair at its tips, and how much.
const WEAR := {
	"skin_mill": {"c": ["f0b48c", "b06a5c"]}, "skin_lamp": {"c": ["a8684a", "6a3a3e"]}, "skin_sea": {"c": ["c98a62", "874a4a"]}, "skin_fossil": {"c": ["efe0e4", "ab8fb4"]},
	"team": {"c": ["ffffff", "808080"], "crew": 1.0},
	"black": {"c": ["34303f", "17131f"]}, "navy": {"c": ["39415f", "1d2038"]}, "night": {"c": ["2d2b55", "15132c"]}, "night_s": {"c": ["2d2b55", "15132c"], "hard": 1.0}, "leather": {"c": ["7a4a34", "432430"]}, "coat": {"c": ["463a52", "211a30"]}, "lining": {"c": ["d9b27c", "94684f"]}, "cream": {"c": ["f2e6cf", "ab93a2"]}, "fur": {"c": ["f4ead9", "a896ae"], "ink": 1.1},
	"violet": {"c": ["554a86", "2a2150"]}, "violet_in": {"c": ["6a4c8c", "38265a"]}, "amber": {"c": ["f0a63c", "a85a34"]}, "wood": {"c": ["6d4a3c", "3a2430"]}, "deep": {"c": ["17455f", "0c2340"]}, "teal": {"c": ["1f9a9c", "125572"]}, "pearl": {"c": ["e8f3ee", "93a9c6"]}, "foam": {"c": ["bfeee4", "68a5bd"]}, "coral": {"c": ["ff8a7a", "b1486a"]}, "plum": {"c": ["4b2f66", "241638"]}, "cope": {"c": ["2c3c5c", "151b36"]}, "bone": {"c": ["efe3c8", "a08a92"], "ink": 1.3}, "sail": {"c": ["f3e3c4", "b0929a"], "hard": 1.0},
	"hair_mill": {"c": ["f3efee", "a79fc0", "ffffff"], "tips": 0.0, "ink": 1.1}, "hair_lamp": {"c": ["2f3f86", "171c48", "43dcea"], "tips": 0.55}, "hair_lit": {"c": ["52e4f2", "2590b8", "c8ffff"], "tips": 0.5}, "hair_sea": {"c": ["18707c", "0d3a55", "6ff0d2"], "tips": 0.9}, "hair_foam": {"c": ["7ff0d6", "2f9fae", "e8fff4"], "tips": 0.6}, "hair_flood": {"c": ["d9dcf2", "8b88b8", "b9a0f0"], "tips": 0.5},
	"gold": {"c": ["e6b04a", "7d4a35"], "metal": 1.0, "ink": 1.3}, "iron": {"c": ["6f7a90", "2f3348"], "metal": 1.0, "hard": 1.0}, "steel": {"c": ["d5e0ec", "6d7a9a"], "metal": 1.0, "hard": 1.0}, "brass": {"c": ["e6b04a", "7d4a35"], "metal": 1.0}, "glow": {"c": ["8ff6ff", "8ff6ff"], "glow": 1.6}, "glow_sea": {"c": ["7dffe0", "7dffe0"], "glow": 1.6}, "glow_flood": {"c": ["c78bff", "c78bff"], "glow": 1.6},
	"flesh": {"c": ["1c7f8c", "0c3a5c"], "rim": 0.9, "ink": 1.6}, "bone_dark": {"crew": 1.0, "c": ["ff6a66", "a0385e"], "ink": 0.5}, "gum": {"c": ["b8385a", "601a48"], "rim": 0.0}, "eye": {"c": ["ffd84a", "ffb020"], "glow": 0.9, "rim": 0.0}, "weed": {"c": ["2f8a78", "154a58"], "ink": 0.6}, "gore": {"c": ["c8102e", "5e0520"], "ink": 1.3}, "lampglow": {"c": ["ffffff", "ffffff"], "crew": 1.0, "glow": 1.7, "rim": 0.0, "ink": 0.0},
}
# What each surface is like to the touch: rough, metal, pack (the scanned surface it wears), g (how often that repeats), bump, sheen, sss, deep, worn.
# Anything left out keeps what its own entry above says. Names in SET without a pack use the pack of their picture.
const FEEL := {
	"stone": {"rough": 0.95, "bump": 1.1}, "trim": {"rough": 0.8, "pack": "trim"}, "slate": {"rough": 0.6, "pack": "slate", "bump": 1.2}, "wood": {"rough": 0.8, "pack": "wood"}, "bark": {"rough": 0.95, "bump": 1.2}, "iron": {"rough": 0.7, "metal": 0.7, "pack": "rust"}, "brass": {"rough": 0.4, "pack": "iron"}, "bone": {"rough": 0.45, "sss": 0.4},
	"dutch_ship_medium_sails": {"rough": 0.9, "sss": 0.6, "deep": "ff9a60"}, "gothic_statue": {"rough": 0.7}, "cannon_01": {"rough": 0.6, "metal": 0.7}, "street_lamp_01": {"rough": 0.6, "metal": 0.6}, "large_iron_gate": {"rough": 0.6, "metal": 0.6},
	"brass_candleholders_01": {"rough": 0.35, "metal": 1.0}, "brass_candleholders_02": {"rough": 0.35, "metal": 1.0}, "brass_candleholders_03": {"rough": 0.35, "metal": 1.0}, "brass_candleholders_candles": {"rough": 0.5, "sss": 1.0, "deep": "ff7a30"},
}
const LINEN := {"rough": 0.95, "pack": "linen", "g": 2.0, "sheen": 0.35, "bump": 2.2}
const VELVET := {"rough": 0.85, "pack": "velvet", "g": 2.0, "sheen": 0.7, "bump": 2.0}
const HAIR := {"rough": 0.42, "sss": 0.35}
const PLATE := {"rough": 0.38, "metal": 1.0, "pack": "iron", "g": 1.0, "bump": 0.7, "worn": 1.0}
const TOUCH := {
	"skin": {"rough": 0.48, "sss": 1.0, "deep": "ff3a22"}, "face": {"rough": 0.5, "sss": 0.8, "deep": "ff4a30"}, "team": {"rough": 0.8, "pack": "linen", "g": 2.0, "sheen": 0.4, "bump": 1.8},
	"black": {"rough": 0.6, "pack": "leather", "g": 1.5, "worn": 0.7, "bump": 1.8}, "leather": {"rough": 0.6, "pack": "leather", "g": 1.5, "worn": 1.0, "bump": 1.8}, "coat": {"rough": 0.75, "pack": "leather", "g": 1.0, "worn": 0.5, "bump": 1.6}, "navy": LINEN, "night": VELVET, "night_s": VELVET, "lining": VELVET, "cream": LINEN, "sail": {"rough": 0.95, "sss": 0.4, "deep": "ffa060"},
	"violet": VELVET, "violet_in": {"rough": 0.4, "pack": "velvet", "g": 2.0, "sheen": 0.8}, "amber": {"rough": 0.4, "pack": "velvet", "g": 2.0, "sheen": 0.6}, "wood": {"rough": 0.6, "pack": "wood"}, "deep": VELVET, "teal": {"rough": 0.4, "pack": "velvet", "g": 2.0, "sheen": 0.7}, "plum": VELVET, "cope": VELVET,
	"pearl": {"rough": 0.18, "sss": 0.5, "deep": "ffb0c8", "sheen": 0.7}, "foam": {"rough": 0.5, "sss": 0.6, "deep": "60ffd8", "sheen": 0.5}, "coral": {"rough": 0.45, "sss": 0.8, "deep": "ff5040"}, "bone": {"rough": 0.45, "sss": 0.4, "deep": "ffb070"}, "fur": {"rough": 0.9, "sheen": 0.8, "sss": 0.3},
	"hair_mill": HAIR, "hair_lamp": HAIR, "hair_lit": HAIR, "hair_sea": HAIR, "hair_foam": HAIR, "hair_flood": HAIR, "gold": {"rough": 0.26, "metal": 1.0, "pack": "iron", "bump": 0.5, "worn": 0.6}, "brass": {"rough": 0.3, "metal": 1.0, "pack": "iron", "worn": 0.6}, "iron": PLATE, "steel": {"rough": 0.22, "metal": 1.0},
	"flesh": {"rough": 0.28, "pack": "scales", "g": 1.0, "sss": 0.8, "deep": "20e0c0"}, "bone_dark": {"rough": 0.45, "sss": 0.4}, "gum": {"rough": 0.2, "sss": 1.0, "deep": "ff2030"}, "eye": {"rough": 0.1}, "weed": {"rough": 0.35, "sss": 0.7, "deep": "70e060"}, "gore": {"rough": 0.15, "sss": 0.7, "deep": "ff1010"},
}
static var shaders := {}
static func _shader(file: String, defs: Array) -> Shader: # one file, several builds: only pay for what a surface uses
	var k := file + "".join(defs)
	if not shaders.has(k):
		var base: Shader = load("res://shaders/%s.gdshader" % file)
		if defs.is_empty(): shaders[k] = base
		else:
			var s := Shader.new(); s.code = base.code.replace("shader_type spatial;", "shader_type spatial;\n" + "\n".join(defs.map(func(d): return "#define " + d))); shaders[k] = s
	return shaders[k]
static var inked := [] # [material, outline]
static var ink_on := true
static func ink(on: bool) -> void:
	ink_on = on
	for q in inked: q[0].next_pass = q[1] if on else q[1].next_pass
# Shine and grain on or off. Kept in the materials: the launcher loads this game into itself, so a project-wide setting would not reach it.
static var surfaces := 1.0
static func surface(on: int) -> void:
	surfaces = float(on)
	for m in cache.values() + worn.values():
		if m is ShaderMaterial: m.set_shader_parameter("surfaces", surfaces)
static func pack(n: String) -> Texture2D: return load("res://art/pbr/%s.webp" % n) if ResourceLoader.exists("res://art/pbr/%s.webp" % n) else null
static func toon(src: Dictionary, defs: Array, crew := false, width := 0.0, feel := {}) -> ShaderMaterial:
	var q := src.duplicate(); q.merge(feel, true)
	var pk := pack(q.get("pack", q.get("pic", "")))
	if pk: defs = defs + ["PACK"]
	var m := ShaderMaterial.new(); m.shader = _shader("toon", defs); m.set_shader_parameter("surfaces", surfaces)
	m.set_shader_parameter("lite", Color(q.c[0])); m.set_shader_parameter("dark", Color(q.c[1]))
	if pk: m.set_shader_parameter("pack", pk); m.set_shader_parameter("grain", q.get("g", q.get("s", 1.0)))
	if q.has("deep"): m.set_shader_parameter("deep", Color(q.deep))
	m.set_shader_parameter("dusk", load("res://art/fx/sky.jpg"))
	for k in ["metal", "hard", "glow", "rim", "fade", "crew", "tips", "rough", "bump", "sheen", "sss", "worn"]:
		if q.has(k): m.set_shader_parameter(k, q[k])
	if q.has("tips"): m.set_shader_parameter("hair", 1.0); m.set_shader_parameter("tip", Color(q.c[2]))
	if q.has("glow") and crew: m.set_shader_parameter("rim", 0.0)
	if q.has("pic"): m.set_shader_parameter("pic", tex(q.pic)); m.set_shader_parameter("tile", q.get("s", 1.0))
	var px: float = q.get("ink", width)
	if px > 0:
		var i := ShaderMaterial.new(); i.shader = _shader("ink", ["SEE"] if "SEE" in defs else []); i.set_shader_parameter("px", px); i.set_shader_parameter("crew", 1.0 if crew else 0.0)
		i.set_shader_parameter("col", Color(q.c[1]).darkened(0.62).lerp(Color("120c1e"), 0.55)); inked.append([m, i]); m.next_pass = i if ink_on else null
	return m
static var _halo: ShaderMaterial
static func halo() -> ShaderMaterial: # the line in your crew's colour, outside the ink
	if _halo == null: _halo = ShaderMaterial.new(); _halo.shader = load("res://shaders/halo.gdshader")
	return _halo
static var worn := {}
static func wear(name: String, cls := "") -> Material:
	var key := name + (cls if name in ["skin", "face"] else "")
	if worn.has(key): return worn[key]
	var m := toon(WEAR.get("skin_" + cls if name in ["skin", "face"] else name, WEAR.leather), ["CREW"], true, 1.9, TOUCH.get(name, {}))
	if name == "face": m.set_shader_parameter("face", 1.0); m.set_shader_parameter("paint", load("res://art/faces/%s.png" % cls))
	inked[-1][1].next_pass = halo()
	if not ink_on: m.next_pass = halo()
	var c = Cloth.get_one()
	if c: for q in [m, inked[-1][1], inked[-1][1].next_pass, m.next_pass]: if q: q.set_shader_parameter("cloth", c.picture)
	m.resource_name = name; worn[key] = m
	return m
static var cache := {}
static func tex(n: String) -> Texture2D:
	for e in [".jpg", ".webp"]:
		if ResourceLoader.exists("res://art/tex/" + n + "_d" + e): return load("res://art/tex/" + n + "_d" + e)
	return null
static func get_mat(name: String) -> Material:
	if cache.has(name): return cache[name]
	var q: Dictionary = SET.get(name, SET.stone)
	var m: Material
	if q.has("flame"):
		var b := StandardMaterial3D.new(); b.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; b.albedo_color = Color(Color(q.flame) * 1.5, q.get("a", 1.0))
		if q.has("a"): b.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m = b
	elif q.has("window"): var w := ShaderMaterial.new(); w.shader = load("res://shaders/window.gdshader"); m = w
	else:
		var defs := []
		if q.get("see", false): defs.append("SEE")
		if q.has("pic"): defs.append("MAP")
		if q.get("cut", false): defs.append("CUTOUT")
		m = toon(q, defs, false, 0.0, FEEL.get(name, {}))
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
	for m in cache.values() + inked.map(func(q): return q[1]) + leaves:
		if m is ShaderMaterial: m.set_shader_parameter(k, v)
static var leaves := []
static func leaf(lite: String, mid: String, dark: String, sway: float, see: float) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load("res://shaders/leaf.gdshader"); m.set_shader_parameter("lite", Color(lite)); m.set_shader_parameter("mid", Color(mid)); m.set_shader_parameter("dark", Color(dark)); m.set_shader_parameter("sway", sway); m.set_shader_parameter("see", see); leaves.append(m)
	return m
