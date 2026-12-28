shader_type spatial;
#include "res://shaders/noise.gdshaderinc"
render_mode unshaded, cull_disabled, shadows_disabled;
// Water drawn as ribbons winding up a funnel. UV.x runs round, UV.y runs up. The gaps between them are real, so you can see who is inside.
uniform vec3 col : source_color = vec3(.2, .5, 1.0);
uniform float swirl = 3.0;
uniform float twist = 5.0;
uniform float density = 1.0;
uniform float foe = 0.0; // an enemy's: every ribbon is edged in red
instance uniform float seed = 0.0;
void vertex() { VERTEX.x += sin(UV.y * 4.0 + TIME * 5.0 + seed) * .16 * UV.y * UV.y; VERTEX.z += cos(UV.y * 3.3 + TIME * 4.3 + seed) * .16 * UV.y * UV.y; }
void fragment() {
	float a = UV.x * 6.28318; float x = UV.x * 5.0 + UV.y * twist - TIME * swirl * .8 + seed + .10 * sin(a * 3.0 + UV.y * 8.0 + TIME * 3.0);
	float f = fract(x), i = mod(floor(x), 5.0); float wid = mix(.40, .66, min(1.0, density)) * smoothstep(1.0, .72, UV.y + .10 * sin(a * 2.0 + i)) * smoothstep(-.02, .10, UV.y);
	if (f > wid) discard;
	float u = f / max(.01, wid); vec3 body = mix(col, vec3(.30, .78, .95), .22); vec3 pale = mix(body, vec3(1.0), .62);
	vec3 c = mix(body, body * .52, step(.62, u)); c = mix(c, pale, step(.5, fract(i * .5 + .25)) * step(u, .62)); c = mix(c, vec3(1.05), step(u, .16)); c = mix(c, vec3(1.0), step(abs(u - .80), .035));
	if (foe > .5 && min(f, wid - f) / max(fwidth(x), 1e-4) < 2.0) c = vec3(1.0, .03, .10);
	ALBEDO = FRONT_FACING ? c : c * vec3(.55, .60, .72);
}
