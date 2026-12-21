extends UiWindow
## The bag with hand crafting beside it, or a chest with the bag beside it.

const SIDE := 62.0
const GAP := 6
## Slots beside each other: in the bag, and in chest and bag together.
const BAG_COLUMNS := 8
const BOTH_COLUMNS := 16
const FEWEST_COLUMNS := 6
const MOST_ROWS := 7
const BAG_ROOM := Vector2(1150, 630)

## The chest that is open, or -1 for the bag alone.
var _entity := -1
var _bag: Dictionary = {}
var _chest: Dictionary = {}

var _carry: VBoxContainer
var _about_item: VBoxContainer
var _crafts: VBoxContainer
var _about_craft: VBoxContainer
var _item := ""
var _recipe := ""
var _craft_rows: Dictionary[String, Button] = {}

var _inside: VBoxContainer
var _bag_columns := BAG_COLUMNS
var _chest_columns := BAG_COLUMNS
var _rows := 0


func show_about(about: Variant) -> void:
	if about == null:
		_open_bag()
	else:
		_entity = about
		_open_chest()


func refresh() -> void:
	_bag = door.ask({"ask": "bag"})
	if _entity < 0:
		_fill_bag()
		_fill_crafts()
	else:
		_chest = door.ask({"ask": "chest", "entity": _entity})
		_fill_chest()


## The key that opens the bag also closes it, even while a slot has the focus: arrows move the
## focus here.
func _input(event: InputEvent) -> void:
	if event.is_action_pressed("bag"):
		get_viewport().set_input_as_handled()
		closed.emit()


# The bag alone

func _open_bag() -> void:
	setup(Words.say("bag.title"), "ui.bag", BAG_ROOM)
	_carry = Kit.column([])
	_about_item = Kit.column([])
	_crafts = Kit.column([], 2)
	_about_craft = Kit.column([])
	_inset(_about_craft, false)
	var left := Kit.column([_carry, _inset(_about_item, true)], 12)
	var right := Kit.column([Kit.heading(Words.say("bag.by_hand")), Kit.scroll(_crafts), _about_craft.get_parent()], 12)
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sheet.add_child(Kit.row([left, right], 20))
	refresh()
	_focus_first(_carry)


func _inset(inside: Control, fills: bool) -> PanelContainer:
	var p := PanelContainer.new()
	p.theme_type_variation = "Inset"
	if fills:
		p.size_flags_vertical = Control.SIZE_EXPAND_FILL
	p.add_child(inside)
	return p


func _fill_bag() -> void:
	var stacks: Array = _bag.get("stacks", [])
	if _total(stacks, _item) == 0.0:
		_item = "" if stacks.is_empty() else str(stacks[0]["item"])
	_show_slots(_carry, Words.say("bag.carry"), _bag, BAG_COLUMNS, 0, func(slot: Slot, stack: Dictionary) -> void:
		var item: String = stack["item"]
		slot.accessibility_name = Words.name_of("item", item)
		slot.tooltip_text = ""
		if item == _item:
			slot.add_theme_stylebox_override("normal", Look.box(Look.CREAM, Look.INK, 2, 3, 0))
		slot.pressed.connect(_choose_item.bind(item))
		slot.mouse_entered.connect(_show_item.bind(item))
		slot.mouse_exited.connect(func() -> void: _show_item(_item)))
	_show_item(_item)


func _choose_item(item: String) -> void:
	_item = item
	_fill_bag()


