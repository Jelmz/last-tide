shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// A solid body of rushing water: the Tide lance and the heart of an Undertow. UV.x runs round, UV.y from the tail to the nose.
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float speed = 3.0;
uniform float wind = 2.0;
uniform float foe = 0.0;
uniform float torn = 0.0; // how much of the tail is ripped to shreds
instance uniform float seed = 0.0;
void vertex() { VERTEX += NORMAL * .035 * sin(UV.y * 17.0 - TIME * 22.0 + UV.x * 12.566 + seed); }
void fragment() {
	float a = UV.x * 6.28318, v = UV.y;
	if (v + .16 * sin(a * 3.0 + TIME * 17.0 + seed) + .07 * sin(a * 7.0 - TIME * 29.0) < torn) discard;
	float x = UV.x * 4.0 + v * wind + TIME * speed + .12 * sin(a * 2.0 + v * 9.0 + TIME * 4.0), f = fract(x), i = mod(floor(x), 2.0);
	float cool = step(col.r, col.b); vec3 body = mix(col * mix(vec3(.86, .55, .62), vec3(1.0), cool), vec3(.30, .78, .95), .28 * cool), pale = mix(body, vec3(1.0), mix(.34, .60, cool)); // red stays deep, or it turns to pink
	vec3 c = mix(body, body * .55, step(.60, f)); c = mix(c, pale, step(f, .34) * i); c = mix(c, vec3(1.0), step(f, .10));
	float edge = 1.0 - abs(dot(normalize(NORMAL), normalize(VIEW)));
	c = mix(c, vec3(1.0), max(step(.80, edge), step(.90, v + .05 * sin(a * 4.0 + TIME * 14.0)) * step(.01, torn)));
	if (foe > .5 && edge > .72) c = vec3(1.0, .03, .10);
	ALBEDO = c;
}
