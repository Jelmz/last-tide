shader_type spatial;
render_mode depth_draw_never, blend_mix, shadows_disabled;
#include "res://shaders/noise.gdshaderinc"
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
instance uniform float life = 1.0;
// A patch of deep water in the ground: black in the middle, rings running outwards, foam at a ragged edge.
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x); float lim = .94 - .16 * fbm(vec2(cos(a), sin(a)) * 1.8 + 5.0 + TIME * .12); float m = smoothstep(lim, lim - .1, r);
	float w = sin(r * 26.0 - TIME * 5.0 + 3.0 * fbm(p * 3.0 + TIME * .3)); float foam = smoothstep(.13, .0, abs(r - lim + .09)) * smoothstep(.3, .65, fbm(p * 7.0 + vec2(TIME * .4, -TIME * .3))) + smoothstep(.62, .8, fbm(p * 5.0 - TIME * .25)) * .35 * smoothstep(.2, .6, r);
	ALBEDO = mix(vec3(.004, .009, .012), vec3(.3, .36, .38), clamp(foam, 0.0, 1.0)); ROUGHNESS = mix(.04, .6, clamp(foam, 0.0, 1.0)); SPECULAR = .8; NORMAL_MAP = vec3(vec2(.5) + p / max(r, .05) * w * .13 * smoothstep(1.0, .3, r), 1.0);
	EMISSION = col * (smoothstep(.1, .0, abs(r - lim + .05)) * .5 + foam * .15); ALPHA = m * .95 * smoothstep(0.0, .25, life);
}
