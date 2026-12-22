extends Node3D
## Rides along the roads of the map: for clips and for measuring hitches.
##
##     godot --path client res://world/ride.tscn -- --speed=10 --seconds=60 --measure
##
## --road=N     which road (default 3)            --speed=M    metres a second (10 is a horse)
## --from=M     start this far along the road     --height=M   eyes above the ground (2.6)
## --measure    writes what every frame cost and stops
## --at=x,z     stand here instead of riding      --look=yaw,pitch   in degrees, with --at
## --go=M --turn=D   with --at: walk ahead at M metres and turn D degrees a second
## --count      prints what is drawn: triangles, draw calls, memory of the graphics card
## --yard       leaves the paving of the forge yard bare, as its scene does
## --check      proves that the drawn land is the land of the simulation

var _options := {}
var _line := PackedVector2Array()
var _along := PackedFloat32Array()
var _gone := 0.0
var _ridden := 0.0
var _look := Vector2.ZERO
var _frames := PackedFloat32Array()
var _follows := PackedFloat32Array()
var _started := 0
var _last := 0
var _waiting_most := 0

@onready var _world: World = $World
@onready var _camera: Camera3D = $Camera


func _ready() -> void:
	for word: String in OS.get_cmdline_user_args():
		var pair := word.trim_prefix("--").split("=")
		_options[pair[0]] = pair[1] if pair.size() > 1 else "1"
	_world.focus = _camera
	_started = Time.get_ticks_msec()
	# When filming every frame counts, so wait for the map before the first one.
	while Engine.get_write_movie_path() != "" and not _world.is_open():
		OS.delay_msec(20)
		_world._process(0.0)
	if _world.is_open():
		_begin()
	else:
		_world.opened.connect(_begin)


func _option(name: String, otherwise: float) -> float:
	return float(_options.get(name, otherwise))


func _numbers(name: String) -> PackedFloat64Array:
	return String(_options[name]).split_floats(",")


func _begin() -> void:
	print("open after %d ms, of which %d ms reading; memory %d MB" % [
		Time.get_ticks_msec() - _started, _world.read_ms(), OS.get_static_memory_usage() / 1048576])
	if _options.has("yard"):
		# As it is with a forge yard on it: paving and buildings are not ours.
		_world.keep_clear = [Rect2(1755.6, -2056, 28.5, 29)]
		_world.short_grass = [Rect2(1737, -2064, 64, 58)]
	if _options.has("at"):
		var at: PackedFloat64Array = _numbers("at")
		_camera.position = Vector3(at[0], _world.height_at(at[0], at[1]) + _option("height", 2.6), at[1])
		var look: PackedFloat64Array = _numbers("look") if _options.has("look") else PackedFloat64Array([0, 0])
		_camera.rotation_degrees = Vector3(look[1], look[0], 0)
	else:
		var roads := _world.roads()
		_line = roads[int(_option("road", 3)) % roads.size()]
		if _options.has("back"):
			_line.reverse()
		var far := 0.0
		for i: int in _line.size():
			far += _line[i].distance_to(_line[i - 1]) if i > 0 else 0.0
			_along.append(far)
		_gone = _option("from", 20.0)
		_ride(0.0)
	if _options.has("check"):
		_check()
	# Trees of the first view must stand before the first picture.
	while _world.follow(64) > 0:
		pass


func _process(delta: float) -> void:
	if not _world.is_open():
		return
	if not _line.is_empty():
		_ride(delta)
	elif _options.has("go") or _options.has("turn"):
		_camera.rotation_degrees.y += _option("turn", 0.0) * delta
		var step := Basis(Vector3.UP, _camera.rotation.y) * Vector3.FORWARD * _option("go", 0.0) * delta
		var here := _camera.position + step
		_camera.position = Vector3(here.x, _world.height_at(here.x, here.z) + _option("height", 2.6), here.z)
	if _options.has("count"):
		_count()
	if not _options.has("measure"):
		return
	var now := Time.get_ticks_usec()
	if _last > 0:
		_frames.append((now - _last) / 1000.0)
	_last = now
	var start := Time.get_ticks_usec()
	_waiting_most = maxi(_waiting_most, _world.follow())
	_follows.append((Time.get_ticks_usec() - start) / 1000.0)
	if _frames.size() >= int(_option("frames", 3600)):
		_report()
		get_tree().quit()


