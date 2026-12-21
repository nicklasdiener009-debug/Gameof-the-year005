extends Node3D
## Ground and light for the yard until the world area brings the real valley.

const EARTH := """
shader_type spatial;
uniform sampler2D ga : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gn : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D ra : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D rn : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 middle;
varying vec3 w;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - middle; }
float h(vec2 p) { return sin(p.x * .7 + sin(p.y * .9)) * .5 + sin(p.y * 1.3 + p.x * .5) * .3 + sin(p.x * 2.9 - p.y * 2.1) * .2; }
void fragment() {
	float n = h(w.xz);
	float g = smoothstep(7.4, 9.4, length(vec2(w.x * .62, (w.z + 1.) * .8)) + n * 1.6);
	g *= 1. - smoothstep(2.6, 1.4, abs(w.x - 1. + n * .4)) * .9;
	vec3 a = texture(ra, w.xz / 4.).rgb * .75;
	vec3 b = texture(ga, w.xz / 3.1).rgb * mix(.75, 1.15, .5 + .5 * h(w.xz * .23));
	ALBEDO = mix(a, b, g);
	ROUGHNESS = .93;
	SPECULAR = .3;
	NORMAL_MAP = mix(texture(rn, w.xz / 4.).rgb, texture(gn, w.xz / 3.1).rgb, g);
}
"""
const SKY := """
shader_type sky;
float ha(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }
float no(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
	return mix(mix(ha(i), ha(i + vec2(1, 0)), f.x), mix(ha(i + vec2(0, 1)), ha(i + 1.), f.x), f.y); }
float fb(vec2 p) { float s = 0., a = .5; for (int i = 0; i < 6; i++) { s += a * no(p); p = p * 2.03 + 7.; a *= .5; } return s; }
void sky() {
	float y = max(EYEDIR.y, 0.);
	vec3 c = mix(vec3(1.05, .70, .42), vec3(.42, .52, .68), smoothstep(0., .30, y));
	c = mix(c, vec3(.16, .28, .52), smoothstep(.25, .9, y));
	float s = max(dot(EYEDIR, LIGHT0_DIRECTION), 0.);
	c += vec3(1., .55, .22) * (pow(s, 8.) * .35 + pow(s, 120.) * 1.2);
	vec2 q = EYEDIR.xz / (y + .13);
	float d = smoothstep(.46, .74, fb(q * 1.15 + 3.));
	float d2 = fb(q * 1.15 + 3. + LIGHT0_DIRECTION.xz * .12);
	vec3 cl = mix(vec3(.46, .42, .50), vec3(1.35, .95, .66), clamp((d2 - .3) + pow(s, 3.) * .5, 0., 1.));
	COLOR = EYEDIR.y < 0. ? vec3(.25, .22, .18) : mix(c, cl, d * .85 * smoothstep(0., .12, y));
}
"""


func _ready() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-19, -76, 0)
	sun.light_color = Color(1, 0.74, 0.48)
	sun.light_energy = 4.4
	sun.light_angular_distance = 0.6
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 70.0
	add_child(sun)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-40, 20, 0)
	fill.light_color = Color(0.6, 0.72, 1)
	fill.light_energy = 0.12
	fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(fill)

	var e := Environment.new()
	e.background_mode = Environment.BG_SKY
	e.sky = Sky.new()
	e.sky.sky_material = _shader(SKY)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.62
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.tonemap_exposure = 0.94
	e.glow_enabled = true
	e.glow_intensity = 0.7
	e.glow_bloom = 0.03
	e.glow_hdr_threshold = 1.6
	e.ssao_enabled = true
	e.ssao_radius = 1.1
	e.ssao_intensity = 2.6
	e.fog_enabled = true
	e.fog_light_color = Color(0.86, 0.66, 0.48)
	e.fog_density = 0.0028
	e.fog_sun_scatter = 0.35
	e.fog_sky_affect = 0.12
	e.fog_aerial_perspective = 0.4
	e.adjustment_enabled = true
	e.adjustment_contrast = 1.16
	e.adjustment_saturation = 1.06
	var around := WorldEnvironment.new()
	around.environment = e
	add_child(around)

	var look := _shader(EARTH)
	look.set_shader_parameter("middle", position)
	for pair: Array in [["ga", "grass_a"], ["gn", "grass_n"], ["ra", "ground_a"], ["rn", "ground_n"]]:
		look.set_shader_parameter(pair[0], YardMaterials.picture(pair[1]))
	# Two halves, with the channel for the wheel between them.
	for part: Rect2 in [Rect2(-160, -160, 168.1, 320), Rect2(10.7, -160, 150, 320), Rect2(8.1, 0.3, 2.6, 160)]:
		var plane := MeshInstance3D.new()
		var mesh := PlaneMesh.new()
		mesh.size = part.size
		plane.mesh = mesh
		plane.material_override = look
		plane.position = Vector3(part.get_center().x, 0, part.get_center().y)
		add_child(plane)


func _shader(code: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = code
	return m
