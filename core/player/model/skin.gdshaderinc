// The character's surface. Bending a joint turns the corners of a polygon by different amounts, which
// would smear light across it. Where that happens, use the direction the polygon really faces.
uniform sampler2D albedo : source_color, filter_nearest_mipmap;

const float BENT = 0.2; // Radians per metre.

void fragment() {
	ALBEDO = texture(albedo, UV).rgb;
	ROUGHNESS = 1.0;
	if (length(fwidth(NORMAL)) > BENT * length(fwidth(VERTEX))) {
		vec3 facing = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		NORMAL = facing * sign(dot(facing, VIEW));
	}
#ifdef GHOST
	ALPHA = 0.4;
#endif
}
