shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, shadows_disabled;
uniform vec3 col : source_color = vec3(1.0);
instance uniform float k = 0.0; // 0 to 1 over its life
instance uniform float kind = 0.0; // 0 ring on the ground, 1 streak
instance uniform vec4 tone : source_color = vec4(1.0);
#include "res://shaders/noise.gdshaderinc"
void fragment() {
	float a = clamp(1.0 - k, 0.0, 1.0); vec3 c = tone.rgb;
	if (kind < .5) { vec2 p = UV * 2.0 - 1.0; float r = length(p); float w = .22 * a + .02; float f = smoothstep(w, 0.0, abs(r - mix(.15, .92, 1.0 - pow(1.0 - k, 3.0)))) * (.5 + .8 * fbm(p * 6.0)); ALBEDO = c * f * a * a * 3.0 + vec3(1.0) * smoothstep(.35, .0, r) * pow(a, 6.0) * .3; }
	else { float y = abs(UV.y - .5) * 2.0; float n = fbm(vec2(UV.x * 9.0 - TIME * 6.0, UV.y * 5.0)); float f = pow(max(0.0, 1.0 - y / max(.03, a)), 2.0) * (.4 + n) * smoothstep(k * 1.1 - .1, k * 1.1 + .3, UV.x); ALBEDO = (c * 2.2 + vec3(.6) * pow(max(0.0, 1.0 - y), 8.0)) * f * a; }
	ALPHA = 1.0;
}
