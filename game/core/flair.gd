extends RefCounted
# The drawn pieces of the main menu: leaning shapes, ink outlines and gold edges, like the fighters themselves.
const Kit = preload("res://ui/kit.gd")
const Prefs = preload("res://ui/prefs.gd")
const INK := Color("0d0820")
const TINT := {"mill": Color("d8315a"), "lamp": Color("3f6bf0"), "sea": Color("159c93"), "fossil": Color("8f6cf0")}

static func face() -> Font: return Pen.face()
class Pen:
	static func face() -> Font: return Kit.font("grenze-gotisch-latin-500")
	static func edge(pts: PackedVector2Array) -> PackedVector2Array: var q := pts.duplicate(); q.append(pts[0]); return q

# Every one of these is a real button; only its picture is ours.
class Drawn extends Button:
	var k := 0.0 # how lit it is
	var born := 0.0 # it slides in after this long
	var age := 0.0
	func _init(t: String, on: Callable) -> void:
		text = t; pressed.connect(on)
		for s in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]: add_theme_stylebox_override(s, StyleBoxEmpty.new())
		for s in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]: add_theme_color_override(s, Color.TRANSPARENT)
	func lit() -> bool: return is_hovered() or has_focus(true)
	func _process(dt: float) -> void:
		k = lerpf(k, 1.0 if lit() else 0.0, 1.0 - exp(-dt * 16.0)); age += dt
		queue_redraw()
	func enter() -> float: return ease(clampf((age - born) / 0.35, 0.0, 1.0), 0.3) # 0 to 1 as it arrives

# A line of the menu: words on a ribbon that runs in from the edge of the screen.
class Entry extends Drawn:
	var lead := false
	func _init(t: String, on: Callable, first := false) -> void:
		super(t, on); lead = first; custom_minimum_size = Vector2(430, 88 if lead else 52)
	func _draw() -> void:
		var h := size.y; var e := enter(); var x0 := -160.0; draw_set_transform(Vector2(-70.0 * (1.0 - e), 0)); self_modulate.a = e
		var long := (size.x - 26.0 + 22.0 * k) if lead else size.x * 0.86 * k
		if long > 6.0:
			var sway := sin(age * 1.8) * 4.0; var a := 1.0 if lead else minf(1.0, k * 1.6)
			var p := PackedVector2Array([Vector2(x0, 5), Vector2(long + 26 + sway, 0), Vector2(long - 8, h * 0.5), Vector2(long + 8 - sway, h - 2), Vector2(x0, h - 7)])
			var sh := PackedVector2Array(); for q in p: sh.append(q + Vector2(5, 7))
			draw_colored_polygon(sh, Color(INK, 0.75 * a))
			draw_colored_polygon(p, Color((Kit.BLOOD.lerp(Color("ec4668"), k) if lead else Color("5b2a86")), a))
			draw_colored_polygon(PackedVector2Array([Vector2(x0, h * 0.56), Vector2(long - 5, h * 0.56), Vector2(long + 8 - sway, h - 2), Vector2(x0, h - 7)]), Color(INK, 0.2 * a)) # one flat step of shade
			draw_polyline(Pen.edge(p), Color(INK, a), 7.0, true); draw_polyline(Pen.edge(p), Color(Kit.BRASS, a), 3.0, true)
		var fs := 52 if lead else 35; var f := Pen.face(); var at := Vector2(6.0 + 16.0 * k, h * 0.5 + fs * 0.29)
		if not lead and k > 0.02: var c := Vector2(-10.0 + 14.0 * k, h * 0.5 - 1); draw_colored_polygon(PackedVector2Array([c + Vector2(-7, 0), c + Vector2(0, -10), c + Vector2(7, 0), c + Vector2(0, 10)]), Color(Kit.BRASS, k)); at.x += 10.0 * k
		draw_string_outline(f, at + Vector2(2, 3), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 9, INK)
		draw_string(f, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Kit.BONE.lerp(Color.WHITE, k))

