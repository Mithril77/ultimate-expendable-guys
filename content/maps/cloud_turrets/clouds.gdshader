shader_type spatial;
render_mode unshaded, shadows_disabled;
// Low-poly clouds in a few flat tones. Each facet gets one tone, with pixelled edges where tones meet.

uniform vec3 light : source_color = vec3(1.0, 0.95, 0.88);
uniform vec3 middle : source_color = vec3(0.93, 0.83, 0.8);
uniform vec3 dim : source_color = vec3(0.77, 0.7, 0.77);
uniform vec3 dark : source_color = vec3(0.6, 0.58, 0.7);
uniform vec3 to_sun = vec3(0.55, 0.6, 0.4);
uniform float swell = 1.2; // How far they heave, in metres.
uniform float low = -17.0; // Height of the deepest valleys and the tops.
uniform float high = -9.0;

varying vec3 at;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = smoothstep(0.0, 1.0, p - cell);
	return mix(mix(hash(cell), hash(cell + vec2(1, 0)), f.x), mix(hash(cell + vec2(0, 1)), hash(cell + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float lift = (noise(at.xz * 0.05 + TIME * 0.12) - 0.5) * 2.0 * swell;
	at.y += lift;
	VERTEX.y += lift / length(MODEL_MATRIX[1].xyz);
}

void fragment() {
	vec3 facet = normalize(cross(dFdx(at), dFdy(at)));
	facet *= sign(dot(facet, CAMERA_POSITION_WORLD - at));
	float lit = dot(facet, normalize(to_sun)) * 0.55 + smoothstep(low, high, at.y) * 0.6;
	lit += (hash(floor(at.xz * 8.0 + 0.01) + floor(at.y * 8.0)) - 0.5) * 0.04;
	ALBEDO = lit > 0.86 ? light : lit > 0.62 ? middle : lit > 0.36 ? dim : dark;
}
