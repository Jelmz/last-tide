// How the match feels, in numbers: how soon a click shows, how evenly everything moves, and what the camera does. Nothing here is a matter of taste:
// smaller is better in every line. Plays the practice room and a match against bots at 144 frames a second.
// clang++ -std=c++20 -O2 -ffp-contract=off Tools/feel.cpp Source/LastTide/Rules/LtClient.cpp Source/LastTide/Rules/LtRules.cpp -o feel && ./feel
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <functional>
#include <map>
#include <random>
#include "../Source/LastTide/Rules/LtClient.h"
using namespace lt;
namespace
{
constexpr double Fr = 1 / 144.0;
struct Bag { std::vector<double> V; void Add(double X) { V.push_back(X); } double Mean() const { double S = 0; for (double X : V) S += X; return V.empty() ? 0 : S / double(V.size()); } double Worst() const { return V.empty() ? 0 : *std::max_element(V.begin(), V.end()); } };
void Say(const char* What, const Bag& B, double K, const char* Of) { std::printf("  %-58s %7.1f on average, %7.1f at worst %s\n", What, B.Mean() * K, B.Worst() * K, Of); }
struct Room
{
	Client G; std::unique_ptr<LocalGame> R; double Now = 10; Vec Mouse{ 40, 40 }; int Over = -1; int Casts = 0; bool bJump = false; Vec At{}, Cam{}; double CastAt = 0;
	explicit Room(Cls C) { G.OnEvent = [this](const Event& E, const Snapshot&) { if (E.A == 0 && E.E == Ev::Cast) { ++Casts; CastAt = Now; } if (E.A == 0 && E.E == Ev::Tele) bJump = true; }; G.Aim = [this] { return Mouse; }; G.Pick = [this] { return Over; }; R = std::make_unique<LocalGame>(G, std::vector<Seat>{ { "You", C, 0, false }, { "Target dummy", Cls::Mill, 1, false } }, true, [] { return 0.37; }); }
	void Frame() { bJump = false; Now += Fr; R->Advance(Fr, Now); if (!G.Draw(Now, Fr, R->Share())) return; const ViewUnit& U = G.Shown.U[0]; At = { U.X, U.Y }; Cam = { U.X + G.Glide.X, U.Y + G.Glide.Y }; }
	void Wait(double Secs) { for (int F = 0; F < Secs / Fr; ++F) Frame(); }
};
double Dist(Vec A, Vec B) { return std::hypot(A.X - B.X, A.Y - B.Y); }
}
int main()
{
	std::mt19937 Dice(7); const auto Any = [&](double Most) { return std::uniform_real_distribution<double>(0, Most)(Dice); };
	std::printf("Your own fighter\n");
	{
		Bag Go, Turn, Even, Jump, Kick, CamKick; double Bad = 0;
		for (int N = 0; N < 60; ++N)
		{
			Room R(Cls::Sea); R.Mouse = { 30, 4.5 }; R.Wait(.4 + Any(.05)); const Vec From = R.At; R.G.StartRun(); int F = 0; Vec Was = R.At, Wc = R.Cam, V{}, Vc{};
			const auto Track = [&](bool bCount) { const Vec Vn{ (R.At.X - Was.X) / Fr, (R.At.Y - Was.Y) / Fr }, Vk{ (R.Cam.X - Wc.X) / Fr, (R.Cam.Y - Wc.Y) / Fr }; if (bCount) CamKick.Add(Dist(Vk, Vc)); Jump.Add(Dist(R.At, Was)); V = Vn; Vc = Vk; Was = R.At; Wc = R.Cam; };
			do { R.Frame(); ++F; Track(true); } while (Dist(R.At, From) < .03 && F < 100); Go.Add(F * Fr);
			for (int I = 0; I < 40; ++I) { R.Frame(); Track(true); } for (int I = 0; I < 60; ++I) { R.Frame(); Track(true); Even.Add(std::abs(std::hypot(V.X, V.Y) - 11) / 11); }
			for (int I = 0; I < int(Any(6)); ++I) { R.Frame(); Track(true); } R.Mouse = { -40, 4.5 }; F = 0; do { R.Frame(); ++F; Track(true); } while (V.X > 0 && F < 100); Turn.Add(F * Fr);
			for (int I = 0; I < 30; ++I) { R.Frame(); Track(true); } if (std::abs(R.At.Y - 4.5) > .2) Bad++; R.G.StopRun();
		}
		Say("from the click to the first step", Go, 1000, "ms"); Say("from moving the mouse to turning round", Turn, 1000, "ms"); Say("unevenness of a straight run", Even, 100, "%"); Say("farthest between two frames", Jump, 100, "cm"); Say("the camera's jolts, starting and turning", CamKick, 1, "tiles a second, frame to frame"); if (Bad) std::printf("  went astray %d times\n", int(Bad));
	}
	for (const Cls C : { Cls::Mill, Cls::Lamp, Cls::Sea, Cls::Fossil }) for (int K = 0; K < Classes[int(C)].Skills; ++K)
	{
		Bag Cast; int Twice = 0;
		for (int N = 0; N < 40; ++N) { Room R(C); R.Mouse = { -2, 2 }; R.G.Use.Right = K; R.Wait(.4 + Any(.05)); const double T0 = R.Now; const int Had = R.Casts; R.G.StartCast(Side::Right); int F = 0; do { R.Frame(); ++F; } while (R.Casts == Had && F < 100); Cast.Add(R.CastAt - T0); R.G.LetGo(Side::Right); const int One = R.Casts; R.Wait(.3); Twice += R.Casts - One; }
		char Name[90]; std::snprintf(Name, sizeof Name, "%s: from the click to %s%s", ClsIds[int(C)], SkillIds[int(Classes[int(C)].S[K].Id)], Twice ? " (SEEN TWICE)" : ""); Say(Name, Cast, 1000, "ms");
	}
	{
		Bag Beat, Settle, CamKick; // teleports chained by holding nothing back: a new click as soon as the last has landed
		Room R(Cls::Lamp); R.G.Use.Right = 0; R.Wait(.4); double Last = 0; int Seen = 0; Vec Wc = R.Cam, Vc{};
		for (int N = 0; N < 30; ++N)
		{
			R.Mouse = { N % 2 ? 9. : -8., N % 3 ? 4. : -7. }; R.G.StartCast(Side::Right); R.Frame(); R.G.LetGo(Side::Right); int F = 0; while (!R.bJump && F < 200) { R.Frame(); ++F; const Vec Vk{ (R.Cam.X - Wc.X) / Fr, (R.Cam.Y - Wc.Y) / Fr }; CamKick.Add(Dist(Vk, Vc)); Vc = Vk; Wc = R.Cam; }
			if (Seen++) Beat.Add(R.Now - Last); Last = R.Now; const double Far = Dist(R.Cam, R.At); int S = 0; while (Dist(R.Cam, R.At) > Far * .05 && S < 200) { R.Frame(); ++S; const Vec Vk{ (R.Cam.X - Wc.X) / Fr, (R.Cam.Y - Wc.Y) / Fr }; CamKick.Add(Dist(Vk, Vc)); Vc = Vk; Wc = R.Cam; } Settle.Add(S * Fr);
		}
		Say("chained teleports: from one landing to the next", Beat, 1000, "ms"); Say("chained teleports: until the camera is with you", Settle, 1000, "ms"); Say("chained teleports: the camera's jolts", CamKick, 1, "tiles a second, frame to frame");
	}
	std::printf("Everything that flies, in a match of bots\n");
	{
		Client G; std::vector<Seat> Crew; for (int I = 0; I < 8; ++I) Crew.push_back({ "Bot", static_cast<Cls>((I + 1) % 4), I / 4, true }); std::mt19937 D2(3); LocalGame R(G, Crew, false, [&] { return std::uniform_real_distribution<double>(0, 1)(D2); }); G.Aim = [] { return Vec{}; };
		struct Fly { double X, Y, V = -1, Born; int Still = 0; }; std::map<int, Fly> Out; Bag Stuck, Short, Uneven; double Now = 10; std::vector<Vec> Puffs; G.OnEvent = [&](const Event& E, const Snapshot&) { if (E.E == Ev::Puff) Puffs.push_back({ E.X, E.Y }); };
		for (int F = 0; F < 144 * 110; ++F)
		{
			Now += Fr; Puffs.clear(); R.Advance(Fr, Now); if (!G.Draw(Now, Fr, R.Share())) continue; std::map<int, Fly> Next;
			for (const ShotRow& Q : G.Shown.P) if (Q.K == Skill::Tusk) { const auto It = Out.find(Q.Id); Fly Y{ Q.X, Q.Y, -1, Now }; if (It != Out.end()) { Y = It->second; const double V = std::hypot(Q.X - Y.X, Q.Y - Y.Y) / Fr; if (V < 4) Y.Still++; else if (Now - Y.Born > .08) Uneven.Add(std::abs(V - 32) / 32); Y.X = Q.X; Y.Y = Q.Y; Y.V = V; } Next[Q.Id] = Y; }
			for (const auto& [Id, Y] : Out) if (!Next.count(Id)) { Stuck.Add(Y.Still * Fr); double Best = 9; for (const Vec& P : Puffs) Best = std::min(Best, std::hypot(P.X - Y.X, P.Y - Y.Y)); if (Best < 9) Short.Add(Best); else Short.Add(1.07); }
			Out = Next;
		}
		std::printf("  %zu tide lances\n", Stuck.V.size()); Say("hanging still as it is thrown", Stuck, 1000, "ms"); Say("short of the wall when it bursts", Short, 100, "cm"); Say("unevenness of its flight", Uneven, 100, "%");
	}
}
