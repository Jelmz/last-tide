// How the bodies move between one movement and the next, in numbers: the fighters' own movements, played the way the game plays them, 144 times
// a second. "Before" is the old way: fade the pose over and forget its speed; the whole body stops casting the moment the legs may run.
// python3 Tools/moves.py moves.bin && clang++ -std=c++20 -O2 Tools/moves.cpp -o moves && ./moves moves.bin
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <string>
#include "../Source/LastTide/Rules/LtMelt.h"
using namespace lt;
namespace
{
constexpr double Fr = 1 / 144.0;
struct Clip { double Long = 1; int N = 0; std::vector<float> V; };
struct Body { std::string Who; std::vector<std::string> Name; std::vector<int> Up; std::map<std::string, Clip> C; std::vector<bool> Top; int Find(const char* S) const { for (size_t I = 0; I < Name.size(); ++I) if (Name[I] == S) return int(I); return -1; } };
struct Pose { std::vector<Rot> Q; std::vector<V3> P; };
Rot Unit(Rot Q) { const double L = std::sqrt(Q.X * Q.X + Q.Y * Q.Y + Q.Z * Q.Z + Q.W * Q.W); return { Q.X / L, Q.Y / L, Q.Z / L, Q.W / L }; }
Pose Sample(const Body& B, const Clip& C, double T, bool bLoop)
{
	T = bLoop ? std::fmod(std::fmod(T, C.Long) + C.Long, C.Long) : std::clamp(T, 0.0, C.Long); const double F = std::min(T * 60, C.N - 1.001); const int I = int(F); const float K = float(F - I); const size_t N = B.Name.size(); Pose Out; Out.Q.resize(N); Out.P.resize(N);
	for (size_t J = 0; J < N; ++J) { const float* A = &C.V[(size_t(I) * N + J) * 7], *D = A + N * 7; float S = 0; for (int E = 0; E < 4; ++E) S += A[E] * D[E]; const float G = S < 0 ? -1.f : 1.f; double M[7]; for (int E = 0; E < 7; ++E) M[E] = A[E] * (1 - K) + D[E] * (E < 4 ? G : 1.f) * K; Out.Q[J] = Unit({ M[0], M[1], M[2], M[3] }); Out.P[J] = { M[4], M[5], M[6] }; }
	return Out;
}
Pose Curved(const Body& B, const Clip& C, double T, bool bLoop) // as the game does it now: a curve through the drawn poses
{
	T = bLoop ? std::fmod(std::fmod(T, C.Long) + C.Long, C.Long) : std::clamp(T, 0.0, C.Long); const int Last = (C.N - 1) / 2; const double F = std::min(T * kPoses, double(Last)); const int I = std::min(int(F), Last - 1); double W[4]; Weights(F - I, W); const size_t N = B.Name.size(); Pose Out; Out.Q.resize(N); Out.P.resize(N);
	const auto Key = [&](int K, size_t J) { K = bLoop ? (K % Last + Last) % Last : std::clamp(K, 0, Last); return &C.V[(size_t(K) * 2 * N + J) * 7]; };
	for (size_t J = 0; J < N; ++J) { const float* A = Key(I - 1, J), *D = Key(I, J), *E = Key(I + 1, J), *G = Key(I + 2, J); const auto R = [](const float* V) { return Rot{ V[0], V[1], V[2], V[3] }; }; const auto P = [](const float* V) { return V3{ V[4], V[5], V[6] }; }; Out.Q[J] = Flow(R(A), R(D), R(E), R(G), W); Out.P[J] = Flow(P(A), P(D), P(E), P(G), W); }
	return Out;
}
Pose World(const Body& B, const Pose& L) { Pose W = L; for (size_t J = 0; J < L.Q.size(); ++J) if (B.Up[J] >= 0) { const size_t U = size_t(B.Up[J]); W.Q[J] = W.Q[U] * L.Q[J]; W.P[J] = W.P[U] + Turned(W.Q[U], L.P[J]); } return W; }

// The old way, as LtBody had it.
struct OldMelt
{
	std::vector<Rot> Turn, Off; std::vector<V3> Place, POff; double For = 0, Left = -1; bool bNew = false;
	void Start(double B) { For = B; bNew = B > 0; }
	void Do(Pose& P, double Dt)
	{
		const size_t N = P.Q.size(); if (Turn.empty()) { Turn = P.Q; Place = P.P; Off.resize(N); POff.resize(N); Left = 0; }
		if (bNew) { Left = For; for (size_t J = 0; J < N; ++J) { Off[J] = Turn[J] * Back(P.Q[J]); POff[J] = Place[J] - P.P[J]; } } bNew = false; double W = 0;
		if (Left > 0) { Left = std::max(0.0, Left - Dt); const double K = Left / For; W = K * K * (3 - 2 * K); }
		for (size_t J = 0; J < N; ++J) { if (W > 0) { P.Q[J] = Exp(Log(Off[J]) * W) * P.Q[J]; P.P[J] = P.P[J] + POff[J] * W; } Turn[J] = P.Q[J]; Place[J] = P.P[J]; }
	}
};
// One moment of a scene: at At seconds, this movement begins. Legs: what the legs do meanwhile, once they are free.
struct Cue { double At; const char* Clip; double Secs; double Blend; const char* Legs = nullptr; double LegsAt = 0; };
struct Sum { double Jolt = 0, Worst = 0, Slide = 0, Travel = 0; int N = 0; };

Sum Play(const Body& B, const std::vector<Cue>& Cues, double End, bool bOld, std::vector<double>* Tip = nullptr)
{
	OldMelt O; Melter M; M.Reset(B.Name.size()); std::string Base, Over; double Tb = 0, To = 0, Rb = 1, Ro = 1; size_t Next = 0; double LegsAt = -1; const char* Legs = nullptr; double TopEnd = -1; Sum S; Pose W1, W2; int F = 0;
	std::vector<int> Watch; for (const char* N : { "Head", "L_Hand", "R_Hand", "L_Forearm", "R_Forearm", "L_Foot", "R_Foot", "L_Calf", "R_Calf", "weapon" }) if (B.Find(N) >= 0) Watch.push_back(B.Find(N));
	const auto Loops = [](const std::string& C) { return C == "run" || C == "idle" || C == "whirl" || C == "stun"; };
	const auto Begin = [&](const std::string& C, double Rate, double Blend) { Base = C; Rb = Rate; Tb = 0; if (bOld) O.Start(Blend); else M.Start(Blend); if (!bOld && C == "run" && M.Known()) { double Best = 1e9; for (int K = 0; K < 16; ++K) { const Pose P = Sample(B, B.C.at("run"), B.C.at("run").Long * K / 16, true); double D = 0; for (size_t J = 0; J < P.Q.size(); ++J) if (!B.Top[J]) D += Len(Log(M.Seen(J) * Back(P.Q[J]))); if (D < Best) { Best = D; Tb = B.C.at("run").Long * K / 16; } } } };
	const auto Take = [&](const std::string& C, double T) { return bOld ? Sample(B, B.C.at(C), T, Loops(C)) : Curved(B, B.C.at(C), T, Loops(C)); };
	const auto Aim = [&](double Ahead) // where the movements want every bone, Ahead seconds from now
	{
		Pose P = Take(Base, Tb + Ahead * Rb); if (Over.empty()) return P; const Pose U = Take(Over, To + Ahead * Ro); const Pose Wp = World(B, P), Wu = World(B, U);
		for (size_t J = 0; J < P.Q.size(); ++J) if (B.Top[J]) { if (B.Up[J] >= 0 && !B.Top[size_t(B.Up[J])]) P.Q[J] = Back(Wp.Q[size_t(B.Up[J])]) * Wu.Q[J]; else P.Q[J] = U.Q[J]; P.P[J] = U.P[J]; } // the chest keeps facing as it was drawn, whatever the hips do
		return P;
	};
	for (double T = 0; T < End; T += Fr, ++F)
	{
		while (Next < Cues.size() && T >= Cues[Next].At) { const Cue& Q = Cues[Next++]; Over.clear(); Begin(Q.Clip, Q.Secs > 0 ? B.C.at(Q.Clip).Long / Q.Secs : 1, Q.Blend); Legs = Q.Legs; LegsAt = Q.At + Q.LegsAt; }
		if (Legs && T >= LegsAt) { const std::string Was = Base; const double Tw = Tb, Rw = Rb; const char* L = Legs; Legs = nullptr; Begin(L, 1.29, bOld ? .2 : .24); if (!bOld) { Over = Was; To = Tw; Ro = Rw; TopEnd = T + (B.C.at(Was).Long - Tw) / Rw; } }
		if (!Over.empty() && T >= TopEnd - .04) { Over.clear(); M.Start(.30); }
		Pose P = Aim(0); if (bOld) O.Do(P, F ? Fr : 0); else { const Pose A = M.Fresh() ? Aim(1 / 120.) : P; for (size_t J = 0; J < P.Q.size(); ++J) M.Pose(J, P.Q[J], P.P[J], A.Q[J], A.P[J], 1 / 120., F ? Fr : 0); M.Done(F ? Fr : 0); }
		const Pose W = World(B, P);
		if (F > 2) for (const int J : Watch) { const size_t I = size_t(J); const V3 V = (W.P[I] - W1.P[I]) * (1 / Fr), Va = (W1.P[I] - W2.P[I]) * (1 / Fr); const double D = Len(V - Va); S.Jolt += D * D; S.Worst = std::max(S.Worst, D); ++S.N; }
		if (Tip && B.Find("weapon") >= 0) { const size_t I = size_t(B.Find("weapon")); const V3 E = W.P[I] + Turned(W.Q[I], { 0, 2, 0 }); Tip->push_back(E.X); Tip->push_back(E.Y); Tip->push_back(E.Z); }
		W2 = W1; W1 = W; Tb += Rb * Fr; To += Ro * Fr;
	}
	S.Jolt = std::sqrt(S.Jolt / S.N); return S;
}
}
int main(int Argc, char** Argv)
{
	std::ifstream In(Argv[1], std::ios::binary); std::vector<Body> All; const auto Get = [&](auto& X) { In.read(reinterpret_cast<char*>(&X), sizeof X); };
	for (int W = 0; W < 4; ++W)
	{
		Body B; char N[9] = {}, Bn[17] = {}; int Bones, Clips; In.read(N, 8); Get(Bones); Get(Clips); B.Who = N; for (int I = 0; I < Bones; ++I) { int U; In.read(Bn, 16); Get(U); B.Name.push_back(Bn); B.Up.push_back(U); }
		for (int I = 0; I < Bones; ++I) B.Top.push_back(B.Name[size_t(I)] == "Spine1" || (B.Up[size_t(I)] >= 0 && B.Top[size_t(B.Up[size_t(I)])]));
		for (int I = 0; I < Clips; ++I) { char C[9] = {}; float L; Clip K; In.read(C, 8); Get(L); Get(K.N); K.Long = L; K.V.resize(size_t(K.N) * size_t(Bones) * 7); In.read(reinterpret_cast<char*>(K.V.data()), std::streamsize(K.V.size() * 4)); B.C[C] = K; } All.push_back(B);
	}
	std::printf("%-46s %28s %28s\n", "metres a second, from one frame to the next", "before: usual / worst", "now: usual / worst");
	for (const Body& B : All)
	{
		const char* Cast = B.Who == "mill" ? "slice" : "cast"; const char* Cast2 = B.Who == "mill" ? "slice" : "cast2"; const double T = B.Who == "mill" ? .36 : B.Who == "fossil" ? .48 : .52, Secs = B.Who == "mill" ? 0 : T, Free = T + .02, Bl = B.Who == "mill" ? .07 : .12, Bn = B.Who == "mill" ? .14 : .20;
		const auto Both = [&](const char* What, std::vector<Cue> Q, double End) { std::vector<Cue> Z = Q; for (Cue& C : Z) if (!std::strcmp(C.Clip, Cast) || !std::strcmp(C.Clip, Cast2)) C.Blend = Bn; const Sum O = Play(B, Q, End, true), S = Play(B, Z, End, false); std::printf("%-7s %-38s %14.2f / %-11.1f %14.2f / %-11.1f\n", B.Who.c_str(), What, O.Jolt, O.Worst, S.Jolt, S.Worst); };
		Both("standing, then running", { { 0, "idle", 0, 0 }, { .5, "run", .5, .2 } }, 1.2);
		Both("running, then a skill, then running", { { 0, "run", .5, 0 }, { .52, Cast, Secs, Bl, "run", .24 } }, 1.6);
		Both("skill after skill", { { 0, "idle", 0, 0 }, { .3, Cast, Secs, Bl }, { .3 + Free, Cast2, Secs, Bl }, { .3 + 2 * Free, Cast, Secs, Bl }, { .3 + 3 * Free, "idle", 0, .2 } }, 2.6);
		Both("running, then standing", { { 0, "run", .5, 0 }, { .7, "idle", 0, .2 } }, 1.4);
		Both("only running", { { 0, "run", .5, 0 } }, 1.5); Both("only the skill", { { 0, Cast, Secs, 0 } }, B.C.at(Cast).Long - .02);
		if (B.Who == "mill") Both("spinning, then slicing", { { 0, "whirl", 0, 0 }, { .4, "slice", 0, .07 }, { .8, "slice", 0, .07 } }, 1.4);
	}
	// The blade must be down in front when the blow lands, a fifth of a second in, however the swing was begun.
	const Body& M = All[0]; int Bad = 0; std::vector<double> Still; Play(M, { { 0, "slice", 0, 0 } }, .5, false, &Still);
	for (const char* From : { "idle", "run", "whirl", "slice", "vault" }) { std::vector<double> Tip; Play(M, { { 0, From, 0, 0 }, { .36, "slice", 0, .14 } }, .9, false, &Tip); const size_t At = size_t((.36 + .2) / Fr) * 3, S = size_t(.2 / Fr) * 3; const double Off = Len({ Tip[At] - Still[S], Tip[At + 1] - Still[S + 1], Tip[At + 2] - Still[S + 2] }); std::printf("blade as the blow lands, after %-6s %4.0f cm from where it was drawn\n", From, Off * 100); Bad += Off > .25; }
	std::printf("moves: %s\n", Bad ? "WRONG" : "OK"); return Bad != 0;
}
