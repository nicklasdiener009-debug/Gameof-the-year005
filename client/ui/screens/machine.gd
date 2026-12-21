extends UiWindow
## One machine: what it does now, what goes in and comes out, its recipe, speed, parts and tier.
## Extractors and engines use the same window without the parts they don't have.

## The place of the lever that costs nothing extra.
const USUAL := 100.0
## The sign and the colour of each state; the words are in machine.json.
const SIGNS: Dictionary[String, Array] = {
	"working": ["ui.tick", Look.LEAF],
	"waiting": ["ui.clock", Look.GOLD],
	"blocked": ["ui.warning", Look.WAX],
	"no_power": ["ui.power", Look.WAX],
	"off": ["ui.minus", Look.INK_SOFT],
	"no_recipe": ["ui.hammer", Look.SLATE],
}
## Whether more of it is what a player wants. The numbers themselves come from the core.
const MORE_IS_GOOD: Dictionary[String, bool] = {
	"speed_pct": true,
	"power_pct": false,
	"by_product_pct": false,
	"output_pct": true,
	"fuel_time_pct": true,
	"buffer_pct": true,
	"key_part_pull_pct": true,
}
const LIST_WIDTH := 322.0
const SIDE_WIDTH := 312.0

var _entity := 0
var _about: Dictionary = {}
var _carried: Dictionary[String, float] = {}
## The slot whose parts are being chosen; empty while the machine itself is shown.
var _picking := ""

var _state: Section
var _recipes: Section
var _run: Section
var _speed: Section
var _parts: Section
var _picker: Section
var _speed_now: Label
var _lever: SpeedLever
var _main: HBoxContainer
var _list: Control
var _middle: Control
var _recipe_scroll: ScrollContainer


func show_about(about: Variant) -> void:
	_entity = int(about) if about != null else 0
	_about = door.ask({"ask": "machine", "entity": _entity})
	if _about.has("error"):
		setup(Words.say("machine.gone.title"), "ui.hammer", Vector2(520, 200))
		sheet.add_child(Kit.text(Words.say("machine.gone")))
		return
	var id := str(_about["machine"])
	setup(Words.name_of("machine", id), "machine." + id, _room())
	_lay_out()
	refresh()
	var first := find_child("switch", true, false) as Control
	if first:
		first.grab_focus(true)
	_show_chosen.call_deferred()


func refresh() -> void:
	if _main == null:
		return
	var now := door.ask({"ask": "machine", "entity": _entity})
	if now.has("error"):
		closed.emit()
		return
	_about = now
	_carried.clear()
	var stacks: Array = door.ask({"ask": "bag"}).get("stacks", [])
	for stack: Dictionary in stacks:
		var item := str(stack["item"])
		_carried[item] = _carried.get(item, 0.0) + float(stack["amount"])
	_show()


func _crafts() -> bool:
	return _about["kind"] == "crafter"


## As much room as this machine needs.
func _room() -> Vector2:
	var speeds: Array = _about["speeds"]
	if _crafts():
		return Vector2(1224, 676)
	if speeds.size() < 2:
		return Vector2(960, 470)
	return Vector2(960, 672 if _about["next_tier"] != null else 580)


func _lay_out() -> void:
	_state = Section.new()
	_recipes = Section.new()
	_run = Section.new()
	_speed = Section.new()
	_parts = Section.new()
	_picker = Section.new()
	_lever = SpeedLever.new()
	_speed_now = Kit.label("", Look.TITLE, Look.INK, "bold")
	_recipe_scroll = Kit.scroll(_recipes)
	_list = Kit.column([Kit.heading(Words.say("machine.recipes")), _recipe_scroll])
	_list.custom_minimum_size.x = LIST_WIDTH
	var lever_card := _card(Kit.column([_speed_head(), _lever, _speed], 6))
	_lever.moved.connect(func(_place: int) -> void: _show_speed())
	_lever.let_go.connect(_set_speed)
	lever_card.name = "lever_card"
	var run_card := _card(_run)
	run_card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_run.alignment = BoxContainer.ALIGNMENT_CENTER
	_middle = Kit.column([run_card, lever_card], 12)
	_middle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var side := Kit.scroll(_parts)
	side.custom_minimum_size.x = SIDE_WIDTH
	side.size_flags_horizontal = Control.SIZE_FILL
	_main = Kit.row([_list, _middle, side], 14)
	_main.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_picker.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sheet.add_child(Kit.column([_state, _main, _picker], 14))


