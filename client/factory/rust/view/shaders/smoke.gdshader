shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled, cull_disabled;

// One copy is one puff, reborn every LIFE seconds. INSTANCE_CUSTOM: head start as part of a life,
// when it was last switched (below 0: long ago), 1 on or 0 off, size. A size below 0 is a flame.
uniform float factory_time;

const float PERIOD = 4096.0;
// A whole number of lives fits in the period.
const float SMOKE_LIFE = PERIOD / 640.0;
const float FLAME_LIFE = PERIOD / 5600.0;

varying float fade;
varying flat float flame;
varying float old;
varying flat float own;
varying vec2 from_middle;

void vertex() {
	flame = INSTANCE_CUSTOM.w < 0.0 ? 1.0 : 0.0;
	float life = flame > 0.5 ? FLAME_LIFE : SMOKE_LIFE;
	float size = abs(INSTANCE_CUSTOM.w);
	float age = fract(INSTANCE_CUSTOM.x + factory_time / life);
	bool on = INSTANCE_CUSTOM.z > 0.5;
	if (INSTANCE_CUSTOM.y >= 0.0) {
		// Puffs that left before the switch finish their rise.
		float since = mod(factory_time - INSTANCE_CUSTOM.y, PERIOD);
		if (age * life > since) {
			on = !on;
		}
	}
	vec3 centre = MODEL_MATRIX[3].xyz;
	vec2 corner = VERTEX.xy;
	float side = INSTANCE_CUSTOM.x * 40.0;
	if (flame > 0.5) {
		// Every flame starts somewhere else and gets thinner as it rises.
		centre += vec3(sin(side * 3.0), 0.0, cos(side * 5.0)) * size * 0.7;
		centre.y += age * size * 2.2;
		corner *= vec2(1.0 - 0.7 * age, 1.5) * size * (1.0 - 0.5 * age);
		corner.x += sin(age * 7.0 + side) * size * 0.15 * age;
		fade = smoothstep(0.0, 0.15, age) * (1.0 - age);
		if (fract(side * 7.31) < 0.25) {
			// A spark: small, bright, and it flies higher.
			flame = 2.0;
			centre.y += age * size * 3.0;
			centre.xz += vec2(sin(age * 9.0 + side), cos(age * 8.0 + side)) * size * age;
			corner = VERTEX.xy * 0.012;
			fade = 1.0 - age * age;
		}
	} else {
		centre.y += age * (5.0 + size * 3.0);
		centre.x += age * age * 4.0 + 0.35 * age * sin(age * 9.0 + side);
		float turn = side + age * 1.5;
		corner = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * corner * size * (0.45 + 2.0 * age);
		fade = 0.42 * smoothstep(0.0, 0.08, age) * pow(1.0 - age, 1.4);
	}
	if (!on) {
		corner = vec2(0.0);
	}
	vec3 seen = (VIEW_MATRIX * vec4(centre, 1.0)).xyz + vec3(corner, 0.0);
	POSITION = PROJECTION_MATRIX * vec4(seen, 1.0);
	from_middle = VERTEX.xy;
	old = age;
	own = side;
}

float scatter(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(scatter(cell), scatter(cell + vec2(1.0, 0.0)), f.x),
			mix(scatter(cell + vec2(0.0, 1.0)), scatter(cell + vec2(1.0, 1.0)), f.x), f.y);
}

float ragged(vec2 p) {
	return 0.55 * noise(p) + 0.3 * noise(p * 2.1 + 5.0) + 0.15 * noise(p * 4.3 + 9.0);
}

void fragment() {
	float far = length(from_middle);
	if (flame > 1.5) {
		ALBEDO = vec3(6.0, 2.6, 0.6);
		ALPHA = fade * step(far, 0.8);
	} else if (flame > 0.5) {
		// The noise runs upwards and eats the flame from its edge.
		float bite = ragged(from_middle * vec2(2.2, 1.4) + vec2(own, own - old * 2.5));
		float heat = clamp((1.15 - far) * 1.5 - bite * (0.7 + 0.9 * old), 0.0, 1.0);
		ALBEDO = mix(vec3(1.6, 0.22, 0.03), vec3(4.2, 2.1, 0.6), heat * (1.0 - 0.5 * old));
		ALPHA = fade * smoothstep(0.0, 0.35, heat);
	} else {
		// The noise eats the puff from its edge, more as it gets older, and lights it from above.
		float bite = ragged(from_middle * 1.7 + own);
		float thick = clamp((1.0 - far) * 1.7 - bite * (0.6 + 0.6 * old), 0.0, 1.0);
		float above = 0.8 + 0.5 * (bite - 0.4);
		ALBEDO = mix(vec3(0.15, 0.135, 0.125), vec3(0.50, 0.46, 0.43), old) * above;
		ALPHA = fade * smoothstep(0.0, 0.6, thick);
	}
}
