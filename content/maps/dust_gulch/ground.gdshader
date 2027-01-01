shader_type spatial;
render_mode diffuse_toon, specular_disabled;
// Sand, with a packed dirt street through the town that runs out into the open ground, in a few flat tones.

varying vec2 at;

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1137));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.y * 7.31);
}

float noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = smoothstep(0.0, 1.0, p - cell);
	return mix(mix(hash(cell), hash(cell + vec2(1, 0)), f.x), mix(hash(cell + vec2(0, 1)), hash(cell + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float away = length(VERTEX);
	vec2 p = floor(at * 32.0) / 32.0;
	// Fine marks fade out before they get smaller than a pixel on the screen.
	float fine = 1.0 - smoothstep(12.0, 45.0, away);
	float tone = 0.5 + (noise(p * 0.35) - 0.5) * 0.5 + (noise(p * vec2(9.0, 4.0)) - 0.5) * 0.55 * fine;
	// Ripples that the wind has left.
	tone += sin(p.y * 2.2 + noise(p * 0.3) * 9.0) * 0.12 * fine;
	vec3 low = vec3(0.5, 0.33, 0.17);
	vec3 high = vec3(0.72, 0.52, 0.29);
	float street = max(abs(p.x - 2.0) - 5.0 + 3.5 * smoothstep(-4.0, 16.0, p.y), max(-68.0 - p.y, p.y - 18.0));
	if (street + (noise(p * 0.9) - 0.5) * 2.2 + (noise(p * 5.0) - 0.5) * 0.6 < 0.0) {
		low = vec3(0.35, 0.22, 0.12);
		high = vec3(0.53, 0.36, 0.2);
	}
	ALBEDO = mix(low, high, floor(clamp(tone, 0.0, 0.99) * 5.0) / 4.0);
	ROUGHNESS = 0.05;
	SPECULAR = 0.0;
}
