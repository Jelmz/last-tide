shader_type sky;
#include "res://shaders/noise.gdshaderinc"
uniform float flash = 0.0;
void sky() {
	vec3 d = EYEDIR; float y = max(d.y, .0); vec2 p = d.xz / (y + .18);
	float c = fbm(p * 1.4 + TIME * .012) * .6 + fbm(p * 3.7 - TIME * .02) * .4;
	vec3 base = mix(vec3(.055, .066, .082), vec3(.018, .024, .036), smoothstep(0.0, .7, y));
	vec3 moon = normalize(vec3(-.45, .62, -.35)); float m = max(dot(d, moon), 0.0);
	vec3 col = base * (.6 + c * 1.3) + vec3(.42, .5, .62) * pow(m, 14.0) * (.35 + c * .5) + vec3(1.2, 1.25, 1.3) * smoothstep(.9988, .9993, m) * smoothstep(.75, .4, c);
	COLOR = col + vec3(.5, .6, .8) * flash * smoothstep(.3, .8, c); if (d.y < 0.0) COLOR = vec3(.02, .022, .025);
}
