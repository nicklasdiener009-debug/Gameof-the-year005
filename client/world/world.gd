class_name World
extends Node3D
## Draws land, water, trees, sky and sun. Owner: world and terrain.
##
## Give it a map pack and something to follow:
##     world.map_path = "..."       before it enters the tree, or FF_MAP in the environment
##     world.focus = camera
## Then wait for `opened`. Without a map file it draws nothing at all.

signal opened

## Colours in the order of the kinds of ground in the map pack (crates/terrain/PACK.md).
const COLOURS: Array[Color] = [
	Color("4d5a27"), Color("65502d"), Color("67663a"), Color("757169"), Color("a9936b"), Color("6b5b45"),
	Color("302f27"), Color("3f3b24"), Color("52602a"), Color("a39c8b"), Color("75584a"), Color("dfe6f0"),
]
## Which picture (LAND in make_textures.py) each kind of ground shows.
const PICTURE: Array[int] = [0, 1, 2, 3, 4, 5, 6, 7, 0, 8, 8, 9]
## Made by make_textures.py, next to the map.
const PICTURES: Array[String] = ["land_colour", "land_shape", "plants"]
const DEFAULT_MAP := "res://world/maps/world.ffmap"
const TILES_PER_FRAME := 2

@export var map_path := ""

## The land is finest around this. Usually the camera.
var focus: Node3D

## Nothing grows in these places, seen from above: x and z in metres. At most eight.
var keep_clear: Array[Rect2] = []:
	set(value):
		keep_clear = value
		_tell_growth()

## In these the grass is short, as in a meadow. At most eight.
var short_grass: Array[Rect2] = []:
	set(value):
		short_grass = value
		_tell_growth()

## A LandView from the Rust library in native/. Without a type, so that the project still
## opens before the library is built.
var _view: RefCounted
var _land := ShaderMaterial.new()
var _water := ShaderMaterial.new()
var _things := ShaderMaterial.new()
## Grass near by, taller grass further off, bushes, small stones.
var _growth: Array[MultiMeshInstance3D] = []
var _open := false
## Pictures being read on other threads: name to the task and what it brings back.
var _reading := {}


func _ready() -> void:
	_find_map()
	if not FileAccess.file_exists(map_path) or not ClassDB.class_exists("LandView"):
		# No map, no weather: whoever stands in for the land brings their own light.
		for part: Node in [$Air, $Sun, $Fill]:
			part.queue_free()
		set_process(false)
		return
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		# The simple renderer adds light up differently and comes out brighter.
		$Sun.light_energy *= 0.52
		$Air.environment.ambient_light_energy *= 0.6
	_view = ClassDB.instantiate("LandView")
	for what: String in PICTURES:
		_read_pictures(what)
	_view.open(FileAccess.get_file_as_bytes(map_path), PackedColorArray(COLOURS))


func _read_pictures(what: String) -> void:
	var file := FileAccess.open(map_path.get_base_dir().path_join(what + ".ffpix"), FileAccess.READ)
	var images: Array[Image] = []
	if file == null:
		_reading[what] = [-1, images]
		return
	images.resize(file.get_32())
	var sizes := range(images.size()).map(func(_i: int) -> int: return file.get_32())
	var bytes := sizes.map(func(size: int) -> PackedByteArray: return file.get_buffer(size))
	var read := func(i: int) -> void:
		var image := Image.new()
		if image.load_png_from_buffer(bytes[i]) == OK:
			image.convert(Image.FORMAT_RGBA8)
			image.generate_mipmaps()
			images[i] = image
	_reading[what] = [WorkerThreadPool.add_group_task(read, images.size(), -1, true), images]


## Hands the pictures to the shaders. Without them the land is drawn in plain colours.
func _use_pictures() -> void:
	var plain := false
	for what: String in _reading:
		if _reading[what][0] >= 0:
			WorkerThreadPool.wait_for_group_task_completion(_reading[what][0])
		var images: Array[Image] = _reading[what][1]
		if images.is_empty() or images.has(null):
			plain = true
			continue
		if what == "land_colour":
			_land.set_shader_parameter("mean", _means(images))
		var pictures := Texture2DArray.new()
		pictures.create_from_images(images)
		for material: ShaderMaterial in _materials():
			material.set_shader_parameter(what, pictures)
	_reading.clear()
	if plain:
		push_warning("no pictures of the land: run client/world/make_textures.py")
	for material: ShaderMaterial in _materials():
		material.set_shader_parameter("plain", plain)


func _tell_growth() -> void:
	for growth: MultiMeshInstance3D in _growth:
		var material: ShaderMaterial = growth.multimesh.mesh.surface_get_material(0)
		for part: Array in [["bare", keep_clear], ["mown", short_grass]]:
			var boxes := PackedVector4Array()
			for box: Rect2 in part[1]:
				boxes.append(Vector4(box.position.x, box.position.y, box.end.x, box.end.y))
			boxes.resize(8)
			material.set_shader_parameter(part[0], boxes)


