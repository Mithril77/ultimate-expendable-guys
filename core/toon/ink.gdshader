shader_type spatial;
// Inks the edges of everything solid. See-through things are drawn after it, on top.
render_mode unshaded, fog_disabled, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled;
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D normal_tex : hint_normal_roughness_texture, filter_nearest;
uniform float width = 1.0;
uniform float strength = 0.85;
uniform float vivid = 1.1;
uniform float crease = 0.6;
void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }
vec3 place(vec2 uv, mat4 inv) {
	vec4 p = inv * vec4(uv * 2.0 - 1.0, texture(depth_tex, uv).r, 1.0);
	return p.xyz / p.w;
}
vec3 facing(vec2 uv) { return normalize(texture(normal_tex, uv).xyz * 2.0 - 1.0); }
void fragment() {
	vec2 px = width / VIEWPORT_SIZE;
	vec3 p = place(SCREEN_UV, INV_PROJECTION_MATRIX);
	vec3 n = facing(SCREEN_UV);
	float away = -p.z;
	float outline = 0.0;
	float fold = 0.0;
	vec2 ways[4] = { vec2(1, 0), vec2(-1, 0), vec2(0, 1), vec2(0, -1) };
	for (int i = 0; i < 4; i++) {
		vec2 uv = SCREEN_UV + ways[i] * px;
		vec3 q = place(uv, INV_PROJECTION_MATRIX);
		// Only the far side of an edge is inked, so thin things keep their width.
		float gap = (away + q.z);
		float flat_gap = abs(dot(n, q - p));
		outline = max(outline, step(0.05 + away * 0.012, gap) * step(0.03 + away * 0.006, flat_gap));
		fold = max(fold, step(dot(n, facing(uv)), crease) * step(abs(gap), 0.05 + away * 0.012));
	}
	outline *= 1.0 - smoothstep(35.0, 90.0, away);
	fold *= 1.0 - smoothstep(12.0, 30.0, away);
	vec3 colour = texture(screen, SCREEN_UV).rgb;
	colour = max(mix(vec3(dot(colour, vec3(0.3, 0.59, 0.11))), colour, vivid), 0.0);
	ALBEDO = mix(colour, colour * 0.12 + vec3(0.008, 0.004, 0.006), max(outline, fold * 0.75) * strength);
}
