shader_type spatial;
#ifndef TEXTURED
render_mode specular_disabled;
#endif

// Phase and rate count master cycles of 8 turns of the drive shaft. See clock.rs and mesh.rs.
uniform float factory_time;

varying float glow;

//SHEET
//MOTION

// INSTANCE_CUSTOM: phase, rate, state, and for machines when it was last switched plus 1, or -1
// when that is long ago. 0 is anything that is not a machine.
float sagging(vec4 custom) {
	float since = 100.0;
	if (custom.w == 0.0) {
		return 0.0;
	}
	if (custom.w > 0.0) {
		since = mod(factory_time - custom.w + 1.0, 4096.0);
	}
	// Down like something heavy that comes to rest, up like something that is wound.
	if (custom.z > 0.5) {
		return 1.0 - exp(-1.6 * since) * (1.0 + 1.6 * since);
	}
	return 1.0 - smoothstep(0.0, 1.8, since);
}

void vertex() {
	glow = 1.0;
	float awake = 1.0 - sagging(INSTANCE_CUSTOM);
	float kind = floor(CUSTOM0.w);
	if (kind > 0.5) {
		float state = INSTANCE_CUSTOM.z;
		float cycle = fract(INSTANCE_CUSTOM.x + INSTANCE_CUSTOM.y * factory_time);
		float angle = TAU * TURNS * cycle * CUSTOM1.w;
		// Part of a turn by which this part is ahead.
		float ahead = fract(CUSTOM0.w);
		vec3 pivot = CUSTOM0.xyz;
		vec3 axis = CUSTOM1.xyz;
		if (kind == 1.0) {
			VERTEX = pivot + turned(VERTEX - pivot, axis, angle);
			NORMAL = turned(NORMAL, axis, angle);
		} else if (kind == 2.0) {
			float reach = length(axis);
			float swing = reach * stroke(angle / TAU + ahead) * awake;
			VERTEX = pivot + turned(VERTEX - pivot, axis / reach, swing);
			NORMAL = turned(NORMAL, axis / reach, swing);
		} else if (kind == 3.0) {
			VERTEX += axis * stroke(angle / TAU + ahead) * awake;
		} else if (kind == 4.0) {
			// Up: running. Level: waiting for goods. Down: blocked. Folded away: no power.
			float arm = state < 0.5 ? 0.9 : state < 1.5 ? 0.0 : -0.9;
			VERTEX = pivot + turned(VERTEX - pivot, axis, arm) * (state > 2.5 ? 0.0 : 1.0);
			NORMAL = turned(NORMAL, axis, arm);
		} else if (kind == 6.0) {
			UV.x -= cycle * CUSTOM1.w;
		}
	}
	if (INSTANCE_CUSTOM.w != 0.0) {
		// Everything above the openings gives way a little, so belts and shafts still fit.
		float high = smoothstep(1.9, 5.0, VERTEX.y);
		VERTEX.xy += vec2(0.10 * high, -0.15) * high * (1.0 - awake);
	}
	// A fire that is not fed only smoulders.
	if (INSTANCE_CUSTOM.z > 0.5) {
		glow = 0.12;
	}
	glow *= 0.85 + 0.15 * sin(factory_time * 9.0 + INSTANCE_CUSTOM.x * 50.0);
#ifndef TEXTURED
	glow *= kind == 5.0 ? 1.0 : 0.0;
#endif
}

void fragment() {
#ifdef TEXTURED
	ALBEDO = texture(sheet_colour, UV).rgb * COLOR.rgb;
	NORMAL_MAP = texture(sheet_normal, UV).rgb;
	vec3 orm = texture(sheet_orm, UV).rgb;
	AO = orm.r;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	EMISSION = texture(sheet_glow, UV).rgb * glow * 3.0;
#else
	ALBEDO = COLOR.rgb * COLOR.rgb;
	ROUGHNESS = 1.0;
	EMISSION = ALBEDO * glow * 2.5;
#endif
}
