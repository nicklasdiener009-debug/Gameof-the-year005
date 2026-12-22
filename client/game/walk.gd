extends Node
## The same walk through the forge yard every time, seen through the player's eyes, to film
## and to compare. Counts frames, not seconds on the clock.
##
##     godot --path client --fixed-fps 24 --write-movie walk.avi res://game/walk.tscn
##     godot --path client --fixed-fps 24 res://game/walk.tscn -- --pictures=FOLDER
##
## With `--pictures` it only draws and saves a few fixed moments.

const SECONDS := 30.0
const PICTURES: Array[float] = [0.0, 4.0, 8.0, 13.5, 17.5, 22.0, 26.0, 30.0]
## Seconds, where the feet are, and what the eyes look at. Along the first line: ore out of
## the mine, into the hearth, bars to the shaping bench, and back over the whole yard.
const WAY: Array[Array] = [
	[0.0, Vector3(-1.6, 0, 13.6), Vector3(-1.0, 2.6, -3.0)],
	[3.5, Vector3(1.5, 0, 19.5), Vector3(8.0, 2.6, 26.0)],
	[7.0, Vector3(4.6, 0, 23.2), Vector3(8.6, 1.4, 27.6)],
	[10.5, Vector3(1.6, 0, 30.5), Vector3(5.0, 2.4, 35.5)],
	[13.5, Vector3(6.0, 0, 39.6), Vector3(12.8, 1.0, 36.0)],
	[17.5, Vector3(14.8, 0, 40.6), Vector3(16.9, 1.2, 34.0)],
	[21.5, Vector3(20.2, 0, 40.8), Vector3(22.4, 1.1, 36.0)],
	[25.5, Vector3(25.0, 0, 41.2), Vector3(25.4, 1.3, 34.0)],
	[30.0, Vector3(27.2, 0, 43.0), Vector3(14.0, 3.6, 26.0)],
]

var _time := 0.0
var _eyes := Eyes.new()
var _feet := Vector3.ZERO
var _pictures := ""

@onready var _camera := Camera3D.new()


func _ready() -> void:
	$Main/Player.process_mode = Node.PROCESS_MODE_DISABLED
	$Main/Player.hide()
	$Main/Player/Hands/Screen.hide()
	Core.updated.disconnect($Main/Player._on_frame)
	add_child(_camera)
	_camera.fov = Comfort.view
	_camera.near = 0.05
	_camera.far = 6000.0
	_camera.make_current()
	if "focus" in $Main/World:
		$Main/World.set("focus", _camera)
	# When filming every frame counts, so the land comes first.
	if $Main/World.has_method("is_open") and not $Main/World.map_path.is_empty() and FileAccess.file_exists($Main/World.map_path):
		while not $Main/World.is_open():
			OS.delay_msec(20)
			$Main/World._process(0.0)
	_feet = _at(0.0, 1)
	_step(0.0)
	while $Main/World.has_method("is_open") and $Main/World.is_open() and $Main/World.follow(200) > 0:
		pass
	for word in OS.get_cmdline_user_args():
		if word.begins_with("--pictures="):
			_pictures = word.trim_prefix("--pictures=")
			set_process(false)
			_take_pictures()


func _process(delta: float) -> void:
	_step(delta)
	if _time >= SECONDS:
		get_tree().quit()


func _step(delta: float) -> void:
	_time += delta
	var feet := _at(_time, 1)
	var speed := (feet - _feet) / delta if delta > 0.0 else Vector3.ZERO
	_feet = feet
	_eyes.follow(feet, speed, true, 0.0, delta)
	_camera.position = $Main.YARD + feet + Vector3.UP * (1.66 + _eyes.sway.y)
	_camera.look_at($Main.YARD + _at(_time, 2))
	_camera.position += _camera.basis.x * _eyes.sway.x


## Smoothly through the points of `WAY`, without stopping at them.
func _at(time: float, what: int) -> Vector3:
	var i := 0
	while i < WAY.size() - 2 and time > (WAY[i + 1][0] as float):
		i += 1
	var a := WAY[maxi(i - 1, 0)]
	var b := WAY[i]
	var c := WAY[i + 1]
	var d := WAY[mini(i + 2, WAY.size() - 1)]
	var long: float = c[0] - b[0]
	var part := clampf((time - (b[0] as float)) / long, 0.0, 1.0)
	return (b[what] as Vector3).cubic_interpolate_in_time(c[what], a[what], d[what], part,
			long, (a[0] as float) - (b[0] as float), (d[0] as float) - (b[0] as float))


func _take_pictures() -> void:
	RenderingServer.render_loop_enabled = false
	for moment in PICTURES:
		while _time < moment:
			_step(1.0 / 24.0)
			await get_tree().process_frame
		RenderingServer.render_loop_enabled = true
		for i in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(_pictures.path_join("%04.1f.png" % moment))
		RenderingServer.render_loop_enabled = false
	var info := func(what: Viewport.RenderInfo) -> int:
		return get_viewport().get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, what)
	print("triangles %d, draw calls %d" % [info.call(Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
			info.call(Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)])
	get_tree().quit()
