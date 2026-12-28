shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// One long breaking wave. The mesh is a flat grid: UV.x runs along the crest, UV.y from its back foot over the top to the falling lip.
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float foe = 0.0;
uniform float spread = .55; // half its angle, as in the rules
instance uniform float rr = 1.0; // how far it has rolled
instance uniform float seed = 0.0;
varying float along; varying float tall;
void vertex() {
	float u = UV.x * 2.0 - 1.0, a = u * spread, v = UV.y, up = smoothstep(0.0, .62, v), lip = max(0.0, (v - .62) / .38);
	along = a * rr; tall = (1.0 - pow(abs(u), 8.0)) * (.98 + .16 * sin(along * 1.5 + TIME * 5.0 + seed) + .08 * sin(along * 3.7 - TIME * 8.0));
	float r = max(0.0, rr - 1.15 * (1.0 - min(1.0, v / .62)) + .62 * sin(lip * 1.9)), h = tall * (up * 1.15 - .72 * lip * lip);
	VERTEX = vec3(sin(a) * r, h + .04, cos(a) * r);
}
void fragment() {
	float v = UV.y; if (tall < .12) discard;
	float rag = .06 * sin(along * 4.0 + TIME * 7.0 + seed) + .05 * sin(along * 9.0 - TIME * 11.0);
	if (v > .95 + rag || v < .08 + rag) discard; // spray at the lip, foam at the foot
	float cool = step(col.r, col.b); vec3 body = mix(col * mix(vec3(.86, .55, .62), vec3(1.0), cool), vec3(.30, .78, .95), .28 * cool), pale = mix(body, vec3(1.0), mix(.34, .60, cool)); // red stays deep, or it turns to pink
	float s = fract(along * .9 + .35 * sin(v * 7.0 + along) + seed), t = fract(v * 3.2 - TIME * 1.3 + .12 * sin(along * 2.6));
	vec3 c = mix(body * .58, body, step(.30, v + rag)); c = mix(c, pale, step(s, .16) * step(.25, v)); c = mix(c, vec3(1.0), step(t, .07) * step(v, .55));
	c = mix(c, vec3(1.0), max(step(.70 + rag, v), step(v, .15 + rag)));
	if (foe > .5 && min(.95 + rag - v, v - .08 - rag) / max(fwidth(v), 1e-4) < 2.4) c = vec3(1.0, .03, .10);
	ALBEDO = FRONT_FACING ? c : mix(c, body * .5, .45);
}
