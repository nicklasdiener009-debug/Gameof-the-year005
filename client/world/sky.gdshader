shader_type sky;

// Low warm sun, thin high clouds, mist at the edge of the land.

uniform vec3 high : source_color = vec3(0.075, 0.13, 0.25);
uniform vec3 middle : source_color = vec3(0.30, 0.37, 0.48);
uniform vec3 edge : source_color = vec3(0.98, 0.62, 0.40);
uniform vec3 below : source_color = vec3(0.42, 0.39, 0.34);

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

float cloud(vec2 p) {
	float sum = 0.0, share = 0.5;
	for (int i = 0; i < 3; i++) {
		sum += share * noise(p);
		p = p * 2.03 + 7.0;
		share *= 0.5;
	}
	return sum;
}

void sky() {
	float y = max(EYEDIR.y, 0.0);
	float sun = max(dot(EYEDIR, LIGHT0_DIRECTION), 0.0);
	vec3 c = mix(edge, middle, smoothstep(0.0, 0.22, y));
	c = mix(c, high, smoothstep(0.18, 0.8, y));
	c += vec3(1.0, 0.62, 0.30) * (pow(sun, 8.0) * 0.28 + pow(sun, 160.0) * 1.2);
	vec2 q = EYEDIR.xz / (y + 0.14) + TIME * 0.002;
	float thick = cloud(q * 1.15 + 3.0);
	float lit = clamp((cloud(q * 1.15 + 3.0 + LIGHT0_DIRECTION.xz * 0.14) - 0.3) + pow(sun, 3.0) * 0.5, 0.0, 1.0);
	c = mix(c, mix(vec3(0.20, 0.20, 0.24), vec3(1.10, 0.66, 0.42), lit * lit), smoothstep(0.36, 0.62, thick) * 0.92 * smoothstep(0.0, 0.14, y));
	if (AT_CUBEMAP_PASS == false) {
		c += LIGHT0_COLOR * smoothstep(0.99990, 0.99996, sun) * 6.0;
	}
	COLOR = mix(c, below, smoothstep(0.0, -0.05, EYEDIR.y));
}
