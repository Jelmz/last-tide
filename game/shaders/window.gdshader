shader_type spatial;
#include "res://shaders/common.gdshaderinc"
render_mode cull_back;
// Leaded glass, lit from inside by candles that never quite hold still.
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	hide(FRAGCOORD.xy, wp, VIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	vec2 u = UV * vec2(4.0, 9.0); vec2 q = vec2(u.x + u.y, u.x - u.y) * .8; vec2 f = abs(fract(q) - .5); float lead = smoothstep(.44, .47, max(f.x, f.y));
	float id = hash(floor(q) + floor(wp.xz)); vec3 c = mix(mix(vec3(1.0, .42, .1), vec3(.9, .1, .04), step(.72, id)), vec3(.25, .45, .6), step(.9, id));
	float fl = .8 + .2 * vnoise(vec2(TIME * 3.0, floor(wp.x + wp.z)));
	ALBEDO = vec3(.02); ROUGHNESS = mix(.15, .6, lead); METALLIC = lead;
	EMISSION = c * (1.0 - lead) * (.5 + id * .9) * smoothstep(1.25, .1, UV.y) * 2.4 * fl * step(.06, fract(id * 7.0));
}
