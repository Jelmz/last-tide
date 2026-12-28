shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
render_mode unshaded, cull_disabled, shadows_disabled;
// A teleport: the shape of a fighter in water. Leaving, it climbs, thins and tears away; arriving, it is drawn together out of the ground.
// UV.x runs round, UV.y from the feet to the crown. Nothing here travels between the two places.
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float foe = 0.0;
instance uniform float k = 0.0; // 0 to 1 over its life
instance uniform float come = 0.0; // 1 when somebody is arriving
instance uniform float seed = 0.0;
void vertex() {
	float o = mix(k, 1.0 - k, come), y = UV.y, wide = mix(1.0 + o * (.15 + 1.3 * y), 1.0 + o * 1.1 * (1.0 - y), come), a = o * (1.6 + 1.4 * y) + seed;
	vec2 p = VERTEX.xz * wide * (1.0 + .10 * sin(y * 11.0 - TIME * 16.0 + UV.x * 12.566)); float c = cos(a), s = sin(a);
	VERTEX = vec3(p.x * c - p.y * s, VERTEX.y * mix(1.0 + .35 * o, 1.0 - .75 * o * o, come) + (1.0 - come) * o * 1.3, p.x * s + p.y * c);
}
void fragment() {
	float o = mix(k, 1.0 - k, come), y = UV.y, a = UV.x * 6.28318;
	float n = vnoise(vec2(sin(a) * 3.4 + seed * 3.0, y * 9.0 - o * 3.5) + cos(a) * 3.0) * .72 + mix(y, 1.0 - y, come) * .28;
	float left = n - mix(sqrt(o), o, come) * 1.1 + .02; if (left < 0.0) discard;
	float x = UV.x * 6.0 + y * 2.2 + o * 2.5 + .14 * sin(a * 2.0 + y * 9.0), f = fract(x), i = mod(floor(x), 2.0);
	vec3 body = mix(col, vec3(.30, .78, .95), .30 * (1.0 - foe)), pale = mix(body, vec3(1.0), mix(.66, .40, foe));
	vec3 c = mix(body, body * .58, step(.62, f)); c = mix(c, pale, i * step(f, .50)); c = mix(c, vec3(1.0), step(f, .10));
	c = mix(c, foe > .5 ? vec3(1.0, .10, .16) : vec3(1.0), step(left, .055));
	ALBEDO = FRONT_FACING ? c : c * vec3(.62, .68, .80);
}
