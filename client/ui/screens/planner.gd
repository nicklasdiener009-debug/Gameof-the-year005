extends UiWindow
## The factory planner. Plan a new line for a product, or see what an existing line makes and
## where it falls short. All sums come from the core; this file only lays them out.

const SIDE := 292.0

## What the player asked for: the `wish` of the question, kept between openings.
static var _wish: Dictionary = {}
static var _reach := "now"
static var _line := ""
static var _line_wanted := 0.0
static var _checking := false
static var _as_list := false
## What the sheet last drew: only a new line draws itself, not a small change.
static var _sketched := ""

var _answer: Dictionary = {}
var _chosen := -1

var _left := VBoxContainer.new()
var _right := VBoxContainer.new()
var _tabs: Array[Button] = []


## `about` may be a product to plan.
func show_about(about: Variant) -> void:
	setup(Words.say("planner.title"), "ui.planner")
	if _wish.is_empty():
		_wish = {"product": "", "per_min": 0.0, "pins": {}, "bring": [], "fewer": true}
	if about is String:
		_checking = false
		_product(about)
	for check: bool in [false, true]:
		var tab := Kit.button(Words.say("planner.check" if check else "planner.new"), _switch.bind(check), "OnOak")
		tab.toggle_mode = true
		_tabs.append(tab)
		head.add_child(tab)
	head.add_child(Kit.spring())
	_left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var side := Kit.scroll(_right)
	side.custom_minimum_size.x = SIDE
	side.size_flags_horizontal = Control.SIZE_SHRINK_END
	sheet.add_child(Kit.row([_left, side], 14))
	refresh()


func refresh() -> void:
	for n in 2:
		_tabs[n].set_pressed_no_signal((n == 1) == _checking)
	_answer = {}
	if _checking:
		_ask_line()
	elif _wish["product"]:
		_ask_plan()
	_show_left()
	_show_right()


func _switch(check: bool) -> void:
	_checking = check
	_chosen = -1
	refresh()


# --- a new line ---

func _product(id: String) -> void:
	_wish["product"] = id
	_wish["per_min"] = 0.0
	_wish["pins"] = {}
	_wish["bring"] = []
	_chosen = -1


func _ask_plan() -> void:
	var ask := {"ask": "plan", "reach": _reach, "wish": _wish.duplicate()}
	if _wish["per_min"] <= 0.0:
		# Start with what one machine makes.
		ask["wish"]["per_min"] = 1.0
		_answer = door.ask(ask)
		_wish["per_min"] = _one_machine() if _answer.get("steps", []) else 10.0
		ask["wish"]["per_min"] = _wish["per_min"]
	_answer = door.ask(ask)


## What one machine at the end of the line makes a minute.
func _one_machine() -> float:
	for s: Dictionary in _answer.get("steps", []):
		if s["process"]["main"] == _wish["product"]:
			for o: Dictionary in s["process"]["outputs"]:
				if o["item"] == _wish["product"]:
					return o["per_min"]
	return 1.0


func _set_amount(n: float) -> void:
	if n > 0.0:
		if _checking:
			_line_wanted = minf(n, 100000.0)
		else:
			_wish["per_min"] = minf(n, 100000.0)
	refresh()


func _set_reach(reach: String) -> void:
	_reach = reach
	_chosen = -1
	refresh()


func _whole_stage() -> String:
	return "stage:" + str(door.ask({"ask": "stage"}).get("stage", ""))


# --- the left side: product, amount, drawing or list ---

func _show_left() -> void:
	Kit.clear(_left)
	if _checking:
		_line_picker()
	if _answer.is_empty() or _answer.has("error"):
		if not _checking:
			_product_picker()
		return
	_left.add_child(_top_bar())
	if not _answer.get("missing", []).is_empty():
		_left.add_child(_missing_card())
	elif _as_list:
		_left.add_child(_list())
	else:
		_left.add_child(_drawing())


