shader_type spatial;
render_mode unshaded, depth_draw_never, blend_mix, shadows_disabled;
#include "res://shaders/noise.gdshaderinc"
uniform vec3 col : source_color = vec3(1.0);
uniform float me = 0.0;
// Whose side you are on, chalked on the ground.
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x);
	float w = .035 + .02 * vnoise(vec2(a * 6.0, TIME * .7)); float ring = smoothstep(w, w * .3, abs(r - .84));
	float tick = me * smoothstep(.05, .02, abs(r - .95)) * step(.5, fract(a * 6.0 / 6.2832 + TIME * .05));
	float inner = smoothstep(.45, .84, r) * step(r, .84) * .2;
	ALBEDO = mix(col, vec3(1.0, .93, .8), tick) * 1.7; ALPHA = clamp(ring * .85 + inner + tick * .8, 0.0, 1.0);
}
