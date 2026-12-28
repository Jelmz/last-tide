// The island seen upside down in flat water. The picture comes from core/mirror.gd, back to front.
uniform sampler2D mirror : source_color, filter_linear, repeat_disable;
uniform float mirror_on = 0.0;
// push: how far the ripples bend it. blur: spread of the taps, for what is wet but not water. else_: what to show without it. The fourth number says how much of it is a thing rather than sky.
vec4 mirrored(vec2 suv, vec2 push, float blur, vec3 else_) {
	if (mirror_on < .5) return vec4(else_, 0.0);
	vec2 u = vec2(1.0 - suv.x, suv.y) + push * vec2(.10, .16);
	if (blur < .0005) { vec4 t = texture(mirror, u); return vec4(mix(else_, t.rgb, t.a), t.a); }
	vec4 c = vec4(0.0); for (int i = 0; i < 5; i++) { float a = float(i) * 2.4 + 1.0; vec4 t = texture(mirror, u + vec2(cos(a), sin(a) * 1.7) * blur * (.4 + .3 * float(i))); c += vec4(mix(else_, t.rgb, t.a), t.a); }
	return c * .2;
}
