extends UiWindow
## Where the team stands: the five stages, the great delivery of this one, and its unlocks as a path.

var _about: Dictionary = {}
var _chosen := ""

var _stages: Section
var _delivery: Section
var _path: Section
var _step: Section
var _price: Section
var _path_scroll: ScrollContainer
var _step_scroll: ScrollContainer


func show_about(_nothing: Variant) -> void:
	setup(Words.say("stage.title"), "ui.stage", Vector2(1224, 676))
	_stages = Section.new()
	_delivery = Section.new()
	_path = Section.new()
	_step = Section.new()
	# The price stays in sight while the lesson above it scrolls.
	_price = Section.new()
	_path.add_theme_constant_override("separation", 0)
	_path_scroll = Kit.scroll(_path)
	var left := Kit.column([Kit.heading(Words.say("stage.delivery")), Kit.scroll(_delivery)])
	left.custom_minimum_size.x = 362
	var middle := Kit.column([Kit.heading(Words.say("stage.unlocks")), _path_scroll])
	middle.custom_minimum_size.x = 290
	var paper := PanelContainer.new()
	paper.theme_type_variation = "Inset"
	paper.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_step_scroll = Kit.scroll(_step)
	paper.add_child(Kit.column([_step_scroll, _price], 9))
	var main := Kit.row([left, middle, paper], 16)
	main.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sheet.add_child(Kit.column([_stages, main], 12))
	refresh()
	var first := _path.find_child("step_" + _chosen, true, false) as Control
	if first:
		first.grab_focus(true)
		_path_scroll.ensure_control_visible.call_deferred(first)


func refresh() -> void:
	_about = door.ask({"ask": "stage"})
	if _about.has("error"):
		return
	var steps: Array = _about["steps"]
	if _find(_chosen).is_empty():
		_chosen = _next(steps)
	_stages.show_new([_about["order"], _about["stages"]], _build_stages)
	_delivery.show_new(_about["delivery"], _build_delivery)
	_path.show_new([steps, _chosen], _build_path)
	_step.show_new([_find(_chosen), _chosen], _build_step)
	_price.show_new([_find(_chosen), _chosen], _build_price)


## The step a player most likely came for: one that can be paid, else the first open one.
func _next(steps: Array) -> String:
	var best := ""
	for step: Dictionary in steps:
		if step["state"] == "open":
			if step["can_pay"]:
				return str(step["id"])
			if best.is_empty():
				best = str(step["id"])
	if best.is_empty() and not steps.is_empty():
		best = str(steps[-1]["id"])
	return best


func _find(id: String) -> Dictionary:
	for step: Dictionary in _about["steps"]:
		if step["id"] == id:
			return step
	return {}


# --- The five stages -----------------------------------------------------------------------------

func _build_stages() -> void:
	var now := int(_about["order"]) - 1
	var row := Kit.row([], 0)
	var all := Words.stages
	for i in all.size():
		var state := "done" if i < now else ("open" if i == now else "locked")
		var stop := PathMark.make(state, i == 0, i == all.size() - 1, true)
		stop.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var name_line := Kit.label(Words.name_of("stage", str(all[i])), Look.BODY if i != now else Look.BIG,
				Look.INK if i <= now else Look.INK_SOFT, "bold" if i == now else "regular")
		name_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		name_line.size_flags_vertical = Control.SIZE_EXPAND_FILL
		name_line.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		var state_line := Kit.label(Words.say("stage.is_" + state, {"n": i + 1, "of": all.size()}), Look.SMALL, Look.INK_SOFT)
		state_line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var stack := Kit.column([stop, name_line, state_line], -1)
		stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(stack)
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.box(Color(Look.CREAM, 0.7), Look.PARCHMENT_EDGE, 1, 3, 7))
	frame.add_child(row)
	_stages.add_child(frame)


# --- The great delivery --------------------------------------------------------------------------

func _build_delivery() -> void:
	for d: Dictionary in _about["delivery"]:
		_delivery.add_child(_delivery_card(d))


