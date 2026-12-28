shader_type spatial;
#include "res://shaders/common.gdshaderinc"
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// Four scanned grounds blended by their own height: mud fills the gaps between cobbles, puddles fill the mud.
uniform sampler2D splat : filter_linear, repeat_disable;
uniform sampler2D cob_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cob_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cob_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D turf_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D turf_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D turf_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D shore_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D shore_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D shore_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float parallax = 0.0;
uniform float half_size = 130.0;
varying vec3 wp;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float r = length(wp.xz);
	float bumpy = (fbm(wp.xz * .35) - 1.0) * .1 /* only ever downwards, so nothing lying on the ground is cut through */ * smoothstep(0.0, .3, COLOR.r);
	VERTEX.y += bumpy - smoothstep(108.0, 128.0, r) * 3.2;
	NORMAL = vec3(0, 1, 0); TANGENT = vec3(1, 0, 0); BINORMAL = vec3(0, 0, 1);
}
vec3 nm(vec4 t) { vec2 q = t.rg * 2.0 - 1.0; return vec3(q, sqrt(max(.05, 1.0 - dot(q, q)))); }
void fragment() {
	vec4 s = texture(splat, wp.xz / (2.0 * half_size) + .5);
	float macro = fbm(wp.xz * .05), micro = fbm(wp.xz * .6);
	vec2 u1 = wp.xz * .24, u2 = wp.xz * .19 + 3.1, u3 = wp.xz * .17 + 7.7, u4 = wp.xz * .2;
	vec2 gx = dFdx(u1), gy = dFdy(u1);
	if (parallax > 0.0 && s.r > .15) { // cobbles with real depth, about 7 cm: march the view ray through their height, then settle between the last two steps
		vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz); vec2 st = -v.xz / max(.35, v.y) * parallax * .07 * .24 / 14.0; float h = 1.0, was = 0.0, gap = 0.0;
		for (int i = 0; i < 14; i++) { gap = h - textureGrad(cob_d, u1, gx, gy).a; if (gap <= 0.0) break; was = gap; u1 += st; h -= 1.0 / 14.0; }
		u1 -= st * clamp(-gap / max(1e-4, was - gap), 0.0, 1.0);
	}
	vec4 c1 = textureGrad(cob_d, u1, gx, gy), c2 = texture(mud_d, u2), c3 = texture(turf_d, u3), c4 = texture(shore_d, u4);
	// break up the repeat with a second, turned sample
	vec2 r2 = mat2(vec2(.8, .6), vec2(-.6, .8)) * wp.xz * .11; c3 = mix(c3, texture(turf_d, r2), smoothstep(.4, .6, macro)); c2 = mix(c2, texture(mud_d, r2 * 1.3), smoothstep(.6, .4, macro));
	vec4 w = vec4(s.r, s.g * (1.0 - s.r * .6), max(0.0, 1.0 - max(max(s.r, s.g * .92), s.b)), s.b);
	vec4 hh = w * 1.6 + vec4(c1.a, c2.a * .8, c3.a * .75, c4.a * .6) * step(.02, w) * .75;
	float top = max(max(hh.x, hh.y), max(hh.z, hh.w)) - .22; w = max(hh - top, 0.0); w /= dot(w, vec4(1.0));
	vec3 c = grade(c1.rgb, .35) * vec3(.6, .62, .66) * w.x + grade(c2.rgb, .8) * vec3(1.05, .98, .9) * w.y + grade(c3.rgb, .5) * vec3(.9, .92, .82) * w.z + grade(c4.rgb, .5) * .85 * w.w;
	vec3 a = textureGrad(cob_a, u1, gx, gy).rgb * w.x + texture(mud_a, u2).rgb * w.y + texture(turf_a, u3).rgb * w.z + texture(shore_a, u4).rgb * w.w;
	vec3 n = nm(textureGrad(cob_n, u1, gx, gy)) * w.x + nm(texture(mud_n, u2)) * w.y + nm(texture(turf_n, u3)) * w.z + nm(texture(shore_n, u4)) * w.w;
	float height = c1.a * w.x + c2.a * w.y + c3.a * w.z + c4.a * w.w;
	c *= mix(.72, 1.18, macro) * mix(.85, 1.1, micro);
	float pud = smoothstep(.0, .22, s.a * 1.15 - height * .62 - .12);
	float damp = clamp(.45 + s.a * .6 + (1.0 - height) * .35, 0.0, 1.0);
	c *= mix(1.0, .55, damp); c = mix(c, c * vec3(.32, .36, .38), pud);
	vec2 rip = vec2(sin(wp.x * 9.0 + TIME * 2.1) + sin(wp.z * 13.0 - TIME * 2.7), cos(wp.z * 10.0 + TIME * 1.9) + sin(wp.x * 12.0 + TIME * 3.1)) * .012;
	n = normalize(mix(n * vec3(1.35, 1.35, 1.0), vec3(rip, 1.0), pud));
	ALBEDO = c * .62;
	vec3 wn = normalize(vec3(n.x, n.z, -n.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	ROUGHNESS = mix(mix(a.g, .42, damp * .8), .035, pud);
	METALLIC = 0.0; SPECULAR = .5; AO = mix(a.r, 1.0, pud); AO_LIGHT_AFFECT = .4;
}
