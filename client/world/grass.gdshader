shader_type spatial;
render_mode cull_disabled;

// Grass, bushes and small stones on a grid that follows the eye. One always belongs to the
// same spot on the land, and this shader decides alone if something grows there, so the
// processor has nothing to do. None of it can be bumped into or picked up.

uniform sampler2D heights : filter_nearest, repeat_disable;
uniform sampler2D normals : filter_linear, repeat_disable;
uniform sampler2D ground : filter_nearest, repeat_disable;
uniform sampler2DArray plants : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 focus;
uniform int points = 4096;
uniform float corner = -4096.0;
uniform float base = 0.0;
uniform float spacing = 0.5;
uniform int across = 160;
uniform int sort = 0; // 0 grass, 1 bushes, 2 stones
uniform bool plain = false;
uniform vec4 bare[8]; // west, north, east, south; empty ones are all zero
uniform vec4 mown[8];

// PLANTS in make_textures.py.
const int BUSH = 5, FERN = 6, TUFT = 7, DRY = 8, FLOWERS = 9, REED = 10, STONE = 15;

varying flat int skin;
varying flat vec3 tint;
varying flat vec3 land_up;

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

float inside(vec4 box, vec2 at) {
	vec2 deep = min(at - box.xy, box.zw - at);
	return smoothstep(0.0, 0.6, min(deep.x, deep.y));
}

// What grows on a kind of ground: how likely, how high, and which picture.
// The kinds are 0 grass, 1 forest, 2 heath, 3 rock, 4 sand, 5 road, 6 under water,
// 7 marsh, 8 flowers, 9 pale rock, 10 red rock, 11 snow.
vec2 grows(int kind, float luck, float patch, out int what) {
	what = TUFT;
	if (sort == 2) {
		what = STONE;
		float many = kind == 3 || kind == 9 || kind == 10 ? 0.55 : kind == 6 || kind == 4 ? 0.35 : kind == 2 ? 0.12 : 0.05;
		return vec2(many, 1.0);
	}
	if (sort == 1) {
		what = kind == 1 && luck > 0.4 ? FERN : BUSH;
		return vec2(kind == 1 ? 0.45 : kind == 0 ? 0.20 * smoothstep(0.45, 0.7, patch) : kind == 2 ? 0.28 : kind == 7 ? 0.15 : 0.02, 1.0);
	}
	if (kind == 0) {
		what = luck < 0.05 ? FLOWERS : luck < 0.05 + 0.22 * patch ? DRY : TUFT;
		return vec2(0.97, 0.75 + 0.5 * patch);
	}
	if (kind == 8) { what = luck < 0.4 ? FLOWERS : TUFT; return vec2(0.97, 1.0); }
	if (kind == 1) { what = luck < 0.35 ? FERN : luck < 0.6 ? TUFT : DRY; return vec2(0.34, 0.75); }
	if (kind == 2) { what = luck < 0.25 + 0.5 * (1.0 - patch) ? TUFT : DRY; return vec2(0.85, 0.85); }
	if (kind == 7) { what = luck < 0.35 ? REED : luck < 0.7 ? DRY : TUFT; return vec2(0.8, 1.35); }
	if (kind == 11) { what = DRY; return vec2(0.03, 0.6); }
	if (kind == 3 || kind == 9 || kind == 10) { what = luck < 0.7 ? DRY : TUFT; return vec2(0.12, 0.6); }
	return vec2(0.0);
}

