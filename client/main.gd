extends Node3D
## Puts the areas together. Each area works in its own folder and scene; this file only
## holds the list. An area never reaches into another one: they share `Core.frame`.


func _ready() -> void:
	# The world draws the land around my eyes.
	if "focus" in $World:
		$World.set("focus", $Player/Camera)