func _card(inside: Control) -> PanelContainer:
	var p := PanelContainer.new()
	p.theme_type_variation = "Inset"
	p.add_child(inside)
	return p


func _speed_head() -> Control:
	return Kit.row([Kit.label(Words.say("machine.speed"), Look.BIG, Look.INK, "bold"), Kit.spring(), _speed_now])


func _show() -> void:
	var state := str(_about["state"])
	_state.show_new([state, _about["about"], _about["on"], _about["now"], _about["key_part_gone"]], _build_state)
	_main.visible = _picking.is_empty()
	_picker.visible = not _picking.is_empty()
	var choices: Array = _about["choices"]
	_list.visible = not choices.is_empty()
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL if _about["now"] == null else Control.SIZE_FILL
	_middle.visible = _about["now"] != null
	_recipes.show_new([choices, _about["work"]], _build_recipes)
	_parts.show_new([_about["slots"], _about["next_tier"], _about["tier"], _about["built_tier"], _about["key_part_gone"], _about["key_part_have"]], _build_parts)
	if not _picking.is_empty():
		_picker.show_new([_picking, _slot(_picking), _carried], _build_picker)
	var speeds: Array = _about["speeds"]
	(_middle.find_child("lever_card", true, false) as Control).visible = speeds.size() > 1
	if not _lever.moving:
		var places: Array[float] = []
		for s: Dictionary in speeds:
			places.append(float(s["speed"]))
		_lever.show_places(places, float(_about["speed"]), USUAL, _percent)
	_show_speed()


func _percent(n: float) -> String:
	return Words.say("machine.percent", {"n": Words.number(n, 0)})


# --- State ---------------------------------------------------------------------------------------

func _build_state() -> void:
	var state := str(_about["state"])
	if not SIGNS.has(state):
		state = "working"
	var tint: Color = SIGNS[state][1]
	var gaps := {"item": Words.name_of("item", str(_about["about"]))}
	var lamp := PanelContainer.new()
	lamp.add_theme_stylebox_override("panel", Look.box(Look.CREAM, tint, 4, 26, 9))
	lamp.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	lamp.add_child(Icon.make(str(SIGNS[state][0]), 32))
	var key := "machine.state." + state
	if state in ["waiting", "blocked"] and str(_about["about"]).is_empty():
		key += ".any"
	var more := Words.say(key + ".more", gaps)
	var words := Kit.column([
		Kit.label(Words.say(key, gaps), Look.TITLE, Look.INK, "bold"),
		Kit.text(more, Look.BODY, Look.INK_SOFT),
	], 0)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	var row := Kit.row([lamp, words], 14)
	if _about["now"] != null:
		var gives := float(_about["now"]["gives_kw"])
		var takes := float(_about["now"]["power_kw"])
		if gives > 0.0:
			row.add_child(_force(Words.say("machine.gives"), gives))
		elif takes > 0.0:
			row.add_child(_force(Words.say("machine.takes"), takes))
	var on := bool(_about["on"])
	var press := func() -> void: wish({"do": "set_switch", "entity": _entity, "on": not on})
	var switch := Kit.button(Words.say("machine.switch_off" if on else "machine.switch_on"), press, "" if on else "Main")
	switch.name = "switch"
	switch.custom_minimum_size.x = 104
	switch.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(switch)
	var frame := PanelContainer.new()
	var paper := Look.box(Color(Look.CREAM, 0.7), Look.PARCHMENT_EDGE, 1, 3, 9)
	frame.add_theme_stylebox_override("panel", paper)
	frame.add_child(row)
	_state.add_child(frame)