## The average colour of each picture is its smallest copy.
func _means(images: Array[Image]) -> PackedVector3Array:
	var means := PackedVector3Array()
	for image: Image in images:
		var small := image.duplicate() as Image
		small.clear_mipmaps()
		small.resize(1, 1, Image.INTERPOLATE_TRILINEAR)
		var c := small.get_pixel(0, 0).srgb_to_linear()
		means.append(Vector3(c.r, c.g, c.b))
	return means


func _materials() -> Array[ShaderMaterial]:
	var all: Array[ShaderMaterial] = [_land, _things]
	for growth: MultiMeshInstance3D in _growth:
		all.append(growth.multimesh.mesh.surface_get_material(0))
	return all


func _find_map() -> void:
	if map_path.is_empty():
		map_path = OS.get_environment("FF_MAP")
	if map_path.is_empty():
		map_path = DEFAULT_MAP


func _process(_delta: float) -> void:
	if _view == null:
		return
	if not _open:
		if _view.ready():
			_put_up()
		elif not _view.fault().is_empty():
			push_error(_view.fault())
			_view = null
		return
	follow()


func is_open() -> bool:
	return _open


## Moves everything that follows the eye. Returns how many tiles still wait for their trees.
func follow(tiles := TILES_PER_FRAME) -> int:
	if not is_instance_valid(focus):
		return 0
	var eye := focus.global_position
	_land.set_shader_parameter("focus", eye)
	for growth: MultiMeshInstance3D in _growth:
		(growth.multimesh.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("focus", eye)
		growth.global_position = eye
	return _view.follow(eye, tiles)


## Height of the land in metres: exactly what is drawn, and what the simulation walks on.
func height_at(x: float, z: float) -> float:
	return _view.height_at(x, z) if _open else 0.0


## Height of the water in metres, or -INF on dry land.
func water_at(x: float, z: float) -> float:
	return _view.water_at(x, z) if _open else -INF


func roads() -> Array[PackedVector2Array]:
	return _view.roads() if _open else ([] as Array[PackedVector2Array])


## Sites, town, gates and things to discover, each as [kind, position].
func places() -> Array:
	return _view.places() if _open else []


func numbers() -> Dictionary:
	return _view.numbers() if _open else {}


func read_ms() -> int:
	return _view.read_ms() if _open else 0


func _put_up() -> void:
	var measures: Dictionary = _view.measures()
	var pictures := {}
	for picture: String in ["heights", "normals", "ground", "colours"]:
		pictures[picture] = ImageTexture.create_from_image(_view.picture(picture))
	_grow("grass", 0, 0.42, 176, _tuft(0.62, 0.52, 3))
	_grow("tall grass", 0, 1.15, 160, _tuft(1.25, 0.72, 2))
	_grow("bushes", 1, 3.1, 64, _view.bush())
	_grow("stones", 2, 1.0, 72, _view.small_stone())
	_land.shader = preload("res://world/land.gdshader")
	_water.shader = preload("res://world/water.gdshader")
	_things.shader = preload("res://world/things.gdshader")
	var all := _materials()
	all.append(_water)
	for material: ShaderMaterial in all:
		for key: String in measures:
			material.set_shader_parameter(key, measures[key])
		for picture: String in pictures:
			material.set_shader_parameter(picture, pictures[picture])
	_land.set_shader_parameter("palette", PackedColorArray(COLOURS))
	_land.set_shader_parameter("picture", PackedInt32Array(PICTURE))
	_use_pictures()
	_tell_growth()
	var scenario := get_world_3d().scenario
	_view.show_land(scenario, _land, _water)
	_view.show_things(scenario, _things)
	_open = true
	follow()
	opened.emit()


## Upright cards through one middle, `wide` and `high` in metres.
func _tuft(wide: float, high: float, cards: int) -> Array:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	for card: int in cards:
		var a := card * PI / cards
		var side := Vector3(cos(a), 0, sin(a)) * wide / 2.0
		var front := Vector3(-sin(a), 0, cos(a))
		# Off the middle, so that they do not all meet in one line.
		var off := front * wide * 0.12 * (1 if card % 2 else -1)
		for at: Vector2 in [Vector2(0, 1), Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 0), Vector2(1, 1)]:
			points.append(off + side * (at.x * 2.0 - 1.0) + Vector3(0, (1.0 - at.y) * high - 0.03, 0))
			normals.append((front + side * (at.x * 2.0 - 1.0) / wide * 2.0).normalized())
			uvs.append(at)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	return arrays


func _grow(label: String, sort: int, spacing: float, across: int, arrays: Array) -> void:
	var material := ShaderMaterial.new()
	material.shader = preload("res://world/grass.gdshader")
	material.set_shader_parameter("sort", sort)
	material.set_shader_parameter("spacing", spacing)
	material.set_shader_parameter("across", across)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, material)
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	many.instance_count = across * across
	for i: int in many.instance_count:
		many.set_instance_transform(i, Transform3D.IDENTITY)
	var growth := MultiMeshInstance3D.new()
	growth.name = label.to_pascal_case()
	growth.multimesh = many
	growth.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if sort == 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var reach := spacing * across / 2.0 + 2.0
	growth.custom_aabb = AABB(Vector3(-reach, -200, -reach), Vector3(2 * reach, 400, 2 * reach))
	add_child(growth)
	_growth.append(growth)
