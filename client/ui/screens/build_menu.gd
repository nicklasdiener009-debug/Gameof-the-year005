extends UiWindow
## Everything the team can build, by group. Picking one hands it to the build tool.

signal build_chosen(kind: String, id: String)

const ROOM := Vector2(1180, 640)
const DETAIL_WIDTH := 356.0
## The cards of a group share this height; few cards are taller and say more.
const LIST_HEIGHT := 550.0
const LOWEST := 103.0
const WITH_WORDS := 160.0
const HIGHEST := 271.0

## The group that was open last, so that the menu opens where the player left it.
static var _group := ""

var _groups: Array = []
var _entries: Array[Dictionary] = []
var _cards: Array[Button] = []
var _chosen := 0

var _tabs: Dictionary[String, Button] = {}
var _search: LineEdit
var _found: Label
var _found_row: Control
var _grid: GridContainer
var _list: ScrollContainer
var _none: Control
var _none_title: Label
var _both: Control
var _detail: VBoxContainer
var _foot: VBoxContainer


func show_about(_about: Variant) -> void:
	setup(Words.say("build.title"), "ui.hammer", ROOM)
	_groups = door.ask({"ask": "build_menu"}).get("groups", [])
	for g: Dictionary in _groups:
		var id: String = g["id"]
		var tab := Kit.button(Words.say("build.group." + id), _open_group.bind(id), "OnOak")
		tab.toggle_mode = true
		var entries: Array = g["entries"]
		if not entries.is_empty():
			tab.icon = Icon.texture_for("%s.%s" % [entries[0]["text"], entries[0]["id"]])
			tab.expand_icon = true
			tab.add_theme_constant_override("icon_max_width", 24)
			tab.custom_minimum_size.x = tab.get_minimum_size().x + 34
		_tabs[id] = tab
		head.add_child(tab)
	head.add_child(Kit.spring())
	_search = LineEdit.new()
	_search.placeholder_text = Words.say("build.search")
	_search.custom_minimum_size = Vector2(226, 34)
	_search.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_search.clear_button_enabled = true
	for state: String in ["clear_button_color", "clear_button_color_pressed"]:
		_search.add_theme_color_override(state, Look.INK)
	_search.text_changed.connect(func(_words: String) -> void: _fill(0))
	_search.text_submitted.connect(func(_words: String) -> void: _focus_card())
	head.add_child(Icon.make("ui.search", 24))
	head.add_child(_search)

	_found = Kit.label("", Look.BODY, Look.INK_SOFT, "medium")
	_found_row = Kit.row([_found])
	_grid = GridContainer.new()
	var inside := Kit.column([_grid])
	_list = Kit.scroll(inside)
	_detail = Kit.column([], 10)
	_foot = Kit.column([], 6)
	var side := PanelContainer.new()
	side.theme_type_variation = "Inset"
	side.custom_minimum_size.x = DETAIL_WIDTH
	side.add_child(Kit.column([Kit.scroll(_detail), _foot]))
	var left := Kit.column([_found_row, _list])
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_both = Kit.row([left, side], 6)
	sheet.add_child(_both)
	_none = _nothing_found()
	sheet.add_child(_none)

	if not _tabs.has(_group) and not _groups.is_empty():
		_group = _groups[0]["id"]
	_fill(0)
	_focus_card()


func refresh() -> void:
	_groups = door.ask({"ask": "build_menu"}).get("groups", [])
	_fill(_chosen)


## The search field would keep this key for itself.
func _input(event: InputEvent) -> void:
	if _search.has_focus() and event.is_action_pressed("menu"):
		get_viewport().set_input_as_handled()
		closed.emit()


func _open_group(id: String) -> void:
	_group = id
	_search.text = ""
	_fill(0)


func _clear_search() -> void:
	_search.text = ""
	_fill(0)
	_focus_card()


func _focus_card() -> void:
	if _chosen < _cards.size():
		_cards[_chosen].grab_focus(true)


