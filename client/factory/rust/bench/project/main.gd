extends Node3D
## Plays the scenes one after another, measures them, shows and saves the results.
##
## Options after `--`: only=NAME,NAME  seconds=N  shot=FOLDER (one picture per scene)  clip=NAME
##                     quit (close when done)

const WARM_UP := 2.0

## `path` is where the camera goes. The other options are explained in the Rust code.
const SCENES: Array[Dictionary] = [
	{"name": "mac", "text": "Detailed, with the distances meant for this Mac", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0},
	{"name": "mac_no_lights", "text": "The same without lights from fires", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0, "lights": 0},
	{"name": "mac_no_shadows", "text": "The same without shadows", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0, "shadows": false},
	{"name": "mac_soft", "text": "The same with soft shade in corners", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0, "ssao": true},
	{"name": "mac_sharp", "text": "The same in the screen's full sharpness", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0, "native": true},
	{"name": "pc", "text": "Detailed, with the distances meant for a gaming PC", "models": true, "lights": 100, "ssao": true},
	{"name": "mac_run", "text": "Detailed, flying low and fast", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0, "path": "run"},
	{"name": "mac_above", "text": "Detailed, one site from above", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0, "path": "above"},
	{"name": "simple", "text": "Simple shapes", "triangles": [800, 200, 40, 40]},
	{"name": "belts", "text": "A hall with 1,800 full belts", "spread": "belts"},
	{"name": "all", "text": "All 40,000 machines in one place", "spread": "all", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0},
	{"name": "all_above", "text": "All 40,000 machines in one place, from above", "spread": "all", "models": true, "near": 15.0, "middle": 50.0, "far": 150.0, "goods": 58.0, "path": "above"},
]

const MODELS: Array[String] = ["hearth", "belt_1", "belt_leg", "shaft_1", "item_iron_ore", "item_iron_bar"]

var bench: FactoryBench
var camera: Camera3D
var sun: DirectionalLight3D
var label: Label
var air: Environment
var sheet: Array[Texture2D] = []
var middle := Vector3.ZERO
var busiest := Vector3.ZERO
var options := {}
var results: Array[Dictionary] = []
var scene := {}
var time := 0.0
var measuring := false
var fixed := 0.0
var frames := PackedFloat32Array()
var gpu := PackedFloat32Array()
var cpu := PackedFloat32Array()
var ours := PackedFloat32Array()
var ticks := PackedFloat32Array()
var draws := 0.0
var triangles := 0.0
var goods := 0
var sent := 0.0


func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		var pair := a.split("=")
		options[pair[0]] = pair[1] if pair.size() > 1 else ""
	_make_stage()
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	bench = FactoryBench.new()
	add_child(bench)
	var problem := bench.read(FileAccess.get_file_as_string("res://bench.json"))
	if problem != "":
		label.text = "The test factory can't be read: " + problem
		return
	for m in MODELS:
		problem = bench.add_model(m, FileAccess.get_file_as_bytes("res://kit/%s.glb" % m))
		if problem != "":
			label.text = "The model %s can't be read: %s" % [m, problem]
			return
	for part: String in ["colour", "normal", "orm", "glow"]:
		sheet.append(load("res://kit/kit_%s.png" % part))
	bench.set_sheet(sheet[0].get_rid(), sheet[1].get_rid(), sheet[2].get_rid(), sheet[3].get_rid())
	if not options.has("shot") and not options.has("clip") and not options.has("window"):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	_play_all()


