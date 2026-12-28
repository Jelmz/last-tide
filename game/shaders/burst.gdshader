shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;
instance uniform float k = 0.0; // 0 to 1 over its life
instance uniform float kind = 0.0; // 0 ring on the ground, 1 streak, 2 streak with pointed ends, 3 wide shock
instance uniform vec4 tone : source_color = vec4(1.0);
// Drawn impacts: a hard ring that thins as it opens, with spokes flying off it, or a slash that eats itself from one end.
void fragment() {
	vec3 c = tone.rgb, pale = mix(c, vec3(1.0), .72); float a = 0.0; vec3 o = c;
	if (kind > 2.5) { // the shock that runs out from a landing: two thin lines, so it never hides the fight
		float r = length(UV * 2.0 - 1.0), R = mix(.10, .97, 1.0 - pow(1.0 - k, 2.5)), w = .020 * (1.0 - k) + .002; a = max(step(abs(r - R), w), step(abs(r - R * .88), w * .45)); o = pale;
	} else if (kind < .5) {
		vec2 p = UV * 2.0 - 1.0; float r = length(p), an = atan(p.y, p.x), e = 1.0 - pow(1.0 - k, 3.0); float R = mix(.12, .86, e), w = .17 * (1.0 - k) * (1.0 - k) + .004;
		float ring = step(abs(r - R), w); float i = floor(an / 6.28318 * 14.0); float s = fract(an / 6.28318 * 14.0) - .5; float len = .10 + .12 * fract(sin(i * 12.9) * 437.5);
		float spoke = step(abs(s), .16 * (1.0 - smoothstep(R, R + len, r))) * step(R, r) * step(r, R + len) * step(k, .8);
		a = max(ring, spoke); o = mix(c, pale * 1.2, max(step(abs(r - R), w * .45), spoke)); if (k < .16) { float fl = step(r, .5 * (1.0 - k * 5.0)); a = max(a, fl); o = mix(o, pale * 1.25, fl); }
	} else {
		float y = abs(UV.y - .5) * 2.0, x = UV.x; float w = (1.0 - k) * (kind > 1.5 ? pow(sin(x * 3.14159), .8) : .55 + .45 * sin(x * 3.14159)); w *= clamp((x - k * 1.15 + .15) * (kind > 1.5 ? 2.0 : 7.0), 0.0, 1.0); a = step(y, w) * step(.0001, w); // it draws in to a point, never to a flat end o = mix(c * 1.15, pale * 1.35, step(y, w * .52));
	}
	if (a < .5) discard; ALBEDO = o; ALPHA = 1.0;
}
