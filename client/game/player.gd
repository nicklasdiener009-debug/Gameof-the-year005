extends Node3D
## My own eyes and hands: turns keys and mouse into wishes.

const LOOK := 0.0022
const EYES := 1.65

## False while a screen has the mouse. Then the body stands still.
var in_control := true:
	set(value):
		in_control = value
		if not _filming:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if value else Input.MOUSE_MODE_VISIBLE

var yaw := 0.0
var pitch := 0.0

var _filming := false
var _height := 0.0
var _bob := 0.0

@onready var camera: Camera3D = $Camera
@onready var hands: Node3D = $Hands


func _ready() -> void:
	_filming = Engine.get_write_movie_path() != "" or DisplayServer.get_name() == "headless"
	in_control = true
	Core.updated.connect(_on_frame)


func _unhandled_input(event: InputEvent) -> void:
	if not in_control:
		return
	# Without a menu yet, Esc lets the mouse go and a click takes it back.
	if event.is_action_pressed("menu") and not _filming:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.is_pressed() and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE and not _filming:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		hands.call("wait_for_release")
	var motion := event as InputEventMouseMotion
	if motion != null and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		turn_by(-motion.relative.x * LOOK, -motion.relative.y * LOOK)


func turn_by(sideways: float, up: float) -> void:
	yaw = wrapf(yaw + sideways, -PI, PI)
	pitch = clampf(pitch + up, -1.55, 1.55)


func _on_frame(frame: CoreFrame) -> void:
	var delta := get_process_delta_time()
	var way := Vector2.ZERO
	if in_control:
		way = Input.get_vector("move_left", "move_right", "move_back", "move_forward")
	Core.walk(way.x, way.y, yaw, in_control and Input.is_action_pressed("jump"),
			in_control and Input.is_action_pressed("sprint"))

	# Steps of stairs come at once; the eyes follow smoothly, but not in a jump or fall.
	if frame.on_ground and absf(frame.feet.y - _height) < 1.0:
		_height = lerpf(_height, frame.feet.y, 1.0 - exp(-18.0 * delta))
	else:
		_height = frame.feet.y
	var speed := Vector2(frame.velocity.x, frame.velocity.z).length()
	_bob = fmod(_bob + speed * delta * 1.7, TAU) if frame.on_ground else _bob
	var sway := sin(_bob * 2.0) * 0.022 * minf(speed / 5.0, 1.0)
	camera.position = Vector3(frame.feet.x, _height + EYES + sway, frame.feet.z)
	camera.rotation = Vector3(pitch, yaw, 0.0)
	var wide := 84.0 if speed > 6.0 else 78.0
	camera.fov = lerpf(camera.fov, wide, 1.0 - exp(-8.0 * delta))
	hands.call("follow", camera, in_control)
