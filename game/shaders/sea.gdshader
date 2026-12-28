shader_type spatial;
#include "res://shaders/common.gdshaderinc"
render_mode cull_back, depth_draw_always, specular_schlick_ggx, diffuse_burley;
// The tide: black water with a torn, foaming front at the edge of the safe ground.
uniform float radius = 106.0;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
varying vec3 wp;
float wave(vec2 p) { return sin(p.x * .55 + TIME * 1.1) * .5 + sin(p.y * .7 - TIME * .9 + p.x * .3) * .4 + sin((p.x + p.y) * 1.3 + TIME * 1.9) * .18; }
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float r = length(wp.xz), k = smoothstep(radius - 1.0, radius + 5.0, r);
	VERTEX.y += k * .3 + wave(wp.xz) * .13 * k + smoothstep(radius + 14.0, radius + 60.0, r) * wave(wp.xz * .4) * .9 - .06;
	wp.y = VERTEX.y;
}
void fragment() {
	float r = length(wp.xz); float ang = atan(wp.z, wp.x);
	float edge = radius + (vnoise(vec2(ang * radius * .5, TIME * .35)) - .5) * 1.7 + sin(TIME * .8 + ang * 9.0) * .3;
	if (r < edge) discard;
	vec2 p = wp.xz; float t = TIME;
	vec2 g = vec2(0.0); float amp = .5; mat2 m = mat2(vec2(.8, .6), vec2(-.6, .8)); vec2 q = p * .55;
	for (int i = 0; i < 4; i++) { vec2 e = vec2(.06, 0); float h = vnoise(q + t * .5); g += vec2(vnoise(q + e.xy + t * .5) - h, vnoise(q + e.yx + t * .5) - h) / .06 * amp; q = m * q * 2.0 + t * .2; amp *= .55; }
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3(-g.x * .4, 1.0, -g.y * .4)), 0.0)).xyz);
	float in_ = r - edge;
	float f = smoothstep(1.5, .0, in_) * .9 + smoothstep(.55, .8, fbm(p * 1.5 + g * .3 + t * .25)) * smoothstep(9.0, .5, in_) * .75 + smoothstep(.74, .9, fbm(p * .55 + vec2(t * .2, 0))) * .3;
	f *= smoothstep(.25, .7, fbm(p * 4.0 - t * .4) + .22);
	ALBEDO = mix(vec3(.008, .018, .022), vec3(.52, .58, .58), clamp(f, 0.0, 1.0));
	ROUGHNESS = mix(.045, .7, clamp(f, 0.0, 1.0)); SPECULAR = .55; METALLIC = 0.0;
	ALPHA = clamp(smoothstep(0.0, .5, in_) * .35 + smoothstep(0.0, 6.0, in_) * .6 + f * .6, 0.0, .97);
}
