shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
#include "res://shaders/mirror.gdshaderinc"
#include "res://shaders/pbr.gdshaderinc"
render_mode unshaded, cull_back, depth_draw_always, shadows_disabled;
// The tide: flat bands of dusk water behind a torn front of foam at the edge of the safe ground,
// with the sky and whatever stands at the shore reflected in it.
uniform float radius = 106.0;
varying vec3 wp;
float wave(vec2 p) { return sin(p.x * .55 + TIME * 1.1) * .5 + sin(p.y * .7 - TIME * .9 + p.x * .3) * .4 + sin((p.x + p.y) * 1.3 + TIME * 1.9) * .18; }
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float r = length(wp.xz), k = smoothstep(radius - 1.0, radius + 5.0, r);
	VERTEX.y += k * .3 + wave(wp.xz) * .13 * k + smoothstep(radius + 14.0, radius + 60.0, r) * wave(wp.xz * .4) * .9 - .06;
}
float cut(float a, float x) { float f = max(.004, fwidth(x)); return smoothstep(a - f, a + f, x); }
void fragment() {
	vec2 p = wp.xz; float r = length(p), ang = atan(p.y, p.x), t = TIME;
	float edge = radius + (vnoise(p * .6 + t * .3) - .5) * 1.7 + sin(t * .8 + ang * 9.0) * .3; float in_ = r - edge; if (in_ < 0.0) discard;
	vec3 c = mix(vec3(.050, .150, .270), vec3(.030, .085, .205), cut(2.4, in_ + fbm(p * .7 + t * .1) * 1.6)); c = mix(c, vec3(.022, .048, .150), cut(7.5, in_ + fbm(p * .4 - t * .07) * 3.0));
	float gl = fbm(vec2((p.x - p.y) * .20, (p.x + p.y) * .85) + vec2(t * .12, sin(t * .3) * .2)); c = mix(c, vec3(.150, .150, .400), cut(.63, gl)); c = mix(c, vec3(.75, .48, .60), cut(.735, gl));
	float line = abs(in_ - 2.1 - .8 * sin(t * .7 + ang * 14.0) - fbm(p * .9) * 1.4); float f = 1.0 - cut(.55 + .45 * fbm(p * 2.2 - t * .4), in_); f = max(f, (1.0 - cut(.10, line)) * cut(.42, fbm(p * 1.3 + t * .1)));
	f = max(f, (1.0 - cut(.07, abs(in_ - 4.3 - .9 * sin(t * .5 + ang * 11.0) - fbm(p * .6) * 2.0))) * cut(.5, fbm(p * .9 - t * .08)));
	vec2 g2 = vec2(fbm(p * .9 + vec2(t * .25, 0.0)) - fbm(p * .9 + vec2(t * .25 + .35, 0.0)), fbm(p * .9 + vec2(0.0, -t * .2)) - fbm(p * .9 + vec2(.0, .35 - t * .2))); float far = length(fwidth(p)); g2 *= 1.0 / (1.0 + far * far * 60.0); // waves too small to see lie flat
	vec3 wn = normalize(vec3(g2.x * 1.1, 1.0, g2.y * 1.1));
	vec3 ve = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz; vec3 rd = reflect(-ve, wn); rd.y = abs(rd.y); float fr = .16 + .30 * pow(1.0 - clamp(dot(wn, ve), 0.0, 1.0), 3.0);
	vec3 sky_ = heaven(rd, .05) * vec3(.70, .62, .95); vec4 seen = mirrored(SCREEN_UV, g2 * 1.2, 0.0, sky_); float near_ = 1.0 - smoothstep(18.0, 45.0, in_);
	c = mix(c, mix(sky_, seen.rgb, near_), max(fr, seen.a * near_ * .6) * smoothstep(.2, 1.6, in_));
	c += vec3(1.0, .82, .62) * smoothstep(.992, .998, dot(rd, normalize(vec3(-.62, .38, -.68)))) * .8 * (1.0 - smoothstep(.05, .2, far)); // the last of the sun, broken on the waves
	ALBEDO = mix(c, vec3(.86, .93, .98), f); ALPHA = clamp(.72 + in_ * .12 + f, 0.0, 1.0);
}
