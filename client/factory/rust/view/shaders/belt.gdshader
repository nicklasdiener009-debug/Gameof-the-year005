shader_type spatial;
#ifndef TEXTURED
render_mode specular_disabled;
#endif

// INSTANCE_CUSTOM: phase, cycles per second, item with the slant of both ends behind the point (see
// `cut` in view.rs), goods per metre.
// A belt laid from pieces: one cycle is `cycle_length` metres of travel.
// A stretched belt (cycle_length 0): one cycle is one good, painted on the belt.
uniform float factory_time;
uniform float cycle_length;

const float CUT_MOST = 0.2;
uniform float goods_range;
uniform vec4 item_colour[512] : source_color;

varying flat float per_metre;
varying flat vec3 item;
varying float cycle;
varying float metres;
varying float across;

//SHEET
//MOTION

void vertex() {
	per_metre = INSTANCE_CUSTOM.w;
	float travel = fract(INSTANCE_CUSTOM.x + INSTANCE_CUSTOM.y * factory_time);
	float along = VERTEX.z * length(MODEL_MATRIX[2].xyz);
	// The pattern travels forward, so what is at `along` now started earlier.
	metres = along - travel * cycle_length;
	cycle = cycle_length > 0.0 ? metres * per_metre : along * per_metre - travel;
	across = VERTEX.x;
	item = item_colour[int(INSTANCE_CUSTOM.z)].rgb;
	float slant = fract(INSTANCE_CUSTOM.z) * 64.0;
	vec2 ends = tan((vec2(floor(slant), round(fract(slant) * 64.0)) - 31.0) / 31.0 * CUT_MOST);
	float part = clamp(VERTEX.z, 0.0, 1.0);
	float kind = floor(CUSTOM0.w);
	if (kind == 6.0) {
		UV.x -= travel * CUSTOM1.w;
	} else if (kind == 7.0) {
		float angle = TAU * travel * CUSTOM1.w;
		VERTEX = CUSTOM0.xyz + turned(VERTEX - CUSTOM0.xyz, CUSTOM1.xyz, angle);
		NORMAL = turned(NORMAL, CUSTOM1.xyz, angle);
	}
	VERTEX.z += across * mix(ends.x, -ends.y, part) / length(MODEL_MATRIX[2].xyz);
}

void fragment() {
#ifdef TEXTURED
	vec3 colour = texture(sheet_colour, UV).rgb * COLOR.rgb;
	NORMAL_MAP = texture(sheet_normal, UV).rgb;
	vec3 orm = texture(sheet_orm, UV).rgb;
	AO = orm.r;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	bool surface = abs(across) < 0.38;
#else
	vec3 colour = COLOR.rgb * COLOR.rgb;
	ROUGHNESS = 1.0;
	bool surface = COLOR.a < 0.5;
	if (surface && cycle_length > 0.0) {
		float slat = metres * 2.0;
		colour *= 1.0 - 0.5 * smoothstep(0.06 + fwidth(slat), 0.06, abs(fract(slat) - 0.5));
	}
#endif
	if (surface && per_metre > 0.0 && length(VERTEX) > goods_range) {
		// A good is 0.4 m. When it gets thinner than a pixel, use the average instead, so it doesn't flicker.
		float size = fwidth(cycle);
		float part = min(0.4 * per_metre, 1.0);
		float hit = smoothstep(part * 0.5 + size * 0.5, part * 0.5 - size * 0.5, abs(fract(cycle) - 0.5));
		hit = mix(hit, part, smoothstep(0.35, 0.8, size));
		colour = mix(colour, item, hit * step(abs(across), 0.25));
	}
	ALBEDO = colour;
}
