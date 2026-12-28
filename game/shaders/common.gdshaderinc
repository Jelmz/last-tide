#include "res://shaders/noise.gdshaderinc"
uniform vec3 hero_pos = vec3(0.0, -99.0, 0.0);
uniform float hide_radius = 0.16;
void hide(vec2 frag, vec3 wp, mat4 view, mat4 proj, vec2 size) {
	// Whatever stands between you and the camera melts away in a circle round you.
	vec4 h = view * vec4(hero_pos + vec3(0, 1.1, 0), 1.0); vec4 q = view * vec4(wp, 1.0);
	if (q.z < h.z + .6 || wp.y < .5) return;
	vec4 c = proj * h; vec2 s = (c.xy / c.w * vec2(.5, -.5) + .5) * size;
	float d = length((frag - s) * vec2(1.0, .82)) / (size.y * hide_radius);
	float n = hash(floor(frag)) * .55 + .45 * vnoise(frag * .06);
	if (d < .72 + n * .28 && n > smoothstep(.75, 1.0, d) * .99) discard;
}

