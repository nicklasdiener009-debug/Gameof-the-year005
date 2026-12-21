class_name Slot
extends Button
## A square place for a stack: icon and amount. Empty when `item` is empty.

const SIZE := 58.0

var item := ""


static func make(item_id: String = "", amount: float = 0.0, side: float = SIZE) -> Slot:
	var s := Slot.new()
	s.item = item_id
	s.custom_minimum_size = Vector2(side, side)
	s.add_theme_stylebox_override("normal", Look.box(Color(Look.INK, 0.13), Look.PARCHMENT_EDGE, 1, 3, 0))
	s.add_theme_stylebox_override("hover", Look.box(Look.CREAM, Look.GOLD, 2, 3, 0))
	s.add_theme_stylebox_override("pressed", Look.box(Look.CREAM, Look.INK, 2, 3, 0))
	s.add_theme_stylebox_override("disabled", Look.box(Color(Look.INK, 0.07), Look.PARCHMENT_EDGE, 1, 3, 0))
	if item_id.is_empty():
		s.disabled = true
		return s
	var i := Icon.make("item." + item_id, side * 0.72)
	i.position = Vector2(side * 0.14, side * 0.06)
	i.size = i.custom_minimum_size
	s.add_child(i)
	if amount > 0.0:
		var l := Kit.label(Words.amount(item_id, amount), Look.SMALL, Look.INK, "bold")
		l.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
		l.offset_top = -20
		l.offset_right = -4
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		l.add_theme_color_override("font_outline_color", Look.PARCHMENT)
		l.add_theme_constant_override("outline_size", 5)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		s.add_child(l)
	s.tooltip_text = Words.name_of("item", item_id)
	var more := Words.text_of("item", item_id, "description")
	if more:
		s.tooltip_text += "\n" + more
	return s


## Godot makes tooltips as wide as their longest line; this one wraps.
func _make_custom_tooltip(words: String) -> Object:
	return Tip.make(words)
