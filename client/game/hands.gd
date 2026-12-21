extends Node3D
## The building tool on screen: the ghost, the ports, the sight and one line of help.
## What fits where is worked out behind `Core.look`; this only shows it.

## The hands took or dropped something: "" when empty.
signal held_changed(kind: String, id: String)
## The player presses the use key on something.
signal used(entity: int)

const GOOD := Color(0.35, 0.75, 1.0, 0.42)
const BAD := Color(1.0, 0.3, 0.2, 0.42)
const GOING := Color(1.0, 0.45, 0.1, 0.35)
## How long the key must be held before something goes.
const REMOVE_AFTER := 0.45
const WHY := {
	"too_far": "Too far away", "blocked": "Something is in the way", "port_taken": "Already connected",
	"wrong_port": "These two don't fit together", "too_long": "Too long for one piece",
	"too_steep": "Too steep", "not_enough_items": "Not enough materials", "not_unlocked": "Not discovered yet",
	"turns_back": "It would run back over itself",
	"not_possible_here": "Needs something to stand on", "not_yours": "Belongs to another team",
}

## What the number keys take in hand, until players can fill the bar themselves.
const BAR: Array[Array] = [
	["machine", "hearth"], ["machine", "shaping_bench"], ["line", "belt_1"], ["junction", "splitter"],
	["junction", "merger"], ["line", "lift_1"], ["structure", "plank_floor"], ["structure", "timber_stairs"],
	["structure", "timber_wall"], ["structure", "timber_door"],
]

var kind := ""
var id := ""

var _shown := ""
# How long the key has been held on `_marked`, the thing that would go.
var _removing := 0.0
var _marked := 0
# False after a screen closed, until the button has been let go: the click was for the screen.
var _armed := false
var _said_until := 0.0

@onready var _ghost: MeshInstance3D = $Ghost
@onready var _ports: Node3D = $Ports
@onready var _hint: Label = $Screen/Hint
@onready var _slots: HBoxContainer = $Screen/Slots
@onready var _bar: ProgressBar = $Screen/Bar


func _ready() -> void:
	Core.updated.connect(_on_frame)
	for i in BAR.size():
		var slot := Label.new()
		slot.text = "%d\n%s" % [(i + 1) % 10, (BAR[i][1] as String).trim_suffix("_1").replace("_", " ").capitalize()]
		slot.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		slot.custom_minimum_size.x = 104
		slot.add_theme_font_size_override("font_size", 14)
		slot.add_theme_constant_override("outline_size", 5)
		slot.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
		_slots.add_child(slot)
	held_changed.connect(_light_slot)
	_light_slot("", "")


## Takes something in hand. Called by the build menu.
func hold(new_kind: String, new_id := "") -> void:
	if not Core.hold(new_kind, new_id):
		new_kind = ""
		new_id = ""
	kind = new_kind
	id = new_id
	_removing = 0.0
	held_changed.emit(kind, id)


## The click that is down now was meant for something else.
func wait_for_release() -> void:
	_armed = false


## Events, because the mouse wheel can turn several notches in one frame.
func _unhandled_input(event: InputEvent) -> void:
	if $Screen.visible and event.is_action_pressed("build_raise", true):
		Core.raise_held(1)
	elif $Screen.visible and event.is_action_pressed("build_lower", true):
		Core.raise_held(-1)


func follow(camera: Camera3D, in_control: bool) -> void:
	$Screen.visible = in_control
	if in_control:
		_keys()
	var seen := Core.look(camera.global_position, -camera.global_basis.z)
	var ghost: Dictionary = seen.get("ghost", {})
	var entity: int = seen.get("entity", 0)
	if in_control:
		_mouse(ghost, entity)
	else:
		_armed = false
		_removing = 0.0
	_draw_ghost(ghost)
	_help(ghost)


func _keys() -> void:
	for i in BAR.size():
		if Input.is_action_just_pressed("slot_%d" % (i + 1)):
			if kind == BAR[i][0] and id == BAR[i][1]:
				hold("")
			else:
				hold(BAR[i][0], BAR[i][1])
	if Input.is_action_just_pressed("build_rotate"):
		Core.rotate_held(-1 if Input.is_action_pressed("sprint") else 1)
	if Input.is_action_just_pressed("build_grid"):
		_say("Fine grid" if Core.toggle_fine() else "Normal grid")
	if Input.is_action_just_pressed("build_cancel") and kind != "":
		if not Core.back():
			hold("")


