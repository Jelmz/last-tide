shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
render_mode unshaded, depth_draw_never, blend_mix, shadows_disabled;
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float foe = 0.0;
instance uniform float life = 1.0;
// A charged pool: flat light with lightning jumping across it.
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x); float lim = .95 + .018 * sin(a * 5.0 + TIME * 3.0) + .014 * sin(a * 9.0 - TIME * 4.0); if (r > lim) discard;
	float t = floor(TIME * 14.0); vec2 q = p * 2.8 + vec2(vnoise(p * 6.0 + t), vnoise(p * 6.0 - t + 9.0)) * 1.2; float v = abs(vnoise(q + t * 3.7) - .5); float arc = step(v, .035);
	float rim = step(lim - .055, r), in_ = step(abs(r - .70), .014) * step(.45, fract(a * .4775 + TIME * .5));
	vec3 pale = mix(col, vec3(1.0), .65); ALBEDO = mix(mix(col * .55, col * .85, step(r, .62 + .05 * sin(a * 4.0 - TIME * 2.0))), pale * 1.25, max(max(arc, rim), in_)); ALPHA = mix(.62, 1.0, max(max(arc, rim), in_)) * smoothstep(0.0, .15, life); if (foe > .5 && rim > .5) ALBEDO = vec3(1.0, .03, .10);
}
