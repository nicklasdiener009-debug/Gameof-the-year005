shader_type spatial;
// Squares of 1 m with a stronger line every 4 m, faded out before they flicker.
uniform vec3 ground : source_color = vec3(0.36, 0.44, 0.27);
varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float lines(vec2 p, float width) {
	vec2 w = fwidth(p);
	vec2 d = abs(fract(p - 0.5) - 0.5);
	vec2 l = 1.0 - smoothstep(vec2(width), vec2(width) + w * 1.5, d);
	return max(l.x, l.y) * (1.0 - smoothstep(0.2, 0.6, max(w.x, w.y)));
}

void fragment() {
	float l = max(lines(place.xz, 0.01) * 0.25, lines(place.xz / 4.0, 0.006) * 0.55);
	ALBEDO = mix(ground, ground * 0.45, l);
	ROUGHNESS = 1.0;
}
