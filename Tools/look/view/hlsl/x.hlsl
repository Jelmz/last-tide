#include "LtNight.ush"
#include "LtSpells.ush"
cbuffer Params : register(b0) { float4 P[24]; }
Texture2D Brush : register(t1); SamplerState S : register(s0);
struct In { float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; float4 vc : TEXCOORD3; float4 ob : TEXCOORD4; bool front : SV_IsFrontFace; };
float4 main(In i) : SV_Target0
{
	float t = P[0].w, foe = P[2].x, seed = P[2].y, a = P[2].z, b = P[2].w, c = P[3].x; float3 n = normalize(i.n), v = normalize(P[0].xyz - i.wp); float nv = dot(n, v), fr = i.front ? 1 : -1; float4 o = 0; float cut = 1;
#if KIND == 0
	o = LtSpunWater(i.uv, foe, P[3].y, seed, a, b, c, t, fr, nv, Brush, S);
#elif KIND == 1
	o = LtRushing(i.uv, foe, seed, a, b, c, t, nv, Brush, S);
#elif KIND == 2
	o = LtBreaking(i.uv, foe, seed, a, t, fr, Brush, S);
#elif KIND == 3
	o = LtMelting(i.uv, foe, seed, a, b, fr, Brush, S);
#elif KIND == 4
	o = LtDrawnRune(i.uv, foe, t); cut = 0;
#elif KIND == 5
	o = LtDeepWater(i.uv, foe, a, t, Brush, S); cut = 0;
#elif KIND == 6
	o = LtCharged2(i.uv, foe, a, t, Brush, S); cut = 0;
#elif KIND == 7
	o = LtSlashed(i.uv.y, i.uv.x, foe, Brush, S, seed);
#elif KIND == 8
	o = LtLightning(i.uv, a, foe);
#elif KIND == 9
	o = LtMaelstrom(i.uv, foe, seed, t, Brush, S);
#elif KIND == 10
	return float4(LtHaze(i.uv, foe > .5 ? LtHex(0xff4632) : LtHex(0x2f86ff)), 0); // adds light, hides nothing
#elif KIND == 11
	return LtDusk(i.uv, float3(foe, seed, a), b, t, Brush, S);
#endif
#if KIND == 0 || KIND == 2 || KIND == 7
	o = LtParted(o, foe, i.wp, P[4], P[5], v, t, Brush, S);
#endif
	if (o.a < .004) discard; o.rgb *= 1.2; return float4(o.rgb * o.a, o.a);
}
