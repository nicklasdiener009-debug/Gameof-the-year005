shader_type spatial;
render_mode world_vertex_coords;

// Every patch is the same flat square. Its height comes from the pictures here, and near
// the edge of its reach it slowly takes the shape of the next larger size, so nothing jumps.

uniform sampler2D heights : filter_nearest, repeat_disable;
uniform sampler2D normals : filter_linear_mipmap, repeat_disable;
uniform sampler2D ground : filter_nearest, repeat_disable;
uniform sampler2D colours : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 palette[12] : source_color;
// Close by the ground shows real pictures: red, green, blue and height; and lean east,
// lean south, roughness and how open to the sky. LAND in make_textures.py is their order.
uniform sampler2DArray land_colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray land_shape : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 mean[10]; // average colour of each picture
uniform int picture[12]; // which picture a kind of ground shows
uniform bool plain = false;
uniform vec3 focus;
uniform int points = 4096;
uniform float corner = -4096.0;
uniform float base = 0.0;
uniform float range = 320.0;

const int ROAD = 5;

varying vec2 place; // in squares of 2 m from the south-west corner
varying float far;
varying vec3 world;

float height(ivec2 p) {
	vec2 two = texelFetch(heights, clamp(p, ivec2(0), ivec2(points - 1)), 0).rg;
	return base + (round(two.r * 255.0) * 256.0 + round(two.g * 255.0)) * 0.01;
}