func _show_item(item: String) -> void:
	Kit.clear(_about_item)
	if item.is_empty():
		_about_item.add_child(Kit.label(Words.say("bag.empty"), Look.BIG, Look.INK, "bold"))
		_about_item.add_child(Kit.text(Words.say("bag.empty_why")))
		return
	var stacks: Array = _bag["stacks"]
	var same := stacks.filter(func(s: Dictionary) -> bool: return s["item"] == item)
	var words := Words.say("bag.have_one" if same.size() == 1 else "bag.have", {
			"amount": Words.amount(item, _total(stacks, item)), "stacks": same.size(), "stack": Words.number(same[0]["stack"])})
	var names := Kit.column([Kit.label(Words.name_of("item", item), Look.BIG, Look.INK, "bold"), Kit.text(words, Look.SMALL, Look.INK_SOFT)], 0)
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_about_item.add_child(Kit.row([Icon.make("item." + item, 60), names], 12))
	var more := Words.text_of("item", item, "description")
	if more:
		_about_item.add_child(Kit.text(more))
	var uses := Kit.row([], 4)
	for r: Dictionary in _bag.get("by_hand", []):
		var inputs: Array = r["inputs"]
		if inputs.any(func(i: Dictionary) -> bool: return i["item"] == item):
			var s := Slot.make(r["outputs"][0]["item"], 0.0, 42)
			s.pressed.connect(_choose_recipe.bind(str(r["recipe"])))
			uses.add_child(s)
	if uses.get_child_count() > 0:
		_about_item.add_child(Kit.spring())
		_about_item.add_child(Kit.row([Kit.label(Words.say("bag.used_for"), Look.BODY, Look.INK_SOFT), uses], 10))


# Hand crafting

func _fill_crafts() -> void:
	var focused := ""
	for id in _craft_rows:
		if _craft_rows[id].has_focus(true):
			focused = id
	Kit.clear(_crafts)
	_craft_rows.clear()
	var all: Array = _bag.get("by_hand", [])
	var ready := all.filter(func(r: Dictionary) -> bool: return r["times"] >= 1.0)
	var short := all.filter(func(r: Dictionary) -> bool: return r["times"] < 1.0)
	if not all.any(func(r: Dictionary) -> bool: return r["recipe"] == _recipe):
		_recipe = "" if all.is_empty() else str((ready + short)[0]["recipe"])
	if all.is_empty():
		_crafts.add_child(Kit.text(Words.say("bag.no_recipes")))
	else:
		_craft_group("bag.ready", ready)
		if ready.is_empty():
			_crafts.add_child(Kit.text(Words.say("bag.none_ready")))
		_craft_group("bag.short", short)
	_choose_recipe(_recipe)
	if _craft_rows.has(focused):
		_craft_rows[focused].grab_focus()


func _craft_group(title: String, recipes: Array) -> void:
	if recipes.is_empty():
		return
	_crafts.add_child(Kit.label(Words.say(title), Look.SMALL, Look.INK_SOFT, "medium"))
	for r: Dictionary in recipes:
		var id: String = r["recipe"]
		var b := _craft_row(r)
		b.pressed.connect(_choose_recipe.bind(id))
		_craft_rows[id] = b
		_crafts.add_child(b)


func _craft_row(r: Dictionary) -> Button:
	var b := Button.new()
	b.theme_type_variation = "Row"
	b.name = str(r["recipe"])
	b.accessibility_name = Words.name_of("recipe", r["recipe"])
	b.custom_minimum_size.y = 36
	var called := Kit.label(Words.name_of("recipe", r["recipe"]), Look.BODY, Look.INK, "medium")
	called.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	called.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var line := Kit.row([Icon.make("item." + str(r["outputs"][0]["item"]), 28), called], 8)
	if r["times"] >= 1.0:
		line.add_child(Kit.label(Words.say("bag.times", {"n": Words.number(r["times"], 0)}), Look.SMALL, Look.INK_SOFT))
	for i: Dictionary in r["inputs"]:
		var enough: bool = i["have"] >= i["need"]
		var chip := Kit.row([Icon.make("item." + str(i["item"]), 24),
				Kit.label(Words.number(i["need"]), Look.SMALL, Look.INK if enough else Look.WAX, "bold"),
				Icon.make("ui.tick" if enough else "ui.cross", 14)], 2)
		chip.custom_minimum_size.x = 62
		line.add_child(chip)
	line.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 4)
	_let_through(line)
	b.add_child(line)
	return b


