extends Node3D
## Sound, dust and the small knock when a piece of building lands or is taken away.

## Something heavy hit the ground. `strength` is 0 to 1, already less when far away.
signal knocked(strength: float)

const SOUNDS := "res://game/feel/sounds/%s_%d.wav"
const VERSIONS := 3
const VOICES := 12
const PUFFS := 12
const POINTS := 128
const HEARD := 45.0
## Cubic metres of a piece that sounds as heavy as it gets.
const HEAVY := 60.0

var _waiting: Array[Dictionary] = []
var _voices: Array[AudioStreamPlayer3D] = []
var _puffs: Array[GPUParticles3D] = []
var _next_voice := 0
var _next_puff := 0
# What was built, because a piece that is gone is no longer in `Core.things`.
var _known: Dictionary[int, Dictionary] = {}
var _edges: Dictionary[Vector2, Texture2D] = {}
var _sounds: Dictionary[String, AudioStream] = {}


func _ready() -> void:
	for name_of: String in ["timber", "heavy", "belt", "away", "turn", "refuse"]:
		for i in VERSIONS:
			var path := SOUNDS % [name_of, i + 1]
			_sounds["%s_%d" % [name_of, i]] = load(path)
	for i in VOICES:
		var voice := AudioStreamPlayer3D.new()
		voice.unit_size = 6.0
		voice.max_distance = HEARD
		add_child(voice)
		_voices.append(voice)
	for i in PUFFS:
		_puffs.append(_make_puff())
	Core.updated.connect(_on_frame)


func _on_frame(frame: CoreFrame) -> void:
	for thing in frame.built:
		_known[thing.entity] = thing
	var after := Settling.lands_after(frame)
	for entity in after:
		if _known.has(entity):
			_waiting.append({"left": after[entity], "thing": _known[entity]})
	for entity in frame.gone:
		if _known.has(entity):
			_taken_away(_known[entity])
			_known.erase(entity)

	var delta := get_process_delta_time()
	for one in _waiting:
		one.left -= delta
		if one.left <= 0.0:
			_lands(one.thing)
	_waiting = _waiting.filter(func(one: Dictionary) -> bool: return one.left > 0.0)


func _lands(thing: Dictionary) -> void:
	if thing.kind == "line":
		var points: PackedVector3Array = thing.points
		_play("belt", points[points.size() - 1], 1.0)
		return
	var size: Vector3 = thing.size
	var weight := clampf(size.x * size.y * size.z / HEAVY, 0.0, 1.0)
	_play("heavy" if weight > 0.15 else "timber", thing.pos, 1.12 - 0.24 * weight)
	_puff(thing, 0.35 + 0.65 * weight)
	var eyes := get_viewport().get_camera_3d()
	if eyes != null:
		var near := 1.0 - clampf(eyes.global_position.distance_to(thing.pos) / 14.0, 0.0, 1.0)
		if near > 0.0:
			knocked.emit(near * (0.25 + 0.75 * weight))


func _taken_away(thing: Dictionary) -> void:
	if thing.kind == "line":
		var points: PackedVector3Array = thing.points
		_play("away", (points[0] + points[points.size() - 1]) / 2.0, 1.1)
	else:
		_play("away", thing.pos, 1.0)
		_puff(thing, 0.4)


## A small click in the hands: a piece turned, moved a step or refused.
func tick(name_of: String) -> void:
	var eyes := get_viewport().get_camera_3d()
	if eyes != null:
		_play(name_of, eyes.global_position - eyes.global_basis.z, 1.0, -9.0)


func _play(name_of: String, place: Vector3, pitch: float, loud := 0.0) -> void:
	var voice := _voices[_next_voice]
	_next_voice = (_next_voice + 1) % VOICES
	voice.stream = _sounds["%s_%d" % [name_of, randi() % VERSIONS]]
	voice.global_position = place
	voice.pitch_scale = pitch * randf_range(0.97, 1.03)
	voice.volume_db = loud
	voice.play()


