extends Node3D
## Puts the areas together. Each area works in its own folder and scene; this file only
## connects them. An area never reaches into another one: they share `Core.frame`.

## The middle of the yard on the map.
const YARD := Vector3(1769.6, 114.0, -2040.0)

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
		var yard: Node3D = preload("res://yard/yard.tscn").instantiate()
		yard.position = YARD
		add_child(yard)
		if world.get("map_path") != null and FileAccess.file_exists(world.get("map_path")):
			# Nothing grows on the paving, and the grass is short where one builds.
			world.set("keep_clear", [Rect2(1755.6, -2056, 28.5, 29)] as Array[Rect2])
			world.set("short_grass", [Rect2(1737, -2064, 64, 58)] as Array[Rect2])
		else:
			var land: Node3D = preload("res://yard/waiting_land.gd").new()
			land.position = YARD
			add_child(land)
	# The world draws the land around my eyes.
	if "focus" in world:
		world.set("focus", player.get("camera"))
	var plain := preload("res://game/plain_view.tscn").instantiate()
	plain.set("land", place != "yard" and not "draws_land" in world)
	plain.set("things", not "draws_things" in factory)
	add_child(plain)

	var hands: Node = player.get("hands")
	var feel := preload("res://game/feel/feel.gd").new()
	add_child(feel)
	feel.knocked.connect(player.feel_knock)
	hands.ticked.connect(feel.tick)
	ui.connect("wants_mouse", func(wanted: bool) -> void: player.set("in_control", not wanted))
	ui.connect("build_chosen", hands.hold)
	hands.used.connect(func(entity: int) -> void: ui.call("use", entity))
	ui.call("set_slots", hands.BAR)
	hands.held_changed.connect(func(kind: String, id: String) -> void: ui.call("set_held", kind, id))
	hands.hinted.connect(func(key: String, gaps: Dictionary, bad: bool) -> void: ui.call("set_hint", key, gaps, bad))
	hands.progressed.connect(func(part: float) -> void: ui.call("set_progress", part))
