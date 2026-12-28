shader_type spatial;
#include "res://shaders/common.gdshaderinc"
#include "res://shaders/inst.gdshaderinc"
#include "res://shaders/pbr.gdshaderinc"
#ifdef CUTOUT
render_mode ambient_light_disabled, cull_disabled;
#else
render_mode ambient_light_disabled, cull_back;
#endif
// Everything solid. Two chosen colours, lit and shaded, with real roughness, metal, grain and reflections laid over them.
// Variants: SEE melts in front of you, MAP reads a picture for its tones, PACK has a scanned surface, CREW is worn by a fighter.
uniform vec3 lite : source_color = vec3(.6);
uniform vec3 dark : source_color = vec3(.3);
uniform float hard = 0.0;
uniform float metal = 0.0;
uniform float hair = 0.0;
uniform float rough = .75;
uniform float bump = 1.0;
uniform float grain = 1.0; // how often the scanned surface repeats
uniform float worn = 0.0; // edges rubbed bare
uniform float sheen = 0.0; // cloth catches light at a glance
uniform float sss = 0.0;
uniform vec3 deep : source_color = vec3(.9, .15, .1); // the colour of light that has been inside it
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
varying vec3 wp; varying vec3 op; varying vec3 hi; varying vec3 lo; varying vec3 up_; varying vec3 f0_; varying float ro; varying float ao;
void vertex() {
	#ifdef CREW
	drape(VERTEX, NORMAL, TANGENT, BINORMAL, UV2);
	#endif
	op = VERTEX; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; up_ = normalize(MODELVIEW_NORMAL_MATRIX * vec3(0.0, 1.0, 0.0)); }
