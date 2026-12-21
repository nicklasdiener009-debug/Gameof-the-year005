extends Node
## Uses the menus in the running game, with its own bag and machines: chooses in the build
## menu, builds, opens windows, moves goods. A test (exit code 1 on a mistake), and with
## `-- --pictures=FOLDER` it saves what it sees, with `--yard` in the forge yard.
##
##     godot --headless --fixed-fps 60 --path client res://ui/tools/yard_play.tscn

var _wrong := 0
var _pictures := ""

@onready var _ui: UiRoot = $Main/Ui
@onready var _player: Node3D = $Main/Player


## The yard has to be made first (client/yard/README.md), so tests use the bare land.
func _enter_tree() -> void:
	if "--yard" in OS.get_cmdline_user_args():
		$Main.set("place", "yard")


func _ready() -> void:
	if not Core.ready():
		push_error("The client core is missing")
		get_tree().quit(1)
		return
	for word in OS.get_cmdline_user_args():
		if word.begins_with("--pictures="):
			_pictures = word.trim_prefix("--pictures=")
			# Drawing only the moments that count is much quicker.
			RenderingServer.render_loop_enabled = false
	_play()


func _play() -> void:
	await _wait(0.8)
	await _picture("1-display")
	if "--yard" in OS.get_cmdline_user_args():
		# A few steps back, so that there is free ground in front of the forge.
		Input.action_press("move_back")
		await _wait(2.4)
		Input.action_release("move_back")

	# The bench out of the build menu, then on the ground.
	_ui.open("build_menu")
	await _wait(0.2)
	await _picture("2-build-menu")
	_ui.choose("machine", "joiner_bench")
	var before := _carried("plank")
	await _build(Vector2(-0.12, -0.16))
	_expect(_count("joiner_bench") == 1, "the joiner's bench stands")
	_expect(_carried("plank") < before, "it was paid from the bag the menus show")
	var tasks: Array = Core.ask({"ask": "lesson"})["tasks"]
	_expect(tasks[0]["parts"][0]["have"] == 1.0, "the lesson has seen it")

	if _wrong > 0:
		get_tree().quit(1)
		return

	# Its window: a recipe and another speed.
	var bench := _entity("joiner_bench")
	_ui.use(bench)
	_expect(Core.wish({"do": "set_recipe", "entity": bench, "recipe": "cog_wheel"}).has("ok"), "it takes a recipe")
	_expect(Core.wish({"do": "set_speed", "entity": bench, "speed": 120}).has("ok"), "it takes a speed")
	_ui.use(bench)
	await _wait(0.2)
	var about := Core.ask({"ask": "machine", "entity": bench})
	_expect(about["work"] == "cog_wheel" and about["speed"] == 120.0, "the window shows both")
	await _picture("4-machine")
	_ui.close()

	# A chest: goods go in, and come back when it is taken away.
	_ui.choose("machine", "chest")
	await _build(Vector2(1.0, -0.24))
	var chest := _entity("chest")
	_expect(chest != 0, "a chest stands")
	before = _carried("plank")
	Core.wish({"do": "put", "entity": chest, "item": "plank", "amount": 80})
	_expect(_carried("plank") == before - 80, "planks left the bag")
	_ui.use(chest)
	await _wait(0.2)
	await _picture("5-chest")
	_ui.close()
	_player.hands.hold("remove")
	await _wait(0.2)
	Input.action_press("build_place")
	await _wait(0.8)
	Input.action_release("build_place")
	await _wait(0.2)
	_expect(_entity("chest") == 0, "the chest is gone")
	_expect(_carried("plank") >= before, "what lay in it is back in the bag")
	_player.hands.hold("")
	await _wait(0.2)

	# The settings change how I look around at once.
	var view := Comfort.view
	_ui.open("settings")
	var slider: HSlider = _ui.find_child("view", true, false)
	slider.value = view + 8.0
	await _wait(0.1)
	_expect(is_equal_approx(_player.camera.fov, view + 8.0), "the view is wider")
	slider.value = view
	_ui.close()

	print("yard play: %s" % ("all good" if _wrong == 0 else "%d wrong" % _wrong))
	get_tree().quit(1 if _wrong > 0 else 0)


## Looks somewhere, waits for the ghost and clicks.
func _build(look: Vector2) -> void:
	_player.turn_by(look.x - float(_player.yaw), look.y - float(_player.pitch))
	await _wait(0.6)
	await _picture("3-in-hand")
	Input.action_press("build_place")
	await _wait(0.1)
	Input.action_release("build_place")
	await _wait(0.2)
	_player.hands.hold("")


func _picture(title: String) -> void:
	if _pictures == "":
		return
	RenderingServer.render_loop_enabled = true
	for i in 2:
		await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_pictures.path_join(title + ".png"))
	RenderingServer.render_loop_enabled = false
	# Back to the start of a frame: a key pressed after drawing is not seen as a new press.
	await get_tree().process_frame


func _expect(good: bool, what: String) -> void:
	print("%s %s" % ["ok   " if good else "WRONG", what])
	if not good:
		_wrong += 1


func _entity(machine: String) -> int:
	for entity: int in Core.things:
		if Core.things[entity]["id"] == machine:
			return entity
	return 0


func _count(machine: String) -> int:
	return Core.things.values().filter(func(t: Dictionary) -> bool: return t["id"] == machine).size()


func _carried(item: String) -> int:
	var n := 0
	for s: Dictionary in Core.ask({"ask": "bag"})["stacks"]:
		if s["item"] == item:
			n += int(s["amount"])
	return n


func _wait(seconds: float) -> void:
	# Never less than three frames, so that a click is seen at any frame rate.
	var frames := 0
	while seconds > 0.0 or frames < 3:
		await get_tree().process_frame
		seconds -= get_process_delta_time()
		frames += 1
