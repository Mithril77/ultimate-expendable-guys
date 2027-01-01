shader_type spatial;
render_mode diffuse_toon, specular_disabled;
// Grass in the yard, a dirt track from the shed to the front door, and fields all round, in a few flat tones.

uniform vec4 yard_edges = vec4(-20.6, -40.6, 24.6, 36.6); // West, north, east and south.
uniform bool between_sheds = false; // The track goes from one team's shed to the other's instead, past the front of the house.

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
	bool yard = p.x > yard_edges.x && p.x < yard_edges.z && p.y > yard_edges.y && p.y < yard_edges.w;
	if (yard) {
		float from = between_sheds ? abs(p.y - 2.0 * (1.0 - smoothstep(14.0, 26.0, abs(p.x - 2.0)))) : abs(p.x - mix(-2.0, 2.0, smoothstep(-16.0, 0.0, p.y)));
		bool ends = between_sheds ? abs(p.x - 2.0) < 31.0 : p.y > -20.0 && p.y < 21.0;
		float edge = from + (noise(p * 1.1) - 0.5) * 1.1 + (noise(p * 6.0) - 0.5) * 0.5;
		if (edge < 1.5 && ends) {
			low = vec3(0.2, 0.13, 0.075);
			high = vec3(0.38, 0.27, 0.16);
		}
	} else if (p.x > yard_edges.x - 25.4 && p.x < yard_edges.z + 25.4 && p.y > yard_edges.y - 25.4 && p.y < yard_edges.w + 25.4) {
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
