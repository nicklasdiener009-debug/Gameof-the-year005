shader_type spatial;
// Trodden earth with set stones near the middle, grass further out. Only for pictures of models.
uniform sampler2D ground_colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ground_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 w;

float h(vec2 p) {
	return sin(p.x * .7 + sin(p.y * .9)) * .5 + sin(p.y * 1.3 + p.x * .5) * .3 + sin(p.x * 2.9 - p.y * 2.1) * .2;
}

void vertex() {
	w = VERTEX;
}

void fragment() {
	float n = h(w.xz);
	float g = smoothstep(6.0, 9.5, length(w.xz) + n * 1.8);
	vec3 a = texture(ground_colour, w.xz / 4.0).rgb * 0.8;
	vec3 b = texture(grass_colour, w.xz / 3.1).rgb * mix(.75, 1.15, .5 + .5 * h(w.xz * .23));
	ALBEDO = mix(a, b, g);
	NORMAL_MAP = mix(texture(ground_normal, w.xz / 4.0).rgb, texture(grass_normal, w.xz / 3.1).rgb, g);
	ROUGHNESS = 0.94;
	SPECULAR = 0.3;
}
