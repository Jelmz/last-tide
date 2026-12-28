shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, shadows_disabled;
#include "res://shaders/noise.gdshaderinc"
uniform vec3 col : source_color = vec3(1.0);
void fragment() {
	float edge = pow(clamp(1.0 - UV.y, 0.0, 1.0), 2.2); float n = vnoise(vec2(UV.y * 26.0, UV.x * 3.0));
	ALBEDO = (mix(vec3(.55, .6, .68), col, .35) * (edge * .7 + n * .25) + vec3(1.0) * smoothstep(.07, .0, UV.y) * .8) * COLOR.a * COLOR.a; ALPHA = 1.0;
}
