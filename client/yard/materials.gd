class_name YardMaterials
## The materials of the yard by name. Wear and dirt come from colours in the model, so one
## material serves everything made of it.

const FOLDER := "res://yard/made/textures/"
const LEAFY := ["leaf", "needle", "blade"]

static var _made: Dictionary[String, Material] = {}


static func of(name: String) -> Material:
	if not _made.has(name):
		_made[name] = _make(name)
	return _made[name]


static func picture(name: String) -> Texture2D:
	return load(FOLDER + name + ".png") as Texture2D


static func _make(name: String) -> Material:
	var m: StandardMaterial3D
	match name:
		"steel":
			m = _solid("iron", Color(1.18, 1.19, 1.22), 0.42, 0.22)
		"brass":
			m = _solid("iron", Color(1.35, 0.92, 0.38), 0.5, 0.3)
		"mail":
			m = _solid("cloth", Color(0.9, 0.9, 0.95), 0.55, 2.2)
			m.uv1_scale = Vector3(3, 3, 3)
		"void":
			m = StandardMaterial3D.new()
			m.albedo_color = Color(0.01, 0.01, 0.012)
			m.roughness = 1.0
		"glow":
			var hot := ShaderMaterial.new()
			hot.shader = preload("res://yard/embers.gdshader")
			return hot
		"cloth", "ban0", "ban1", "ban2":
			var cloth := ShaderMaterial.new()
			cloth.shader = preload("res://yard/cloth.gdshader")
			cloth.set_shader_parameter("picture", picture("cloth_a" if name == "cloth" else name))
			cloth.set_shader_parameter("weave", picture("cloth_n"))
			cloth.set_shader_parameter("tint", 2.0 if name == "cloth" else 1.0)
			cloth.set_shader_parameter("flutter", 1.0 if name == "cloth" else 0.25)
			return cloth
		"water", "fall":
			var water := ShaderMaterial.new()
			water.shader = preload("res://yard/water.gdshader")
			water.set_shader_parameter("ripples", picture("water_n"))
			water.set_shader_parameter("falling", name == "fall")
			return water
		_:
			m = _worn(name)
	return m


static func _worn(name: String) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = picture(name + "_a")
	# Colours in the model run to twice full, so they are stored at half.
	m.albedo_color = Color(2, 2, 2)
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = false
	m.normal_enabled = true
	m.normal_texture = picture(name + "_n")
	var rest := picture(name + "_o")
	m.ao_enabled = true
	m.ao_texture = rest
	m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.roughness_texture = rest
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	m.metallic_texture = rest
	m.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
	m.metallic = 1.0
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m


## Bare metal: the relief of another material, without its colour.
static func _solid(relief: String, color: Color, rough: float, depth: float) -> StandardMaterial3D:
	var m := _worn(relief)
	m.albedo_texture = null
	m.albedo_color = color
	m.metallic_texture = null
	m.roughness = rough
	m.normal_scale = depth
	return m
