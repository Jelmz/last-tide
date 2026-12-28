float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { return vnoise(p) * .53 + vnoise(p * 2.03 + 7.1) * .27 + vnoise(p * 4.1 + 3.3) * .2; }
vec3 grade(vec3 c, float sat) { return mix(vec3(dot(c, vec3(.3, .59, .11))), c, sat); }

