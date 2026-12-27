shader_type spatial;
// Inks the outside of every solid shape, not the edges within it. See-through things are drawn after it, on top.
render_mode unshaded, fog_disabled, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled;
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D normal_tex : hint_normal_roughness_texture, filter_nearest;
uniform float width = 1.0;
uniform float strength = 0.85;
// White outlines on what the player can use, see highlight.gd. Widths in pixels at 1080p.
uniform float thin = 1.5;
uniform float thick = 4.0;
uniform bool in_reach = false;
uniform float vivid = 1.1;
uniform float depth = 0.25; // How many metres behind a shape things must be for it to get a line there.
void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }
vec3 place(vec2 uv, mat4 inv) {
	vec4 p = inv * vec4(uv * 2.0 - 1.0, texture(depth_tex, uv).r, 1.0);
	return p.xyz / p.w;
}
vec3 facing(vec2 uv) { return normalize(texture(normal_tex, uv).xyz * 2.0 - 1.0); }
// 0 for most things, 1 for what can be used and 2 for what is in reach.
int mark_at(vec2 uv) {
	float roughness = texture(normal_tex, uv).a;
	return abs(roughness - 0.08) < 0.012 ? 1 : abs(roughness - 0.125) < 0.012 ? 2 : 0;
}
// How far away a marked thing is that touches a ring round here, or 0.
float ring(vec2 uv, vec2 size, int least, mat4 inv) {
	for (int i = 0; i < 12; i++) {
		float angle = float(i) * TAU / 12.0;
		vec2 there = uv + vec2(cos(angle), sin(angle)) * size;
		if (mark_at(there) >= least) {
			return -place(there, inv).z;
		}
	}
	return 0.0;
}
void fragment() {
	vec2 px = width / VIEWPORT_SIZE;
	vec3 p = place(SCREEN_UV, INV_PROJECTION_MATRIX);
	vec3 n = facing(SCREEN_UV);
	float away = -p.z;
	float outline = 0.0;
	vec2 ways[4] = { vec2(1, 0), vec2(-1, 0), vec2(0, 1), vec2(0, -1) };
	for (int i = 0; i < 4; i++) {
		vec2 uv = SCREEN_UV + ways[i] * px;
		vec3 q = place(uv, INV_PROJECTION_MATRIX);
		// Only the far side of an edge is inked, so thin things keep their width.
		float gap = (away + q.z);
		float flat_gap = abs(dot(n, q - p));
		outline = max(outline, step(depth + away * 0.012, gap) * step(depth * 0.5 + away * 0.006, flat_gap));
	}
	outline *= 1.0 - smoothstep(35.0, 90.0, away);
	vec3 colour = texture(screen, SCREEN_UV).rgb;
	colour = max(mix(vec3(dot(colour, vec3(0.3, 0.59, 0.11))), colour, vivid), 0.0);
	ALBEDO = mix(colour, colour * 0.12 + vec3(0.008, 0.004, 0.006), outline * strength);
	if (mark_at(SCREEN_UV) == 0) {
		vec2 pixel = max(VIEWPORT_SIZE.y / 1080.0, 0.7) / VIEWPORT_SIZE;
		float found = ring(SCREEN_UV, pixel * thin, 1, INV_PROJECTION_MATRIX);
		if (in_reach && found == 0.0) {
			found = ring(SCREEN_UV, pixel * thick * 0.6, 2, INV_PROJECTION_MATRIX);
			if (found == 0.0) {
				found = ring(SCREEN_UV, pixel * thick, 2, INV_PROJECTION_MATRIX);
			}
		}
		// Not over what stands in front of it.
		if (found > 0.0 && away > found - 0.3) {
			ALBEDO = vec3(1.0);
		}
	}
}
