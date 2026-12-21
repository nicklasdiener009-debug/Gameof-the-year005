extends Node3D
## Draws machines, belts and the goods on them. Owner: rendering and performance.


func _ready() -> void:
	Core.updated.connect(_on_frame)


func _on_frame(_frame: CoreFrame) -> void:
	pass
