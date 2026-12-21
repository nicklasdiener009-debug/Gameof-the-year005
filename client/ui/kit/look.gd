class_name Look
## Colours, fonts, sizes and the theme of all screens: an illuminated book.
## Leather and brass outside, vellum with ink, gold and wax inside.
## Sizes count in the 1280 x 720 of the project; Godot scales them to the real screen.

const OAK := Color("2b221b")
const OAK_LIGHT := Color("40332a")
const OAK_EDGE := Color("5c4a3b")
const LEATHER := Color("3a1f17")
const IRON := Color("74706a")
const PARCHMENT := Color("eadfc6")
const PARCHMENT_DARK := Color("dccdab")
const PARCHMENT_EDGE := Color("b9a57e")
const INK := Color("2a211a")
const INK_SOFT := Color("5e4f40")
const CREAM := Color("f3ead6")
const CREAM_SOFT := Color("c9b99c")
## Meanings. Never the only sign: a word, a number or an icon always says the same.
const WAX := Color("a2341f")
const LEAF := Color("3f6a45")
const GOLD := Color("d9a93f")
## A breath of gold on the page, under the pointer.
const GILT := Color("f5dfa0")
const SLATE := Color("23477f")
## The red of headings in old books.
const RUBRIC := Color("8f2a1b")

## Smallest text that stays readable on a 1280 x 720 window and on a MacBook.
const SMALL := 15
const BODY := 17
const BIG := 21
const TITLE := 34

const GAP := 8

static var _theme: Theme
static var _body: Dictionary[String, Font] = {}


## Text font. "regular", "medium" or "bold". Figures have equal height and width, so columns line up.
static func font(weight: String = "regular") -> Font:
	if not _body.has(weight):
		var f := FontVariation.new()
		if weight == "title":
			f.base_font = load("res://ui/fonts/GrenzeGotisch.ttf")
			f.variation_opentype = {"wght": 560}
		else:
			f.base_font = load("res://ui/fonts/AlegreyaSans-%s.ttf" % weight.capitalize())
			f.opentype_features = {"lnum": 1, "tnum": 1}
		_body[weight] = f
	return _body[weight]


## A frame drawn with a pen. `radius` above 8 makes a round one, such as a lamp.
static func box(fill: Color, edge: Color = Color.TRANSPARENT, width: int = 0, radius: int = 3, pad: int = 6) -> StyleBox:
	if radius <= 8:
		return InkBox.make(fill, edge, width, pad)
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = edge
	s.set_border_width_all(width)
	s.set_corner_radius_all(radius)
	s.set_content_margin_all(pad)
	s.anti_aliasing_size = 0.6
	return s


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = font()
	t.default_font_size = BODY
	t.set_color("font_color", "Label", INK)
	t.set_constant("line_spacing", "Label", 0)

	_button(t, "Button", InkBox.make(Color(CREAM, 0.55), INK_SOFT, 1.0, 7), InkBox.make(GILT, INK, 1.2, 7, 3), InkBox.make(SLATE, INK, 1.2, 7, 3), INK, CREAM)
	t.set_font("font", "Button", font("medium"))
	# The one thing to do on a screen: gold leaf.
	t.set_type_variation("Main", "Button")
	_button(t, "Main", InkBox.make(GOLD, INK, 1.5, 8, 3, 0.28), InkBox.make(GOLD.lightened(0.25), INK, 1.5, 8, 3, 0.3), InkBox.make(GOLD.darkened(0.2), INK, 1.5, 8, 3), INK, INK)
	t.set_font("font", "Main", font("bold"))
	# On the leather cover: tabs and window buttons.
	t.set_type_variation("OnOak", "Button")
	_button(t, "OnOak", InkBox.make(Color(0, 0, 0, 0.32), Color(GOLD, 0.45), 1.0, 7), InkBox.make(Color(GOLD, 0.28), GOLD, 1.0, 7), InkBox.make(PARCHMENT, GOLD, 1.5, 7, 3), CREAM, INK)
	# A row in a list on the page.
	t.set_type_variation("Row", "Button")
	_button(t, "Row", box(Color.TRANSPARENT, Color.TRANSPARENT, 0, 3, 5), InkBox.make(GILT, PARCHMENT_EDGE, 1.0, 5), InkBox.make(SLATE, INK, 1.0, 5), INK, CREAM)
	# A box to tick: only its words and the box, no button around it.
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
		t.set_stylebox(state, "CheckBox", box(Color.TRANSPARENT, Color.TRANSPARENT, 0, 3, 4))
	t.set_stylebox("focus", "CheckBox", box(Color.TRANSPARENT, GOLD, 2, 3, 4))
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color", "font_focus_color"]:
		t.set_color(state, "CheckBox", INK)
	t.set_icon("checked", "CheckBox", _tick_box(true))
	t.set_icon("unchecked", "CheckBox", _tick_box(false))

	t.set_stylebox("normal", "LineEdit", InkBox.make(Color(CREAM, 0.8), INK_SOFT, 1.0, 6))
	t.set_stylebox("focus", "LineEdit", box(Color.TRANSPARENT, SLATE, 2, 3, 6))
	t.set_color("font_color", "LineEdit", INK)
	t.set_color("font_placeholder_color", "LineEdit", INK_SOFT)
	for state: String in ["clear_button_color", "clear_button_color_pressed"]:
		t.set_color(state, "LineEdit", INK)
	t.set_color("caret_color", "LineEdit", INK)
	t.set_color("selection_color", "LineEdit", Color(GOLD, 0.6))
	t.set_color("font_selected_color", "LineEdit", INK)

	t.set_stylebox("background", "ProgressBar", box(Color(INK, 0.13), INK, 1, 2, 0))
	t.set_stylebox("fill", "ProgressBar", box(LEAF, Color.TRANSPARENT, 0, 2, 0))
	for bar: String in ["VScrollBar", "HScrollBar"]:
		t.set_stylebox("scroll", bar, box(Color(INK, 0.1), Color.TRANSPARENT, 0, 4, 4))
		t.set_stylebox("grabber", bar, box(Color(INK, 0.4), Color.TRANSPARENT, 0, 4, 4))
		t.set_stylebox("grabber_highlight", bar, box(Color(INK, 0.6), Color.TRANSPARENT, 0, 4, 4))
		t.set_stylebox("grabber_pressed", bar, box(INK, Color.TRANSPARENT, 0, 4, 4))
	# A pen line with a gold seal to push along it.
	var line := box(Color(INK, 0.55), Color.TRANSPARENT, 0, 1, 0)
	line.content_margin_top = 1.5
	line.content_margin_bottom = 1.5
	t.set_stylebox("slider", "HSlider", line)
	var inked := box(WAX, Color.TRANSPARENT, 0, 1, 0)
	t.set_stylebox("grabber_area", "HSlider", inked)
	t.set_stylebox("grabber_area_highlight", "HSlider", inked)
	t.set_icon("grabber", "HSlider", _knob(GOLD))
	t.set_icon("grabber_highlight", "HSlider", _knob(GOLD.lightened(0.3)))
	t.set_stylebox("panel", "TooltipPanel", InkBox.make(OAK, GOLD, 1.0, 10, 3))
	t.set_color("font_color", "TooltipLabel", CREAM)
	t.set_font_size("font_size", "TooltipLabel", BODY)
	# A sunk part of the parchment, for groups that belong together.
	t.set_type_variation("Inset", "PanelContainer")
	t.set_stylebox("panel", "Inset", InkBox.make(Color(PARCHMENT_DARK, 0.55), INK_SOFT, 1.0, 10, 3))
	t.set_type_variation("Clear", "PanelContainer")
	t.set_stylebox("panel", "Clear", StyleBoxEmpty.new())
	for kind: String in ["VBoxContainer", "HBoxContainer"]:
		t.set_constant("separation", kind, GAP)
	for side: String in ["h_separation", "v_separation"]:
		t.set_constant(side, "GridContainer", GAP)
		t.set_constant(side, "HFlowContainer", GAP)
	_theme = t
	return t


