// The rules of Last Tide, the same as sim.js, which the online server runs.
// Practice runs on this; online it predicts your own fighter so nothing waits for the server.
// No Unreal types in here, so Tools/parity.cpp can check it against the server on any computer.
// Change a rule in sim.js first, then here.
#pragma once

#include <array>
#include <functional>
#include <limits>
#include <optional>
#include <string>
#include <vector>
#include "LtData.h"

namespace lt
{
inline constexpr double kPi = 3.14159265358979323846;
inline constexpr double kDt = 1.0 / 30.0;
inline constexpr double kEps = 1e-3;

enum Button : int { BtnNone = 0, BtnRun = 1, BtnCast = 2 };
enum Flag : int { Alive = 1, Spinning = 2, Vaulting = 4, Storming = 8, Stunned = 16, Recovering = 32, Wet = 64, Busy = 128, Swirling = 256 };

inline constexpr double kUnitR = 0.45, kPuddleR = 3.6, kGeyserR = 2.9, kBombR = 1.5, kStormR = 4.8, kStormTime = 25.0;
inline constexpr double kSpoutSpeed = 3.6, kTuskSpeed = 32.0, kWaveSpeed = 9.6, kAmmoSpeed = 7.5;
inline constexpr double kLeash = 56.0, kTeleRange = 18.0, kSwellR = 2.0, kSwellEvery = 0.6, kWhirl = 10.0;

struct Vec { double X = 0, Y = 0; };
struct Input { double Ax = 0, Ay = 0; int B = BtnNone, N = 0, Sk = 0, Tg = -1; };
struct Press { int Sk = 0; double Ax = 0, Ay = 0; };
struct Act { int Sk = 0, Tg = -1; double Ax = 0, Ay = 0, T = 0; int N = 0; };
struct Whirl { double X = 0, Y = 0, T = 0, Age = 0; int N = -1; };
struct VaultState { double T = 0, D = 1, H = 0, X0 = 0, Y0 = 0, X1 = 0, Y1 = 0; };

// What the server tells a player about their own fighter, so the game can carry on from it.
struct OwnState
{
	double X = 0, Y = 0, Face = 0;
	int N = 0, Sk = 0, Lock = -1;
	bool Spent = false;
	std::optional<Press> Pressed;
	std::optional<Vec> Dest;
	std::optional<Act> Doing;
	std::optional<Whirl> Spin;
	std::optional<VaultState> Jump;
	double Atk = 0, Spun = 0;
	std::array<double, 5> Cd{};
	double Stun = 0, StunSafe = 0, Rec = 0, Swirl = 0, Storm = 0;
	bool bWet = false;
	Input In;
};

struct BotMind { double T = 0, PressT = 0, Fix = 0; int Tg = -1; bool Moved = false; Input I; };
using Delays = std::array<double, static_cast<size_t>(Skill::Count)>;
inline Delays NoDelays() { Delays D; D.fill(-std::numeric_limits<double>::infinity()); return D; }

struct Unit : OwnState
{
	int I = 0, Team = 0, Side = 0, Kills = 0, LastBy = -1;
	std::string Name;
	const ClassDef* Def = nullptr;
	bool Bot = false, bAlive = true;
	double Hp = 0, Max = 0, StormHit = 0, Drown = 0, Dealt = 0;
	Delays Next = NoDelays();
	BotMind Ai;
};

struct Shot
{
	int Id = 0;
	Skill K = Skill::Tusk;
	double X = 0, Y = 0, A = 0, Sp = 0, R = 0, Dmg = 0, Life = 0;
	int By = 0, Team = 0, Tg = -1;
	bool Pierce = false, Homing = false;
	double Rr = 0, Half = 0, Base = 0, Turn = 0, Veer = 0, Tick = 0;
	std::vector<int> Hit;
};
struct Lamp { int Id = 0; double X = 0, Y = 0, Hp = 260, Cd = 0.4; int By = 0, Team = 0; };
struct Field { int Id = 0; Skill K = Skill::Puddle; double X = 0, Y = 0, T = 0, D = 0, X0 = 0, Y0 = 0; int By = 0, Team = 0; bool Done = false; };
struct Pet { int Id = 0; double X = 0, Y = 0, Hp = 0, Max = 1; int By = 0, Team = 0; double Bite = 0.5, Stomp = 0, Stay = 1.5; int Side = 0; Delays Next = NoDelays(); };

enum class Ev : int { Cast, Hit, Kill, Stun, Tele, Land, Puff, Block, PetHit, PetCrash, PetDead, Swell, Zap, Burst, Bite };
// What A, B and Amt hold depends on the event; each Emit call in LtRules.cpp says.
struct Event { Ev E = Ev::Puff; double X = 0, Y = 0, X2 = 0, Y2 = 0, Amt = 0; int A = -1, B = -1; Skill K = Skill::Tele; };

struct UnitRow { double X = 0, Y = 0, Hp = 0, Face = 0; int Flags = 0; double Storm = 0; std::array<double, 5> Cd{}; double VaultT = 0; int Lock = -1; double VaultH = 0; };
struct ShotRow { int Id = 0; Skill K = Skill::Tusk; double X = 0, Y = 0, A = 0; int Team = 0; double Rr = 0; };
struct LampRow { int Id = 0; double X = 0, Y = 0; int Team = 0, By = 0; };
struct FieldRow { int Id = 0; Skill K = Skill::Puddle; double X = 0, Y = 0; int Team = 0; double T = 0, D = 0, X0 = 0, Y0 = 0; };
struct PetRow { int Id = 0; double X = 0, Y = 0; int Team = 0; double Hp = 1; int By = 0; };
struct Snapshot
{
	double K = 0;
	std::vector<UnitRow> U;
	std::vector<ShotRow> P;
	std::vector<LampRow> L;
	std::vector<FieldRow> F;
	std::vector<PetRow> M;
	std::vector<Event> Events;
	std::optional<OwnState> Me; // only from the server
};

struct Seat { std::string Name; Cls C = Cls::Mill; int Team = 0; bool Bot = false; };
struct Score { int Kills = 0; long long Dealt = 0; bool bAlive = false; };
using Random = std::function<double()>;

double Hyp(double X, double Y);
double AngDiff(double A, double B);
double TideRadius(double T);
bool OnScreen(double Dx, double Dy); // what a standard 16:9 screen shows, measured from its middle
bool Blocked(double X0, double Y0, double X1, double Y1);
double GapTo(const Solid& O, double X, double Y, double* Nx = nullptr, double* Ny = nullptr);
void CollidePoint(double& X, double& Y);
std::vector<Seat> FillRoster(const std::vector<Seat>& People, const Random& Rnd);

class Match
{
public:
	Match(const std::vector<Seat>& Roster, Random InRand, double SpawnAt = -1.0);

