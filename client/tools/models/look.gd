extends SceneTree
# Shows finished models in Godot, turning as in the game, and saves pictures of them.
# Used by assets/source/models/look.py:
# godot --path client --script tools/look.gd -- SCENE.json OUT_PREFIX FRAMES
# Scene: {"models": dir, "size": [w, h], "eye": [x, y, z], "look": [...], "fov": 45, "orbit": degrees over the
# clip, "turns": turns of the drive shaft over the clip, "things": [[id, level, x, y, z, turn], ...]}
# "yard": folder with the pictures of the forge yard example, for ground, grass, flames and smoke.
# Positions in the scene file are in the axes of the modelling scripts: x east, y north, z up.

var moving := []
var kit: ShaderMaterial
var smoke := []
var lamps := []
var yard := ""
var models := ""
var line := []          # all things, in the order given
var goods := []
var path := []          # [place, kind of good from here on, glow]
var puff: ImageTexture
var flame: ImageTexture
var spark := GradientTexture2D.new()
var chance := RandomNumberGenerator.new()
var level_shown := 0.6


func _initialize() -> void:
	run.call_deferred()


func place(a: Array, i: int) -> Vector3:
	return Vector3(a[i], a[i + 2], -a[i + 1])


func picture(dir: String, name: String, normal := false) -> ImageTexture:
	var image := Image.load_from_file(dir + "/kit_" + name + ".png")
	image.generate_mipmaps(normal)
	return ImageTexture.create_from_image(image)


