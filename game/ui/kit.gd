extends RefCounted
# Colours, type and the handful of controls every screen is built from.
const BONE := Color("fff3df")
const DIM := Color("b3abd0")
const INK := Color("0d0a1e")
const PANEL := Color(0.058, 0.045, 0.135, 0.93)
const LINE := Color("4b4180")
const BLOOD := Color("c42a4c")
const ALLY := Color("58a6ff")
const FOE := Color("ff5560")
const BRASS := Color("ffc264")
const PICKED := Color("5a2f7a")

static var _theme: Theme
static func font(name: String) -> Font: return load("res://ui/fonts/%s-normal.woff2" % name)
static func box(bg: Color, line := Color.TRANSPARENT, w := 1, pad := 10.0) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = bg; b.border_color = line; b.set_border_width_all(w if line.a > 0 else 0)
	b.content_margin_left = pad * 1.6; b.content_margin_right = pad * 1.6; b.content_margin_top = pad; b.content_margin_bottom = pad
	return b
static func slant(bg: Color, line := Color.TRANSPARENT, w := 1) -> StyleBoxFlat: # buttons lean, with a bright edge on the side they lean from
	var b := box(bg, line, w); b.skew = Vector2(0.16, 0); b.border_width_left = 5 if line.a > 0 else 0; return b
static func theme() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	t.default_font = font("alegreya-sans-latin-500"); t.default_font_size = 19
	t.set_color("font_color", "Label", BONE)
	for c in ["Button", "OptionButton"]:
		t.set_stylebox("normal", c, slant(Color("1f1840"), Color("6a5cb0"))); t.set_stylebox("hover", c, slant(Color("38297a"), BRASS))
		t.set_stylebox("pressed", c, slant(PICKED, BRASS)); t.set_stylebox("disabled", c, slant(Color("14102a"), Color("2a2450")))
		t.set_stylebox("focus", c, slant(Color.TRANSPARENT, Color("ffffffaa"), 2))
		t.set_color("font_color", c, BONE); t.set_color("font_hover_color", c, Color.WHITE); t.set_color("font_pressed_color", c, Color.WHITE); t.set_color("font_disabled_color", c, Color("6f6794"))
		t.set_font("font", c, font("alegreya-sans-latin-700"))
	t.set_stylebox("normal", "LineEdit", box(Color("0d0a1e"), Color("6a5cb0"))); t.set_stylebox("focus", "LineEdit", box(Color("0d0a1e"), BRASS))
	t.set_color("font_color", "LineEdit", BONE); t.set_color("font_placeholder_color", "LineEdit", Color("8a82ae"))
	t.set_stylebox("panel", "PanelContainer", box(PANEL, LINE, 1, 18))
	t.set_stylebox("panel", "PopupMenu", box(Color("171132"), BRASS, 1, 6))
	t.set_stylebox("background", "ProgressBar", box(Color("0d0a1e"), LINE, 1, 0)); t.set_stylebox("fill", "ProgressBar", box(Color("ff8a4a"), Color.TRANSPARENT, 0, 0))
	for c in ["TabContainer"]:
		t.set_stylebox("panel", c, box(Color.TRANSPARENT, Color.TRANSPARENT, 0, 12)); t.set_stylebox("tab_selected", c, slant(PICKED, BRASS)); t.set_stylebox("tab_unselected", c, slant(Color("171132"), LINE)); t.set_stylebox("tab_hovered", c, slant(Color("38297a"), LINE)); t.set_font("font", c, font("alegreya-sans-latin-700")); t.set_constant("side_margin", c, 0)
	t.set_constant("separation", "VBoxContainer", 10); t.set_constant("separation", "HBoxContainer", 10); t.set_constant("h_separation", "GridContainer", 14); t.set_constant("v_separation", "GridContainer", 8)
	_theme = t
	return t

static func label(text: String, size := 19, color := BONE, title := false) -> Label:
	var l := Label.new()
	l.text = text; l.add_theme_font_size_override("font_size", size); l.add_theme_color_override("font_color", color)
	if title: l.add_theme_font_override("font", font("grenze-gotisch-latin-500"))
	return l
static func para(text: String, size := 18, color := BONE) -> Label:
	var l := label(text, size, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; l.custom_minimum_size.x = 60
	return l
static func button(text: String, on: Callable, big := false) -> Button:
	var b := Button.new()
	b.text = text; b.pressed.connect(on); b.custom_minimum_size.y = 58 if big else 44
	if big:
		b.add_theme_font_size_override("font_size", 25)
		b.add_theme_stylebox_override("normal", slant(BLOOD, Color("ffc264"))); b.add_theme_stylebox_override("hover", slant(Color("ea3f60"), Color("fff3df"))); b.add_theme_stylebox_override("pressed", slant(Color("8f1a3c"), Color("fff3df")))
	return b
static func row(items: Array, sep := 10) -> HBoxContainer:
	var h := HBoxContainer.new(); h.add_theme_constant_override("separation", sep)
	for i in items: h.add_child(i)
	return h
static func col(items: Array, sep := 10) -> VBoxContainer:
	var v := VBoxContainer.new(); v.add_theme_constant_override("separation", sep)
	for i in items: v.add_child(i)
	return v
static func fill(c: Control) -> Control:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); return c
static func grow(c: Control) -> Control:
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL; return c
