class_name HandBar
extends VBoxContainer
## The row of things a number key takes in hand, and one line of help above it.

const SIDE := 52.0

var _slots: Array = []
var _kind := ""
var _id := ""
var _row := HBoxContainer.new()
var _hint := Label.new()
var _progress := Kit.bar(0.0, Look.GOLD, 10)
var _bad := false
static var _keys: Dictionary = {}


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 8)
	alignment = ALIGNMENT_END
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.size_flags_horizontal = SIZE_SHRINK_CENTER
	_hint.add_theme_font_override("font", Look.font("bold"))
	_hint.add_theme_color_override("font_color", Look.CREAM)
	_hint.hide()
	_progress.custom_minimum_size.x = 180
	_progress.size_flags_horizontal = SIZE_SHRINK_CENTER
	_progress.mouse_filter = MOUSE_FILTER_IGNORE
	_progress.hide()
	_row.add_theme_constant_override("separation", 5)
	_row.alignment = ALIGNMENT_CENTER
	add_child(_progress)
	add_child(_hint)
	add_child(_row)


## Each slot is [kind, id] as in `UiRoot.build_chosen`; an empty list for an empty slot.
func set_slots(slots: Array) -> void:
	_slots = slots
	Kit.clear(_row)
	for n in slots.size():
		var s := Peg.new()
		s.number = str((n + 1) % 10)
		if slots[n].size() == 2:
			s.picture = Icon.texture_for(icon_of(slots[n][0], slots[n][1]))
		_row.add_child(s)
	set_held(_kind, _id)


## What is in the hands now; "" for nothing.
func set_held(kind: String, id: String) -> void:
	_kind = kind
	_id = id
	for n in _slots.size():
		(_row.get_child(n) as Peg).held = kind != "" and _slots[n] == [kind, id]


## See `UiRoot.set_hint`.
func set_hint(key: String, gaps: Dictionary = {}, bad: bool = false) -> void:
	_hint.visible = key != ""
	if key.is_empty():
		return
	if _keys.is_empty():
		for action in InputMap.get_actions():
			_keys["k_" + action] = Hud.key_of(action)
	var words := Words.say(key, gaps.merged(_keys))
	if words == _hint.text and bad == _bad:
		return
	_hint.text = words
	_bad = bad
	_hint.add_theme_stylebox_override("normal", InkBox.make(Color(Look.WAX if bad else Look.OAK, 0.85), Color(Look.GOLD, 0.6), 1.0, 7))


func set_progress(part: float) -> void:
	_progress.visible = part > 0.0
	_progress.value = part


## The icon of something from the build menu.
static func icon_of(kind: String, id: String) -> String:
	match kind:
		"structure":
			return "structure." + id
		"line", "junction", "vehicle":
			return "transport." + id
	return "machine." + id


class Peg extends Control:
	var number := ""
	var picture: Texture2D
	var held := false:
		set(to):
			held = to
			queue_redraw()

	func _init() -> void:
		custom_minimum_size = Vector2(SIDE, SIDE)
		mouse_filter = MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var all := Rect2(Vector2.ZERO, size)
		if held:
			draw_style_box(InkBox.make(Look.GILT, Look.GOLD, 2.0, 0), all)
		else:
			draw_style_box(InkBox.make(Color(Look.PARCHMENT, 0.78 if picture else 0.3), Look.INK, 1.0, 0), all)
		if picture:
			draw_texture_rect(picture, all.grow(-6), false)
		var font := Look.font("bold")
		draw_string_outline(font, Vector2(4, 15), number, HORIZONTAL_ALIGNMENT_LEFT, -1, Look.SMALL, 4, Look.CREAM)
		draw_string(font, Vector2(4, 15), number, HORIZONTAL_ALIGNMENT_LEFT, -1, Look.SMALL, Look.INK)