func _force(words: String, kw: float) -> Control:
	var text := Kit.column([Kit.label(words, Look.SMALL, Look.INK_SOFT), Kit.label(Words.force(kw), Look.BIG, Look.INK, "bold")], -2)
	text.alignment = BoxContainer.ALIGNMENT_CENTER
	return Kit.row([Icon.make("ui.power", 34), text, Kit.label(" ")], 8)


# --- Recipes -------------------------------------------------------------------------------------

func _build_recipes() -> void:
	var grid := GridContainer.new()
	grid.columns = 1 if _about["now"] != null else 2
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 6)
	var choices: Array = _about["choices"].duplicate()
	choices.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return Words.name_of("recipe", str(a["recipe"])).naturalnocasecmp_to(Words.name_of("recipe", str(b["recipe"]))) < 0)
	for choice: Dictionary in choices:
		grid.add_child(_recipe(choice))
	_recipes.add_child(grid)


func _recipe(choice: Dictionary) -> Control:
	var id := str(choice["recipe"])
	var chosen := id == str(_about["work"])
	var outputs: Array = choice["outputs"]
	var name_line := Kit.label(Words.name_of("recipe", id), Look.BODY, Look.INK, "bold")
	name_line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_line.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	var top := Kit.row([name_line])
	if chosen:
		top.add_child(Kit.label(Words.say("machine.chosen"), Look.SMALL, Look.LEAF, "bold"))
		top.add_child(Icon.make("ui.tick", 18))
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 7)
	flow.add_theme_constant_override("v_separation", 0)
	for a: Dictionary in choice["inputs"]:
		flow.add_child(_small_amount(a))
	flow.add_child(Icon.make("ui.arrow_right", 18))
	for a: Dictionary in outputs:
		flow.add_child(_small_amount(a))
	var words := Kit.column([top, flow], 1)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var picture := Icon.make("item." + str(outputs[0]["item"]) if not outputs.is_empty() else "ui.hammer", 40)
	var press := func() -> void:
		if not chosen:
			wish({"do": "set_recipe", "entity": _entity, "recipe": id})
	var card := CardButton.make(Kit.row([picture, words], 9), press, chosen)
	card.name = "recipe_" + id
	card.tooltip_text = "%s\n%s" % [Words.name_of("recipe", id), Words.say("machine.recipe_tip",
			{"inputs": _spoken(choice["inputs"]), "outputs": _spoken(outputs)})]
	return card


func _small_amount(a: Dictionary) -> Control:
	return Kit.row([Icon.make("item." + str(a["item"]), 22), Kit.label(Words.number(float(a["per_min"])), Look.SMALL)], 3)


func _spoken(list: Array) -> String:
	var parts: PackedStringArray = []
	for a: Dictionary in list:
		var item := str(a["item"])
		parts.append(Words.say("machine.spoken", {"item": Words.name_of("item", item), "amount": Words.per_min(item, float(a["per_min"]))}))
	return Words.say("machine.comma").join(parts)


func _show_chosen() -> void:
	var card := find_child("recipe_" + str(_about["work"]), true, false) as Control
	if card:
		_recipe_scroll.ensure_control_visible(card)


# --- What goes in and comes out ------------------------------------------------------------------

## The amounts at the place where the lever stands, also while it moves.
func _amounts() -> Dictionary:
	var speeds: Array = _about["speeds"]
	if _lever.moving and _lever.place < speeds.size():
		return speeds[_lever.place]
	return _about["now"] if _about["now"] != null else {}


func _show_speed() -> void:
	var amounts := _amounts()
	if amounts.is_empty():
		return
	_run.show_new([amounts["inputs"], amounts["outputs"], _about["holds"], _about["state"], _about["about"],
			_about["done_pct"], _about["work"], _lever.moving], _build_run)
	var speeds: Array = _about["speeds"]
	if _lever.place < speeds.size():
		_speed_now.text = _percent(float(speeds[_lever.place]["speed"]))
		_speed.show_new([speeds[_lever.place], _lever.normal, _about["speed_pct"], _lever.moving], _build_speed)


