shader_type sky;
uniform float flash = 0.0;
uniform sampler2D dusk : source_color, filter_linear, repeat_enable;
// The painted dusk, wrapped round and mirrored so that it has no seam.
void sky() {
	float a = abs(fract(atan(EYEDIR.x, -EYEDIR.z) / 6.28318 * 1.6 + .665 / 2.0) * 2.0 - 1.0); float y = clamp(.84 - EYEDIR.y * 1.75, 0.0, 1.0);
	COLOR = texture(dusk, vec2(a, y)).rgb * (1.0 + flash * .5);
}
