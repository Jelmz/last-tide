extends "res://core/fighter.gd"
# The practice room's target: a straw man on a post. It stands in for a fighter and rocks when it is hit.
const STRAW := true
var sway := Vector2.ZERO
var sway_v := Vector2.ZERO
var parts: Array[MeshInstance3D] = []
func setup(c: String, is_foe: bool, _is_me: bool, w) -> void:
	cls = c; foe = is_foe; world = w; team_col = CREW[int(foe)]
	body = Node3D.new(); body.scale = Vector3.ONE * SCALE; add_child(body)
	_part(_rod(0.055, 0.07, 1.75), "wood", Vector3(0, 0.875, 0))
	_part(_rod(0.045, 0.045, 1.35), "wood", Vector3(0, 1.32, -0.02), Vector3(0, 0, PI / 2))
	_part(_rod(0.30, 0.36, 0.07), "wood", Vector3(0, 0.035, 0))
	_part(_ball(0.27, 0.78), "sail", Vector3(0, 1.08, 0.02))
	_part(_ball(0.19, 0.40), "sail", Vector3(0, 1.66, 0.02))
	for x in [-0.50, 0.50]: _part(_ball(0.10, 0.44), "sail", Vector3(x, 1.32, 0), Vector3(0, 0, PI / 2))
	for y in [0.84, 1.46]: _part(_rod(0.17, 0.17, 0.05), "leather", Vector3(0, y, 0.02))
	for q in [[0.20, "team"], [0.135, "cream"], [0.065, "team"]]: # the mark to aim at, front and back
		for z in [1.0, -1.0]: _part(_rod(q[0], q[0], 0.02), q[1], Vector3(0, 1.10, 0.02 + z * (0.275 + (0.2 - q[0]) * 0.12)), Vector3(PI / 2, 0, 0))
func _rod(top: float, bottom: float, h: float) -> Mesh: var m := CylinderMesh.new(); m.top_radius = top; m.bottom_radius = bottom; m.height = h; m.radial_segments = 20; return m
func _ball(r: float, h: float) -> Mesh: var m := SphereMesh.new(); m.radius = r; m.height = h; m.radial_segments = 24; m.rings = 14; return m
func _part(m: Mesh, stuff: String, at: Vector3, turn := Vector3.ZERO) -> void:
	var n := MeshInstance3D.new(); n.mesh = m; n.material_override = Mats.wear(stuff); n.position = at; n.rotation = turn; n.layers = 2; body.add_child(n); parts.append(n)
	n.set_instance_shader_parameter("team", team_col)
func param(k: String, v) -> void:
	for n in parts: n.set_instance_shader_parameter(k, v)
func hit(amt: float) -> void:
	flash = clampf(amt / 300.0, 0.25, 1.0)
	var away: Vector3 = position - world.focus3; away.y = 0
	if away.length() < 0.1: away = Vector3.RIGHT
	away = away.normalized() * clampf(amt / 60.0, 0.8, 4.0); sway_v += Vector2(away.z, -away.x)
func act(_n: String, _secs := 0.0, _blend := 0.0) -> void: pass
func cast(_id: String) -> void: pass
func jumped(_a: Vector3, _b: Vector3) -> void: pass
func die(_by: int) -> void: pass
func show_state(u: Dictionary, dt: float, _own: bool) -> void:
	position = Vector3(u.x, 0, u.y); rotation.y = PI / 2 - u.face
	sway_v += (-sway * 130.0 - sway_v * 6.0) * dt; sway += sway_v * dt; sway = sway.limit_length(0.5)
	body.basis = Basis(Vector3.UP, -rotation.y) * Basis(Vector3.RIGHT, sway.x) * Basis(Vector3.BACK, sway.y) * Basis(Vector3.UP, rotation.y); body.scale = Vector3.ONE * SCALE
	fade(dt)