## Shows the open group, or everything that fits the search.
func _fill(chosen: int) -> void:
	var words := _search.text.strip_edges()
	_entries = _fitting(words) if words else _of_group()
	for id in _tabs:
		_tabs[id].set_pressed_no_signal(words.is_empty() and id == _group)
	_found_row.visible = not words.is_empty()
	_found.text = Words.say("build.found_one" if _entries.size() == 1 else "build.found", {"n": _entries.size(), "words": words})
	_none.visible = _entries.is_empty()
	_none_title.text = Words.say("build.none", {"words": words})
	_both.visible = not _entries.is_empty()
	Kit.clear(_grid)
	_cards.clear()
	_grid.columns = 2 if _entries.size() <= 4 else 3
	var rows := ceili(_entries.size() / float(_grid.columns))
	var room := LIST_HEIGHT - (_found_row.get_combined_minimum_size().y + Look.GAP if words else 0.0)
	var height := clampf((room - Look.GAP * (rows - 1)) / maxi(rows, 1), LOWEST, HIGHEST)
	for i in _entries.size():
		var card := _card(_entries[i], height, words)
		card.pressed.connect(_choose.bind(i))
		card.focus_entered.connect(_choose.bind(i))
		card.mouse_entered.connect(_show.bind(i))
		card.mouse_exited.connect(_show_chosen)
		card.gui_input.connect(_on_card_input.bind(i))
		_cards.append(card)
		_grid.add_child(card)
	_list.scroll_vertical = 0
	if not _entries.is_empty():
		_choose(mini(chosen, _entries.size() - 1))


func _of_group() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for g: Dictionary in _groups:
		if g["id"] == _group:
			found.assign(g["entries"])
	return found


## Names that fit come first, then what digs, makes or burns something that fits.
func _fitting(words: String) -> Array[Dictionary]:
	var by_name: Array[Dictionary] = []
	var by_product: Array[Dictionary] = []
	for g: Dictionary in _groups:
		for e: Dictionary in g["entries"]:
			if words.to_lower() in _name(e).to_lower():
				by_name.append(e)
			elif _product_that_fits(e, words):
				by_product.append(e)
	by_name.append_array(by_product)
	return by_name


## The line "Makes Forged Nail" for the first product that fits, or nothing.
func _product_that_fits(entry: Dictionary, words: String) -> String:
	var facts: Dictionary = entry["facts"]
	var lines: Dictionary[String, String] = {"makes": "build.short.makes_one", "digs": "build.short.brings", "burns": "build.short.burns"}
	for what in lines:
		for id: String in facts.get(what, []):
			var called := Words.name_of("recipe" if what == "makes" else "item", id)
			if words.to_lower() in called.to_lower():
				return Words.say(lines[what], {"name": called})
	return ""


func _choose(i: int) -> void:
	_chosen = i
	for n in _cards.size():
		_paint(_cards[n], n == i, _entries[n]["locked_by"] != "")
	_show(i)


func _show_chosen() -> void:
	if _chosen < _entries.size():
		_show(_chosen)


func _on_card_input(event: InputEvent, i: int) -> void:
	var click := event as InputEventMouseButton
	var twice := click != null and click.double_click and click.button_index == MOUSE_BUTTON_LEFT
	if twice or (event is InputEventKey and event.is_action_pressed("ui_accept")):
		_cards[i].accept_event()
		_choose(i)
		_build(_entries[i])


func _build(entry: Dictionary) -> void:
	if entry["locked_by"]:
		notice(Words.say("refused.not_unlocked"))
	elif not entry["can_pay"]:
		notice(Words.say("refused.not_enough_items"))
	else:
		build_chosen.emit(entry["kind"], entry["id"])


func _name(entry: Dictionary) -> String:
	return Words.name_of(entry["text"], entry["id"])


func _icon(entry: Dictionary, side: float) -> Icon:
	return Icon.make("%s.%s" % [entry["text"], entry["id"]], side)


# Cards

func _card(entry: Dictionary, height: float, words: String) -> Button:
	var large := height > 200.0
	var locked: bool = entry["locked_by"] != ""
	var b := Button.new()
	b.name = str(entry["id"])
	b.accessibility_name = _name(entry)
	b.custom_minimum_size = Vector2(0, height)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var title := Kit.text(_name(entry), Look.BIG if large else Look.BODY)
	title.add_theme_font_override("font", Look.font("bold"))
	title.max_lines_visible = 2
	title.add_theme_constant_override("line_spacing", -3)
	var why := _product_that_fits(entry, words) if words else ""
	var short := Kit.label(why if why else _short(entry["facts"]), Look.BODY if large else Look.SMALL, Look.INK_SOFT)
	short.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var names := Kit.column([title, short], 0)
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	names.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var picture := _icon(entry, 88 if large else 52)
	if locked:
		picture.modulate = Color(1, 1, 1, 0.5)
	var all := Kit.column([Kit.row([picture, names], 10)], 10 if large else 6)
	if height >= WITH_WORDS:
		var more := Kit.text(Words.text_of(entry["text"], entry["id"], "description"), Look.BODY if large else Look.SMALL)
		more.size_flags_vertical = Control.SIZE_EXPAND_FILL
		more.max_lines_visible = 4
		more.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS
		all.add_child(more)
	else:
		all.add_child(Kit.spring())
	all.add_child(_lock_line(entry) if locked else _price_chips(entry["cost"]))
	all.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 14 if large else 9)
	_let_through(all)
	b.add_child(all)
	return b


