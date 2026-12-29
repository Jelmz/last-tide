// Plays online the way the Unreal game will, fed by online.js: reads the server's messages, predicts, draws 120 frames a second, and measures.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <iostream>
#include "../Source/LastTide/Rules/LtClient.h"
#include "../Source/LastTide/Rules/LtWire.h"
using namespace lt;
int main(int Argc, char** Argv)
{
	const Cls C = ClassOf(Argc > 1 ? Argv[1] : "mill"); const int Skills = Classes[static_cast<int>(C)].Skills;
	Client G; bool bPlay = false; double Acc = 0, Begun = 0; std::string Line;
	int Snaps = 0, Broken = 0, Off = 0, Calm = 0, Jumps = 0, Answers = 0, Frames = 0, Leaps = 0, Casts = 0; double Worst = 0, Lurch = 0, SelfLurch = 0, Beat = -1; std::vector<double> Beats; std::vector<ViewUnit> Was; bool bHurt = false, bJumped = false; std::array<int, 15> Kinds{};
	G.Aim = [&]() -> Vec {
		if (!G.bOwn) return {};
		const ViewUnit& U = G.Shown.U[static_cast<size_t>(G.Me)]; const double T = G.Shown.K;
		return { U.X * 0.9 + 9 * std::cos(T * 0.9), U.Y * 0.9 + 9 * std::sin(T * 1.3) }; };
	G.Pick = [&] { if (!G.bOwn) return -1; const ViewUnit& U = G.Shown.U[static_cast<size_t>(G.Me)]; for (size_t I = 0; I < G.Shown.U.size(); ++I) if (G.Roster[I].Team != G.Roster[static_cast<size_t>(G.Me)].Team && G.Shown.U[I].Is(Alive) && OnScreen(G.Shown.U[I].X - U.X, G.Shown.U[I].Y - U.Y)) return static_cast<int>(I); return -1; };
	G.OnEvent = [&](const Event& E, const Snapshot&) {
		++Kinds[static_cast<size_t>(E.E)];
		if (E.E == Ev::Tele && E.A == G.Me) { ++Jumps; bJumped = true; if (Beat >= 0) Beats.push_back(G.Seq - Beat); Beat = G.Seq; }
		if (E.E == Ev::Cast && E.A == G.Me) ++Casts;
		if (E.E == Ev::Hit && E.A == G.Me) bHurt = true; };
	std::cout << "S " << SayJoin(std::string("tester-") + ClsIds[static_cast<int>(C)], "Tester", C, "create", "") << std::endl;
	while (std::getline(std::cin, Line))
	{
		char Kind = 0; double Now = 0, Dt = 0; int At = 0; std::sscanf(Line.c_str(), "%c %lf %n", &Kind, &Now, &At);
		if (Kind == 'M')
		{
			const Json M = Json::Parse(std::string_view(Line).substr(static_cast<size_t>(At))); const std::string& T = M["t"].S;
			if (!M) ++Broken;
			if (T == "err") { std::fprintf(stderr, "server said: %s\n", M["m"].S.c_str()); return 1; }
			if (T == "room") { const Room R = ReadRoom(M); if (R.Phase == "lobby") for (const Member& Q : R.Members) if (Q.You && !Q.Ready) std::cout << "S {\"t\":\"ready\",\"on\":true}" << std::endl; }
			if (T == "begin") { const Opening O = ReadOpening(M); G.Begin(O.Roster, O.You); bPlay = true; Begun = Now; Beat = -1; Was.clear(); }
			if (T == "s" && bPlay)
			{
				Snapshot S; if (!ReadSnapshot(M, S)) { ++Broken; continue; }
				const bool bWas = G.Predicting(); G.Take(S, M["ack"].Int(), Now); ++Snaps;
				if (bWas && G.Predicting()) { ++Answers; if (G.LastCorrection > 0.021) { ++Off; if (!bHurt) { ++Calm; if (Argc > 2) std::fprintf(stderr, "%s at %.2f off %.2f, %d waiting inputs, stun %.2f rec %.2f lock %d\n", Argv[1], S.K, G.LastCorrection, G.Seq - M["ack"].Int(), S.Me->Stun, S.Me->Rec, S.Me->Lock); Worst = std::max(Worst, G.LastCorrection); } } }
				bHurt = false;
			}
		}
		if (Kind == 'F' && bPlay)
		{
			std::sscanf(Line.c_str(), "F %lf %lf", &Now, &Dt);
			// Ten seconds of jumps, then each skill in turn, some locked, with runs between.
			const double T = Now - Begun; const int Beat10 = static_cast<int>(T / 0.75); static int Last = -1;
			if (T < 14) { G.Use.Left = 0; if (Last < 0) { G.StartCast(Side::Left); Last = 0; } }
			else if (Beat10 != Last) { Last = Beat10; G.LetGo(Side::Left); G.StopRun(); if (Beat10 % 3 == 2) G.StartRun(); else { G.Use.Left = (Beat10 / 3 * 2 + Beat10 % 3) % Skills; } }
			else if (T >= 14 && !(Beat10 % 3 == 2)) G.StartCast(Side::Left);
			Acc = std::min(Acc + Dt, 0.15);
			while (Acc >= kDt) { Acc -= kDt; if (G.bAny) std::cout << "S " << SayInput(G.Step(), G.Seq) << std::endl; }
			if (!G.Draw(Now, Dt, Acc / kDt)) { std::cout << "." << std::endl; continue; }
			++Frames;
			if (Was.size() == G.Shown.U.size()) for (size_t I = 0; I < Was.size(); ++I)
			{
				const double D = std::hypot(G.Shown.U[I].X - Was[I].X, G.Shown.U[I].Y - Was[I].Y), V = D / std::max(Dt, 0.006);
				if (static_cast<int>(I) == G.Me) { if (!bJumped && G.bOwn) SelfLurch = std::max(SelfLurch, V); } else if (D > 2.4) ++Leaps; else if (!(G.Shown.U[I].Flags & Vaulting)) Lurch = std::max(Lurch, V);
			}
			bJumped = false; Was = G.Shown.U;
		}
		if (Kind == 'F') std::cout << "." << std::endl;
		if (Kind == 'E') break;
	}
	std::sort(Beats.begin(), Beats.end());
	std::fprintf(stderr, "%-6s snapshots %d, broken %d, frames %d, delay %.0f ms | own: %d jumps %.0f-%.0f steps apart (typical %.0f), %d casts, corrected %d of %d answers, %d without a hit (worst %.2f), fastest glide %.0f a second | others: %d teleports, fastest %.0f a second | events", ClsIds[static_cast<int>(C)], Snaps, Broken, Frames, G.Delay * 1000, Jumps, Beats.empty() ? 0 : Beats.front(), Beats.empty() ? 0 : Beats.back(), Beats.empty() ? 0 : Beats[Beats.size() / 2], Casts, Off, Answers, Calm, Worst, SelfLurch, Leaps, Lurch);
	for (const int K : Kinds) std::fprintf(stderr, " %d", K);
	std::fprintf(stderr, "\n"); return 0;
}
