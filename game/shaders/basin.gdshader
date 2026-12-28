shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
render_mode unshaded, depth_draw_never, blend_mix, shadows_disabled;
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float foe = 0.0;
instance uniform float life = 1.0;
// Deep water in the ground: three flat depths, broken rings running outwards, a lip of foam in its owner's colour.
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x); float lim = .93 + .03 * sin(a * 5.0 + TIME * 1.3) + .02 * sin(a * 9.0 - TIME * 1.9); if (r > lim) discard;
	vec3 c = mix(vec3(.012, .035, .120), vec3(.022, .095, .235), step(.52 + .03 * sin(a * 4.0 + TIME), r)); c = mix(c, vec3(.040, .180, .340), step(.74 + .02 * sin(a * 6.0 - TIME * 1.4), r));
	float w = fract(r * 3.2 - TIME * .55); float ring = step(w, .07) * step(.42, fract(a * .955 + floor(r * 3.2 - TIME * .55) * .37)) * step(.18, r); float foam = step(lim - .05, r);
	ALBEDO = mix(mix(c, vec3(.42, .80, .90), ring), mix(col, vec3(1.0), .45) * 1.15, foam); ALPHA = mix(.93, 1.0, foam) * smoothstep(0.0, .25, life); if (foe > .5 && foam > .5) ALBEDO = vec3(1.0, .03, .10);
}
