extends Node3D
## Puts the areas together. Each area works in its own folder and scene; this file only
## connects them. An area never reaches into another one: they share `Core.frame`.

## "yard", or "test" for the bare land that tests use.
@export var place := "yard"

@onready var world: Node = $World
@onready var factory: Node = $Factory
@onready var player: Node3D = $Player
@onready var ui: Node = $Ui


func _enter_tree() -> void:
	Core.open(place)


func _ready() -> void:
	if place == "yard":
		add_child(preload("res://yard/yard.tscn").instantiate())
		if not "draws_land" in world:
			add_child(preload("res://yard/waiting_land.gd").new())
	# The world draws the land around my eyes.
	if "focus" in world:
		world.set("focus", player.get("camera"))
	var plain := preload("res://game/plain_view.tscn").instantiate()
	plain.set("land", place != "yard" and not "draws_land" in world)
	plain.set("things", not "draws_things" in factory)
	add_child(plain)

	var hands: Node = player.get("hands")
	ui.connect("wants_mouse", func(wanted: bool) -> void: player.set("in_control", not wanted))
	ui.connect("build_chosen", hands.hold)
	hands.used.connect(func(entity: int) -> void: ui.call("use", entity))
	ui.call("set_slots", hands.BAR)
	hands.held_changed.connect(func(kind: String, id: String) -> void: ui.call("set_held", kind, id))
	hands.hinted.connect(func(key: String, gaps: Dictionary, bad: bool) -> void: ui.call("set_hint", key, gaps, bad))
	hands.progressed.connect(func(part: float) -> void: ui.call("set_progress", part))
