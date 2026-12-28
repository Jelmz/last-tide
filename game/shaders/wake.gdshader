shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// What a swimmer leaves behind: a rope of turning water from where they dived to where they surfaced.
// The body itself draws in from the tail, so both ends are always points. UV.x runs round, UV.y from tail to head.
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float foe = 0.0;
instance uniform float k = 0.0; // 0 to 1 over its life
instance uniform float len = 8.0;
instance uniform float seed = 0.0;
varying float at;
void vertex() {
	float head = min(1.0, k / .20), tail = head * smoothstep(.10, 1.0, k); float s = mix(tail, head, UV.y), a = UV.x * 6.28318;
	float r = .62 * pow(UV.y, .75) * sqrt(max(0.0, 1.0 - pow(UV.y, 9.0))) * (1.0 - .75 * smoothstep(.35, 1.0, k)) * (1.0 + .10 * sin(a * 3.0 + s * len * 1.1 + seed));
	at = s * len; float w = sin(3.14159 * UV.y) * min(1.0, len * .12);
	VERTEX = vec3(cos(a) * r + .20 * w * cos(at * .8 + seed - TIME * 7.0), sin(a) * r + .26 * w * sin(at * .8 + seed - TIME * 7.0), at);
}
void fragment() {
	float x = UV.x * 4.0 + at * .30 - TIME * 3.0 + seed, f = fract(x), i = mod(floor(x), 2.0), wid = mix(.42, .86, UV.y) * (1.0 - .35 * k);
	if (f > wid) discard;
	float u = f / wid; vec3 body = mix(col, vec3(.30, .78, .95), .24 * (1.0 - foe)), pale = mix(body, vec3(1.0), mix(.62, .42, foe));
	vec3 c = mix(body, body * .55, step(.64, u)); c = mix(c, pale, i * step(u, .64)); c = mix(c, vec3(1.05), step(u, .15)); c = mix(c, vec3(1.0), step(.93, UV.y));
	if (foe > .5 && min(f, wid - f) / max(fwidth(x), 1e-4) < 1.8) c = vec3(1.0, .03, .10);
	ALBEDO = FRONT_FACING ? c : c * vec3(.55, .60, .72);
}