func _top_bar() -> Control:
	var product: String = _answer["product"]
	var words := Kit.label(Words.name_of("item", product), Look.BIG, Look.INK, "bold")
	var bar := Kit.row([Icon.make("item." + product, 44), words], 8)
	if not _checking:
		bar.add_child(Kit.button(Words.say("planner.change"), func() -> void:
			_wish["product"] = ""
			refresh()))
	bar.add_child(Kit.spring())
	if _checking:
		bar.add_child(Kit.label(Words.say("planner.wanted"), Look.BODY, Look.INK_SOFT))
	var amount: float = _answer["wanted"] if _checking else _answer["per_min"]
	var one := _one_machine() if not _checking else maxf(1.0, _answer["wanted"] / 10.0)
	var field := LineEdit.new()
	field.text = String.num(snappedf(amount, 0.01))
	field.custom_minimum_size = Vector2(76, 34)
	field.alignment = HORIZONTAL_ALIGNMENT_RIGHT
	field.select_all_on_focus = true
	field.add_theme_font_override("font", Look.font("bold"))
	field.text_submitted.connect(func(t: String) -> void: _set_amount(t.replace(",", ".").to_float()))
	field.focus_exited.connect(func() -> void:
		var n := field.text.replace(",", ".").to_float()
		if absf(n - snappedf(amount, 0.01)) > 0.001:
			_set_amount.call_deferred(n))
	var less := Kit.button("–", func() -> void: _set_amount(_step_to(amount, one, -1)))
	var more := Kit.button("+", func() -> void: _set_amount(_step_to(amount, one, 1)))
	if not _checking:
		less.tooltip_text = Words.say("planner.less")
		more.tooltip_text = Words.say("planner.more")
	for b: Button in [less, more]:
		b.custom_minimum_size.x = 34
	bar.add_child(Kit.row([less, field, more, Kit.label(Words.say("planner.per_min"))], 4))
	bar.add_child(Kit.spring())
	for as_list: bool in [false, true]:
		var b := Kit.button(Words.say("planner.list" if as_list else "planner.drawing"), func() -> void:
			_as_list = as_list
			refresh())
		b.toggle_mode = true
		b.set_pressed_no_signal(as_list == _as_list)
		bar.add_child(b)
	return bar


## The next whole number of machines, up or down.
func _step_to(amount: float, one: float, way: int) -> float:
	var machines := amount / one
	var next := floorf(machines + 0.001) + 1.0 if way > 0 else ceilf(machines - 0.001) - 1.0
	return maxf(next, 1.0) * one


func _drawing() -> Control:
	var plan := PlanSheet.new()
	plan.size_flags_vertical = Control.SIZE_EXPAND_FILL
	plan.chosen = _chosen
	var cards: Array[Dictionary] = []
	for s: Dictionary in _answer["steps"]:
		cards.append(_card(s))
	var about := "%s %s %s" % [_checking, _line, _answer["product"]]
	plan.show_plan(cards, _answer["flows"], false, about != _sketched)
	_sketched = about
	plan.picked.connect(func(step: int) -> void:
		_chosen = step
		_show_right())
	var hint := Kit.label(Words.say("planner.hint"), Look.SMALL, Look.INK_SOFT)
	var under := Kit.row([hint, Kit.spring(), Kit.button(Words.say("planner.fit"), func() -> void: plan.fit())])
	return _tall(Kit.column([plan, under], 6))


static func _tall(c: Control) -> Control:
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return c


func _card(s: Dictionary) -> Dictionary:
	var p: Dictionary = s["process"]
	var machine := Words.name_of("machine", p["machine"])
	var card := {"machine": p["machine"], "icon": "item." + str(p["main"]), "title": Words.name_of("item", p["main"]), "rank": int(s["rank"]),
			"tag": "", "bad": false}
	if p["kind"] == "power":
		card["icon"] = "machine." + str(p["machine"])
		card["title"] = Words.say("planner.force")
	if _checking:
		var add: float = s["add"]
		card["bad"] = add > 0.0
		card["tag"] = Words.say("planner.add_tag", {"n": Words.number(add)}) if add > 0.0 else ""
		card["line"] = Words.say("planner.step_machines", {"n": Words.number(s["have"]), "machine": machine})
		card["foot"] = _why(s) if s["idle"] > 0.0 else Words.per_min(p["main"], _made(s, s["need"]))
		card["load"] = s["need"] / s["worth"] if s["worth"] > 0.0 else 1.0
	else:
		card["line"] = Words.say("planner.step_machines", {"n": Words.number(s["count"]), "machine": machine})
		var made := Words.force(p["gives_kw"] * s["exact"]) if p["kind"] == "power" else Words.per_min(p["main"], _made(s, s["exact"]))
		card["foot"] = made + " · " + Words.say("planner.busy", {"n": Words.number(s["load_pct"], 0)})
		card["load"] = s["load_pct"] / 100.0
	return card