func _delivery_card(d: Dictionary) -> Control:
	var item := str(d["item"])
	var need := float(d["need"])
	var done := float(d["done"])
	var carried := float(d["carried"])
	var complete := done >= need
	var name_line := Kit.label(Words.name_of("item", item), Look.BODY, Look.INK, "bold")
	name_line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var count := Kit.label(Words.say("kit.have_of_need", {"have": Words.number(done, 0), "need": Words.number(need, 0)}), Look.BODY, Look.INK, "bold")
	var words := Kit.column([Kit.row([name_line, count]), Kit.bar(done / need, Look.LEAF, 12)], 4)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var box := Kit.column([Kit.row([Icon.make("item." + item, 42), words], 10)], 4)
	if complete:
		box.add_child(Kit.row([Icon.make("ui.tick", 20), Kit.text(Words.say("stage.complete"), Look.SMALL, Look.LEAF)], 6))
	else:
		var rate := float(d["per_min"])
		var pace := Words.say("stage.no_line")
		if rate > 0.0:
			pace = Words.say("stage.pace", {"rate": Words.number(rate), "time": _time((need - done) / rate)})
		var facts := Kit.column([Kit.row([Icon.make("ui.clock" if rate > 0.0 else "ui.warning", 18), Kit.text(pace, Look.SMALL, Look.INK_SOFT)], 6)], 0)
		facts.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var stock := Words.say("stage.stock", {"n": Words.number(float(d["stock"]), 0), "carried": Words.number(carried, 0)})
		var give := Kit.button(Words.say("stage.deliver"), func() -> void: wish({"do": "deliver", "item": item}), "Main")
		give.name = "deliver_" + item
		give.disabled = carried < 1.0
		give.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		facts.add_child(Kit.row([Icon.make("ui.bag", 18), Kit.text(stock, Look.SMALL, Look.INK_SOFT)], 6))
		box.add_child(Kit.row([facts, give], 6))
	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", Look.box(Color(Look.CREAM, 0.42), Look.PARCHMENT_EDGE, 1, 3, 7))
	card.add_child(box)
	card.tooltip_text = Words.text_of("item", item, "description")
	return card


func _time(minutes: float) -> String:
	var whole := maxi(ceili(minutes), 1)
	if whole < 60:
		return Words.say("stage.minutes", {"m": whole})
	return Words.say("stage.hours", {"h": Words.number(floorf(whole / 60.0), 0), "m": whole % 60})


# --- The path ------------------------------------------------------------------------------------

func _build_path() -> void:
	var steps: Array = _about["steps"]
	for i in steps.size():
		var step: Dictionary = steps[i]
		var id := str(step["id"])
		var state := str(step["state"])
		var chosen := id == _chosen
		var name_line := Kit.label(Words.name_of("unlock", id), Look.BODY, Look.INK if state != "locked" else Look.INK_SOFT,
				"bold" if state == "open" or chosen else "regular")
		name_line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		name_line.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		var word := "stage.step." + state
		if state == "open" and step["can_pay"]:
			word = "stage.step.payable"
		var row := Kit.row([name_line, Kit.label(Words.say(word), Look.SMALL, Look.LEAF if state != "locked" else Look.INK_SOFT)])
		var card := CardButton.make(row, func() -> void: _choose(id), chosen, 5)
		card.name = "step_" + id
		card.tooltip_text = Words.name_of("unlock", id)
		if not chosen:
			card.add_theme_stylebox_override("normal", Look.box(Color.TRANSPARENT, Color.TRANSPARENT, 1, 3, 0))
		var room := MarginContainer.new()
		room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		for side: String in ["top", "bottom"]:
			room.add_theme_constant_override("margin_" + side, 2)
		room.add_child(card)
		_path.add_child(Kit.row([PathMark.make(state, i == 0, i == steps.size() - 1), room], 6))


func _choose(id: String) -> void:
	_chosen = id
	_step_scroll.scroll_vertical = 0
	refresh()


# --- One unlock ----------------------------------------------------------------------------------

