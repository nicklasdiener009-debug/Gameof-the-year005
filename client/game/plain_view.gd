extends Node3D
## Draws land and buildings as plain shapes, for as long as the world and factory areas
## don't draw them. Those say so with `draws_land` and `draws_things` on their root node.

const SIDE := 201
const SPACING := 2.0

var land := true
var things := true

var _nodes: Dictionary[int, MeshInstance3D] = {}
var _paints: Dictionary[String, StandardMaterial3D] = {}


func _ready() -> void:
	if land:
		_make_land()
	else:
		$Sun.queue_free()
		$Sky.queue_free()
	if things:
		Core.updated.connect(_on_frame)


func _make_land() -> void:
	var from := -SPACING * (SIDE - 1) / 2.0
	var heights := Core.heights(Vector2(from, from), SPACING, SIDE)
	if heights.is_empty():
		heights.resize(SIDE * SIDE)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in SIDE:
		for i in SIDE:
			tool.add_vertex(Vector3(from + i * SPACING, heights[k * SIDE + i], from + k * SPACING))
	for k in SIDE - 1:
		for i in SIDE - 1:
			# The same two triangles as the ground that is walked on.
			var a := k * SIDE + i
			for n: int in [a, a + 1, a + SIDE, a + 1, a + SIDE + 1, a + SIDE]:
				tool.add_index(n)
	tool.generate_normals()
	$Land.mesh = tool.commit()


func _on_frame(frame: CoreFrame) -> void:
	for thing in frame.built:
		var node := MeshInstance3D.new()
		node.mesh = Shapes.of(thing)
		node.material_override = _paint(thing)
		add_child(node)
		if thing.kind != "line":
			node.transform = Transform3D(Basis(Vector3.UP, thing.turn), thing.pos)
			for port: Dictionary in thing.ports:
				var mouth := MeshInstance3D.new()
				var box := BoxMesh.new()
				box.size = Vector3(1.2, 0.9, 0.5) if port.kind == "belt" else Vector3(0.6, 0.6, 0.5)
				mouth.mesh = box
				mouth.material_override = _color("in", Color(0.3, 0.42, 0.55)) if port.flow == "in" else _color("out", Color(0.72, 0.5, 0.25))
				node.add_child(mouth)
				var out: Vector3 = port.out
				if absf(out.y) < 0.5:
					mouth.basis = Basis.looking_at(out)
				mouth.position = port.pos
		_nodes[thing.entity] = node
	for entity in frame.gone:
		if _nodes.has(entity):
			_nodes[entity].queue_free()
			_nodes.erase(entity)


func _paint(thing: Dictionary) -> StandardMaterial3D:
	match thing.kind:
		"line":
			return _color("line", Color(0.32, 0.24, 0.17))
		"structure":
			return _color("wood", Color(0.62, 0.46, 0.29))
		"junction":
			return _color("junction", Color(0.5, 0.42, 0.33))
	# Every kind of machine its own warm tone, always the same one.
	var hue := 0.03 + (hash(thing.id) % 100) * 0.0011
	return _color(thing.id, Color.from_hsv(hue, 0.35, 0.72))


func _color(name_of: String, color: Color) -> StandardMaterial3D:
	if not _paints.has(name_of):
		_paints[name_of] = Shapes.paint(color)
	return _paints[name_of]