func _held(item: String) -> float:
	var sum := 0.0
	for stack: Dictionary in _about["holds"]:
		if stack["item"] == item:
			sum += float(stack["amount"])
	return sum


func _build_run() -> void:
	var amounts := _amounts()
	var state := str(_about["state"])
	var work := str(_about["work"])
	var by_kind := {"extractor": "resource", "generator": "item"}
	var title := Words.name_of(str(by_kind.get(_about["kind"], "recipe")), work)
	_run.add_child(Kit.label(Words.say("machine.run." + str(_about["kind"]), {"name": title}), Look.BIG, Look.INK, "bold"))
	_run.add_child(Kit.spring())
	var seen: Array[String] = []
	var into := Kit.column([], 8)
	for a: Dictionary in amounts["inputs"]:
		seen.append(str(a["item"]))
		into.add_child(_thing(a, true))
	if into.get_child_count() == 0 and _about["kind"] == "extractor":
		into.add_child(_source())
	var out := Kit.column([], 8)
	for a: Dictionary in amounts["outputs"]:
		seen.append(str(a["item"]))
		out.add_child(_thing(a, false))
	var gives := float(_about["now"]["gives_kw"])
	if gives > 0.0:
		out.add_child(Kit.row([Icon.make("ui.power", 52), _two_lines(Words.say("machine.force"), Words.force(gives))], 10))
	for side: BoxContainer in [into, out]:
		side.alignment = BoxContainer.ALIGNMENT_CENTER
		side.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		side.size_flags_stretch_ratio = 1.0
	var tint: Color = SIGNS.get(state, SIGNS["working"])[1]
	var done := float(_about["done_pct"])
	var dial := RunDial.make(done / 100.0, _percent(done), tint)
	if _about["kind"] == "generator":
		# A fire has no runs to count.
		dial = RunDial.make(1.0 if state == "working" else 0.0, "", tint)
		var picture := Icon.make("machine." + str(_about["machine"]), 56)
		dial.add_child(picture)
		picture.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	var middle := Kit.column([dial], 2)
	middle.alignment = BoxContainer.ALIGNMENT_CENTER
	if _about["seconds"] != null and not _lever.moving:
		var one := Kit.label(Words.say("machine.one_run", {"n": Words.number(float(_about["seconds"]))}), Look.SMALL, Look.INK_SOFT)
		one.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		middle.add_child(one)
	elif _about["seconds"] != null:
		middle.add_child(Kit.label(" ", Look.SMALL))
	_run.add_child(Kit.row([into, Icon.make("ui.arrow_right", 26), middle, Icon.make("ui.arrow_right", 26), out], 6))
	var rest := HFlowContainer.new()
	for stack: Dictionary in _about["holds"]:
		if not seen.has(str(stack["item"])):
			rest.add_child(_slot_for(str(stack["item"]), float(stack["amount"]), false, 46.0))
	if rest.get_child_count() > 0:
		_run.add_child(Kit.row([Kit.label(Words.say("machine.also_inside"), Look.SMALL, Look.INK_SOFT), rest]))
	else:
		rest.free()
	_run.add_child(Kit.spring())
	_run.add_child(Kit.text(Words.text_of("machine", str(_about["machine"]), "description"), Look.SMALL, Look.INK_SOFT))


func _thing(a: Dictionary, goes_in: bool) -> Control:
	var item := str(a["item"])
	var held := _held(item)
	var state := str(_about["state"])
	var missing := goes_in and state == "waiting" and str(_about["about"]) == item
	var full := not goes_in and state == "blocked" and str(_about["about"]) == item
	var words := _two_lines(Words.name_of("item", item), Words.per_min(item, float(a["per_min"])))
	if missing or full:
		words.add_child(Kit.label(Words.say("machine.missing" if missing else "machine.full"), Look.SMALL, Look.WAX, "bold"))
	var slot := _slot_for(item, held, goes_in, 58.0)
	if missing or full:
		slot.add_theme_stylebox_override("normal", Look.box(Color(Look.WAX, 0.12), Look.WAX, 2, 3, 0))
	return Kit.row([slot, words], 9)


