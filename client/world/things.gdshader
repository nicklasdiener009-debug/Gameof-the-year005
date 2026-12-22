shader_type spatial;
render_mode cull_disabled;

// Trees and rocks. Each corner says in the alpha of its colour which picture it shows
// (PLANTS in make_textures.py); the colour is the tint of the shape times that of this one.

uniform sampler2DArray plants : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool plain = false; // no pictures were made: draw simple round leaves

varying flat int skin;
varying vec3 shape_at;

void vertex() {
	skin = int(COLOR.a * 255.0 + 0.5);
	// Vertex colours arrive as they were written; the full renderer computes with linear ones.
	if (!OUTPUT_IS_SRGB) {
		COLOR.rgb = pow(COLOR.rgb, vec3(2.2));
	}
	shape_at = VERTEX;
	vec3 root = MODEL_MATRIX[3].xyz;
	if (skin < 15) {
		// Every tree bends its own way, and what stands high sways a little.
		float high = max(0.0, VERTEX.y);
		VERTEX.xz += vec2(sin(root.x * 1.7 + high * 0.55), cos(root.z * 1.3 + high * 0.5)) * 0.035 * high;
		VERTEX.xz *= 1.0 + 0.16 * sin(root.x * 0.9 + root.z * 1.1 + high * 1.2) * smoothstep(1.5, 3.5, high);
		float gust = sin(TIME * 0.5 + (root.x + root.z) * 0.03) * 0.5 + 0.7;
		VERTEX.xz += vec2(sin(TIME * 1.3 + root.x * 0.35), cos(TIME * 1.1 + root.z * 0.35)) * 0.012 * high * gust;
		if (skin >= 2 && skin <= 4) {
			VERTEX += sin(TIME * 2.6 + VERTEX.yzx * 3.0 + root.x) * 0.018 * gust;
		}
	}
}

float hash(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float noise(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1)), f.x), f.y), f.z);
}

void fragment() {
	bool leaf = skin >= 2 && skin < 15 && skin != 3;
	// A leaf picture repeats like the others, so stay clear of its edge.
	vec4 picture = texture(plants, vec3(leaf ? clamp(UV, vec2(0.01), vec2(0.99)) : UV, float(min(skin, 15))));
	if (plain) {
		picture = vec4(0.12, 0.17, 0.06, leaf ? step(length(UV - 0.5), 0.45) : 1.0);
	}
	vec3 colour = picture.rgb * COLOR.rgb * 1.6;
	if (skin == 3) {
		// Seen from below a skirt is dark.
		colour *= FRONT_FACING ? 1.25 : 0.4;
	}
	if (skin == 2 || skin == 4 || skin == 11 || skin == 13) {
		colour *= vec3(0.80, 0.92, 0.80);
	}
	ROUGHNESS = 0.92;
	SPECULAR = 0.2;
	if (!FRONT_FACING) {
		// The light of a leaf comes from its crown, whichever side is seen.
		NORMAL = -NORMAL;
	}
	if (leaf) {
		// Smaller copies of a picture lose their thin leaves; let more of them through.
		vec2 px = max(abs(dFdx(UV)), abs(dFdy(UV))) * 512.0;
		float copy = max(0.0, log2(max(px.x, px.y)));
		ALPHA = clamp(picture.a * (1.0 + 0.3 * copy), 0.0, 1.0);
		ALPHA_SCISSOR_THRESHOLD = 0.45;
		BACKLIGHT = colour * vec3(0.30, 0.36, 0.2);
	} else if (skin == 16) {
		float vein = abs(noise(shape_at * 2.3) - 0.5) + 0.35 * abs(noise(shape_at * 7.0 + 9.0) - 0.5);
		float metal = smoothstep(0.13, 0.05, vein);
		// Its own colour runs in veins and stains the stone around them.
		vec3 stone = mix(picture.rgb * vec3(0.55, 0.50, 0.46), COLOR.rgb * 0.5, 0.4 * smoothstep(0.32, 0.1, vein));
		colour = mix(stone, COLOR.rgb * 0.9 * (0.4 + 0.9 * noise(shape_at * 24.0)), metal);
		ROUGHNESS = mix(0.9, 0.38, metal);
		METALLIC = 0.55 * metal;
		SPECULAR = 0.5;
	} else if (skin == 15) {
		// Moss on top.
		vec3 up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz;
		float moss = smoothstep(0.55, 0.95, up.y + 0.5 * noise(shape_at * 4.0) - 0.3);
		colour = mix(colour, vec3(0.09, 0.115, 0.03) * (0.6 + 0.8 * noise(shape_at * 30.0)), moss * 0.75);
	}
	ALBEDO = colour;
}
