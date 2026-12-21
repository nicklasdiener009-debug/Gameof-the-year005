class_name BodyMark
extends PanelContainer
## Says where it hurts, and only when it does: the worst parts of the body with their wounds.

const SHOWN := 3

var _last: Array = []
var _list := VBoxContainer.new()


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", InkBox.make(Color(Look.OAK, 0.82), Color(Look.GOLD, 0.6), 1.0, 9))
	_list.add_theme_constant_override("separation", 3)
	add_child(_list)
	hide()


func show_body(parts: Array) -> void:
	if parts == _last:
		return
	_last = parts
	Kit.clear(_list)
	var hurt := parts.filter(func(p: Dictionary) -> bool: return p["health"] < p["most"] or not p["wounds"].is_empty())
	hurt.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["health"] / a["most"] < b["health"] / b["most"])
	visible = not hurt.is_empty()
	for p: Dictionary in hurt.slice(0, SHOWN):
		var words := Kit.label(Words.say("health.part." + str(p["id"])), Look.SMALL, Look.CREAM, "bold")
		words.custom_minimum_size.x = 74
		var share: float = p["health"] / p["most"]
		var bar := Kit.bar(share, Look.WAX if share < 0.4 else Look.GOLD, 9)
		bar.custom_minimum_size.x = 84
		var line := Kit.row([words, bar], 6)
		for wound: String in p["wounds"]:
			line.add_child(Icon.make(BodyFigure.SIGNS.get(wound, "ui.pain"), 22))
		_list.add_child(line)
	_list.add_child(Kit.label(Words.say("hud.health", {"key": Hud.key_of("health")}), Look.SMALL, Look.CREAM_SOFT))
	for c: Control in find_children("*", "Control", true, false):
		c.mouse_filter = MOUSE_FILTER_IGNORE
	reset_size()
