class_name UiWindow
extends Control
## An open book: a leather cover with brass corners, a painted first letter and a page of vellum
## with a vine down its margin.
## Screens extend this, call `setup` once, and put their parts into `sheet`.

signal closed

const FRAME := 12.0
const HEAD := 50.0
## The painted margin on the left of the page.
const MARGIN := 40.0
const LETTER := 58.0
const COVER := preload("res://ui/art/leather.png")
const PAGE := preload("res://ui/art/vellum.png")
const VINE := preload("res://ui/art/vine.png")
const CORNER := preload("res://ui/art/corner.png")
const FIELD := preload("res://ui/art/initial.png")
const SEAL := preload("res://ui/art/seal.png")

var door: UiDoor
## The page. Add one child that fills it.
var sheet: MarginContainer
## The place right of the title, for tabs and buttons on the cover.
var head: HBoxContainer

var _title: Label
var _words := ""
var _notice: Control


## `room` is the most it takes; smaller screens make it smaller. Zero fills the screen.
func setup(title: String, _icon: String, room: Vector2 = Vector2.ZERO) -> void:
	theme = Look.theme()
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	mouse_filter = Control.MOUSE_FILTER_STOP
	if room == Vector2.ZERO:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 14)
	else:
		room += Vector2(MARGIN, 8)
		set_anchors_preset(Control.PRESET_CENTER)
		offset_left = -room.x / 2.0
		offset_right = room.x / 2.0
		offset_top = -room.y / 2.0
		offset_bottom = room.y / 2.0
	_title = Kit.label("", Look.TITLE, Look.GILT, "title")
	_title.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	set_title(title)
	head = HBoxContainer.new()
	head.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_theme_constant_override("separation", 6)
	var close := Kit.button(Words.say("kit.close"), func() -> void: closed.emit(), "OnOak")
	var top := Kit.row([_title, Kit.label(" "), head, close], 10)
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.offset_left = FRAME + LETTER + 8
	top.offset_right = -FRAME - 8
	top.offset_top = 8
	top.offset_bottom = HEAD - 2
	add_child(top)
	head.child_entered_tree.connect(func(c: Node) -> void: (c as Control).size_flags_vertical = Control.SIZE_SHRINK_CENTER)
	close.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	sheet = MarginContainer.new()
	sheet.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	sheet.offset_left = FRAME + MARGIN
	sheet.offset_right = -FRAME
	sheet.offset_top = HEAD
	sheet.offset_bottom = -FRAME
	for side: String in ["left", "right", "top", "bottom"]:
		sheet.add_theme_constant_override("margin_" + side, 12)
	add_child(sheet)


func set_title(words: String) -> void:
	_words = words
	# The first letter is painted, see _draw.
	_title.text = words.substr(1)
	queue_redraw()


## Called when the world may have changed. Screens ask again and show the answer.
func refresh() -> void:
	pass


## Sends a wish. Says why when it is refused, and refreshes.
func wish(what: Dictionary) -> void:
	var answer := door.send(what)
	if answer.has("refused"):
		var key := "refused." + str(answer["refused"])
		notice(Words.say(key if Words.knows(key) else "refused.other"))
	refresh()


## A short line on a ribbon that fades by itself. A new one takes the place of the old.
func notice(words: String) -> void:
	if is_instance_valid(_notice):
		_notice.queue_free()
	var p := PanelContainer.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_theme_stylebox_override("panel", InkBox.make(Look.WAX, Look.INK, 1.5, 12, 3))
	var l := Kit.label(words, Look.BODY, Look.CREAM, "bold")
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(l)
	add_child(p)
	_notice = p
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 64)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	var fade := p.create_tween()
	fade.tween_interval(3.0)
	fade.tween_property(p, "modulate:a", 0.0, 0.5)
	fade.tween_callback(p.queue_free)


func _draw() -> void:
	var all := Rect2(Vector2.ZERO, size)
	for i in 4:
		draw_rect(all.grow(2.0 + i * 3.0), Color(0, 0, 0, 0.13))
	_tiled(COVER, all, 192.0)
	draw_rect(all, Color(0, 0, 0, 0.75), false, 2.0)
	# Two lines pressed into the leather and filled with gold.
	draw_rect(all.grow(-4), Color(Look.GOLD, 0.75), false, 1.0)
	draw_rect(all.grow(-7), Color(Look.GOLD, 0.35), false, 1.0)
	var paper := Rect2(FRAME, HEAD, size.x - 2 * FRAME, size.y - HEAD - FRAME)
	# The pages below stick out a little.
	for i in 3:
		draw_rect(paper.grow_individual(0, 0, 3.0 - i, 3.0 - i), Look.PARCHMENT_EDGE.darkened(0.25 * (i % 2)))
	_tiled(PAGE, paper, 512.0)
	for i in 6:
		draw_rect(paper.grow(-i * 2.0 - 1.0), Color(Look.INK_SOFT, 0.2 - i * 0.033), false, 2.0)
	draw_rect(paper, Look.INK, false, 1.0)
	var vine := Rect2(paper.position + Vector2(5, 24), Vector2(MARGIN - 6, paper.size.y - 30))
	var tall := vine.size.x * VINE.get_height() / VINE.get_width()
	draw_texture_rect_region(VINE, vine, Rect2(0, 0, VINE.get_width(), VINE.get_height() * vine.size.y / tall))
	for n in 4:
		draw_set_transform([Vector2.ZERO, Vector2(size.x, 0), size, Vector2(0, size.y)][n], n * PI / 2.0)
		draw_texture_rect(CORNER, Rect2(-3, -3, 40, 40), false)
	draw_set_transform(Vector2.ZERO)
	# The painted first letter, over the edge of cover and page.
	var field := Rect2(FRAME + 3, 4, LETTER, LETTER)
	draw_rect(field.grow(1), Color(0, 0, 0, 0.4))
	draw_texture_rect(FIELD, field, false)
	var font := Look.font("title")
	var letter := _words.left(1)
	var wide := font.get_string_size(letter, HORIZONTAL_ALIGNMENT_LEFT, -1, 52).x
	var foot := Vector2(field.get_center().x - wide / 2.0, field.get_center().y + 17)
	draw_string_outline(font, foot, letter, HORIZONTAL_ALIGNMENT_LEFT, -1, 52, 6, Look.INK)
	draw_string(font, foot, letter, HORIZONTAL_ALIGNMENT_LEFT, -1, 52, Look.GILT)


func _tiled(picture: Texture2D, on: Rect2, tile: float) -> void:
	draw_texture_rect_region(picture, on, Rect2(Vector2.ZERO, on.size / tile * picture.get_size()))


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		queue_redraw()
