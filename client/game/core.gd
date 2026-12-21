extends Node
## The only door between the engine and the game. Autoload `Core`.
##
## Areas read `Core.frame` and send wishes. Nothing here or anywhere else in client/
## decides what is allowed, what it costs or how fast something goes.

## A new frame is ready. Runs before every area's `_process`.
signal updated(frame: CoreFrame)

var frame := CoreFrame.new()
## Everything built around me, by entity: the sum of all `built` and `gone`.
var things: Dictionary[int, Dictionary] = {}

# The library in client/link/, or null when it has not been built. Then the project still
# opens and shows an empty land, so that other areas don't need Rust to try their scenes.
var _link: RefCounted


func _ready() -> void:
	process_priority = -100
	if not ClassDB.class_exists("Link"):
		push_warning("No client core: run python3 client/tools/build.py. The world stays empty.")
		return
	_link = ClassDB.instantiate("Link")
	var problem: String = _link.call("open")
	if problem != "":
		push_error(problem)
		_link = null


func _process(delta: float) -> void:
	if _link != null:
		var now: Dictionary = _link.call("update", delta)
		for field: String in now:
			if frame.get(field) is Array:
				(frame.get(field) as Array).assign(now[field])
			else:
				frame.set(field, now[field])
		for thing in frame.built:
			things[thing.entity] = thing
		for entity in frame.gone:
			things.erase(entity)
	updated.emit(frame)


func ready() -> bool:
	return _link != null


## What I hold down now. `turn` is where I look: rotation around y.
func walk(right: float, forward: float, turn: float, jump: bool, sprint: bool) -> void:
	if _link != null:
		_link.call("walk", right, forward, Space.to_turn(turn), jump, sprint)


## Takes something in hand to build: kind "machine", "junction", "structure" or "line" with
## its id, "remove", or "" for empty hands. False when it doesn't exist.
func hold(kind: String, id := "") -> bool:
	return _link != null and _link.call("hold", kind, id)


func rotate_held(quarters: int) -> void:
	if _link != null:
		_link.call("rotate", quarters)


func raise_held(steps: int) -> void:
	if _link != null:
		_link.call("raise", steps)


## Switches between the normal and the fine grid. True when it is fine now.
func toggle_fine() -> bool:
	return _link != null and _link.call("toggle_fine")


## One step back while building. False when the hands are empty now.
func back() -> bool:
	return _link != null and _link.call("back")


## What I look at: {entity (0 for none), point, distance, ghost}. The ghost is what a click
## would do now: like a thing in `CoreFrame.built`, or {kind: "mark", entity}, plus
## {ok, why, cost, final}. `final` is false when a click only adds a point to a line.
func look(eye: Vector3, direction: Vector3) -> Dictionary:
	return {} if _link == null else _link.call("look", eye, direction)


## Does what the ghost shows.
func click() -> void:
	if _link != null:
		_link.call("click")


## Everything that can be built: {kind, id, stage, size, cost}.
func catalogue() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if _link != null:
		out.assign(_link.call("catalogue"))
	return out


## Kind and id of something built, to take the same in hand.
func thing(entity: int) -> Dictionary:
	return {} if _link == null else _link.call("thing", entity)


func bag() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if _link != null:
		out.assign(_link.call("bag"))
	return out


## Heights of a square of land, row by row to the south. For the test ground only.
func heights(corner: Vector2, spacing: float, side: int) -> PackedFloat32Array:
	return PackedFloat32Array() if _link == null else _link.call("heights", corner, spacing, side)
