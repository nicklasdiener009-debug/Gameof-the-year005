class_name UiRoot
extends CanvasLayer
## Screens, planner and help. Owner: UI. One screen is open at a time.
##
## `open("machine", 12)` and the like come from the player's side; the keys that open a
## screen are handled here. A new screen needs a line in SCREENS and nothing else.

## The mouse belongs to a screen (true) or to the player's eyes (false).
signal wants_mouse(wanted: bool)
## Something to build was chosen: "machine", "junction", "structure", "line" or "vehicle", and its id.
signal build_chosen(kind: String, id: String)

## Name, and action in project.godot that opens it; empty when only `open` does.
const SCREENS: Dictionary[String, Array] = {
	"build_menu": ["build_menu", preload("res://ui/screens/build_menu.gd")],
	"bag": ["bag", preload("res://ui/screens/bag.gd")],
	"planner": ["planner", preload("res://ui/screens/planner.gd")],
	"stage": ["stage", preload("res://ui/screens/stage.gd")],
	"health": ["health", preload("res://ui/screens/health.gd")],
	"notebook": ["help", preload("res://ui/screens/notebook.gd")],
	"settings": ["menu", preload("res://ui/screens/settings.gd")],
	"machine": ["", preload("res://ui/screens/machine.gd")],
	"chest": ["", preload("res://ui/screens/bag.gd")],
}

## Where everything comes from. Replace it before the first screen opens to use another core.
var door: UiDoor

var _screen: UiWindow
var _name := ""
var _shade := ColorRect.new()
var _hud := Hud.new()
var _tried := false


func _ready() -> void:
	SCREENS["settings"][1].fetch()
	add_child(_hud)
	_shade.color = Color(0.05, 0.04, 0.03, 0.45)
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shade.hide()
	add_child(_shade)
	# Later, so that whoever builds the scene can set another door first.
	_start_hud.call_deferred()


func _start_hud() -> void:
	if _have_door():
		_hud.start(door)


## `about` is the number of the machine or chest, where a screen needs one.
func open(screen: String, about: Variant = null) -> void:
	if not SCREENS.has(screen) or not _have_door():
		return
	close()
	var kind: GDScript = SCREENS[screen][1]
	_screen = kind.new()
	_screen.door = door
	_name = screen
	_screen.closed.connect(close)
	if _screen.has_signal("build_chosen"):
		_screen.connect("build_chosen", choose)
	_shade.show()
	_hud.hide()
	add_child(_screen)
	_screen.call("show_about", about)
	wants_mouse.emit(true)


func close() -> void:
	if _screen == null:
		return
	_screen.queue_free()
	_screen = null
	_name = ""
	_shade.hide()
	_hud.show()
	_hud.refresh()
	wants_mouse.emit(false)


## The things the number keys take in hand: a list of [kind, id], as in `build_chosen`.
func set_slots(slots: Array) -> void:
	_hud.hands().set_slots(slots)


## What the hands hold now; "" for nothing.
func set_held(kind: String, id: String) -> void:
	_hud.hands().set_held(kind, id)


## One line of help over the slots, by its key in ui/text; "" takes it away. `gaps` fills it in,
## and the names of keys fill themselves in: {k_build_rotate}. `bad` for what can't be done.
func set_hint(key: String, gaps: Dictionary = {}, bad: bool = false) -> void:
	_hud.hands().set_hint(key, gaps, bad)


## Something that takes a moment, 0 to 1; 0 hides it.
func set_progress(part: float) -> void:
	_hud.hands().set_progress(part)


## The player uses something built: opens its window, if it has one.
func use(entity: int) -> void:
	if not _have_door():
		return
	var thing := door.ask({"ask": "machine", "entity": entity})
	if not thing.has("error"):
		open("chest" if thing["kind"] == "storage" else "machine", entity)


func choose(kind: String, id: String) -> void:
	close()
	build_chosen.emit(kind, id)


func _have_door() -> bool:
	if door == null:
		if _tried:
			return false
		_tried = true
		var core := UiCoreDoor.new()
		var standin := UiStandinDoor.new()
		if core.start():
			door = core
		elif standin.start():
			door = standin
		else:
			push_warning("Screens need the client core or the stand-in: cargo build -p ff-screens")
			return false
	if Words.stages.is_empty():
		Words.start(door)
	return true


func _unhandled_input(event: InputEvent) -> void:
	if _screen and event.is_action_pressed("menu"):
		close()
		get_viewport().set_input_as_handled()
		return
	for screen: String in SCREENS:
		var action: String = SCREENS[screen][0]
		if action and event.is_action_pressed(action):
			if _name == screen:
				close()
			else:
				open(screen)
			get_viewport().set_input_as_handled()
			return
