extends SubViewport
# What the water reflects: the island seen a second time, by a camera mirrored in the ground.
# It only runs while there is water in view. The ground itself is never drawn here, since it cannot be seen from below.
const CELLS := 64
var eye: Camera3D
var world
var size_by := 0.0 # its width beside the screen's; 0 is off
var wet := PackedByteArray() # which parts of the island hold water
var on := false
func _init(w) -> void:
	world = w; render_target_update_mode = UPDATE_DISABLED; positional_shadow_atlas_size = 0; msaa_3d = MSAA_DISABLED; mesh_lod_threshold = 4.0; use_debanding = true; transparent_bg = true # the water knows what the sky looks like
	eye = Camera3D.new(); eye.near = 1.0; eye.far = 160; eye.cull_mask = 2 | 16; add_child(eye)
	var img: Image = load("res://art/splat.png").get_image()
	if img.is_compressed(): img.decompress()
	wet.resize(CELLS * CELLS); var z := img.get_width() / CELLS; var step := maxi(1, z / 8)
	for y in CELLS:
		for x in CELLS:
			for j in range(0, z, step):
				for i in range(0, z, step):
					if img.get_pixel(x * z + i, y * z + j).a > 0.42: wet[y * CELLS + x] = 1
func _ready() -> void:
	var e: Environment = world.env.duplicate(); e.background_mode = Environment.BG_CLEAR_COLOR; e.adjustment_enabled = false; e.glow_enabled = false; e.volumetric_fog_enabled = false; e.ssao_enabled = false; eye.environment = e; eye.make_current()
func water_near(p: Vector3, sea: float) -> bool:
	if Vector2(p.x, p.z).length() > sea - 24.0: return true
	var c := func(v: float) -> int: return clampi(int((v / 260.0 + 0.5) * CELLS), 0, CELLS - 1)
	for y in range(c.call(p.z - 20.0), c.call(p.z + 16.0) + 1):
		for x in range(c.call(p.x - 20.0), c.call(p.x + 16.0) + 1):
			if wet[y * CELLS + x]: return true
	return false
func frame(cam: Camera3D, focus: Vector3, sea: float) -> void:
	var v := cam.get_viewport(); var was := on
	on = size_by > 0.0 and not v.disable_3d and water_near(focus, sea)
	if on != was or not on:
		render_target_update_mode = UPDATE_ALWAYS if on else UPDATE_DISABLED
		for m in [world.ground, world.sea]: m.set_shader_parameter("mirror_on", 1.0 if on else 0.0)
	if not on: return
	var z := Vector2i((v.get_visible_rect().size * size_by).max(Vector2(64, 64)))
	if size != z: size = z
	eye.fov = cam.fov
	# Reflected in the ground, then turned left for right so that it is still a camera: the water reads the picture back to front.
	var t := cam.global_transform; var b := t.basis; var m := Vector3(1, -1, 1)
	eye.global_transform = Transform3D(Basis(-b.x * m, b.y * m, b.z * m), t.origin * m)
