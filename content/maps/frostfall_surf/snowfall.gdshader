shader_type spatial;
render_mode unshaded, skip_vertex_transform, cull_disabled, shadows_disabled;
// Falling snow, moved entirely here. The flakes fill a box round the camera, but each hangs in the world: one that leaves the
// box on one side comes back in on the other. They are see-through so that they get no ink outlines.

uniform vec3 box = vec3(36.0, 22.0, 36.0); // Metres.
uniform vec3 wind = vec3(0.7, -1.7, 0.35); // Metres per second.
uniform float size = 0.055;
uniform vec3 indoors_from = vec3(0.0); // The corners of a room that no snow falls in.
uniform vec3 indoors_to = vec3(0.0);
uniform vec3 color : source_color = vec3(0.96, 0.98, 1.0);

varying float seen;

void vertex() {
	// VERTEX is where in the box a flake starts, from 0 to 1, and UV which corner of it this is.
	vec3 seed = VERTEX;
	vec3 at = seed * box + wind * (0.75 + 0.5 * seed.x) * TIME;
	at.xz += vec2(sin(TIME * 1.1 + seed.y * 40.0), cos(TIME * 0.9 + seed.z * 40.0)) * 0.35;
	at = mod(at - CAMERA_POSITION_WORLD, box) - box * 0.5;
	float away = length(at);
	seen = smoothstep(0.6, 2.0, away) * (1.0 - smoothstep(box.y * 0.6, box.x * 0.5, away));
	vec3 place = at + CAMERA_POSITION_WORLD;
	if (all(greaterThan(place, indoors_from)) && all(lessThan(place, indoors_to))) {
		seen = 0.0;
	}
	VERTEX = mat3(VIEW_MATRIX) * at + vec3((UV - 0.5) * size * (0.6 + 0.8 * fract(seed.x * 57.0)), 0.0);
}

void fragment() {
	ALBEDO = color;
	ALPHA = seen * 0.9;
}
