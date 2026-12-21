class_name BodyFigure
extends Control
## A person drawn from the front, with seven parts that can be chosen. The person looks at you, so
## the right arm is on the left side of the picture. Each part has a card with its name beside it.

signal chosen(part: String)

## The drawing counts in a sheet this large and is scaled to the room it gets.
const PAPER := Vector2(200, 440)
const CARD := 164.0
## Outline of each part, before its corners are rounded.
const SHAPES: Dictionary[String, Array] = {
	"right_arm": [Vector2(62, 88), Vector2(46, 97), Vector2(36, 158), Vector2(26, 214), Vector2(45, 220), Vector2(56, 166), Vector2(66, 122)],
	"right_leg": [Vector2(66, 214), Vector2(98, 214), Vector2(97, 310), Vector2(94, 394), Vector2(92, 416), Vector2(54, 416), Vector2(56, 402), Vector2(68, 390), Vector2(66, 310)],
	"chest": [Vector2(64, 87), Vector2(86, 78), Vector2(114, 78), Vector2(136, 87), Vector2(134, 158), Vector2(66, 158)],
	"stomach": [Vector2(66, 156), Vector2(134, 156), Vector2(146, 246), Vector2(54, 246)],
	"head": [Vector2(76, 26), Vector2(86, 10), Vector2(114, 10), Vector2(124, 26), Vector2(122, 54), Vector2(110, 72), Vector2(90, 72), Vector2(78, 54)],
}
## Where the line to the card ends, on which side and how high the card stands.
const CARDS: Dictionary[String, Array] = {
	"head": [Vector2(82, 40), false, 0.09],
	"right_arm": [Vector2(42, 150), false, 0.41],
	"right_leg": [Vector2(72, 330), false, 0.77],
	"chest": [Vector2(124, 110), true, 0.11],
	"left_arm": [Vector2(158, 150), true, 0.35],
	"stomach": [Vector2(130, 215), true, 0.59],
	"left_leg": [Vector2(128, 330), true, 0.83],
}
## Each wound has a sign; its words are in health.json.
const SIGNS: Dictionary[String, String] = {
	"bleeding": "ui.bleed",
	"heavy_bleeding": "ui.bleed",
	"broken": "ui.break",
	"splinted": "item.splint",
	"ruined": "ui.cross",
}
const ORDER: Array[String] = ["right_leg", "left_leg", "right_arm", "left_arm", "stomach", "chest", "head"]

var _colours: Dictionary[String, Color] = {}
var _cards: Dictionary[String, Control] = {}
var _wounds: Dictionary[String, Array] = {}
var _selected := ""
var _over := ""
static var _round: Dictionary[String, PackedVector2Array] = {}


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	mouse_exited.connect(_point_at.bind(""))
	resized.connect(_place)


## The colour of a part, the icons on it and the card beside it.
func set_part(part: String, colour: Color, wounds: Array[String], card: Control) -> void:
	_colours[part] = colour
	_wounds[part] = wounds
	_cards[part] = card
	add_child(card)
	card.minimum_size_changed.connect(_place)
	_place()


func select(part: String) -> void:
	_selected = part
	queue_redraw()


func _grow() -> float:
	return minf((size.x - 2.0 * CARD) / (PAPER.x - 20.0), size.y / PAPER.y)


func _to_screen(p: Vector2) -> Vector2:
	return size / 2.0 + (p - PAPER / 2.0) * _grow()


func _place() -> void:
	for part: String in _cards:
		var card := _cards[part]
		var high := card.get_combined_minimum_size().y
		var top := clampf(size.y * float(CARDS[part][2]) - high / 2.0, 0.0, maxf(size.y - high, 0.0))
		card.position = Vector2(size.x - CARD if CARDS[part][1] else 0.0, top)
		card.size = Vector2(CARD, high)
	queue_redraw()


static func _shape(part: String) -> PackedVector2Array:
	if not _round.has(part):
		var mirrored := part.begins_with("left_")
		var from: Array = SHAPES[part.replace("left_", "right_")]
		var points: PackedVector2Array = []
		for p: Vector2 in from:
			points.append(Vector2(PAPER.x - p.x, p.y) if mirrored else p)
		var small := Geometry2D.offset_polygon(points, -6.0)
		if not small.is_empty():
			var smooth := Geometry2D.offset_polygon(small[0], 6.0, Geometry2D.JOIN_ROUND)
			if not smooth.is_empty():
				points = smooth[0]
		_round[part] = points
	return _round[part]


func _part_at(at: Vector2) -> String:
	var p := (at - size / 2.0) / _grow() + PAPER / 2.0
	for i in range(ORDER.size() - 1, -1, -1):
		if Geometry2D.is_point_in_polygon(p, _shape(ORDER[i])):
			return ORDER[i]
	return ""


func _point_at(part: String) -> void:
	if part != _over:
		_over = part
		mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if part else Control.CURSOR_ARROW
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_point_at(_part_at((event as InputEventMouseMotion).position))
	var press := event as InputEventMouseButton
	if press and press.pressed and press.button_index == MOUSE_BUTTON_LEFT:
		var part := _part_at(press.position)
		if part:
			accept_event()
			chosen.emit(part)


