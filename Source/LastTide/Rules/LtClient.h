// The player's side of a match: turns the mouse into inputs, runs your own fighter ahead of the server, and works out where
// everyone is this very frame. The same behaviour as core/main.gd in the Godot game; no Unreal types.
#pragma once
#include <deque>
#include <memory>
#include "LtRules.h"

namespace lt
{
struct ViewUnit { double X = 0, Y = 0, Hp = 0, Max = 1, Face = 0; int Flags = 0; double Storm = 0; std::array<double, 5> Cd{}; double VaultT = 0, VaultH = 0; int Lock = -1; bool Is(Flag F) const { return (Flags & F) != 0; } };
struct View
{
	double K = 0; // the moment of the match being drawn
	std::vector<ViewUnit> U;
	std::vector<ShotRow> P;
	std::vector<LampRow> L;
	std::vector<FieldRow> F;
	std::vector<PetRow> M;
};
enum class Side : int { Left, Right, Direct }; // Direct: the key that uses the left skill without the run button
struct Slots { int Left = 0, Right = 1; };

class Client
{
public:
	// What happened, at the moment it should be seen, with the state of the match it happened in.
	std::function<void(const Event&, const Snapshot&)> OnEvent;
	// Who is under the mouse: a fighter's place in the roster, 8 and up for a creature, or -1.
	std::function<int()> Pick;
	// Where on the ground the mouse is.
	std::function<Vec()> Aim;

	void Begin(const std::vector<Seat>& Roster, int InMe, bool bTide = true);
	void Take(const Snapshot& S, int Ack, double Now);
	int TeamOf(int Team) const; // 0 ours, 1 theirs: an enemy is always drawn in the enemy's colour

	// ---- Hands ----
	void StartCast(Side From);
	void LetGo(Side From);
	void StartRun() { bRunning = true; bRunTap = true; }
	void StopRun() { bRunning = false; }
	void Drop();

	// One step of the match, 30 a second: act on the input here at once, remember it, and hand it over for sending.
	Input Step();
	int Seq = 0;
	Slots Use;

	// ---- What to draw this frame ----
	// StepShare: how far, 0 to 1, the frame is between two steps.
	bool Draw(double Now, double Dt, double StepShare);
	View Shown;
	bool bOwn = false; // you are alive and being drawn
	int Locked = -1;
	Vec Glide; // how far the camera still trails behind you: a little when you run, all the way after a teleport
	double Delay = 0.09; // how far in the past the others are drawn

	int Me = -1;
	std::vector<Seat> Roster;
	Snapshot Latest;
	bool bAny = false;
	bool Predicting() const { return Pred.has_value(); }
	const Unit* Own() const { return Ghost && Me >= 0 ? &Ghost->Units[static_cast<size_t>(Me)] : nullptr; }
	double LastCorrection = 0; // how wrong the last prediction was, in tiles

private:
	// Where you are at the last step, and where the step to come will take you if nothing changes. What is drawn lies between the two, so a click
	// or a turn of the mouse shows in the very next frame. E is what is still being eased out, so that no change of mind makes you jump.
	struct Forecast { double X, Y, Ex, Ey, Vt, Vh, Face; double Lx = 0, Ly = 0; bool bLive = false; };
	struct Held { Side From = Side::Left; int N = 0, Tg = -1; bool Up = false, Sent = false; };
	struct Logged { Input In; int Seq; };
	struct Later { double K; Event E; std::shared_ptr<const Snapshot> S; };
	void KeepTime(double K, double Now);
	Input Read(bool bLook = false); // bLook: what would be read now, without using it up
	void Settle(double Dt);
	bool MineAlready(const Event& E) const;
	bool AboutMe(const Event& E) const;
	void Between(double T, double Dt);

	std::unique_ptr<Match> Ghost;
	std::optional<Forecast> Pred;
	std::optional<Held> Hold;
	std::deque<Logged> Log;
	std::deque<std::shared_ptr<const Snapshot>> Snaps;
	std::deque<Later> Waiting;
	std::deque<double> Seen;
	std::optional<double> Base, At;
	Vec Far, FarV, FarA, Trail, TrailV; // the two parts of Glide, and how fast the camera moves in each
	int Presses = 0, Early = 0; // Early: the press whose cast has been shown already, before its step
	bool bLeapt = false; Vec Last;
	bool bRunning = false, bRunTap = false;
};

// A match on this computer: the practice room, or a round against bots.
class LocalGame
{
public:
	LocalGame(Client& InClient, const std::vector<Seat>& Roster, bool bInRoom, Random Rnd);
	void Advance(double Dt, double Now);
	double Share() const { return Acc / kDt; }
	std::optional<Match> Game;
	bool bRoom = false;

private:
	Client& C;
	double Acc = 0;
};
}