func make_material(dir: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://tools/models/kit_surface.gdshader")
	m.set_shader_parameter("colour_map", picture(dir, "colour"))
	m.set_shader_parameter("normal_map", picture(dir, "normal", true))
	m.set_shader_parameter("orm_map", picture(dir, "orm"))
	m.set_shader_parameter("glow_map", picture(dir, "glow"))
	return m


func dress(node: Node, level: int, root: Node3D) -> void:
	for child in node.get_children():
		dress(child, level, root)
	if node is MeshInstance3D:
		for i in node.mesh.get_surface_count():
			node.mesh.surface_set_material(i, kit)
		var extras: Dictionary = node.get_meta("extras", {})
		if extras.has("motion"):
			moving.append([node, extras, node.transform])
	elif node.get_parent() == root and str(node.name).get_slice("_lod", str(node.name).get_slice_count("_lod") - 1).is_valid_int():
		node.visible = str(node.name).ends_with("_lod%d" % level)
	elif str(node.name).begins_with("light_"):
		var lamp := OmniLight3D.new()
		var main := str(node.name).ends_with("_1")
		lamp.light_color = Color(1.0, 0.46, 0.16)
		lamp.light_energy = 7.0 if main else 0.9
		lamp.omni_range = 8.0 if main else 2.5
		lamp.set_meta("energy", lamp.light_energy)
		lamp.shadow_enabled = true
		node.add_child(lamp)
		lamps.append(lamp)
	elif str(node.name).begins_with("fire_") and flame:
		for i in 30:
			var q := card(flame, Vector2(0.34, 0.72) * chance.randf_range(0.7, 1.25), true)
			q.material_override.albedo_color = Color(1.5, 0.95, 0.5)
			node.add_child(q)
			var at := Vector3((-1.0 if i % 2 else 1.0) * chance.randf_range(0.08, 0.42), chance.randf_range(0.05, 0.25), chance.randf_range(-0.7, 0.35))
			smoke.append([q, "flame", at, chance.randf(), node])
		for i in 34:
			var s := card(spark, Vector2(0.03, 0.045) * chance.randf_range(0.6, 1.4), true)
			s.material_override.albedo_color = Color(6.0, 2.4, 0.6)
			node.add_child(s)
			smoke.append([s, "spark", Vector3(chance.randf_range(-0.7, 0.7), chance.randf_range(0.5, 1.5), chance.randf_range(-1.7, -0.6)), chance.randf(), node])
	elif str(node.name).begins_with("smoke_") and puff:
		for i in 26:
			var q := card(puff, Vector2.ONE, false)
			q.material_override = q.material_override.duplicate()
			node.add_child(q)
			smoke.append([q, "smoke", Vector3(chance.randf_range(-1, 1), chance.randf_range(-1, 1), chance.randf_range(-1, 1)), (i + chance.randf() * 0.6) / 26.0, node])


func card(texture: Texture2D, size: Vector2, light: bool) -> MeshInstance3D:
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.billboard_keep_scale = true
	m.albedo_texture = texture
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if light else BaseMaterial3D.SHADING_MODE_PER_VERTEX
	if light:
		m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	else:
		m.proximity_fade_enabled = true
		m.proximity_fade_distance = 0.6
	var mesh := QuadMesh.new()
	mesh.size = size
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


# Flames, sparks and smoke at the marks in the models. Seconds count from the start of the clip.
func burn(seconds: float) -> void:
	for l in lamps:
		l.light_energy = float(l.get_meta("energy")) * (1.0 + sin(seconds * 11.0) * 0.1 + sin(seconds * 27.0) * 0.08)
	for s in smoke:
		var node: MeshInstance3D = s[0]
		var a: Vector3 = s[2]
		var life: float
		match s[1]:
			"flame":
				life = sin(seconds * 9.0 + float(s[3]) * 20.0) * 0.5 + 0.5
				node.position = a + Vector3(0, 0.12 * life, 0)
				node.scale = Vector3(1.0 - 0.15 * life, 0.8 + 0.45 * life, 1)
			"spark":
				life = fmod(seconds * 0.7 + float(s[3]), 1.0)
				node.position = Vector3(a.x * life * 1.2, a.y * life * 1.6 - life * life * 1.1, a.z * life * 1.1 - 0.4)
				node.scale = Vector3.ONE * (1.0 - life * 0.7)
			"smoke":
				life = fmod(seconds * 0.11 + float(s[3]), 1.0)
				node.position = Vector3(life * life * 2.6 + a.x * life * 0.5, life * 5.2, -life * life * 1.2 + a.z * life * 0.5)
				node.scale = Vector3.ONE * (0.8 + life * 2.6)
				var grey := lerpf(0.16, 0.42, life)
				node.material_override.albedo_color = Color(grey, grey * 0.95, grey * 0.93, 0.55 * (1.0 - life) * smoothstep(0.0, 0.06, life))


# A heavy stroke: slowly up during 68% of the turn, falling until 84%, then at rest.
func stroke(turn: float) -> float:
	var t := fposmod(turn, 1.0)
	if t < 0.68:
		return smoothstep(0.0, 0.68, t)
	return 1.0 - pow(clampf((t - 0.68) / 0.16, 0.0, 1.0), 2.0)


func move(turn: float) -> void:
	for m in moving:
		var node: MeshInstance3D = m[0]
		var e: Dictionary = m[1]
		var a: Array = e.get("axis", [1, 0, 0])
		var axis := Vector3(a[0], a[1], a[2])
		var start: Transform3D = m[2]
		var angle := TAU * turn * float(e.get("turns", 0))
		var wave := stroke(angle / TAU + float(e.get("phase", 0)) / 360.0)
		if e.get("even", false):
			wave = 0.5 + 0.5 * sin(angle + deg_to_rad(float(e.get("phase", 0))))
		match e.motion:
			"spin":
				node.transform = start * Transform3D(Basis(axis, angle), Vector3.ZERO)
			"swing":
				node.transform = start * Transform3D(Basis(axis, deg_to_rad(float(e.amplitude) * wave)), Vector3.ZERO)
			"slide":
				node.transform = start * Transform3D(Basis.IDENTITY, axis * float(e.amplitude) * wave)
			"level":
				node.transform = start * Transform3D(Basis.IDENTITY, axis * float(e.amplitude) * level_shown)
			"open":
				node.transform = start * Transform3D(Basis(axis, deg_to_rad(float(e.amplitude) * level_shown)), Vector3.ZERO)
			"signal":
				node.transform = start * Transform3D(Basis(axis, deg_to_rad(-35.0 * float(e.get("side", 1)))), Vector3.ZERO)


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var scene: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var frames := int(args[2])
	var dir: String = scene.models
	models = dir
	kit = make_material(dir)
	chance.seed = 4
	level_shown = scene.get("open", 0.6)
	yard = scene.get("yard", "")
	spark.fill = GradientTexture2D.FILL_RADIAL
	spark.fill_from = Vector2(0.5, 0.5)
	spark.fill_to = Vector2(1.0, 0.5)
	spark.gradient = Gradient.new()
	spark.gradient.set_color(0, Color.WHITE)
	spark.gradient.set_color(1, Color(1, 1, 1, 0))
	if yard != "":
		puff = ImageTexture.create_from_image(Image.load_from_file(yard + "/smoke.png"))
		flame = ImageTexture.create_from_image(Image.load_from_file(yard + "/flame.png"))
	var view := SubViewport.new()
	view.size = Vector2i(scene.size[0], scene.size[1])
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.msaa_3d = Viewport.MSAA_4X
	view.positional_shadow_atlas_size = 2048
	root.add_child(view)
	for t in scene.things:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(dir + "/" + t[0] + ".glb", state) != OK:
			push_error("cannot load " + t[0])
			quit(1)
			return
		var model: Node3D = doc.generate_scene(state)
		view.add_child(model)
		dress(model, int(t[1]), model)
		model.position = place(t, 2)
		if t.size() > 5:
			model.rotation.y = deg_to_rad(t[5])
		line.append(model)
	surroundings(view)
	if not scene.get("flow", []).is_empty():
		lay_path(view, scene.flow, scene.ends)
	var camera := Camera3D.new()
	camera.fov = scene.get("fov", 45)
	view.add_child(camera)
	var eye := place(scene.eye, 0)
	var look := place(scene.look, 0)
	for f in frames:
		var part := float(f) / frames
		var from := look + (eye - look).rotated(Vector3.UP, deg_to_rad(float(scene.get("orbit", 0)) * part))
		camera.look_at_from_position(from, look)
		burn(3.0 + f / 24.0)
		carry(f / 24.0)
		move(float(scene.get("start", 0.1)) + float(scene.get("turns", 1)) * part)
		for i in (4 if f == 0 else 1):
			await RenderingServer.frame_post_draw
		view.get_texture().get_image().save_jpg("%s%04d.jpg" % [args[1], f], 0.92)
	quit()


func outside(name: String, normal := false) -> ImageTexture:
	var image := Image.load_from_file(yard + "/" + name + ".png")
	image.generate_mipmaps(normal)
	return ImageTexture.create_from_image(image)


# Evening light and trodden ground, as in the example picture of the forge yard.
func surroundings(view: SubViewport) -> void:
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(400, 400)
	ground.mesh = plane
	ground.position.y = -0.004
	if yard != "":
		var earth := ShaderMaterial.new()
		earth.shader = load("res://tools/models/yard_ground.gdshader")
		for n in ["ground", "grass"]:
			earth.set_shader_parameter(n + "_colour", outside(n + "_a"))
			earth.set_shader_parameter(n + "_normal", outside(n + "_n", true))
		plane.material = earth
		grass(view)
		firs(view)
		cobbles(view)
	else:
		var earth := StandardMaterial3D.new()
		earth.albedo_color = Color(0.27, 0.29, 0.17)
		earth.roughness = 1.0
		plane.material = earth
	view.add_child(ground)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-15, -58, 0)
	sun.light_color = Color(1.0, 0.70, 0.44)
	sun.light_energy = 4.0
	sun.light_angular_distance = 0.25
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60
	view.add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-40, 60, 0)
	fill.light_color = Color(0.62, 0.74, 1.0)
	fill.light_energy = 0.30
	fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	view.add_child(fill)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var air := ShaderMaterial.new()
	air.shader = load("res://tools/models/evening_sky.gdshader")
	sky.sky_material = air
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 0.92
	env.glow_enabled = true
	env.glow_intensity = 0.95
	env.glow_bloom = 0.03
	env.glow_hdr_threshold = 1.35
	env.ssao_enabled = true
	env.ssao_radius = 1.1
	env.ssao_intensity = 2.4
	env.fog_enabled = true
	env.fog_light_color = Color(0.40, 0.36, 0.42)
	env.fog_density = 0.0055
	env.fog_sky_affect = 0.12
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.14
	env.adjustment_saturation = 1.08
	world.environment = env
	view.add_child(world)


