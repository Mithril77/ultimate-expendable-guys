// The character's surface. Bending a joint turns the corners of a polygon by different amounts, which
// would smear light across it. Where that happens, use the direction the polygon really faces.
uniform sampler2D albedo : source_color, filter_nearest_mipmap;
// Where to paint the irises (red) and their shaded top (green). UV2.x is 1 on the eyebrows. Clothes have neither.
uniform sampler2D face : filter_nearest_mipmap, hint_default_black;
// The eyes when closed or dead: red is painted over with skin, green is the lashes of closed eyes, blue the Xs.
uniform sampler2D marks : filter_nearest_mipmap, hint_default_black;
uniform sampler2D paint : source_color, filter_nearest_mipmap, hint_default_transparent; // Makeup, scars and the like, over the skin and the open eyes.
uniform vec4 dyed_brow : source_color = vec4(0.0); // Goes over the colour of the eyebrows.
uniform bool drawn_brows = false; // The paint has eyebrows of its own.
uniform int eyes = 0; // 0 open, 1 closed, 2 dead.
uniform vec3 lid : source_color = vec3(0.749, 0.537, 0.424);
uniform vec3 lash : source_color = vec3(0.2, 0.125, 0.114);
uniform vec3 brow : source_color;
uniform vec3 iris : source_color;
uniform vec3 iris_shade : source_color;

const float BENT = 0.2; // Radians per metre.

// Loose cloth stirs in the air, by as many metres as UV2.y is below 0.
void vertex() {
	float loose = max(-UV2.y, 0.0);
	VERTEX.xz += loose * vec2(sin(TIME * 1.9 + VERTEX.z * 9.0), sin(TIME * 1.4 + VERTEX.x * 9.0));
}

void fragment() {
	vec2 part = texture(face, UV).rg;
	ALBEDO = texture(albedo, UV).rgb * (1.0 - part.r - part.g) + part.r * iris + part.g * iris_shade;
	vec4 makeup = texture(paint, UV);
	ALBEDO = mix(ALBEDO, makeup.rgb, makeup.a);
	if (eyes > 0) {
		vec3 mark = texture(marks, UV).rgb;
		ALBEDO = mix(ALBEDO, lid, mark.r);
		ALBEDO = eyes == 1 ? mix(ALBEDO, lash, mark.g) : ALBEDO * (1.0 - mark.b);
	}
	if (!drawn_brows) {
		ALBEDO = mix(ALBEDO, mix(brow, dyed_brow.rgb, dyed_brow.a), UV2.x);
	}
	ROUGHNESS = 1.0;
	if (length(fwidth(NORMAL)) > BENT * length(fwidth(VERTEX))) {
		vec3 facing = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		NORMAL = facing * sign(dot(facing, VIEW));
	}
#ifdef GHOST
	ALPHA = 0.4;
#endif
}
