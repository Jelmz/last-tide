// Repeats the matches from golden.js with the Unreal game's copy of the rules. Every step must agree.
// clang++ -std=c++20 -O2 -ffp-contract=off Tools/parity.cpp Source/LastTide/Rules/LtRules.cpp -o parity && ./parity OUT.txt
#include "../Source/LastTide/Rules/LtRules.h"
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
using namespace lt;
int main(int argc, char** argv)
{
	if (argc < 2) return 2;
	std::ifstream In(argv[1]);
	int Games = 0, Bad = 0, Steps = 0, Whole = 0;
	double Us = 0;
	In >> Games;
	for (int G = 0; G < Games; ++G)
	{
		uint32_t Seed; double SpawnAt; int Count, Winner;
		In >> Seed >> SpawnAt >> Count >> Winner;
		uint32_t State = Seed;
		const Random Rnd = [&State] { const uint32_t X = State ^ (State >> 15); State = X * 2246822519u + 0x9e3779b9u; return State / 4294967296.0; };
		Match M(FillRoster({}, Rnd), Rnd, SpawnAt);
		bool Same = true, Compare = true;
		for (int I = 0; I < 8; ++I) { std::string Name, C; int Team; In >> Name >> C >> Team; const Unit& U = M.Units[size_t(I)]; if (Name != U.Name || C != ClsIds[int(U.Def->Id)] || Team != U.Team) Same = false; }
		if (!Same) { std::printf("match %u: rosters differ\n", Seed); ++Bad; Compare = false; }
		for (int K = 0; K < Count; ++K)
		{
			double V[8][9]; size_t N[5];
			for (auto& R : V) for (double& X : R) In >> X;
			for (size_t& X : N) In >> X;
			if (!Compare) continue;
			const auto T0 = std::chrono::steady_clock::now();
			M.Step(); const Snapshot S = M.Take();
			Us += std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - T0).count();
			++Steps;
			bool Stacked = false; // two foes on one spot: which way they face is down to rounding, so stop here
			for (const Unit& A : M.Units) for (const Unit& B : M.Units) if (A.bAlive && B.bAlive && A.Team != B.Team && std::abs(A.X - B.X) + std::abs(A.Y - B.Y) < 1e-6) Stacked = true;
			if (Stacked) { Compare = false; std::printf("match %u: stopped at step %d of %d, two foes on one spot\n", Seed, K, Count); continue; }
			bool Ok = S.P.size() == N[0] && S.L.size() == N[1] && S.F.size() == N[2] && S.M.size() == N[3] && S.Events.size() == N[4];
			for (size_t I = 0; I < 8; ++I)
			{
				const UnitRow& U = S.U[I]; const double* W = V[I];
				const bool Fits = std::abs(U.X - W[0]) < 0.011 && std::abs(U.Y - W[1]) < 0.011 && std::abs(U.Hp - W[2]) < 1.01 && std::abs(std::remainder(U.Face - W[3], 2 * kPi)) < 0.011 && U.Flags == int(W[4]) && std::abs(U.Storm - W[5]) < 1.01 && std::abs(U.VaultT - W[6]) < 0.011 && U.Lock == int(W[7]) && std::abs(U.VaultH - W[8]) < 0.011;
				if (!Fits) { Ok = false; std::printf("  unit %zu %s: %g %g %g %g %d %g %g %d, expected %g %g %g %g %g %g %g %g\n", I, ClsIds[int(M.Units[I].Def->Id)], U.X, U.Y, U.Hp, U.Face, U.Flags, U.Storm, U.VaultT, U.Lock, W[0], W[1], W[2], W[3], W[4], W[5], W[6], W[7]); }
			}
			if (!Ok) { std::printf("match %u step %d differs: %zu %zu %zu %zu %zu, expected %zu %zu %zu %zu %zu\n", Seed, K, S.P.size(), S.L.size(), S.F.size(), S.M.size(), S.Events.size(), N[0], N[1], N[2], N[3], N[4]); ++Bad; Compare = false; }
		}
		const std::vector<Score> Sc = M.Scores();
		bool Ends = true;
		for (size_t I = 0; I < 8; ++I) { int Kills; long long Dealt; In >> Kills >> Dealt; if (Compare && (Kills != Sc[I].Kills || std::llabs(Dealt - Sc[I].Dealt) > 1)) Ends = false; }
		if (Compare && (!Ends || M.Winner != Winner)) { std::printf("match %u: final scores differ\n", Seed); ++Bad; }
		else if (Compare) ++Whole;
	}
	std::printf("parity: %s, %d matches (%d to the very end), %d steps, %.1f us a step\n", Bad || Steps < 1000 ? "FAILED" : "OK", Games, Whole, Steps, Us / (Steps ? Steps : 1));
	return Bad ? 1 : 0;
}
