extends RefCounted
# The drawn pointer. It is the system's own cursor with our picture, so it never lags behind the mouse.
const TIP := 34.0 / 128.0 # where the point of the blade is in the pictures
const SHAPES := {"arrow": Input.CURSOR_ARROW, "text": Input.CURSOR_IBEAM, "enemy": Input.CURSOR_CROSS, "locked": Input.CURSOR_CAN_DROP}
static var size := 0
static var now := "arrow"

# Sized to the screen, so it looks the same at 1080p and at 4K.
static func fit(screen_height: float) -> void:
	var want := clampi(roundi(screen_height / 1080.0 * 62.0), 48, 124)
	if want == size or DisplayServer.get_name() == "headless": return
	size = want
	for n in SHAPES:
		var im: Image = load("res://ui/cursor/%s.png" % n).get_image()
		if im.is_compressed(): im.decompress()
		im.resize(size, size, Image.INTERPOLATE_LANCZOS)
		var tip := Vector2(0.5, 0.5) if n == "text" else Vector2(TIP, TIP)
		Input.set_custom_mouse_cursor(ImageTexture.create_from_image(im), SHAPES[n], (tip * size).round())

# Over an enemy it turns red; locked on one, it gains a ring.
static func show(n: String) -> void:
	if n == now: return
	now = n; Input.set_default_cursor_shape(SHAPES[n])
