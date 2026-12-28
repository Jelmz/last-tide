shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;
uniform vec3 col : source_color = vec3(1.0);
// The wake of the mill blade: a hard crescent, white at the tip, with speed lines cut out of it.
void fragment() {
	float t = COLOR.a, y = UV.y; if (y > .04 + t * .96) discard; // UV.y: 0 at the tip of the blade
	float line = step(.5, fract(y * 5.5 + .1)) * step(.30, y); if (line > .5 && t < .72) discard;
	vec3 pale = mix(col, vec3(1.0), .60); vec3 c = mix(col, pale, step(y, .52)); c = mix(c, vec3(1.0), step(y, .17)); ALBEDO = c * 1.22; ALPHA = mix(.72, .97, step(y, .52));
}
