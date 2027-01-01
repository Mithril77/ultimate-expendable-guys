shader_type spatial;
render_mode diffuse_toon, specular_disabled;
// The sand of the arena, in a few flat tones: raked round along the oval, trodden where people fight, with old stains.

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
	// Fine marks fade out before they get smaller than a pixel on the screen.
	float fine = 1.0 - smoothstep(12.0, 45.0, length(VERTEX));
	vec2 p = floor(at * 32.0) / 32.0;
	float out_there = length(p / vec2(30.0, 21.0)); // 1 at the wall.
	float tone = 0.55 + (noise(p * 0.3) - 0.5) * 0.5 + (noise(p * 8.0) - 0.5) * 0.5 * fine;
	tone += sin(out_there * 150.0 + noise(p * 0.5) * 3.0) * 0.1 * fine * smoothstep(0.35, 0.6, noise(p * 0.17 + 7.0));
	tone -= smoothstep(0.9, 1.0, out_there) * 0.35;
	vec3 low = vec3(0.36, 0.26, 0.16);
	vec3 high = vec3(0.62, 0.48, 0.31);
	vec3 color = mix(low, high, floor(clamp(tone, 0.0, 0.99) * 5.0) / 4.0);
	float stain = noise(p * 0.42 + 19.0) + (noise(p * 4.0) - 0.5) * 0.12;
	if (stain > 0.86 && out_there < 0.9) {
		color = mix(color, vec3(0.3, 0.13, 0.09), 0.55);
	}
	ALBEDO = color;
	ROUGHNESS = 0.05;
	SPECULAR = 0.0;
}
