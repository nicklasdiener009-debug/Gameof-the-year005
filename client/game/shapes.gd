class_name Shapes
## Plain shapes for ghosts, and for things no area draws yet.

const WIDE := {"belt": 1.0, "lift": 1.0, "pipe": 0.5, "shaft": 0.25}
const THICK := {"belt": 0.18, "lift": 0.18, "pipe": 0.5, "shaft": 0.25}

## Finished models by id, from whoever draws them. A ghost then looks like the thing itself.
static var real: Dictionary[String, Mesh] = {}


## The outline of something in `CoreFrame.built`, around its own middle, `grow` larger.
static func of(thing: Dictionary, grow := 0.0) -> ArrayMesh:
	return of_many([thing], thing, grow)


## Several things in one, seen from the place of `first`. A row comes from its `places`.
static func of_many(things: Array[Dictionary], first: Dictionary, grow := 0.0) -> ArrayMesh:
	var whole := ArrayMesh.new()
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var mark: bool = first.kind == "mark"
	for thing in things:
		var piece: Mesh = real.get(thing.id) if thing.kind != "line" and real.has(thing.id) else _piece(thing, grow)
		if thing.kind == "line":
			for i in piece.get_surface_count():
				tool.append_from(piece, i, Transform3D.IDENTITY)
			continue
		var turned := Basis(Vector3.UP, thing.turn)
		var home := Transform3D.IDENTITY if mark else Transform3D(turned, thing.pos).affine_inverse()
		for place: Vector3 in thing.get("places", PackedVector3Array([thing.pos])):
			for i in piece.get_surface_count():
				tool.append_from(piece, i, home * Transform3D(turned, place))
	return tool.commit(whole)


static func _piece(thing: Dictionary, grow: float) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	if thing.kind == "line":
		var carries: String = thing.carries
		var wide: float = WIDE.get(carries, 1.0) + grow
		var thick: float = THICK.get(carries, 0.2) + grow
		var points: PackedVector3Array = thing.points
		for i in range(1, points.size()):
			_beam(tool, points[i - 1], points[i], wide, thick)
	else:
		var size: Vector3 = thing.size
		if (thing.id as String).contains("stairs"):
			for i in 10:
				var part := Vector3(size.x, size.y / 10.0, size.z / 10.0)
				_box(tool, Transform3D(Basis.IDENTITY,
						Vector3(0, part.y * (i + 0.5), size.z / 2.0 - part.z * (i + 0.5))), part + Vector3.ONE * grow)
		elif (thing.id as String).contains("door"):
			for x: float in [-1.0, 1.0]:
				var post := Vector3((size.x - 2.0) / 2.0, size.y, size.z)
				_box(tool, Transform3D(Basis.IDENTITY, Vector3(x * (size.x - post.x) / 2.0, size.y / 2.0, 0)),
						post + Vector3.ONE * grow)
			_box(tool, Transform3D(Basis.IDENTITY, Vector3(0, (size.y + 3.0) / 2.0, 0)),
					Vector3(2.0, size.y - 3.0, size.z) + Vector3.ONE * grow)
		else:
			_box(tool, Transform3D(Basis.IDENTITY, Vector3(0, size.y / 2.0, 0)), size + Vector3.ONE * grow)
	return tool.commit()


static func arrow(kind: String) -> Mesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	_box(tool, Transform3D(Basis.IDENTITY, Vector3(0, 0, 0.15)), Vector3(0.18, 0.18, 0.5))
	# A flat head for goods, a pointed one for liquids and force.
	var side := 0.4 if kind == "belt" else 0.28
	var high := 0.1 if kind == "belt" else 0.28
	var tip := Vector3(0, 0, -0.6)
	var ring := [Vector3(-side, -high, -0.1), Vector3(side, -high, -0.1), Vector3(side, high, -0.1), Vector3(-side, high, -0.1)]
	for i in 4:
		var a: Vector3 = ring[i]
		var b: Vector3 = ring[(i + 1) % 4]
		tool.set_normal((b - a).cross(tip - a).normalized())
		for v: Vector3 in [a, tip, b]:
			tool.add_vertex(v)
	return tool.commit()


static func ring() -> Mesh:
	var mesh := SphereMesh.new()
	mesh.radius = 0.22
	mesh.height = 0.44
	mesh.radial_segments = 16
	mesh.rings = 8
	return mesh


static func paint(color: Color, bright := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.9
	if bright:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m


static func _beam(tool: SurfaceTool, a: Vector3, b: Vector3, wide: float, thick: float) -> void:
	if a.is_equal_approx(b):
		return
	var way := (b - a).normalized()
	var up := Vector3.UP if absf(way.y) < 0.99 else Vector3.FORWARD
	var basis := Basis.looking_at(way, up)
	# A little longer at both ends, so that corners close.
	_box(tool, Transform3D(basis, (a + b) / 2.0), Vector3(wide, thick, a.distance_to(b) + wide * 0.5))


static func _box(tool: SurfaceTool, at: Transform3D, size: Vector3) -> void:
	for axis in 3:
		for sign: float in [-1.0, 1.0]:
			var n := Vector3.ZERO
			n[axis] = sign
			var u := Vector3.ZERO
			u[(axis + 1) % 3] = 1.0
			var v := n.cross(u)
			tool.set_normal(at.basis * n)
			var corners: Array[Vector3] = []
			for c: Vector2 in [Vector2(-1, -1), Vector2(-1, 1), Vector2(1, 1), Vector2(1, -1)]:
				corners.append(at * ((n + u * c.x + v * c.y) * size / 2.0))
			for i: int in [0, 1, 2, 0, 2, 3]:
				tool.add_vertex(corners[i])
