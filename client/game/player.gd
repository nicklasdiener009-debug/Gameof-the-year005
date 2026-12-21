extends Node3D
## My own eyes and hands: turns keys and mouse into wishes.

const EYES := 1.66

## False while a screen has the mouse. Then the body stands still.
var in_control := true:
	set(value):
		in_control = value
		if not _filming:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if value else Input.MOUSE_MODE_VISIBLE

var yaw := 0.0
var pitch := 0.0

var _filming := false
var _eyes := Eyes.new()

@onready var camera: Camera3D = $Camera
@onready var hands: Node3D = $Hands
@onready var arms: Node3D = $Camera/Arms


func _ready() -> void:
	_filming = Engine.get_write_movie_path() != "" or DisplayServer.get_name() == "headless"
	if not _filming:
		Comfort.fetch()
	in_control = true
	hands.struck.connect(arms.strike)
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
		var by := -motion.relative * Comfort.mouse_speed
		turn_by(by.x, -by.y if Comfort.mouse_upside_down else by.y)
	if event.is_action_pressed("camera_motion"):
		Comfort.camera_motion = 0.0 if Comfort.camera_motion > 0.0 else 1.0
		if not _filming:
			Comfort.keep()
		hands.call("say", "Camera movement on" if Comfort.camera_motion > 0.0 else "Camera movement off")


func turn_by(sideways: float, up: float) -> void:
	yaw = wrapf(yaw + sideways, -PI, PI)
	pitch = clampf(pitch + up, -1.55, 1.55)


## Something heavy landed close by.
func feel_knock(strength: float) -> void:
	_eyes.knock(strength)


func _on_frame(frame: CoreFrame) -> void:
	var delta := get_process_delta_time()
	var way := Vector2.ZERO
	if in_control:
		way = Input.get_vector("move_left", "move_right", "move_back", "move_forward")
	Core.walk(way.x, way.y, yaw, in_control and Input.is_action_pressed("jump"),
			in_control and Input.is_action_pressed("sprint"))

	var ahead := Basis(Vector3.UP, yaw)
	_eyes.motion = Comfort.camera_motion
	_eyes.follow(frame.feet, frame.velocity, frame.on_ground, frame.velocity.dot(ahead.x), delta)
	var place := Vector3(frame.feet.x, _eyes.height + EYES + _eyes.sway.y, frame.feet.z)
	camera.position = place + ahead.x * _eyes.sway.x
	camera.rotation = Vector3(pitch - _eyes.jolt, yaw, _eyes.tilt)
	camera.fov = Comfort.view + 6.0 * _eyes.haste
	hands.call("follow", camera, in_control)
	arms.follow(hands.kind, hands.working(), _eyes.sway, delta)
