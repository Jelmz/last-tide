// The practice room without a screen: every fighter uses every skill on the dummy, at 144 frames a second.
#include <cmath>
#include <cstdio>
#include "../Source/LastTide/Rules/LtClient.h"
using namespace lt;
int main()
{
	int Bad = 0;
	for (int C = 0; C < static_cast<int>(Cls::Count); ++C) for (int K = 0; K < Classes[C].Skills; ++K)
	{
		Client G; double Dealt = 0, Fast = 0, Px = 1e9, Py = 0; int Hits = 0; bool bJump = false, bWalk = true;
		G.OnEvent = [&](const Event& E, const Snapshot&) { if (E.E == Ev::Hit && E.A == 1) { ++Hits; Dealt += E.Amt; } if (E.E == Ev::Hit && E.A == 0) ++Bad; if (E.E == Ev::Tele) bJump = true; };
		LocalGame R(G, { { "You", static_cast<Cls>(C), 0, false }, { "Target dummy", Cls::Mill, 1, false } }, true, [] { return 0.37; });
		G.Use.Left = K; G.Aim = [&]() -> Vec { return { bWalk ? 1.0 : 2.5, -2.5 }; }; // stop a step short of it: from its very middle a lance starts out behind it G.Pick = [] { return 1; };
		double Now = 10;
		for (int F = 0; F < 144 * 80; ++F) // past the minute at which a match's tide would come in
		{
			const double Dt = 1 / 144.0; Now += Dt;
			if (F == 60) G.StartRun();
			if (F == 220) { G.StopRun(); bWalk = false; G.StartCast(Side::Left); }
			R.Advance(Dt, Now); if (!G.Draw(Now, Dt, R.Share())) continue;
			const ViewUnit& U = G.Shown.U[0]; if (Px < 1e8 && !bJump) Fast = std::fmax(Fast, std::hypot(U.X - Px, U.Y - Py) / Dt); bJump = false; Px = U.X; Py = U.Y;
			if (U.Is(Wet) || !G.bOwn || G.Shown.U[1].Hp < 1e6 || std::hypot(G.Shown.U[1].X - 2.5, G.Shown.U[1].Y + 2.5) > 0.01) ++Bad;
		}
		if ((Classes[C].S[K].Id != Skill::Tele && Hits == 0) || Fast > 30) ++Bad;
		std::printf("%-7s %-7s %4d hits %8.0f damage, fastest %4.1f tiles a second\n", ClsIds[C], SkillIds[static_cast<int>(Classes[C].S[K].Id)], Hits, Dealt, Fast);
	}
	std::printf("practice room: %s\n", Bad ? "WRONG" : "OK"); return Bad != 0;
}
