class_name Section
extends VBoxContainer
## A piece of a screen that is built again only when what it shows has changed. So a button is not
## pulled away under the pointer, and the keyboard stays where it was.

var _seen := ""


func show_new(about: Variant, build: Callable) -> void:
	var now := JSON.stringify(about)
	if now == _seen:
		return
	_seen = now
	var focus := get_viewport().gui_get_focus_owner()
	var at := String(focus.name) if focus and is_ancestor_of(focus) else ""
	Kit.clear(self)
	build.call()
	if at.is_empty():
		return
	var again := find_child(at, true, false) as Control
	if again:
		again.grab_focus()
