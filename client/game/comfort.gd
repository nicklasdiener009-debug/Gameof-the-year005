class_name Comfort
## How the player likes to look around. Kept on this computer; the settings screen
## changes these and calls `keep()`.

const FILE := "user://controls.cfg"

## Movement of the camera while walking: 0 off, 1 full.
static var camera_motion := 1.0
## Turn in radians for each point the mouse moves.
static var mouse_speed := 0.0022
static var mouse_upside_down := false
## Width of the view in degrees, from top to bottom.
static var view := 78.0


static func fetch() -> void:
	var file := ConfigFile.new()
	if file.load(FILE) != OK:
		return
	camera_motion = clampf(float(file.get_value("look", "camera_motion", camera_motion)), 0.0, 1.0)
	mouse_speed = clampf(float(file.get_value("look", "mouse_speed", mouse_speed)), 0.0002, 0.02)
	mouse_upside_down = bool(file.get_value("look", "mouse_upside_down", mouse_upside_down))
	view = clampf(float(file.get_value("look", "view", view)), 50.0, 100.0)


static func keep() -> void:
	var file := ConfigFile.new()
	file.load(FILE)
	file.set_value("look", "camera_motion", camera_motion)
	file.set_value("look", "mouse_speed", mouse_speed)
	file.set_value("look", "mouse_upside_down", mouse_upside_down)
	file.set_value("look", "view", view)
	file.save(FILE)
