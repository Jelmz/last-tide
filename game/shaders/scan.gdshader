shader_type spatial;
// Every static surface: scanned colour, normal, and packed occlusion/roughness/metal, graded cold and dark, then rained on.
#include "res://shaders/common.gdshaderinc"
#ifdef CUTOUT
render_mode cull_disabled, depth_prepass_alpha, diffuse_burley, specular_schlick_ggx;
#else
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#endif
uniform sampler2D tex_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_a : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float sat = 0.6;
uniform float bright = 0.75;
uniform float rough = 1.0;
uniform float metal = 1.0;
uniform float bump = 1.0;
uniform float wet = 0.45;
uniform float moss = 0.0;
uniform vec2 uv_scale = vec2(1.0);
uniform float glow = 0.0;
uniform bool see_through = false;
uniform float sway = 0.0;
varying vec3 wp;
varying vec3 wn;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (sway > 0.0) {
		vec3 o = MODEL_MATRIX[3].xyz;
		float k = max(0.0, wp.y) * sway;
		vec2 w = vec2(sin(TIME * 1.7 + o.x * .35 + o.z * .2), cos(TIME * 1.3 + o.z * .4)) * .09 + .05 * sin(TIME * 5.0 + o.x * 3.0 + VERTEX.x * 4.0);
		vec2 d = wp.xz - hero_pos.xz; // grass bends away from whoever walks through it
		w += normalize(d + 1e-4) * smoothstep(1.3, 0.2, length(d)) * .7;
		VERTEX += (inverse(MODEL_MATRIX) * vec4(w.x * k, -abs(w.x + w.y) * k * .3, w.y * k, 0.0)).xyz;
	}
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
void fragment() {
	if (see_through) hide(FRAGCOORD.xy, wp, VIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	vec2 uv = UV * uv_scale;
	vec4 d = texture(tex_d, uv);
	#ifdef CUTOUT
	ALPHA = d.a * (1.0 + max(0.0, textureQueryLod(tex_d, uv).x) * .45); ALPHA_SCISSOR_THRESHOLD = 0.4; // thin leaves would fade out with distance
	BACKLIGHT = vec3(.08, .09, .05);
	#endif
	vec3 a = texture(tex_a, uv).rgb;
	vec3 c = grade(d.rgb * COLOR.rgb, sat) * bright * tint;
	float n = fbm(wp.xz * .9 + wp.y * .7);
	float up = smoothstep(.25, .85, wn.y + (n - .5) * .9);
	c = mix(c, c * vec3(.42, .5, .3) * 1.1, moss * up * smoothstep(.35, .65, n));
	float drip = smoothstep(.45, .75, vnoise(vec2(wp.x + wp.z, wp.y * .18) * 2.2)) * (1.0 - wn.y);
	float w = wet * clamp(.55 + up * .6 + drip * .7, 0.0, 1.0);
	c *= mix(1.0, .62, w * (1.0 - a.b * metal));
	c *= mix(.55, 1.0, smoothstep(-.1, 1.1, wp.y + n * .7)); // grime where walls meet the ground
	ALBEDO = c;
	NORMAL_MAP = texture(tex_n, uv).xyz; NORMAL_MAP_DEPTH = bump;
	AO = a.r; AO_LIGHT_AFFECT = .35;
	ROUGHNESS = clamp(mix(a.g * rough, .22, w * .75), .08, 1.0);
	METALLIC = a.b * metal;
	SPECULAR = .5;
	EMISSION = d.rgb * glow;
	#ifdef CUTOUT // leaves: matte, dark at the root, lit like the ground they stand on
	float tall = smoothstep(.0, .55, wp.y);
	ALBEDO = mix(vec3(dot(c, vec3(.33))), c, 1.3) * vec3(.62, .72, .5) * mix(.35, 1.15, tall); ROUGHNESS = .85; SPECULAR = .12; METALLIC = 0.0; BACKLIGHT = vec3(.02, .025, .012);
	NORMAL_MAP_DEPTH = 0.0; NORMAL = normalize(mix((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz, NORMAL, .35));
	#endif
}
