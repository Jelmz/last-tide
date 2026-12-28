shader_type spatial;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/inst.gdshaderinc"
render_mode unshaded, cull_front, shadows_disabled;
// The drawn line: the same body again, a hair larger, seen from the inside. px is its width on a screen 720 lines tall.
uniform float px = 2.0;
uniform vec3 col : source_color = vec3(.09, .07, .13);
uniform float crew = 0.0;
varying vec3 op; varying vec3 wp;
void vertex() {
	vec3 t_ = vec3(1.0, 0.0, 0.0), b_ = t_; drape(VERTEX, NORMAL, t_, b_, UV2);
	op = VERTEX; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec3 n = normalize(MODELVIEW_NORMAL_MATRIX * NORMAL); vec2 o = n.xy / max(length(n.xy), .001); o.y = -o.y;
	POSITION.xy += o * px * (VIEWPORT_SIZE.y / 720.0) * 2.0 / VIEWPORT_SIZE * POSITION.w * min(1.0, length(n.xy) * 2.0);
}
void fragment() {
	#ifdef SEE
	hide(FRAGCOORD.xy, wp, VIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	#endif
	if (gone > 0.0 && vnoise(op.xy * vec2(5.0, 2.2) + op.z * 4.0) * .55 + op.y * .24 - gone * 1.25 + .06 < 0.0) discard;
	ALBEDO = mix(col, team.rgb * .16, crew * .55);
}
