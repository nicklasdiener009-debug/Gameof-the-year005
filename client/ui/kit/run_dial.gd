class_name RunDial
extends Control
## How far one run of a machine is: a ring that fills, with the part done in the middle.

var part := 0.0
var words := ""
var colour := Look.LEAF


static func make(done: float, inside: String, tint: Color, side: float = 100.0) -> RunDial:
	var d := RunDial.new()
	d.part = clampf(done, 0.0, 1.0)
	d.words = inside
	d.colour = tint
	d.custom_minimum_size = Vector2(side, side)
	d.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return d


func _draw() -> void:
	var middle := size / 2.0
	var radius := minf(size.x, size.y) / 2.0 - 8.0
	# Teeth, so that it reads as a wheel of the machine.
	for i in 12:
		var out := Vector2.from_angle(TAU * i / 12.0)
		draw_line(middle + out * radius, middle + out * (radius + 7.0), Look.INK_SOFT, 7.0, true)
	draw_circle(middle, radius + 2.0, Look.INK_SOFT, true, -1.0, true)
	draw_circle(middle, radius - 9.0, Look.CREAM, true, -1.0, true)
	draw_arc(middle, radius - 4.0, 0.0, TAU, 64, Look.PARCHMENT_EDGE, 8.0, true)
	if part > 0.0:
		draw_arc(middle, radius - 4.0, -PI / 2.0, -PI / 2.0 + TAU * part, 64, colour, 8.0, true)
	if words.is_empty():
		return
	var font := Look.font("bold")
	var wide := font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, Look.BIG).x
	draw_string(font, middle + Vector2(-wide / 2.0, 7.0), words, HORIZONTAL_ALIGNMENT_LEFT, -1, Look.BIG, Look.INK)
