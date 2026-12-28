// Moves the mesh with its cloth (core/cloth.gd). UV2.x says which sheet and how far across, UV2.y one more than how far down; 0 is not cloth.
uniform sampler2D cloth : filter_nearest, repeat_disable;
instance uniform float cloth_at : instance_index(5) = -1.0; // the wearer's first sheet; under 0 the bones move it instead
void drape(inout vec3 v, inout vec3 n, inout vec3 t, inout vec3 b, vec2 at) {
	if (cloth_at < -.5 || at.y < .5) return;
	float sheet = floor((at.x + .5) / 32.0); vec2 q = vec2(max(0.0, at.x - sheet * 32.0), at.y - 1.0); ivec2 i = ivec2(floor(q + 1e-3)); vec2 f = clamp(q - vec2(i), 0.0, 1.0); int y = int(cloth_at + sheet + .5);
	vec4 a = vec4(0.0), c = vec4(0.0), d = vec4(0.0); f *= vec2(1.0);
	for (int k = 0; k < 4; k++) {
		float w = ((k & 1) == 1 ? f.x : 1.0 - f.x) * (k > 1 ? f.y : 1.0 - f.y); if (w < .002) continue;
		int x = ((i.y + (k >> 1)) * 16 + i.x + (k & 1)) * 3; a += texelFetch(cloth, ivec2(x, y), 0) * w; c += texelFetch(cloth, ivec2(x + 1, y), 0) * w; d += texelFetch(cloth, ivec2(x + 2, y), 0) * w;
	}
	float s = a.w == 0.0 && a.x == 0.0 && c.y == 0.0 ? 0.0 : smoothstep(0.0, .5, q.y); // the waistband stays with the body
	if (s == 0.0) return;
	vec4 p = vec4(v, 1.0); v = mix(v, vec3(dot(a, p), dot(c, p), dot(d, p)), s); mat3 m = transpose(mat3(a.xyz, c.xyz, d.xyz)); n = normalize(mix(n, m * n, s)); t = mix(t, m * t, s); b = mix(b, m * b, s);
}