func _choose_recipe(id: String) -> void:
	_recipe = id
	for other in _craft_rows:
		if other == id:
			_craft_rows[other].add_theme_stylebox_override("normal", Look.box(Look.CREAM, Look.INK, 2, 3, 5))
		else:
			_craft_rows[other].remove_theme_stylebox_override("normal")
	var pressed := -1
	for b: Button in _about_craft.find_children("*", "Button", true, false):
		if b.has_focus(true):
			pressed = b.get_index()
	Kit.clear(_about_craft)
	(_about_craft.get_parent() as Control).visible = not id.is_empty()
	for r: Dictionary in _bag.get("by_hand", []):
		if r["recipe"] == id:
			_show_recipe(r)
	if pressed >= 0:
		_focus_craft_button(pressed)


## After crafting with the keyboard: the same button, or the row when it can't be pressed any more.
func _focus_craft_button(at: int) -> void:
	for b: Button in _about_craft.find_children("*", "Button", true, false):
		if b.get_index() == at and not b.disabled:
			b.grab_focus()
			return
	if _craft_rows.has(_recipe):
		_craft_rows[_recipe].grab_focus()


func _show_recipe(r: Dictionary) -> void:
	var outputs: Array = r["outputs"]
	var gives := PackedStringArray()
	for o: Dictionary in outputs:
		gives.append(Words.say("bag.also" if o.get("by_product", false) else "bag.gives",
				{"n": Words.number(o["amount"]), "name": Words.name_of("item", o["item"])}))
	var names := Kit.column([Kit.label(Words.name_of("recipe", r["recipe"]), Look.BIG, Look.INK, "bold"),
			Kit.text(". ".join(gives), Look.SMALL, Look.INK_SOFT)], 0)
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var seconds := Kit.row([Icon.make("ui.clock", 20), Kit.label(Words.say("bag.seconds", {"n": Words.number(r["seconds"])}), Look.SMALL, Look.INK_SOFT)], 4)
	_about_craft.add_child(Kit.row([Icon.make("item." + str(outputs[0]["item"]), 48), names, seconds], 12))
	for i: Dictionary in r["inputs"]:
		_about_craft.add_child(Kit.price_line(i["item"], i["need"], i["have"]))
	var times: float = r["times"]
	var buttons := Kit.row([
			_craft_button(Words.say("bag.make_one"), r["recipe"], 1, times),
			_craft_button(Words.say("bag.make_five"), r["recipe"], 5, times),
			_craft_button(Words.say("bag.make_all", {"n": Words.number(times, 0)}) if times >= 1.0 else Words.say("bag.make_all_none"), r["recipe"], maxi(int(times), 1), times)])
	_about_craft.add_child(buttons)


func _craft_button(words: String, recipe: String, times: int, most: float) -> Button:
	var can := most >= times
	var b := Kit.button(words, wish.bind({"do": "craft_by_hand", "recipe": recipe, "times": times}), "Main" if can else "")
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.disabled = not can
	return b


# A chest and the bag

func _open_chest() -> void:
	_bag = door.ask({"ask": "bag"})
	_chest = door.ask({"ask": "chest", "entity": _entity})
	if not _chest.has("machine"):
		setup(Words.say("bag.inside"), "ui.chest", Vector2(520, 160))
		sheet.add_child(Kit.text(Words.say("bag.gone")))
		return
	var machine: String = _chest["machine"]
	var tank := _number(_chest, "slots") == 0.0
	_share_columns()
	var wide := BOTH_COLUMNS * (SIDE + GAP) + 74.0
	var high := _rows * (SIDE + GAP) + 188.0
	setup(Words.name_of("machine", machine), "machine." + machine, Vector2(560, 230) if tank else Vector2(wide, high))
	_inside = Kit.column([])
	if tank:
		sheet.add_child(_inside)
	else:
		_carry = Kit.column([])
		var line := ColorRect.new()
		line.color = Color(Look.INK_SOFT, 0.4)
		line.custom_minimum_size.x = 1
		var hint := Kit.label(Words.say("bag.hint"), Look.SMALL, Look.INK_SOFT)
		hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var sides := Kit.row([_inside, Kit.spring(), line, Kit.spring(), _carry], 0)
		sides.size_flags_vertical = Control.SIZE_EXPAND_FILL
		sheet.add_child(Kit.column([sides, hint]))
	_fill_chest()
	if not tank:
		_focus_first(_inside)


