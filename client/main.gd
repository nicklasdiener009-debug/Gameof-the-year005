extends Node3D
## Puts the areas together. Each area works in its own folder and scene; this file only
## connects them. An area never reaches into another one: they share `Core.frame`.

@onready var world: Node = $World
@onready var factory: Node = $Factory
@onready var player: Node3D = $Player
@onready var ui: Node = $Ui


func _ready() -> void:
	# The world draws the land around my eyes.
	if "focus" in world:
		world.set("focus", player.get("camera"))
	var plain := preload("res://game/plain_view.tscn").instantiate()
	plain.set("land", not "draws_land" in world)
	plain.set("things", not "draws_things" in factory)
	add_child(plain)

	var hands: Node = player.get("hands")
	ui.connect("wants_mouse", func(wanted: bool) -> void: player.set("in_control", not wanted))
	ui.connect("build_chosen", hands.hold)
	hands.used.connect(func(entity: int) -> void: ui.call("open", "machine", entity))
