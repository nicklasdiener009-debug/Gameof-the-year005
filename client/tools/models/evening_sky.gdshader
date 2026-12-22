shader_type sky;
// Low sun and broken clouds. Only for pictures of models.
float ha(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }

float no(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3. - 2. * f);
	return mix(mix(ha(i), ha(i + vec2(1, 0)), f.x), mix(ha(i + vec2(0, 1)), ha(i + 1.), f.x), f.y);
}

float fb(vec2 p) {
	float s = 0.;
	float a = .5;
	for (int i = 0; i < 6; i++) {
		s += a * no(p);
		p = p * 2.03 + 7.;
		a *= .5;
	}
	return s;
}

void sky() {
	float y = max(EYEDIR.y, 0.);
	vec3 c = mix(vec3(.98, .60, .38), vec3(.27, .34, .46), smoothstep(0., .30, y));
	c = mix(c, vec3(.055, .10, .20), smoothstep(.25, .9, y));
	float s = max(dot(EYEDIR, LIGHT0_DIRECTION), 0.);
	c += vec3(1., .55, .22) * (pow(s, 8.) * .35 + pow(s, 120.) * 1.2);
	vec2 q = EYEDIR.xz / (y + .13);
	float d = smoothstep(.46, .74, fb(q * 1.15 + 3.));
	float d2 = fb(q * 1.15 + 3. + LIGHT0_DIRECTION.xz * .12);
	vec3 cl = mix(vec3(.46, .42, .50), vec3(1.25, .93, .70), clamp((d2 - .3) + pow(s, 3.) * .5, 0., 1.));
	c = mix(c, cl, d * .85 * smoothstep(0., .12, y));
	COLOR = EYEDIR.y < 0. ? vec3(.80, .62, .46) : c;
}