## Gives the fuller side more columns, so that both end up about as high.
func _share_columns() -> void:
	var best := INF
	for c in range(FEWEST_COLUMNS, BOTH_COLUMNS - FEWEST_COLUMNS + 1):
		var chest_rows := ceilf(_number(_chest, "slots") / c)
		var bag_rows := ceilf(_number(_bag, "slots") / (BOTH_COLUMNS - c))
		if maxf(chest_rows, bag_rows) < best:
			best = maxf(chest_rows, bag_rows)
			_chest_columns = c
	_bag_columns = BOTH_COLUMNS - _chest_columns
	_rows = clampi(int(best), 3, MOST_ROWS)


func _fill_chest() -> void:
	if _inside == null:
		return
	if not _chest.has("machine"):
		notice(Words.say("bag.gone"))
		_chest = {}
	if _number(_chest, "slots") == 0.0:
		_fill_tank()
		return
	_show_slots(_inside, Words.say("bag.inside"), _chest, _chest_columns, _rows, _moves.bind("take"))
	_show_slots(_carry, Words.say("bag.bag"), _bag, _bag_columns, _rows, _moves.bind("put"))
	var inside: Array = _chest["stacks"]
	var all := Kit.button(Words.say("bag.take_all"), _take_all)
	all.disabled = inside.is_empty()
	_inside.add_child(all)
	var same := Kit.button(Words.say("bag.store_same"), _store_same)
	same.disabled = _shared().is_empty()
	if same.disabled:
		same.tooltip_text = Words.say("bag.store_same_none")
	_carry.add_child(same)


func _fill_tank() -> void:
	Kit.clear(_inside)
	var stacks: Array = _chest.get("stacks", [])
	var most := _number(_chest, "tank_l")
	if stacks.is_empty():
		_inside.add_child(Kit.text(Words.say("bag.tank_empty"), Look.BIG))
	for s: Dictionary in stacks:
		var item: String = s["item"]
		var words := Words.say("bag.tank_of", {"amount": Words.amount(item, s["amount"]), "most": Words.amount(item, most)})
		var name_and_bar := Kit.column([Kit.row([Kit.label(Words.name_of("item", item), Look.BIG, Look.INK, "bold"), Kit.spring(), Kit.label(words, Look.BODY, Look.INK, "bold")]),
				Kit.bar(_number(s, "amount") / maxf(most, 1.0), Look.SLATE, 22)])
		name_and_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_inside.add_child(Kit.row([Icon.make("item." + item, 72), name_and_bar], 14))
	_inside.add_child(Kit.spring())
	_inside.add_child(Kit.text(Words.say("bag.tank_hint"), Look.BODY, Look.INK_SOFT))


## A click moves the stack to the other side; with shift or the right button, half of it.
func _moves(slot: Slot, stack: Dictionary, way: String) -> void:
	var amount: int = stack["amount"]
	var move := func(n: int) -> void: wish({"do": way, "entity": _entity, "item": stack["item"], "amount": n})
	slot.pressed.connect(func() -> void: move.call(ceili(amount / 2.0) if Input.is_key_pressed(KEY_SHIFT) else amount))
	slot.gui_input.connect(func(event: InputEvent) -> void:
		var click := event as InputEventMouseButton
		if click and click.pressed and click.button_index == MOUSE_BUTTON_RIGHT:
			slot.accept_event()
			move.call(ceili(amount / 2.0)))


func _take_all() -> void:
	_send_each("take", _items(_chest["stacks"]), _chest["stacks"])
	if not (_chest.get("stacks", []) as Array).is_empty():
		notice(Words.say("bag.some_stayed"))


func _store_same() -> void:
	_send_each("put", _shared(), _bag["stacks"])
	if not _shared().is_empty():
		notice(Words.say("bag.some_kept"))


