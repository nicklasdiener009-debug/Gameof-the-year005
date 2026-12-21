shader_type spatial;
// Glowing coals and hot iron: brighter and darker spots wander slowly.
varying vec3 place;
float hash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5); }
float noise(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
void vertex() { place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float heat = noise(place * 7.0 + vec3(0.0, -TIME * 0.5, TIME * 0.2)) * 0.65 + noise(place * 17.0 + TIME * 0.35) * 0.35;
	heat = smoothstep(0.22, 0.8, heat);
	ALBEDO = vec3(0.05, 0.02, 0.01);
	ROUGHNESS = 1.0;
	EMISSION = mix(vec3(0.75, 0.07, 0.01), vec3(1.0, 0.5, 0.13), heat) * mix(1.2, 7.0, heat);
}
