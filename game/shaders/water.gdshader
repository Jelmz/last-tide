shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
render_mode cull_disabled, blend_mix, depth_draw_never, shadows_disabled, specular_schlick_ggx;
// Swirling black water: the waterspout and the drowning ring. UV.x runs round, UV.y runs up.
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float swirl = 3.0;
uniform float twist = 5.0;
uniform float density = 1.0;
instance uniform float seed = 0.0;
void vertex() {
	float a = UV.x * 6.2832; float n = vnoise(vec2(a * 2.0 + seed, UV.y * 5.0 - TIME * 4.0)) - .5;
	VERTEX.xz *= 1.0 + n * .28; VERTEX.x += sin(UV.y * 4.0 + TIME * 5.0 + seed) * .18 * UV.y * UV.y; VERTEX.z += cos(UV.y * 3.3 + TIME * 4.3 + seed) * .18 * UV.y * UV.y;
}
void fragment() {
	vec2 p = vec2(UV.x * 5.0 - TIME * swirl + UV.y * twist, UV.y * 3.0 - TIME * 1.6 + seed);
	float a = fbm(vec2(p.x * 2.0 * 1.0, p.y)) ; float seam = min(UV.x, 1.0 - UV.x); float b = fbm(vec2(abs(UV.x - .5) * 14.0 + TIME * swirl * .8, p.y * 2.0));
	float f = mix(b, a, smoothstep(.0, .12, seam)); float foam = smoothstep(.55, .78, f); float streak = smoothstep(.35, .7, f);
	float edge = pow(clamp(1.0 - abs(dot(NORMAL, VIEW)), 0.0, 1.0), 2.0);
	ALBEDO = mix(vec3(.01, .02, .028), vec3(.32, .36, .38), foam); ROUGHNESS = mix(.06, .6, foam); SPECULAR = .7;
	EMISSION = col * col * (edge * .35 + foam * .3) * density * 1.6;
	ALPHA = clamp((streak * .75 + edge * .35 + foam * .5) * density * smoothstep(0.0, .12, UV.y) * smoothstep(1.0, .75, UV.y), 0.0, .95);
}
