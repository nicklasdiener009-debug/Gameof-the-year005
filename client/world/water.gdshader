shader_type spatial;
render_mode world_vertex_coords, cull_disabled;

// Clear at the shore, darker where it is deep. The depth comes from the height picture.

uniform sampler2D heights : filter_nearest, repeat_disable;
uniform vec3 shallow : source_color = vec3(0.20, 0.27, 0.22);
uniform vec3 deep : source_color = vec3(0.06, 0.13, 0.14);
uniform int points = 4096;
uniform float corner = -4096.0;
uniform float base = 0.0;

varying vec3 world;
varying vec3 beside; // the same, counted from the eye, for exact slopes

float height(ivec2 p) {
	vec2 two = texelFetch(heights, clamp(p, ivec2(0), ivec2(points - 1)), 0).rg;
	return base + (round(two.r * 255.0) * 256.0 + round(two.g * 255.0)) * 0.01;
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	world = VERTEX;
	beside = VERTEX - CAMERA_POSITION_WORLD;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	vec2 place = vec2(world.x - corner, -world.z - corner) * 0.5;
	ivec2 p = ivec2(floor(place));
	vec2 f = fract(place);
	float land = mix(mix(height(p), height(p + ivec2(1, 0)), f.x), mix(height(p + ivec2(0, 1)), height(p + ivec2(1, 1)), f.x), f.y);
	float depth = max(0.0, world.y - land);
	float away = length(world - CAMERA_POSITION_WORLD);
	float calm = 1.0 / (1.0 + away * 0.012);
	// Water runs down: the steeper, the faster and the whiter.
	vec3 flat_up = normalize(cross(dFdy(beside), dFdx(beside)));
	flat_up *= sign(flat_up.y + 1e-6);
	float fall = clamp(length(flat_up.xz) * 3.0, 0.0, 1.0);
	vec2 down = flat_up.xz / (length(flat_up.xz) + 0.02);
	// Two drifts in turn, so that the pattern never stretches.
	float t = TIME * 0.6;
	float ta = fract(t), tb = fract(t + 0.5);
	vec2 speed = down * (0.7 + 1.6 * fall);
	vec2 a = world.xz - speed * ta, b = world.xz - speed * tb + 5.3;
	float turn = abs(ta * 2.0 - 1.0);
	vec2 slow = TIME * vec2(0.25, 0.18);
	float size = mix(1.1, 2.6, smoothstep(40.0, 5.0, away));
	float x = mix(noise(a * size + slow) + 0.5 * noise(a * size * 2.7), noise(b * size + slow) + 0.5 * noise(b * size * 2.7), turn) - 0.75;
	float z = mix(noise(a * size + 31.7) + 0.5 * noise(a * size * 2.7 + 11.0), noise(b * size + 31.7) + 0.5 * noise(b * size * 2.7 + 11.0), turn) - 0.75;
	vec3 n = normalize(flat_up + vec3(x, 0.0, z) * (0.22 + 0.5 * fall) * calm);
	float white = mix(noise(a * vec2(5.0)) * noise(a * 11.0), noise(b * vec2(5.0)) * noise(b * 11.0), turn);
	float foam = smoothstep(0.42 - 0.2 * fall, 0.70 - 0.2 * fall, white);
	foam = max(foam * smoothstep(0.1, 0.5, fall), smoothstep(0.07, 0.0, depth) * 0.35) * calm;
	ALBEDO = mix(mix(shallow, deep, smoothstep(0.1, 2.5, depth)), vec3(0.85, 0.88, 0.86), foam);
	ALPHA = clamp(mix(0.35, 0.95, smoothstep(0.0, 1.8, depth)) + foam * 0.5, 0.0, 1.0) * smoothstep(0.0, 0.03, depth);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ROUGHNESS = mix(0.09, 0.7, foam);
	// A brook mirrors its banks and trees more than the sky, a wide water the sky.
	SPECULAR = mix(0.10, 0.45, smoothstep(0.8, 3.0, depth));
}