# Something in a leaning frame: a picture, dimmed until it is lit or chosen.
class Framed extends Drawn:
	var pic: Texture2D
	var tint := Kit.BRASS
	var on := false
	func _frame(r: Rect2, zoom: float, bright: float, foot := 0.0) -> PackedVector2Array: # foot: how much of the bottom is covered by a name
		var s := r.size.y * 0.16; var o := r.position
		var p := PackedVector2Array([o + Vector2(s, 0), o + Vector2(r.size.x, 0), o + Vector2(r.size.x - s, r.size.y), o + Vector2(0, r.size.y)])
		var sh := PackedVector2Array(); for q in p: sh.append(q + Vector2(4, 6))
		draw_colored_polygon(sh, Color(INK, 0.8))
		var uv := PackedVector2Array(); var c := r.get_center() - Vector2(0, foot * 0.5); var big := maxf(r.size.x, r.size.y - foot) * zoom
		for q in p: uv.append((q - c) / big + Vector2(0.5, 0.5))
		if pic: draw_colored_polygon(p, Color(bright, bright, bright + 0.04), uv, pic)
		return p
	func _line(p: PackedVector2Array, c: Color, w: float) -> void:
		draw_polyline(Pen.edge(p), INK, w + 5.0, true); draw_polyline(Pen.edge(p), c, w, true)

class Card extends Framed:
	func _init(id: String, title: String, chosen: bool, act: Callable) -> void:
		super(title, act); on = chosen; tint = TINT[id]; pic = load("res://art/icons/card_%s.png" % id); custom_minimum_size = Vector2(134, 172); add_theme_font_size_override("font_size", 8)
	func _draw() -> void:
		var up := 12.0 * maxf(k, 1.0 if on else 0.0); var e := enter(); self_modulate.a = e
		var r := Rect2(0, 12.0 - up + 40.0 * (1.0 - e), size.x, size.y - 12.0)
		var p := _frame(r, 1.0 + 0.1 * k, 1.0 if on else 0.6 + 0.4 * k, 24.0)
		var y := r.end.y - 34.0; var s := r.size.y * 0.16; var a := s * (34.0 / r.size.y)
		draw_colored_polygon(PackedVector2Array([Vector2(a, y), Vector2(size.x - s + a, y), Vector2(size.x - s, r.end.y), Vector2(0, r.end.y)]), tint if on else Color(0.07, 0.05, 0.17, 0.95))
		_line(p, Kit.BRASS if on else Color("7d6cc4").lerp(Kit.BONE, k), 4.0 if on else 2.5)
		var f := Kit.font("alegreya-sans-latin-700"); var w := size.x - s; var fs := 18
		while f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > w - 14.0 and fs > 12: fs -= 1
		draw_string(f, Vector2(a * 0.5, y + 23), text, HORIZONTAL_ALIGNMENT_CENTER, w, fs, Kit.BONE if on or k > 0.3 else Color("c9c1e4"))

