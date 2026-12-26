shader_type spatial;
// Wood or felt in chunky pixels and a few flat tones, like the props.

uniform vec3 dark : source_color;
uniform vec3 middle : source_color;
uniform vec3 light : source_color;
/// Pixels per metre along x and z. Fewer along the grain stretches the marks.
uniform vec2 pixels = vec2(24.0);

varying vec3 at;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float roll = hash(floor(at.xz * pixels + 0.01));
	ALBEDO = roll < 0.2 ? dark : roll > 0.85 ? light : middle;
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
}