## What lies inside. A press takes it out, or puts in what the player carries.
func _slot_for(item: String, held: float, goes_in: bool, side: float) -> Slot:
	var slot := Slot.make(item, held, side)
	slot.name = "inside_" + item
	slot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var carried: float = _carried.get(item, 0.0)
	var lines: PackedStringArray = [slot.tooltip_text, Words.say("machine.holds", {"amount": Words.amount(item, held)})]
	if Words.is_solid(item):
		if goes_in and carried > 0.0:
			lines.append(Words.say("machine.put", {"amount": Words.amount(item, carried)}))
			slot.pressed.connect(func() -> void: wish({"do": "put", "entity": _entity, "item": item, "amount": carried}))
		elif not goes_in and held > 0.0:
			lines.append(Words.say("machine.take"))
			slot.pressed.connect(func() -> void: wish({"do": "take", "entity": _entity, "item": item, "amount": held}))
	slot.tooltip_text = "\n".join(lines)
	return slot


func _source() -> Control:
	var outputs: Array = _about["now"]["outputs"]
	var picture := Icon.make("item." + str(outputs[0]["item"]) if not outputs.is_empty() else "ui.hammer", 52)
	return Kit.row([picture, _two_lines(Words.name_of("resource", str(_about["work"])), Words.say("machine.source"), false)], 9)


func _two_lines(name_words: String, value: String, strong: bool = true) -> VBoxContainer:
	var top := Kit.text(name_words, Look.SMALL if strong else Look.BODY, Look.INK_SOFT if strong else Look.INK)
	var below := Kit.label(value, Look.BODY if strong else Look.SMALL, Look.INK if strong else Look.INK_SOFT, "bold" if strong else "regular")
	var box := Kit.column([top, below], -1)
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return box


# --- Speed ---------------------------------------------------------------------------------------

func _build_speed() -> void:
	var speeds: Array = _about["speeds"]
	var here: Dictionary = speeds[_lever.place]
	var usual: Dictionary = speeds[_lever.normal] if _lever.normal >= 0 else here
	var row := Kit.row([], 14)
	var outputs: Array = here["outputs"]
	if not outputs.is_empty():
		var item := str(outputs[0]["item"])
		var before := Words.per_min(item, float(usual["outputs"][0]["per_min"]))
		row.add_child(_compare("item." + item, Words.per_min(item, float(outputs[0]["per_min"])), before))
	row.add_child(_compare("ui.power", Words.force(float(here["power_kw"])), Words.force(float(usual["power_kw"]))))
	_speed.add_child(row)
	var extra := float(here["power_kw"]) - float(usual["power_kw"])
	var key := "machine.speed_usual"
	if _lever.normal >= 0 and _lever.place > _lever.normal:
		key = "machine.speed_above"
	elif _lever.normal >= 0 and _lever.place < _lever.normal:
		key = "machine.speed_below"
	var warn := key == "machine.speed_above"
	var line := Kit.text(Words.say(key, {"force": Words.force(absf(extra))}), Look.SMALL, Look.WAX if warn else Look.INK_SOFT)
	_speed.add_child(Kit.row([Icon.make("ui.warning" if warn else "ui.tick", 20), line], 6))


func _compare(icon: String, value: String, usual: String) -> Control:
	var words := Kit.column([Kit.label(value, Look.BIG, Look.INK, "bold"),
			Kit.label(Words.say("machine.at_usual", {"value": usual, "at": _percent(USUAL)}), Look.SMALL, Look.INK_SOFT)], -3)
	var row := Kit.row([Icon.make(icon, 34), words], 8)
	row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return row


func _set_speed(place: int) -> void:
	var speed := float(_about["speeds"][place]["speed"])
	if is_equal_approx(speed, float(_about["speed"])):
		_show_speed()
	else:
		wish({"do": "set_speed", "entity": _entity, "speed": speed})


