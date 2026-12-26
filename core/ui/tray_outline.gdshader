shader_type canvas_item;
// Draws a line round every prop in the tray, coloured by rarity. In `mask` each prop is one flat
// colour: red is its number, green its rarity and blue whether the mouse is on it.

uniform sampler2D mask : filter_nearest;
uniform vec4 rarity_colors[8] : source_color;
/// In pixels of the texture.
uniform float width = 3.0;

void fragment() {
	COLOR = texture(TEXTURE, UV);
	vec4 here = texture(mask, UV);
	float mine = here.a > 0.5 ? here.r : 0.0;
	// Where two props touch, the higher number draws the line, so there is only one.
	vec4 best = vec4(mine, 0.0, 0.0, 0.0);
	for (int i = 0; i < 48; i++) {
		float angle = float(i % 16) * TAU / 16.0;
		float ring = float(i / 16 + 1) / 3.0;
		vec4 there = texture(mask, UV + vec2(cos(angle), sin(angle)) * ring * width * 1.8 * TEXTURE_PIXEL_SIZE);
		// Only the prop under the mouse gets the outer ring.
		if (there.a > 0.5 && there.r > best.r + 0.01 && (ring * 1.8 <= 1.21 || there.b > 0.5)) {
			best = there;
		}
	}
	if (best.r > mine + 0.01) {
		COLOR = vec4(rarity_colors[int(round(best.g * 8.0))].rgb, 1.0);
	}
}
