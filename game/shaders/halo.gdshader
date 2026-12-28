shader_type spatial;
#include "res://shaders/inst.gdshaderinc"
#include "res://shaders/noise.gdshaderinc"
render_mode unshaded, cull_front, shadows_disabled;
// Whose side it is on: a thin bright line outside the ink. It sits a little behind the body, so it only shows round the outside.
// team.a of 0 turns it off: the dead, severed pieces and the menu have none.
uniform float px = 2.8;
varying vec3 op;
void vertex() {
	vec3 t_ = vec3(1.0, 0.0, 0.0), b_ = t_; drape(VERTEX, NORMAL, t_, b_, UV2);
	op = VERTEX; vec4 v = MODELVIEW_MATRIX * vec4(VERTEX, 1.0); POSITION = PROJECTION_MATRIX * v;
	vec4 w = PROJECTION_MATRIX * vec4(v.xyz + normalize(v.xyz) * .30, 1.0); POSITION.z = w.z / w.w * POSITION.w;
	vec3 n = normalize(MODELVIEW_NORMAL_MATRIX * NORMAL); vec2 o = n.xy / max(length(n.xy), .001); o.y = -o.y;
	POSITION.xy += o * px * (VIEWPORT_SIZE.y / 720.0) * 2.0 / VIEWPORT_SIZE * POSITION.w * min(1.0, length(n.xy) * 2.0);
	if (team.a < .5) POSITION = vec4(3.0, 3.0, 0.0, 1.0);
}
void fragment() {
	if (gone > 0.0 && vnoise(op.xy * vec2(5.0, 2.2) + op.z * 4.0) * .55 + op.y * .24 - gone * 1.25 + .06 < 0.0) discard;
	ALBEDO = team.rgb * 1.15;
}