func _count() -> void:
	var view := get_viewport().get_viewport_rid()
	var parts := []
	for part: Array in [["seen", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE], ["shadows", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW]]:
		parts.append("%s: %d triangles in %d draw calls" % [part[0],
			RenderingServer.viewport_get_render_info(view, part[1], RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),
			RenderingServer.viewport_get_render_info(view, part[1], RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)])
	parts.append("textures %d MB" % (RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576))
	parts.append("meshes %d MB" % (RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576))
	print("counted: ", "; ".join(parts))


func _ride(delta: float) -> void:
	_ridden += delta * _option("speed", 10.0)
	_gone = fposmod(_gone + delta * _option("speed", 10.0), _along[-1] - 30.0)
	var here := _at(_gone)
	var ahead := _at(_gone + 14.0)
	var gait := sin(_gone * 1.1) * 0.05 * clampf(_option("speed", 10.0) / 10.0, 0.0, 1.0)
	var ground := maxf(_world.height_at(here.x, here.y), _world.water_at(here.x, here.y))
	_camera.position = Vector3(here.x, ground + _option("height", 2.6) + gait, here.y)
	var there := Vector3(ahead.x, lerpf(ground, _world.height_at(ahead.x, ahead.y), 0.6) + 2.2, ahead.y)
	var want := Vector2(atan2(here.x - there.x, here.y - there.z), clampf(atan2(there.y - _camera.position.y, 14.0), -0.3, 0.3))
	_look = want if delta == 0.0 else Vector2(lerp_angle(_look.x, want.x, 0.06), lerpf(_look.y, want.y, 0.05))
	_camera.rotation = Vector3(_look.y, _look.x, 0)


func _at(metres: float) -> Vector2:
	var i := clampi(_along.bsearch(metres), 1, _along.size() - 1)
	var part := inverse_lerp(_along[i - 1], _along[i], metres)
	return _line[i - 1].lerp(_line[i], clampf(part, 0, 1))


func _report() -> void:
	var line := func(name: String, list: PackedFloat32Array) -> String:
		var sorted := list.duplicate()
		sorted.sort()
		return "%s: middle %.2f ms, 99%% under %.2f ms, worst %.2f ms" % [name, sorted[sorted.size() / 2], sorted[int(sorted.size() * 0.99)], sorted[-1]]
	print(line.call("frame", _frames))
	print(line.call("moving the land and trees", _follows))
	print("%d frames, %.0f m, tiles waiting at most %d, %s, memory %d MB, draw calls %d, triangles %d" % [
		_frames.size(), _ridden, _waiting_most, _world.numbers(),
		OS.get_static_memory_usage() / 1048576,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])


## Lays a red sheet 3 cm below the height that the simulation knows and a green one 3 cm
## above. If the drawn land is the same land, no red shows and nothing pokes through the green.
func _check() -> void:
	var here := _camera.position
	for part: Array in [[Color.RED, -0.03, 0.0], [Color.GREEN, 0.03, 40.0]]:
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		const SIDE := 160
		const STEP := 0.25
		# Lies on the squares of the land, so that no triangle spans a fold.
		var x0 := floorf(here.x / 2.0) * 2.0 - SIDE * STEP + float(part[2])
		var z0 := floorf(here.z / 2.0) * 2.0 - SIDE * STEP * 0.5
		for r: int in SIDE + 1:
			for c: int in SIDE + 1:
				var x := x0 + c * STEP
				var z := z0 + r * STEP
				tool.add_vertex(Vector3(x, _world.height_at(x, z) + float(part[1]), z))
		for r: int in SIDE:
			for c: int in SIDE:
				var a := r * (SIDE + 1) + c
				# South is down here, so this is the same split as in the land.
				for i: int in [a, a + 1, a + SIDE + 1, a + 1, a + SIDE + 2, a + SIDE + 1]:
					tool.add_index(i)
		var material := StandardMaterial3D.new()
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.disable_fog = true
		material.albedo_color = part[0]
		var sheet := MeshInstance3D.new()
		sheet.mesh = tool.commit()
		sheet.material_override = material
		add_child(sheet)
	for growth: MultiMeshInstance3D in _world.find_children("*", "MultiMeshInstance3D", true, false):
		growth.visible = false