func _make_stage() -> void:
	camera = Camera3D.new()
	camera.far = 5000.0
	camera.fov = 70.0
	add_child(camera)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-28, 35, 0)
	sun.light_color = Color(1.0, 0.85, 0.66)
	sun.light_energy = 1.6
	sun.directional_shadow_max_distance = 120.0
	add_child(sun)
	var world := WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new()
	var blue := ProceduralSkyMaterial.new()
	blue.sky_top_color = Color(0.22, 0.40, 0.66)
	blue.sky_horizon_color = Color(0.86, 0.74, 0.60)
	blue.ground_horizon_color = Color(0.86, 0.74, 0.60)
	sky.sky_material = blue
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.fog_enabled = true
	e.fog_density = 0.0002
	e.fog_light_color = Color(0.80, 0.74, 0.68)
	e.glow_enabled = true
	e.glow_intensity = 0.5
	e.ssao_radius = 1.5
	air = e
	world.environment = e
	add_child(world)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12000, 12000)
	var grass := StandardMaterial3D.new()
	grass.albedo_color = Color(0.30, 0.38, 0.18)
	grass.roughness = 1.0
	plane.material = grass
	ground.mesh = plane
	add_child(ground)
	var layer := CanvasLayer.new()
	add_child(layer)
	label = Label.new()
	label.position = Vector2(24, 20)
	label.add_theme_font_size_override("font_size", 20)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.add_theme_constant_override("outline_size", 6)
	layer.add_child(label)


func _play_all() -> void:
	var only: PackedStringArray = options.get("only", "").split(",", false)
	for s in SCENES:
		if only.is_empty() or only.has(s["name"]):
			await _play_one(s)
	_finish()


func _play_one(s: Dictionary) -> void:
	label.text = "Building: " + s["text"]
	await get_tree().process_frame
	await get_tree().process_frame
	var began := Time.get_ticks_msec()
	var facts := bench.start(s)
	middle = facts["middle"]
	busiest = facts["busiest"]
	sun.shadow_enabled = s.get("shadows", true)
	air.ssao_enabled = s.get("ssao", false)
	# Like a screen of 1920 x 1080, whatever this one is.
	var rows := float(get_window().size.y)
	get_viewport().scaling_3d_scale = 1.0 if s.get("native", false) or options.has("shot") else minf(1.0, 1080.0 / rows)
	time = 0.0
	_place_camera(s)
	bench.arrive(camera.global_position)
	var built := Time.get_ticks_msec() - began
	scene = s
	var clip: bool = options.has("clip")
	if options.has("shot") or clip:
		fixed = 1.0 / 30.0
	await _seconds(0.5 if options.has("shot") else WARM_UP)
	for list: PackedFloat32Array in [frames, gpu, cpu, ours, ticks]:
		list.clear()
	draws = 0.0
	triangles = 0.0
	sent = 0.0
	goods = 0
	measuring = true
	await _seconds(float(options.get("seconds", "8")))
	measuring = false
	if options.has("shot"):
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [options["shot"], s["name"]])
	var n := maxf(frames.size(), 1.0)
	results.append({
		"scene": s["name"], "text": s["text"], "machines": facts["machines"], "belts": facts["belts"],
		"pictures_per_second": 1000.0 / maxf(_mean(frames), 0.001), "frame_ms": _mean(frames), "frame_ms_99": _part(frames, 0.99), "frame_ms_worst": _part(frames, 1.0),
		"graphics_ms": _mean(gpu), "graphics_ms_99": _part(gpu, 0.99), "engine_cpu_ms": _mean(cpu),
		"drawing_code_ms": _mean(ours), "drawing_code_ms_worst": _part(ours, 1.0), "tick_ms": _mean(ticks), "tick_ms_worst": _part(ticks, 1.0),
		"draw_calls": draws / n, "triangles": triangles / n, "goods": goods, "goods_on_all_belts": facts["goods"],
		"sent_kb_per_tick": sent / maxf(ticks.size(), 1.0) / 1024.0, "build_ms": built,
		"video_memory_mb": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576.0,
	})
	var last := bench.stats()
	for part: String in ["groups", "machine_triangles", "belt_triangles", "other_triangles", "good_triangles", "lights"]:
		results[-1][part] = last[part]
	print(JSON.stringify(results[-1]))
	scene = {}
	bench.stop()


func _seconds(wanted: float) -> void:
	var until := time + wanted
	while time < until:
		await get_tree().process_frame


