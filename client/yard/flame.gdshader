shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, fog_disabled;
// One card that always turns to the eye, around its own upright.
instance uniform float phase = 0.0;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void vertex() {
	vec3 side = normalize(cross(vec3(0, 1, 0), CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz));
	mat4 m = MODEL_MATRIX;
	m[0].xyz = side * length(MODEL_MATRIX[0].xyz);
	m[2].xyz = cross(side, vec3(0, 1, 0));
	MODELVIEW_MATRIX = VIEW_MATRIX * m;
}
void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float t = TIME * 1.6 + phase * 7.0;
	float n = noise(vec2(p.x * 2.2 + phase * 5.0, p.y * 2.4 - t * 1.7)) * 0.6 + noise(vec2(p.x * 5.0, p.y * 5.0 - t * 3.1)) * 0.4;
	p.x += (n - 0.5) * 0.9 * p.y;
	float body = 1.0 - abs(p.x) / (0.62 * pow(1.0 - p.y, 0.75) + 0.02);
	body = clamp(body, 0.0, 1.0) * smoothstep(0.0, 0.12, p.y) * smoothstep(1.0, 0.55, p.y + (n - 0.5) * 0.9);
	float core = smoothstep(0.25, 0.95, body * (1.25 - p.y));
	ALBEDO = mix(vec3(1.0, 0.16, 0.02), vec3(1.0, 0.62, 0.22), core) * (0.6 + 3.4 * core);
	ALPHA = smoothstep(0.03, 0.5, body);
}
