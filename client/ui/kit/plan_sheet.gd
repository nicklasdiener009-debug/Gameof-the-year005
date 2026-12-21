class_name PlanSheet
extends Control
## A line as a master builder's sketch: raw materials on the left, the product on the right.
## It draws itself from left to right. Drag to move, wheel to zoom. Everything is drawn here,
## so that large plans stay fast and text stays sharp.

## A machine was clicked; -1 for the empty sheet.
signal picked(step: int)

const CARD := Vector2(206, 78)
const GAP := Vector2(44, 16)
## Width of the building in a step.
const HOUSE := 64.0
## Seconds in which the sketch draws itself.
const PEN_TIME := 1.3
const CLOSEST := 1.3
## Smaller would make the names unreadable on a small window.
const FARTHEST := 0.5
const START_AT_LEAST := 0.88

## Players who want no movement see the finished sketch at once.
static var calm := false

## {machine, icon, title, line, foot, tag, bad: bool, rank: int, load: 0 to 1}
var cards: Array[Dictionary] = []
## As in a plan: {item, from: [{step, per_min}], to: [...], lanes, carrier}
var flows: Array = []
var chosen := -1

var _at: Array[Vector2] = []
var _all := Rect2()
var _zoom := 1.0
var _shift := Vector2.ZERO
var _over := -1
var _held := false
var _moved := 0.0
var _last := 0
var _waiting := false
## How far the pen is, 0 to 1.
var _pen := 1.0


func _init() -> void:
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_STOP


## Shows a plan. `keep` leaves the view where it is, for small changes.
func show_plan(new_cards: Array[Dictionary], new_flows: Array, keep: bool = false, draw_itself: bool = false) -> void:
	cards = new_cards
	flows = new_flows
	_over = -1
	if chosen >= cards.size():
		chosen = -1
	_place()
	if not keep:
		_waiting = true
		_start()
	_pen = 0.0 if draw_itself and not calm else 1.0
	set_process(_pen < 1.0)
	queue_redraw()


func _process(delta: float) -> void:
	_pen = minf(_pen + delta / PEN_TIME, 1.0)
	set_process(_pen < 1.0)
	queue_redraw()


## Zooms out until all of it is in view, or as far as it goes.
func fit(least: float = FARTHEST) -> void:
	if _all.size == Vector2.ZERO:
		return
	var room := size - Vector2(32, 32)
	_zoom = clampf(minf(room.x / _all.size.x, room.y / _all.size.y), least, 1.0)
	_shift = size / 2.0 - _all.get_center() * _zoom
	queue_redraw()


## Large plans start readable, with the product in view.
func _start() -> void:
	# Before the first layout there is no size to fit into.
	if not _waiting or size.x < 50.0 or size.y < 50.0:
		return
	_waiting = false
	fit(START_AT_LEAST)
	if _all.size.x * _zoom > size.x:
		_shift.x = size.x - 20.0 - _all.end.x * _zoom
		for n in cards.size():
			if cards[n]["rank"] == 0:
				_shift.y = size.y / 2.0 - (_at[n].y + HOUSE / 2.0) * _zoom
				break
		_hold()


## Columns by rank. Inside a column, each card moves towards the middle of its neighbours.
func _place() -> void:
	_at.clear()
	_at.resize(cards.size())
	_all = Rect2()
	if cards.is_empty():
		return
	var columns: Dictionary[int, Array] = {}
	_last = 0
	for n in cards.size():
		var rank: int = cards[n]["rank"]
		_last = maxi(_last, rank)
		if not columns.has(rank):
			columns[rank] = []
		columns[rank].append(n)
	var near: Array[PackedInt32Array] = []
	near.resize(cards.size())
	for f: Dictionary in flows:
		for a: Dictionary in f["from"]:
			for b: Dictionary in f["to"]:
				near[int(a["step"])].append(int(b["step"]))
				near[int(b["step"])].append(int(a["step"]))
	var y: PackedFloat32Array = []
	y.resize(cards.size())
	for rank in columns:
		_stack(columns[rank], y)
	for sweep in 12:
		for rank in columns:
			var pull: Dictionary[int, float] = {}
			for n: int in columns[rank]:
				var sum := 0.0
				for m in near[n]:
					sum += y[m]
				pull[n] = sum / near[n].size() if near[n].size() else y[n]
			columns[rank].sort_custom(func(a: int, b: int) -> bool: return pull[a] < pull[b])
			_stack(columns[rank], y)
	for n in cards.size():
		_at[n] = Vector2((_last - int(cards[n]["rank"])) * (CARD.x + GAP.x), y[n])
		var box := Rect2(_at[n], CARD)
		_all = box if n == 0 else _all.merge(box)


