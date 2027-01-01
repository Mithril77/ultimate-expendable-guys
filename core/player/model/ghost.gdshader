shader_type spatial;
// For clothes and the like. The skin does the same in skin_ghost.gdshader.
render_mode cull_disabled, specular_disabled;
#include "res://core/player/model/ghost.gdshaderinc"

uniform sampler2D albedo : source_color, filter_nearest_mipmap, hint_default_white;
uniform vec4 tint : source_color = vec4(1.0);
uniform bool painted_corners = false; // The colour is in the vertices.
uniform bool two_sided = false;

void fragment() {
	if (!two_sided && !FRONT_FACING) {
		discard;
	}
	vec3 colour = texture(albedo, UV).rgb * tint.rgb;
	if (painted_corners) {
		colour *= COLOR.rgb;
	}
	vec4 glow = ghost(colour, NORMAL, VIEW);
	ALBEDO = vec3(0.0);
	EMISSION = glow.rgb;
	ALPHA = glow.a;
}
