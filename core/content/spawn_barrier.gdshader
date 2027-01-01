shader_type spatial;
// A glowing wall round an area nobody can build in: brightest at its foot, with slanted bands, in chunky pixels and flat steps.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform vec4 color : source_color = vec4(1.0, 0.4, 0.3, 1.0);
uniform float height = 7.0;

varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 p = floor(at * 16.0) / 16.0;
	float up = clamp(p.y / height, 0.0, 1.0);
	float band = step(0.5, fract((p.x + p.z + p.y) * 0.25 - TIME * 0.12));
	float glow = floor((1.0 - up) * 6.0) / 6.0;
	ALBEDO = color.rgb;
	ALPHA = glow * mix(0.22, 0.42, band) + 0.5 * step(p.y, 0.12);
}
