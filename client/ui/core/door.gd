class_name UiDoor
extends RefCounted
## Everything the screens know comes through one of these. The questions, wishes and answers
## are listed in crates/screens/README.md. To switch to the real client core, make a door
## that passes both calls on and give it to `UiRoot.door`. No screen changes.


## A question such as {"ask": "machine", "entity": 12}. The answer has "error" when it fails.
func ask(_question: Dictionary) -> Dictionary:
	return {"error": "no core"}


## A wish such as {"do": "set_speed", "entity": 12, "speed": 150}.
## Answers {"ok": true} or {"refused": "not_enough_items"}.
func send(_wish: Dictionary) -> Dictionary:
	return {"refused": "not_possible_here"}