	void SetInput(Unit& U, const Input& In);
	void Step();
	Snapshot Take(); // the state now, and everything that happened since the last one
	void Forfeit(Unit& U);
	std::vector<Score> Scores() const;

	// The player's side of prediction: a match in which only one fighter moves and nobody can be hurt.
	void Adopt(const Snapshot& S, int Me);
	std::vector<Event> Foresee(int Me, const Input& In);
	UnitRow Row(const Unit& U) const;

	double Time = -3.0;
	bool Over = false, Ghost = false;
	bool bTide = true; // off in the practice room
	double Shore() const { return bTide ? TideRadius(Time) : Arena; }
	int Winner = -1;
	std::vector<Unit> Units;
	std::vector<Shot> Shots;
	std::vector<Lamp> Lamps;
	std::vector<Field> Fields;
	std::vector<Pet> Pets;
	std::vector<Event> Events;

private:
	struct Mark { Unit* U = nullptr; Pet* P = nullptr; explicit operator bool() const { return U || P; } double X() const; double Y() const; int Team() const; };
	Mark Find(int Tg);
	int Target(const Unit& U, int Tg);
	bool Holding(const Unit& U) const;
	int LockOf(const Unit& U) const;
	void Emit(Event E);
	std::vector<Unit*> Foes(int Team);
	std::vector<Unit*> Around(double X, double Y, double R, int Team);
	void Wound(Pet& Q, double Amt, int By);
	void Hurt(Unit& U, double Amt, int By, double Rec = 0.0);
	void DoStun(Unit& U, double Secs, bool Always = false);
	void Shove(Unit& U, const Unit& From, double Dist, double Rec);
	bool Lands(Shot& S, Delays& Next, int Key);
	Shot& AddShot(const Unit& U, Skill K, double Ang, double Sp, double R, double Dmg, double Life);
	Vec AimOf(const Unit& U, Act& A);
	void TurnTo(Unit& U, Vec A);
	void Start(Unit& U, Press P);
	void Fire(Unit& U, Act A);
	void AddField(const Unit& U, Skill K, Vec P, double D);
	void Summon(const Unit& U);
	void Crash(Pet& Q, const Unit& U);
	bool Shielded(const Unit& U, const Unit& F) const;
	void CutThings(const Unit& U, double R, double Dmg, double X, double Y);
	void StepUnit(Unit& U);
	void StepShots();
	void Swell(Shot& S);
	void Strike(Shot& S);
	void StepThings();
	void Think(Unit& U);
	void Go(Unit& U, Skill Id, double Secs, double X, double Y, int Tg = -1, double PressFor = -1.0);
	void LockOn(Unit& U, const Unit& F, Skill Id, double Secs);
	void Hop(Unit& U, double R, double A, double Dist, double Rest = -1.0);
	bool Ready(const Unit& U, Skill Id) const;

	Random Rand;
	int NextId = 1;
	bool Flip = false;
};
}