func _build_step() -> void:
	var step := _find(_chosen)
	if step.is_empty():
		return
	_step.add_theme_constant_override("separation", 7)
	var state := str(step["state"])
	var icon: String = {"done": "ui.tick", "open": "ui.hammer", "locked": "ui.lock"}.get(state, "ui.hammer")
	var title := Kit.text(Words.name_of("unlock", _chosen), Look.TITLE)
	title.add_theme_font_override("font", Look.font("bold"))
	_step.add_child(Kit.row([Icon.make(icon, 28), title, Kit.label(Words.say("stage.detail." + state), Look.BODY, Look.INK_SOFT)], 9))
	var lesson := Words.text_of("unlock", _chosen, "lesson")
	if lesson:
		_step.add_child(Kit.text(lesson))
	var tasks := Kit.column([], 3)
	for n: String in ["1", "2", "3"]:
		var task := Words.text_of("unlock", _chosen, "task_" + n)
		if task:
			var number_line := Kit.label(Words.say("stage.task", {"n": n}), Look.BODY, Look.SLATE, "bold")
			number_line.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
			tasks.add_child(Kit.row([number_line, Kit.text(task)], 8))
	if tasks.get_child_count() > 0:
		_step.add_child(_small_heading("stage.tasks"))
	_step.add_child(tasks)
	_build_gives(step["gives"])


func _small_heading(key: String) -> Control:
	var l := Kit.label(Words.say(key), Look.BODY, Look.INK, "bold")
	var line := ColorRect.new()
	line.color = Color(Look.INK_SOFT, 0.45)
	line.custom_minimum_size.y = 1
	line.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return Kit.row([l, line], 10)


func _build_gives(gives: Dictionary) -> void:
	var flow := HFlowContainer.new()
	flow.add_theme_constant_override("h_separation", 14)
	flow.add_theme_constant_override("v_separation", 4)
	for kind: String in ["machine", "transport", "structure", "recipe"]:
		for id: String in gives.get(kind, []):
			var key := "item." + Words.product_of(id) if kind == "recipe" else "%s.%s" % [kind, id]
			var one := Kit.row([Icon.make(key, 30), Kit.label(Words.name_of(kind, id), Look.SMALL)], 5)
			var more := Words.text_of("item" if kind == "recipe" else kind, id, "description")
			if more:
				one.tooltip_text = more
			flow.add_child(one)
	if flow.get_child_count() > 0:
		_step.add_child(_small_heading("stage.gives"))
	_step.add_child(flow)


func _build_price() -> void:
	var step := _find(_chosen)
	_price.visible = not step.is_empty() and step["state"] != "done"
	if not _price.visible:
		return
	_price.add_child(_small_heading("stage.cost"))
	var list := Kit.column([], 2)
	for c: Dictionary in step["cost"]:
		var line := Kit.price_line(str(c["item"]), float(c["need"]), float(c["have"]))
		var stock := Kit.label(Words.say("stage.with_chests", {"n": Words.number(float(c["stock"]), 0)}), Look.SMALL, Look.INK_SOFT)
		stock.custom_minimum_size.x = 128
		stock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		line.add_child(stock)
		list.add_child(line)
	_price.add_child(list)
	if step["state"] == "locked":
		var names: PackedStringArray = []
		for id: String in step["needs"]:
			var before := _find(id)
			if before.is_empty() or before["state"] != "done":
				names.append(Words.name_of("unlock", id))
		_price.add_child(Kit.row([Icon.make("ui.lock", 22), Kit.text(Words.say("stage.first", {"names": Words.say("stage.and").join(names)}))], 7))
		return
	var id := _chosen
	var buy := Kit.button(Words.say("stage.unlock"), func() -> void: wish({"do": "buy_unlock", "unlock": id}), "Main")
	buy.name = "unlock"
	buy.disabled = not step["can_pay"]
	buy.custom_minimum_size = Vector2(150, 38)
	var hint := Kit.text(Words.say("stage.can_pay" if step["can_pay"] else "stage.cannot_pay"), Look.SMALL, Look.INK_SOFT)
	_price.add_child(Kit.row([hint, buy], 12))