# --- Parts and tier ------------------------------------------------------------------------------

func _slot(id: String) -> Dictionary:
	for slot: Dictionary in _about["slots"]:
		if slot["slot"] == id:
			return slot
	return {}


func _tier(n: float) -> String:
	return Words.say("machine.tier", {"n": Words.number(n + 1.0, 0)})


func _build_parts() -> void:
	var slots: Array = _about["slots"]
	if not slots.is_empty():
		_parts.add_child(Kit.heading(Words.say("machine.parts")))
		for slot: Dictionary in slots:
			_parts.add_child(_slot_card(slot))
	_parts.add_child(Kit.heading(Words.say("machine.tier_heading")))
	_build_tier()


func _slot_card(slot: Dictionary) -> Control:
	var id := str(slot["slot"])
	var part := str(slot["part"])
	var kind := Words.say("machine.slot." + id)
	if not slot["open"]:
		var opens := Words.say("machine.slot_locked", {"tier": _tier(float(slot["from_tier"]))})
		var shut := CardButton.make(Kit.row([_centred(Icon.make("ui.lock", 24), 36), _two_lines(kind, opens)], 10), func() -> void: pass)
		shut.disabled = true
		return shut
	var words: VBoxContainer
	if part.is_empty():
		words = _two_lines(kind, Words.say("machine.slot_empty"))
	else:
		words = _two_lines(kind, Words.name_of("item", part))
		for choice: Dictionary in slot["choices"]:
			if choice["part"] == part:
				var sides := _effects(choice["effects"])
				_add_sides(words, sides[0], sides[1])
	var picture: Control = Icon.make("ui.plus", 24) if part.is_empty() else Icon.make("item." + part, 46)
	var card := CardButton.make(Kit.row([_centred(picture, 36 if part.is_empty() else 46), words, Icon.make("ui.arrow_right", 20)], 10), func() -> void: _pick(id))
	card.name = "slot_" + id
	card.tooltip_text = Words.say("machine.slot_tip." + id)
	return card


## "Gain: ..." and "Price: ..." as two short lines.
func _add_sides(box: Control, good: PackedStringArray, bad: PackedStringArray) -> void:
	var comma := Words.say("machine.comma")
	if not good.is_empty():
		box.add_child(Kit.text(Words.say("machine.gain_line", {"list": comma.join(good)}), Look.SMALL, Look.LEAF))
	if not bad.is_empty():
		box.add_child(Kit.text(Words.say("machine.price_line", {"list": comma.join(bad)}), Look.SMALL, Look.WAX))


func _centred(what: Control, side: float) -> Control:
	var c := CenterContainer.new()
	c.custom_minimum_size = Vector2(side, side)
	c.add_child(what)
	return c


func _build_tier() -> void:
	var tier := float(_about["tier"])
	var built := float(_about["built_tier"])
	var title := _tier(tier)
	if _about["tier_name"] != null:
		title = Words.say("machine.tier_named", {"tier": title, "name": _about["tier_name"]})
	var box := Kit.column([], 5)
	box.add_child(Kit.text(title, Look.BODY))
	(box.get_child(0) as Label).add_theme_font_override("font", Look.font("bold"))
	if _about["key_part"] != null:
		var key := str(_about["key_part"])
		var gone := bool(_about["key_part_gone"])
		var gaps := {"part": Words.name_of("item", key), "tier": _tier(tier), "built": _tier(built)}
		var line := Kit.text(Words.say("machine.key_part_gone" if gone else "machine.key_part_in", gaps), Look.SMALL, Look.WAX if gone else Look.INK_SOFT)
		var picture := Icon.make("item." + key, 40)
		if gone:
			picture.modulate = Color(1, 1, 1, 0.4)
		else:
			_beat(picture)
		box.add_child(Kit.row([picture, line], 9))
		if gone:
			box.add_child(Kit.row([Icon.make("ui.warning", 22), Kit.text(Words.say("machine.key_part_need", gaps), Look.SMALL)], 7))
			var have := float(_about["key_part_have"])
			box.add_child(Kit.price_line(key, 1.0, have))
			var place := Kit.button(Words.say("machine.key_part_place"), func() -> void: wish({"do": "place_key_part", "entity": _entity}), "Main")
			place.name = "place_key_part"
			place.disabled = have < 1.0
			box.add_child(place)
			_parts.add_child(_card(box))
			return
	if _about["next_tier"] == null:
		box.add_child(Kit.text(Words.say("machine.no_next_tier"), Look.SMALL, Look.INK_SOFT))
		_parts.add_child(_card(box))
		return
	var next: Dictionary = _about["next_tier"]
	box.add_child(Kit.text(Words.say("machine.next_tier", {"name": next["name"]}), Look.SMALL, Look.INK_SOFT))
	var sides := _effects({"speed_pct": next["speed_pct"], "power_pct": next["power_pct"]})
	_add_sides(box, sides[0], sides[1])
	for c: Dictionary in next["cost"]:
		box.add_child(Kit.price_line(str(c["item"]), float(c["need"]), float(c["have"])))
	var build := Kit.button(Words.say("machine.upgrade"), func() -> void: wish({"do": "upgrade", "entity": _entity}), "Main")
	build.name = "upgrade"
	build.disabled = not next["can_pay"]
	box.add_child(build)
	_parts.add_child(_card(box))


