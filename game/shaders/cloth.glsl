#[compute]
#version 450
// Cloth. One workgroup is one sheet, one invocation is one knot of it: 32 across at most, 16 down at most, the top row pinned to the body.
// Each knot is pulled about by its neighbours over and over until the sheet is as long and as wide as it was cut, then pushed out of
// legs, body, ground and whatever is worn under it. Out comes, for every knot, the movement that the mesh around it should make.
layout(local_size_x = 512) in;
struct Knot { vec4 p; vec4 v; vec4 was; };          // place, speed, and where the body last carried it
struct Sheet { ivec4 a; vec4 k; };                   // wearer + parent*256, columns, rows, closed | shape, drag, inner sheet, -
struct Wearer { vec4 to_world[3]; vec4 bone[6]; vec4 cap[16]; vec4 wind; }; // wind.w: 1 to start afresh; cap: end and radius, end and ground
layout(set = 0, binding = 0, std430) readonly buffer Rest { vec4 rest[]; };
layout(set = 0, binding = 1, std430) buffer State { Knot knot[]; };
layout(set = 0, binding = 2, std430) readonly buffer Sheets { Sheet sheet[]; };
layout(set = 0, binding = 3, std430) readonly buffer Wearers { Wearer wearer[]; };
layout(set = 0, binding = 4, rgba32f) uniform restrict writeonly image2D pose;
layout(set = 0, binding = 5, std430) readonly buffer Order { int order[]; };
layout(push_constant) uniform Push { int first; float dt; float time; int pad; } now;
shared vec3 P[512]; shared vec3 Q[512]; shared vec3 T[512];
int C, R, wrap_;
vec3 put(vec4 a, vec4 b, vec4 c, vec3 v) { vec4 q = vec4(v, 1.0); return vec3(dot(a, q), dot(b, q), dot(c, q)); }
int at(int c, int r) { // -1 where the sheet ends
	if (r < 0 || r >= R) return -1;
	if (wrap_ == 1) c = (c + C) % C; else if (c < 0 || c >= C) return -1;
	return r * 32 + c;
}
void tie(int i, int j, float stretch, float squash, inout vec3 sum, inout float n) {
	if (j < 0) return;
	vec3 d = P[j] - P[i]; float l = length(d), l0 = distance(T[i], T[j]); if (l < 1e-6) return;
	float k = l > l0 ? stretch : squash; sum += d * ((l - l0) / l) * k * (j < 32 ? 1.0 : .5); n += k;
}
mat3 frame(vec3 across, vec3 down) { vec3 d = normalize(down + vec3(0.0, -1e-6, 0.0)); vec3 n = cross(across, d); float l = length(n); n = l > 1e-6 ? n / l : vec3(0.0, 0.0, 1.0); return mat3(cross(d, n), d, n); }
void main() {
	int me = order[now.first + int(gl_WorkGroupID.x)], i = int(gl_LocalInvocationIndex), c = i & 31, r = i >> 5; Sheet s = sheet[me]; Wearer w = wearer[s.a.x & 255]; int b = (s.a.x >> 8) * 3;
	C = s.a.y; R = s.a.z; wrap_ = s.a.w; bool on = c < C && r < R; int id = me * 512 + i; vec3 v = vec3(0.0);
	float size = length(vec3(w.to_world[0].x, w.to_world[1].x, w.to_world[2].x));
	if (on) {
		T[i] = put(w.bone[b], w.bone[b + 1], w.bone[b + 2], rest[id].xyz); vec3 p = knot[id].p.xyz; v = knot[id].v.xyz;
		if (w.wind.w > .5 || knot[id].was.w < .5 || any(isnan(p)) || distance(p, T[i]) > 6.0) { p = T[i]; v = vec3(0.0); }
		else { // carried along, except for what the cloth is allowed to trail behind
			vec3 move = T[i] - knot[id].was.xyz; float l = length(move); p += move * (1.0 - min(1.0, 7.5 * now.dt / max(l, 1e-5))); }
		P[i] = p;
	}
	// Which way is out from the body here, and how far a knot has to answer for the cloth between it and the next.
	vec3 out_ = vec3(0.0); float room = 0.0;
	if (on) {
		vec3 down = normalize(-vec3(w.bone[b].y, w.bone[b + 1].y, w.bone[b + 2].y)); vec3 o = T[i] - .5 * (w.cap[0].xyz + w.cap[2].xyz); o -= down * dot(o, down); out_ = normalize(o + vec3(1e-6));
		int m = wrap_ == 1 ? (c + 1) % C : (c + 1 < C ? c + 1 : c - 1); room = .5 * distance(rest[id].xyz, rest[me * 512 + r * 32 + m].xyz) * size;
	}
	// What is worn underneath: the knot of it that lies nearest now, and which way is out from there.
	int inner = int(s.k.z); vec3 ip = vec3(0.0), in_ = vec3(0.0); float gap = 0.0;
	if (on && inner >= 0) {
		int IC = sheet[inner].a.y, IR = sheet[inner].a.z; float best = 1e9; int bj = 0;
		for (int y = 0; y < IR; y += 2) for (int x = 0; x < IC; x += 2) { int j = y * 32 + x, k = inner * 512 + j; float d = distance(knot[k].p.xyz, P[i]) + .35 * distance(knot[k].was.xyz, T[i]); if (d < best) { best = d; bj = j; } }
		int bx = bj & 31, by = bj >> 5; // roughly there: now look closer
		for (int y = max(0, by - 1); y <= min(IR - 1, by + 1); y++) for (int x = bx - 1; x <= bx + 1; x++) { int j = y * 32 + (x + IC) % IC, k = inner * 512 + j; float d = distance(knot[k].p.xyz, P[i]) + .35 * distance(knot[k].was.xyz, T[i]); if (d < best) { best = d; bj = j; } }
		int x = bj & 31, y = bj >> 5, base = inner * 512; bj += base; int l = base + y * 32 + (x + IC - 1) % IC, m = base + y * 32 + (x + 1) % IC, u = base + max(0, y - 1) * 32 + x, d = base + min(IR - 1, y + 1) * 32 + x;
		in_ = frame(knot[m].p.xyz - knot[l].p.xyz, knot[d].p.xyz - knot[u].p.xyz)[2]; vec3 rn = frame(knot[m].was.xyz - knot[l].was.xyz, knot[d].was.xyz - knot[u].was.xyz)[2];
		if (dot(rn, out_) < 0.0) in_ = -in_; ip = knot[bj].p.xyz; gap = .046 * size * min(1.0, float(r) * .25);
	}
	const int STEPS = 2, TURNS = 14; float h = now.dt / float(STEPS); float way = float(r) / float(max(1, R - 1));
	barrier();
	for (int st = 0; st < STEPS; st++) {
		vec3 from = P[i], face = vec3(0.0);
		if (on) { int l = at(c - 1, r), m = at(c + 1, r), u = at(c, r - 1), d = at(c, r + 1); if (l < 0) l = i; if (m < 0) m = i; if (u < 0) u = i; if (d < 0) d = i; face = frame(P[m] - P[l], P[d] - P[u])[2]; }
		barrier();
		if (on && r > 0) {
			// Air slides along cloth but pushes on its face, and the faster it goes by the more it tumbles. That is what makes a cape ripple.
			vec3 air = w.wind.xyz * (1.0 + .6 * sin(now.time * 1.9 + from.x * .8 + from.z * .6)) - v; float fast = length(air), tm = now.time, y = from.y * 5.0;
			air += vec3(sin(tm * 9.1 + y + float(c) * .55), .35 * sin(tm * 7.3 - y * 1.3), cos(tm * 8.3 + y * 1.2 - float(c) * .45)) * (.25 + .30 * min(fast, 9.0));
			v += vec3(0.0, -9.8, 0.0) * h + face * dot(air, face) * min(1.0, s.k.y * h) + air * min(1.0, .35 * h); P[i] += v * h;
		} else if (on) P[i] = mix(from, T[i], 1.0 / float(STEPS - st));
		barrier();
		for (int it = 0; it < TURNS; it++) {
			if (on && r > 0) {
				vec3 sum = vec3(0.0); float n = 0.0;
				tie(i, at(c, r - 1), 1.0, .30, sum, n); tie(i, at(c, r + 1), 1.0, .30, sum, n); tie(i, at(c - 1, r), 1.0, .10, sum, n); tie(i, at(c + 1, r), 1.0, .10, sum, n);
				tie(i, at(c - 1, r - 1), .20, .02, sum, n); tie(i, at(c + 1, r - 1), .20, .02, sum, n); tie(i, at(c - 1, r + 1), .20, .02, sum, n); tie(i, at(c + 1, r + 1), .20, .02, sum, n);
				tie(i, at(c, r - 2), .0, .05, sum, n); tie(i, at(c, r + 2), .0, .05, sum, n); tie(i, at(c - 2, r), .0, .03, sum, n); tie(i, at(c + 2, r), .0, .03, sum, n);
				Q[i] = P[i] + sum / max(n, 1e-4) * 1.7;
			} else if (on) Q[i] = P[i];
			barrier();
			if (on && r > 0) {
				vec3 p = Q[i];
				if (it == 0) p = mix(p, T[i], clamp(s.k.x * mix(3.0, 1.0, sqrt(way)) * h * 60.0, 0.0, .8)); // it remembers how it was cut
				vec3 top = P[c]; float far = distance(T[i], T[c]) * 1.03, l = distance(p, top); if (l > far) p = top + (p - top) * (far / l); // never longer than the cloth
				if (inner >= 0) { float d = dot(p - ip, in_); if (d < gap && distance(p, ip) < .35 * size) p += in_ * (gap - d); }
				for (int k = 0; k < 8; k++) {
					vec4 a = w.cap[k * 2], e = w.cap[k * 2 + 1]; if (a.w <= 0.0) continue;
					vec3 ae = e.xyz - a.xyz; float u = clamp(dot(p - a.xyz, ae) / max(dot(ae, ae), 1e-6), 0.0, 1.0); vec3 q = a.xyz + ae * u, o = p - q; float d = length(o);
					if (k == 4 || k == 5) { if (d < a.w && d > 1e-5) p += o * ((a.w - d) / d); continue; }
					// A leg may move further in one frame than it is thick, so it is not enough to push the nearest way: the cloth belongs outside it.
					float up = dot(o, out_), side = length(o - out_ * up), wide = a.w + room; if (side >= wide || up < -.55 * size) continue;
					float need = a.w * sqrt(max(0.0, 1.0 - side * side / (wide * wide))); if (up < need) p += out_ * (need - up);
				}
				p.y = max(p.y, w.cap[1].w + .025); P[i] = p;
			}
			barrier();
		}
		if (on) { v = (P[i] - from) / max(h, 1e-5); float l = length(v); if (l > 14.0) v *= 14.0 / l; }
	}
	if (on) knot[id] = Knot(vec4(P[i], 1.0), vec4(v, 0.0), vec4(T[i], 1.0));
	// The movement of the mesh about this knot, in the wearer's own space: turned as the cloth turned, moved as it moved.
	if (on) {
		int l = at(c - 1, r), m = at(c + 1, r), u = at(c, r - 1), d = at(c, r + 1); if (l < 0) l = i; if (m < 0) m = i; if (u < 0) u = i; if (d < 0) d = i;
		mat3 turn = frame(P[m] - P[l], P[d] - P[u]) * transpose(frame(T[m] - T[l], T[d] - T[u]));
		mat4 W = transpose(mat4(w.to_world[0], w.to_world[1], w.to_world[2], vec4(0.0, 0.0, 0.0, 1.0)));
		mat4 M = mat4(vec4(turn[0], 0.0), vec4(turn[1], 0.0), vec4(turn[2], 0.0), vec4(P[i] - turn * T[i], 1.0)); mat4 o = transpose(inverse(W) * M * W);
		for (int k = 0; k < 3; k++) { imageStore(pose, ivec2(i * 3 + k, me), o[k]); if (wrap_ == 1 && c == 0) imageStore(pose, ivec2((i + C) * 3 + k, me), o[k]); }
	}
}
