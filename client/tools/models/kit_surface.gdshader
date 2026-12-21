shader_type spatial;
// The one material of all machine and building models. The sheet comes from assets/source/models.
// It adds what a shared sheet cannot hold: large stains that differ per place, splashed earth near the
// ground and moss where water stays.
uniform sampler2D colour_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D glow_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 team_colour : source_color = vec3(0.62, 0.09, 0.07);
uniform float fire = 1.0;          // 0 = the machine stands still and its fire is low
instance uniform float hot = 0.0;    // glowing metal
const float EMBER_TOP = 3840.0 / 4096.0;
const float CLOTH_TOP = 3968.0 / 4096.0;
const float CLOTH_END = 4032.0 / 4096.0;
varying vec3 place;
varying float up;
varying float above;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float noise(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up = (MODEL_MATRIX * vec4(NORMAL, 0.0)).y;
	above = place.y;
}

void fragment() {
	vec3 c = texture(colour_map, UV).rgb * COLOR.rgb;
	vec3 orm = texture(orm_map, UV).rgb;
	float glow = step(EMBER_TOP, UV.y) * step(UV.y, CLOTH_TOP);
	float cloth = step(CLOTH_TOP, UV.y) * step(UV.y, CLOTH_END);
	c *= mix(vec3(1.0), team_colour * 1.4, cloth);
	float big = noise(place * 0.9) * 0.6 + noise(place * 2.7) * 0.4;
	float fine = noise(place * 9.0) * 0.6 + noise(place * 23.0) * 0.4;
	c *= mix(0.74, 1.24, big);
	c = mix(c, c * vec3(1.10, 0.97, 0.82), smoothstep(0.45, 0.8, noise(place * 1.7 + 9.0)) * 0.6);
	float splash = smoothstep(0.95, 0.0, above + (fine - 0.5) * 0.7) * 0.68;
	c = mix(c, vec3(0.085, 0.062, 0.040), splash * (1.0 - glow));
	float damp = smoothstep(0.35, 0.95, up) * smoothstep(0.50, 0.72, big + (fine - 0.5) * 0.55) * (1.0 - orm.b) * 0.65;
	c = mix(c, vec3(0.075, 0.085, 0.028), damp * (1.0 - glow) * (1.0 - cloth));
	ALBEDO = c;
	NORMAL_MAP = texture(normal_map, UV).rgb;
	NORMAL_MAP_DEPTH = 1.25;
	ROUGHNESS = clamp(orm.g + (fine - 0.5) * 0.22 + damp * 0.1, 0.05, 1.0);
	METALLIC = orm.b;
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.35;
	float flicker = 0.75 + 0.5 * noise(vec3(place.xz * 3.0, place.y * 2.0 - TIME * 1.4));
	EMISSION = texture(glow_map, UV).rgb * 5.0 * flicker * mix(0.15, 1.0, fire);
	EMISSION += vec3(3.2, 0.75, 0.10) * hot * hot * (0.55 + 0.7 * big);
}