## The heart of a machine glows twice and rests, like the one in the world.
func _beat(heart: Icon) -> void:
	var beat := heart.create_tween().set_loops()
	for strong: float in [1.45, 1.25]:
		beat.tween_property(heart, "self_modulate", Color(strong, strong * 0.95, strong * 0.85), 0.14)
		beat.tween_property(heart, "self_modulate", Color.WHITE, 0.2)
	beat.tween_interval(1.0)


## "+35%" for 135, because 100 means no change.
func _change(effect: String, pct: float) -> String:
	var change := pct - 100.0
	var sign_words := Words.say("machine.more" if change >= 0.0 else "machine.less", {"n": Words.number(absf(change), 0)})
	return Words.say("machine.effect." + effect, {"change": sign_words})


## What a part gives and what it takes, as [gains, losses] in words.
func _effects(effects: Dictionary) -> Array[PackedStringArray]:
	var good: PackedStringArray = []
	var bad: PackedStringArray = []
	for effect: String in effects:
		if MORE_IS_GOOD.has(effect):
			var pct := float(effects[effect])
			var words := _change(effect, pct)
			if (pct >= 100.0) == MORE_IS_GOOD[effect]:
				good.append(words)
			else:
				bad.append(words)
		elif effect == "free_run_every":
			good.append(Words.say("machine.effect.free_run_every", {"n": Words.number(float(effects[effect]), 0)}))
		elif effect == "max_setting_pct":
			bad.append(Words.say("machine.effect.max_setting_pct", {"at": _percent(float(effects[effect]))}))
		elif effect == "bell":
			good.append(Words.say("machine.effect.bell"))
		elif effect == "supply":
			bad.append(Words.say("machine.effect.supply", {"what": _spoken(effects[effect])}))
	# A part whose only gift is more left-overs is chosen for them.
	if good.is_empty() and float(effects.get("by_product_pct", 0.0)) > 100.0:
		var gift := _change("by_product_pct", float(effects["by_product_pct"]))
		bad.remove_at(bad.find(gift))
		good.append(gift)
	return [good, bad]


# --- Choosing a part -----------------------------------------------------------------------------

func _pick(slot: String) -> void:
	_picking = slot
	_show()
	var back := _picker.find_child("back", true, false) as Control
	if back:
		back.grab_focus(true)


func _leave_picker() -> void:
	var from := "slot_" + _picking
	_picking = ""
	_show()
	var card := _parts.find_child(from, true, false) as Control
	if card:
		card.grab_focus(true)


