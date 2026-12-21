extends Node3D
## Draws land, sky and weather. Owner: world and terrain.


func _ready() -> void:
	Core.updated.connect(_on_frame)


func _on_frame(_frame: CoreFrame) -> void:
	pass
