#include "LtNight.ush"
cbuffer Params : register(b0) { float4 P[24]; }
cbuffer Lamps : register(b1) { float4 L[256]; }
Texture2D A : register(t1); Texture2D B : register(t2); Texture2D C : register(t3); Texture2D Dp : register(t4); Texture2D Sm : register(t5); Texture2D Brush : register(t6); SamplerState S : register(s0);
float4x4 mat(int k) { return float4x4(P[k], P[k + 1], P[k + 2], P[k + 3]); }
float4 main(float2 uv : TEXCOORD0) : SV_Target0
{
	int2 px = int2(uv * P[2].xy); float4 a = A.Load(int3(px, 0)), b = B.Load(int3(px, 0)), c = C.Load(int3(px, 0)); float z = Dp.Load(int3(px, 0)).r; if (z >= 1) return float4(LtHex(0x04101e), 1);
	float4 q = mul(mat(4), float4(uv * 2 - 1, z * 2 - 1, 1)); float3 wp = q.xyz / q.w, n = b.xyz, v = normalize(P[0].xyz - wp), sun = normalize(P[1].xyz); float3 alb = a.rgb;
	float4 sp = mul(mat(8), float4(wp + n * .04, 1)); float3 sc = sp.xyz * .5 + .5; float lit = 0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) lit += step(sc.z - .0006, Sm.SampleLevel(S, sc.xy + float2(x, y) * P[2].z, 0).r) / 9;
	float gob = LtGobo(wp, sun, P[0].w, Brush, S); float3 o = c.rgb; float nl = saturate(dot(n, sun)); float3 sunc = LtHex(0xff9a5c) * P[1].w * lit * gob;
	float r2 = max(.03, a.w * a.w); r2 *= r2; float3 h = normalize(v + sun); float nh = saturate(dot(n, h)), dd = nh * nh * (r2 - 1) + 1; float spec = r2 / (3.1416 * dd * dd) * .08 * b.w * 1.2; o += sunc * nl * (alb / 3.1416 + spec);
	o += LtHex(0x6fa8ff) * P[3].x * saturate(dot(n, normalize(float3(.75, -.15, .75)))) * alb / 3.1416; o += LtHex(0x24508a) * P[3].y * alb * lerp(.40, 1, n.z * .5 + .5);
	int k = int(P[3].z); for (int j = 0; j < k; j++) { float4 l = L[j * 2], cl = L[j * 2 + 1]; float3 d = l.xyz - wp; float r = length(d); if (r > cl.w) continue; d /= r; float fall = 1 - pow(r / cl.w, 4); fall = fall * fall / (r * r + .02); float3 hh = normalize(v + d); float nn = saturate(dot(n, hh)), e = nn * nn * (r2 - 1) + 1; o += cl.rgb * l.w * fall * saturate(dot(n, d)) * (alb / 3.1416 + min(4, r2 / (3.1416 * e * e)) * .08 * b.w); }
	return float4(o, 1);
}