func _process(delta: float) -> void:
	if scene.is_empty():
		return
	var step := fixed if fixed > 0.0 else delta
	time += step
	_place_camera(scene)
	var before: int = bench.stats().get("ticks", 0)
	bench.play(step, camera)
	var s := bench.stats()
	if measuring:
		var id := get_viewport().get_viewport_rid()
		frames.append(delta * 1000.0)
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(id))
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(id) + RenderingServer.get_frame_setup_time_cpu())
		ours.append(s["frame_us"] / 1000.0)
		if s["ticks"] != before:
			ticks.append(s["tick_us"] / 1000.0)
			sent += s["sent"]
		draws += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		triangles += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		goods = maxi(goods, s["goods"])
	if not options.has("clip"):
		label.text = "%s   (%d of %d)\n%d pictures a second" % [scene["text"], results.size() + 1, SCENES.size(), roundi(Engine.get_frames_per_second())]
	else:
		label.text = ""


func _place_camera(s: Dictionary) -> void:
	var at: Vector3
	var to: Vector3
	match s.get("path", "look"):
		"above":
			at = middle + Vector3(0, 90, 0) + Vector3(cos(time * 0.1), 0, sin(time * 0.1)) * 260.0
			to = middle
		"run":
			at = Vector3(middle.x + sin(time * 0.35) * 200.0, 14.0, middle.z + 200.0 - time * 40.0)
			to = at + Vector3(sin(time * 0.8) * 20.0, -4.0, -30.0)
		_:
			# Standing in the busiest place, looking all around.
			at = busiest + Vector3(sin(time * 0.7), 0, cos(time * 0.7)) * 0.4
			to = at + Vector3(cos(time * 0.78 + 1.0), 0.02, sin(time * 0.78 + 1.0)) * 20.0
	camera.look_at_from_position(at, to)


func _finish() -> void:
	var report := {
		"graphics": RenderingServer.get_video_adapter_name(), "renderer": RenderingServer.get_current_rendering_method(),
		"driver": RenderingServer.get_current_rendering_driver_name(), "system": OS.get_name() + " " + OS.get_version(),
		"processor": OS.get_processor_name(), "threads": OS.get_processor_count(), "screen": str(get_window().size),
		"godot": Engine.get_version_info()["string"], "scenes": results,
	}
	var text := JSON.stringify(report, "\t")
	var saved := _save(text)
	if options.has("quit") or options.has("shot") or options.has("clip"):
		get_tree().quit()
		return
	var lines: Array[String] = ["Done. %s, %s" % [report["graphics"], report["renderer"]], ""]
	for r in results:
		lines.append("%4d a second   graphics %5.1f ms   %s" % [roundi(r["pictures_per_second"]), r["graphics_ms"], r["text"]])
	lines.append_array(["", "Saved: " + saved, "The results are on the clipboard too. Esc closes."])
	label.text = "\n".join(lines)
	DisplayServer.clipboard_set(text)


## Beside the program if that is allowed, otherwise in the program's own folder.
func _save(text: String) -> String:
	var folder := OS.get_executable_path().get_base_dir()
	if OS.get_name() == "macOS":
		folder = folder.get_base_dir().get_base_dir().get_base_dir()
	for f: String in [options.get("out", folder), OS.get_user_data_dir()]:
		var path := f.path_join("factory-benchmark-%s.json" % RenderingServer.get_current_rendering_method())
		var file := FileAccess.open(path, FileAccess.WRITE)
		if file != null:
			file.store_string(text)
			return path
	return "not possible"


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_tree().quit()


func _mean(list: PackedFloat32Array) -> float:
	var sum := 0.0
	for x in list:
		sum += x
	return sum / maxf(list.size(), 1.0)


func _part(list: PackedFloat32Array, part: float) -> float:
	if list.is_empty():
		return 0.0
	var sorted := list.duplicate()
	sorted.sort()
	return sorted[mini(int(sorted.size() * part), sorted.size() - 1)]
