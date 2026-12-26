shader_type spatial;
// The glow rising from a banner's ring, in chunky pixels and a few flat steps. Put it on an open cylinder.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform vec4 color : source_color = vec4(0.3, 1.0, 0.4, 1.0);
uniform float height = 0.9;

varying vec3 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	float up = floor((at.y + height * 0.5) * 32.0) / 32.0 / height;
	float column = floor(atan(at.z, at.x) / TAU * 400.0);
	float wave = 0.5 + 0.25 * sin(column * TAU * 5.0 / 400.0 + TIME * 1.4) + 0.25 * sin(column * TAU * 9.0 / 400.0 - TIME * 2.1);
	float glow = floor(clamp(1.0 - up * (1.2 + 1.8 * wave), 0.0, 1.0) * 5.0) / 5.0;
	// Sparks drift up a few of the columns.
	float roll = fract(sin(mod(column, 400.0) * 12.9898) * 43758.5453);
	float spark = step(0.93, roll) * step(abs(up - fract(roll * 17.0 + TIME * (0.15 + 0.2 * roll))), 0.03);
	ALBEDO = color.rgb;
	ALPHA = max(glow * 0.65, spark * (1.0 - up));
}
