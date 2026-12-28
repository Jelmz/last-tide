shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
#include "res://shaders/pbr.gdshaderinc"
#include "res://shaders/mirror.gdshaderinc"
render_mode ambient_light_disabled, cull_back;
// Painted ground. The map says where the paving, mud, shore and puddles are; this draws them in chosen colours with clean edges,
// then gives each its own scanned grain and wetness. Puddles hold the island upside down.
uniform sampler2D splat : filter_linear, repeat_disable;
uniform float half_size = 130.0;
uniform float fine = 1.0;
uniform sampler2D p_mud : filter_linear_mipmap_anisotropic, repeat_enable; uniform sampler2D p_turf : filter_linear_mipmap_anisotropic, repeat_enable; uniform sampler2D p_shore : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 w; varying float ro; varying float shine;
void vertex() { w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; VERTEX.y -= smoothstep(108.0, 128.0, length(w.xz)) * 3.2; NORMAL = vec3(0.0, 1.0, 0.0); }
float cut(float a, float x) { float f = max(.004, fwidth(x)); return smoothstep(a - f, a + f, x); }
vec3 slab(float k) { vec3 s = mix(vec3(.205, .195, .325), vec3(.275, .250, .385), step(.35, k)); return mix(s, vec3(.365, .325, .435), step(.72, k)); }
void fragment() {
	vec2 p = w.xz; vec4 s = texture(splat, p / (2.0 * half_size) + .5);
	float n = fbm(p * .35), m = fbm(p * 1.3 + 9.0), t = fbm(p * 3.1 + 40.0);
	vec3 g = mix(vec3(.062, .115, .150), vec3(.095, .185, .180), cut(.47, n)); g = mix(g, vec3(.165, .260, .185), cut(.60, n + .10 * (m - .5))); g *= 1.0 + .22 * cut(.62, m) * .6;
	vec3 mud = mix(vec3(.130, .088, .135), vec3(.185, .125, .165), cut(.50, m)); mud = mix(mud, vec3(.245, .170, .195), cut(.66, t) * .8);
	vec3 col = mix(g, mud, cut(.50, s.g * (1.0 - s.r * .5) + (m - .5) * .55));
	vec3 sand = mix(vec3(.300, .235, .320), vec3(.400, .315, .360), cut(.46, n + .06 * sin(p.x * .8 + m * 6.0))); sand = mix(sand, vec3(.52, .42, .42), cut(.64, m));
	col = mix(col, sand, cut(.50, s.b + (m - .5) * .5));
	// Paving: a ringed court in the middle of the island, broken flags everywhere else.
	float r = length(p), k, gap; vec2 id, away = vec2(0.0); float lip;
	if (r < 12.4) {
		float ri = floor(r / 1.05), cnt = max(6.0, floor(6.28318 * (ri + .5) * 1.05 / 1.5)); float a = atan(p.y, p.x) / 6.28318 * cnt + ri * .37; id = vec2(floor(a), ri);
		vec2 f = vec2(fract(a), fract(r / 1.05)); gap = min(min(f.x, 1.0 - f.x) * 6.28318 * max(r, .4) / cnt, min(f.y, 1.0 - f.y) * 1.05); lip = step(.5, fract(f.y + .35));
		away = min(f.x, 1.0 - f.x) * 6.28318 * max(r, .4) / cnt < min(f.y, 1.0 - f.y) * 1.05 ? vec2(-p.y, p.x) / max(r, .1) * sign(f.x - .5) : p / max(r, .1) * sign(f.y - .5);
	} else {
		vec2 q = p * .74, c = floor(q), best = vec2(0.0); float d1 = 9.0; vec2 to = vec2(0.0);
		for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 h = c + vec2(float(x), float(y)); vec2 o = h + .5 + (vec2(hash(h), hash(h + 31.0)) - .5) * .72 - q; float d = dot(o, o); if (d < d1) { d1 = d; to = o; best = h; } }
		float e = 9.0; for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { vec2 h = best + vec2(float(x), float(y)); vec2 o = h + .5 + (vec2(hash(h), hash(h + 31.0)) - .5) * .72 - q; if (dot(o - to, o - to) > 1e-5) { vec2 nn = normalize(o - to); float g_ = dot((o + to) * .5, nn); if (g_ < e) { e = g_; away = nn; } } }
		id = best; gap = e / .74; lip = step(0.0, to.y);
	}
	k = hash(id); vec3 st = slab(k); st *= mix(1.0, .86, cut(.56, fbm(p * 2.6 + id * 3.0)) * fine);
	st = mix(st, st * 1.28, step(.03, gap) * (1.0 - step(.075, gap)) * lip * fine);
	st = mix(vec3(.070, .060, .135), st, cut(.034 + .018 * vnoise(p * 6.0), gap));
	st = mix(st, vec3(.105, .200, .170), cut(.66, fbm(p * 1.7 + 20.0)) * .75);
	if (r < 9.0) { // the compass
		float an = abs(fract(atan(p.y, p.x) / 6.28318 * 8.0 + .5) - .5) * 2.0;
		float sig = (1.0 - cut(.07, abs(r - 5.1))) + (1.0 - cut(.028, abs(r - 4.7))) + step(r, 4.5) * (1.0 - cut(.30 * (1.0 - r / 4.5), an));
		st = mix(st, vec3(.62, .47, .30), clamp(sig, 0.0, 1.0) * .72 * step(.3, fbm(p * 3.0 + 2.0)));
	}
	float pave = cut(.50, s.r + (m - .5) * .45 - .22 * step(hash(id + 4.0), .16) * step(6.0, r)); col = mix(col, st, pave);
	// Puddles hold the sky.
	float wt = s.a * 1.1 + (fbm(p * .9 + 60.0) - .5) * .5; float pud = cut(.76, wt) * (1.0 - s.b);
	float gl = fbm(vec2((p.x - p.y) * .32, (p.x + p.y) * 1.5) + vec2(TIME * .10, 0.0)); vec3 wc = mix(vec3(.105, .105, .285), vec3(.200, .165, .400), cut(.50, gl)); wc = mix(wc, vec3(.46, .36, .56), cut(.70, gl));
	col = mix(col, wc, pud); col = mix(col, vec3(.44, .40, .62), pud * (1.0 - cut(.785, wt)) * .8);
	// ---- What it is like to the touch
	ro = 1.0; shine = 0.0; NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	if (surfaces > .5) {
	float shore = cut(.50, s.b + (m - .5) * .5), muddy = cut(.50, s.g * (1.0 - s.r * .5) + (m - .5) * .55);
	vec4 a4 = mix(mix(texture(p_turf, p * .30), texture(p_mud, p * .33), muddy), texture(p_shore, p * .30), shore); vec4 b4 = texture(pack, p * .34 + id * .37);
	vec4 q4 = mix(a4, b4, pave); vec2 nq = (q4.rg * 2.0 - 1.0) * mix(1.5, 1.0, pave);
	nq += pave * (away * (1.0 - smoothstep(.02, .13, gap)) * .75 + (vec2(hash(id + 9.0), hash(id + 17.0)) - .5) * .14) * fine; // each stone is worn round at its edges and sits a little crooked
	float damp = smoothstep(.30, .72, wt) * (1.0 - s.b * .5); ro = mix(clamp(.35 + q4.b * .65, .2, 1.0), mix(.42, .26, pave), damp);
	vec2 rip = vec2(sin(p.x * 5.0 + TIME * 1.7 + p.y * 2.0) + sin(p.y * 8.0 - TIME * 2.3), cos(p.y * 6.0 + TIME * 1.5) + sin(p.x * 7.0 + TIME * 2.6)) * .010;
	nq = mix(nq, rip, pud); ro = mix(ro, .06, pud); col *= mix(mix(.62, 1.12, q4.a * (.5 + .55 * q4.b)), 1.0, pud) * mix(1.0, .80, damp * (1.0 - pud));
	vec3 wn = normalize(vec3(nq.x, 1.0, nq.y)); NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	vec3 ve = (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz; float nv = clamp(dot(wn, ve), .05, 1.0); vec3 rd = reflect(-ve, wn); rd.y = abs(rd.y);
	vec3 up = heaven(rd, ro); shine = mix(mix(.35, 1.0, damp), 1.0, pud);
	vec4 seen = mirrored(SCREEN_UV, wn.xz * mix(.10, .55, pud), mix(.010, .0, pud), up);
	vec3 give = env_f(vec3(.04), ro, nv) * mix(1.0, 2.2, damp) * q4.a; // a wet stone gives back a little
	give = mix(give, vec3(.56 + .30 * seen.a + .35 * pow(1.0 - nv, 3.0)), pud * (cut(.785, wt) * .75 + .25)); // still water most of it
	col *= 1.0 - min(give, vec3(1.0)) * pud * .85; EMISSION = mix(up, seen.rgb, max(damp, pud)) * give;
	}
	ALBEDO = col * .92; ROUGHNESS = ro; SPECULAR = 0.0;
}
void light() {
	float nl = dot(NORMAL, LIGHT);
	if (LIGHT_IS_DIRECTIONAL) {
		float flat_ = dot((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, LIGHT); float rel = clamp(1.0 + (nl - flat_) * 1.1, .45, 1.35); // flat ground keeps its chosen colour; only the relief is shaded
		DIFFUSE_LIGHT += mix(vec3(.42, .38, .62) * mix(1.0, rel, .4), vec3(1.0, .94, .91) * rel, ATTENUATION);
		if (shine > 0.0) SPECULAR_LIGHT += min(vec3(2.5), ggx(NORMAL, VIEW, LIGHT, vec3(.04), max(ro, .12)) * vec3(1.0, .92, .85) * ATTENUATION * shine);
	} else {
		DIFFUSE_LIGHT += LIGHT_COLOR * max(0.0, nl) * ATTENUATION * .135;
		if (shine > 0.0) SPECULAR_LIGHT += min(vec3(3.0), ggx(NORMAL, VIEW, LIGHT, vec3(.04), max(ro, .16)) * LIGHT_COLOR * ATTENUATION * shine * .30);
	}
}
