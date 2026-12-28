shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// The low sun behind whoever stands in the menu, with rays in their colour.
uniform vec3 tint : source_color = vec3(.8, .2, .35);
uniform float rise = 1.0;
void fragment() {
	vec2 p = (UV - .5) * 2.0; float r = length(p), a = atan(p.y, p.x) + TIME * .025 + .09, R = .21 * (.82 + .18 * rise), w = fwidth(r) + .0005;
	float s = sin(a * 14.0), e = fwidth(a * 14.0); e = min(e, .2);
	float ray = smoothstep(-e, e, s) * smoothstep(R, R + .03, r) * (1.0 - smoothstep(.30, .30 + .68 * rise, r)) * .62;
	float ring = smoothstep(R + .022 - w, R + .022 + w, r) * (1.0 - smoothstep(R + .032 - w, R + .032 + w, r));
	float disc = 1.0 - smoothstep(R - w, R + w, r), rim = smoothstep(R - .018 - w, R - .018 + w, r);
	float cut = 0.0; for (int i = 0; i < 4; i++) { float y = .02 + float(i) * .045, h = .004 + float(i) * .0035; cut = max(cut, 1.0 - smoothstep(h - w, h + w, abs(p.y - y - .004 * sin(p.x * 30.0 + float(i) * 2.0)))); }
	vec3 sun = mix(vec3(1.0, .86, .55), vec3(1.0, .52, .38), smoothstep(-.12, .16, p.y)); sun = mix(sun, vec3(1.0, .95, .84), rim);
	ALBEDO = mix(tint, sun, max(disc, 0.0)); ALBEDO = mix(ALBEDO, vec3(1.0, .80, .46), ring);
	ALPHA = max(max(ray, ring * .9), disc * (1.0 - cut * (1.0 - rim))) * rise;
}
