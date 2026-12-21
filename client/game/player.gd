extends Node3D
## My own eyes and hands.

@onready var camera: Camera3D = $Camera


func _process(_delta: float) -> void:
	camera.position = Core.frame.eye
