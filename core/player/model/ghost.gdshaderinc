// What everyone flying around to place props looks like: see-through, glowing blue, with brighter edges.
const vec3 GHOST_BLUE = vec3(0.22, 0.55, 1.0); // Linear.

// The glow and the alpha. The brightness of what is there still shows, so that faces and clothes can be made out.
vec4 ghost(vec3 colour, vec3 normal, vec3 view) {
	float light = sqrt(dot(colour, vec3(0.2126, 0.7152, 0.0722)));
	float rim = pow(1.0 - abs(dot(normalize(normal), view)), 2.0);
	return vec4(GHOST_BLUE * (0.45 + 0.9 * light) + vec3(0.35, 0.8, 1.0) * rim, 0.45 + 0.35 * rim);
}
