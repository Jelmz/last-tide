// The physical half of the look. The palette stays painted; how light sits on a surface comes from its roughness, its metal and its grain.
uniform float surfaces = 1.0; // 0 leaves all of this out, for slow computers
uniform sampler2D pack : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white; // normal, roughness, creases
uniform sampler2D dusk : source_color, filter_linear_mipmap, repeat_enable; // the painted sky, blurred by how rough a thing is
vec3 heaven(vec3 d, float rough) { // what a surface sees looking that way
	float a = abs(fract(atan(d.x, -d.z) / 6.28318 * 1.6 + .665 / 2.0) * 2.0 - 1.0);
	vec3 s = textureLod(dusk, vec2(a, clamp(.84 - abs(d.y) * 1.1, .02, .98)), 2.0 + rough * 6.0).rgb;
	return mix(vec3(.085, .070, .150), s, smoothstep(-.35 - rough * .4, .15 + rough * .3, d.y));
}
// How much of its surroundings a surface gives back (Karis' fit).
vec3 env_f(vec3 f0, float rough, float nv) {
	vec4 r = rough * vec4(-1.0, -.0275, -.572, .022) + vec4(1.0, .0425, 1.04, -.04); float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
	vec2 ab = vec2(-1.04, 1.04) * a + r.zw; return f0 * ab.x + ab.y;
}
// The highlight of one light: GGX.
vec3 ggx(vec3 n, vec3 v, vec3 l, vec3 f0, float rough) {
	vec3 h = normalize(l + v); float nl = max(0.0, dot(n, l)), nh = max(0.0, dot(n, h)), nv = max(.05, dot(n, v)), lh = max(0.0, dot(l, h)); float a = max(.0036, rough * rough), a2 = a * a;
	float d = nh * nh * (a2 - 1.0) + 1.0; float k = a * .5;
	return (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * (a2 / (d * d) * .25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k))) * nl;
}