void fragment() {
	ao = COLOR.r; ro = rough; float edge_ = COLOR.g;
	#ifndef CREW
	edge_ = 0.0;
	#endif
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
	#ifdef PACK
	vec4 pk = vec4(.5, .5, .75, 1.0); if (surfaces > .5) pk = texture(pack, UV * grain); vec2 b2 = (pk.rg * 2.0 - 1.0) * bump; ao *= mix(1.0, pk.a, .8); ro = clamp(rough * (.45 + pk.b * .75), .08, 1.0);
	n = normalize(n * sqrt(max(.1, 1.0 - dot(b2, b2))) + TANGENT * b2.x + BINORMAL * b2.y);
	#endif
	hi = lite; lo = dark;
	if (crew > .5) { hi = team.rgb; lo = mix(team.rgb * .30, vec3(.030, .010, .085), .28); }
	if (fade > 0.0) { float hk = step(.5, hash(floor(wp.xy * vec2(1.6, 2.6)) + floor(wp.z * 1.6) * 7.0)); hi *= mix(1.0, .84, hk * fade); lo *= mix(1.0, .88, hk * fade); }
	#ifdef PACK
	#ifndef MAP
	{ float w_ = mix(1.0, .55 + pk.b * .62, .8 * (1.0 - metal)); hi *= w_; lo *= w_; } // threads and pores
	#endif
	#endif
	#ifdef MAP
	vec4 px = texture(pic, UV * tile); vec3 av = textureLod(pic, UV * tile, 12.0).rgb; vec3 g = vec3(.3, .59, .11);
	float q = clamp(dot(px.rgb, g) / max(.004, dot(av, g)), .35, 1.9); vec3 tint = clamp(px.rgb / max(av, vec3(.02)), .4, 1.8);
	float tone = mix(.58, 1.30, smoothstep(.45, 1.6, q)); hi *= mix(vec3(tone), tint, .30); lo *= mix(1.0, tone, .75);
	#ifdef CUTOUT
	ALPHA = px.a; ALPHA_SCISSOR_THRESHOLD = .4;
	#endif
	#endif
	if (hair > .5) { float k = smoothstep(.35, 1.0, UV.y) * tips; hi = mix(hi, tip, k); lo = mix(lo, tip * .4, k * .8); }
	{ float e_ = smoothstep(.35, .9, edge_) * worn; hi = mix(hi, hi * 1.5 + .06, e_); ro = mix(ro, ro * .6, e_); }
	if (metal > .5) { float b = n.y * .5 + .5; float s = smoothstep(.50, .53, b) - smoothstep(.62, .65, b) * .6 + smoothstep(.80, .83, b) * .5; hi = mix(hi, mix(hi * .62, hi * 1.25 + .04, clamp(s, 0.0, 1.0)), mix(1.0, .35, surfaces)); }
	if (face > .5) { vec4 t = texture(paint, UV); hi = mix(hi, t.rgb, t.a); lo = mix(lo, t.rgb * vec3(.84, .77, .89), t.a); }
	#ifdef CREW
	if (hurt > .15 && crew < .5) { // blood, in flat patches with a darker heart. Never on your colours: they have to stay readable
		float bl = hurt * .66 - fbm(op.xy * 5.5 + op.z * 7.0 + 3.0) + step(face, .5) * .06;
		if (bl > 0.0) { float heart = smoothstep(.04, .10, bl); hi = mix(vec3(.62, .006, .02), vec3(.30, .0, .012), heart); lo = hi * .45; ro = .16; }
	}
	hi = mix(hi, vec3(1.0), flash * .75); lo = mix(lo, vec3(1.0, .42, .36), flash * .75);
	#endif
	float dull = mix(1.0, ao, .75); hi *= mix(1.0, ao, .45); lo *= dull; f0_ = mix(vec3(.04), hi, metal);
	NORMAL = n; ALBEDO = vec3(1.0); ROUGHNESS = ro; SPECULAR = 0.0;
	vec3 e = vec3(0.0); float f = 1.0 - max(0.0, dot(n, VIEW));
	vec3 lr = normalize((VIEW_MATRIX * vec4(-.75, .35, -.6, 0.0)).xyz);
	e += rimc * rim * smoothstep(.60, .66, f) * smoothstep(.10, .30, dot(n, lr)) * (face > .5 ? .35 : 1.0) * mix(vec3(1.0), hi, .55);
	if (hair > .5) { vec3 h2 = normalize(up_ * .75 + VIEW * .62); float h = dot(n, h2); float w = .012 + .010 * sin(UV.x * 25.0); e += mix(hi, vec3(1.0), .45) * .55 * smoothstep(.955 - w, .965 - w, h) * (1.0 - smoothstep(.985, .990, h)); }
	float nv = max(0.0, dot(n, VIEW)); vec3 rd = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, n), 0.0)).xyz;
	if (surfaces > .5) e += heaven(rd, ro) * env_f(f0_, ro, nv) * dull * (1.0 + metal * 1.1) * (1.0 - .92 * step(.5, face));
	e += mix(hi, vec3(.75, .62, .95), .4) * sheen * pow(1.0 - nv, 3.0) * .55 * dull;
	#ifdef CREW
	e += team.rgb * (smoothstep(.66, .72, f) * .55 * step(face, .5) + smoothstep(.45, .5, f) * charge * .9); // your side's colour round the edge
	e += mix(team.rgb, vec3(1.0), .45) * hem * 2.2;
	#endif
	EMISSION = e + hi * glow;
}
void light() {
	float nl = dot(NORMAL, LIGHT), d = nl * .5 + .5; float body = 1.0 - metal * .62 * surfaces; // metal shows mostly what it reflects
	if (LIGHT_IS_DIRECTIONAL) {
		float a = smoothstep(.12, .88, ATTENUATION); if (face > .5) a = mix(1.0, a, .35); float w = mix(.055, .11, ro) + sss * .05;
		float s = smoothstep(.53 - w, .53 + w, d) * a; vec3 lit = hi * vec3(1.0, .94, .91) * mix(.90, 1.08, clamp(nl, 0.0, 1.0));
		vec3 c = mix(lo * vec3(.80, .77, 1.0) * mix(.82, 1.12, d), lit, s);
		float edge = exp(-pow((d - .50) / (.05 + sss * .07), 2.0)) * a; // where day turns to shade the light has travelled through the skin
		c = mix(c, hi * mix(vec3(1.0, .62, .55), mix(vec3(1.0), deep, .75), sss) * .85, edge * mix(.30, .62, sss) * (1.0 - metal));
		c += hi * deep * sss * pow(clamp(dot(VIEW, -normalize(LIGHT + NORMAL * .45)) * .5 + .5, 0.0, 1.0), 2.5) * (1.0 - s) * .55; // and glows through from behind
		DIFFUSE_LIGHT += c * body * (1.0 - min(1.0, glow) * .5);
		if (surfaces > .5) SPECULAR_LIGHT += min(vec3(4.0), ggx(NORMAL, VIEW, LIGHT, f0_, ro) * vec3(1.0, .93, .86) * a * ao * 1.5) * (1.0 - .8 * step(.5, face));
	} else {
		float wrap = max(0.0, (nl + sss * .4) / (1.0 + sss * .4));
		DIFFUSE_LIGHT += hi * LIGHT_COLOR * mix(vec3(1.0), deep * 1.4, sss * .4 * (1.0 - wrap)) * .17 * wrap * ATTENUATION * body;
		if (surfaces > .5) SPECULAR_LIGHT += min(vec3(4.0), ggx(NORMAL, VIEW, LIGHT, f0_, ro) * LIGHT_COLOR * ATTENUATION * ao * .16);
	}
}
