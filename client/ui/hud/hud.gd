class_name Hud
extends Control
## What stays in sight during play: the lesson of now, what the hands hold, and wounds.
## Quiet on purpose: nothing shows unless it is of use at this moment.

## Seconds between two looks at the core.
const PACE := 0.5

var door: UiDoor

var _leaf := LessonLeaf.new()
var _hands := HandBar.new()
var _body := BodyMark.new()


func _init() -> void:
	theme = Look.theme()
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	add_child(_leaf)
	add_child(_hands)
	add_child(_body)
	_leaf.set_anchors_and_offsets_preset(PRESET_TOP_RIGHT)
	_leaf.grow_horizontal = GROW_DIRECTION_BEGIN
	_leaf.offset_right = -16
	_leaf.offset_top = 16
	_hands.set_anchors_and_offsets_preset(PRESET_CENTER_BOTTOM)
	_hands.grow_horizontal = GROW_DIRECTION_BOTH
	_hands.grow_vertical = GROW_DIRECTION_BEGIN
	_hands.offset_bottom = -12
	_body.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	_body.grow_vertical = GROW_DIRECTION_BEGIN
	_body.offset_left = 16
	_body.offset_bottom = -16


## Begins to look at the core.
func start(new_door: UiDoor) -> void:
	door = new_door
	var clock := Timer.new()
	clock.wait_time = PACE
	clock.autostart = true
	clock.timeout.connect(refresh)
	add_child(clock)
	refresh()


func refresh() -> void:
	if door == null or not visible:
		return
	_leaf.show_lesson(door.ask({"ask": "lesson"}))
	_body.show_body(door.ask({"ask": "body"}).get("parts", []))


## See `UiRoot.set_slots`, `set_held` and `set_hint`.
func hands() -> HandBar:
	return _hands


## The name on the key of an action, as printed on this player's keyboard.
static func key_of(action: String) -> String:
	for e in InputMap.action_get_events(action):
		if e is InputEventKey:
			var k: InputEventKey = e
			var code := k.keycode
			if code == KEY_NONE:
				code = k.physical_keycode
				# Letters lie elsewhere on other keyboards; Shift, F1 and the like don't.
				if code & KEY_SPECIAL == 0 and DisplayServer.get_name() != "headless":
					code = DisplayServer.keyboard_get_keycode_from_physical(k.physical_keycode)
			if code != KEY_NONE:
				return OS.get_keycode_string(code)
	return ""
