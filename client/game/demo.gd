extends Node
## Plays the game by itself with the same keys a person has: walks, looks, builds, takes
## away. Used as a test (no screen, exit code 1 on a mistake) and to film clips.
##
##     godot --headless --fixed-fps 60 --path client res://game/demo.tscn
##     python3 client/tools/film.py res://game/demo.tscn out.mp4 --seconds 75
##
## With `-- --pictures=FOLDER` it draws only a few moments and saves those, which is quick.

const FULL_TURN := 2.6

var _wrong := 0
var _pictures := ""

@onready var _main: Node3D = $Main
@onready var _player: Node3D = $Main/Player
@onready var _hands: Node3D = $Main/Player/Hands


func _ready() -> void:
	if not Core.ready():
		push_error("The client core is missing")
		get_tree().quit(1)
		return
	for word in OS.get_cmdline_user_args():
		if word.begins_with("--pictures="):
			_pictures = word.trim_prefix("--pictures=")
			RenderingServer.render_loop_enabled = false
	_play()


func _play() -> void:
	_keys_are_right()
	await _wait(0.6)
	await _look_at(Vector3(6, 1, -14))

	# Two machines in a row, the second one turned.
	_hands.hold("machine", "hearth")
	await _look_at(Vector3(-6, 0, -9))
	await _click()
	await _look_at(Vector3(5, 0, -9))
	await _press("build_rotate")
	await _wait(0.4)
	await _click()
	_expect(_count("machine") == 2, "two machines stand")
	# Where I stand myself: refused.
	await _picture("1-machines")
	await _look_at(Vector3(0, 0, -2))
	await _click()
	await _picture("2-refused")
	await _wait(0.5)
	_expect(_count("machine") == 2, "nothing is built inside a player")

	# A belt from the exit of the first to the entrance of the second.
	_hands.hold("line", "belt_1")
	await _walk_to(Vector3(-1, 0, -5))
	await _look_at(_port(1, "out"))
	await _wait(0.3)
	await _click()
	await _walk_to(Vector3(0, 0, -15))
	await _look_at(_port(2, "in"))
	await _wait(0.5)
	await _picture("3-belt")
	await _click()
	await _wait(0.2)
	await _picture("4-belt-built")
	_expect(_count("line") == 1, "a belt joins them")
	await _wait(0.6)

	# Stairs and an upper floor, then up there and a jump down.
	await _walk_to(Vector3(12, 0, 2))
	_hands.hold("structure", "timber_stairs")
	await _press("build_rotate", 3)
	await _look_at(Vector3(12, 0, -4))
	await _click()
	_hands.hold("structure", "plank_floor")
	await _look_at(Vector3(12, 2, -4))
	await _wait(0.4)
	await _picture("5-floor")
	await _click()
	_hands.hold("")
	_expect(_count("structure") == 2, "stairs and a floor")
	await _look_at(Vector3(12, 4, -8))
	await _walk_to(Vector3(12, 0, -8))
	_expect(Core.frame.feet.y > 3.5, "the stairs lead up: %.2f" % Core.frame.feet.y)
	# The next floor joins the edge of this one.
	_hands.hold("structure", "plank_floor")
	await _look_at(Vector3(12, 4, -9.7))
	await _wait(0.4)
	await _picture("6-next-floor")
	await _click()
	_expect(_count("structure") == 3, "a second floor joins the first")
	_hands.hold("")
	await _look_at(Vector3(0, 0, -9))
	await _picture("7-from-above")
	await _wait(1.0)
	await _walk_to(Vector3(9.2, 0, -14), true)
	await _wait(0.6)

	# Up the hill, then back to take a machine away with its belt.
	await _walk_to(Vector3(0, 0, -30), true)
	_expect(Core.frame.feet.y > 4.0, "the hill goes up: %.2f" % Core.frame.feet.y)
	await _look_at(Vector3(2, 0, -8))
	await _wait(1.0)
	await _walk_to(Vector3(2, 0, -17), true)
	await _look_at(Vector3(5, 2, -9))
	Input.action_press("build_remove")
	await _wait(0.2)
	await _picture("8-take-away")
	await _wait(0.6)
	Input.action_release("build_remove")
	await _wait(0.8)
	_expect(_count("machine") == 1 and _count("line") == 0, "the machine and its belt are gone")

	print("demo: %s" % ("all good" if _wrong == 0 else "%d wrong" % _wrong))
	get_tree().quit(1 if _wrong > 0 else 0)


