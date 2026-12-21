extends Node
## Measures whether walking looks smooth: goes over flat land, stairs and a hill, stops
## and jumps, and looks at the way of the camera from frame to frame.
##
##     godot --headless --fixed-fps 144 --path client res://game/smooth.tscn
##
## Run it with 37, 60 and 144 frames a second: the simulation always runs at 60.

var _wrong := 0
var _places: Array[Vector3] = []
var _seconds: Array[float] = []

@onready var _player: Node3D = $Main/Player
@onready var _hands: Node3D = $Main/Player/Hands


func _ready() -> void:
	if not Core.ready():
		push_error("The client core is missing")
		get_tree().quit(1)
		return
	# Before the walk, so that it measures what is on screen in this frame.
	Core.updated.connect(func(_frame: CoreFrame) -> void:
		_places.append(_player.camera.position)
		_seconds.append(get_process_delta_time()))
	_play()


func _play() -> void:
	# Stairs in front of me, 4 m up, and a floor behind them.
	_hands.hold("structure", "timber_stairs")
	_player.turn_by(0.0, -0.3)
	await _frames(0.3)
	Input.action_press("build_place")
	await _frames(0.1)
	Input.action_release("build_place")
	await _frames(0.1)
	_hands.hold("")
	await _frames(0.3)
	_expect(Core.things.size() == 1, "stairs stand")

	for motion: float in [0.0, 1.0]:
		Comfort.camera_motion = motion
		var title := "with camera movement" if motion > 0.0 else "without"
		# Sideways over flat land: starts and stops softly, and is even in between.
		_begin()
		Input.action_press("move_right")
		await _frames(1.2)
		Input.action_release("move_right")
		await _frames(0.6)
		var speeds := _speeds()
		var top := 0.0
		var jolt := 0.0
		for i in speeds.size():
			top = maxf(top, Vector2(speeds[i].x, speeds[i].z).length())
			if i > 0:
				jolt = maxf(jolt, (speeds[i] - speeds[i - 1]).length() / maxf(_seconds[i], 1.0 / 60.0))
		_expect(top < 5.4, "%s: never faster than walking (%.2f m/s)" % [title, top])
		_expect(jolt < 50.0, "%s: soft start and stop (%.0f m/s²)" % [title, jolt])
		var middle := speeds.slice(speeds.size() * 9 / 20, speeds.size() * 13 / 20)
		var apart := 0.0
		for v in middle:
			apart = maxf(apart, absf(v.x - 5.0))
		_expect(apart < 0.15 + 0.1 * motion, "%s: even steps from frame to frame (off by %.3f m/s)" % [title, apart])
		Input.action_press("move_left")
		await _frames(1.2)
		Input.action_release("move_left")
		await _frames(0.6)

	# Straight on over the stairs, down from them, and up the hill.
	Comfort.camera_motion = 0.0
	_begin()
	Input.action_press("move_forward")
	await _frames(1.6)
	var climb := _speeds()
	_expect(Core.frame.feet.y > 2.5, "up the stairs (%.1f m)" % Core.frame.feet.y)
	var bump := _bump(climb)
	_expect(bump < 50.0, "stairs feel like a slope (%.0f m/s²)" % bump)
	while Core.frame.feet.z > -13.0 or not Core.frame.on_ground:
		await get_tree().process_frame
	_begin()
	await _frames(3.0)
	_expect(Core.frame.feet.y > 3.0, "up the hill (%.1f m)" % Core.frame.feet.y)
	bump = _bump(_speeds())
	_expect(bump < 30.0, "no jolts on the hill (%.0f m/s²)" % bump)
	Input.action_release("move_forward")
	await _frames(0.6)

	print("smooth: %s" % ("all good" if _wrong == 0 else "%d wrong" % _wrong))
	get_tree().quit(1 if _wrong > 0 else 0)


func _begin() -> void:
	_places.clear()
	_seconds.clear()


## Speed of the camera from each frame to the next.
func _speeds() -> Array[Vector3]:
	var out: Array[Vector3] = []
	for i in range(1, _places.size()):
		out.append((_places[i] - _places[i - 1]) / _seconds[i])
	return out


## The sharpest change of speed up or down.
func _bump(speeds: Array[Vector3]) -> float:
	var most := 0.0
	for i in range(1, speeds.size()):
		most = maxf(most, absf(speeds[i].y - speeds[i - 1].y) / maxf(_seconds[i], 1.0 / 60.0))
	return most


func _frames(seconds: float) -> void:
	while seconds > 0.0:
		await get_tree().process_frame
		seconds -= get_process_delta_time()


func _expect(good: bool, what: String) -> void:
	print("%s %s" % ["ok   " if good else "WRONG", what])
	if not good:
		_wrong += 1
