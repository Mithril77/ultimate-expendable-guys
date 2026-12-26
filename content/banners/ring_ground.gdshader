shader_type spatial;
// The ring on the ground round a banner. Put it on a flat plane at least as wide as the ring.
render_mode unshaded, depth_draw_never, shadows_disabled;

uniform vec4 color : source_color = vec4(0.3, 1.0, 0.4, 1.0);
uniform float radius = 2.0;

varying vec3 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec2 spot = (floor(at.xz * 32.0) + 0.5) / 32.0;
	float far = length(spot);
	float turn = atan(spot.y, spot.x) / TAU;
	float edge = step(radius - 0.12, far) * step(far, radius);
	float dashes = step(radius - 0.3, far) * step(far, radius - 0.21) * step(0.4, fract(turn * 16.0 + TIME * 0.15));
	float glow = step(far, radius) * floor(smoothstep(radius - 1.0, radius, far) * 4.0) / 4.0;
	ALBEDO = color.rgb;
	ALPHA = max(max(edge * 0.9, dashes * 0.75), glow * 0.35);
}