func _send_each(way: String, items: Array[String], from: Array) -> void:
	for item in items:
		door.send({"do": way, "entity": _entity, "item": item, "amount": int(_total(from, item))})
	refresh()


# Slots

## Heading, slots used, and the grid: first what is there, then the empty places. `prepare` gets
## every filled slot with its stack. `rows` is how many are in sight; 0 shows all.
func _show_slots(into: VBoxContainer, title: String, answer: Dictionary, columns: int, rows: int, prepare: Callable) -> void:
	var stacks: Array = answer.get("stacks", [])
	var slots := maxi(int(_number(answer, "slots")), stacks.size())
	var focused := _focused_slot(into)
	var by_mouse := false
	if focused >= 0:
		by_mouse = not ((into.get_meta("grid") as GridContainer).get_child(focused) as Slot).has_focus(true)
	var scrolled := _scrolled(into)
	Kit.clear(into)
	var used := Kit.label(Words.say("bag.used", {"n": stacks.size(), "slots": slots}), Look.BODY, Look.INK_SOFT, "medium")
	var top := Kit.heading(title)
	used.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	used.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	used.offset_top = 3
	var over := Control.new()
	over.custom_minimum_size.y = top.get_combined_minimum_size().y
	top.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	over.add_child(top)
	over.add_child(used)
	into.add_child(over)
	var grid := GridContainer.new()
	grid.name = "Grid"
	grid.columns = columns
	grid.add_theme_constant_override("h_separation", GAP)
	grid.add_theme_constant_override("v_separation", GAP)
	for i in slots:
		var slot: Slot
		if i < stacks.size():
			slot = Slot.make(stacks[i]["item"], stacks[i]["amount"], SIDE)
			prepare.call(slot, stacks[i])
		else:
			slot = Slot.make("", 0.0, SIDE)
			slot.focus_mode = Control.FOCUS_NONE
		grid.add_child(slot)
	if rows == 0:
		into.add_child(grid)
	else:
		var room := ScrollContainer.new()
		room.name = "Room"
		room.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		room.size_flags_vertical = Control.SIZE_EXPAND_FILL
		room.add_child(grid)
		into.add_child(room)
		room.set_deferred("scroll_vertical", scrolled)
	into.set_meta("grid", grid)
	if focused >= 0 and not stacks.is_empty():
		(grid.get_child(mini(focused, stacks.size() - 1)) as Slot).grab_focus(by_mouse)


## Which slot has the focus, or -1.
func _focused_slot(into: VBoxContainer) -> int:
	if into.has_meta("grid"):
		var grid: GridContainer = into.get_meta("grid")
		for i in grid.get_child_count():
			if (grid.get_child(i) as Slot).has_focus():
				return i
	return -1


func _scrolled(into: VBoxContainer) -> int:
	var room := into.get_node_or_null("Room") as ScrollContainer
	return room.scroll_vertical if room else 0


func _focus_first(into: VBoxContainer) -> void:
	var grid: GridContainer = into.get_meta("grid")
	if grid.get_child_count() > 0 and not (grid.get_child(0) as Slot).item.is_empty():
		(grid.get_child(0) as Slot).grab_focus(true)


# Sums over what an answer holds

func _number(of: Dictionary, what: String) -> float:
	return of.get(what, 0.0)


func _total(stacks: Array, item: String) -> float:
	var sum := 0.0
	for s: Dictionary in stacks:
		if s["item"] == item:
			sum += s["amount"]
	return sum


func _items(stacks: Array) -> Array[String]:
	var found: Array[String] = []
	for s: Dictionary in stacks:
		if s["item"] not in found:
			found.append(s["item"])
	return found


## What is in the bag and in the chest.
func _shared() -> Array[String]:
	var inside := _items(_chest.get("stacks", []))
	var both: Array[String] = []
	for item in _items(_bag.get("stacks", [])):
		if item in inside:
			both.append(item)
	return both


## The pointer reaches the button through everything that lies on it.
func _let_through(on: Control) -> void:
	on.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for c in on.get_children():
		if c is Control:
			_let_through(c as Control)
