shader_type spatial;
// Soft felt: a few close tones that drift into each other, at 128 pixels per metre like everything else.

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
	vec2 pixel = floor(at.xz * 128.0 + 0.01);
	// Broad, gentle shading with a little fuzz to blur where one tone meets the next.
	float nap = noise(pixel / 90.0) * 0.6 + noise(pixel / 30.0 + 7.0) * 0.25 + hash(pixel) * 0.15;
	nap = floor(smoothstep(0.2, 0.8, nap) * 6.0) / 5.0;
	ALBEDO = nap < 0.5 ? mix(dark, middle, nap * 2.0) : mix(middle, light, nap * 2.0 - 1.0);
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
}
