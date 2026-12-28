shader_type canvas_item;
// The tide along the foot of the menu: flat bands of water with foam on their crests, drawn like the rest of the game.
uniform vec2 size = vec2(1920.0, 190.0);
uniform float lift = 1.0;

float swell(float x, float n) { // pointed crests that lean the way they travel
	x += .32 * sin(x * 2.0 + n);
	float a = 1.0 - abs(sin(x)), b = .5 + .5 * sin(x * .37 + n * 2.3);
	return a * a * (.55 + .45 * b) + b * .35;
}
void fragment() {
	vec2 p = UV * size; float up = size.y - p.y; vec4 c = vec4(0.0);
	for (int i = 0; i < 4; i++) {
		float n = float(i), t = TIME * (.16 + n * .07) * (i % 2 == 0 ? 1.0 : -.7);
		float top = (92.0 - n * 22.0 + sin(TIME * .45 + n * 1.7) * 6.0) * lift + swell(p.x / (150.0 - n * 14.0) + t * 1.4 + n * 9.1, n) * (40.0 - n * 5.0) * lift - 14.0;
		float d = top - up, w = fwidth(d) + .4;
		vec3 body = i == 0 ? vec3(.27, .18, .50) : i == 1 ? vec3(.17, .21, .55) : i == 2 ? vec3(.11, .13, .37) : vec3(.065, .05, .16);
		float foam = 5.0 + 5.0 * swell(p.x / 61.0 + t * 2.0, n + 3.0), line = 15.0 + 8.0 * swell(p.x / 90.0 - t, n + 1.0);
		vec3 crest = i == 1 ? vec3(1.0, .76, .39) : i == 3 ? vec3(.93, .50, .42) : vec3(1.0, .95, .87);
		vec3 q = mix(crest, body, smoothstep(foam - w, foam + w, d));
		q = mix(q, mix(body, crest, .34), smoothstep(line - w, line + w, d) * (1.0 - smoothstep(line + 3.0 - w, line + 3.0 + w, d)));
		float ink = smoothstep(-4.0 - w, -4.0 + w, d); // the outline everything here wears
		c.rgb = mix(c.rgb, vec3(.05, .03, .12), ink); c.a = max(c.a, ink);
		c.rgb = mix(c.rgb, q, smoothstep(-w, w, d));
	}
	COLOR = c;
}
