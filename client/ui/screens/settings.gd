extends UiWindow
## How the player likes to look around, and which key does what. The values belong to `Comfort`;
## they take effect while the slider moves and are kept when the page closes.

const FILE := Comfort.FILE
## One hundred percent of the mouse slider.
const MOUSE := 0.0022

## Headline in ui/text, and the actions of project.godot under it.
const KEYS: Dictionary[String, Array] = {
	"walk": ["move_forward", "move_left", "move_back", "move_right", "jump", "sprint", "camera_motion"],
	"build": [
		"build_menu", "build_place", "build_cancel", "build_rotate", "build_grid", "build_lock", "build_raise",
		"build_lower", "build_pick", "build_remove", "build_many",
	],
	"open": ["interact", "bag", "planner", "stage", "health", "help", "menu"],
}


## Tests and films use the values of the game, and leave those of the player alone.
static func _mine() -> bool:
	return DisplayServer.get_name() != "headless" and Engine.get_write_movie_path().is_empty()


## Takes up what was kept the last time.
static func fetch() -> void:
	if not _mine():
		return
	var file := ConfigFile.new()
	if file.load(FILE) == OK:
		PlanSheet.calm = bool(file.get_value("ui", "calm_drawing", PlanSheet.calm))


static func keep() -> void:
	if not _mine():
		return
	Comfort.keep()
	var file := ConfigFile.new()
	file.load(FILE)
	file.set_value("ui", "calm_drawing", PlanSheet.calm)
	file.save(FILE)


func show_about(_about: Variant) -> void:
	setup(Words.say("settings.title"), "ui.planner", Vector2(960, 620))

	var left := Kit.column([Kit.heading(Words.say("settings.look"))], 10)
	left.custom_minimum_size.x = 400
	left.add_child(_slider("view", 50.0, 100.0, 1.0, Comfort.view, "settings.degrees", func(to: float) -> void: Comfort.view = to))
	left.add_child(_slider("mouse", 20.0, 400.0, 5.0, 100.0 * Comfort.mouse_speed / MOUSE, "settings.percent",
		func(to: float) -> void: Comfort.mouse_speed = to / 100.0 * MOUSE))
	left.add_child(_box("upside_down", Comfort.mouse_upside_down, func(on: bool) -> void: Comfort.mouse_upside_down = on))
	left.add_child(Kit.heading(Words.say("settings.calm")))
	left.add_child(_slider("camera", 0.0, 100.0, 5.0, 100.0 * Comfort.camera_motion, "settings.percent",
		func(to: float) -> void: Comfort.camera_motion = to / 100.0))
	left.add_child(_box("calm_drawing", PlanSheet.calm, func(on: bool) -> void: PlanSheet.calm = on))
	left.add_child(Kit.spring())
	left.add_child(Kit.button(Words.say("settings.leave"), _leave))

	var right := VBoxContainer.new()
	right.add_theme_constant_override("separation", 3)
	for group: String in KEYS:
		right.add_child(Kit.heading(Words.say("settings.keys_" + group)))
		for action: String in KEYS[group]:
			right.add_child(_key(action))
	var scroll := Kit.scroll(right)
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var fold := ColorRect.new()
	fold.color = Color(Look.INK_SOFT, 0.35)
	fold.custom_minimum_size.x = 1
	sheet.add_child(Kit.row([left, fold, scroll], 24))


func _exit_tree() -> void:
	keep()


func _leave() -> void:
	get_tree().quit()


func _slider(what: String, low: float, high: float, step: float, now: float, unit: String, change: Callable) -> Control:
	var value := Kit.label(Words.say(unit, {"n": Words.number(now, 0)}), Look.BODY, Look.INK, "bold")
	var words := Kit.label(Words.say("settings." + what))
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var slider := HSlider.new()
	slider.name = what
	slider.min_value = low
	slider.max_value = high
	slider.step = step
	slider.value = now
	slider.custom_minimum_size.y = 24
	slider.value_changed.connect(func(to: float) -> void:
		value.text = Words.say(unit, {"n": Words.number(to, 0)})
		change.call(to))
	return Kit.column([Kit.row([words, value]), slider], 2)


func _box(what: String, now: bool, change: Callable) -> CheckBox:
	var box := CheckBox.new()
	box.text = Words.say("settings." + what)
	box.button_pressed = now
	box.toggled.connect(change)
	return box


func _key(action: String) -> Control:
	var words := Kit.label(Words.say("settings.key." + action))
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var names: Array[String] = []
	var key := Hud.key_of(action)
	if key:
		names.append(key)
	for e in InputMap.action_get_events(action):
		if e is InputEventMouseButton:
			names.append(Words.say("settings.mouse_%d" % (e as InputEventMouseButton).button_index))
	return Kit.row([words, Kit.label(" / ".join(names), Look.BODY, Look.INK, "bold")])