func grass(view: SubViewport) -> void:
	var m := StandardMaterial3D.new()
	m.albedo_texture = outside("blade")
	m.albedo_color = Color(0.62, 0.72, 0.42)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.4
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 1.0
	m.backlight_enabled = true
	m.backlight = Color(0.10, 0.12, 0.04)
	var quad := QuadMesh.new()
	quad.size = Vector2(0.55, 0.42)
	quad.center_offset = Vector3(0, 0.2, 0)
	quad.material = m
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = quad
	many.instance_count = 9000
	for i in many.instance_count:
		var r := 4.5 + 34.0 * pow(chance.randf(), 1.4)
		var a := chance.randf() * TAU
		var p := Vector3(cos(a) * r, 0, sin(a) * r)
		var patch := sin(p.x * 0.7 + sin(p.z * 0.9)) + sin(p.z * 1.3 + p.x * 0.5) * 0.6
		var size := chance.randf_range(0.5, 1.2) * (1.0 if patch > 0.1 or r > 13.0 else 0.0)
		many.set_instance_transform(i, Transform3D(Basis(Vector3.UP, chance.randf() * TAU).scaled(Vector3.ONE * size), p))
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view.add_child(node)


func scatter(view: SubViewport, mesh: Mesh, places: Array, colours := [], shadow := true) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = not colours.is_empty()
	many.mesh = mesh
	many.instance_count = places.size()
	for i in places.size():
		many.set_instance_transform(i, places[i])
		if many.use_colors:
			many.set_instance_color(i, colours[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	if not shadow:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view.add_child(node)


# Paving around the machine, one model laid many times.
func cobbles(view: SubViewport) -> void:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if not FileAccess.file_exists(models + "/cobble.glb") or doc.append_from_file(models + "/cobble.glb", state) != OK:
		return
	var stone: Mesh = null
	for n in doc.generate_scene(state).find_children("*", "MeshInstance3D", true, false):
		stone = n.mesh if stone == null else stone
	stone.surface_set_material(0, kit)
	var places := []
	var colours := []
	for row in range(-26, 27):
		for col in range(-24, 25):
			var x := col * 0.58 + (0.29 if row % 2 else 0.0) + chance.randf_range(-0.03, 0.03)
			var z := row * 0.505 + chance.randf_range(-0.02, 0.02)
			var far := Vector2(x, z).length()
			if far > 7.0 + chance.randf() * 5.0 or (absf(x) < 2.85 and absf(z) < 2.4) or chance.randf() < 0.03:
				continue
			var turn := Basis.from_euler(Vector3(chance.randf_range(-0.03, 0.03), chance.randf_range(-0.05, 0.05), chance.randf_range(-0.03, 0.03)))
			places.append(Transform3D(turn, Vector3(x, chance.randf_range(-0.045, -0.02), z)))
			var shade := chance.randf_range(0.42, 0.78)
			colours.append(Color(shade, shade * 0.97, shade * 0.93))
	scatter(view, stone, places, colours)


# Dark wood behind the yard: cards with needles around a trunk.
func firs(view: SubViewport) -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for ring in 17:
		var y := 1.5 + ring * 0.56
		var reach := 2.9 * pow(1.0 - (y - 1.2) / 10.4, 0.85) + 0.12
		var first := chance.randf() * TAU
		for k in 7:
			var a := first + k * TAU / 7.0
			var out := Vector3(cos(a), 0, sin(a))
			var side := Vector3(-sin(a), 0, cos(a)) * reach * 0.42
			var tip := out * reach + Vector3(0, y - reach * 0.32, 0)
			var foot := Vector3(0, y + reach * 0.08, 0)
			var shade := Color.WHITE * chance.randf_range(0.7, 1.15)
			for c in [[foot - side, 0, 0], [foot + side, 1, 0], [tip + side, 1, 1], [foot - side, 0, 0], [tip + side, 1, 1], [tip - side, 0, 1]]:
				tool.set_color(shade)
				tool.set_normal((out + Vector3.UP).normalized())
				tool.set_uv(Vector2(c[2], c[1]))
				tool.add_vertex(c[0])
	var m := StandardMaterial3D.new()
	m.albedo_texture = outside("needle")
	m.albedo_color = Color(0.85, 1.0, 0.75)
	m.vertex_color_use_as_albedo = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	m.alpha_scissor_threshold = 0.4
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 1.0
	tool.set_material(m)
	var places := []
	while places.size() < 420:
		var a := chance.randf() * TAU
		var r := chance.randf_range(24.0, 80.0)
		var size := chance.randf_range(0.7, 1.35)
		places.append(Transform3D(Basis(Vector3.UP, chance.randf() * TAU).scaled(Vector3.ONE * size),
				Vector3(cos(a) * r, maxf(0.0, r - 40.0) * 0.12, sin(a) * r)))
	scatter(view, tool.commit(), places, [], false)


# Goods that ride through every machine with way_ marks, from south to north, and change on the way.
func lay_path(view: SubViewport, kinds: Array, ends: Array) -> void:
	var machines := line.filter(func(m: Node3D) -> bool: return m.find_child("way_*_1_1", true, false) != null)
	machines.sort_custom(func(a: Node3D, b: Node3D) -> bool: return a.position.z > b.position.z)
	var kind := 0
	path.append([Vector3(0, 1, -ends[0]), 0, 0.0])
	for m: Node3D in machines:
		for word in ["in", "out"]:
			if word == "out" and m.has_node("port_belt_in_1"):
				kind = mini(kind + 1, kinds.size() - 1)
			if word == "in" and m.has_node("port_belt_in_1"):
				path.append([m.get_node("port_belt_in_1").global_position, kind, 0.0])
			var i := 1
			while m.has_node("way_%s_1_%d" % [word, i]):
				var n: Node3D = m.get_node("way_%s_1_%d" % [word, i])
				if path.size() == 1 and not m.has_node("port_belt_in_1"):
					path.clear()
				path.append([n.global_position, kind, float(n.get_meta("extras", {}).get("hot", 0.0))])
				i += 1
			if word == "out" and m.has_node("port_belt_out_1"):
				path.append([m.get_node("port_belt_out_1").global_position, kind, 0.15 if path[-1][2] > 0 else 0.0])
	path.append([Vector3(0, 1, -ends[1]), kind, 0.0])
	var total := 0.0
	for i in path.size() - 1:
		total += path[i][0].distance_to(path[i + 1][0])
	for k in int(total / 0.95):
		var set_of := []
		for name in kinds:
			var doc := GLTFDocument.new()
			var state := GLTFState.new()
			doc.append_from_file(models + "/" + name + ".glb", state)
			var good: Node3D = doc.generate_scene(state)
			view.add_child(good)
			dress(good, 0, good)
			good.rotation.y = (k * 1.7 if name == kinds[0] else 0.0)
			set_of.append(good)
		goods.append(set_of)


func carry(seconds: float) -> void:
	var total := 0.0
	for i in path.size() - 1:
		total += path[i][0].distance_to(path[i + 1][0])
	for k in goods.size():
		var left := fmod(k * total / goods.size() + seconds * 0.6, total)
		for i in path.size() - 1:
			var step: float = path[i][0].distance_to(path[i + 1][0])
			if left > step:
				left -= step
				continue
			var part := left / maxf(step, 0.001)
			for j in goods[k].size():
				var good: Node3D = goods[k][j]
				good.visible = j == path[i][1]
				good.position = path[i][0].lerp(path[i + 1][0], part)
				for mesh in good.find_children("*", "MeshInstance3D", true, false):
					mesh.set_instance_shader_parameter("hot", lerpf(path[i][2], path[i + 1][2], part))
			break
