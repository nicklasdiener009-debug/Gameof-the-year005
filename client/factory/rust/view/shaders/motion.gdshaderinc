const float TURNS = 8.0;

// Where a part is between rest (0) and its highest point (1). It is raised slowly, falls by its own
// weight, and lies still for a moment.
float stroke(float turn) {
	float x = fract(turn);
	return x < 0.68 ? smoothstep(0.0, 0.68, x) : max(0.0, 1.0 - pow((x - 0.68) / 0.16, 2.0));
}

vec3 turned(vec3 p, vec3 axis, float angle) {
	float c = cos(angle);
	return p * c + cross(axis, p) * sin(angle) + axis * dot(axis, p) * (1.0 - c);
}
