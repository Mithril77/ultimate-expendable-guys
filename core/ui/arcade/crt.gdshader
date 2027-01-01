shader_type canvas_item;
// The glass of an old television over the arcade machine's games: lines, dark corners and a slow band of light.

uniform vec2 pixels = vec2(960.0, 540.0);
uniform float corner = 30.0;
uniform vec4 frame : source_color = vec4(0.09, 0.067, 0.059, 1.0);

void fragment() {
	vec2 at = floor(UV * pixels / 3.0) * 3.0 + 1.5;
	vec2 past = max(abs(at - pixels / 2.0) - pixels / 2.0 + corner, 0.0);
	float line = step(2.0, mod(UV.y * pixels.y, 3.0)) * 0.22;
	vec2 off = UV * 2.0 - 1.0;
	float dark = smoothstep(0.75, 1.9, dot(off * off, vec2(1.0))) * 0.6;
	float band = smoothstep(0.12, 0.0, abs(fract(UV.y - TIME * 0.12) - 0.5)) * 0.035;
	float glare = smoothstep(0.02, 0.0, abs(off.x * 0.5 + off.y + 1.05) - 0.12) * 0.05;
	float shade = 1.0 - (1.0 - line) * (1.0 - dark);
	float light = band + glare;
	COLOR = vec4(vec3(light / max(light + shade, 0.001)), min(light + shade, 1.0));
	if (length(past) > corner) {
		COLOR = frame;
	}
}