class Skill extends Framed:
	var cap := ""
	func _init(id: String, title: String, key: String, act: Callable) -> void:
		super(title, act); cap = key; var path := "res://art/icons/%s.png" % id
		if ResourceLoader.exists(path): pic = load(path)
		custom_minimum_size = Vector2(88, 96); add_theme_font_size_override("font_size", 6)
	func _draw() -> void:
		var e := enter(); self_modulate.a = e; var r := Rect2(24.0 * (1.0 - e), 4.0 - 4.0 * k, size.x, 78)
		var p := _frame(r, 1.04 + 0.08 * k, 1.0 if on else 0.66 + 0.34 * k); _line(p, Kit.BRASS if on else Color("7d6cc4").lerp(Kit.BONE, k), 3.0 if on else 2.0)
		if cap == "": return
		var f := Kit.font("alegreya-sans-latin-700"); var w := maxf(26.0, f.get_string_size(cap, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 14.0); var o := Vector2(r.position.x + (size.x - 12.0 - w) * 0.5, r.end.y - 12.0)
		draw_rect(Rect2(o, Vector2(w, 24)), INK); draw_rect(Rect2(o, Vector2(w, 24)), Kit.BRASS if on else Color("7d6cc4"), false, 2.0)
		draw_string(f, o + Vector2(0, 17.5), cap, HORIZONTAL_ALIGNMENT_CENTER, w, 16, Kit.BONE)

# A little screen that shows a skill being used, while the mouse is on its picture. The films are made by tools/clips.sh.
class Clip extends Control:
	var on := false
	var k := 0.0
	var wait := 0.0
	var title := ""
	var tint := Kit.BRASS
	var beside: Control # it hangs above this column, or to its left where there is no room
	var above: Control
	var film := VideoStreamPlayer.new()
	func _init(column: Control) -> void:
		beside = column; mouse_filter = MOUSE_FILTER_IGNORE; film.loop = true; film.expand = true; film.size = Vector2.ONE; film.self_modulate.a = 0.0; film.mouse_filter = MOUSE_FILTER_IGNORE; add_child(film)
	func show_skill(cls: String, id: String, words: String, head: Control) -> void:
		var path := "res://art/clips/%s_%s.ogv" % [cls, id]
		if not ResourceLoader.exists(path): let_go(); return
		title = words; tint = TINT[cls]; above = head; on = true; film.stream = load(path); film.play()
	func let_go() -> void: # not at once: the mouse may only be on its way to the next picture
		if on: on = false; wait = 0.12
	func _process(dt: float) -> void:
		wait = maxf(0.0, wait - dt); k = move_toward(k, 1.0 if on or wait > 0.0 else 0.0, dt / 0.16)
		if k <= 0.0 and film.is_playing(): film.stop()
		if k > 0.0: queue_redraw()
		visible = k > 0.0 or on
	func box() -> Rect2:
		var c := beside.get_global_rect(); var top := above.get_global_rect().position.y if is_instance_valid(above) else c.position.y; var room := top - 48.0
		if room >= 210.0: var h := minf(c.size.x * 9.0 / 16.0, room); return Rect2(c.end.x - h * 16.0 / 9.0, top - h - 12.0, h * 16.0 / 9.0, h)
		var w := minf(440.0, c.position.x - 40.0); return Rect2(c.position.x - w - 26.0, maxf(40.0, top), w, w * 9.0 / 16.0)
	func _draw() -> void:
		var pic := film.get_video_texture()
		if pic == null or k <= 0.0: return
		var e := ease(k, 0.4); self_modulate.a = k; var r := box(); r.position -= global_position; r.position.x += 46.0 * (1.0 - e)
		var s := r.size.y * 0.16; var p := PackedVector2Array([r.position + Vector2(s, 0), Vector2(r.end.x, r.position.y), r.end - Vector2(s, 0), Vector2(r.position.x, r.end.y)])
		var back := PackedVector2Array(); var ink := PackedVector2Array(); var uv := PackedVector2Array()
		for q in p: back.append(q + Vector2(-9, 9)); ink.append(q + Vector2(-5, 15)); uv.append((q - r.position) / r.size)
		draw_colored_polygon(ink, Color(INK, 0.8)); draw_colored_polygon(back, tint); draw_polyline(Pen.edge(back), INK, 4.0, true)
		draw_colored_polygon(p, Color.WHITE, uv, pic); draw_polyline(Pen.edge(p), INK, 10.0, true); draw_polyline(Pen.edge(p), Kit.BRASS, 4.0, true)
		# its name, on a ribbon across the lower corner
		var f := Pen.face(); var w := f.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 30).x; var o := Vector2(r.position.x - 14.0, r.end.y - 56.0); var x := w + 58.0
		var t := PackedVector2Array([o + Vector2(6, 0), o + Vector2(x + 16, 0), o + Vector2(x, 20), o + Vector2(x + 8, 40), o + Vector2(0, 40)])
		draw_colored_polygon(t, tint.darkened(0.25)); draw_polyline(Pen.edge(t), INK, 7.0, true); draw_polyline(Pen.edge(t), Kit.BRASS, 2.5, true)
		draw_string_outline(f, o + Vector2(26, 30), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 30, 7, INK); draw_string(f, o + Vector2(26, 30), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 30, Kit.BONE)
		for c in [p[0], p[1], p[2], p[3]]: for q in [[10.0, INK], [6.5, Kit.BRASS]]: draw_colored_polygon(PackedVector2Array([c + Vector2(-q[0], 0), c + Vector2(0, -q[0]), c + Vector2(q[0], 0), c + Vector2(0, q[0])]), q[1])