func _stack(column: Array, y: PackedFloat32Array) -> void:
	var high := column.size() * (CARD.y + GAP.y) - GAP.y
	for i in column.size():
		y[column[i]] = i * (CARD.y + GAP.y) - high / 2.0


func _to_screen(p: Vector2) -> Vector2:
	return p * _zoom + _shift


## Some of the drawing always stays in view.
func _hold() -> void:
	var from := _to_screen(_all.position)
	var to := _to_screen(_all.end)
	_shift.x += maxf(0.0, 90.0 - to.x) - maxf(0.0, from.x - (size.x - 90.0))
	_shift.y += maxf(0.0, 60.0 - to.y) - maxf(0.0, from.y - (size.y - 60.0))


func _card_at(p: Vector2) -> int:
	for n in cards.size():
		if Rect2(_to_screen(_at[n]), CARD * _zoom).has_point(p):
			return n
	return -1


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var b: InputEventMouseButton = event
		if b.button_index == MOUSE_BUTTON_LEFT:
			if b.pressed:
				_held = true
				_moved = 0.0
			else:
				_held = false
				if _moved < 5.0:
					chosen = _card_at(b.position)
					picked.emit(chosen)
			queue_redraw()
		elif b.pressed and b.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
			_zoom_by(1.12 if b.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.12, b.position)
		accept_event()
	elif event is InputEventMagnifyGesture:
		_zoom_by((event as InputEventMagnifyGesture).factor, (event as InputEventMagnifyGesture).position)
	elif event is InputEventPanGesture:
		_shift -= (event as InputEventPanGesture).delta * 12.0
		_hold()
		queue_redraw()
	elif event is InputEventMouseMotion:
		var m: InputEventMouseMotion = event
		if _held:
			_moved += m.relative.length()
			_shift += m.relative
			_hold()
			queue_redraw()
		else:
			var over := _card_at(m.position)
			if over != _over:
				_over = over
				queue_redraw()


func _zoom_by(times: float, at: Vector2) -> void:
	var zoom := clampf(_zoom * times, FARTHEST, CLOSEST)
	_shift = at - (at - _shift) * zoom / _zoom
	_zoom = zoom
	_hold()
	queue_redraw()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT and _over >= 0:
		_over = -1
		queue_redraw()
	elif what == NOTIFICATION_RESIZED:
		_start()


## How far a step is drawn. Steps start one after the other, from the raw side to the product.
func _inked(rank: float) -> float:
	var turns := _last + 1.0
	var begin := (_last - rank) / turns * 0.7
	return clampf((_pen - begin) / 0.3, 0.0, 1.0)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(Look.CREAM, 0.45))
	_pencil()
	var focus := _over if _over >= 0 else chosen
	for lit: bool in [false, true]:
		for f: Dictionary in flows:
			for b: Dictionary in f["to"]:
				var maker := _main_maker(f)
				for a: Dictionary in f["from"]:
					var on := focus >= 0 and (int(a["step"]) == focus or int(b["step"]) == focus)
					if on == lit:
						_link(int(a["step"]), int(b["step"]), f, on, focus >= 0 and not on, a == maker)
	for n in cards.size():
		_step(n)
	draw_style_box(InkBox.make(Color.TRANSPARENT, Look.INK_SOFT, 1.0, 0, 4.0), Rect2(Vector2.ZERO, size).grow(-2))


func _main_maker(f: Dictionary) -> Dictionary:
	var best: Dictionary = {}
	for a: Dictionary in f["from"]:
		if best.is_empty() or float(a["per_min"]) > float(best["per_min"]):
			best = a
	return best


## The lines a builder rules first: the axes of the columns and the ground under each step.
func _pencil() -> void:
	var lead := Color(Look.SLATE, 0.13 * minf(_pen * 4.0, 1.0))
	for rank in _last + 1:
		for side: float in [0.0, HOUSE]:
			var x := _to_screen(Vector2(rank * (CARD.x + GAP.x) + side, 0)).x
			draw_line(Vector2(x, 0), Vector2(x, size.y), lead, 1.0, true)
	for n in cards.size():
		var y := _to_screen(_at[n] + Vector2(0, HOUSE)).y
		var from := _to_screen(_at[n] - Vector2(22, 0)).x
		draw_line(Vector2(from, y), Vector2(from + (CARD.x + 44) * _zoom * _inked(cards[n]["rank"]), y), lead, 1.0, true)


