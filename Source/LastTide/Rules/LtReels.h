// The little films of the skills in the main menu: who stands where, and what they do when. Played by the game's own rules in the
// practice room. The same scenes as tools/clips.gd in the Godot game; no Unreal types.
#pragma once
#include "LtClient.h"

namespace lt
{
struct Beat { double At; Skill S; double X, Y; bool On = false; }; // at this second, this skill at this place, or on the dummy itself. Count: only the hand moves
struct Reel
{
	Cls C; Skill S; double Wide, Secs; Vec Me, Foe; std::vector<Beat> Do; double Spin = -1, SpinEnd = -1;
	// Places are in tiles on the picture: right, then down, from its middle.
	static Vec Middle() { return { -1, 1 }; }
	static Vec Ground(double X, double Y) { constexpr double R = 0.70710678; const Vec M = Middle(); return { M.X + R * X + R * Y * 1.3, M.Y - R * X + R * Y * 1.3 }; }
	static Vec Ground(Vec P) { return Ground(P.X, P.Y); }
};
inline const std::vector<Reel>& Reels()
{
	using S = Skill; static const std::vector<Reel> All = []
	{
		std::vector<Reel> L; for (const Cls C : { Cls::Mill, Cls::Lamp, Cls::Sea, Cls::Fossil }) L.push_back({ C, S::Tele, 12, 2.3, { -3.7, 1.1 }, { -.6, -.1 }, { { .2, S::Tele, 4, 1.6 }, { .9, S::Tele, 1.7, -1.2 }, { 1.6, S::Tele, -3.7, 1.1 } } });
		L.push_back({ Cls::Mill, S::Whirl, 12.5, 2.6, { -4.4, 1.2 }, { .6, -.2 }, {}, .2, 2.2 });
		L.push_back({ Cls::Mill, S::Vault, 13, 2.7, { -5, 1.4 }, { 2.4, -.4 }, { { .2, S::Vault, 1.5, .3 }, { 1.35, S::Vault, 2.4, -.4 }, { 1.65, S::Vault, 2.4, -.4 }, { 1.95, S::Count, 2.4, -.4 } } });
		L.push_back({ Cls::Mill, S::Slice, 8, 1.8, { -1.4, .5 }, { .9, -.3 }, { { .2, S::Slice, .9, -.3, true }, { .5, S::Slice, .9, -.3, true }, { .8, S::Slice, .9, -.3, true }, { 1, S::Slice, .9, -.3, true } } });
		L.push_back({ Cls::Lamp, S::Lamp, 11.5, 3, { -3.6, 1 }, { 1.4, -.4 }, { { .15, S::Lamp, -.4, -1.8 }, { .5, S::Lamp, 3.4, -1.6 }, { .85, S::Lamp, 3, 1.6 }, { 1.2, S::Lamp, -.4, 1.8 } } });
		L.push_back({ Cls::Lamp, S::Puddle, 11.5, 1.9, { -3.5, 1 }, { 2, -.4 }, { { .2, S::Puddle, 2, -.4, true } } });
		L.push_back({ Cls::Lamp, S::Bomb, 11.5, 2, { -3.5, 1.2 }, { 2, .6 }, { { .2, S::Bomb, 2, .6, true } } });
		L.push_back({ Cls::Sea, S::Spout, 12, 3.2, { -4.6, .8 }, { .4, -.8 }, { { .2, S::Tele, .4, -.8, true }, { .75, S::Spout, .4, 2 }, { 1.3, S::Spout, .4, 2 } } });
		L.push_back({ Cls::Sea, S::Storm, 12.5, 2.8, { -.8, .4 }, { 1.4, -.4 }, { { .2, S::Storm, 1.4, -.4 } } });
		L.push_back({ Cls::Sea, S::Levi, 13, 3.4, { -4.2, 1 }, { 2.4, .4 }, { { .2, S::Levi, 2.4, .4 }, { 1.1, S::Tele, .8, 1.2 } } });
		L.push_back({ Cls::Sea, S::Geyser, 11.5, 2.2, { -3.5, 1.2 }, { 2, .8 }, { { .2, S::Geyser, 2, .8, true } } });
		L.push_back({ Cls::Fossil, S::Tusk, 14.5, 1.7, { -4.8, .9 }, { 2.6, -.4 }, { { .2, S::Tusk, 2.6, -.4, true }, { .5, S::Tusk, 2.6, -.4, true } } });
		L.push_back({ Cls::Fossil, S::Wave, 13.5, 2.3, { -4.4, .9 }, { 1.6, -.2 }, { { .2, S::Wave, 1.6, -.2, true } } });
		L.push_back({ Cls::Fossil, S::Ammo, 12.5, 2, { -4, .9 }, { 2.4, -.4 }, { { .2, S::Ammo, 2.4, -.4, true } } });
		return L;
	}();
	return All;
}
// The hand that plays one: puts everyone in their places, then works the mouse.
class Director
{
public:
	Reel R; Vec Hand; bool On = false;
	void Open(const Reel& In, Match& M, Client& G)
	{
		R = In; const Vec A = Reel::Ground(R.Me), B = Reel::Ground(R.Foe); M.Units[0].X = A.X; M.Units[0].Y = A.Y; M.Units[1].X = B.X; M.Units[1].Y = B.Y; M.Units[0].Face = std::atan2(B.Y - A.Y, B.X - A.X); Next = 0; Till = -1; Turning = false;
		Hand = B; On = false; G.Aim = [this] { return Hand; }; G.Pick = [this] { return On ? 1 : -1; };
	}
	void Tick(double T, Client& G) // T: seconds since the film began
	{
		if (Till > 0 && T >= Till) { G.LetGo(Side::Right); Till = -1; }
		while (Next < R.Do.size() && T >= R.Do[Next].At - 1e-6)
		{
			const Beat& B = R.Do[Next++]; Hand = Reel::Ground(B.X, B.Y); On = B.On; if (B.S == Skill::Count) continue;
			if (Till > 0) G.LetGo(Side::Right); Press(B.S, G); Till = B.At + .3;
		}
		if (R.Spin < 0) return; if (!Turning && T >= R.Spin && T < R.SpinEnd) { Turning = true; Press(R.S, G); } if (Turning && T >= R.SpinEnd) { Turning = false; G.LetGo(Side::Right); }
		if (Turning) { const double K = (T - R.Spin) / (R.SpinEnd - R.Spin); Hand = Reel::Ground(-4.4 + 9 * K, 1.2 - 2.4 * std::sin(K * 3.14159265)); }
	}
private:
	size_t Next = 0; double Till = -1; bool Turning = false;
	void Press(Skill S, Client& G) { const ClassDef& D = Classes[int(R.C)]; for (int I = 0; I < D.Skills; I++) if (D.S[I].Id == S) G.Use.Right = I; G.StartCast(Side::Right); }
};
}
