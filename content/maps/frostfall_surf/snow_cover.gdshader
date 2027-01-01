shader_type spatial;
render_mode diffuse_toon, specular_disabled, cull_disabled;
// A thin layer of snow, painted straight onto the ground. snow_cover.gd draws where it was trodden into `trail`: red is worn
// away, green is as far as snow gets pushed, so green without red is the rim beside a trail.

uniform sampler2D trail : hint_default_black, filter_linear, repeat_disable;
uniform sampler2D snow : source_color, filter_nearest_mipmap, repeat_enable;
uniform sampler2D ice : source_color, filter_nearest_mipmap, repeat_enable;
uniform bool on_ice = false; // Whether a trail shows ice, or only packed snow.
uniform vec4 area; // The least X and Z that `trail` covers, and its size in metres.
uniform vec3 tint : source_color = vec3(0.96, 0.98, 1.0); // As in course.gd.

const vec2 SUN = vec2(0.79, 0.61); // Toward it, as the map's Sun is turned.
const float LIP = 0.05; // Metres of shade that the edge of the snow throws into a trail.

varying vec2 at;

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1137) + 0.5);
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.y * 7.31);
}

vec2 marks(vec2 p, float soft) {
	// Whole pixels of the ground's textures, with a crumbly edge.
	p = (floor(p * 128.0) + 0.5) / 128.0;
	vec2 found = textureLod(trail, (p - area.xy) / area.zw, 0.0).rg + (hash(floor(p * 32.0)) - 0.5) * 0.6;
	return smoothstep(0.5 - soft, 0.5 + soft, found);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float soft = clamp(length(fwidth(at)) * 2.0, 0.01, 0.4); // So that edges far away don't flicker.
	vec2 here = marks(at, soft);
	float shade = here.r * (1.0 - marks(at + SUN * LIP, soft).r);
	vec3 white = texture(snow, at / 4.0).rgb;
	vec3 bare = on_ice ? texture(ice, at / 4.0).rgb : white * vec3(0.7, 0.79, 0.92);
	vec3 loose = white * mix(vec3(0.92, 0.945, 0.975), vec3(1.05), here.g);
	ALBEDO = mix(loose, bare * mix(1.0, 0.68, shade), here.r) * tint;
	ROUGHNESS = 0.05;
	SPECULAR = 0.0;
}