static func _button(t: Theme, kind: String, plain: StyleBox, hover: StyleBox, down: StyleBox, ink: Color, ink_down: Color) -> void:
	t.set_stylebox("normal", kind, plain)
	t.set_stylebox("hover", kind, hover)
	t.set_stylebox("pressed", kind, down)
	t.set_stylebox("hover_pressed", kind, down)
	var off: InkBox = plain.duplicate()
	off.fill = Color(off.fill, off.fill.a * 0.4)
	off.line = Color(off.line, off.line.a * 0.4)
	off.shine = 0.0
	t.set_stylebox("disabled", kind, off)
	t.set_stylebox("focus", kind, box(Color.TRANSPARENT, GOLD, 2, 3, 0))
	t.set_color("font_color", kind, ink)
	t.set_color("font_hover_color", kind, INK if kind != "OnOak" else CREAM)
	t.set_color("font_focus_color", kind, ink)
	t.set_color("font_pressed_color", kind, ink_down)
	t.set_color("font_hover_pressed_color", kind, ink_down)
	t.set_color("font_disabled_color", kind, Color(ink, 0.6))


static func _tick_box(on: bool) -> Texture2D:
	var tick := "<path d='M5 11 L9.5 16.5 L18 3' fill='none' stroke='#8f2a1b' stroke-width='3' stroke-linecap='round'/>" if on else ""
	var picture := Image.new()
	picture.load_svg_from_string("<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22'><rect x='3' y='4' width='14' height='14' fill='#f3ead6' stroke='#2a211a' stroke-width='1.5'/>%s</svg>" % tick, 2.0)
	var t := ImageTexture.create_from_image(picture)
	t.set_size_override(Vector2i(22, 22))
	return t


static func _knob(colour: Color) -> Texture2D:
	var picture := Image.new()
	picture.load_svg_from_string("<svg xmlns='http://www.w3.org/2000/svg' width='20' height='20'><circle cx='10' cy='10' r='8' fill='#%s' stroke='#2a211a' stroke-width='1.5'/><circle cx='10' cy='10' r='4' fill='none' stroke='#2a211a' stroke-width='1'/></svg>" % colour.to_html(false), 2.0)
	var t := ImageTexture.create_from_image(picture)
	t.set_size_override(Vector2i(20, 20))
	return t
