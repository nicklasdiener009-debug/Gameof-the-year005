class_name LessonLeaf
extends PanelContainer
## A leaf from the notebook in the corner: the lesson of now and its tasks, which tick
## themselves off. After a while only the tasks stay.

const WIDTH := 304.0
## Seconds the lesson itself stays; it can be read again in the notebook.
const READING := 45.0

var _now: Dictionary = {}
var _reading := true
var _clock := Timer.new()
var _inside := VBoxContainer.new()


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	custom_minimum_size.x = WIDTH
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	var pad := StyleBoxEmpty.new()
	pad.content_margin_left = 16
	pad.content_margin_right = 14
	pad.content_margin_top = 8
	pad.content_margin_bottom = 10
	add_theme_stylebox_override("panel", pad)
	_inside.add_theme_constant_override("separation", 5)
	_inside.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_inside)
	# Wrapped lines know their height only after the layout.
	_inside.minimum_size_changed.connect(reset_size, CONNECT_DEFERRED)
	_clock.one_shot = true
	_clock.timeout.connect(func() -> void:
		_reading = false
		_write({}))
	add_child(_clock)
	hide()


func show_lesson(lesson: Dictionary) -> void:
	if lesson == _now:
		return
	var before := _now
	_now = lesson
	visible = str(lesson.get("unlock", "")) != ""
	if not visible:
		return
	if before.get("unlock", "") != lesson["unlock"]:
		_reading = true
		_clock.start(READING)
		before = {}
		modulate.a = 0.0
		create_tween().tween_property(self, "modulate:a", 1.0, 0.6)
	_write(before)


func _write(before: Dictionary) -> void:
	Kit.clear(_inside)
	var unlock := str(_now["unlock"])
	var title := Kit.label(Words.name_of("unlock", unlock), 27, Look.RUBRIC, "title")
	title.size_flags_horizontal = SIZE_EXPAND_FILL
	title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var place := Words.say("hud.lesson", {"n": Words.number(_now["order"]), "of": Words.number(_now["of"])})
	_inside.add_child(Kit.row([title, Kit.label(place, Look.SMALL, Look.INK_SOFT)]))
	if _reading and not _now["done"]:
		_inside.add_child(Kit.text(Words.text_of("unlock", unlock, "lesson"), Look.SMALL))
	for n: int in _now["tasks"].size():
		var task: Dictionary = _now["tasks"][n]
		var was: bool = before.is_empty() or before["tasks"][n]["done"]
		_inside.add_child(_task(unlock, n, task, task["done"] and not was))
	if _now["done"] and _now["next"] != null:
		_inside.add_child(_next(_now["next"]))
	_inside.add_child(Kit.label(Words.say("hud.notebook", {"key": Hud.key_of("help")}), Look.SMALL, Look.INK_SOFT))
	_quiet(_inside)


func _task(unlock: String, n: int, task: Dictionary, fresh: bool) -> Control:
	var done: bool = task["done"]
	var tick := Tick.new()
	tick.done = 1.0 if done else 0.0
	if fresh:
		tick.done = 0.0
		tick.create_tween().tween_property(tick, "done", 1.0, 0.5)
	var words := Kit.text(Words.text_of("unlock", unlock, "task_%d" % (n + 1)), Look.BODY, Look.INK_SOFT if done else Look.INK)
	var column := Kit.column([words], 2)
	column.size_flags_horizontal = SIZE_EXPAND_FILL
	if not done:
		var counts := HFlowContainer.new()
		counts.add_theme_constant_override("h_separation", 12)
		for part: Dictionary in task["parts"]:
			var enough: bool = part["have"] >= part["need"]
			if part["need"] <= 1 and enough:
				continue
			var line := Kit.row([Icon.make(part["icon"], 24)], 4)
			if part["need"] > 1:
				var count := Words.say("kit.have_of_need", {"have": Words.number(part["have"], 0), "need": Words.number(part["need"], 0)})
				line.add_child(Kit.label(count, Look.SMALL, Look.LEAF if enough else Look.INK, "bold"))
			counts.add_child(line)
		column.add_child(counts)
	return Kit.row([tick, column], 8)


## All tasks done: what the next step costs, under a wax seal.
func _next(next: Dictionary) -> Control:
	var words := Kit.text(Words.say("hud.next", {"name": Words.name_of("unlock", next["unlock"]), "key": Hud.key_of("stage")}), Look.BODY)
	words.add_theme_font_override("font", Look.font("bold"))
	var costs := HFlowContainer.new()
	costs.add_theme_constant_override("h_separation", 12)
	for c: Dictionary in next["cost"]:
		var enough: bool = c["have"] >= c["need"]
		var count := Words.say("kit.have_of_need", {"have": Words.number(c["have"], 0), "need": Words.number(c["need"], 0)})
		costs.add_child(Kit.row([Icon.make("item." + str(c["item"]), 24), Kit.label(count, Look.SMALL, Look.LEAF if enough else Look.WAX, "bold")], 4))
	var seal := TextureRect.new()
	seal.texture = preload("res://ui/art/seal.png")
	seal.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	seal.custom_minimum_size = Vector2(38, 38)
	seal.size_flags_vertical = SIZE_SHRINK_CENTER
	var column := Kit.column([words, costs], 2)
	column.size_flags_horizontal = SIZE_EXPAND_FILL
	return Kit.row([seal, column], 8)


## The mouse goes through everything here.
func _quiet(under: Node) -> void:
	for c: Control in under.find_children("*", "Control", true, false):
		c.mouse_filter = MOUSE_FILTER_IGNORE


func _draw() -> void:
	var all := Rect2(Vector2.ZERO, size)
	for i in 3:
		draw_rect(all.grow(1.0 + i * 2.0), Color(0, 0, 0, 0.1))
	draw_texture_rect_region(UiWindow.PAGE, all, Rect2(Vector2.ZERO, size))
	draw_rect(all, Look.INK, false, 1.0)
	# The stitching where the leaf came out of the book.
	var y := 9.0
	while y < size.y - 6.0:
		draw_line(Vector2(7, y), Vector2(7, y + 7), Color(Look.WAX, 0.75), 1.5, true)
		y += 14.0


## A box with a tick that a pen draws.
class Tick extends Control:
	var done := 0.0:
		set(to):
			done = to
			queue_redraw()

	func _init() -> void:
		custom_minimum_size = Vector2(20, 24)
		size_flags_vertical = SIZE_SHRINK_BEGIN

	func _draw() -> void:
		draw_style_box(InkBox.make(Look.CREAM, Look.INK, 1.3, 0), Rect2(2, 5, 14, 14))
		var pen := PackedVector2Array([Vector2(3, 11), Vector2(8, 17), Vector2(19, 2)])
		if done <= 0.0:
			return
		var first := clampf(done * 3.0, 0.0, 1.0)
		draw_line(pen[0], pen[0].lerp(pen[1], first), Look.LEAF, 3.0, true)
		if done > 0.33:
			draw_line(pen[1], pen[1].lerp(pen[2], (done - 0.33) / 0.67), Look.LEAF, 3.0, true)
