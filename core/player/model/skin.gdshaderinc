// The character's surface. Bending a joint turns the corners of a polygon by different amounts, which
// would smear light across it. Where that happens, use the direction the polygon really faces.
uniform sampler2D albedo : source_color, filter_nearest_mipmap;
// Where to paint the irises (red) and their shaded top (green). UV2.x is 1 on the eyebrows. Clothes have neither.
uniform sampler2D face : filter_nearest_mipmap, hint_default_black;
uniform vec3 brow : source_color;
uniform vec3 iris : source_color;
uniform vec3 iris_shade : source_color;

const float BENT = 0.2; // Radians per metre.

void fragment() {
	vec2 part = texture(face, UV).rg;
	ALBEDO = texture(albedo, UV).rgb * (1.0 - part.r - part.g) + part.r * iris + part.g * iris_shade;
	ALBEDO = mix(ALBEDO, brow, UV2.x);
	ROUGHNESS = 1.0;
	if (length(fwidth(NORMAL)) > BENT * length(fwidth(VERTEX))) {
		vec3 facing = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		NORMAL = facing * sign(dot(facing, VIEW));
	}
#ifdef GHOST
	ALPHA = 0.4;
#endif
}
