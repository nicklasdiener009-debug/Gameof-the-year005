class_name SpeedLever
extends Control
## A lever over a row of places. Drag it, or use the arrow keys. `moved` comes at every place it
## passes, `let_go` once at the end.

signal moved(place: int)
signal let_go(place: int)

const SIDE := 16.0
const RAIL := 24.0

## The number under each place, and the place that counts as normal (-1 when there is none).
var marks: Array[float] = []
var normal := -1
var place := 0
var moving := false

var _by_key := false
## How a mark is written, such as "{n}%".
var _format := Callable()


func _init() -> void:
	custom_minimum_size = Vector2(200, 62)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	focus_mode = Control.FOCUS_ALL
	mouse_default_cursor_shape = Control.CURSOR_HSIZE
	focus_entered.connect(queue_redraw)
	focus_exited.connect(_end)


func show_places(places: Array[float], at: float, usual: float, format: Callable) -> void:
	marks = places
	_format = format
	normal = marks.find(usual)
	place = 0
	for i in marks.size():
		if absf(marks[i] - at) < absf(marks[place] - at):
			place = i
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if marks.size() < 2:
		return
	var button := event as InputEventMouseButton
	if button and button.button_index == MOUSE_BUTTON_LEFT:
		if button.pressed:
			moving = true
			_by_key = false
			_go(_place_at(button.position.x))
		else:
			_end()
		accept_event()
	elif event is InputEventMouseMotion and moving and not _by_key:
		_go(_place_at((event as InputEventMouseMotion).position.x))
		accept_event()
	elif event.is_action("ui_left") or event.is_action("ui_right"):
		if event.is_pressed():
			moving = true
			_by_key = true
			_go(place + (1 if event.is_action("ui_right") else -1))
		else:
			_end()
		accept_event()


func _go(to: int) -> void:
	to = clampi(to, 0, marks.size() - 1)
	if to != place:
		place = to
		moved.emit(place)
	queue_redraw()


func _end() -> void:
	queue_redraw()
	if moving:
		moving = false
		let_go.emit(place)


func _x(at: int) -> float:
	return SIDE + (size.x - 2.0 * SIDE) * at / maxf(marks.size() - 1, 1.0)


func _place_at(x: float) -> int:
	return roundi((x - SIDE) / (size.x - 2.0 * SIDE) * (marks.size() - 1))


func _draw() -> void:
	if marks.size() < 2:
		return
	var last := marks.size() - 1
	draw_style_box(Look.box(Color(Look.INK, 0.22), Look.INK_SOFT, 1, 5, 0), Rect2(SIDE - 6, RAIL - 6, size.x - 2 * SIDE + 12, 12))
	draw_rect(Rect2(SIDE - 4, RAIL - 4, _x(mini(place, normal if normal >= 0 else last)) - SIDE + 4, 8), Look.LEAF)
	if normal >= 0:
		# Above the usual place the rail is striped: from here on it costs extra.
		var from := _x(normal)
		var to := _x(last) + 4.0
		if place > normal:
			draw_rect(Rect2(from, RAIL - 4, _x(place) - from, 8), Look.WAX)
		var x := from + 6.0
		while x < to - 4.0:
			draw_line(Vector2(x, RAIL + 4), Vector2(x + 5, RAIL - 4), Color(Look.WAX, 0.75) if x > _x(place) else Color(Look.CREAM, 0.5), 1.5, true)
			x += 9.0
	for i in marks.size():
		var big := i == 0 or i == last or i == normal or is_zero_approx(fmod(marks[i], 50.0))
		if big:
			draw_line(Vector2(_x(i), RAIL + 9), Vector2(_x(i), RAIL + 16), Look.INK, 2.0 if i == normal else 1.0)
			_mark(i)
	if normal >= 0:
		draw_colored_polygon(PackedVector2Array([Vector2(_x(normal) - 5, RAIL - 15), Vector2(_x(normal) + 5, RAIL - 15), Vector2(_x(normal), RAIL - 8)]), Look.INK)
	# The handle: an iron plate with a wooden grip.
	var at := Vector2(_x(place), RAIL)
	draw_style_box(Look.box(Look.IRON, Look.INK, 1, 4, 0), Rect2(at - Vector2(10, 15), Vector2(20, 30)))
	draw_style_box(Look.box(Look.GOLD if moving else Look.OAK_EDGE, Look.INK, 1, 3, 0), Rect2(at - Vector2(5, 11), Vector2(10, 22)))
	if has_focus(true):
		draw_style_box(Look.box(Color.TRANSPARENT, Look.GOLD, 2, 5, 0), Rect2(at - Vector2(13, 18), Vector2(26, 36)))


func _mark(i: int) -> void:
	var words: String = _format.call(marks[i])
	var font := Look.font("bold" if i == normal else "regular")
	var wide := font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, Look.SMALL).x
	var x := clampf(_x(i) - wide / 2.0, 0.0, size.x - wide)
	draw_string(font, Vector2(x, RAIL + 32), words, HORIZONTAL_ALIGNMENT_LEFT, -1, Look.SMALL, Look.INK if i == normal else Look.INK_SOFT)
