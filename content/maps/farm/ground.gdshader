shader_type spatial;
render_mode diffuse_toon, specular_disabled;
// Grass in the yard, a dirt track from the shed to the front door, and fields all round, in a few flat tones.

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
	vec3 low = vec3(0.13, 0.2, 0.07);
	vec3 high = vec3(0.27, 0.35, 0.12);
	bool yard = p.x > -20.6 && p.x < 24.6 && p.y > -40.6 && p.y < 36.6;
	if (yard) {
		float edge = abs(p.x - mix(-2.0, 2.0, smoothstep(-16.0, 0.0, p.y))) + (noise(p * 1.1) - 0.5) * 1.1 + (noise(p * 6.0) - 0.5) * 0.5;
		if (edge < 1.5 && p.y > -20.0 && p.y < 21.0) {
			low = vec3(0.2, 0.13, 0.075);
			high = vec3(0.38, 0.27, 0.16);
		}
	} else if (p.x > -46.0 && p.x < 50.0 && p.y > -66.0 && p.y < 62.0) {
		low = vec3(0.3, 0.2, 0.07);
		high = vec3(0.5, 0.36, 0.14);
	} else {
		float crop = hash(floor(at / vec2(70.0, 55.0)) + 40.0);
		if (crop > 0.55) {
			low = vec3(0.42, 0.31, 0.12);
			high = vec3(0.58, 0.44, 0.19);
		} else if (crop > 0.4) {
			low = vec3(0.22, 0.15, 0.09);
			high = vec3(0.32, 0.23, 0.14);
		}
	}
	ALBEDO = mix(low, high, floor(clamp(tone, 0.0, 0.99) * 5.0) / 4.0);
	ROUGHNESS = 0.05;
	SPECULAR = 0.0;
}
