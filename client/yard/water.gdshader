shader_type spatial;
// Running water: along the channel, or falling onto the wheel.
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool falling = false;
void fragment() {
	float speed = falling ? 1.6 : 0.35;
	vec2 a = UV * (falling ? vec2(3.0, 0.6) : vec2(1.0)) + vec2(0.0, -TIME * speed);
	vec2 b = UV * (falling ? vec2(1.7, 0.4) : vec2(0.6)) + vec2(0.13, -TIME * speed * 0.7);
	vec3 n = mix(texture(ripples, a).rgb, texture(ripples, b).rgb, 0.5);
	float foam = smoothstep(0.52, 0.62, n.x) * (falling ? 1.0 : 0.12);
	NORMAL_MAP = n;
	NORMAL_MAP_DEPTH = falling ? 1.4 : 0.8;
	ALBEDO = mix(falling ? vec3(0.42, 0.52, 0.55) : vec3(0.05, 0.10, 0.10), vec3(0.9, 0.95, 0.97), foam);
	ROUGHNESS = mix(0.07, 0.6, foam);
	SPECULAR = 0.6;
	ALPHA = falling ? 0.55 + 0.4 * foam : 0.93;
}
