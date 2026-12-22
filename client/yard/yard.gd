extends Node3D
## The forge yard: a place to stand in, not a factory yet. The wheel, gears, hammer and
## belts move by themselves here; nothing in it is known to the simulation.
##
## `assets/yard/` builds the models into `yard/made/`. Without them the yard stays empty.

const MODELS := "res://yard/made/yard.glb"
const PLAN := "res://yard/made/yard.json"
## Turns of the main shaft in radians a second. Everything else follows from the teeth.
const SPEED := 1.15
## Of goods on belts, in metres a second, and the room each one takes.
const BELT_SPEED := 0.9
const GOODS_APART := {"ore": 0.62, "bars": 0.95, "gears": 0.8, "bloom": 1.0}
## The hammer hangs this high before it falls, in radians.
const LIFTED := 0.3
const LAMP_SHADOWS := 2

var _moves: Array[Dictionary] = []
var _hammer: Node3D
var _belts: Array[Dictionary] = []
var _fires: Array[Dictionary] = []
var _sparks: GPUParticles3D
var _anvil: OmniLight3D
var _time := 0.0
var _beat := 0.0
var _beats := 1.0


func _ready() -> void:
	if not ResourceLoader.exists(MODELS):
		push_warning("No yard: see client/yard/README.md")
		return
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PLAN))
	var models: Node = (load(MODELS) as PackedScene).instantiate()
	add_child(models)
	var goods: Dictionary[String, Array] = {}
	for part: Node in models.get_children():
		var mesh := part as MeshInstance3D
		if mesh == null:
			continue
		for i in mesh.mesh.get_surface_count():
			mesh.set_surface_override_material(i, YardMaterials.of(mesh.mesh.surface_get_material(i).resource_name))
		if mesh.name.begins_with("goods_"):
			var kind := mesh.name.get_slice("_", 1)
			goods.get_or_add(kind, []).append(mesh.mesh)
			mesh.visible = false
		elif mesh.name == "hammer":
			_hammer = mesh
		elif plan.moves.has(String(mesh.name)):
			var move: Dictionary = plan.moves[String(mesh.name)]
			var axis := Vector3.RIGHT if move.axis == "x" else Vector3.BACK
			_moves.append({"node": mesh, "axis": axis, "turns": float(move.turns)})
			if mesh.name == "camshaft":
				# Four cams lift the hammer in each turn.
				_beats = absf(float(move.turns)) * 4.0 / TAU
	for belt: Dictionary in plan.belts:
		_lay(belt, goods[belt.goods])
	for lamp: Dictionary in plan.lights:
		_light(lamp)
	for effect: Dictionary in plan.fx:
		_effect(effect)


func _process(delta: float) -> void:
	_time += delta
	for move in _moves:
		(move.node as Node3D).basis = Basis(move.axis as Vector3, _time * SPEED * (move.turns as float))
	_strike()
	for belt in _belts:
		_carry(belt)
	for fire in _fires:
		var t: float = _time * 9.0 + (fire.phase as float)
		var flicker := 1.0 + 0.10 * sin(t) + 0.07 * sin(t * 2.3 + 1.0) + 0.05 * sin(t * 5.1)
		(fire.lamp as OmniLight3D).light_energy = (fire.energy as float) * flicker


## Slowly up on a cam, then down in one blow.
func _strike() -> void:
	if _hammer == null:
		return
	var before := _beat
	_beat = fmod(_time * SPEED * _beats, 1.0)
	var high := smoothstep(0.0, 0.8, _beat) if _beat < 0.86 else 1.0 - pow((_beat - 0.86) / 0.14, 2.0)
	_hammer.rotation.z = 0.12 + LIFTED * high
	if _beat < before and _sparks != null:
		_sparks.restart()
	if _anvil != null:
		_anvil.light_energy = 1.6 + 5.0 * exp(-_beat * 12.0)


func _lay(belt: Dictionary, meshes: Array) -> void:
	var curve := Curve3D.new()
	for p: Array in belt.points:
		curve.add_point(Vector3(p[0], p[1] + 0.02, p[2]))
	var apart: float = GOODS_APART[belt.goods]
	var count := int(curve.get_baked_length() / apart)
	var rows: Array[MultiMesh] = []
	for mesh: Mesh in meshes:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = mesh
		many.instance_count = int(count / float(meshes.size())) + 1
		rows.append(many)
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		for i in mesh.get_surface_count():
			node.material_override = YardMaterials.of(mesh.surface_get_material(i).resource_name)
		add_child(node)
	_belts.append({"curve": curve, "rows": rows, "count": count, "apart": apart, "kind": belt.goods})


func _carry(belt: Dictionary) -> void:
	var curve: Curve3D = belt.curve
	var rows: Array[MultiMesh] = belt.rows
	var count: int = belt.count
	var long := curve.get_baked_length()
	var gone: float = _time * BELT_SPEED / (belt.apart as float)
	for row in rows.size():
		for k in rows[row].instance_count:
			var i := k * rows.size() + row
			# Each piece keeps its number while it travels, so it does not change shape.
			var number := fposmod(i + gone, count)
			var at := number * long / count
			var trip := int(floorf((i + gone) / count))
			if i >= count:
				rows[row].set_instance_transform(k, Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO))
				continue
			var here := curve.sample_baked(at)
			var ahead := curve.sample_baked(minf(at + 0.1, long)) - curve.sample_baked(maxf(at - 0.1, 0.0))
			var basis := Basis.looking_at(ahead) * Basis(Vector3.UP, PI / 2.0)
			if belt.kind == "ore":
				basis = basis * Basis(Vector3.UP, (i * 7 + trip * 3) * 1.3)
			# Goods sink into the machine at both ends instead of popping.
			var size := clampf(minf(at, long - at) / 0.25, 0.02, 1.0)
			rows[row].set_instance_transform(k, Transform3D(basis.scaled(Vector3.ONE * size), here))


