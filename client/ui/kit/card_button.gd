class_name CardButton
extends Button
## A button that holds a small layout instead of one line of text, and is as high as it needs.

var _room := MarginContainer.new()


## `chosen` gives it the green edge; put a tick or a word inside as well.
static func make(inside: Control, press: Callable, chosen: bool = false, pad: int = 7) -> CardButton:
	var b := CardButton.new()
	b.pressed.connect(press)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var plain := Look.box(Color(Look.CREAM, 0.42), Look.PARCHMENT_EDGE, 1, 3, 0)
	if chosen:
		plain = Look.box(Look.CREAM, Look.LEAF, 2, 3, 0)
	b.add_theme_stylebox_override("normal", plain)
	b.add_theme_stylebox_override("hover", plain if chosen else Look.box(Look.CREAM, Look.INK_SOFT, 1, 3, 0))
	b.add_theme_stylebox_override("pressed", Look.box(Look.CREAM, Look.INK, 2, 3, 0))
	b.add_theme_stylebox_override("disabled", Look.box(Color(Look.INK, 0.06), Look.PARCHMENT_EDGE, 1, 3, 0))
	for side: String in ["left", "right", "top", "bottom"]:
		b._room.add_theme_constant_override("margin_" + side, pad)
	b._room.set_anchors_preset(Control.PRESET_FULL_RECT)
	b._room.add_child(inside)
	b.add_child(b._room)
	_let_through(b._room)
	b._room.minimum_size_changed.connect(b._fit)
	return b


func _ready() -> void:
	_fit()


func _fit() -> void:
	custom_minimum_size.y = _room.get_combined_minimum_size().y


static func _let_through(c: Control) -> void:
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for child in c.get_children():
		if child is Control:
			_let_through(child as Control)


func _make_custom_tooltip(words: String) -> Object:
	return Tip.make(words)
