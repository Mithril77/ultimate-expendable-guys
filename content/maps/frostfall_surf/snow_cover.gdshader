shader_type spatial;
render_mode diffuse_toon, specular_disabled, cull_disabled;
// Loose snow over the solid ground. snow_cover.gd draws where it was trodden into `trail`: red is pressed down, green is as
// far as snow gets pushed, so green without red is the ridge beside a trail.

uniform sampler2D trail : filter_linear, repeat_disable;
uniform sampler2D snow : source_color, filter_nearest_mipmap, repeat_enable;
uniform vec4 area; // The least X and Z that `trail` covers, and its size in metres.
uniform vec3 tint : source_color = vec3(0.96, 0.98, 1.0); // As in course.gd.
uniform float full_depth; // Metres of snow where the vertex colour is fully red.
uniform float ridge = 0.17;

varying vec2 at;
varying float pressed;
varying float tile;

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1137) + 0.5);
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.y * 7.31);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	vec2 marks = textureLod(trail, (at - area.xy) / area.zw, 0.0).rg;
	float depth = COLOR.r * full_depth;
	float loose = 1.0 - marks.r;
	float drift = 1.0 + 0.16 * sin(at.x * 0.9 + sin(at.y * 0.5) * 2.0) + 0.24 * (hash(floor(at * 16.0)) - 0.5);
	float rise = (depth * drift + marks.g * ridge * smoothstep(0.0, 0.1, depth)) * loose;
	// What is left of a trail is packed snow on the ground, and nothing at all on the ice.
	rise += mix(-0.04, mix(0.03, -0.06, COLOR.g), smoothstep(0.0, 0.04, depth) * mix(1.0, marks.r, COLOR.g));
	VERTEX.y += rise;
	pressed = marks.r;
	tile = COLOR.b;
}

void fragment() {
	vec3 across = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	NORMAL = dot(across, VERTEX) > 0.0 ? -across : across;
	vec3 tone = mix(vec3(0.886, 0.918, 0.957), vec3(1.0), tile);
	tone *= mix(vec3(1.0), vec3(0.72, 0.81, 0.93), floor(clamp(pressed, 0.0, 0.99) * 3.0) / 2.0);
	ALBEDO = texture(snow, at / 4.0).rgb * tint * tone;
	ROUGHNESS = 0.05;
	SPECULAR = 0.0;
}
