// Plays every film of the main menu without a screen: is there one for each skill, does it land on the dummy, and does everybody stay in the picture?
#include <cmath>
#include <cstdio>
#include <set>
#include "../Source/LastTide/Rules/LtReels.h"
using namespace lt;
int main()
{
	int Bad = 0; std::set<std::pair<int, int>> Have;
	for (const Reel& R : Reels()) for (const double Rate : { 30., 60. })
	{
		Client G; int Hits = 0, Hurt = 0, Jumps = 0; double First = -1, Dealt = 0, T = -1, Out = 0, Far = 0; Director D; Have.insert({ int(R.C), int(R.S) });
		G.OnEvent = [&](const Event& E, const Snapshot&) { if (E.E == Ev::Hit && E.A == 1) { ++Hits; Dealt += E.Amt; if (First < 0) First = T; } if (E.E == Ev::Hit && E.A == 0) ++Hurt; if (E.E == Ev::Tele && E.A == 0) ++Jumps; };
		LocalGame L(G, { { "You", R.C, 0, false }, { "Target dummy", Cls::Mill, 1, false } }, true, [] { return .37; }); D.Open(R, *L.Game, G); double Now = 10;
		for (int F = 0; F < int((R.Secs + 1) * Rate); ++F)
		{
			T = F / Rate - 1; Now += 1 / Rate; if (T >= 0) D.Tick(T, G); L.Advance(1 / Rate, Now); if (!G.Draw(Now, 1 / Rate, L.Share())) continue;
			const Vec M = Reel::Middle(); for (int I = 0; I < 2; I++) { const double X = G.Shown.U[I].X - M.X, Y = G.Shown.U[I].Y - M.Y, Right = (X - Y) * .7071, Down = (X + Y) * .7071 * .766; Out = std::fmax(Out, std::fabs(Right) / (R.Wide / 2)); Far = std::fmax(Far, std::fabs(Down) / (R.Wide / 2 / 1.7778)); }
		}
		const int Want = R.S == Skill::Tele ? 3 : R.S == Skill::Spout || R.S == Skill::Levi ? 1 : 0; const bool Ok = Hurt == 0 && Jumps == Want && Out < .93 && Far < .8 && (R.S == Skill::Tele || (Hits && First < R.Secs - .25)); Bad += !Ok;
		if (Rate > 50 || !Ok) std::printf("%-6s %-3s %-7s %2d hits %5.0f damage, first at %4.1f of %.1f s, %d teleports, %2.0f%% across, %2.0f%% up\n", Ok ? "ok" : "WRONG", ClsIds[int(R.C)], SkillIds[int(R.S)], Hits, Dealt, First, R.Secs, Jumps, Out * 100, Far * 100);
	}
	for (int C = 0; C < int(Cls::Count); ++C) for (int K = 0; K < Classes[C].Skills; ++K) if (!Have.count({ C, int(Classes[C].S[K].Id) })) { ++Bad; std::printf("no film of %s %s\n", ClsIds[C], SkillIds[int(Classes[C].S[K].Id)]); }
	std::printf("films: %s\n", Bad ? "WRONG" : "OK"); return Bad != 0;
}
