shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
#ifdef SHEER
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#else
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#endif
// One shader for everything a fighter is made of. Vertex colour: r = baked shadow in creases, g = worn edges, b = dyed in crew colours.
uniform sampler2D tex_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D tex_a : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile = 1.0;
uniform vec3 tint : source_color = vec3(1.0);
uniform float sat = 1.0;
uniform float bright = 1.0;
uniform float rough = 1.0;
uniform float rough_add = 0.0;
uniform float metal = 1.0;
uniform float metal_add = 0.0;
uniform float bump = 1.0;
uniform vec3 wear_col : source_color = vec3(0.7);
uniform float wear = 0.5;
uniform float skin = 0.0;
uniform float wet = 0.25;
uniform float sheen = 0.0;
uniform vec3 glow : source_color = vec3(0.0);
uniform float glow_e = 0.0;
uniform float glow_team = 0.0;
uniform float rimlit = 1.0;
instance uniform vec4 team : source_color = vec4(0.1, 0.3, 0.9, 1.0);
instance uniform float hurt = 0.0;
instance uniform float flash = 0.0;
instance uniform float gone = 0.0; // 0 whole, 1 burnt away
instance uniform float charge = 0.0;
varying vec3 op;
void vertex() { op = VERTEX; }
void fragment() {
	float dn = fbm(op.xy * 9.0 + op.z * 7.0) * .7 + .3 * vnoise(op.yz * 40.0);
	float hem = 0.0;
	if (gone > 0.0) { float k = dn - gone * 1.25 + .12 + (op.y * .12 - .1) * 0.0; if (k < 0.0) discard; hem = smoothstep(.12, .0, k); }
	vec2 uv = UV * tile;
	vec3 d = grade(texture(tex_d, uv).rgb, sat) * bright * tint;
	vec3 a = texture(tex_a, uv).rgb;
	float r = clamp(a.g * rough + rough_add, .06, 1.0), m = clamp(a.b * metal + metal_add, 0.0, 1.0);
	float g1 = fbm(op.xy * 6.0 + op.z * 4.0), g2 = fbm(op.zy * 17.0 + op.x * 13.0);
	d *= mix(.62, 1.12, g1); // stained unevenly, darker towards the ground
	d = mix(d, d * vec3(team.rgb * 2.2 + .12), COLOR.b);
	d *= mix(.45, 1.0, smoothstep(-.05, .55, op.y + g2 * .2));
	float e = smoothstep(.5, 1.0, COLOR.g + (g2 - .5) * .8) * wear; // bare metal, or scuffed leather, on edges
	d = mix(d, wear_col, e); r = mix(r, r * .55, e);
	// blood gathers as they are hurt
	float bl = smoothstep(.0, .13, hurt * .95 - (fbm(op.xy * 5.0 + op.z * 9.0 + 3.0) * .75 + .25 * vnoise(vec2(op.x * 30.0 + op.z * 20.0, op.y * 6.0))) + .12) * step(.02, hurt);
	d = mix(d, vec3(.13, .004, .003), bl * .92); r = mix(r, .16, bl); m *= 1.0 - bl;
	float ao = COLOR.r * mix(1.0, a.r, .8);
	float w = wet * (.4 + .6 * g1); d *= 1.0 - w * .25; r = mix(r, .2, w * .55);
	d *= 1.45;
	ALBEDO = d * mix(.35, 1.0, ao);
	EMISSION = d * ao * .09;
	ROUGHNESS = r; METALLIC = m; SPECULAR = mix(.5, .35, skin);
	NORMAL_MAP = texture(tex_n, uv).xyz; NORMAL_MAP_DEPTH = bump;
	AO = ao; AO_LIGHT_AFFECT = .55;
	SSS_STRENGTH = skin * .35;
	if (any(isnan(NORMAL))) NORMAL = vec3(0.0, 0.0, 1.0); // folded cloth can lose its normal, and one bad pixel becomes a black square in the bloom
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.5);
	EMISSION += glow * glow_e * (1.0 - glow_team) + team.rgb * glow_e * glow_team;
	EMISSION += team.rgb * f * .28 * rimlit * ao * smoothstep(0.0, .5, op.y); // a hint of your side's colour round the outline
	EMISSION += sheen * f * d * .6;
	EMISSION += (vec3(1.0, .25, .12) * .35 + d * .8) * flash * (.4 + f);
	EMISSION += mix(team.rgb, vec3(1.0), .35) * (hem * 4.0 + charge * f * .9);
	RIM = .0;
}