func _link(from: int, to: int, f: Dictionary, on: bool, dim: bool, named: bool) -> void:
	var a := _to_screen(_at[from] + Vector2(CARD.x - 2.0, HOUSE * 0.62))
	var b := _to_screen(_at[to] + Vector2(-2.0, HOUSE * 0.62))
	var solid := Words.is_solid(f["item"])
	var colour := Look.INK_SOFT if solid else Look.SLATE
	if dim:
		colour.a = 0.22
	elif not on:
		colour.a = 0.85
	var bend := maxf(absf(b.x - a.x) * 0.45, 34.0 * _zoom)
	var line := Curve2D.new()
	if b.x > a.x:
		line.add_point(a, Vector2.ZERO, Vector2(bend, 0))
		line.add_point(b, Vector2(-bend, 0), Vector2.ZERO)
	else:
		# Back to an earlier step: under the cards and round.
		var low := maxf(a.y, b.y) + CARD.y * 0.8 * _zoom
		var out := 22.0 * _zoom
		line.add_point(a, Vector2.ZERO, Vector2(out, 0))
		line.add_point(Vector2(a.x, low), Vector2(out, 0), Vector2(-out, 0))
		line.add_point(Vector2(b.x, low), Vector2(out, 0), Vector2(-out, 0))
		line.add_point(b, Vector2(-out, 0), Vector2.ZERO)
	var lanes := float(f["lanes"])
	var drawn := clampf(_inked(cards[from]["rank"]) * 1.6 - 0.6, 0.0, 1.0)
	if drawn <= 0.0:
		return
	var points := line.tessellate(4, 3.0)
	if drawn < 1.0:
		points = points.slice(0, maxi(2, ceili(points.size() * drawn)))
	# A belt is two ruled lines with rollers between; water and other liquids run in a filled pipe.
	var wide := (clampf(4.0 + lanes, 5.0, 9.0) + (1.5 if on else 0.0)) * _zoom
	draw_polyline(points, colour, wide, true)
	if solid:
		draw_polyline(points, Color(Look.GILT if on else Look.CREAM, 0.95 if not dim else 0.5), wide - 2.4 * maxf(_zoom, 0.8), true)
		if not dim:
			var along := 12.0 * _zoom
			var far := line.get_baked_length() * drawn
			while along < far - 12.0 * _zoom:
				var spot := line.sample_baked_with_rotation(along)
				draw_line(spot.origin - spot.y * wide * 0.4, spot.origin + spot.y * wide * 0.4, Color(colour, colour.a * 0.7), 1.0, true)
				along += 9.0 * _zoom
	if drawn < 1.0:
		return
	draw_colored_polygon([b + Vector2(2, 0), b + Vector2(-11, -7) * _zoom, b + Vector2(-8, 0) * _zoom, b + Vector2(-11, 7) * _zoom], colour)
	if on or (named and lanes > 1.0 and not dim):
		var words := Words.per_min(f["item"], _share(f, to))
		if lanes > 1.0:
			words = Words.say("planner.belts", {"n": Words.number(lanes), "belt": Words.name_of("transport", f["carrier"])})
		_tag(line.sample_baked(line.get_baked_length() * 0.5), words)


func _share(f: Dictionary, to: int) -> float:
	for b: Dictionary in f["to"]:
		if int(b["step"]) == to:
			return b["per_min"]
	return 0.0


func _tag(middle: Vector2, words: String) -> void:
	var font := Look.font("bold")
	var high := roundi(maxf(Look.SMALL * _zoom, 13.0))
	var wide := font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, high).x
	var box := Rect2(middle - Vector2(wide / 2.0 + 5, high * 0.7), Vector2(wide + 10, high * 1.4))
	draw_style_box(InkBox.make(Look.CREAM, Look.INK_SOFT, 1.0, 0), box)
	draw_string(font, Vector2(box.position.x + 5, middle.y + high * 0.33), words, HORIZONTAL_ALIGNMENT_LEFT, -1, high, Look.INK)


