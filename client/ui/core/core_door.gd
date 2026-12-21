class_name UiCoreDoor
extends UiDoor
## The screens on the running game: passes everything on to `Core`.


## False when no world is open, for example while trying a screen by itself.
func start() -> bool:
	return Core.has_method("ask") and Core.ready()


func ask(question: Dictionary) -> Dictionary:
	return Core.ask(question)


func send(wish: Dictionary) -> Dictionary:
	return Core.wish(wish)