## Special keys have numbers nobody can read, and one was wrong for hours.
func _keys_are_right() -> void:
	for pair: Array in [["sprint", KEY_SHIFT], ["build_many", KEY_CTRL], ["dodge", KEY_ALT], ["menu", KEY_ESCAPE], ["bag", KEY_TAB]]:
		var key := InputEventKey.new()
		key.physical_keycode = pair[1]
		_expect(InputMap.event_is_action(key, pair[0]), "%s has its key" % pair[0])
	for wheel: Array in [[MOUSE_BUTTON_WHEEL_UP, "build_raise"], [MOUSE_BUTTON_WHEEL_DOWN, "build_lower"]]:
		var turn := InputEventMouseButton.new()
		turn.button_index = wheel[0]
		var does := InputMap.get_actions().filter(func(a: StringName) -> bool:
			return not a.begins_with("ui_") and InputMap.event_is_action(turn, a))
		_expect(does == [StringName(wheel[1] as String)], "the wheel does one thing: %s" % [does])


## Saves what is on screen now, when asked for pictures.
func _picture(title: String) -> void:
	if _pictures == "":
		return
	RenderingServer.render_loop_enabled = true
	for i in 3:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_pictures.path_join(title + ".png"))
	RenderingServer.render_loop_enabled = false


func _expect(good: bool, what: String) -> void:
	print("%s %s" % ["ok   " if good else "WRONG", what])
	if not good:
		_wrong += 1


func _count(kind: String) -> int:
	return Core.things.values().filter(func(t: Dictionary) -> bool: return t.kind == kind).size()


## Place of a belt port of something built.
func _port(entity: int, flow: String) -> Vector3:
	var thing := Core.things[entity]
	for port: Dictionary in thing.ports:
		if port.kind == "belt" and port.flow == flow:
			return Transform3D(Basis(Vector3.UP, thing.turn), thing.pos) * (port.pos as Vector3)
	return Vector3.ZERO


func _wait(seconds: float) -> void:
	while seconds > 0.0:
		await get_tree().process_frame
		seconds -= get_process_delta_time()


func _press(action: String, times := 1) -> void:
	for i in times:
		Input.action_press(action)
		await get_tree().process_frame
		await get_tree().process_frame
		Input.action_release(action)
		await _wait(0.06)


func _click() -> void:
	await _wait(0.25)
	await _press("build_place")
	await _wait(0.25)


func _turn_to(point: Vector3, delta: float, level := false) -> float:
	var d: Vector3 = point - _player.camera.global_position
	var yaw := atan2(-d.x, -d.z)
	var pitch := -0.05 if level else atan2(d.y, Vector2(d.x, d.z).length())
	var off := Vector2(wrapf(yaw - _player.yaw, -PI, PI), pitch - _player.pitch)
	# Quick at first and slower at the end, like a hand.
	var by := off * (1.0 - exp(-7.0 * delta))
	by = by.limit_length(FULL_TURN * delta)
	_player.turn_by(by.x, by.y)
	return off.length()


func _look_at(point: Vector3) -> void:
	for i in 600:
		await get_tree().process_frame
		if _turn_to(point, get_process_delta_time()) < 0.004:
			return


func _walk_to(point: Vector3, run := false) -> void:
	Input.action_press("move_forward")
	if run:
		Input.action_press("sprint")
	for i in 1200:
		await get_tree().process_frame
		_turn_to(point, get_process_delta_time(), true)
		var d := point - Core.frame.feet
		if Vector2(d.x, d.z).length() < 0.5:
			break
	Input.action_release("move_forward")
	Input.action_release("sprint")
	await _wait(0.15)