## Dust pressed out from under the piece, low over the ground.
func _puff(thing: Dictionary, strength: float) -> void:
	var puff := _puffs[_next_puff]
	_next_puff = (_next_puff + 1) % PUFFS
	var size: Vector3 = thing.size
	puff.global_transform = Transform3D(Basis(Vector3.UP, thing.turn), (thing.pos as Vector3) + Vector3.UP * 0.06)
	var how := puff.process_material as ParticleProcessMaterial
	how.emission_point_texture = _edge(size)
	how.radial_velocity_min = 0.6 + 0.8 * strength
	how.radial_velocity_max = 1.6 + 3.0 * strength
	puff.amount_ratio = clampf((size.x + size.z) / 12.0, 0.15, 1.0)
	puff.restart()


## Places all along the foot of a piece of this size. Made once for each size.
func _edge(size: Vector3) -> Texture2D:
	var foot := Vector2(size.x, size.z)
	if not _edges.has(foot):
		var image := Image.create(POINTS, 1, false, Image.FORMAT_RGBF)
		for i in POINTS:
			var along := float(i) / POINTS * (foot.x + foot.y) * 2.0
			var at := Vector2(along, 0)
			if along > foot.x * 2.0 + foot.y:
				at = Vector2(0, foot.x * 2.0 + foot.y * 2.0 - along)
			elif along > foot.x + foot.y:
				at = Vector2(foot.x * 2.0 + foot.y - along, foot.y)
			elif along > foot.x:
				at = Vector2(foot.x, along - foot.x)
			at -= foot / 2.0
			image.set_pixel(i, 0, Color(at.x, 0, at.y))
		_edges[foot] = ImageTexture.create_from_image(image)
	return _edges[foot]


func _make_puff() -> GPUParticles3D:
	var puff := GPUParticles3D.new()
	puff.one_shot = true
	puff.emitting = false
	puff.amount = 110
	puff.lifetime = 1.3
	puff.explosiveness = 1.0
	puff.visibility_aabb = AABB(Vector3(-8, -1, -8), Vector3(16, 5, 16))

	var how := ParticleProcessMaterial.new()
	how.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_POINTS
	how.emission_point_count = POINTS
	how.direction = Vector3.UP
	how.spread = 60.0
	how.initial_velocity_min = 0.1
	how.initial_velocity_max = 0.45
	how.gravity = Vector3(0, -0.12, 0)
	how.damping_min = 2.2
	how.damping_max = 3.4
	how.angle_max = 360.0
	how.scale_min = 0.5
	how.scale_max = 1.2
	var grow := Curve.new()
	grow.add_point(Vector2(0, 0.35))
	grow.add_point(Vector2(1, 1))
	how.scale_curve = CurveTexture.new()
	(how.scale_curve as CurveTexture).curve = grow
	var fade := Gradient.new()
	fade.offsets = [0.0, 0.08, 1.0]
	fade.colors = [Color(1, 1, 1, 0), Color(1, 1, 1, 0.4), Color(1, 1, 1, 0)]
	how.color_ramp = GradientTexture1D.new()
	(how.color_ramp as GradientTexture1D).gradient = fade
	puff.process_material = how

	var quad := QuadMesh.new()
	quad.size = Vector2(0.9, 0.9)
	quad.material = _dust()
	puff.draw_pass_1 = quad
	add_child(puff)
	return puff


static func _dust() -> StandardMaterial3D:
	var round_edge := Gradient.new()
	round_edge.offsets = [0.0, 0.45, 1.0]
	round_edge.colors = [Color(1, 1, 1, 1), Color(1, 1, 1, 0.35), Color(1, 1, 1, 0)]
	var picture := GradientTexture2D.new()
	picture.gradient = round_edge
	picture.fill = GradientTexture2D.FILL_RADIAL
	picture.fill_from = Vector2(0.5, 0.5)
	picture.fill_to = Vector2(1.0, 0.5)
	picture.width = 64
	picture.height = 64
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = picture
	m.albedo_color = Color(0.8, 0.7, 0.57)
	m.vertex_color_use_as_albedo = true
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.billboard_keep_scale = true
	m.roughness = 1.0
	m.proximity_fade_enabled = true
	m.proximity_fade_distance = 0.35
	return m
