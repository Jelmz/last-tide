shader_type spatial;
#include "res://shaders/common.gdshaderinc"
render_mode cull_back, unshaded;
// Leaded glass, lit from inside.
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	hide(FRAGCOORD.xy, wp, VIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	vec2 u = UV * vec2(4.0, 9.0); vec2 q = vec2(u.x + u.y, u.x - u.y) * .8; vec2 f = abs(fract(q) - .5); float id = hash(floor(q) + floor(wp.xz));
	vec3 c = mix(mix(vec3(1.0, .56, .16), vec3(1.0, .30, .16), step(.72, id)), vec3(.35, .62, .85), step(.9, id));
	ALBEDO = mix(c * (.95 + .35 * step(.5, id)) * (.94 + .06 * sin(TIME * 7.0 + wp.x)), vec3(.05, .03, .09), step(.45, max(f.x, f.y)));
}
