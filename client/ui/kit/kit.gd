class_name Kit
## Small building blocks that every screen uses.


static func label(text: String, size: int = Look.BODY, colour: Color = Look.INK, weight: String = "regular") -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	if weight != "regular":
		l.add_theme_font_override("font", Look.font(weight))
	l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return l


## A label over several lines that takes the width it gets.
static func text(words: String, size: int = Look.BODY, colour: Color = Look.INK) -> Label:
	var l := label(words, size, colour)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return l


## The heading of a group in red, with a pen flourish under it.
static func heading(words: String) -> Control:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	box.add_child(label(words, Look.BIG, Look.RUBRIC, "bold"))
	var line := TextureRect.new()
	line.texture = load("res://ui/art/flourish.png")
	line.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	line.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
	line.custom_minimum_size = Vector2(0, 12)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(line)
	return box


static func row(children: Array, gap: int = Look.GAP) -> HBoxContainer:
	var b := HBoxContainer.new()
	b.add_theme_constant_override("separation", gap)
	for c: Control in children:
		b.add_child(c)
	return b


static func column(children: Array, gap: int = Look.GAP) -> VBoxContainer:
	var b := VBoxContainer.new()
	b.add_theme_constant_override("separation", gap)
	for c: Control in children:
		b.add_child(c)
	return b


## Pushes what follows to the far side.
static func spring() -> Control:
	var c := Control.new()
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


static func button(words: String, press: Callable, kind: String = "", icon: String = "") -> Button:
	var b := Button.new()
	b.text = words
	b.pressed.connect(press)
	if kind:
		b.theme_type_variation = kind
	if icon:
		b.icon = Icon.texture_for(icon)
		b.expand_icon = true
		b.add_theme_constant_override("icon_max_width", 26)
	b.custom_minimum_size.y = 34
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return b


## A scrolling column. Fill the returned box; its parent goes into the layout.
static func scroll(inside: VBoxContainer) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.size_flags_vertical = Control.SIZE_EXPAND_FILL
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inside.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var room := MarginContainer.new()
	room.add_theme_constant_override("margin_right", 10)
	room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	room.add_child(inside)
	s.add_child(room)
	return s


static func clear(box: Node) -> void:
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()


## Icon, name and a value on the right: one line of a list.
static func item_line(item: String, value: String, colour: Color = Look.INK, size: float = 26.0) -> HBoxContainer:
	var words := label(Words.name_of("item", item))
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var r := row([Icon.make("item." + item, size), words, label(value, Look.BODY, colour, "bold")])
	r.tooltip_text = Words.name_of("item", item)
	return r


## One line of a price: a tick or a cross, and "12 of 30" in red when it is not enough.
static func price_line(item: String, need: float, have: float) -> HBoxContainer:
	var enough := have >= need
	var value := Words.say("kit.have_of_need", {"have": Words.number(have, 0), "need": Words.number(need, 0)})
	var r := item_line(item, value, Look.INK if enough else Look.WAX)
	r.add_child(Icon.make("ui.tick" if enough else "ui.cross", 18))
	return r


static func bar(part: float, colour: Color = Look.LEAF, height: float = 10.0) -> ProgressBar:
	var b := ProgressBar.new()
	b.show_percentage = false
	b.max_value = 1.0
	b.step = 0.0
	b.value = clampf(part, 0.0, 1.0)
	b.custom_minimum_size.y = height
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_theme_stylebox_override("fill", InkBox.make(colour, Color.TRANSPARENT, 0.0, 0, 0.0, 0.18))
	return b