func _build_picker() -> void:
	var slot := _slot(_picking)
	var inside := str(slot["part"])
	var back := Kit.button(Words.say("machine.back"), _leave_picker)
	back.name = "back"
	var head_row := Kit.row([back, Kit.label(Words.say("machine.choose." + _picking), Look.TITLE, Look.INK, "bold")], 14)
	var hint := Kit.text(Words.say("machine.slot_tip." + _picking), Look.BODY, Look.INK_SOFT)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	head_row.add_child(hint)
	_picker.add_child(head_row)
	var choices: Array = slot["choices"].duplicate()
	choices.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _rank(a, inside) < _rank(b, inside))
	var grid := GridContainer.new()
	grid.columns = clampi(choices.size(), 2, 3 if _crafts() else 2)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side: String in ["h_separation", "v_separation"]:
		grid.add_theme_constant_override(side, 12)
	for choice: Dictionary in choices:
		grid.add_child(_part_card(choice, inside))
	var room := VBoxContainer.new()
	room.add_child(grid)
	_picker.add_child(Kit.scroll(room))


func _rank(choice: Dictionary, inside: String) -> String:
	var group := 3
	if choice["part"] == inside:
		group = 0
	elif float(choice["have"]) > 0.0:
		group = 1
	elif choice["known"]:
		group = 2
	return "%d%s" % [group, Words.name_of("item", str(choice["part"]))]


func _part_card(choice: Dictionary, inside: String) -> Control:
	var part := str(choice["part"])
	var fitted := part == inside
	var have := float(choice["have"])
	var known := bool(choice["known"])
	var state := "machine.part_none"
	if fitted:
		state = "machine.part_fitted"
	elif not known:
		state = "machine.part_unknown"
	elif have > 0.0:
		state = "machine.part_have"
	var top := Kit.row([Icon.make("item." + part, 52), Kit.column([
		Kit.label(Words.name_of("item", part), Look.BIG, Look.INK, "bold"),
		Kit.label(Words.say(state, {"n": Words.number(have, 0)}), Look.SMALL, Look.LEAF if fitted or have > 0.0 else Look.INK_SOFT, "medium"),
	], -2)], 10)
	var sides := _effects(choice["effects"])
	var price := Words.text_of("item", part, "price")
	var gains := _effect_list(Words.say("machine.gains"), sides[0], Look.LEAF)
	var losses := _effect_list(Words.say("machine.gives_up"), sides[1], Look.WAX)
	var both := Kit.row([gains, losses], 12)
	var box := Kit.column([top, both], 7)
	if price:
		box.add_child(Kit.text(price, Look.SMALL, Look.INK_SOFT))
	box.add_child(Kit.spring())
	var button: Button
	if fitted:
		button = Kit.button(Words.say("machine.take_out"), func() -> void: _place(""))
	else:
		button = Kit.button(Words.say("machine.put_in" if inside.is_empty() else "machine.swap_in"), func() -> void: _place(part), "Main")
		button.disabled = have < 1.0
	button.name = "part_" + part
	box.add_child(button)
	var card := PanelContainer.new()
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	card.size_flags_vertical = Control.SIZE_EXPAND_FILL
	card.add_theme_stylebox_override("panel", Look.box(Look.CREAM, Look.LEAF, 2, 3, 10) if fitted
			else Look.box(Color(Look.CREAM, 0.42), Look.PARCHMENT_EDGE, 1, 3, 11))
	card.add_child(box)
	card.tooltip_text = Words.text_of("item", part, "description")
	if not known:
		(top.get_child(0) as Control).modulate = Color(1, 1, 1, 0.5)
	return card


func _effect_list(title: String, lines: PackedStringArray, tint: Color) -> Control:
	var box := Kit.column([Kit.label(title, Look.SMALL, tint, "bold")], 0)
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	for line in lines:
		box.add_child(Kit.text(line))
	if lines.is_empty():
		box.add_child(Kit.text(Words.say("machine.nothing"), Look.BODY, Look.INK_SOFT))
	return box


func _place(part: String) -> void:
	var slot := _picking
	wish({"do": "place_part", "entity": _entity, "slot": slot, "part": part})
	if str(_slot(slot).get("part", "")) == part:
		_leave_picker()