func _why(s: Dictionary) -> String:
	var key := "planner.why_" + str(s["why"])
	return Words.say(key if Words.knows(key) else "planner.standing_still", {"n": Words.number(s["idle"])})


## What so many machines of a step make of their main product.
func _made(s: Dictionary, machines: float) -> float:
	for o: Dictionary in s["process"]["outputs"]:
		if o["item"] == s["process"]["main"]:
			return o["per_min"] * machines
	return 0.0


## The same plan as rows. It reads better when a line is long, and works without a mouse.
func _list() -> Control:
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 2)
	var titles: Array[String] = ["planner.col_product", "planner.col_machines", "planner.col_makes", "planner.col_uses"]
	var widths: Array[float] = [200.0, 210.0, 120.0, 0.0]
	if _checking:
		titles = ["planner.col_product", "planner.have_line", "planner.need_line", "planner.keeps_up"]
		widths = [200.0, 210.0, 120.0, 0.0]
	var top := HBoxContainer.new()
	for n in 4:
		top.add_child(_cell(Kit.label(Words.say(titles[n]), Look.SMALL, Look.INK_SOFT, "bold"), widths[n]))
	for n: int in _answer["steps"].size():
		var s: Dictionary = _answer["steps"][n]
		var c := _card(s)
		var row := Button.new()
		row.theme_type_variation = "Row"
		row.toggle_mode = true
		row.set_pressed_no_signal(n == _chosen)
		row.custom_minimum_size.y = 36
		row.pressed.connect(func() -> void:
			_chosen = n
			_show_left.call_deferred()
			_show_right())
		var ink := Look.CREAM if n == _chosen else Look.INK
		var cells := HBoxContainer.new()
		cells.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cells.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		cells.offset_left = 4
		cells.add_child(_cell(Kit.row([Icon.make(c["icon"], 26), Kit.label(c["title"], Look.BODY, ink, "bold")], 6), widths[0]))
		cells.add_child(_cell(Kit.label(c["line"], Look.BODY, ink), widths[1]))
		if _checking:
			var add: float = s["add"]
			var need := Words.number(s["need"])
			cells.add_child(_cell(Kit.label(need, Look.BODY, ink), widths[2]))
			var keeps := Words.per_min(_answer["product"], s["keeps_up_with"])
			if add > 0.0:
				keeps += " · " + Words.say("planner.add", {"n": Words.number(add), "machine": ""}).trim_suffix(" × ")
			cells.add_child(_cell(Kit.label(keeps, Look.BODY, ink if add <= 0.0 or n == _chosen else Look.WAX, "bold" if add > 0.0 else "regular"), 0.0))
		else:
			cells.add_child(_cell(Kit.label(Words.per_min(s["process"]["main"], _made(s, s["exact"])), Look.BODY, ink), widths[2]))
			var uses: PackedStringArray = []
			for i: Dictionary in s["process"]["inputs"]:
				uses.append("%s %s" % [Words.amount(i["item"], i["per_min"] * s["exact"]), Words.name_of("item", i["item"])])
			cells.add_child(_cell(Kit.label(", ".join(uses), Look.BODY, ink), 0.0))
		row.add_child(cells)
		rows.add_child(row)
	return _tall(Kit.column([top, Kit.scroll(rows)], 4))


## A cell of the list; width 0 takes what is left.
func _cell(c: Control, wide: float) -> Control:
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if wide > 0.0:
		c.custom_minimum_size.x = wide
	else:
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if c is Label:
		(c as Label).text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		(c as Label).clip_text = true
	return c


func _missing_card() -> Control:
	var box := VBoxContainer.new()
	box.add_child(Kit.label(Words.say("planner.missing"), Look.BIG, Look.WAX, "bold"))
	for m: Dictionary in _answer["missing"]:
		var gaps := {"item": Words.name_of("item", m["item"]), "unlock": Words.name_of("unlock", m["unlock"])}
		var words := Kit.text(Words.say("planner.missing_item" if m["unlock"] else "planner.missing_other", gaps))
		box.add_child(Kit.row([Icon.make("item." + str(m["item"]), 32), words]))
	if _reach == "now":
		var all := Kit.button(Words.say("planner.missing_stage"), func() -> void: _set_reach(_whole_stage()), "Main")
		all.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		box.add_child(all)
	var card := PanelContainer.new()
	card.theme_type_variation = "Inset"
	card.add_child(box)
	return card


