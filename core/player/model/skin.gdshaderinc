// The character's surface. Bending a joint turns the corners of a polygon by different amounts, which
// would smear light across it. Where that happens, use the direction the polygon really faces.
render_mode diffuse_toon, specular_disabled; // Toon: the roughness is how soft the edge of the shade is.
uniform float outline_mark = 0.05; // The roughness. Highlight changes it to outline whoever wears this.
uniform sampler2D albedo : source_color, filter_nearest_mipmap;
uniform sampler2D under : source_color, filter_nearest_mipmap, hint_default_transparent; // Undergarments (lower), or thin hair: goes over the skin.
uniform sampler2D under_upper : source_color, filter_nearest_mipmap, hint_default_transparent; // Upper undergarments: goes over skin and lower.
uniform bool hollow = false; // For the body around a skeleton: only the undergarments and the irises are there.
uniform bool eyeless = false; // Together with hollow: no irises either.
uniform bool has_lens = false; // For a robot: it glows in the colour of the iris where UV2.x is 1, unless the eyes are closed or dead.
uniform bool on_skin = false; // For thin hair: there is only skin_tone under it, no albedo.
uniform vec3 skin_tone : source_color = vec3(0.749, 0.537, 0.424);
// Where to paint the irises (red) and their shaded top (green). UV2.x is 1 on the eyebrows. Clothes have neither.
uniform sampler2D face : filter_nearest_mipmap, hint_default_black;
// The eyes when closed or dead: red is painted over with skin, green is the lashes of closed eyes, blue the Xs.
uniform sampler2D marks : filter_nearest_mipmap, hint_default_black;
uniform sampler2D paint : source_color, filter_nearest_mipmap, hint_default_transparent; // Makeup, scars and the like, over the skin and the open eyes.
uniform vec3 painted_brow : source_color = vec3(0.353, 0.176, 0.071); // Never set. 5a2d12: eyebrows that a face draws in this colour take on that of the hair.
uniform vec4 dyed_brow : source_color = vec4(0.0); // Goes over the colour of the eyebrows.
uniform bool drawn_brows = false; // The paint has eyebrows of its own.
uniform int eyes = 0; // 0 open, 1 closed, 2 dead.
uniform vec4 lid : source_color = vec4(0.0); // See-through means skin.
uniform vec3 lash : source_color = vec3(0.2, 0.125, 0.114);
uniform vec4 brow : source_color = vec4(0.0); // See-through means none, so skin.
uniform vec3 iris : source_color;
uniform vec3 iris_shade : source_color;

const vec3 PAINTED_SKIN = vec3(0.521, 0.250, 0.150); // bf896c, but linear. Paint in the default skin's colour takes on the real one.
const float BENT = 0.2; // Radians per metre.

// Loose cloth stirs in the air, by as many metres as UV2.y is below 0.
void vertex() {
	float loose = max(-UV2.y, 0.0);
	VERTEX.xz += loose * vec2(sin(TIME * 1.9 + VERTEX.z * 9.0), sin(TIME * 1.4 + VERTEX.x * 9.0));
}

void fragment() {
	vec2 part = texture(face, UV).rg;
	vec4 worn = texture(under, UV);
	vec3 body = mix(on_skin ? skin_tone : texture(albedo, UV).rgb, worn.rgb, worn.a);
	vec4 worn_upper = texture(under_upper, UV);
	body = mix(body, worn_upper.rgb, worn_upper.a);
	ALBEDO = body * (1.0 - part.r - part.g) + part.r * iris + part.g * iris_shade;
	vec4 makeup = texture(paint, UV);
	if (distance(makeup.rgb, PAINTED_SKIN) < 0.02) {
		makeup.rgb = skin_tone;
	} else if (distance(makeup.rgb, painted_brow) < 0.012) {
		makeup.rgb = mix(skin_tone, brow.rgb, brow.a);
	}
	ALBEDO = mix(ALBEDO, makeup.rgb, makeup.a);
	if (eyes > 0) {
		vec3 mark = texture(marks, UV).rgb;
		ALBEDO = mix(ALBEDO, mix(skin_tone, lid.rgb, lid.a), mark.r);
		ALBEDO = eyes == 1 ? mix(ALBEDO, lash, mark.g) : ALBEDO * (1.0 - mark.b);
	}
	if (!drawn_brows) {
		ALBEDO = mix(ALBEDO, mix(mix(skin_tone, brow.rgb, brow.a), dyed_brow.rgb, dyed_brow.a), UV2.x);
	}
	if (hollow) {
		float eye = eyes == 0 ? part.r + part.g : eyes == 1 ? texture(marks, UV).g : 0.0; // The dead have empty sockets.
		if (eyeless) {
			eye = 0.0;
		}
		if (eye < 0.5 && max(worn.a, worn_upper.a) < 0.5) {
			discard;
		}
		ALBEDO = eye < 0.5 ? body : iris;
		EMISSION = eye < 0.5 ? vec3(0.0) : iris * 0.8;
	}
	if (has_lens && UV2.x > 0.5) {
		vec3 bright = mix(iris, iris / max(max(iris.r, max(iris.g, iris.b)), 0.01), 0.5); // Dark eyes would hardly show.
		ALBEDO = texture(albedo, UV).rgb * bright * (eyes == 0 ? 1.0 : 0.12);
		EMISSION = eyes == 0 ? ALBEDO * 0.8 : vec3(0.0);
	}
	ROUGHNESS = outline_mark;
	SPECULAR = 0.0;
	if (length(fwidth(NORMAL)) > BENT * length(fwidth(VERTEX))) {
		vec3 facing = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		NORMAL = facing * sign(dot(facing, VIEW));
	}
#ifdef GHOST
	vec4 glow = ghost(ALBEDO, NORMAL, VIEW);
	ALBEDO = vec3(0.0);
	EMISSION = glow.rgb;
	ALPHA = glow.a;
#endif
}