func _step(n: int) -> void:
	var c := cards[n]
	var inked := _inked(c["rank"])
	var box := Rect2(_to_screen(_at[n]), CARD * _zoom)
	if inked <= 0.0 or not box.grow(24).intersects(Rect2(Vector2.ZERO, size)):
		return
	var bad: bool = c["bad"]
	var house := Rect2(box.position, Vector2(HOUSE, HOUSE) * _zoom)
	var words := Rect2(house.end.x, box.position.y + 3 * _zoom, box.end.x - house.end.x, box.size.y - 6 * _zoom)
	# Light paper behind the words, so that no line runs through them.
	draw_rect(Rect2(words.position, words.size * Vector2(inked, 1)), Color(Look.GILT if n == _over or n == chosen else Look.CREAM, 0.94))
	if n == chosen:
		_compass(house.get_center(), HOUSE * 0.66 * _zoom)
	elif bad:
		draw_arc(house.get_center(), HOUSE * 0.62 * _zoom, 0, TAU, 40, Color(Look.WAX, 0.8), 2.0, true)
	# The building appears from the ground up.
	var picture := Icon.ink_for(c["machine"])
	var high := HOUSE * inked
	draw_texture_rect_region(picture, Rect2(house.position.x, house.end.y - high * _zoom, house.size.x, high * _zoom),
			Rect2(0, picture.get_height() * (1.0 - inked), picture.get_width(), picture.get_height() * inked))
	draw_line(Vector2(house.position.x - 6 * _zoom, house.end.y), Vector2(house.position.x + (HOUSE + 4) * inked * _zoom, house.end.y), Look.INK, 1.4 * _zoom, true)
	if inked < 0.7:
		return
	# What it makes lies in front of the building.
	if c["icon"] != "machine." + str(c["machine"]):
		var small := 30.0 * _zoom
		draw_texture_rect(Icon.texture_for(c["icon"]), Rect2(house.end - Vector2(small * 0.8, small * 0.78), Vector2(small, small)), false)
	var x := words.position.x + 9.0 * _zoom
	var wide := box.end.x - x - 4.0 * _zoom
	_words(c["title"], x, words.position.y + 18.0 * _zoom, wide, Look.BODY, "bold", Look.INK)
	_words(c["line"], x, words.position.y + 38.0 * _zoom, wide, Look.SMALL, "medium", Look.WAX if bad else Look.INK)
	_words(c["foot"], x, words.position.y + 56.0 * _zoom, wide, Look.SMALL, "regular", Look.INK_SOFT)
	var bar := Rect2(x, words.end.y - 6.0 * _zoom, wide, 4.0 * _zoom)
	draw_rect(bar, Color(Look.INK, 0.15))
	bar.size.x *= clampf(c["load"], 0.0, 1.0)
	draw_rect(bar, Look.WAX if bad else Look.LEAF)
	if c["tag"]:
		_seal(box.position + Vector2(6.0, 8.0) * _zoom, c["tag"])


## The chosen step: arcs of a pair of compasses, with their marks.
func _compass(middle: Vector2, far: float) -> void:
	draw_circle(middle, far, Color(Look.GOLD, 0.3), true, -1.0, true)
	draw_arc(middle, far, 0, TAU, 48, Look.GOLD.darkened(0.25), 2.0, true)
	draw_arc(middle, far + 5.0 * _zoom, 0.3, 1.4, 16, Look.INK_SOFT, 1.0, true)
	draw_arc(middle, far + 5.0 * _zoom, 3.4, 4.6, 16, Look.INK_SOFT, 1.0, true)
	for n in 12:
		var out := Vector2.from_angle(n * TAU / 12.0)
		draw_line(middle + out * (far - 3.0 * _zoom), middle + out * (far + 2.0 * _zoom), Look.INK_SOFT, 1.0, true)


func _words(words: String, x: float, y: float, wide: float, high: int, weight: String, colour: Color) -> void:
	var line := TextLine.new()
	line.add_string(words, Look.font(weight), roundi(high * _zoom))
	line.width = wide
	line.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	line.draw(get_canvas_item(), Vector2(x, y - line.get_line_ascent()), colour)


## A wax seal with a number: machines to add.
func _seal(middle: Vector2, words: String) -> void:
	var font := Look.font("bold")
	var high := roundi(Look.BODY * _zoom)
	var wide := font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, high).x
	var far := maxf(19.0 * _zoom, wide * 0.85)
	draw_texture_rect(preload("res://ui/art/seal.png"), Rect2(middle - Vector2(far, far), Vector2(far, far) * 2.0), false)
	var foot := middle + Vector2(-wide / 2.0, high * 0.33)
	draw_string_outline(font, foot, words, HORIZONTAL_ALIGNMENT_LEFT, -1, high, 4, Look.WAX.darkened(0.55))
	draw_string(font, foot, words, HORIZONTAL_ALIGNMENT_LEFT, -1, high, Look.CREAM)
