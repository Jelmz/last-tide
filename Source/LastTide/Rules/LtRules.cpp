#include "LtRules.h"

#include <algorithm>
#include <cmath>
#include <unordered_map>
#include <utility>

namespace lt
{
namespace
{
constexpr double kSpinEvery = 0.16, kStagger = 0.3, kSwirl = 4.0, kSwirlK = 1.7, kSwirlMin = 0.2, kStomp = 0.32, kCell = 10.0;
constexpr double kScreenX = 18.0, kScreenLean = 0.306, kScreenUp = 18.2, kScreenDown = 10.3;
constexpr const char* kBotNames[] = { "Bramble", "Cutter", "Dory", "Fathom", "Gannet", "Hollis", "Isobar", "Jetsam", "Kelp", "Limpet", "Marrow", "Nettle", "Oakum", "Pilchard", "Quill", "Rudder" };

double R2(double V) { return std::floor(V * 100.0 + 0.5) / 100.0; }
int CellOf(double V) { return static_cast<int>(std::floor(V / kCell)); }

using Grid = std::unordered_map<int, std::vector<const Solid*>>;
const Grid& TheGrid()
{
	static const Grid G = []
	{
		Grid Out;
		for (const Solid& O : Solids)
			for (int A = CellOf(O.X - O.B - 2); A <= CellOf(O.X + O.B + 2); ++A)
				for (int B = CellOf(O.Y - O.B - 2); B <= CellOf(O.Y + O.B + 2); ++B)
					Out[A * 1000 + B].push_back(&O);
		return Out;
	}();
	return G;
}
const std::vector<const Solid*>& SolidsAt(double X, double Y)
{
	static const std::vector<const Solid*> None;
	const auto It = TheGrid().find(CellOf(X) * 1000 + CellOf(Y));
	return It == TheGrid().end() ? None : It->second;
}

// Walks towards a spot, sliding round whatever is in the way. True once it is there, or as near as it can get.
bool RunTo(double& X, double& Y, int& Side, Vec Dest, double Speed)
{
	double Dx = Dest.X - X, Dy = Dest.Y - Y;
	const double D = Hyp(Dx, Dy), StepLen = Speed * kDt;
	if (D <= std::max(StepLen, 0.05)) { X = Dest.X; Y = Dest.Y; Side = 0; CollidePoint(X, Y); return true; }
	Dx /= D; Dy /= D;
	bool Touching = false;
	for (const Solid* O : SolidsAt(X, Y))
	{
		double Nx, Ny;
		const double G = GapTo(*O, X, Y, &Nx, &Ny);
		if (G > kUnitR + 0.06 || Dx * Nx + Dy * Ny >= 0) continue;
		if (GapTo(*O, Dest.X, Dest.Y) < kUnitR && D < 1.5 + kUnitR) return true;
		Touching = true;
		if (Side == 0) Side = Dx * -Ny + Dy * Nx >= 0 ? 1 : -1;
		Dx = -Ny * Side; Dy = Nx * Side;
	}
	if (!Touching) Side = 0;
	X += Dx * StepLen; Y += Dy * StepLen;
	CollidePoint(X, Y);
	return false;
}
Vec Reach(const Unit& U, double Ang, double Dist, double M)
{
	const double D = std::min(Dist, M);
	return { U.X + std::cos(Ang) * D, U.Y + std::sin(Ang) * D };
}
double SpeedOf(const Unit& U) { return U.Def->Speed * (U.bWet ? 0.8 : 1.0) * (U.Stun > 0 ? 0.5 : U.Rec > 0 ? 0.35 : 1.0); }
const SkillDef& SkillOf(const Unit& U, int Sk) { return U.Def->S[Sk]; }
}

double Hyp(double X, double Y) { return std::sqrt(X * X + Y * Y); }
double AngDiff(double A, double B) { return std::atan2(std::sin(A - B), std::cos(A - B)); }

double GapTo(const Solid& O, double X, double Y, double* Nx, double* Ny)
{
	const double Dx = X - O.X, Dy = Y - O.Y;
	double OutX, OutY, Out;
	if (O.R > 0)
	{
		double D = Hyp(Dx, Dy);
		if (D == 0) D = 1e-6;
		Out = D - O.R; OutX = Dx / D; OutY = Dy / D;
	}
	else
	{
		const double Lx = Dx * O.Cos + Dy * O.Sin, Ly = Dy * O.Cos - Dx * O.Sin;
		const double Qx = std::abs(Lx) - O.Hw, Qy = std::abs(Ly) - O.Hh;
		const double Sx = Lx < 0 ? -1.0 : 1.0, Sy = Ly < 0 ? -1.0 : 1.0;
		double Ex = 0, Ey = 0;
		if (Qx > 0 && Qy > 0) { Out = Hyp(Qx, Qy); Ex = Qx / Out * Sx; Ey = Qy / Out * Sy; }
		else if (Qx > Qy) { Out = Qx; Ex = Sx; }
		else { Out = Qy; Ey = Sy; }
		OutX = Ex * O.Cos - Ey * O.Sin; OutY = Ex * O.Sin + Ey * O.Cos;
	}
	if (Nx) *Nx = OutX;
	if (Ny) *Ny = OutY;
	return Out;
}

double TideRadius(double T)
{
	if (T < Tide::Start) return Arena;
	if (T < Tide::End) return Arena + (Tide::Min - Arena) * (T - Tide::Start) / (Tide::End - Tide::Start);
	return std::max(0.0, Tide::Min * (1.0 - (T - Tide::End) / (Tide::Gone - Tide::End)));
}

void CollidePoint(double& X, double& Y)
{
	for (int Pass = 0; Pass < 2; ++Pass)
		for (const Solid* O : SolidsAt(X, Y))
		{
			double Nx, Ny;
			const double G = GapTo(*O, X, Y, &Nx, &Ny);
			if (G < kUnitR) { X += Nx * (kUnitR - G); Y += Ny * (kUnitR - G); }
		}
	const double D = Hyp(X, Y);
	if (D > Arena) { X *= Arena / D; Y *= Arena / D; }
}

bool OnScreen(double Dx, double Dy)
{
	const double Up = -(Dx + Dy) * std::sqrt(0.5);
	return Up < kScreenUp && -Up < kScreenDown && std::abs(Dx - Dy) * std::sqrt(0.5) < kScreenX + kScreenLean * Up;
}

bool Blocked(double X0, double Y0, double X1, double Y1)
{
	const double L = Hyp(X1 - X0, Y1 - Y0), Mx = (X0 + X1) / 2, My = (Y0 + Y1) / 2, Div = L > 0 ? L : 1.0;
	for (const Solid& O : Solids)
	{
		if (Hyp(O.X - Mx, O.Y - My) > O.B + L / 2) continue;
		for (double K = 0; K <= L;)
		{
			const double G = GapTo(O, X0 + (X1 - X0) * K / Div, Y0 + (Y1 - Y0) * K / Div);
			if (G < 0.05) return true;
			K += std::max(0.3, G);
		}
	}
	return false;
}

std::vector<Seat> FillRoster(const std::vector<Seat>& People, const Random& Rnd)
{
	std::vector<Seat> Out = People;
	std::vector<std::pair<double, std::string>> Names;
	for (const char* Name : kBotNames) { const double Order = Rnd(); Names.emplace_back(Order, Name); }
	std::sort(Names.begin(), Names.end(), [](const auto& A, const auto& B) { return A.first < B.first; });
	for (int Team = 0; Team < 2; ++Team)
		for (;;)
		{
			std::array<bool, static_cast<size_t>(Cls::Count)> Have{};
			int Seats = 0;
			for (const Seat& P : Out) if (P.Team == Team) { ++Seats; Have[static_cast<size_t>(P.C)] = true; }
			if (Seats >= 4) break;
			std::vector<Cls> Pool, All;
			for (int C = 0; C < static_cast<int>(Cls::Count); ++C) { All.push_back(static_cast<Cls>(C)); if (!Have[static_cast<size_t>(C)]) Pool.push_back(static_cast<Cls>(C)); }
			if (Pool.empty()) Pool = All;
			Seat Bot{ Names.back().second, Cls::Mill, Team, true };
			Names.pop_back();
			Bot.C = Pool[static_cast<size_t>(Rnd() * static_cast<double>(Pool.size()))];
			Out.push_back(Bot);
		}
	return Out;
}

double Match::Mark::X() const { return U ? U->X : P->X; }
double Match::Mark::Y() const { return U ? U->Y : P->Y; }
int Match::Mark::Team() const { return U ? U->Team : P->Team; }

Match::Match(const std::vector<Seat>& Roster, Random InRand, double SpawnAt) : Rand(std::move(InRand))
{
	if (SpawnAt < 0) SpawnAt = Spawn;
	int Taken[2] = { 0, 0 };
	Units.reserve(Roster.size());
	for (const Seat& R : Roster)
	{
		const double Dir = R.Team ? 1.0 : -1.0, Off = (Taken[R.Team]++ - 1.5) * 2;
		Unit U;
		U.I = static_cast<int>(Units.size()); U.Name = R.Name; U.Team = R.Team; U.Bot = R.Bot;
		U.Def = &Classes[static_cast<size_t>(R.C)];
		U.X = Dir * SpawnAt + Off * 0.7; U.Y = -Dir * SpawnAt + Off * 0.7;
		U.Face = R.Team ? kPi * 0.75 : -kPi * 0.25;
		U.Hp = U.Max = U.Def->Hp;
		CollidePoint(U.X, U.Y);
		Units.push_back(std::move(U));
	}
}

void Match::SetInput(Unit& U, const Input& In)
{
	if (In.B == BtnCast)
	{
		const int Sk = In.Sk >= 0 && In.Sk < U.Def->Skills ? In.Sk : 0;
		if (In.N != U.N)
		{
			U.N = In.N; U.Dest.reset();
			U.Lock = SkillOf(U, Sk).Id == Skill::Whirl ? -1 : Target(U, In.Tg);
			U.Spent = false; U.Pressed = Press{ Sk, In.Ax, In.Ay };
		}
		else if (Sk != U.Sk)
		{
			U.Spent = false;
			if (U.Pressed) U.Pressed->Sk = Sk;
		}
		U.Sk = Sk;
	}
	else if (In.B == BtnRun) { U.Dest = Vec{ In.Ax, In.Ay }; U.Pressed.reset(); }
	U.In = In;
}

// What a target number means: 0 to 7 is a fighter, 8 and up a sea creature. Nothing once dead or gone.
Match::Mark Match::Find(int Tg)
{
	if (Tg < 0) return {};
	if (Tg < 8) return Tg < static_cast<int>(Units.size()) && Units[static_cast<size_t>(Tg)].bAlive ? Mark{ &Units[static_cast<size_t>(Tg)], nullptr } : Mark{};
	for (Pet& Q : Pets) if (Q.Id == Tg - 8 && Q.Hp > 0) return { nullptr, &Q };
	return {};
}
int Match::Target(const Unit& U, int Tg)
{
	const Mark F = Find(Tg);
	return F && F.Team() != U.Team && Hyp(F.X() - U.X, F.Y() - U.Y) < kLeash ? Tg : -1;
}
bool Match::Holding(const Unit& U) const { return U.In.B == BtnCast && U.In.N == U.N; }
int Match::LockOf(const Unit& U) const { return Holding(U) && SkillOf(U, U.Sk).Id != Skill::Whirl ? U.Lock : -1; }

void Match::Emit(Event E)
{
	E.X = R2(E.X); E.Y = R2(E.Y); E.X2 = R2(E.X2); E.Y2 = R2(E.Y2); E.Amt = R2(E.Amt);
	Events.push_back(E);
}
std::vector<Unit*> Match::Foes(int Team)
{
	std::vector<Unit*> Out;
	for (Unit& U : Units) if (U.bAlive && U.Team != Team) Out.push_back(&U);
	return Out;
}
std::vector<Unit*> Match::Around(double X, double Y, double R, int Team)
{
	std::vector<Unit*> Out;
	for (Unit& U : Units) if (U.bAlive && U.Team != Team && Hyp(U.X - X, U.Y - Y) < R + kUnitR) Out.push_back(&U);
	return Out;
}

void Match::Wound(Pet& Q, double Amt, int By)
{
	if (Ghost || Q.Hp <= 0) return;
	Q.Hp -= Amt;
	Emit({ .E = Ev::PetHit, .X = Q.X, .Y = Q.Y, .Amt = Amt, .A = By });
}

// Rec below 0 means this hit never causes recovery, whatever else is going on.
void Match::Hurt(Unit& U, double Amt, int By, double Rec)
{
	if (Ghost || !U.bAlive || Over) return;
	if (By >= 0) { Units[static_cast<size_t>(By)].Dealt += std::min(Amt, U.Hp); U.LastBy = By; }
	U.Hp -= Amt;
	if (U.Swirl > 0 && Rec >= 0) Rec = std::max(kSwirlMin, Rec * kSwirlK);
	if (Rec > 0 && !U.Jump && !U.Spin)
	{
		U.Rec = std::max(U.Rec, Rec);
		if (Rec >= kStagger && U.Doing && U.Doing->Sk != 0) { U.Doing.reset(); U.Atk = 0; }
	}
	Emit({ .E = Ev::Hit, .X = U.X, .Y = U.Y, .Amt = Amt, .A = U.I, .B = By });
	if (U.Hp <= 0)
	{
		U.Hp = 0; U.bAlive = false; U.Spin.reset(); U.Doing.reset(); U.Pressed.reset(); U.Dest.reset(); U.Storm = 0;
		if (U.LastBy >= 0) ++Units[static_cast<size_t>(U.LastBy)].Kills;
		Emit({ .E = Ev::Kill, .X = U.X, .Y = U.Y, .A = U.I, .B = U.LastBy });
	}
}

void Match::DoStun(Unit& U, double Secs, bool Always)
{
	if (Ghost || (U.StunSafe > 0 && !Always) || U.Jump || U.Spin || !U.bAlive) return;
	U.Stun = Secs; U.StunSafe = Secs + 0.8;
	U.Doing.reset(); U.Spin.reset(); U.Pressed.reset();
	Emit({ .E = Ev::Stun, .A = U.I });
}

// A light push away from somebody, with a moment of hit recovery and no damage.
void Match::Shove(Unit& U, const Unit& From, double Dist, double Rec)
{
	if (Ghost || !U.bAlive || U.Jump || U.Spin) return;
	const double Dx = U.X - From.X, Dy = U.Y - From.Y, A = Hyp(Dx, Dy) > 0.01 ? std::atan2(Dy, Dx) : From.Face;
	U.X += std::cos(A) * Dist; U.Y += std::sin(A) * Dist;
	CollidePoint(U.X, U.Y);
	U.Rec = std::max(U.Rec, U.Swirl > 0 ? std::max(kSwirlMin, Rec * kSwirlK) : Rec);
}

// May this shot hit that target now? If so the hit is noted: once per shot, or by the skill's next hit delay if it has one.
bool Match::Lands(Shot& S, Delays& Next, int Key)
{
	const double Wait = HitDelay(S.K);
	if (Wait == 0.0)
	{
		if (std::find(S.Hit.begin(), S.Hit.end(), Key) != S.Hit.end()) return false;
		S.Hit.push_back(Key);
		return true;
	}
	double& When = Next[static_cast<size_t>(S.K)];
	if (When > Time + kEps) return false;
	When = Time + Wait;
	return true;
}

Shot& Match::AddShot(const Unit& U, Skill K, double Ang, double Sp, double R, double Dmg, double Life)
{
	Shot S;
	S.Id = NextId++; S.K = K; S.X = U.X + std::cos(Ang) * 0.6; S.Y = U.Y + std::sin(Ang) * 0.6;
	S.A = Ang; S.Sp = Sp; S.R = R; S.Dmg = Dmg; S.Life = Life; S.By = U.I; S.Team = U.Team;
	Shots.push_back(std::move(S));
	return Shots.back();
}

Vec Match::AimOf(const Unit& U, Act& A)
{
	const Mark F = Find(A.Tg);
	if (F && Hyp(F.X() - U.X, F.Y() - U.Y) < kLeash) return { F.X(), F.Y() };
	A.Tg = -1;
	return { A.Ax, A.Ay };
}
void Match::TurnTo(Unit& U, Vec A) { if (Hyp(A.X - U.X, A.Y - U.Y) > 0.6) U.Face = std::atan2(A.Y - U.Y, A.X - U.X); }

void Match::Start(Unit& U, Press P)
{
	const SkillDef& S = SkillOf(U, P.Sk);
	Act A{ P.Sk, U.Lock, P.Ax, P.Ay, 0.0, U.N };
	if (S.Id == Skill::Tele) U.Atk = std::floor(S.Cast / kDt + 1e-6) * kDt; // teleports keep an even beat, whatever came before
	else if (!S.Move) U.Atk = std::min(0.0, U.Atk) + S.Cast;
	if (S.Id == Skill::Whirl) { A.Tg = -1; U.Stun = 0; U.Rec = 0; } // spinning breaks you out of anything
	TurnTo(U, AimOf(U, A));
	U.Doing = A; U.Pressed.reset();
	Emit({ .E = Ev::Cast, .A = U.I, .B = P.Sk });
	if (S.Cd > 0) U.Cd[static_cast<size_t>(P.Sk)] = S.Cd;
}

void Match::Fire(Unit& U, Act A)
{
	const SkillDef& S = SkillOf(U, A.Sk);
	if (A.Tg < 0 && Holding(U)) { A.Ax = U.In.Ax; A.Ay = U.In.Ay; }
	const Vec Aim = AimOf(U, A);
	const double Dist = Hyp(Aim.X - U.X, Aim.Y - U.Y);
	TurnTo(U, Aim);
	const double Ang = Dist > 0.6 ? std::atan2(Aim.Y - U.Y, Aim.X - U.X) : U.Face;
	switch (S.Id)
	{
	case Skill::Tele:
	{
		const bool Locked = A.Tg >= 0, Onto = Locked && (Dist <= kTeleRange || OnScreen(Aim.X - U.X, Aim.Y - U.Y));
		Vec P = Onto ? Vec{ Aim.X - kStomp, Aim.Y - kStomp } : Reach(U, Ang, Dist, kTeleRange);
		const double X0 = U.X, Y0 = U.Y;
		CollidePoint(P.X, P.Y);
		if (Onto && Blocked(P.X, P.Y, Aim.X, Aim.Y)) P = Aim; // never on the far side of a wall from them
		U.X = P.X; U.Y = P.Y;
		if (Onto) U.Face = kPi / 4;
		if (A.N == U.N) { U.Lock = -1; U.Spent = Locked; } // the lock ends with the jump: press again to follow
		Emit({ .E = Ev::Tele, .X = X0, .Y = Y0, .X2 = U.X, .Y2 = U.Y, .A = U.I });
		for (Pet& Q : Pets) if (Q.By == U.I) Crash(Q, U);
		break;
	}
	case Skill::Whirl:
	{
		const double M = std::min(std::max(1.2, Dist), 20.0);
		U.Spin = Whirl{ U.X + std::cos(Ang) * M, U.Y + std::sin(Ang) * M, M / kWhirl + 0.1, 0.0, Holding(U) ? U.N : -1 };
		break;
	}
	case Skill::Slice:
		for (Unit* F : Around(U.X, U.Y, 2.9, U.Team))
		{
			if (Hyp(F->X - U.X, F->Y - U.Y) > 0.9 && std::abs(AngDiff(std::atan2(F->Y - U.Y, F->X - U.X), Ang)) > 0.95) continue;
			if (Shielded(U, *F)) Emit({ .E = Ev::Block, .X = F->X, .Y = F->Y });
			else Hurt(*F, 225, U.I, Rec::Slice);
		}
		CutThings(U, 2.9, 225, U.X, U.Y);
		break;
	case Skill::Vault:
	{
		Vec P = Reach(U, Ang, Dist, Leap::Range);
		CollidePoint(P.X, P.Y);
		const double K = std::min(1.0, Hyp(P.X - U.X, P.Y - U.Y) / Leap::Range);
		U.Jump = VaultState{ 0.0, Leap::Quick + Leap::Slow * K, Leap::Low + Leap::High * K, U.X, U.Y, P.X, P.Y };
		break;
	}
	case Skill::Lamp:
	{
		Vec P = Reach(U, Ang, Dist, 14);
		std::vector<Lamp*> Mine;
		for (Lamp& L : Lamps) if (L.By == U.I && L.Hp > 0) Mine.push_back(&L);
		CollidePoint(P.X, P.Y);
		if (Mine.size() >= 5) Mine[0]->Hp = 0;
		Lamp L;
		L.Id = NextId++; L.X = P.X; L.Y = P.Y; L.By = U.I; L.Team = U.Team;
		Lamps.push_back(L);
		break;
	}
	case Skill::Puddle: AddField(U, S.Id, Reach(U, Ang, Dist, 16), 0.12); break;
	case Skill::Geyser: AddField(U, S.Id, Reach(U, Ang, Dist, 16), 0.45); break;
	case Skill::Bomb: AddField(U, S.Id, Reach(U, Ang, Dist, 16), 0.4 + 0.07 * std::min(Dist, 16.0)); break;
	case Skill::Spout:
	{
		Shot& Q = AddShot(U, S.Id, Ang, kSpoutSpeed, 1.05, 300, 1.9);
		Q.Pierce = true; Q.Base = Ang; Q.Tick = kDt;
		break;
	}
	case Skill::Storm: U.Storm = kStormTime; break;
	case Skill::Levi: Summon(U); break;
	case Skill::Tusk: AddShot(U, S.Id, Ang, kTuskSpeed, 0.4, 350, 0.9).Pierce = true; break;
	case Skill::Wave:
	{
		Shot& Q = AddShot(U, S.Id, Ang, kWaveSpeed, 0, 45, 5.75);
		Q.X = U.X; Q.Y = U.Y; Q.Rr = 0.8; Q.Half = 0.55;
		break;
	}
	case Skill::Ammo:
	{
		Shot& Q = AddShot(U, S.Id, Ang, kAmmoSpeed, 0.5, 125, 13.5);
		Q.Homing = true; Q.Tg = A.Tg;
		break;
	}
	default: break;
	}
}

// Something that goes off at a spot after D seconds: a charged puddle, a geyser, a bomb in the air.
void Match::AddField(const Unit& U, Skill K, Vec P, double D)
{
	CollidePoint(P.X, P.Y);
	Field F;
	F.Id = NextId++; F.K = K; F.X = P.X; F.Y = P.Y; F.D = D; F.X0 = U.X; F.Y0 = U.Y; F.By = U.I; F.Team = U.Team;
	Fields.push_back(F);
}
void Match::Summon(const Unit& U)
{
	std::erase_if(Pets, [&](const Pet& Q) { return Q.By == U.I; });
	Pet Q;
	Q.Id = NextId++; Q.X = U.X; Q.Y = U.Y; Q.Hp = Q.Max = Levi::Hp; Q.By = U.I; Q.Team = U.Team;
	Pets.push_back(Q);
	Emit({ .E = Ev::PetCrash, .X = U.X, .Y = U.Y });
}
void Match::Crash(Pet& Q, const Unit& U)
{
	Q.X = U.X; Q.Y = U.Y; Q.Stay = 3.0;
	if (Q.Stomp > 0) return;
	const std::vector<Unit*> Struck = Around(Q.X, Q.Y, Levi::R + 0.6, Q.Team);
	Emit({ .E = Ev::PetCrash, .X = Q.X, .Y = Q.Y });
	if (!Struck.empty()) Q.Stomp = 0.9;
	for (Unit* F : Struck) Hurt(*F, Levi::Stomp, Q.By);
}
bool Match::Shielded(const Unit& U, const Unit& F) const
{
	const double Dx = F.X - U.X, Dy = F.Y - U.Y, L = Dx * Dx + Dy * Dy;
	if (L < 0.2) return false;
	for (const Pet& Q : Pets)
	{
		if (Q.Team != F.Team || Q.Hp <= 0) continue;
		const double W = std::clamp(((Q.X - U.X) * Dx + (Q.Y - U.Y) * Dy) / L, 0.0, 1.0);
		if (W > 0.05 && Hyp(U.X + Dx * W - Q.X, U.Y + Dy * W - Q.Y) < Levi::R) return true;
	}
	return false;
}
void Match::CutThings(const Unit& U, double R, double Dmg, double X, double Y)
{
	for (Pet& Q : Pets) if (Q.Team != U.Team && Hyp(Q.X - X, Q.Y - Y) < R + Levi::R) Wound(Q, Dmg, U.I);
	for (Lamp& L : Lamps) if (L.Team != U.Team && Hyp(L.X - X, L.Y - Y) < R + 0.3) L.Hp -= Dmg;
}

void Match::Step()
{
	Time += kDt;
	if (Time < 0) return;
	Flip = !Flip; // who moves first swaps every step, so neither side is favoured
	std::vector<Unit*> Order;
	for (Unit& U : Units) Order.push_back(&U);
	if (!Flip) std::reverse(Order.begin(), Order.end());
	for (Unit* U : Order) if (U->bAlive && U->Bot) Think(*U);
	for (Unit* U : Order) if (U->bAlive) StepUnit(*U);
	StepShots();
	StepThings();
	if (Over) return;
	int Left[2] = { 0, 0 };
	for (const Unit& U : Units) if (U.bAlive) ++Left[U.Team];
	if (Left[0] == 0 || Left[1] == 0) { Over = true; Winner = Left[0] ? 0 : Left[1] ? 1 : -1; }
}

void Match::StepUnit(Unit& U)
{
	for (double& C : U.Cd) C = std::max(0.0, C - kDt);
	U.Atk = std::max(-kDt, U.Atk - kDt); U.Rec = std::max(0.0, U.Rec - kDt); U.Spun = std::max(-kDt, U.Spun - kDt); U.Swirl = std::max(0.0, U.Swirl - kDt);
	U.Stun = std::max(0.0, U.Stun - kDt); U.StunSafe = std::max(0.0, U.StunSafe - kDt);
	U.bWet = !U.Jump && Hyp(U.X, U.Y) > Shore();
	if (U.bWet)
	{
		U.Drown += kDt;
		if (U.Drown >= 0.5)
		{
			U.Drown = 0;
			Hurt(U, 26 + 2 * std::max(0.0, Time - Tide::End), -1);
			if (!U.bAlive) return;
		}
	}
	else U.Drown = 0;
	if (U.Storm > 0)
	{
		U.Storm = std::max(0.0, U.Storm - kDt); U.StormHit -= kDt;
		if (U.StormHit <= 0)
		{
			U.StormHit = 0.5;
			for (Unit* F : Around(U.X, U.Y, kStormR, U.Team)) if (!Blocked(U.X, U.Y, F->X, F->Y)) Hurt(*F, 36, U.I, Rec::Storm);
			CutThings(U, kStormR, 14, U.X, U.Y);
		}
	}
	if (U.Jump)
	{
		VaultState& V = *U.Jump;
		V.T += kDt;
		const double K = std::min(1.0, V.T / V.D);
		U.X = V.X0 + (V.X1 - V.X0) * K; U.Y = V.Y0 + (V.Y1 - V.Y0) * K;
		if (K < 1) return;
		U.Jump.reset(); CollidePoint(U.X, U.Y);
		Emit({ .E = Ev::Land, .X = U.X, .Y = U.Y, .Amt = 2.4, .A = U.I });
		for (Unit* F : Around(U.X, U.Y, 2.4, U.Team)) Hurt(*F, 130, U.I);
		for (Unit* F : Foes(U.Team)) if (OnScreen(F->X - U.X, F->Y - U.Y)) Shove(*F, U, Leap::Push, Rec::Vault);
		CutThings(U, 2.4, 160, U.X, U.Y);
	}
	const bool Held = Holding(U);
	if (U.Lock >= 0 && Target(U, U.Lock) < 0) U.Lock = -1;
	std::optional<Press> Want = Held ? std::optional<Press>(Press{ U.Sk, U.In.Ax, U.In.Ay }) : U.Pressed;
	if (Held && U.Spent && SkillOf(U, U.Sk).Id == Skill::Tele) Want.reset();
	if (Want && U.Stun > 0 && SkillOf(U, Want->Sk).Id != Skill::Whirl) Want.reset();
	if (U.Spin)
	{
		Whirl& W = *U.Spin;
		W.T -= kDt; W.Age += kDt;
		const bool Steer = Held && W.N == U.N && SkillOf(U, U.Sk).Id == Skill::Whirl;
		const bool Quit = Want ? SkillOf(U, Want->Sk).Id != Skill::Whirl : U.In.B == BtnRun || (W.N >= 0 && W.Age > 0.25);
		if (W.Age > 0.1 && Quit) U.Spin.reset();
		else
		{
			if (Steer) { W.X = U.In.Ax; W.Y = U.In.Ay; W.T = 0.1; }
			const double D = Hyp(W.X - U.X, W.Y - U.Y), X0 = U.X, Y0 = U.Y, Sp = Steer ? std::min(kWhirl, D * 8) : kWhirl;
			const bool There = D < 0.05 || RunTo(U.X, U.Y, U.Side, { W.X, W.Y }, Sp);
			if (D > 0.3) U.Face = std::atan2(W.Y - Y0, W.X - X0);
			if (U.Spun <= 1e-6)
			{
				U.Spun = std::min(0.0, U.Spun) + kSpinEvery;
				for (Unit* F : Around(U.X, U.Y, 1.9, U.Team)) Hurt(*F, SpinDmg, U.I, Rec::Whirl);
				CutThings(U, 1.9, SpinDmg, U.X, U.Y);
			}
			if (!Steer && (There || W.T <= 0)) U.Spin.reset();
			if (U.Spin) return;
		}
	}
	if (!U.Doing && Want)
	{
		const SkillDef& S = SkillOf(U, Want->Sk);
		if (U.Cd[static_cast<size_t>(Want->Sk)] > 0) U.Pressed.reset();
		else if ((S.Move || U.Atk <= kEps) && (S.Id == Skill::Tele || S.Id == Skill::Whirl || U.Rec <= 0)) Start(U, *Want);
	}
	if (U.Doing)
	{
		U.Doing->T += kDt;
		if (U.Doing->T >= SkillOf(U, U.Doing->Sk).At - kEps)
		{
			const Act A = *U.Doing;
			U.Doing.reset();
			Fire(U, A);
		}
		return;
	}
	if (U.Dest && !(Held && U.Stun <= 0))
	{
		if (Hyp(U.Dest->X - U.X, U.Dest->Y - U.Y) > 0.1) U.Face = std::atan2(U.Dest->Y - U.Y, U.Dest->X - U.X);
		if (RunTo(U.X, U.Y, U.Side, *U.Dest, SpeedOf(U))) U.Dest.reset();
	}
}

void Match::StepShots()
{
	for (Shot& S : Shots)
	{
		S.Life -= kDt;
		if (S.K == Skill::Wave)
		{
			S.Rr += S.Sp * kDt;
			for (Unit* F : Foes(S.Team))
			{
				const double D = Hyp(F->X - S.X, F->Y - S.Y);
				if (std::abs(D - S.Rr) > 0.9 || std::abs(AngDiff(std::atan2(F->Y - S.Y, F->X - S.X), S.A)) > S.Half || Blocked(S.X, S.Y, F->X, F->Y) || !Lands(S, F->Next, F->I)) continue;
				Hurt(*F, S.Dmg, S.By, Rec::Wave);
			}
			for (Pet& Q : Pets)
				if (Q.Team != S.Team && std::abs(Hyp(Q.X - S.X, Q.Y - S.Y) - S.Rr) < 0.9 && std::abs(AngDiff(std::atan2(Q.Y - S.Y, Q.X - S.X), S.A)) < S.Half && Lands(S, Q.Next, Q.Id + 1000)) Wound(Q, S.Dmg, S.By);
			continue;
		}
		if (S.Homing)
		{
			Mark Best = Find(S.Tg);
			if (!Best)
			{
				S.Tg = -1;
				double Bd = 18.0;
				for (Unit* F : Foes(S.Team)) { const double D = Hyp(F->X - S.X, F->Y - S.Y); if (D < Bd) { Bd = D; Best = { F, nullptr }; } }
			}
			if (Best) S.A += std::clamp(AngDiff(std::atan2(Best.Y() - S.Y, Best.X() - S.X), S.A), -3 * kDt, 3 * kDt);
		}
		if (S.K == Skill::Spout)
		{
			S.Tick -= kDt;
			if (S.Tick <= kEps) { S.Tick += kSwellEvery; Swell(S); }
			S.Veer -= kDt;
			if (S.Veer <= 0) { S.Veer = 0.12 + Rand() * 0.25; S.Turn = (Rand() - 0.5) * 16; }
			S.A += (S.Turn + AngDiff(S.Base, S.A) * 2) * kDt;
		}
		const int Parts = S.Sp > 20 ? 2 : 1;
		for (int K = 0; K < Parts && S.Life > 0; ++K)
		{
			S.X += std::cos(S.A) * S.Sp * kDt / Parts; S.Y += std::sin(S.A) * S.Sp * kDt / Parts;
			Strike(S);
		}
		if (S.Life <= 0) Emit({ .E = Ev::Puff, .X = S.X, .Y = S.Y });
	}
	std::erase_if(Shots, [](const Shot& S) { return S.Life <= 0; });
}

// Everyone around a waterspout, every time.
void Match::Swell(Shot& S)
{
	Emit({ .E = Ev::Swell, .X = S.X, .Y = S.Y, .A = S.Team });
	for (Unit* F : Around(S.X, S.Y, kSwellR, S.Team)) if (!Blocked(S.X, S.Y, F->X, F->Y)) Hurt(*F, S.Dmg, S.By, Rec::Spout);
	CutThings(Units[static_cast<size_t>(S.By)], kSwellR, S.Dmg, S.X, S.Y);
}

void Match::Strike(Shot& S)
{
	for (Pet& Q : Pets)
	{
		if (Q.Team == S.Team || Q.Hp <= 0 || Hyp(Q.X - S.X, Q.Y - S.Y) >= S.R + Levi::R || !Lands(S, Q.Next, Q.Id + 1000)) continue;
		Wound(Q, S.Dmg, S.By);
		if (S.K == Skill::Ammo) { S.Life = 0; Emit({ .E = Ev::Block, .X = S.X, .Y = S.Y }); return; }
	}
	const double Rec = S.K == Skill::Tusk ? Rec::Tusk : S.K == Skill::Spout ? Rec::Spout : Rec::Ammo;
	for (Unit* F : Foes(S.Team))
	{
		if (Hyp(F->X - S.X, F->Y - S.Y) > S.R + kUnitR || !Lands(S, F->Next, F->I)) continue;
		Hurt(*F, S.Dmg, S.By, Rec);
		if (!S.Pierce) { S.Life = 0; break; }
	}
	if (S.Life <= 0) return;
	for (Lamp& L : Lamps)
	{
		if (L.Team == S.Team || L.Hp <= 0 || std::find(S.Hit.begin(), S.Hit.end(), L.Id + 1000) != S.Hit.end() || Hyp(L.X - S.X, L.Y - S.Y) > S.R + 0.36) continue;
		S.Hit.push_back(L.Id + 1000); L.Hp -= S.Dmg;
		if (!S.Pierce) { S.Life = 0; break; }
	}
	for (const Solid* O : SolidsAt(S.X, S.Y))
	{
		double Nx, Ny;
		const double G = GapTo(*O, S.X, S.Y, &Nx, &Ny);
		if (S.K == Skill::Ammo) { if (G < S.R) { S.X += Nx * (S.R - G); S.Y += Ny * (S.R - G); } }
		else if (G < S.R * 0.4) S.Life = 0;
	}
}

void Match::StepThings()
{
	for (Lamp& L : Lamps)
	{
		const Unit& Own = Units[static_cast<size_t>(L.By)];
		L.Cd -= kDt;
		if (!Own.bAlive || Hyp(Own.X - L.X, Own.Y - L.Y) > kLeash) L.Hp = 0;
		if (L.Hp <= 0 || L.Cd > 0) continue;
		Mark Best;
		double Bd = 10.0;
		for (Unit* F : Foes(L.Team)) { const double D = Hyp(F->X - L.X, F->Y - L.Y); if (D < Bd && !Blocked(L.X, L.Y, F->X, F->Y)) { Bd = D; Best = { F, nullptr }; } }
		if (!Best) for (Pet& Q : Pets) { const double D = Hyp(Q.X - L.X, Q.Y - L.Y); if (Q.Team != L.Team && Q.Hp > 0 && D < Bd) { Bd = D; Best = { nullptr, &Q }; } }
		if (!Best) { L.Cd = 0.1; continue; }
		L.Cd = 0.75;
		Emit({ .E = Ev::Zap, .X = L.X, .Y = L.Y, .X2 = Best.X(), .Y2 = Best.Y(), .A = L.Team });
		if (Best.P) Wound(*Best.P, 50, L.By);
		else Hurt(*Best.U, 50, L.By, Rec::Zap);
	}
	for (const Lamp& L : Lamps) if (L.Hp <= 0) Emit({ .E = Ev::Puff, .X = L.X, .Y = L.Y });
	std::erase_if(Lamps, [](const Lamp& L) { return L.Hp <= 0; });

	for (Field& P : Fields)
	{
		P.T += kDt;
		if (P.Done || P.T < P.D) continue;
		P.Done = true;
		const double R = P.K == Skill::Puddle ? kPuddleR : P.K == Skill::Geyser ? kGeyserR : kBombR;
		const double Dmg = P.K == Skill::Puddle ? 25 : P.K == Skill::Geyser ? 45 : 175;
		Emit({ .E = Ev::Burst, .X = P.X, .Y = P.Y, .A = P.Team, .K = P.K });
		for (Unit* F : Around(P.X, P.Y, R, P.Team))
		{
			if (F->Jump) continue;
			if (P.K == Skill::Puddle) { Hurt(*F, Dmg, P.By); F->Swirl = kSwirl; DoStun(*F, 0.7); }
			else if (P.K == Skill::Geyser)
			{
				const bool Caught = F->Swirl > 0;
				Hurt(*F, Dmg, P.By, Rec::Geyser);
				if (Caught) DoStun(*F, 1, true);
			}
			else Hurt(*F, Dmg, P.By, Rec::Bomb);
		}
		CutThings(Units[static_cast<size_t>(P.By)], R, Dmg, P.X, P.Y);
	}
	std::erase_if(Fields, [](const Field& P) { return P.T >= P.D + (P.K == Skill::Bomb ? 0.1 : 0.9); });

	for (Pet& Q : Pets)
	{
		const Unit& Own = Units[static_cast<size_t>(Q.By)];
		if (!Own.bAlive) Q.Hp = 0;
		if (Q.Hp <= 0) continue;
		Q.Bite -= kDt; Q.Stomp -= kDt; Q.Stay -= kDt;
		const Unit* Prey = nullptr;
		double Bd = 15.0;
		if (Q.Stay <= 0) for (const Unit* F : Foes(Q.Team)) { const double D = Hyp(F->X - Own.X, F->Y - Own.Y); if (D < Bd) { Bd = D; Prey = F; } }
		if (Prey)
		{
			const double Dx = Own.X - Prey->X, Dy = Own.Y - Prey->Y;
			double D = Hyp(Dx, Dy);
			if (D == 0) D = 1.0;
			const double K = std::min(1.6, D) / D;
			RunTo(Q.X, Q.Y, Q.Side, { Prey->X + Dx * K, Prey->Y + Dy * K }, 8);
		}
		else
		{
			const double A = Time * 1.5, X = Own.X + std::cos(A) * Levi::Orbit, Y = Own.Y + std::sin(A) * Levi::Orbit;
			const double D = Hyp(X - Q.X, Y - Q.Y), M = std::min(D, 14 * kDt);
			if (D > 22) { Q.X = Own.X; Q.Y = Own.Y; }
			else if (D > 1e-4) { Q.X += (X - Q.X) / D * M; Q.Y += (Y - Q.Y) / D * M; }
		}
		if (Q.Bite <= 0)
		{
			const std::vector<Unit*> F = Around(Q.X, Q.Y, Levi::Reach, Q.Team);
			if (F.empty()) Q.Bite = 0.1;
			else { Q.Bite = Levi::Every; Emit({ .E = Ev::Bite, .X = F[0]->X, .Y = F[0]->Y, .A = Q.Id }); Hurt(*F[0], Levi::Bite, Q.By); }
		}
	}
	for (const Pet& Q : Pets) if (Q.Hp <= 0) Emit({ .E = Ev::PetDead, .X = Q.X, .Y = Q.Y });
	std::erase_if(Pets, [](const Pet& Q) { return Q.Hp <= 0; });
}

// Somebody left and nobody takes their place.
void Match::Forfeit(Unit& U) { if (U.bAlive && !Over) { U.LastBy = -1; Hurt(U, 1e9, -1, -1.0); } }
std::vector<Score> Match::Scores() const
{
	std::vector<Score> Out;
	for (const Unit& U : Units) Out.push_back({ U.Kills, std::llround(U.Dealt), U.bAlive });
	return Out;
}

UnitRow Match::Row(const Unit& U) const
{
	UnitRow R;
	R.X = R2(U.X); R.Y = R2(U.Y); R.Hp = std::ceil(U.Hp); R.Face = R2(U.Face); R.Storm = std::ceil(U.Storm);
	R.Flags = (U.bAlive ? Alive : 0) | (U.Spin ? Spinning : 0) | (U.Jump ? Vaulting : 0) | (U.Storm > 0 ? Storming : 0) | (U.Stun > 0 ? Stunned : 0) | (U.Rec > 0 ? Recovering : 0) | (U.bWet ? Wet : 0) | (U.Swirl > 0 ? Swirling : 0) | (U.Doing || U.Pressed ? Busy : 0);
	for (size_t K = 0; K < R.Cd.size(); ++K) R.Cd[K] = std::floor(U.Cd[K] * 10 + 0.5) / 10;
	if (U.Jump) { R.VaultT = R2(U.Jump->T / U.Jump->D); R.VaultH = R2(U.Jump->H); }
	R.Lock = LockOf(U);
	return R;
}

Snapshot Match::Take()
{
	Snapshot S;
	S.K = std::floor(Time * 1000 + 0.5) / 1000;
	for (const Unit& U : Units) S.U.push_back(Row(U));
	for (const Shot& Q : Shots) S.P.push_back({ Q.Id, Q.K, R2(Q.X), R2(Q.Y), R2(Q.A), Q.Team, R2(Q.Rr) });
	for (const Lamp& Q : Lamps) S.L.push_back({ Q.Id, R2(Q.X), R2(Q.Y), Q.Team, Q.By });
	for (const Field& Q : Fields) S.F.push_back({ Q.Id, Q.K, R2(Q.X), R2(Q.Y), Q.Team, R2(Q.T), R2(Q.D), R2(Q.X0), R2(Q.Y0) });
	for (const Pet& Q : Pets) S.M.push_back({ Q.Id, R2(Q.X), R2(Q.Y), Q.Team, R2(Q.Hp / Q.Max), Q.By });
	S.Events = std::exchange(Events, {});
	return S;
}

void Match::Adopt(const Snapshot& S, int Me)
{
	Time = S.K;
	for (size_t K = 0; K < S.U.size() && K < Units.size(); ++K) { Units[K].X = S.U[K].X; Units[K].Y = S.U[K].Y; Units[K].bAlive = (S.U[K].Flags & Alive) != 0; }
	Pets.clear();
	for (const PetRow& Q : S.M) { Pet P; P.Id = Q.Id; P.X = Q.X; P.Y = Q.Y; P.Team = Q.Team; P.Hp = Q.Hp; P.By = Q.By; P.Stomp = 1.0; Pets.push_back(P); }
	if (S.Me && Me >= 0 && Me < static_cast<int>(Units.size())) static_cast<OwnState&>(Units[static_cast<size_t>(Me)]) = *S.Me;
}
std::vector<Event> Match::Foresee(int Me, const Input& In)
{
	Unit& U = Units[static_cast<size_t>(Me)];
	Time += kDt;
	SetInput(U, In);
	// The server counts up in thirtieths and falls a hair short of nought, so its fight begins one step after it. Its clock reaches us rounded.
	if (Time > 0.01) StepUnit(U);
	Shots.clear(); Lamps.clear(); Fields.clear();
	return std::exchange(Events, {});
}

// ---- Bots play by the same rules: pressing, holding a lock, letting go, teleporting ----
void Match::Go(Unit& U, Skill Id, double Secs, double X, double Y, int Tg, double PressFor)
{
	U.Ai.T = Secs; U.Ai.PressT = PressFor < 0 ? Secs : PressFor;
	int Sk = 0;
	for (int K = 0; K < U.Def->Skills; ++K) if (SkillOf(U, K).Id == Id) Sk = K;
	U.Ai.I = Input{ X, Y, BtnCast, U.N + 1, Sk, Tg };
	SetInput(U, U.Ai.I);
}
void Match::LockOn(Unit& U, const Unit& F, Skill Id, double Secs)
{
	const double A = F.X + (Rand() - 0.5);
	const double B = F.Y + (Rand() - 0.5);
	Go(U, Id, Secs, A, B, F.I);
}
void Match::Hop(Unit& U, double R, double A, double Dist, double Rest)
{
	if (Rest < 0) Rest = 0.3 + Rand() * 0.12;
	double X = U.X + std::cos(A) * Dist, Y = U.Y + std::sin(A) * Dist;
	const double O = Hyp(X, Y), Lim = std::max(1.0, R - 3);
	if (O > Lim) { X *= Lim / O; Y *= Lim / O; }
	Go(U, Skill::Tele, Rest, X, Y, -1, 0.05);
}
bool Match::Ready(const Unit& U, Skill Id) const
{
	for (int K = 0; K < U.Def->Skills; ++K) if (SkillOf(U, K).Id == Id) return U.Cd[static_cast<size_t>(K)] <= 0;
	return false;
}

void Match::Think(Unit& U)
{
	BotMind& Ai = U.Ai;
	const std::vector<Unit*> Fs = Foes(U.Team);
	Ai.T -= kDt;
	if (Fs.empty()) { SetInput(U, Input{}); return; }
	const Unit* F = Ai.Tg >= 0 ? &Units[static_cast<size_t>(Ai.Tg)] : nullptr;
	if (Ai.T > 0 && (!F || F->bAlive))
	{
		Ai.PressT -= kDt;
		if (F && Ai.I.B == BtnCast && SkillOf(U, Ai.I.Sk).Id == Skill::Whirl)
		{
			Ai.Fix -= kDt;
			if (Ai.Fix <= 0)
			{
				Ai.Fix = 0.13;
				const double A = std::atan2(U.Y - F->Y, U.X - F->X) + 0.75, Q = 1.4 + Rand() * 0.3;
				Ai.I.Ax = F->X + std::cos(A) * Q; Ai.I.Ay = F->Y + std::sin(A) * Q;
			}
		}
		SetInput(U, Ai.I.B == BtnCast && Ai.PressT <= 0 ? Input{} : Ai.I);
		return;
	}
	const Unit* G = Fs[0];
	double Bs = 1e9;
	for (const Unit* O : Fs) { const double S = Hyp(O->X - U.X, O->Y - U.Y) + O->Hp / O->Max * 5 + Rand() * 4; if (S < Bs) { Bs = S; G = O; } }
	Ai.Tg = G->I;
	const double D = Hyp(G->X - U.X, G->Y - U.Y), Dir = std::atan2(G->Y - U.Y, G->X - U.X), R = TideRadius(Time + 3), Rnd = Rand();
	const bool Low = U.Hp / U.Max < 0.35;
	if (Hyp(U.X, U.Y) > R - 1) { Hop(U, R, std::atan2(-U.Y, -U.X), 12); return; }
	if (D > 26)
	{
		if (Rnd < 0.3) { Ai.T = 0.5; Ai.I = Input{ G->X, G->Y, BtnRun, U.N, 0, -1 }; SetInput(U, Ai.I); return; }
		const double A = Dir + (Rand() - 0.5) * 0.7;
		const double B = 9 + Rand() * 4;
		Hop(U, R, A, B, 0.6 + Rand() * 0.5);
		return;
	}
	const Cls C = U.Def->Id;
	const double Want = C == Cls::Lamp ? 9.0 : C == Cls::Fossil ? 12.0 : 4.0;
	if (!Ai.Moved && (Rnd < 0.45 || (Low && Rnd < 0.65)))
	{
		Ai.Moved = true;
		if (C == Cls::Mill)
		{
			if (D > 5) LockOn(U, *G, Skill::Tele, 0.2);
			else Hop(U, R, Rand() * 6.28, 7);
			return;
		}
		if (D > Want + 4) { Hop(U, R, Dir + (Rand() - 0.5) * 0.8, D - Want); return; }
		const int Way = Rand() < 0.5 ? 1 : -1;
		Hop(U, R, Dir + Way * (D < Want ? 2.2 : 1.4), 6 + Rand() * 5);
		return;
	}
	Ai.Moved = false;
	if (Blocked(U.X, U.Y, G->X, G->Y) && D < 20) { Hop(U, R, Dir + (Rand() < 0.5 ? 1 : -1) * 0.8, 8); return; }
	const double Hold = 0.5 + Rand() * 0.9;
	switch (C)
	{
	case Cls::Mill:
		if (D > 8)
		{
			if (Ready(U, Skill::Vault) && D < 13 && Rnd < 0.5) LockOn(U, *G, Skill::Vault, 0.3);
			else LockOn(U, *G, Skill::Tele, 0.2);
		}
		else if (Rnd > 0.8 && Ready(U, Skill::Vault)) LockOn(U, *G, Skill::Vault, 0.3);
		else LockOn(U, *G, D < 2.4 && Rnd > 0.68 ? Skill::Slice : Skill::Whirl, Hold);
		break;
	case Cls::Lamp:
	{
		int Near = 0;
		for (const Lamp& L : Lamps) if (L.By == U.I && Hyp(L.X - G->X, L.Y - G->Y) < 9) ++Near;
		if (Near >= 2 && G->StunSafe <= 0 && Rnd > 0.3) LockOn(U, *G, Skill::Puddle, 0.3);
		else if (G->Stun > 0 || G->Swirl > 1) { if (D > 4) LockOn(U, *G, Skill::Tele, 0.2); else LockOn(U, *G, Skill::Bomb, 0.5); }
		else if (Near < 4) LockOn(U, *G, Skill::Lamp, Hold);
		else if (D > 5 && Rnd < 0.4) LockOn(U, *G, Skill::Tele, 0.2);
		else LockOn(U, *G, Rnd < 0.75 ? Skill::Bomb : Skill::Puddle, 0.5);
		break;
	}
	case Cls::Sea:
		if (U.Storm < 4) { Go(U, Skill::Storm, 0.3, G->X, G->Y); return; }
		if (Ready(U, Skill::Levi) && std::none_of(Pets.begin(), Pets.end(), [&](const Pet& Q) { return Q.By == U.I; })) { Go(U, Skill::Levi, 0.35, G->X, G->Y); return; }
		if (Ready(U, Skill::Geyser) && (G->Swirl > 0.5 || Rnd > 0.7)) { LockOn(U, *G, Skill::Geyser, 0.3); return; }
		if (D > 5) LockOn(U, *G, Skill::Tele, 0.2);
		else LockOn(U, *G, Skill::Spout, Hold);
		break;
	default:
		if (D > 18) LockOn(U, *G, Skill::Wave, 0.6);
		else LockOn(U, *G, Rnd > 0.84 ? Skill::Ammo : Rnd > 0.72 ? Skill::Wave : Skill::Tusk, Hold);
	}
}
}