## A wall of products to choose from.
func _product_picker() -> void:
	var search := LineEdit.new()
	search.placeholder_text = Words.say("planner.search")
	search.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	search.clear_button_enabled = true
	var bar := Kit.row([Kit.label(Words.say("planner.choose"), Look.BIG, Look.INK, "bold"), search])
	for reach: String in ["now", _whole_stage()]:
		var b := Kit.button(Words.say("planner.reach_now" if reach == "now" else "planner.reach_stage"), _set_reach.bind(reach))
		b.toggle_mode = true
		b.set_pressed_no_signal(_reach == reach)
		bar.add_child(b)
	_left.add_child(bar)
	var list := VBoxContainer.new()
	_left.add_child(Kit.scroll(list))
	var products: Array = door.ask({"ask": "products", "reach": _reach}).get("products", [])
	var fill := func(part: String) -> void:
		Kit.clear(list)
		var found := 0
		for goal: bool in [true, false]:
			var flow := HFlowContainer.new()
			for p: Dictionary in products:
				if p["goal"] == goal and (part.is_empty() or part.to_lower() in Words.name_of("item", p["item"]).to_lower()):
					flow.add_child(_product_card(p["item"]))
			found += flow.get_child_count()
			if flow.get_child_count():
				list.add_child(Kit.heading(Words.say("planner.for_stage" if goal else "planner.rest")))
				list.add_child(flow)
		if found == 0:
			list.add_child(Kit.label(Words.say("planner.none_found"), Look.BODY, Look.INK_SOFT))
	search.text_changed.connect(fill)
	fill.call("")
	search.grab_focus.call_deferred()


func _product_card(item: String) -> Button:
	var b := Kit.button(Words.name_of("item", item), func() -> void:
		_product(item)
		refresh())
	b.icon = Icon.texture_for("item." + item)
	b.expand_icon = true
	b.add_theme_constant_override("icon_max_width", 34)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	b.custom_minimum_size = Vector2(206, 46)
	return b


# --- the right side: totals, or the chosen machine ---

func _show_right() -> void:
	Kit.clear(_right)
	if _answer.is_empty() or _answer.has("error"):
		if not _checking:
			_right.add_child(Kit.text(Words.say("planner.start"), Look.BODY, Look.INK_SOFT))
		return
	if not _answer.get("missing", []).is_empty():
		return
	if _chosen >= 0 and _chosen < _answer["steps"].size():
		_step_side(_answer["steps"][_chosen])
	elif _checking:
		_line_side()
	else:
		_plan_side()


func _plan_side() -> void:
	var fewer := CheckBox.new()
	fewer.text = Words.say("planner.fewer")
	fewer.tooltip_text = Words.say("planner.fewer_tip")
	fewer.button_pressed = _wish["fewer"]
	fewer.toggled.connect(func(on: bool) -> void:
		_wish["fewer"] = on
		_chosen = -1
		refresh())

	var machines: Dictionary[String, float] = {}
	var count := 0.0
	for s: Dictionary in _answer["steps"]:
		var id: String = s["process"]["machine"]
		machines[id] = machines.get(id, 0.0) + s["count"]
		count += s["count"]
	_right.add_child(Kit.heading(Words.say("planner.buildings" if count != 1.0 else "planner.one_building", {"n": Words.number(count)})))
	for id in machines:
		_right.add_child(_line_of("machine." + id, Words.name_of("machine", id), Words.number(machines[id])))
	_right.add_child(fewer)

	_right.add_child(Kit.heading(Words.say("planner.force")))
	_right.add_child(Kit.label(Words.say("planner.force_peak", {"n": Words.force(_answer["peak_kw"])}), Look.BODY, Look.INK, "bold"))
	_right.add_child(Kit.label(Words.say("planner.force_mean", {"n": Words.force(_answer["power_kw"])}), Look.SMALL, Look.INK_SOFT))
	if _answer["engines"]:
		_right.add_child(Kit.label(Words.say("planner.engines"), Look.SMALL, Look.INK_SOFT))
	var shown: Dictionary[String, bool] = {}
	for e: Dictionary in _answer["engines"]:
		if not shown.has(e["machine"]):
			shown[e["machine"]] = true
			_right.add_child(_line_of("machine." + str(e["machine"]), Words.name_of("machine", e["machine"]), Words.number(e["count"])))

	if _answer["raw"]:
		_right.add_child(Kit.heading(Words.say("planner.raw")))
		for r: Dictionary in _answer["raw"]:
			_right.add_child(Kit.item_line(r["item"], Words.amount(r["item"], r["per_min"])))
	if _answer["brought"]:
		_right.add_child(Kit.heading(Words.say("planner.elsewhere")))
		for r: Dictionary in _answer["brought"]:
			_right.add_child(Kit.item_line(r["item"], Words.amount(r["item"], r["per_min"])))
			_right.add_child(Kit.button(Words.say("planner.make_here"), _bring.bind(r["item"], false)))
	if _answer["left_over"]:
		_right.add_child(Kit.heading(Words.say("planner.left_over")))
		var blocks := false
		for r: Dictionary in _answer["left_over"]:
			blocks = blocks or r["blocks"]
			_right.add_child(Kit.item_line(r["item"], Words.amount(r["item"], r["per_min"]), Look.WAX if r["blocks"] else Look.INK))
		_right.add_child(Kit.text(Words.say("planner.left_over_blocks" if blocks else "planner.left_over_fine"), Look.SMALL, Look.WAX if blocks else Look.INK_SOFT))
	_right.add_child(Kit.heading(Words.say("planner.cost")))
	for c: Dictionary in _answer["cost"]:
		_right.add_child(Kit.price_line(c["item"], c["amount"], c["stock"]))


