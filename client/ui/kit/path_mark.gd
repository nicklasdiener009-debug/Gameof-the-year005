class_name PathMark
extends Control
## One stop on a path: a round sign on a line. Done has a tick, open an empty gold ring, locked a lock.

var state := ""
var _first := false
var _last := false
var _flat := false


## `flat` lays the path from left to right.
static func make(is_state: String, first: bool, last: bool, flat: bool = false) -> PathMark:
	var m := PathMark.new()
	m.state = is_state
	m._first = first
	m._last = last
	m._flat = flat
	m.custom_minimum_size = Vector2(34, 34)
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return m


func _draw() -> void:
	var middle := size / 2.0
	var along := Vector2(size.x / 2.0, 0) if _flat else Vector2(0, size.y / 2.0)
	var dark := Look.LEAF if state == "done" else Look.PARCHMENT_EDGE
	if not _first:
		draw_line(middle - along, middle, Look.LEAF if state != "locked" else Look.PARCHMENT_EDGE, 4.0)
	if not _last:
		draw_line(middle, middle + along, dark, 4.0)
	match state:
		"done":
			draw_circle(middle, 13.0, Look.LEAF, true, -1.0, true)
			draw_polyline(PackedVector2Array([middle + Vector2(-6, 0), middle + Vector2(-1.5, 5), middle + Vector2(7, -5)]), Look.CREAM, 3.0, true)
		"open":
			draw_circle(middle, 14.0, Look.GOLD, true, -1.0, true)
			draw_circle(middle, 9.0, Look.CREAM, true, -1.0, true)
			draw_circle(middle, 4.0, Look.INK, true, -1.0, true)
		_:
			draw_circle(middle, 13.0, Look.PARCHMENT_EDGE, true, -1.0, true)
			draw_arc(middle + Vector2(0, -2), 4.0, PI, TAU, 12, Look.INK_SOFT, 2.0, true)
			draw_rect(Rect2(middle + Vector2(-6, -2), Vector2(12, 8)), Look.INK_SOFT)
	draw_arc(middle, 14.0, 0.0, TAU, 40, Look.INK, 1.5, true)