void vertex() {
	place = vec2(VERTEX.x - corner, -VERTEX.z - corner) * 0.5;
	ivec2 p = ivec2(round(place));
	int step = int(round(MODEL_MATRIX[0][0] / 64.0));
	float h = height(p);
	ivec2 odd = (p / step) % 2;
	far = distance(VERTEX.xz, focus.xz);
	if (odd != ivec2(0)) {
		float coarse = 0.5 * (height(p - odd * step) + height(p + odd * step));
		h = mix(h, coarse, clamp(far / (range * float(step)) * 5.0 - 4.0, 0.0, 1.0));
	}
	VERTEX.y = h;
	world = VERTEX;
	NORMAL = vec3(0.0, 1.0, 0.0);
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

// Kind of ground and distance to the nearest road, in 4 cm steps.
vec2 soil(ivec2 p) {
	return texelFetch(ground, clamp(p, ivec2(0), ivec2(points - 1)), 0).rg * 255.0;
}

// One kind of ground seen from above. The picture is brought to the colour of the palette,
// so that near and far agree.
void lay(int kind, vec2 at, float coarse, out vec4 colour, out vec4 shape) {
	float layer = float(picture[kind]);
	vec3 tint = palette[kind] / mean[picture[kind]];
	colour = texture(land_colour, vec3(at, layer));
	shape = texture(land_shape, vec3(at, layer));
	if (coarse > 0.0) {
		// Further off the same picture much larger, so that its repeat is not seen.
		colour = mix(colour, texture(land_colour, vec3(at * 0.17 + 0.37, layer)), coarse * 0.6);
	}
	colour.rgb *= tint;
}

void add(inout vec4 colour, inout vec4 shape, inout float sum, vec4 c, vec4 s, float share) {
	colour += c * share;
	shape += s * share;
	sum += share;
}

void fragment() {
	vec2 uv = (place + 0.5) / float(points);
	vec3 colour = texture(colours, uv).rgb;
	vec2 lean = texture(normals, uv).rg * (255.0 / 127.0) - 128.0 / 127.0;
	vec3 n = vec3(lean.x, sqrt(max(0.0, 1.0 - dot(lean, lean))), -lean.y);
	float rough = 0.95, open = 1.0;
	float detail = 1.0 - smoothstep(180.0, 260.0, far);
	float steep = smoothstep(0.80, 0.66, n.y + 0.10 * (noise(place * 0.9) - 0.5));
	if (detail > 0.0) {
		vec2 bent = place + 0.9 * (vec2(noise(place * 1.7), noise(place * 1.7 + 40.0)) - 0.5);
		ivec2 p = ivec2(floor(bent));
		vec2 f = fract(bent);
		vec2 a = soil(p), b = soil(p + ivec2(1, 0)), c = soil(p + ivec2(0, 1)), d = soil(p + ivec2(1, 1));
		vec4 share = vec4((1.0 - f.x) * (1.0 - f.y), f.x * (1.0 - f.y), (1.0 - f.x) * f.y, f.x * f.y);
		ivec4 kind = ivec4(vec4(a.r, b.r, c.r, d.r) + 0.5);
		vec2 at = world.xz / 2.6;
		float coarse = smoothstep(8.0, 60.0, far);
		vec4 sum = vec4(0.0), shapes = vec4(0.0), one, two;
		float total = 0.0;
		// What lies highest in its picture pushes through: pebbles stand out of grass.
		lay(kind.x, at, coarse, one, two);
		float all = share.x;
		if (kind.y == kind.x) { all += share.y; }
		if (kind.z == kind.x) { all += share.z; }
		if (kind.w == kind.x) { all += share.w; }
		add(sum, shapes, total, one, two, all > 0.99 ? 1.0 : pow(all * (0.35 + one.a), 3.0) + 1e-4);
		if (kind.y != kind.x) {
			lay(kind.y, at, coarse, one, two);
			float mine = share.y + (kind.z == kind.y ? share.z : 0.0) + (kind.w == kind.y ? share.w : 0.0);
			add(sum, shapes, total, one, two, pow(mine * (0.35 + one.a), 3.0));
		}
		if (kind.z != kind.x && kind.z != kind.y) {
			lay(kind.z, at, coarse, one, two);
			float mine = share.z + (kind.w == kind.z ? share.w : 0.0);
			add(sum, shapes, total, one, two, pow(mine * (0.35 + one.a), 3.0));
		}
		if (kind.w != kind.x && kind.w != kind.y && kind.w != kind.z) {
			lay(kind.w, at, coarse, one, two);
			add(sum, shapes, total, one, two, pow(share.w * (0.35 + one.a), 3.0));
		}
		sum /= total;
		shapes /= total;
		vec2 g = fract(place);
		ivec2 q = ivec2(floor(place));
		float road = mix(mix(soil(q).g, soil(q + ivec2(1, 0)).g, g.x), mix(soil(q + ivec2(0, 1)).g, soil(q + ivec2(1, 1)).g, g.x), g.y);
		road = road / 25.0 + 0.5 * (noise(place * 2.3) - 0.5);
		float way = smoothstep(2.9, 2.0, road + 0.7 * (sum.a - 0.5));
		if (way > 0.0) {
			lay(ROAD, at, coarse, one, two);
			// Two worn tracks, damp in places, and grass on the strip between them.
			float track = smoothstep(0.55, 0.25, abs(road - 1.05));
			float strip = smoothstep(0.45, 0.1, road) * smoothstep(0.35, 0.7, noise(place * 0.8));
			float damp = track * smoothstep(0.55, 0.85, noise(place * 0.55 + 7.0));
			one.rgb *= mix(1.0, 0.8, track) * mix(1.0, 0.5, damp);
			two.b = mix(two.b, 0.12, damp);
			two.rg = mix(two.rg, vec2(0.5), damp * 0.8);
			way *= 1.0 - strip * 0.8;
			sum = mix(sum, one, way);
			shapes = mix(shapes, two, way);
		}
		n.xz += (shapes.rg - 0.5) * 1.7 * (1.0 - 0.7 * coarse) * detail;
		rough = mix(rough, shapes.b, detail);
		open = mix(open, shapes.a, detail * (1.0 - 0.6 * coarse));
		if (!plain) {
			colour = mix(colour, sum.rgb, detail);
		}
	}
	if (steep > 0.0) {
		// Bare rock on what is too steep for soil, seen from the side.
		vec3 w = abs(n);
		float side = smoothstep(0.35, 0.65, w.x / (w.x + w.z + 1e-4));
		vec2 u = vec2(world.x, -world.y) / 6.0, v = vec2(world.z, -world.y) / 6.0;
		vec4 rock = mix(texture(land_colour, vec3(u, 3.0)), texture(land_colour, vec3(v, 3.0)), side);
		vec4 far_rock = mix(texture(land_colour, vec3(u * 0.031, 3.0)), texture(land_colour, vec3(v * 0.031, 3.0)), side);
		vec4 cut = mix(texture(land_shape, vec3(u, 3.0)), texture(land_shape, vec3(v, 3.0)), side);
		vec3 stone = mix(rock.rgb, far_rock.rgb, 0.45) * 1.05;
		// Layers of older and younger stone.
		stone *= 0.82 + 0.3 * noise(vec2(world.y * 0.45 + 2.0 * noise(place * 0.08), 3.0));
		float s = plain ? 0.0 : steep;
		colour = mix(colour, stone, s);
		vec2 push = (cut.rg - 0.5) * 1.8 * s;
		n += vec3(push.x * (1.0 - side), -push.y, push.x * side);
		rough = mix(rough, cut.b, s);
		open = mix(open, cut.a, s);
	}
	if (!plain && far > 120.0) {
		// Hills far off keep the grain of rock and scree, much enlarged.
		float hill = smoothstep(120.0, 260.0, far) * smoothstep(0.985, 0.88, n.y);
		vec2 u = mat2(vec2(0.6, 0.8), vec2(-0.8, 0.6)) * world.xz + world.y * vec2(0.3, 0.7);
		vec3 grain = texture(land_colour, vec3(u / 41.0, 8.0)).rgb / mean[8];
		vec3 large = texture(land_colour, vec3(u.yx / 173.0, 3.0)).rgb / mean[3];
		colour *= mix(vec3(1.0), 0.45 * grain + 0.55 * large, hill * 0.85);
		vec2 push = texture(land_shape, vec3(u.yx / 173.0, 3.0)).rg + texture(land_shape, vec3(u / 41.0, 8.0)).rg - 1.0;
		n.xz += push * 0.9 * hill;
	}
	// Slow changes over the hills, taken from a picture because simple noise shows its grid.
	vec2 wide = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * world.xz;
	float slow = plain ? 0.5 : texture(land_colour, vec3(wide / 310.0, 9.0)).a * 0.6 + texture(land_colour, vec3(wide.yx / 47.0, 5.0)).a * 0.4;
	colour *= 0.72 + 0.56 * slow;
	colour = mix(colour, colour * vec3(1.10, 1.02, 0.80), smoothstep(0.35, 0.65, slow));
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n), 0.0)).xyz);
	ALBEDO = colour;
	ROUGHNESS = rough;
	SPECULAR = 0.3;
	AO = open;
	AO_LIGHT_AFFECT = 0.35;
}