func _draw() -> void:
	for part: String in _cards:
		var card := _cards[part]
		var right: bool = CARDS[part][1]
		var from := Vector2(card.position.x if right else CARD, card.position.y + card.size.y / 2.0)
		var to := _to_screen(CARDS[part][0])
		var bend := Vector2(from.x + (-12.0 if right else 12.0), from.y)
		var strong := part == _selected
		draw_polyline(PackedVector2Array([from, bend, to]), Look.INK if strong else Look.INK_SOFT, 2.0 if strong else 1.0, true)
	draw_set_transform(_to_screen(Vector2(PAPER.x / 2.0, 420)), 0.0, Vector2(1.0, 0.14))
	draw_circle(Vector2.ZERO, 74.0 * _grow(), Color(Look.INK, 0.16), true, -1.0, true)
	draw_set_transform(size / 2.0 - PAPER / 2.0 * _grow(), 0.0, Vector2.ONE * _grow())
	# Hands and neck lie under the clothes.
	for x: float in [34.0, 166.0]:
		draw_circle(Vector2(x, 224), 11.0, Look.INK, true, -1.0, true)
		draw_circle(Vector2(x, 224), 9.4, Color("e3b98f"), true, -1.0, true)
	draw_rect(Rect2(90, 62, 20, 24), Color("cf9f74"))
	for part in ORDER:
		_draw_part(part)
	_draw_clothes()
	for part: String in _cards:
		var middle: Vector2 = CARDS[part][0]
		draw_circle(middle, 3.4, Look.INK, true, -1.0, true)
		draw_circle(middle, 2.0, Look.CREAM, true, -1.0, true)
		_draw_wounds(part)


func _draw_part(part: String) -> void:
	var shape := _shape(part)
	var colour: Color = _colours.get(part, Look.PARCHMENT_EDGE)
	if part == _over:
		colour = colour.lightened(0.14)
	draw_colored_polygon(shape, colour)
	var edge := shape.duplicate()
	edge.append(shape[0])
	if part == _selected:
		draw_polyline(edge, Look.INK, 7.0, true)
		draw_polyline(edge, Look.GOLD, 4.0, true)
	else:
		draw_polyline(edge, Look.INK, 2.2, true)


func _draw_clothes() -> void:
	var ink := Color(Look.INK, 0.7)
	# Face in the opening of the hood.
	draw_set_transform(size / 2.0 - PAPER / 2.0 * _grow() + Vector2(100, 43) * _grow(), 0.0, Vector2(0.8, 1.0) * _grow())
	draw_circle(Vector2.ZERO, 20.5, Look.INK, true, -1.0, true)
	draw_circle(Vector2.ZERO, 19.0, Color("e3b98f"), true, -1.0, true)
	draw_set_transform(size / 2.0 - PAPER / 2.0 * _grow(), 0.0, Vector2.ONE * _grow())
	for x: float in [93.5, 106.5]:
		draw_circle(Vector2(x, 41), 1.9, Look.INK, true, -1.0, true)
	draw_line(Vector2(100, 43), Vector2(99, 48), ink, 1.4, true)
	draw_arc(Vector2(100, 50), 5.0, 0.5, PI - 0.5, 10, ink, 1.4, true)
	# Lacing, belt with buckle, folds and boots.
	draw_polyline(PackedVector2Array([Vector2(91, 81), Vector2(100, 104), Vector2(109, 81)]), ink, 1.6, true)
	for y: float in [88.0, 94.0]:
		draw_line(Vector2(94.5, y), Vector2(105.5, y), ink, 1.2, true)
	draw_rect(Rect2(66, 160, 68, 11), Look.OAK_EDGE)
	draw_rect(Rect2(66, 160, 68, 11), Look.INK, false, 1.4)
	draw_rect(Rect2(93, 158, 14, 15), Look.GOLD)
	draw_rect(Rect2(93, 158, 14, 15), Look.INK, false, 1.4)
	for x: float in [82.0, 100.0, 118.0]:
		draw_line(Vector2(100 + (x - 100) * 0.9, 184), Vector2(100 + (x - 100) * 1.35, 238), Color(ink, 0.35), 1.5, true)
	for side: float in [-1.0, 1.0]:
		draw_line(Vector2(100 + side * 4.0, 352), Vector2(100 + side * 33.0, 352), ink, 2.0, true)
		draw_line(Vector2(100 + side * 5.0, 361), Vector2(100 + side * 33.0, 361), Color(ink, 0.4), 1.4, true)
		draw_line(Vector2(100 + side * 56.0, 196), Vector2(100 + side * 72.0, 200), ink, 1.6, true)


func _draw_wounds(part: String) -> void:
	var icons: Array = _wounds[part]
	var at: Vector2 = CARDS[part][0]
	var shape := _shape(part)
	var centre := Vector2.ZERO
	for p in shape:
		centre += p / shape.size()
	at = Vector2(centre.x, at.y + 24.0)
	for i in icons.size():
		draw_texture_rect(Icon.texture_for(str(icons[i])), Rect2(at + Vector2(-13, i * 30.0 - 13.0), Vector2(26, 26)), false)