# The name of the game over a line of water that breaks at its end.
class Logo extends Control:
	var age := 0.0
	const FS := 148
	func _init() -> void: custom_minimum_size = Vector2(560, 206); mouse_filter = MOUSE_FILTER_IGNORE
	func _process(dt: float) -> void: age += dt; queue_redraw()
	func _draw() -> void:
		var f := Pen.face(); var at := Vector2(0, 128); var wide := f.get_string_size("Last Tide", HORIZONTAL_ALIGNMENT_LEFT, -1, FS).x
		var go := ease(clampf(age / 0.9, 0.0, 1.0), 0.35)
		for q in [[0.0, Kit.BRASS, 6.0], [13.0, Color("e8566a"), 4.0]]: # two lines of water, the upper one curling over
			var p := PackedVector2Array(); var n := 64; var x1: float = wide - 8.0 - q[0] * 3.0
			for i in n + 1: var u := float(i) / n; p.append(Vector2(lerpf(-160.0, x1, u), 172.0 + q[0] + sin(u * 15.0 - age * 1.1) * 5.0 * (1.0 - u * u)))
			if q[0] == 0.0:
				var c := p[n] + Vector2(0, -24) # the crest: a spiral, closing as it goes
				for i in range(1, 30): var u := i / 29.0; p.append(c + Vector2.from_angle(PI / 2 - u * 5.2) * (24.0 * (1.0 - u * 0.72)))
			p = p.slice(0, maxi(2, int(p.size() * go)))
			draw_polyline(p, INK, q[2] + 8.0, true); draw_polyline(p, q[1], q[2], true)
		draw_string_outline(f, at + Vector2(7, 9), "Last Tide", HORIZONTAL_ALIGNMENT_LEFT, -1, FS, 20, INK)
		draw_string_outline(f, at + Vector2(6, 7), "Last Tide", HORIZONTAL_ALIGNMENT_LEFT, -1, FS, 6, Color("d8385c"))
		draw_string_outline(f, at, "Last Tide", HORIZONTAL_ALIGNMENT_LEFT, -1, FS, 14, INK)
		draw_string(f, at, "Last Tide", HORIZONTAL_ALIGNMENT_LEFT, -1, FS, Kit.BONE)

static func tide() -> ColorRect:
	var r := ColorRect.new(); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; var m := ShaderMaterial.new(); m.shader = load("res://shaders/tide.gdshader"); r.material = m
	r.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE); r.offset_top = -160
	r.resized.connect(func(): m.set_shader_parameter("size", r.size))
	m.set_shader_parameter("lift", 0.0); r.ready.connect(func(): r.create_tween().tween_property(m, "shader_parameter/lift", 1.0, 0.9).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT))
	return r
# A gold inner line and four studs, for the panels that open over the menu.
static func trim(p: Control) -> void:
	p.draw.connect(func():
		var r := Rect2(Vector2(7, 7), p.size - Vector2(14, 14)); p.draw_rect(r, Color(Kit.BRASS, 0.55), false, 1.5)
		for c in [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]:
			for q in [[11.0, INK], [7.5, Kit.BRASS]]: p.draw_colored_polygon(PackedVector2Array([c + Vector2(-q[0], 0), c + Vector2(0, -q[0]), c + Vector2(q[0], 0), c + Vector2(0, q[0])]), q[1]))