func _line_of(icon: String, words: String, value: String) -> Control:
	var name_label := Kit.label(words)
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	return Kit.row([Icon.make(icon, 28), name_label, Kit.label(value, Look.BODY, Look.INK, "bold")])


func _bring(item: String, from_elsewhere: bool) -> void:
	_wish["bring"].erase(item)
	if from_elsewhere:
		_wish["bring"].append(item)
	_chosen = -1
	refresh()


func _step_side(s: Dictionary) -> void:
	var p: Dictionary = s["process"]
	var machines: float = s["need"] if _checking else s["exact"]
	_right.add_child(Kit.button(Words.say("planner.back"), func() -> void:
		_chosen = -1
		_show_left()
		_show_right()))
	_right.add_child(Kit.heading(Words.name_of("item", p["main"]) if p["kind"] != "power" else Words.say("planner.force")))
	var c := _card(s)
	_right.add_child(Kit.row([Icon.make("machine." + str(p["machine"]), 48), Kit.text(c["line"])]))
	if _checking:
		_right.add_child(_pair("planner.need_line", Words.number(s["need"])))
		_right.add_child(_pair("planner.keeps_up", Words.per_min(_answer["product"], s["keeps_up_with"])))
		if s["add"] > 0.0:
			_right.add_child(Kit.label(Words.say("planner.add", {"n": Words.number(s["add"]), "machine": Words.name_of("machine", p["machine"])}), Look.BODY, Look.WAX, "bold"))
		if s["idle"] > 0.0:
			_right.add_child(Kit.text(_why(s), Look.BODY, Look.WAX))
	else:
		_right.add_child(Kit.row([Kit.bar(s["load_pct"] / 100.0), Kit.label(Words.say("planner.busy", {"n": Words.number(s["load_pct"], 0)}))]))
	_right.add_child(_pair("planner.force_step", Words.force(p["power_kw"] * machines)))
	for side: String in ["outputs", "inputs"]:
		if p[side].is_empty():
			continue
		_right.add_child(Kit.heading(Words.say("planner.step_makes" if side == "outputs" else "planner.step_uses")))
		for x: Dictionary in p[side]:
			_right.add_child(Kit.item_line(x["item"], Words.per_min(x["item"], x["per_min"] * machines)))
			var way := _carrier(x["item"])
			if way:
				_right.add_child(Kit.label(way, Look.SMALL, Look.INK_SOFT))
	if _checking or p["kind"] == "power":
		return
	var ways: Array = _answer["choices"].get(p["main"], [])
	if ways.size() > 1:
		_right.add_child(Kit.heading(Words.say("planner.ways")))
		for way: String in ways:
			var of := way.get_slice("@", 0)
			var machine := way.get_slice("@", 1)
			var words := Words.name_of("machine", machine) if p["kind"] == "extract" else Words.name_of("recipe", of)
			var b := Kit.button(words, func() -> void:
				_wish["pins"][p["main"]] = way
				_chosen = -1
				refresh(), "Row", "machine." + machine)
			b.toggle_mode = true
			b.set_pressed_no_signal(way == p["id"])
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			_right.add_child(b)
	if p["main"] != _wish["product"]:
		var bring := Kit.button(Words.say("planner.bring"), _bring.bind(p["main"], true))
		bring.tooltip_text = Words.say("planner.bring_tip")
		_right.add_child(bring)


