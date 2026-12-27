shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, depth_draw_never;
// The burst of light behind whatever comes out of a loot chest: turning rays round a bright middle, in chunky pixels.

uniform vec3 color : source_color = vec3(1.0);
uniform float strength = 0.0;

void fragment() {
	vec2 at = (floor(UV * 96.0) + 0.5) / 96.0 * 2.0 - 1.0;
	float far = length(at);
	float way = atan(at.y, at.x);
	float rays = step(0.1, sin(way * 9.0 + TIME * 0.5)) * 0.5 + step(0.35, sin(way * 5.0 - TIME * 0.35)) * 0.35;
	float glow = (0.35 + rays) * smoothstep(1.0, 0.1, far) + smoothstep(0.55, 0.0, far) * 0.5;
	ALBEDO = color * floor(glow * 10.0) / 10.0 * strength;
}
