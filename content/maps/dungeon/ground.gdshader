shader_type spatial;
render_mode diffuse_toon, specular_disabled;
// Lush grassy forest clearing outside the stone dungeon entrance, with a worn dirt path to the portcullis.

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
	if (at.x > -8.6 && at.x < 16.6 && at.y > -82.0 && at.y < 24.1) {
		discard;
	}
	float away = length(VERTEX);
	vec2 p = floor(at * 32.0) / 32.0;
	float fine = 1.0 - smoothstep(12.0, 45.0, away);
	float tone = 0.5 + (noise(p * 0.35) - 0.5) * 0.5 + (noise(p * vec2(9.0, 4.0)) - 0.5) * 0.55 * fine;
	vec3 low = vec3(0.09, 0.17, 0.06);
	vec3 high = vec3(0.21, 0.32, 0.11);
	bool clearing = p.x > -11.0 && p.x < 11.0 && p.y > 23.5 && p.y < 43.0;
	if (clearing) {
		low = vec3(0.13, 0.23, 0.08);
		high = vec3(0.28, 0.39, 0.14);
		float edge = abs(p.x) + (noise(p * 1.1) - 0.5) * 1.2 + (noise(p * 5.5) - 0.5) * 0.45;
		if (edge < 2.1 && p.y > 23.5 && p.y < 36.5) {
			low = vec3(0.2, 0.14, 0.08);
			high = vec3(0.36, 0.26, 0.16);
		}
	}
	ALBEDO = mix(low, high, floor(clamp(tone, 0.0, 0.99) * 5.0) / 4.0);
	ROUGHNESS = 0.05;
	SPECULAR = 0.0;
}
