shader_type spatial;
#include "res://shaders/common.gdshaderinc"
render_mode unshaded, cull_disabled, shadows_disabled;
// Grass and foliage in three flat tones. Which one is decided by the clump, not the blade: its direction rides in the instance data.
uniform vec3 lite : source_color; uniform vec3 mid : source_color; uniform vec3 dark : source_color;
uniform float sway = 0.0; uniform float see = 0.0; uniform float shade = 0.0;
varying vec3 q; varying vec3 wp;
void vertex() {
	q = INSTANCE_CUSTOM.xyz * 2.0 - 1.0; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; vec3 o = MODEL_MATRIX[3].xyz;
	vec2 w = vec2(sin(TIME * 1.7 + o.x * .35 + o.z * .2), cos(TIME * 1.3 + o.z * .4)) * .10 + .03 * sin(TIME * 5.0 + o.x * 3.0);
	float k = mix(1.0, max(0.0, wp.y), sway); vec2 d = wp.xz - hero_pos.xz;
	w += normalize(d + 1e-4) * smoothstep(1.3, .2, length(d)) * .7 * sway;
	VERTEX += (inverse(MODEL_MATRIX) * vec4(w.x * k, -abs(w.x + w.y) * k * .3 * sway, w.y * k, 0.0)).xyz;
}
void fragment() {
	if (see > .5) hide(FRAGCOORD.xy, wp, VIEW_MATRIX, PROJECTION_MATRIX, VIEWPORT_SIZE);
	float d = dot(normalize(q), normalize(vec3(.55, .75, .35))); ALBEDO = d > .45 + shade ? lite : (d > -.10 + shade ? mid : dark);
}
