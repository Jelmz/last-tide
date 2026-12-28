shader_type spatial;
render_mode depth_draw_never, blend_mix, shadows_disabled;
#include "res://shaders/noise.gdshaderinc"
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
instance uniform float life = 1.0;
// A charged pool: black water with lightning crawling over it.
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x); float lim = .96 - .12 * fbm(vec2(cos(a), sin(a)) * 2.0 + 3.0); float m = smoothstep(lim, lim - .06, r);
	float t = floor(TIME * 14.0); vec2 q = p * 3.2 + vec2(fbm(p * 5.0 + t), fbm(p * 5.0 - t + 9.0)) * 1.3; float v = abs(vnoise(q + t * 3.7) - .5); float arc = smoothstep(.035, .0, v) * step(.35, hash(vec2(t, 1.0)) + .3);
	ALBEDO = vec3(.008, .012, .016); ROUGHNESS = .04; SPECULAR = .8; NORMAL_MAP = vec3(.5 + .06 * sin(p.x * 30.0 + TIME * 6.0), .5 + .06 * cos(p.y * 27.0 - TIME * 5.0), 1.0);
	EMISSION = col * (arc * 6.0 + smoothstep(.09, .0, abs(r - lim + .05)) * 2.2 + .1); ALPHA = m * .9 * smoothstep(0.0, .15, life);
}
