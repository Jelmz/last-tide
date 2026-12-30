#include "LtNight.ush"
cbuffer Params : register(b0) { float4 P[24]; }
cbuffer Lamps : register(b1) { float4 L[256]; }
Texture2D A : register(t1); Texture2D B : register(t2); Texture2D C : register(t3); Texture2D Dp : register(t4); Texture2D Sm : register(t5); Texture2D Brush : register(t6); SamplerState S : register(s0);
float4x4 mat(int k) { return float4x4(P[k], P[k + 1], P[k + 2], P[k + 3]); }
float4 main(float2 uv : TEXCOORD0) : SV_Target0
{
	int2 px = int2(uv * P[2].xy); float4 a = A.Load(int3(px, 0)), b = B.Load(int3(px, 0)), c = C.Load(int3(px, 0)); float z = Dp.Load(int3(px, 0)).r; if (z >= 1) { if (P[12].w > .5) return float4(0, 0, 0, 65000); if (P[3].w < .5) return float4(LtHex(0x04101e), 1); float4 f = mul(mat(4), float4(uv * 2 - 1, 1, 1)); return float4(LtNightSky(normalize(f.xyz / f.w - P[0].xyz), normalize(P[1].xyz), P[0].w, Brush, S), 1); }
	float4 q = mul(mat(4), float4(uv * 2 - 1, z * 2 - 1, 1)); float3 wp = q.xyz / q.w, n = b.xyz, v = normalize(P[0].xyz - wp), sun = normalize(P[1].xyz); float3 alb = a.rgb;
	float4 sp = mul(mat(8), float4(wp + n * .04, 1)); float3 sc = sp.xyz * .5 + .5; float lit = 0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) lit += step(sc.z - .0006, Sm.SampleLevel(S, sc.xy + float2(x, y) * P[2].z, 0).r) / 9;
	float gob = LtGobo(wp, sun, P[0].w, Brush, S); float3 o = c.rgb; float nl = saturate(dot(n, sun)); float3 sunc = LtHex(0xff9a5c) * P[1].w * lit * gob;
	float r2 = max(.03, a.w * a.w); r2 *= r2; float3 h = normalize(v + sun); float nh = saturate(dot(n, h)), dd = nh * nh * (r2 - 1) + 1; float spec = r2 / (3.1416 * dd * dd) * .08 * b.w * 1.2; o += sunc * nl * (alb / 3.1416 + spec);
	o += LtAir(alb, n);
	int k = int(P[3].z); for (int j = 0; j < k; j++) { float4 l = L[j * 2], cl = L[j * 2 + 1]; float3 d = l.xyz - wp; float r = length(d); if (r > cl.w) continue; d /= r; float fall = 1 - pow(r / cl.w, 4); fall = fall * fall / (r * r + .02); float3 hh = normalize(v + d); float nn = saturate(dot(n, hh)), e = nn * nn * (r2 - 1) + 1; o += cl.rgb * l.w * fall * saturate(dot(n, d)) * (alb / 3.1416 + min(4, r2 / (3.1416 * e * e)) * .08 * b.w); }
	if (P[12].w > .5) return float4(o, length(wp - P[0].xyz) * 100);
	if (P[3].w > .5) // the mist, as Unreal's height fog has it: thinner the higher you go
	{
		float3 e = P[0].xyz, d = wp - e; float len = length(d), h = max(.001, abs(d.z)) * sign(d.z + 1e-5) * P[12].y, k = P[12].x * exp2(-max(0, e.z + 1) * P[12].y) * len * (1 - exp2(-h)) / (h * .6931), f = min(.80, 1 - exp2(-max(0, k)));
		float nr = saturate(dot(normalize(d.xy), normalize(P[1].xy)) * .5 + .5); o = lerp(o, lerp(float3(.010, .045, .085), LtHex(0xa8482c) * .8, pow(nr, 12) * .8), f);
	}
	return float4(o, 1);
}