func _pair(key: String, value: String) -> Control:
	var words := Kit.label(Words.say(key), Look.BODY, Look.INK_SOFT)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return Kit.row([words, Kit.label(value, Look.BODY, Look.INK, "bold")])


func _carrier(item: String) -> String:
	for f: Dictionary in _answer["flows"]:
		if f["item"] == item and f["carrier"]:
			var gaps := {"n": Words.number(f["lanes"]), "belt": Words.name_of("transport", f["carrier"])}
			return Words.say("planner.on_many" if f["lanes"] > 1.0 else "planner.on", gaps)
	return ""


# --- a line that stands ---

func _ask_line() -> void:
	var lines: Array = door.ask({"ask": "lines"}).get("lines", [])
	if lines.is_empty():
		return
	if _line.is_empty():
		_line = lines[0]["id"]
	_answer = door.ask({"ask": "line", "id": _line, "per_min": _line_wanted})


func _line_picker() -> void:
	var lines: Array = door.ask({"ask": "lines"}).get("lines", [])
	if lines.is_empty():
		_left.add_child(Kit.label(Words.say("planner.no_lines"), Look.BODY, Look.INK_SOFT))
		return
	var bar := HFlowContainer.new()
	for l: Dictionary in lines:
		var b := Kit.button(l["name"], func() -> void:
			_line = l["id"]
			_line_wanted = 0.0
			_chosen = -1
			refresh(), "", "item." + str(l["product"]))
		b.toggle_mode = true
		b.set_pressed_no_signal(l["id"] == _line)
		bar.add_child(b)
	_left.add_child(bar)


func _line_side() -> void:
	var product: String = _answer["product"]
	_right.add_child(Kit.label(Words.say("planner.makes_now", {"n": Words.per_min(product, _answer["makes"])}), Look.BIG, Look.INK, "bold"))
	_right.add_child(Kit.bar(_answer["makes"] / maxf(_answer["wanted"], 0.001), Look.LEAF if _answer["narrow"].is_empty() else Look.WAX, 12))
	if _answer["narrow"].is_empty():
		_right.add_child(Kit.row([Icon.make("ui.tick", 24), Kit.text(Words.say("planner.enough"))]))
	else:
		_right.add_child(Kit.heading(Words.say("planner.falls_short")))
		for n: Dictionary in _answer["narrow"]:
			_right.add_child(_narrow(n))
		if _answer["makes"] <= 0.0:
			_right.add_child(Kit.text(Words.say("planner.stops"), Look.BODY, Look.WAX))
	_right.add_child(Kit.heading(Words.say("planner.force")))
	_right.add_child(_pair("planner.force_have", Words.force(_answer["power_have_kw"])))
	_right.add_child(_pair("planner.force_need", Words.force(_answer["power_need_kw"])))
	_right.add_child(Kit.heading(Words.say("planner.raw")))
	for r: Dictionary in _answer["raw"]:
		_right.add_child(Kit.item_line(r["item"], Words.amount(r["item"], r["per_min"])))


func _narrow(n: Dictionary) -> Control:
	var enough := Words.per_min(_answer["product"], n["keeps_up_with"])
	if n["kind"] == "power":
		return Kit.row([Icon.make("ui.power", 32), Kit.text(Words.say("planner.narrow_power", {"n": enough}))])
	if n["kind"] == "belt":
		var gaps := {"item": Words.name_of("item", n["about"]), "n": enough}
		return Kit.row([Icon.make("ui.belt", 32), Kit.text(Words.say("planner.narrow_belt", gaps))])
	for s: Dictionary in _answer["steps"]:
		if s["process"]["id"] == n["about"]:
			var p: Dictionary = s["process"]
			var words := Kit.text(Words.say("planner.narrow_machines", {"item": Words.name_of("item", p["main"]), "n": enough}))
			var add := Kit.label(Words.say("planner.add", {"n": Words.number(s["add"]), "machine": Words.name_of("machine", p["machine"])}), Look.SMALL, Look.WAX, "bold")
			return Kit.row([Icon.make("item." + str(p["main"]), 32), _wide(Kit.column([words, add], 0))])
	return Control.new()


static func _wide(c: Control) -> Control:
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return c
