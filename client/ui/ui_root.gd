extends CanvasLayer
## Screens, planner and help. Owner: UI. An empty stand-in until the real one lands.

## The mouse belongs to a screen (true) or to the player's eyes (false).
signal wants_mouse(wanted: bool)
## Something to build was chosen: "machine", "junction", "structure" or "line", and its id.
signal build_chosen(kind: String, id: String)


func open(_screen: String, _about: Variant = null) -> void:
	wants_mouse.emit(true)


func close() -> void:
	wants_mouse.emit(false)


## So that both signals count as used until the build screen exists.
func choose(kind: String, id: String) -> void:
	build_chosen.emit(kind, id)