func _mouse(ghost: Dictionary, entity: int) -> void:
	if not Input.is_action_pressed("build_place"):
		_armed = true
	elif _armed and kind != "remove" and Input.is_action_just_pressed("build_place") and not ghost.is_empty():
		if ghost.ok:
			Core.click()
		else:
			_say(WHY.get(ghost.get("why", ""), "Not possible here"))
	if Input.is_action_just_pressed("interact") and entity != 0 and kind == "":
		used.emit(entity)
	if Input.is_action_just_pressed("build_pick") and entity != 0:
		var same := Core.thing(entity)
		hold(same.get("kind", ""), same.get("id", ""))
	# Holding the key takes things away, one after another.
	if Input.is_action_just_pressed("build_remove"):
		hold("remove")
	elif kind == "remove":
		var marked: int = ghost.get("entity", 0)
		if not Input.is_action_pressed("build_remove"):
			hold("")
		elif marked == 0 or marked != _marked:
			_removing = 0.0
		else:
			_removing += get_process_delta_time()
			if _removing >= REMOVE_AFTER:
				_removing = 0.0
				if ghost.ok:
					Core.click()
				else:
					_say(WHY.get(ghost.why, "Not possible here"))
		_marked = marked
	_bar.visible = _removing > 0.0
	_bar.value = _removing / REMOVE_AFTER


func _draw_ghost(ghost: Dictionary) -> void:
	_ghost.visible = not ghost.is_empty()
	_ports.visible = _ghost.visible
	if ghost.is_empty():
		_shown = ""
		return
	var color := GOOD if ghost.ok else BAD
	if ghost.kind == "mark":
		var thing: Dictionary = Core.things.get(ghost.entity, {})
		if thing.is_empty():
			_ghost.visible = false
			return
		ghost = thing.merged({"ok": true})
		color = GOING
	(_ghost.material_override as ShaderMaterial).set_shader_parameter("tint", color)
	# The shape is made again only when it changes, not each time it moves.
	var shape := str(ghost.id, ghost.get("points", ""), color == GOING)
	if shape != _shown:
		_shown = shape
		_ghost.mesh = Shapes.of(ghost, 0.02)
		for old in _ports.get_children():
			old.queue_free()
		if color != GOING:
			_arrows(ghost)
	if ghost.kind == "line":
		_ghost.transform = Transform3D.IDENTITY
		_ports.transform = Transform3D.IDENTITY
	else:
		_ghost.transform = Transform3D(Basis(Vector3.UP, ghost.turn), ghost.pos)
		_ports.transform = _ghost.transform


## An arrow at every port: blue goes in, orange comes out. The direction says the same.
func _arrows(ghost: Dictionary) -> void:
	for port: Dictionary in ghost.get("ports", []):
		var arrow := MeshInstance3D.new()
		arrow.mesh = Shapes.arrow(port.kind)
		var out: Vector3 = port.out
		var into: bool = port.flow == "in"
		arrow.material_override = Shapes.paint(Color(0.2, 0.55, 1.0) if into else Color(1.0, 0.6, 0.1), true)
		_ports.add_child(arrow)
		var way := -out if into else out
		var up := Vector3.UP if absf(way.y) < 0.5 else Vector3.FORWARD
		arrow.transform = Transform3D(Basis.looking_at(way, up), (port.pos as Vector3) + out * 0.7)
	for end: String in ["from", "to"]:
		if ghost.kind == "line" and ghost.has(end):
			var ring := MeshInstance3D.new()
			ring.mesh = Shapes.ring()
			ring.material_override = Shapes.paint(Color(1.0, 0.95, 0.4), true)
			_ports.add_child(ring)
			ring.position = ghost[end]


func _help(ghost: Dictionary) -> void:
	if Time.get_ticks_msec() < _said_until:
		return
	var text := ""
	if kind == "" and Core.things.is_empty():
		text = "W A S D walk  ·  Space jump  ·  Shift run  ·  1 to 0 build  ·  X take away  ·  Esc mouse"
	elif kind == "remove":
		text = "Hold X to take away"
	elif kind != "":
		if not ghost.is_empty() and not ghost.ok:
			text = WHY.get(ghost.why, "Not possible here")
		elif kind == "line" and not ghost.is_empty():
			if not ghost.has("from"):
				text = "Click an opening to start"
			elif ghost.final:
				text = "Click to connect  ·  %.0f m" % ghost.length
			else:
				text = "Click an opening, or the ground for a corner  ·  %.0f m" % ghost.length
		elif not ghost.is_empty():
			text = "R turn  ·  Page up / down height  ·  G fine grid"
	_hint.text = text


func _say(text: String) -> void:
	_hint.text = text
	_said_until = Time.get_ticks_msec() + 1200.0


func _on_frame(frame: CoreFrame) -> void:
	for event in frame.events:
		if event.what == "refused":
			_say(WHY.get(event.why, "Not possible here"))


func _light_slot(new_kind: String, new_id: String) -> void:
	for i in BAR.size():
		var mine: bool = BAR[i][0] == new_kind and BAR[i][1] == new_id
		(_slots.get_child(i) as Label).modulate = Color(1.0, 0.85, 0.4) if mine else Color(1, 1, 1, 0.75)
