shader_type spatial;
// Felt in a few flat tones, at 128 pixels per metre like everything else.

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
	// Worn patches about eight pixels wide.
	float wear = noise(floor(at.xz * 128.0 + 0.01) / 8.0);
	ALBEDO = wear < 0.22 ? dark : wear > 0.8 ? light : middle;
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
}
