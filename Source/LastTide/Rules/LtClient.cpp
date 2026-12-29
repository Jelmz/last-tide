#include "LtClient.h"
#include <algorithm>
#include <cmath>

namespace lt
{
namespace
{
double Mix(double A, double B, double K) { return A + (B - A) * K; }
double MixAngle(double A, double B, double K) { return A + AngDiff(B, A) * K; }
double Round2(double V) { return std::floor(V * 100 + 0.5) / 100; }
double Share(const Unit& U) { return U.Jump ? U.Jump->T / U.Jump->D : 0.0; }
OwnState OwnOf(const Unit& U) { return U; }
}

void Client::Begin(const std::vector<Seat>& InRoster, int InMe, bool bTide)
{
	Roster = InRoster; Me = InMe;
	Snaps.clear(); Log.clear(); Waiting.clear(); Seen.clear(); Base.reset(); At.reset(); Pred.reset(); Hold.reset();
	Latest = Snapshot(); Shown = View(); Glide = Vec(); GlideV = Vec();
	Seq = 0; Presses = 0; Locked = -1; bRunning = bRunTap = bAny = bOwn = false; Delay = 0.09; LastCorrection = 0;
	Ghost = std::make_unique<Match>(Roster, [] { return 0.5; });
	Ghost->Ghost = true; Ghost->bTide = bTide;
}
int Client::TeamOf(int Team) const { return Me >= 0 && Roster[static_cast<size_t>(Me)].Team == 1 ? 1 - Team : Team; }

// ---- Hands ----
void Client::StartCast(Side From)
{
	if (Hold && !Hold->Up) return;
	Hold = Held{ From, ++Presses, Pick ? Pick() : -1, false, false };
}
void Client::LetGo(Side From) { if (Hold && Hold->From == From) Hold->Up = true; }
void Client::Drop() { if (Hold) Hold->Up = true; bRunning = false; }
Input Client::Read()
{
	const Vec A = Aim ? Aim() : Vec();
	Input I; I.Ax = std::clamp(Round2(A.X), -200.0, 200.0); I.Ay = std::clamp(Round2(A.Y), -200.0, 200.0); I.N = Presses;
	if (Hold && Hold->Up && Hold->Sent) Hold.reset();
	const bool bStunned = Pred && Own()->Stun > 0;
	if (Hold && !(bStunned && bRunning))
	{
		const bool bFirst = !Hold->Sent;
		Hold->Sent = true; I.B = BtnCast; I.N = Hold->N; I.Sk = Hold->From == Side::Right ? Use.Right : Use.Left;
		I.Tg = bFirst ? Hold->Tg : (Pick ? Pick() : -1); bRunTap = false;
	}
	else if (bRunning || bRunTap) { I.B = BtnRun; bRunTap = false; }
	return I;
}

// ---- Prediction ----
bool Client::MineAlready(const Event& E) const { return Pred && (E.E == Ev::Cast || E.E == Ev::Tele || E.E == Ev::Land) && E.A == Me; }
bool Client::AboutMe(const Event& E) const { return Me >= 0 && (E.E == Ev::Hit || E.E == Ev::Stun || E.E == Ev::Kill) && E.A == Me; }
Input Client::Step()
{
	const Input I = Read();
	++Seq;
	if (!Pred || !bAny) return I;
	Log.push_back({ I, Seq });
	if (Log.size() > 90) Log.pop_front();
	const std::vector<Event> Events = Ghost->Foresee(Me, I);
	const Unit& U = *Own();
	const bool bJumped = std::any_of(Events.begin(), Events.end(), [](const Event& E) { return E.E == Ev::Tele; });
	Forecast& P = *Pred;
	if (bJumped) { Glide.X += P.X + P.Ex - U.X; Glide.Y += P.Y + P.Ey - U.Y; P.Ex = P.Ey = 0; }
	P.Pvt = bJumped ? 0 : P.Vt; P.Vt = Share(U); if (U.Jump) P.Vh = U.Jump->H;
	P.Pface = bJumped ? U.Face : P.Face; P.Face = U.Face;
	P.Px = bJumped ? U.X : P.X; P.Py = bJumped ? U.Y : P.Y; P.X = U.X; P.Y = U.Y;
	if (!Events.empty() && OnEvent)
	{
		Snapshot Now = Latest;
		Now.U[static_cast<size_t>(Me)] = Ghost->Row(U);
		for (const Event& E : Events) if (MineAlready(E)) OnEvent(E, Now);
	}
	return I;
}

// Others are drawn a moment in the past so they move evenly. How far depends on how steady the connection is.
void Client::KeepTime(double K, double Now)
{
	const double O = Now - K;
	if (!Base) { Base = O; Seen.clear(); }
	Seen.push_back(O);
	if (Seen.size() > 90) Seen.pop_front();
	std::vector<double> Q(Seen.begin(), Seen.end());
	std::sort(Q.begin(), Q.end());
	const double Late = Q[static_cast<size_t>(static_cast<double>(Q.size()) * 0.95)] - Q[0];
	*Base += (Q[0] - *Base) * (std::abs(Q[0] - *Base) > 0.5 ? 1.0 : 0.1);
	Delay += (std::min(0.2, 0.045 + Late) - Delay) * 0.1;
}
void Client::Take(const Snapshot& S, int Ack, double Now)
{
	if (!Ghost || S.U.size() != Roster.size()) return;
	KeepTime(S.K, Now);
	const auto Kept = std::make_shared<const Snapshot>(S);
	Snaps.push_back(Kept);
	if (Snaps.size() > 40) Snaps.pop_front();
	Latest = S; bAny = true;
	for (const Event& E : S.Events)
	{
		if (MineAlready(E)) continue;
		if (AboutMe(E)) { if (OnEvent) OnEvent(E, S); }
		else Waiting.push_back({ S.K, E, Kept });
	}
	if (!S.Me || Me < 0) { Pred.reset(); return; }
	// Start from the server's answer, then replay every input it has not seen yet. A difference is eased out, not snapped.
	while (!Log.empty() && Log.front().Seq <= Ack) Log.pop_front();
	Ghost->Adopt(S, Me);
	for (const Logged& L : Log) Ghost->Foresee(Me, L.In);
	const Unit& U = *Own();
	if (!Pred) { Pred = Forecast{ U.X, U.Y, U.X, U.Y, 0, 0, Share(U), Share(U), U.Jump ? U.Jump->H : 0.0, U.Face, U.Face }; LastCorrection = 0; return; }
	const double Dx = U.X - Pred->X, Dy = U.Y - Pred->Y;
	LastCorrection = std::hypot(Dx, Dy);
	Pred->X = U.X; Pred->Y = U.Y; Pred->Px += Dx; Pred->Py += Dy; Pred->Ex -= Dx; Pred->Ey -= Dy;
}

// ---- What to draw this frame ----
void Client::Between(double T, double Dt)
{
	if (Base)
	{
		const double Want = T - *Base - Delay;
		// It runs with the frames and is only ever nudged, so nobody lurches.
		if (!At || std::abs(Want - *At) > 0.3) At = Want;
		else *At += Dt + std::clamp((Want - *At) * 4.0, -0.12, 0.12) * Dt;
	}
	if (At) T = *At;
	while (!Waiting.empty() && Waiting.front().K <= T) { const Later W = Waiting.front(); Waiting.pop_front(); if (OnEvent) OnEvent(W.E, *W.S); }
	const Snapshot* A = Snaps.front().get();
	const Snapshot* B = A;
	for (const auto& S : Snaps) { if (S->K <= T) A = B = S.get(); else { B = S.get(); break; } }
	const double K = B->K > A->K ? std::clamp((T - A->K) / (B->K - A->K), 0.0, 1.0) : 0.0;
	const auto Was = [](const auto& List, int Id) -> decltype(&List[0]) { for (const auto& Q : List) if (Q.Id == Id) return &Q; return nullptr; };

	View V; V.K = Mix(A->K, B->K, K);
	for (size_t I = 0; I < A->U.size(); ++I)
	{
		const UnitRow& U = A->U[I]; const UnitRow& W = B->U[I];
		const bool bFar = std::hypot(U.X - W.X, U.Y - W.Y) > 2.5; // a teleport: do not slide across it
		ViewUnit Q;
		Q.X = bFar ? U.X : Mix(U.X, W.X, K); Q.Y = bFar ? U.Y : Mix(U.Y, W.Y, K); Q.Hp = W.Hp; Q.Face = MixAngle(U.Face, W.Face, K);
		Q.Flags = W.Flags | (U.VaultT > 0 && (W.Flags & Alive) ? Vaulting : 0); Q.Storm = W.Storm; Q.Cd = W.Cd;
		Q.VaultT = Mix(U.VaultT, W.VaultT > 0 ? W.VaultT : (U.VaultT > 0 ? 1.0 : 0.0), K); Q.VaultH = std::max(U.VaultH, W.VaultH); Q.Lock = W.Lock; Q.Max = Ghost->Units[I].Max;
		V.U.push_back(Q);
	}
	for (ShotRow Q : B->P) { if (const auto* O = Was(A->P, Q.Id)) { Q.X = Mix(O->X, Q.X, K); Q.Y = Mix(O->Y, Q.Y, K); Q.A = MixAngle(O->A, Q.A, K); Q.Rr = Mix(O->Rr, Q.Rr, K); } Q.Team = TeamOf(Q.Team); V.P.push_back(Q); }
	for (LampRow Q : B->L) { Q.Team = TeamOf(Q.Team); V.L.push_back(Q); }
	for (FieldRow Q : B->F) { Q.Team = TeamOf(Q.Team); Q.T -= B->K - V.K; V.F.push_back(Q); }
	for (PetRow Q : B->M) { const auto* O = Was(A->M, Q.Id); if (O && std::hypot(O->X - Q.X, O->Y - Q.Y) <= 2.5) { Q.X = Mix(O->X, Q.X, K); Q.Y = Mix(O->Y, Q.Y, K); } Q.Team = TeamOf(Q.Team); V.M.push_back(Q); }
	Shown = std::move(V);
}
bool Client::Draw(double Now, double Dt, double StepShare)
{
	bOwn = false; Locked = -1;
	if (!bAny) return false;
	Between(Now, Dt);
	if (Pred && Me >= 0)
	{
		// Your own fighter comes from the prediction: glide between its 30 steps a second and melt away any correction.
		const Unit& G = *Own(); const UnitRow R = Ghost->Row(G); Forecast& P = *Pred; ViewUnit& U = Shown.U[static_cast<size_t>(Me)];
		const double Q = std::clamp(StepShare, 0.0, 1.0), E = std::exp(-Dt * 14);
		if (std::hypot(P.Ex, P.Ey) > 2.5) { Glide.X += P.Ex; Glide.Y += P.Ey; P.Ex = P.Ey = 0; } // it never happened: go back, smoothly for the camera
		else { P.Ex *= E; P.Ey *= E; }
		U.X = Mix(P.Px, P.X, Q) + P.Ex; U.Y = Mix(P.Py, P.Y, Q) + P.Ey; U.Face = MixAngle(P.Pface, P.Face, Q);
		U.Flags = R.Flags | Alive; U.Storm = R.Storm;
		for (size_t I = 0; I < U.Cd.size(); ++I) U.Cd[I] = std::max(0.0, G.Cd[I] - Q * kDt);
		U.VaultT = Mix(P.Pvt, P.Vt > 0 ? P.Vt : (P.Pvt > 0 ? 1.0 : 0.0), Q); U.VaultH = P.Vh;
		if (P.Pvt > 0) U.Flags |= Vaulting; // still coming down until this step is drawn
		if (Hold && !Hold->Up) Locked = R.Lock;
		const UnitRow& O = Latest.U[static_cast<size_t>(Me)];
		for (PetRow& M : Shown.M) // your sea creatures keep up with you, not with the server's older picture of you
			if (M.By == Me && std::hypot(U.X - O.X, U.Y - O.Y) < 30 && std::hypot(M.X - O.X, M.Y - O.Y) < 2.5) { M.X += U.X - O.X; M.Y += U.Y - O.Y; }
	}
	bOwn = Me >= 0 && Shown.U[static_cast<size_t>(Me)].Is(Alive);
	// The camera sets off gently, sweeps after you and settles, all in about a third of a second.
	const double W = 17.0, E = std::exp(-W * Dt);
	const auto Settle = [&](double& X, double& Vel) { const double C = Vel + X * W; Vel = (Vel - C * W * Dt) * E; X = (X + C * Dt) * E; };
	Settle(Glide.X, GlideV.X); Settle(Glide.Y, GlideV.Y);
	return true;
}

// ---- Played on this computer ----
LocalGame::LocalGame(Client& InClient, const std::vector<Seat>& Roster, bool bInRoom, Random Rnd) : bRoom(bInRoom), C(InClient)
{
	Game.emplace(Roster, std::move(Rnd));
	if (bRoom) // you, and a dummy that cannot be killed
	{
		Game->Time = 0; Game->bTide = false;
		Game->Units[0].X = -4.5; Game->Units[0].Y = 4.5; Game->Units[1].X = 2.5; Game->Units[1].Y = -2.5; Game->Units[1].Hp = Game->Units[1].Max = 1e6;
	}
	C.Begin(Roster, 0, !bRoom);
}
void LocalGame::Advance(double Dt, double Now)
{
	Acc = std::min(Acc + Dt, 0.2);
	while (Acc >= kDt)
	{
		Acc -= kDt;
		const Input I = C.Step();
		Unit& Mine = Game->Units[0];
		Game->SetInput(Mine, I);
		const double X = Game->Units[1].X, Y = Game->Units[1].Y;
		Game->Step();
		if (bRoom) { for (Unit& U : Game->Units) U.Hp = U.Max; Game->Units[1].X = X; Game->Units[1].Y = Y; } // a landing Millwright cannot push it about
		Snapshot S = Game->Take();
		if (Mine.bAlive) S.Me = OwnOf(Mine);
		C.Take(S, C.Seq, Now);
	}
}
}
