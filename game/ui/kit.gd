extends RefCounted
# Colours, type and the handful of controls every screen is built from.
const BONE := Color("e4dac6")
const DIM := Color("9a9184")
const INK := Color("0b0a0c")
const PANEL := Color(0.047, 0.043, 0.051, 0.93)
const LINE := Color("3a332d")
const BLOOD := Color("7a1319")
const ALLY := Color("4d9fe8")
const FOE := Color("e0382c")
const BRASS := Color("b08a4e")

static var _theme: Theme
static func font(name: String) -> Font: return load("res://ui/fonts/%s-normal.woff2" % name)
static func box(bg: Color, line := Color.TRANSPARENT, w := 1, pad := 10.0) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = bg; b.border_color = line; b.set_border_width_all(w if line.a > 0 else 0)
	b.content_margin_left = pad * 1.6; b.content_margin_right = pad * 1.6; b.content_margin_top = pad; b.content_margin_bottom = pad
	return b
static func theme() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	t.default_font = font("alegreya-sans-latin-500"); t.default_font_size = 19
	t.set_color("font_color", "Label", BONE)
	for c in ["Button", "OptionButton"]:
		t.set_stylebox("normal", c, box(Color("1b181b"), LINE)); t.set_stylebox("hover", c, box(Color("2c2425"), BRASS))
		t.set_stylebox("pressed", c, box(Color("3a1a1c"), BRASS)); t.set_stylebox("disabled", c, box(Color("121113"), Color("262225")))
		t.set_stylebox("focus", c, box(Color.TRANSPARENT, Color("ffffffaa"), 2))
		t.set_color("font_color", c, BONE); t.set_color("font_hover_color", c, Color.WHITE); t.set_color("font_pressed_color", c, Color.WHITE); t.set_color("font_disabled_color", c, Color("6b645b"))
		t.set_font("font", c, font("alegreya-sans-latin-700"))
	t.set_stylebox("normal", "LineEdit", box(Color("0a090b"), Color("5a4f42"))); t.set_stylebox("focus", "LineEdit", box(Color("0a090b"), BONE))
	t.set_color("font_color", "LineEdit", BONE); t.set_color("font_placeholder_color", "LineEdit", Color("857b6d"))
	t.set_stylebox("panel", "PanelContainer", box(PANEL, LINE, 1, 18))
	t.set_stylebox("panel", "PopupMenu", box(Color("151215"), BRASS, 1, 6))
	t.set_stylebox("background", "ProgressBar", box(Color("0a090b"), LINE, 1, 0)); t.set_stylebox("fill", "ProgressBar", box(Color("8f1a22"), Color.TRANSPARENT, 0, 0))
	for c in ["TabContainer"]:
		t.set_stylebox("panel", c, box(Color.TRANSPARENT, Color.TRANSPARENT, 0, 12)); t.set_stylebox("tab_selected", c, box(Color("3a1a1c"), BRASS)); t.set_stylebox("tab_unselected", c, box(Color("151315"), LINE)); t.set_stylebox("tab_hovered", c, box(Color("2c2425"), LINE)); t.set_font("font", c, font("alegreya-sans-latin-700")); t.set_constant("side_margin", c, 0)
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
		b.add_theme_stylebox_override("normal", box(BLOOD, Color("b5404a"))); b.add_theme_stylebox_override("hover", box(Color("97212a"), Color("e08a80"))); b.add_theme_stylebox_override("pressed", box(Color("5c0e13"), Color("e08a80")))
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
