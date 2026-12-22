extends Node3D
## Draws machines, belts and the goods on them, from what `Core` says is built.
## Owner: rendering and performance.

const KIT := "res://factory/kit"
## What runs through the yard until the client core reports the real goods. Then this goes.
const MAKES := {"mine_head_1": "iron_ore", "hearth": "iron_bar", "shaping_bench": "iron_strap"}
const BELT_SPEED := 0.8
const GROUND := 114.0

# The node from rust/node, or null when the library or the models are not there.
var _drawing: Node3D
var _models := PackedStringArray()
## Entity to the number that the drawing gave it.
var _machines: Dictionary[int, int] = {}
var _belts: Dictionary[int, int] = {}
var _shafts: Dictionary[int, int] = {}


func _ready() -> void:
	if not ClassDB.class_exists("FactoryDrawing") or not FileAccess.file_exists(KIT + "/hearth.glb"):
		return
	_drawing = ClassDB.instantiate("FactoryDrawing")
	_drawing.set("ground", GROUND)
	add_child(_drawing)
	var wrong: String = _drawing.call("load_models", KIT)
	if wrong != "":
		push_warning(wrong)
		_drawing.queue_free()
		_drawing = null
		return
	_models = _drawing.call("names")
	for id in _models:
		Shapes.real[id] = _drawing.call("mesh", id)
	Core.updated.connect(_on_frame)


## True for what has a finished model. The rest is drawn as a plain shape.
func draws(thing: Dictionary) -> bool:
	if thing.kind == "line":
		return _drawing != null and thing.carries in ["belt", "shaft"]
	return thing.id in _models


func _on_frame(frame: CoreFrame) -> void:
	var changed := false
	for entity in frame.gone:
		changed = _take_away(entity) or changed
	for thing in frame.built:
		if draws(thing):
			_add(thing)
			changed = true
	if not changed:
		return
	_drawing.call("build")
	var after := Settling.lands_after(frame)
	for entity in after:
		if _machines.has(entity):
			_drawing.call("settle", _machines[entity], after[entity] - Settling.FALL)


func _add(thing: Dictionary) -> void:
	var entity: int = thing.entity
	if thing.kind != "line":
		_machines[entity] = _drawing.call("machine", thing.id, thing.pos, thing.turn)
		return
	var points: PackedVector3Array = thing.points
	if thing.carries == "shaft":
		_shafts[entity] = _drawing.call("shaft", points[0], points[points.size() - 1])
		return
	var from: Dictionary = Core.things.get(thing.from, {})
	var item: String = MAKES.get(from.get("id", ""), "")
	if not "item_" + item in _models:
		item = "iron_ore"
	# A machine without a model can't hand anything over, so its belt is simply full.
	var full := 0.0 if from.get("id", "") in _models else 1.1
	_belts[entity] = _drawing.call("belt", points, BELT_SPEED, item, full)


func _take_away(entity: int) -> bool:
	if _machines.has(entity):
		_drawing.call("lift", _machines[entity])
		_machines.erase(entity)
	elif _belts.has(entity):
		_drawing.call("remove_belt", _belts[entity])
		_belts.erase(entity)
	elif _shafts.has(entity):
		_drawing.call("remove_shaft", _shafts[entity])
		_shafts.erase(entity)
	else:
		return false
	return true