void vertex() {
	vec2 slot = vec2(float(INSTANCE_ID % across), float(INSTANCE_ID / across));
	vec2 eye = floor(focus.xz / spacing);
	// The square of the grid that this one fills now: the nearest to the eye.
	vec2 cell = slot + float(across) * round((eye - slot) / float(across));
	float a = hash(cell), b = hash(cell + 71.3), luck = hash(cell + 13.7);
	vec2 at = (cell + vec2(a, b)) * spacing;
	vec2 place = vec2(at.x - corner, -at.y - corner) * 0.5;
	ivec2 p = ivec2(floor(place));
	vec2 f = fract(place);
	float low = height(p), top = height(p + ivec2(1, 1));
	// The same two triangles as the land.
	float side = f.x >= f.y ? height(p + ivec2(1, 0)) : height(p + ivec2(0, 1));
	float h = low + (side - low) * max(f.x, f.y) + (top - side) * min(f.x, f.y);
	vec2 soil = texelFetch(ground, clamp(ivec2(round(place)), ivec2(0), ivec2(points - 1)), 0).rg * 255.0 + 0.5;
	vec2 lean = textureLod(normals, (place + 0.5) / float(points), 0.0).rg * (255.0 / 127.0) - 128.0 / 127.0;
	land_up = vec3(lean.x, sqrt(max(0.0, 1.0 - dot(lean, lean))), -lean.y);
	float patch = noise(at * 0.09);
	int which;
	vec2 what = grows(int(soil.r), luck, patch, which);
	skin = which;
	float road = soil.g / 25.0;
	float reach = float(across) * spacing * 0.5;
	float size = (0.65 + 0.7 * hash(cell + 5.1)) * what.y * step(hash(cell + 29.9), what.x);
	size *= 1.0 - smoothstep(reach * 0.55, reach * 0.95, distance(at, focus.xz));
	if (sort == 2) {
		size *= 0.35 + 1.3 * pow(hash(cell + 44.0), 3.0);
	} else {
		// Low beside the road, none in its tracks, none on bare cliffs.
		size *= smoothstep(1.6, 4.2, road + 1.2 * patch) * step(0.72, land_up.y);
	}
	float cut = 0.0, away = 0.0;
	for (int i = 0; i < 8; i++) {
		away = max(away, inside(bare[i], at));
		cut = max(cut, inside(mown[i], at));
	}
	size *= (1.0 - away) * (1.0 - cut * (sort == 0 ? 0.55 : 1.0));
	if (skin == FERN && sort == 0) { size *= 0.8; }
	float turn = a * 6.283;
	vec3 v = VERTEX * size;
	v.xz = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * v.xz;
	NORMAL.xz = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * NORMAL.xz;
	if (sort != 2) {
		float gust = 0.5 + 0.5 * sin(TIME * 0.7 + at.x * 0.06 + at.y * 0.04);
		v.x += (0.05 + 0.10 * gust) * sin(TIME * 1.9 + at.x * 0.35 + at.y * 0.2) * max(0.0, v.y);
	}
	// Along the slope, so that no edge hangs in the air.
	h -= dot(v.xz, land_up.xz) / land_up.y;
	tint = vec3(1.0 + 0.25 * (patch - 0.5) + 0.3 * (b - 0.5));
	tint *= mix(vec3(0.92, 1.0, 0.9), vec3(1.08, 1.0, 0.84), smoothstep(0.35, 0.8, patch));
	if (skin == DRY) { tint *= vec3(0.78, 0.80, 0.76); }
	// The node only moves, it never turns.
	VERTEX = vec3(at.x + v.x, h + v.y, at.y + v.z) - NODE_POSITION_WORLD;
}

void fragment() {
	// Not quite to the edge: the picture repeats, and its foot would show above its tips.
	vec4 picture = texture(plants, vec3(sort == 2 ? UV : clamp(UV, vec2(0.02), vec2(0.985)), float(skin)));
	if (plain) {
		picture = vec4(0.12, 0.17, 0.05, step(abs(fract(UV.x * 7.0) - 0.5) * 2.0, UV.y));
	}
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
	ALBEDO = picture.rgb * tint;
	if (sort != 2) {
		vec2 px = max(abs(dFdx(UV)), abs(dFdy(UV))) * 512.0;
		float copy = max(0.0, log2(max(px.x, px.y)));
		ALPHA = clamp(picture.a * (1.0 + 0.35 * copy), 0.0, 1.0);
		ALPHA_SCISSOR_THRESHOLD = 0.45;
		// Lit like the ground it stands on, a bush a little like a ball.
		vec3 up = sort == 1 ? normalize(land_up + (INV_VIEW_MATRIX * vec4(FRONT_FACING ? NORMAL : -NORMAL, 0.0)).xyz) : land_up;
		NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
		BACKLIGHT = ALBEDO * 0.6;
	}
}
