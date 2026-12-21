extends UiWindow
## The body of the player: seven parts, their wounds, and what carried treatments do for them.

## Each wound has a sign; its words are in health.json.
const SIGNS: Dictionary[String, String] = {
	"bleeding": "ui.bleed",
	"heavy_bleeding": "ui.bleed",
	"broken": "ui.break",
	"splinted": "item.splint",
	"ruined": "ui.cross",
}

var _parts: Array = []
var _chosen := ""

var _summary: Section
var _body: Section
var _detail: Section


func show_about(_nothing: Variant) -> void:
	setup(Words.say("health.title"), "ui.health", Vector2(1120, 672))
	_summary = Section.new()
	_body = Section.new()
	_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_detail = Section.new()
	var paper := PanelContainer.new()
	paper.theme_type_variation = "Inset"
	paper.custom_minimum_size.x = 498
	paper.add_child(Kit.scroll(_detail))
	var main := Kit.row([_body, paper], 18)
	main.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sheet.add_child(Kit.column([_summary, main], 12))
	refresh()
	var card := find_child("part_" + _chosen, true, false) as Control
	if card:
		card.grab_focus(true)


func refresh() -> void:
	var answer := door.ask({"ask": "body"})
	if answer.has("error"):
		return
	_parts = answer["parts"]
	if _part(_chosen).is_empty():
		_chosen = _worst()
	_summary.show_new(_parts, _build_summary)
	_body.show_new([_parts, _chosen], _build_body)
	_detail.show_new([_part(_chosen)], _build_detail)


func _part(id: String) -> Dictionary:
	for part: Dictionary in _parts:
		if part["id"] == id:
			return part
	return {}


func _share(part: Dictionary) -> float:
	return clampf(float(part["health"]) / maxf(float(part["most"]), 1.0), 0.0, 1.0)


## The worst part that something can be done for; when nothing helps anywhere, the worst of all.
func _worst() -> String:
	var found := ""
	var least := INF
	var any_help := _parts.any(func(part: Dictionary) -> bool: return not (part["treatments"] as Array).is_empty())
	for part: Dictionary in _parts:
		var helps: Array = part["treatments"]
		if any_help and helps.is_empty():
			continue
		var wounds: Array = part["wounds"]
		# Of two parts with the same health the one with more wounds.
		var share := _share(part) - wounds.size() * 0.001
		if share < least:
			least = share
			found = str(part["id"])
	return found


func _name(part: Dictionary) -> String:
	return Words.say("health.part." + str(part["id"]))


## How a part is doing, as the end of a key: well, hurt, bad or gone. Only for words and colours.
func _condition(part: Dictionary) -> String:
	var share := _share(part)
	if share <= 0.0:
		return "gone"
	var wounds: Array = part["wounds"]
	if share < 0.4:
		return "bad"
	return "hurt" if share < 1.0 or not wounds.is_empty() else "well"


func _tint(part: Dictionary) -> Color:
	match _condition(part):
		"well":
			return Color("6f9a55")
		"hurt":
			return Color("d9a441")
		"bad":
			return Color("bf4a2e")
	return Color("5d5048")


func _wound_words(wound: String, what: String) -> String:
	var key := "health.wound.%s%s" % [wound, what]
	return Words.say(key) if Words.knows(key) else (wound.replace("_", " ").capitalize() if what.is_empty() else "")


# --- Summary -------------------------------------------------------------------------------------

func _build_summary() -> void:
	var bleeding: PackedStringArray = []
	var hurt := 0
	for part: Dictionary in _parts:
		if _condition(part) != "well":
			hurt += 1
		for wound: String in part["wounds"]:
			if SIGNS.get(wound, "") == "ui.bleed":
				bleeding.append(_name(part))
	var icon := "ui.tick"
	var tint := Look.LEAF
	var line := Words.say("health.all_well")
	var more := Words.say("health.all_well.more")
	if not bleeding.is_empty():
		icon = "ui.bleed"
		tint = Look.WAX
		line = Words.say("health.you_bleed")
		more = Words.say("health.you_bleed.more", {"parts": Words.say("health.and").join(bleeding)})
	elif hurt > 0:
		icon = "ui.pain"
		tint = Look.GOLD
		line = Words.say("health.you_hurt")
		more = Words.say("health.you_hurt.more")
	var lamp := PanelContainer.new()
	lamp.add_theme_stylebox_override("panel", Look.box(Look.CREAM, tint, 4, 26, 9))
	lamp.add_child(Icon.make(icon, 32))
	var words := Kit.column([Kit.label(line, Look.TITLE, Look.INK, "bold"), Kit.text(more, Look.BODY, Look.INK_SOFT)], 0)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", Look.box(Color(Look.CREAM, 0.7), Look.PARCHMENT_EDGE, 1, 3, 9))
	frame.add_child(Kit.row([lamp, words], 14))
	_summary.add_child(frame)


# --- The figure ----------------------------------------------------------------------------------

