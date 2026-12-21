extends Node3D
## Light, a floor of 1 m squares and a camera that flies: for test scenes only.
## Hold the right mouse button to look; W A S D, page up and page down to fly, shift is fast.
## When filming, the camera circles around `look_at_point` instead.

@export var look_at_point := Vector3(0, 1, 0)
@export var distance := 14.0
@export var height := 6.0
## Turns off the floor and light, for a scene that brings its own.
@export var bare := false

var _angle := 0.6
var _filming := false

@onready var _camera: Camera3D = $Camera


func _ready() -> void:
	_filming = Engine.get_write_movie_path() != ""
	if bare:
		$Floor.queue_free()
		$Sun.queue_free()
		$Sky.queue_free()
	_circle(0.0)


func _process(delta: float) -> void:
	if _filming:
		_circle(delta * 0.35)
		return
	var way := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var up := Input.get_axis("build_lower", "build_raise")
	var speed := 40.0 if Input.is_action_pressed("sprint") else 8.0
	_camera.position += (_camera.basis * Vector3(way.x, 0, way.y) + Vector3.UP * up) * speed * delta


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		_camera.rotation.y -= event.relative.x * 0.004
		_camera.rotation.x = clampf(_camera.rotation.x - event.relative.y * 0.004, -1.5, 1.5)


func _circle(by: float) -> void:
	_angle += by
	_camera.position = look_at_point + Vector3(sin(_angle) * distance, height, cos(_angle) * distance)
	_camera.look_at(look_at_point)