func _light(lamp: Dictionary) -> void:
	var o := OmniLight3D.new()
	o.position = _place(lamp.p)
	o.light_color = Color(lamp.c[0], lamp.c[1], lamp.c[2])
	o.light_energy = lamp.e
	o.omni_range = lamp.r
	o.omni_attenuation = 1.2
	o.shadow_enabled = lamp.e > 5.0
	o.distance_fade_enabled = true
	o.distance_fade_begin = 45.0
	o.distance_fade_length = 10.0
	add_child(o)
	if absf(o.position.x - 3.24) < 0.1:
		_anvil = o
	else:
		_fires.append({"lamp": o, "energy": o.light_energy, "phase": o.position.x * 3.0})


func _effect(effect: Dictionary) -> void:
	var size: float = effect.s
	match effect.k as String:
		"flame":
			var card := MeshInstance3D.new()
			var quad := QuadMesh.new()
			quad.size = Vector2(size * 1.0, size * 1.5)
			quad.center_offset = Vector3(0, size * 0.3, 0)
			var look := ShaderMaterial.new()
			look.shader = preload("res://yard/flame.gdshader")
			quad.material = look
			card.mesh = quad
			card.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			card.position = _place(effect.p)
			card.set_instance_shader_parameter("phase", card.position.x)
			add_child(card)
		"spark":
			_sparks = _particles("spark")
			_sparks.position = _place(effect.p)
		"mist":
			_particles("mist").position = _place(effect.p)
		"smoke":
			# The plan holds nine puffs for a still picture; the first one is the chimney.
			if not has_node("Smoke"):
				var smoke := _particles("smoke")
				smoke.name = "Smoke"
				smoke.position = _place(effect.p)


func _particles(kind: String) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	var how := ParticleProcessMaterial.new()
	var quad := QuadMesh.new()
	var look := StandardMaterial3D.new()
	look.vertex_color_use_as_albedo = true
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.billboard_keep_scale = true
	if kind == "spark":
		p.amount = 60
		p.lifetime = 0.9
		p.one_shot = true
		p.explosiveness = 0.97
		quad.size = Vector2(0.014, 0.10)
		look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		look.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED
		look.cull_mode = BaseMaterial3D.CULL_DISABLED
		look.albedo_color = Color(9, 4.2, 1.1)
		how.particle_flag_align_y = true
		how.direction = Vector3(0, 0.7, 0)
		how.spread = 80.0
		how.initial_velocity_min = 1.0
		how.initial_velocity_max = 4.6
		how.gravity = Vector3(0, -8, 0)
		how.scale_min = 0.4
		how.scale_max = 1.2
		how.collision_mode = ParticleProcessMaterial.COLLISION_DISABLED
	else:
		var smoke := kind == "smoke"
		p.amount = 70 if smoke else 26
		p.lifetime = 11.0 if smoke else 1.8
		p.preprocess = p.lifetime
		p.visibility_aabb = AABB(Vector3(-15, -2, -15), Vector3(30, 25, 30))
		quad.size = Vector2.ONE * (1.5 if smoke else 1.1)
		look.albedo_texture = YardMaterials.picture("smoke")
		look.roughness = 1.0
		look.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
		look.proximity_fade_enabled = true
		look.proximity_fade_distance = 0.6
		how.angle_min = -180.0
		how.angle_max = 180.0
		how.angular_velocity_min = -12.0
		how.angular_velocity_max = 12.0
		how.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		how.emission_sphere_radius = 0.35 if smoke else 0.6
		how.direction = Vector3.UP
		how.spread = 12.0 if smoke else 60.0
		how.initial_velocity_min = 0.9 if smoke else 0.2
		how.initial_velocity_max = 1.5 if smoke else 0.7
		# The wind takes it along.
		how.gravity = Vector3(0.16, 0.03, 0.02) if smoke else Vector3.ZERO
		how.turbulence_enabled = smoke
		how.turbulence_noise_strength = 0.5
		how.turbulence_noise_scale = 3.0
		how.turbulence_influence_min = 0.02
		how.turbulence_influence_max = 0.06
		var grow := Curve.new()
		grow.add_point(Vector2(0, 0.45 if smoke else 0.6))
		grow.add_point(Vector2(1, 3.4 if smoke else 1.4))
		grow.max_value = 4.0
		var grows := CurveTexture.new()
		grows.curve = grow
		how.scale_curve = grows
		var fade := Gradient.new()
		var color := Color(0.23, 0.21, 0.21) if smoke else Color(0.9, 0.95, 1.0)
		fade.set_color(0, Color(color, 0.0))
		fade.set_color(1, Color(color.lightened(0.3), 0.0))
		fade.add_point(0.08, Color(color, 0.75 if smoke else 0.22))
		fade.add_point(0.5, Color(color.lightened(0.15), 0.32 if smoke else 0.14))
		var fades := GradientTexture1D.new()
		fades.gradient = fade
		how.color_ramp = fades
	quad.material = look
	p.draw_pass_1 = quad
	p.process_material = how
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)
	return p


func _place(p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2])
