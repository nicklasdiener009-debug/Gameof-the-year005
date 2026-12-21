extends Node
## Opens a screen with the stand-in and saves a picture. Used by ui/tools/shot.sh.
## Words after --: screen (or hud), what it is about (or -), file, then steps such as click=Text,
## slots=machine:hearth,line:belt_1, hint=Words,
## tip=Text (pointer over it), press=action, wait=0.5.


func _ready() -> void:
	RenderingServer.set_default_clear_color(Color("7f9a63"))
	var words := OS.get_cmdline_user_args()
	var ui: UiRoot = $Ui
	var about: Variant = null
	if words[1] != "-":
		about = words[1].to_int() if words[1].is_valid_int() else words[1]
	if words[0] != "hud":
		ui.open(words[0], about)
	await _frames(3)
	for step in words.slice(3):
		var what := step.get_slice("=", 0)
		var on := step.substr(what.length() + 1)
		match what:
			"click":
				_find(on, ui).emit_signal("pressed")
			"tip":
				var c := _find(on, ui)
				get_viewport().warp_mouse(c.get_global_transform_with_canvas() * (c.size / 2.0))
				await get_tree().create_timer(0.8).timeout
			"press":
				var e := InputEventAction.new()
				e.action = on
				e.pressed = true
				Input.parse_input_event(e)
			"slots":
				# kind:id,kind:id and the last one is held
				var slots: Array = []
				for one in on.split(","):
					slots.append(Array(one.split(":")))
				ui.set_slots(slots)
				ui.set_held(slots[-1][0], slots[-1][1])
			"hint":
				ui.set_hint(on)
			"wait":
				await get_tree().create_timer(on.to_float()).timeout
		await _frames(3)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(words[2])
	get_tree().quit()


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


## The first visible button whose text, name or tooltip starts with these words.
func _find(words: String, under: Node) -> Control:
	for b: Button in under.find_children("*", "Button", true, false):
		if b.is_visible_in_tree() and (b.text.begins_with(words) or b.name == words or b.tooltip_text.begins_with(words)):
			return b
	push_error("no button %s" % words)
	return $Ui.get_child(0)
