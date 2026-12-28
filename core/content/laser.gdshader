shader_type spatial;
render_mode unshaded, shadows_disabled;
// Never gets thinner than a pixel and a half, or it would break up into dashes from afar.

uniform float width;
const float MIN_PIXELS = 1.5;

void vertex() {
	float far = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z;
	float pixel = 2.0 * far / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); // Negative where the renderer flips the picture.
	VERTEX.xy *= max(1.0, pixel * MIN_PIXELS / width);
}

void fragment() {
	ALBEDO = vec3(1.0, 0.08, 0.05);
	ALPHA = 0.8;
}