func _lock_line(entry: Dictionary) -> Control:
	var words := Kit.label(Words.say("build.locked_card", {"unlock": Words.name_of("unlock", entry["locked_by"])}), Look.SMALL, Look.INK, "medium")
	words.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return Kit.row([Icon.make("ui.lock", 20), words], 5)


## The price in one line: a picture and a number each, with a cross at what is missing.
func _price_chips(cost: Array) -> Control:
	var chips := Kit.row([], 10)
	for c: Dictionary in cost:
		var enough: bool = c["have"] >= c["need"]
		var chip := Kit.row([Icon.make("item." + str(c["item"]), 22),
				Kit.label(Words.number(c["need"], 0), Look.SMALL, Look.INK if enough else Look.WAX, "bold")], 2)
		if not enough:
			chip.add_child(Icon.make("ui.cross", 13))
		chips.add_child(chip)
	return chips


func _paint(card: Button, chosen: bool, locked: bool) -> void:
	var plain := Look.box(Look.PARCHMENT_DARK if locked else Color(Look.CREAM, 0.75), Look.PARCHMENT_EDGE, 1, 4, 0)
	if chosen:
		plain = Look.box(Look.CREAM, Look.INK, 2, 4, 0)
	card.add_theme_stylebox_override("normal", plain)
	card.add_theme_stylebox_override("hover", Look.box(Look.CREAM, Look.INK if chosen else Look.GOLD, 2, 4, 0))
	card.add_theme_stylebox_override("pressed", Look.box(Look.PARCHMENT_DARK, Look.INK, 2, 4, 0))


## The most telling number, for the card.
func _short(facts: Dictionary) -> String:
	var makes: Array = facts.get("makes", [])
	var digs: Array = facts.get("digs", [])
	if makes.size() == 1:
		return Words.say("build.short.makes_one", {"name": Words.name_of("recipe", makes[0])})
	if makes.size() > 1:
		return Words.say("build.short.makes", {"n": makes.size()})
	if digs.size() > 0:
		return Words.say("build.short.digs", {"rate": Words.per_min(digs[0], facts["per_min"])})
	if _number(facts, "gives_kw") > 0.0:
		return Words.say("build.short.gives", {"force": Words.force(facts["gives_kw"])})
	var carries := _carries(facts)
	if carries:
		return Words.say("build.short.carries", {"rate": carries})
	if _number(facts, "slots") > 0.0:
		return Words.say("build.short.slots", {"n": Words.number(facts["slots"])})
	if _number(facts, "tank_l") > 0.0:
		return Words.say("build.short.tank", {"n": Words.say("number.litres", {"n": Words.number(facts["tank_l"])})})
	if _number(facts, "power_kw") > 0.0:
		return Words.say("build.short.uses", {"force": Words.force(facts["power_kw"])})
	return _size(facts)


func _number(facts: Dictionary, what: String) -> float:
	return facts.get(what, 0.0)


func _carries(facts: Dictionary) -> String:
	if _number(facts, "carries_kw") > 0.0:
		return Words.force(facts["carries_kw"])
	if _number(facts, "litres_per_min") > 0.0:
		return Words.say("number.litres_per_min", {"n": Words.number(facts["litres_per_min"])})
	if _number(facts, "per_min") > 0.0:
		return Words.say("number.per_min", {"n": Words.number(facts["per_min"])})
	return ""


func _size(facts: Dictionary) -> String:
	if not facts.has("size_cm"):
		return ""
	var cm: Array = facts["size_cm"]
	return Words.say("build.size_value", {"w": _metres(cm[0]), "h": _metres(cm[1]), "d": _metres(cm[2])})


func _metres(cm: float) -> String:
	return Words.number(cm / 100.0)


# The side with everything about one entry

func _show(i: int) -> void:
	var entry := _entries[i]
	var facts: Dictionary = entry["facts"]
	Kit.clear(_detail)
	var title := Kit.text(_name(entry), Look.BIG)
	title.add_theme_font_override("font", Look.font("bold"))
	var names := Kit.column([title, Kit.label(Words.say("build.kind." + str(entry["kind"])), Look.SMALL, Look.INK_SOFT)], 0)
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	names.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_detail.add_child(Kit.row([_icon(entry, 72), names], 12))
	_detail.add_child(Kit.text(Words.text_of(entry["text"], entry["id"], "description")))
	_detail.add_child(_fact_table(facts))
	_things("build.can_make", facts.get("makes", []), "recipe")
	_things("build.can_dig", facts.get("digs", []), "item")
	_things("build.can_burn", facts.get("burns", []), "item")
	_show_price(entry)


