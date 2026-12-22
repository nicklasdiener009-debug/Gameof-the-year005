shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled;
// See-through, brighter at the edges, with slow stripes so that it never looks built.
uniform vec4 tint : source_color = vec4(0.35, 0.75, 1.0, 0.42);
varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float edge = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 2.0);
	float stripe = smoothstep(0.42, 0.5, abs(fract((place.x + place.y + place.z) * 0.6 - TIME * 0.25) - 0.5));
	ALBEDO = tint.rgb * (0.85 + 0.35 * stripe);
	ALPHA = clamp(tint.a + edge * 0.35 + stripe * 0.12, 0.0, 0.9);
}
