shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// The wall of the sandstorm: sand whirling round in a few flat tones, thinner towards the top. See-through, so it gets no ink outlines.

uniform float thick = 1.0; // 0 before it forms.
uniform float tall = 48.0;
uniform vec3 dark : source_color = vec3(0.52, 0.35, 0.2);
uniform vec3 light : source_color = vec3(0.87, 0.68, 0.43);

varying vec3 at;
varying float up;

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1137, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float noise(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = smoothstep(0.0, 1.0, p - cell);
	vec2 o = vec2(0.0, 1.0);
	return mix(
		mix(mix(hash(cell), hash(cell + o.yxx), f.x), mix(hash(cell + o.xyx), hash(cell + o.yyx), f.x), f.y),
		mix(mix(hash(cell + o.xxy), hash(cell + o.yxy), f.x), mix(hash(cell + o.xyy), hash(cell + o.yyy), f.x), f.y), f.z);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - vec3(MODEL_MATRIX[3].x, 0.0, MODEL_MATRIX[3].z);
	up = at.y / tall;
}

void fragment() {
	float turn = TIME * 0.12;
	vec3 p = at;
	p.xz = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * p.xz;
	p = floor(p * 4.0) / 4.0;
	p.y -= TIME * 0.6;
	float tone = noise(p * vec3(0.09, 0.16, 0.09)) * 0.6 + noise(p * vec3(0.35, 0.8, 0.35) + 20.0) * 0.4;
	tone = floor(clamp((tone - 0.2) / 0.6, 0.0, 0.99) * 5.0) / 4.0;
	ALBEDO = mix(dark, light, tone);
	float top = 1.0 - smoothstep(0.35, 1.0, up + (tone - 0.5) * 0.35);
	ALPHA = thick * top * mix(0.72, 0.94, tone);
}
