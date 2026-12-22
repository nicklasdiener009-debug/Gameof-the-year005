shader_type spatial;
render_mode cull_disabled;
// Flags and banners in the wind. They hang from the top of their picture.
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D weave : hint_normal, filter_linear_mipmap_anisotropic;
uniform float tint = 1.0;
uniform float flutter = 1.0;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float loose = mix(UV.y * UV.y, UV.x, flutter);
	float wave = sin(TIME * 4.3 - UV.x * 8.0 * flutter - UV.y * 4.0 + w.x) + 0.5 * sin(TIME * 6.9 + UV.y * 6.0 + w.x * 2.0);
	VERTEX.z += wave * loose * mix(0.05, 0.11, flutter);
	VERTEX.y += sin(TIME * 3.1 - UV.x * 6.0) * loose * 0.05 * flutter;
}
void fragment() {
	ALBEDO = texture(picture, UV).rgb * (tint > 1.5 ? COLOR.rgb * 2.0 : vec3(1.0));
	NORMAL_MAP = texture(weave, UV * 3.0).rgb;
	NORMAL_MAP_DEPTH = 0.5;
	ROUGHNESS = 0.95;
	BACKLIGHT = ALBEDO * 0.35;
}