func _fact_table(facts: Dictionary) -> Control:
	var table := Kit.column([], 3)
	var digs: Array = facts.get("digs", [])
	if not digs.is_empty():
		_fact(table, "build.digs", Words.per_min(digs[0], facts["per_min"]))
	else:
		_fact(table, "build.carries", _carries(facts))
	if _number(facts, "power_kw") > 0.0:
		_fact(table, "build.uses", Words.force(facts["power_kw"]))
	if _number(facts, "gives_kw") > 0.0:
		_fact(table, "build.gives", Words.force(facts["gives_kw"]))
	if _number(facts, "speed_m_s") > 0.0:
		_fact(table, "build.speed", Words.say("build.speed_value", {"n": Words.number(facts["speed_m_s"])}))
	if _number(facts, "slots") > 0.0:
		_fact(table, "build.slots", Words.number(facts["slots"]))
	if _number(facts, "tank_l") > 0.0:
		_fact(table, "build.tank", Words.say("number.litres", {"n": Words.number(facts["tank_l"])}))
	if _number(facts, "longest_m") > 0.0:
		_fact(table, "build.longest", Words.say("build.metres", {"n": Words.number(facts["longest_m"])}))
	if _number(facts, "health") > 0.0:
		_fact(table, "build.health", Words.say("build.health_value", {"n": Words.number(facts["health"])}))
	_fact(table, "build.size", _size(facts))
	return table


func _fact(table: Control, what: String, value: String) -> void:
	if value:
		table.add_child(Kit.row([Kit.label(Words.say(what), Look.BODY, Look.INK_SOFT), Kit.spring(), Kit.label(value, Look.BODY, Look.INK, "bold")]))


func _things(title: String, ids: Array, kind: String) -> void:
	if ids.is_empty():
		return
	var flow := HFlowContainer.new()
	for side: String in ["h_separation", "v_separation"]:
		flow.add_theme_constant_override(side, 4)
	# A recipe that is not called after its product has no picture, so its name stands there.
	var named := Kit.column([], 0)
	for id: String in ids:
		if Words.text_of("item", id, "name").is_empty():
			named.add_child(Kit.text(Words.name_of(kind, id)))
			continue
		var s := Slot.make(id, 0.0, 42)
		s.focus_mode = Control.FOCUS_NONE
		if kind == "recipe":
			s.tooltip_text = Words.name_of("recipe", id)
		flow.add_child(s)
	var all := Kit.column([Kit.label(Words.say(title), Look.BODY, Look.INK, "bold")], 4)
	for part: Control in [flow, named]:
		if part.get_child_count() > 0:
			all.add_child(part)
		else:
			part.free()
	_detail.add_child(all)


func _show_price(entry: Dictionary) -> void:
	Kit.clear(_foot)
	var facts: Dictionary = entry["facts"]
	# The core calls it price_per_m; it is the length that one price pays for.
	var length := _number(facts, "price_per_m")
	_foot.add_child(Kit.heading(Words.say("build.cost_length", {"n": Words.number(length)}) if length > 0.0 else Words.say("build.cost")))
	for c: Dictionary in entry["cost"]:
		_foot.add_child(Kit.price_line(c["item"], c["need"], c["have"]))
	var locked: bool = entry["locked_by"] != ""
	var can: bool = entry["can_pay"] and not locked
	var words := "build.do"
	if locked:
		words = "build.do_locked"
		_foot.add_child(_reason("ui.lock", Words.say("build.locked", {"unlock": Words.name_of("unlock", entry["locked_by"])})))
	elif not can:
		words = "build.do_poor"
		_foot.add_child(_reason("ui.warning", Words.say("build.cannot_pay")))
	var b := Kit.button(Words.say(words), _build.bind(entry), "Main" if can else "")
	b.custom_minimum_size.y = 42
	b.disabled = not can
	_foot.add_child(b)


func _reason(icon: String, words: String) -> Control:
	return Kit.row([Icon.make(icon, 24), Kit.text(words, Look.SMALL)])


func _nothing_found() -> Control:
	_none_title = Kit.label("", Look.BIG, Look.INK, "bold")
	_none_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var why := Kit.text(Words.say("build.none_why"))
	why.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	why.custom_minimum_size.x = 420
	var again := Kit.button(Words.say("build.clear"), _clear_search)
	again.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var picture := Icon.make("ui.search", 72)
	picture.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var middle := CenterContainer.new()
	middle.add_child(Kit.column([picture, _none_title, why, again], 12))
	return middle


## The pointer reaches the card through everything that lies on it.
func _let_through(on: Control) -> void:
	on.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for c in on.get_children():
		if c is Control:
			_let_through(c as Control)