func _build_body() -> void:
	var figure := BodyFigure.new()
	figure.chosen.connect(_choose)
	for part: Dictionary in _parts:
		var id := str(part["id"])
		var icons: Array[String] = []
		var row := Kit.row([Kit.label(_name(part), Look.BODY, Look.INK, "bold"), Kit.spring()], 2)
		for wound: String in part["wounds"]:
			icons.append(SIGNS.get(wound, "ui.pain"))
			row.add_child(Icon.make(icons[-1], 20))
		var count := Kit.row([Kit.label(Words.say("health.condition." + _condition(part)), Look.SMALL, Look.INK_SOFT), Kit.spring(),
				Kit.label(_count(part), Look.SMALL, Look.INK)], 4)
		var card := CardButton.make(Kit.column([row, Kit.bar(_share(part), _tint(part), 9), count], 2), func() -> void: _choose(id), id == _chosen, 7)
		card.name = "part_" + id
		card.custom_minimum_size.x = BodyFigure.CARD
		figure.set_part(id, _tint(part), icons, card)
	figure.select(_chosen)
	_body.add_child(figure)


func _count(part: Dictionary) -> String:
	return Words.say("kit.have_of_need", {"have": Words.number(float(part["health"]), 0), "need": Words.number(float(part["most"]), 0)})


func _choose(id: String) -> void:
	_chosen = id
	refresh()


# --- The chosen part -----------------------------------------------------------------------------

func _build_detail() -> void:
	var part := _part(_chosen)
	if part.is_empty():
		return
	_detail.add_theme_constant_override("separation", 8)
	var title := Kit.label(_name(part), Look.TITLE, Look.INK, "bold")
	_detail.add_child(Kit.row([title, Kit.spring(), Kit.label(Words.say("health.points", {"count": _count(part)}), Look.BODY, Look.INK, "bold")]))
	_detail.add_child(Kit.bar(_share(part), _tint(part), 16))
	var armour := str(part["armour"])
	var worn := Words.say("health.no_armour") if armour.is_empty() else Words.say("health.armour", {"name": Words.name_of("item", armour)})
	_detail.add_child(Kit.text(worn, Look.BODY, Look.INK_SOFT))
	_detail.add_child(Kit.heading(Words.say("health.wounds")))
	var wounds: Array = part["wounds"]
	for wound: String in wounds:
		var words := Kit.column([Kit.label(_wound_words(wound, ""), Look.BODY, Look.INK, "bold"), Kit.text(_wound_words(wound, ".does"), Look.BODY, Look.INK_SOFT)], 0)
		words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_detail.add_child(Kit.row([Icon.make(SIGNS.get(wound, "ui.pain"), 36), words], 11))
	if wounds.is_empty():
		var fine := _condition(part) == "well"
		_detail.add_child(Kit.row([Icon.make("ui.tick" if fine else "ui.pain", 28), Kit.text(Words.say("health.no_wounds" if fine else "health.only_sore"))], 11))
	_detail.add_child(Kit.heading(Words.say("health.treatments")))
	var list: Array = part["treatments"].duplicate()
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _rank(a) > _rank(b))
	for t: Dictionary in list:
		_detail.add_child(_treatment(t))
	if list.is_empty():
		_detail.add_child(Kit.text(Words.say("health.nothing_needed" if _condition(part) == "well" else "health.nothing_helps"), Look.BODY, Look.INK_SOFT))


## Carried ones first, and among them those that end a wound.
func _rank(t: Dictionary) -> int:
	var cures: Array = t["cures"]
	return (2 if float(t["have"]) > 0.0 else 0) + (1 if not cures.is_empty() else 0)


func _treatment(t: Dictionary) -> Control:
	var item := str(t["item"])
	var have := float(t["have"])
	var lines: PackedStringArray = []
	for wound: String in t["cures"]:
		lines.append(Words.say("health.cures", {"wound": _wound_words(wound, ".inside")}))
	if float(t["heals"]) > 0.0:
		lines.append(Words.say("health.heals", {"n": Words.number(float(t["heals"]), 0)}))
	for wound: String in t["leaves"]:
		lines.append(Words.say("health.leaves", {"wound": _wound_words(wound, ".inside")}))
	var facts := Kit.row([Icon.make("ui.clock", 18), Kit.label(Words.say("health.takes", {"n": Words.number(float(t["seconds"]))}), Look.SMALL, Look.INK_SOFT),
			Kit.label("  "), Icon.make("ui.bag", 18), Kit.label(Words.say("health.carried" if have > 0.0 else "health.carried_none", {"n": Words.number(have, 0)}), Look.SMALL, Look.INK_SOFT)], 4)
	var words := Kit.column([Kit.label(Words.name_of("item", item), Look.BODY, Look.INK, "bold"), Kit.text(Words.say("health.space").join(lines)), facts], 1)
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var part := _chosen
	var use := Kit.button(Words.say("health.use"), func() -> void: wish({"do": "treat", "part": part, "item": item}), "Main")
	use.name = "use_" + item
	use.disabled = have < 1.0
	use.custom_minimum_size.x = 74
	use.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var picture := Icon.make("item." + item, 46)
	if have < 1.0:
		picture.modulate = Color(1, 1, 1, 0.5)
	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", Look.box(Color(Look.CREAM, 0.6 if have > 0.0 else 0.2), Look.PARCHMENT_EDGE, 1, 3, 8))
	card.add_child(Kit.row([picture, words, use], 11))
	card.tooltip_text = Words.text_of("item", item, "description")
	return card
