shader_type spatial;
// Felt in three close, flat tones, at 128 pixels per metre like everything else.

uniform vec3 dark : source_color;
uniform vec3 middle : source_color;
uniform vec3 light : source_color;

varying vec3 at;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = smoothstep(0.0, 1.0, p - cell);
	return mix(mix(hash(cell), hash(cell + vec2(1, 0)), f.x), mix(hash(cell + vec2(0, 1)), hash(cell + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Marks are at least four pixels wide, like the strokes on the props, or they blur away at this distance.
	vec2 mark = floor(at.xz * 32.0 + 0.01);
	float nap = noise(mark / 9.0) * 0.55 + noise(mark / 3.0 + 7.0) * 0.45;
	ALBEDO = nap < 0.36 ? dark : nap > 0.64 ? light : middle;
	// A few loose tufts.
	if (hash(mark + 3.0) > 0.965) {
		ALBEDO = nap < 0.5 ? middle * 1.12 : dark;
	}
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
}
