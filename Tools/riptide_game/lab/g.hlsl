// The viewer's own wrapper: each KIND is one of the game's materials.
#include "LtNight.ush"
cbuffer Params : register(b0) { float4 P[24]; }
Texture2D Paint : register(t1); Texture2D Brush : register(t2); Texture2D Map : register(t3); Texture2D Shade : register(t4); Texture2D Mirror : register(t5); SamplerState S : register(s0);
struct In { float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; float4 vc : TEXCOORD3; float4 ob : TEXCOORD4; float4 sv : SV_Position; bool front : SV_IsFrontFace; };
struct Out { float4 a : SV_Target0; float4 b : SV_Target1; float4 c : SV_Target2; };
Out main(In i)
{
	Out o; float3 n = normalize(i.n), v = normalize(P[0].xyz - i.wp), sun = normalize(P[1].xyz); float t = P[0].w; float3 col = 0, glow = 0; float rough = .8, spec = .35; float2 m = i.wp.xy / 260 + .5; float sh = Shade.Sample(S, m).r;
#if KIND == 0
	col = Paint.Sample(S, i.uv).rgb; float gl = P[2].x; rough = P[2].y;
#elif KIND == 1
	LtSurf s = LtFlags(i.wp, n, i.vc, sh, Brush, S); col = s.color; n = s.normal; rough = s.rough; spec = s.spec;
#elif KIND == 2
	float4 mp = Map.Sample(S, m); LtSurf s = LtEarth(i.wp, n, i.vc, mp.rgb, sh, Brush, S); col = s.color; n = s.normal; rough = s.rough; spec = s.spec;
#elif KIND == 3
	LtSurf s = LtPool(i.wp, i.vc, v, sun, t, float3(i.sv.xy * P[20].xy, P[20].z), Mirror, Brush, S); col = s.color; n = s.normal; rough = s.rough; spec = s.spec; glow = s.glow;
#elif KIND == 10
	float cut; LtSurf s = LtSeaPaint(i.wp, v, sun, t, P[2].x, cut, float3(i.sv.xy * P[20].xy, P[20].z), Mirror, Brush, S); if (cut < .5) discard; col = s.color; n = s.normal; rough = s.rough; spec = s.spec; glow = s.glow;
#elif KIND == 4
	if (!i.front) n = -n; col = LtGrassy(i.vc.r, i.ob.w, i.wp, Brush, S); n = normalize(n * .45 + float3(0, 0, 1)); glow = col * .10; spec = .1;
#elif KIND == 5
	n = normalize(i.n); col = LtLeafy(i.vc.r > 0 ? i.vc.r : i.ob.w * .7); glow = col * .14; spec = .1;
#elif KIND == 6
	if (!i.front) n = -n; col = LtLilied(i.vc.r); glow = col * smoothstep(.4, 1, i.vc.r) * .55; spec = .1;
#elif KIND == 7
	float f = 1 - saturate(dot(n, v)); glow = lerp(P[4].rgb, P[3].rgb, smoothstep(.1, .8, f)) * P[3].w; rough = 1; spec = 0;
#elif KIND == 8
	glow = LtHex(0x06050e); rough = 1; spec = 0;
#elif KIND == 9
	if (!i.front) n = -n; float4 fc = Paint.Sample(S, i.uv); glow = LtHero(i.wp, n, v, i.vc.r, P[3].rgb, P[4].rgb, P[3].w, fc, sun, i.ob.xyz, Brush, S) + LtCrewed(n, v, P[2].x > .5 ? LtHex(0xff4632) : LtHex(0x2f86ff)); col = P[3].rgb * .38; spec = .05; rough = .9;
#elif KIND == 12
	if (!i.front) n = -n; float3 b; float2 q = float2(i.uv.x / 3, i.uv.y); float4 pt = Paint.SampleBias(S, q, -.5); if (pt.a < .5) discard; glow = LtHeroSheet(i.wp, n, v, pt.rgb, Paint.Sample(S, q + float2(1. / 3, 0)).rgb, Paint.Sample(S, q + float2(2. / 3, 0)).rgb, P[3].rgb, i.ob.xyz, Brush, S, b) + LtCrewed(n, v, P[3].rgb); col = b * .38; spec = .05; rough = .9;
#elif KIND == 13
	if (!i.front) n = -n; float3 rn = n; float2 q = float2(i.uv.x / 4, i.uv.y); float3 pt = Paint.Sample(S, q).rgb, sh_ = pow(saturate(Paint.Sample(S, q + float2(.25, 0)).rgb), 1 / 2.2), nm = Paint.Sample(S, q + float2(.5, 0)).rgb, mk = pow(saturate(Paint.Sample(S, q + float2(.75, 0)).rgb), 1 / 2.2);
	nm = float3(nm.x <= .0031308 ? nm.x * 12.92 : 1.055 * pow(nm.x, 1 / 2.4) - .055, nm.y <= .0031308 ? nm.y * 12.92 : 1.055 * pow(nm.y, 1 / 2.4) - .055, nm.z <= .0031308 ? nm.z * 12.92 : 1.055 * pow(nm.z, 1 / 2.4) - .055) * 2 - 1;
	float3 dx = ddx(i.wp), dy = ddy(i.wp); float2 ux = ddx(i.uv), uy = ddy(i.uv); float3 r1 = cross(dy, n), r2 = cross(n, dx); float3 tt = r1 * ux.x + r2 * uy.x, bb = -(r1 * ux.y + r2 * uy.y); float im = 1 / sqrt(max(1e-20, max(dot(tt, tt), dot(bb, bb)))); if (dot(cross(dx, dy), n) < 0) { tt = -tt; bb = -bb; }
	n = normalize(tt * im * nm.x + bb * im * nm.y + n * max(.05, nm.z)); float3 b; glow = LtForged(n, v, pt, sh_, mk, P[3].rgb, b) * .84 + LtCrewed(rn, v, P[3].rgb) * .55; col = b * .30; spec = .25; rough = sh_.g;
#elif KIND == 11
	if (!i.front) n = -n; float3 b; float2 q = float2(i.uv.x / 3, i.uv.y); glow = LtHeroSheet(i.wp, n, v, Paint.Sample(S, q).rgb, Paint.Sample(S, q + float2(1. / 3, 0)).rgb, pow(saturate(Paint.Sample(S, q + float2(2. / 3, 0)).rgb), 1 / 2.2), P[3].rgb, i.ob.xyz, Brush, S, b) + LtCrewed(n, v, P[3].rgb); col = b * .38; spec = .05; rough = .9;
#endif
	o.a = float4(col, rough); o.b = float4(n, spec); o.c = float4(glow, 1); return o;
}
