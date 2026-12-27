shader_type spatial;
render_mode diffuse_toon, specular_disabled;
// A grassy meadow, with bare earth round the tower and a path from the start to its door, in a few flat tones.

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
	vec3 low = vec3(0.09, 0.19, 0.07);
	vec3 high = vec3(0.23, 0.37, 0.13);
	float rough = (noise(p * 1.1) - 0.5) * 1.3 + (noise(p * 6.0) - 0.5) * 0.5;
	// How far from the tower's walls, straight and slanted.
	vec2 q = abs(p);
	float wall = max(max(q.x, q.y) - 8.0, (q.x + q.y - 12.0) * 0.7071);
	float track = max(abs(p.x - sin(p.y * 0.7) * 0.35) - 1.3, p.y - 16.0);
	track = min(track, length(p - vec2(0.0, 16.0)) - 2.1);
	if ((p.y > 0.0 && track + rough * 0.6 < 0.0) || wall + rough * 0.7 < 0.9) {
		low = vec3(0.2, 0.13, 0.085);
		high = vec3(0.38, 0.28, 0.18);
	} else if (max(q.x, q.y) + rough > 21.5) { // The forest floor.
		low = vec3(0.06, 0.11, 0.05);
		high = vec3(0.13, 0.2, 0.08);
		if (max(q.x, q.y) > 200.0) {
			low = vec3(0.25, 0.34, 0.18);
			high = vec3(0.32, 0.42, 0.22);
		}
	}
	ALBEDO = mix(low, high, floor(clamp(tone, 0.0, 0.99) * 5.0) / 4.0);
	ROUGHNESS = 0.05;
	SPECULAR = 0.0;
}
