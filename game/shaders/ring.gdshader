shader_type spatial;
render_mode unshaded, depth_draw_never, blend_mix, shadows_disabled;
uniform vec3 col : source_color = vec3(1.0);
// The edge of a skill about to land, drawn on the ground.
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p), f = fwidth(r);
	float ring = 1.0 - smoothstep(.040, .040 + f, abs(r - .82));
	ALBEDO = mix(col, vec3(1.0), .12) * 1.25; ALPHA = max(ring, .22 * step(r, .80));
}
