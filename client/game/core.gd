extends Node
## The only door between the engine and the game. Autoload `Core`.
##
## Areas read `Core.frame` and send wishes with `Core.send`. Nothing here or anywhere
## else in client/ decides what is allowed, what it costs or how fast something goes.
## Later the calls below go to the client core; what the areas see stays the same.

## A new frame is ready. Runs before every area's `_process`.
signal updated(frame: CoreFrame)

var frame := CoreFrame.new()


func _ready() -> void:
	process_priority = -100


func _process(_delta: float) -> void:
	updated.emit(frame)


## Queues a wish of the player, for example {"do": "remove", "entity": 12}.
## The answer comes as an event in a later frame.
func send(_wish: Dictionary) -> void:
	pass
