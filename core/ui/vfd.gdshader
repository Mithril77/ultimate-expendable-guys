shader_type canvas_item;
// The wires in front of a vacuum fluorescent display, a faint glow behind them, and its dark corners.

uniform vec2 pixels = vec2(738.0, 132.0);

void fragment() {
	vec2 at = UV * pixels;
	vec2 wire = step(2.0, mod(at, 3.0));
	vec2 off = UV * 2.0 - 1.0;
	float dark = max(wire.x * 0.16, wire.y * 0.34) + 0.25 * smoothstep(0.7, 2.0, dot(off * off, vec2(1.0)));
	float glow = 0.05 * (1.0 - 0.5 * abs(off.y));
	COLOR = vec4(vec3(0.2, 0.9, 0.75) * glow / (glow + dark + 0.001), min(glow + dark, 1.0));
}
