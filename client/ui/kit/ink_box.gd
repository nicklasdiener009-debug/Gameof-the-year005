class_name InkBox
extends StyleBox
## A frame drawn with a pen: lines run a little past their corners, and a second, thinner
## line stands inside. Filled with a plain colour or a picture such as gold.

var fill := Color.TRANSPARENT
var line := Color.TRANSPARENT
var width := 1.0
## Distance of the inner line; 0 leaves it out.
var inner := 0.0
## A lighter upper half, for gold and leather.
var shine := 0.0


static func make(fill_colour: Color, line_colour: Color, line_width: float = 1.0, pad: int = 6, inner_line: float = 0.0, shine_part: float = 0.0) -> InkBox:
	var b := InkBox.new()
	b.fill = fill_colour
	b.line = line_colour
	b.width = line_width
	b.inner = inner_line
	b.shine = shine_part
	b.set_content_margin_all(pad)
	return b


func _draw(item: RID, rect: Rect2) -> void:
	if fill.a > 0.0:
		RenderingServer.canvas_item_add_rect(item, rect, fill)
	if shine > 0.0:
		var half := Rect2(rect.position, Vector2(rect.size.x, rect.size.y * 0.46))
		RenderingServer.canvas_item_add_rect(item, half, Color(1, 1, 1, shine))
	if line.a <= 0.0 or width <= 0.0:
		return
	_frame(item, rect, line, width, 2.0)
	if inner > 0.0 and minf(rect.size.x, rect.size.y) > inner * 4.0:
		_frame(item, rect.grow(-inner), Color(line, line.a * 0.6), maxf(width * 0.6, 0.7), 0.0)


func _frame(item: RID, r: Rect2, colour: Color, wide: float, past: float) -> void:
	# The size decides how far each line runs on, so that frames differ but never flicker.
	var odd := fposmod(r.size.x * 0.37 + r.size.y * 0.61, 1.0) * past
	var a := r.position
	var b := r.end
	for l: Array in [[Vector2(a.x - past, a.y), Vector2(b.x + odd, a.y)], [Vector2(b.x, a.y - odd), Vector2(b.x, b.y + past)],
			[Vector2(b.x + past, b.y), Vector2(a.x - odd, b.y)], [Vector2(a.x, b.y + odd), Vector2(a.x, a.y - past)]]:
		RenderingServer.canvas_item_add_line(item, l[0], l[1], colour, wide, true)
