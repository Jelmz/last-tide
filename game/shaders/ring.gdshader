shader_type spatial;
render_mode unshaded, depth_draw_never, blend_mix, shadows_disabled;
uniform vec3 col : source_color = vec3(1.0);
uniform float me = 0.0;
// Whose side you are on, drawn on the ground.
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p), a = atan(p.y, p.x), f = fwidth(r);
	float ring = 1.0 - smoothstep(.040, .040 + f, abs(r - .82)); float tick = me * (1.0 - smoothstep(.030, .030 + f, abs(r - .94))) * step(.5, fract(a * 6.0 / 6.2832 + TIME * .05));
	ALBEDO = mix(mix(col, vec3(1.0), .12) * 1.25, vec3(1.0, .95, .82) * 1.2, tick); ALPHA = max(max(ring, tick), .22 * step(r, .80));
}
