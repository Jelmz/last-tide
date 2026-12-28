shader_type spatial;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/inst.gdshaderinc"
#ifdef CUTOUT
render_mode ambient_light_disabled, cull_disabled;
#else
render_mode ambient_light_disabled, cull_back;
#endif
// Everything solid. Two clean tones with a thin warm line between them, a hard highlight and a lit rim.
// Variants: SEE melts in front of you, MAP reads a picture as three flat tones, CREW is worn by a fighter.
uniform vec3 lite : source_color = vec3(.6);
uniform vec3 dark : source_color = vec3(.3);
uniform float hard = 0.0;
uniform float metal = 0.0;
uniform float hair = 0.0;
uniform float glow = 0.0;
uniform float face = 0.0;
uniform float crew = 0.0; // dyed, or lit, in your side's colour
uniform vec3 tip : source_color = vec3(1.0);
uniform float tips = 0.0;
uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D pic : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile = 1.0;
uniform vec3 rimc : source_color = vec3(1.0, .86, .72);
uniform float rim = .5;
uniform float fade = 0.0; // stones of slightly different colours
varying vec3 wp; varying vec3 op; varying vec3 hi; varying vec3 lo; varying vec3 n0; varying vec3 up_;
void vertex() { op = VERTEX; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; up_ = normalize(MODELVIEW_NORMAL_MATRIX * vec3(0.0, 1.0, 0.0)); }
void fragment() {
	#ifdef SEE
	hide(FRAGCOORD.xy, wp, VIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	#endif
	float hem = 0.0;
	#ifdef CREW
	if (gone > 0.0) { float k = vnoise(op.xy * vec2(5.0, 2.2) + op.z * 4.0) * .55 + op.y * .24 - gone * 1.25 + .06; if (k < 0.0) discard; hem = step(k, .05); }
	#endif
	vec3 n = normalize(NORMAL);
	if (any(isnan(n))) n = vec3(0.0, 0.0, 1.0);
	if (hard > .5) { n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX))); if (dot(n, VIEW) < 0.0) n = -n; }
	hi = lite; lo = dark;
	if (crew > .5) { hi = team.rgb; lo = mix(team.rgb * .30, vec3(.030, .010, .085), .28); }
	if (fade > 0.0) { float hk = step(.5, hash(floor(wp.xy * vec2(1.6, 2.6)) + floor(wp.z * 1.6) * 7.0)); hi *= mix(1.0, .84, hk * fade); lo *= mix(1.0, .88, hk * fade); }
	#ifdef MAP
	vec4 px = texture(pic, UV * tile); vec3 av = textureLod(pic, UV * tile, 12.0).rgb; vec3 g = vec3(.3, .59, .11);
	float q = dot(px.rgb, g) / max(.004, dot(av, g)); float w_ = clamp(fwidth(q), .02, .5);
	float d0 = 1.0 - smoothstep(.62 - w_, .62 + w_, q), d1 = smoothstep(1.38 - w_, 1.38 + w_, q);
	hi = hi * mix(1.0, .66, d0) * mix(1.0, 1.24, d1); lo = lo * mix(1.0, .68, d0) * mix(1.0, 1.18, d1);
	#ifdef CUTOUT
	ALPHA = px.a; ALPHA_SCISSOR_THRESHOLD = .4;
	#endif
	#endif
	if (hair > .5) { float k = smoothstep(.35, 1.0, UV.y) * tips; hi = mix(hi, tip, k); lo = mix(lo, tip * .4, k * .8); }
	if (metal > .5) { float b = n.y * .5 + .5; float s = smoothstep(.50, .53, b) - smoothstep(.62, .65, b) * .6 + smoothstep(.80, .83, b) * .5; hi = mix(hi * .62, hi * 1.25 + .04, clamp(s, 0.0, 1.0)); lo = mix(lo, lo * 1.7, step(.8, 1.0 - b) * .6); }
	if (face > .5) { vec4 t = texture(paint, UV); hi = mix(hi, t.rgb, t.a); lo = mix(lo, t.rgb * vec3(.84, .77, .89), t.a); }
	#ifdef CREW
	if (hurt > .15 && crew < .5) { // blood, in flat patches with a darker heart. Never on your colours: they have to stay readable
		float bl = hurt * .66 - fbm(op.xy * 5.5 + op.z * 7.0 + 3.0) + step(face, .5) * .06;
		if (bl > 0.0) { float deep = step(.07, bl); hi = mix(vec3(.62, .006, .02), vec3(.30, .0, .012), deep); lo = hi * .45; }
	}
	hi = mix(hi, vec3(1.0), flash * .75); lo = mix(lo, vec3(1.0, .42, .36), flash * .75);
	#endif
	n0 = n; NORMAL = n; ALBEDO = vec3(1.0); ROUGHNESS = 1.0; SPECULAR = 0.0;
	vec3 e = vec3(0.0); float f = 1.0 - max(0.0, dot(n, VIEW));
	vec3 lr = normalize((VIEW_MATRIX * vec4(-.75, .35, -.6, 0.0)).xyz);
	e += rimc * rim * smoothstep(.60, .66, f) * smoothstep(.10, .30, dot(n, lr)) * (face > .5 ? .35 : 1.0) * mix(vec3(1.0), hi, .55);
	if (hair > .5) { vec3 h2 = normalize(up_ * .75 + VIEW * .62); float h = dot(n, h2); float w = .012 + .010 * sin(UV.x * 25.0); e += mix(hi, vec3(1.0), .45) * .55 * smoothstep(.955 - w, .965 - w, h) * (1.0 - smoothstep(.985, .990, h)); }
	#ifdef CREW
	e += team.rgb * (smoothstep(.66, .72, f) * .55 * step(face, .5) + smoothstep(.45, .5, f) * charge * .9); // your side's colour round the edge
	e += mix(team.rgb, vec3(1.0), .45) * hem * 2.2;
	#endif
	EMISSION = e + hi * glow;
}
void light() {
	if (LIGHT_IS_DIRECTIONAL) {
		float d = dot(n0, LIGHT) * .5 + .5; float a = face > .5 ? 1.0 : smoothstep(.35, .6, ATTENUATION);
		float s = smoothstep(.515, .535, d) * a; vec3 c = mix(lo * vec3(.80, .77, 1.0), hi * vec3(1.0, .94, .91), s);
		float edge = smoothstep(.49, .52, d) * (1.0 - smoothstep(.535, .57, d)) * a;
		DIFFUSE_LIGHT += mix(c, hi * vec3(1.0, .62, .55) * .85, edge * .45 * (1.0 - metal)) * (1.0 - min(1.0, glow) * .5);
	} else DIFFUSE_LIGHT += hi * LIGHT_COLOR * .15 * smoothstep(.10, .16, dot(n0, LIGHT) * ATTENUATION * 1.6);
}
