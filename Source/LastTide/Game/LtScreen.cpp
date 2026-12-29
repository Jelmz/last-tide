#include "LtScreen.h"
#include "LtFighter.h"
#include "LtHands.h"
#include "LtPrefs.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
using namespace LtInk;
namespace
{
	FString Str(const char8_t* S) { return FString(UTF8_TO_TCHAR(reinterpret_cast<const char*>(S))); }
	FString Str(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
}

void SLtScreen::Construct(const FArguments&, ALtHands* InHands) { Hands = InHands; FLtPen::Begin(&InHands->Icons); }
FReply SLtScreen::OnKeyDown(const FGeometry&, const FKeyEvent& E) // only while writing: up, down and Tab leave the box for the next button
{
	ALtHands* H = Hands.Get(); const FKey K = E.GetKey(); if (!H || !H->Menu || !H->Menu->Typing()) return FReply::Unhandled(); using N = FLtMenu::ENav;
	if (K == EKeys::Tab) H->Menu->Nav(E.IsShiftDown() ? N::Prev : N::Next); else if (K == EKeys::Up) H->Menu->Nav(N::Up); else if (K == EKeys::Down) H->Menu->Nav(N::Down); else return FReply::Unhandled(); return FReply::Handled();
}
FReply SLtScreen::OnKeyChar(const FGeometry&, const FCharacterEvent& E) { ALtHands* H = Hands.Get(); if (!H || !H->Menu || !H->Menu->Typing()) return FReply::Unhandled(); H->Menu->Type(E.GetCharacter()); return FReply::Handled(); }

int32 SLtScreen::OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const ALtHands* H = Hands.Get(); const FVector2D Size(Geo.GetLocalSize()); if (!H || !H->Menu || Size.Y < 10 || H->bFilm) return Layer;
	FLtPen P{ Geo, Out, Layer + 1, Size.Y / 1080, Size.X / Size.Y * 1080, FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")) };
	const bool bPlay = H->Stage == ELtStage::Play; const double V = H->Veil; if (V > 0) P.Rect(0, 0, P.Wide, 1080, Hex(0x120a26, V * V * (3 - 2 * V)));
	if (bPlay && !H->Game.Shown.U.empty())
	{
		// Every part grows out of its own edge of the screen. The crews and the map share the top, so there they stop where they would meet.
		const double K = FLtPrefs::Get().UiScale, Kt = FMath::Min(K, (P.Wide / 2 - 20) / 706); const FVector2D Mid(P.Wide / 2, 0), Corner(P.Wide, 0);
		P.Fall(0, 150 * K, Hex(0x03050e, .62), Hex(0x03050e, 0)); P.Fall(1080 - 230 * K, 230 * K, Hex(0x03050e, 0), Hex(0x03050e, .80));
		Plates(P); Numbers(P); P.Zoom(Kt, Mid); Top(P); P.Zoom(Kt, Corner); Map(P); Notes(P); P.Zoom(K, { P.Wide / 2, 1080 }); Skills(P); P.Zoom(Kt, Mid); Target(P); P.Zoom(K, { P.Wide / 2, 1080 * .27 });
		if (H->BannerA > .01) P.Text(ELtFace::Title, { P.Wide / 2, 1080 * .27 }, H->Banner, 52, Fade(Bone, H->BannerA), 1, 14);
		if (H->bFinished && H->NextAt > 0) P.Text(ELtFace::Body, { P.Wide / 2, 1080 * .27 + 38 }, FString::Printf(TEXT("%d \u2013 %d.  Next round in %d"), H->Wins[0], H->Wins[1], FMath::Max(0, FMath::CeilToInt(H->NextAt - H->Now))), 26, Bone, 1, 8);
		P.Zoom();
	}
	H->Menu->Paint(P);
	P.Zoom(FLtPrefs::Get().UiScale, { 0, 1080 }); if (FLtPrefs::Get().bFps) P.Text(ELtFace::Bold, { 14, 1066 }, FString::Printf(TEXT("%d frames a second"), FMath::RoundToInt(H->Fps)), 16, Bone);
	return P.Layer;
}
FLinearColor SLtScreen::Of(int32 I) const { const Client& C = Hands->Game; return I == C.Me ? Mine : C.TeamOf(C.Roster[I].Team) ? Hex(0xff4632) : Hex(0x2f86ff); }
FLinearColor SLtScreen::NameOf(int32 I) const { const Client& C = Hands->Game; return I == C.Me ? MyName : C.TeamOf(C.Roster[I].Team) ? FoeName : AllyName; }

void SLtScreen::Plates(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& C = H->Game; const View& V = C.Shown; const double Big = FLtPrefs::Get().UiScale;
	auto Soft = [&](int32 K, double D) { const FVector2D* S = H->Soft.Find(K); return S ? *S : FVector2D(D, D); };
	const double Ease = 1 - FMath::Exp(-14 * FMath::Clamp(H->Now - LiftAt, 0., .1)); LiftAt = H->Now; TArray<FVector2D, TInlineAllocator<8>> Put;
	for (int32 N = 0; N < int32(V.U.size()); N++)
	{
		const int32 I = C.Me < 0 || C.Me >= int32(V.U.size()) ? N : N == 0 ? C.Me : N <= C.Me ? N - 1 : N; // yours first, so it never moves
		const ViewUnit& U = V.U[I]; if (!U.Is(Alive)) { Lifts.Remove(I); continue; }
		FVector2D A = H->Eye.Screen(LtLook::At(U.X, U.Y, 2.95 + (U.Is(Vaulting) ? FMath::Sin(U.VaultT * PI) * U.VaultH : 0))); if (A.X < -80 || A.X > P.Wide + 80 || A.Y < -40 || A.Y > 1140) continue;
		double Y = A.Y; for (int32 Pass = 0; Pass < 8; Pass++) { bool bMoved = false; for (const FVector2D& Q : Put) if (FMath::Abs(Q.X - A.X) < 104 * Big && FMath::Abs(Q.Y - Y) < 30.9 * Big) { Y = Q.Y - 31 * Big; bMoved = true; } if (!bMoved) break; }
		double& Lift = Lifts.FindOrAdd(I, A.Y - Y); Lift += (A.Y - Y - Lift) * Ease; Put.Add({ A.X, Y }); A.Y -= Lift; P.Zoom(Big, A);
		const double W = I == C.Me ? 100 : 84; const FVector2D S = Soft(I, U.Hp / U.Max); P.Bar(A.X - W / 2, A.Y - 2, W, I == C.Me ? 10 : 8, S.X, Of(I), S.Y); P.Text(ELtFace::Bold, { A.X, A.Y - 9 }, Str(C.Roster[I].Name), 17, NameOf(I), 1);
	}
	for (const PetRow& Q : V.M)
	{
		if (Q.Hp > .995 && H->Hover != 8 + Q.Id && C.Locked != 8 + Q.Id) continue;
		const FVector2D A = H->Eye.Screen(LtLook::At(Q.X, Q.Y, 5.1)); if (A.X < -80 || A.X > P.Wide + 80 || A.Y < -40 || A.Y > 1140) continue;
		const FVector2D S = Soft(100 + Q.Id, Q.Hp); P.Zoom(Big, A); P.Bar(A.X - 40, A.Y, 80, 7, S.X, Q.Team ? Foe : Ally, S.Y);
	}
	P.Zoom();
}
void SLtScreen::Numbers(FLtPen& P) const
{
	const ALtHands* H = Hands.Get();
	for (const FLtNumber& N : H->Numbers)
	{
		const double K = (H->Now - N.T) / N.D; if (K < 0 || K >= 1) continue;
		const FVector2D At = H->Eye.Screen(N.W); P.Zoom(FLtPrefs::Get().UiScale, At); P.Text(ELtFace::Title, At + FVector2D(N.Off * (1 + K), -46 * (1 - FMath::Pow(1 - K, 2.5))), N.V, FMath::RoundToInt(N.Size * (1.35 - .35 * FMath::Min(1., K * 6))), Fade(N.C, 1 - K * K * K), 1, 11, Hex(0x0a0512, .95));
	}
	P.Zoom();
}
void SLtScreen::Top(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const double C = P.Wide / 2;
	auto Shield = [&](double W) // the hanging shield the time is on
	{
		const double I = W - 22; P.Fan({ { C - W, -6 }, { C + W, -6 }, { C + I, 74 }, { C, 92 }, { C - I, 74 } }, Panel); P.Path({ { C - W, -6 }, { C - I, 74 }, { C, 92 }, { C + I, 74 }, { C + W, -6 } }, Ink, 6);
		P.Path({ { C - W + 4, -6 }, { C - I + 4, 71 }, { C, 87 }, { C + I - 4, 71 }, { C + W - 4, -6 } }, Hex(0xc99a54), 2.6); P.Path({ { C - W + 15, -6 }, { C - I + 11, 64 }, { C, 78.5 }, { C + I - 11, 64 }, { C + W - 15, -6 } }, Hex(0x7a5a34), 1.2); P.Gem({ C, 90 }, 8, Gold);
	};
	if (H->bRoom)
	{
		Shield(200); const FLtTally& T = H->Tally;
		if (!T.N) { P.Text(ELtFace::Title, { C, 36 }, TEXT("Hit the dummy"), 34, Bone, 1, 0); P.Text(ELtFace::Body, { C, 59 }, TEXT("It never dies. Esc to change fighter or leave"), 16, Dim, 1, 0); }
		else
		{
			P.Text(ELtFace::Title, { C, 36 }, FString::Printf(TEXT("%d a second"), FMath::RoundToInt(T.Sum / FMath::Max(1., T.Last - T.From))), 36, Bone, 1, 0);
			P.Text(ELtFace::Body, { C, 59 }, FString::Printf(TEXT("%d damage in %d hit%s. Hardest %d"), FMath::RoundToInt(T.Sum), T.N, T.N == 1 ? TEXT("") : TEXT("s"), FMath::RoundToInt(T.Best)), 16, Dim, 1, 0);
		}
		return;
	}
	Shield(120); const double K = G.Shown.K, V = K < Tide::Start ? FMath::Clamp(Tide::Start - K, 0., Tide::Start) : FMath::Max(0., Tide::End - K);
	P.Text(ELtFace::Title, { C, 47 }, FString::Printf(TEXT("%d:%02d"), int32(V) / 60, int32(V) % 60), 50, Hex(0xffe9c4), 1, 3); P.Text(ELtFace::Body, { C, 67 }, K < Tide::Start ? TEXT("until the tide") : K < Tide::End ? TEXT("tide rising") : TEXT("high tide"), 16, Dim, 1, 0);
	for (int32 T = 0; T < 2; T++) for (int32 I = 0; I < H->Goal; I++) { const double X = 27 + I * 21; P.Gem({ C + (T ? X : -X), 108 - X * .18 }, 7, I < H->Wins[T] ? (T ? Hex(0xff4f3a) : Hex(0x3f97ff)) : Hex(0x080a16)); }
	int32 N[2] = { 0, 0 };
	for (int32 I = 0; I < int32(G.Shown.U.size()); I++)
	{
		const int32 T = G.TeamOf(G.Roster[I].Team); const double X = T ? C + 128 + N[1] * 74 : C - 128 - 64 - N[0] * 74, Y = 8; N[T]++; const ViewUnit& U = G.Shown.U[I]; const bool bLives = U.Is(Alive); const double Br = bLives ? 1 : .10;
		const TArray<FVector2D> R = { { X + 10, Y }, { X + 64, Y }, { X + 54, Y + 54 }, { X, Y + 54 } }; P.Picture(FString(TEXT("card_")) + ClsIds[int(G.Roster[I].C)], R, { X + 32, Y + 30 }, 72, FLinearColor(Br, Br, Br)); P.Ringed(R, bLives ? (I == G.Me ? Gold : Brass) : Line, I == G.Me ? 2.2 : 1.6);
		if (bLives) { const FVector2D* S = H->Soft.Find(I); P.Bar(X + 2, Y + 61, 56, 6, S ? S->X : 1, Of(I), S ? S->Y : 1); } P.Text(ELtFace::Bold, { X + 30, Y + (bLives ? 85 : 72) }, bLives ? Str(G.Roster[I].Name).Left(9) : FString(TEXT("dead")), 14, bLives ? NameOf(I) : Hex(0x8d8474), 1, 4);
	}
}
void SLtScreen::Notes(FLtPen& P) const
{
	const ALtHands* H = Hands.Get();
	for (const FLtNote& F : H->Feed) { const double A = H->Now - F.T, Fresh = FMath::Clamp(A / .18, 0., 1.); P.Text(ELtFace::Bold, { P.Wide - 16 + 30 * (1 - Fresh) * (1 - Fresh), F.Y }, F.M, 17, Fade(F.C, FMath::Clamp(7 - A, 0., 1.) * Fresh), 2); }
}
void SLtScreen::Skills(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; if (G.Me < 0) return;
	const ViewUnit& U = G.Shown.U[G.Me]; const ClassDef& D = Classes[int(G.Roster[G.Me].C)]; const bool bOwn = G.bOwn; const double S = 104, Gap = 20, W = D.Skills * S + (D.Skills - 1) * Gap, X0 = (P.Wide - W) / 2, Y = 919, C = P.Wide / 2;
	{ // your own health, between two cut stones
		const FVector2D* Q = H->Soft.Find(G.Me); const double Hp = Q ? Q->X : 1, Was = Q ? Q->Y : 1, Hw = 280, T = 852, F = T + 30; const FLinearColor Low = Hp < .25 ? FLinearColor(1, .05, .03, .35 + .3 * FMath::Sin(H->Now * 7)) : FLinearColor(0, 0, 0, 0); const TArray<FVector2D> R = { { C - Hw + 14, T }, { C + Hw - 14, T }, { C + Hw, T + 15 }, { C + Hw - 14, F }, { C - Hw + 14, F }, { C - Hw, T + 15 } };
		if (Low.A > 0) for (int32 I = 3; I > 0; I--) P.Path(R, Fade(Low, .4), 6 + I * 6, true); P.Fan(R, Hex(0x1c0a16)); auto Band = [&](double A, double B, double K, const FLinearColor& Z) { const double X1 = C - Hw + 2 * Hw * FMath::Clamp(K, 0., 1.); if (X1 < C - Hw + 1) return; P.Clip(C - Hw, T + A, X1 - C + Hw, B - A); P.Fan(R, Z); P.Unclip(); };
		if (Was > Hp + .002) Band(0, 30, Was, Hex(0xffe6c4)); Band(0, 12, Hp, Hex(0xff5a5a)); Band(12, 21, Hp, Hex(0xc21d38)); Band(21, 30, Hp, Hex(0x7a0c26)); P.Ringed(R, Brass, 2); P.Gem({ C - Hw - 2, T + 15 }, 10, Hex(0xe2385a)); P.Gem({ C + Hw + 2, T + 15 }, 10, Hex(0xe2385a));
		P.Text(ELtFace::Bold, { C, T + 21.5 }, bOwn ? FString::Printf(TEXT("%d / %d"), int32(U.Hp), int32(U.Max)) : FString(TEXT("You are down. Click to follow another crewmate")), 19, FLinearColor::White, 1, 4);
	}
	static const TCHAR* Names[5] = { TEXT("r0"), TEXT("r1"), TEXT("r2"), TEXT("r3"), TEXT("r4") }; static const FVector2D Cut[10] = { { .50, .02 }, { .74, .10 }, { .97, .27 }, { .97, .74 }, { .74, .90 }, { .50, .98 }, { .26, .90 }, { .03, .74 }, { .03, .27 }, { .26, .10 } };
	auto Chip = [&](double X, double Yy, const FString& T, double Fs, const FLinearColor& Z, const FLinearColor& Rim) { const double Wd = FMath::Max(20., FLtPen::Long(ELtFace::Bold, T, Fs) + 6) / 2; const TArray<FVector2D> R = { { X - Wd, Yy - 12 }, { X + Wd, Yy - 12 }, { X + Wd + 9, Yy }, { X + Wd, Yy + 12 }, { X - Wd, Yy + 12 }, { X - Wd - 9, Yy } }; P.Fan(R, Hex(0x0a0b18)); P.Ringed(R, Rim, 1.6); P.Text(ELtFace::Bold, { X, Yy + Fs * .33 }, T, Fs, Z, 1, 0); };
	for (int32 I = 0; I < D.Skills; I++)
	{
		const SkillDef& K = D.S[I]; const double X = X0 + I * (S + Gap); const bool L = G.Use.Left == I, R = G.Use.Right == I; const FString Id(SkillIds[int(K.Id)]); TArray<FVector2D> Q; for (const FVector2D& V : Cut) Q.Add(FVector2D(X, Y) + V * S);
		const double Br = bOwn ? 1 : .12; P.Picture(Id, Q, { X + S / 2, Y + S / 2 }, S, FLinearColor(Br, Br, Br));
		const double Cd = U.Cd[I]; if (K.Cd > 0 && Cd > 0) { P.Clip(X, Y, S, S * FMath::Min(1., Cd / K.Cd)); P.Fan(Q, FLinearColor(0, 0, .01, .76)); P.Unclip(); P.Text(ELtFace::Title, { X + S / 2, Y + S / 2 + 14 }, FString::FromInt(FMath::CeilToInt(Cd)), 44, Bone, 1, 8); }
		const FLtPulse& B = H->Pulse[I]; const double J = 1 - (H->Now - B.T) / B.For; if (J > 0 && J <= 1) P.Fan(Q, Fade(B.C, .5 * J * J));
		const FLinearColor Edge = R ? Gold : L ? Hex(0xa8e4ff) : Brass; P.Ringed(Q, Edge, R || L ? 3.4 : 2.2, R || L ? 1 : 0); P.Gem({ X + S / 2, Y + 1 }, 5, Edge);
		FString Mark; FLinearColor Hot = Bone;
		if (K.Id == Skill::Storm) { if (U.Storm > 0) Mark = FString::Printf(TEXT("%ds"), int32(U.Storm)); if (bOwn && U.Storm < 5) { Hot = Hex(0xff6a52); P.Path(Q, FLinearColor(1, .05, .03, .55 + .45 * FMath::Sin(H->Now * 8)), 5, true); } }
		else if (K.Id == Skill::Lamp) { int32 N = 0; for (const LampRow& A : G.Shown.L) N += A.By == G.Me; Mark = FString::Printf(TEXT("%d/5"), N); }
		else if (K.Id == Skill::Levi) for (const PetRow& A : G.Shown.M) if (A.By == G.Me) Mark = FString::Printf(TEXT("%d%%"), FMath::RoundToInt(A.Hp * 100));
		if (!Mark.IsEmpty()) P.Text(ELtFace::Bold, { X + S - 9, Y + S * .72 }, Mark, 19, Hot, 2, 6);
		{ const FString Cap = FLtPrefs::Called(FLtPrefs::Get().Keys.FindRef(Names[I])); double Fs = 17; while (Fs > 9 && FLtPen::Long(ELtFace::Bold, Cap, Fs) > S - 14) Fs--; Chip(X + S / 2, Y - 3, Cap, Fs, Hex(0xffe3a6), Edge); }
		if (R || L) Chip(X + S / 2, Y + S - 2, L && R ? TEXT("Both") : R ? TEXT("Right") : TEXT("Left"), 14, Edge, Edge);
		P.Text(ELtFace::Bold, { X + S / 2, Y + S + 30 }, Str(K.Name), 17, !bOwn ? Dim : R ? Hex(0xffd68a) : L ? Hex(0xb4e6ff) : Hex(0xe6dcc4), 1);
	}
}
void SLtScreen::Target(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const int32 I = G.Locked >= 0 ? G.Locked : H->Hover; if (I < 0) return; FString T; double K = 0;
	if (I < 8 && I < int32(G.Roster.size())) { if (H->bRoom) { T = Str(G.Roster[I].Name); K = 1; } else { T = Str(G.Roster[I].Name) + TEXT(", ") + Str(Classes[int(G.Roster[I].C)].Name); K = G.Shown.U[I].Hp / G.Shown.U[I].Max; } }
	else for (const PetRow& Q : G.Shown.M) if (Q.Id == I - 8) { T = Str(G.Roster[Q.By].Name) + TEXT("\u2019s Leviathan"); K = Q.Hp; }
	if (T.IsEmpty()) return;
	const double C = P.Wide / 2, Y = H->bRoom ? 136 : 146; P.Bar(C - 150, Y, 300, 11, K, Hex(0xff4632)); P.Text(ELtFace::Bold, { C, Y - 8 }, (G.Locked >= 0 ? TEXT("Locked: ") : TEXT("")) + T, 18, G.Locked >= 0 ? Hex(0xffd9a0) : Bone, 1);
}
// Everyone, all the time, with names. Turned the same way as your view.
void SLtScreen::Map(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const double W = 272, K = (W / 2 - 15) / Arena, Sq = 1; const FVector2D O(P.Wide - W - 20, 18), M = O + FVector2D(W / 2, W / 2);
	auto At = [&](double X, double Y) { return M + FVector2D((X - Y) * .7071, (X + Y) * .7071 * Sq) * K; };
	const double R = H->bRoom ? Arena : TideRadius(G.Shown.K); P.Disc(M, W / 2, Hex(0x04050c, .94)); P.Disc(M, W / 2 - 5, Hex(0x0a2036)); { TArray<FVector2D> Q; for (int32 I = 0; I < 90; I++) { const double A = I * TWO_PI / 90; Q.Add(M + FVector2D(FMath::Cos(A), FMath::Sin(A)) * K * (R - 1.6 + 1.6 * FMath::Sin(A * 7 + 1) * FMath::Sin(A * 11))); } P.Fan(Q, Hex(0x26323a)); P.Path(Q, Hex(0x5cc8c4), 1.8, true); }
	P.Disc(M, 13 * K, Hex(0x48505a)); P.Arc(M, 13 * K, Fade(Brass, .8), 1.2, 1); if (R > Tide::Min + 1) P.Arc(M, Tide::Min * K, Fade(Brass, .5), 1, Sq); P.Arc(M, W / 2 - 5, Hex(0xc99a54), 2.4, 1); P.Arc(M, W / 2 - 11, Hex(0x6e5230), 1, 1); for (int32 I = 0; I < 4; I++) P.Gem(M + FVector2D(I == 0 ? 1 : I == 1 ? -1 : 0, I == 2 ? 1 : I == 3 ? -1 : 0) * (W / 2 - 5), 5, Gold);
	for (const Solid& Q : Solids)
	{
		if (Q.Kind == SolidKind::Tree) { P.Disc(At(Q.X, Q.Y), 1.8, Hex(0xb8324a)); continue; } if (Q.R > 0) { P.Disc(At(Q.X, Q.Y), Q.R * K * 1.1, Hex(0x7c8c96)); continue; }
		TArray<FVector2D> V; for (const FVector2D& C : { FVector2D(-1, -1), FVector2D(1, -1), FVector2D(1, 1), FVector2D(-1, 1) }) { const double A = C.X * Q.Hw, B = C.Y * Q.Hh; V.Add(At(Q.X + A * Q.Cos - B * Q.Sin, Q.Y + A * Q.Sin + B * Q.Cos)); } P.Fan(V, Hex(0x7c8c96));
	}
	struct FSpot { int32 I; FVector2D P; double Y; }; TArray<FSpot> S;
	for (int32 I = 0; I < int32(G.Shown.U.size()); I++) if (G.Shown.U[I].Is(Alive)) { const FVector2D A = At(G.Shown.U[I].X, G.Shown.U[I].Y); S.Add({ I, A, A.Y - 8 }); }
	S.Sort([](const FSpot& A, const FSpot& B) { return A.P.Y > B.P.Y; });
	for (int32 N = 0; N < S.Num(); N++) { bool bAgain = true; for (int32 J = 0; bAgain && J < 9; J++) { bAgain = false; for (int32 Q = 0; Q < N; Q++) if (FMath::Abs(S[Q].P.X - S[N].P.X) < 54 && FMath::Abs(S[Q].Y - S[N].Y) < 13) { S[N].Y = S[Q].Y - 13; bAgain = true; } } } // where a crew is bunched up, stack the names
	for (const FSpot& Q : S) { const bool bMe = Q.I == G.Me; P.Disc(Q.P, bMe ? 7 : 6, Ink); P.Disc(Q.P, bMe ? 5 : 4.2, bMe ? Hex(0xffdf7a) : Of(Q.I)); }
	for (const FSpot& Q : S) P.Text(ELtFace::Bold, { FMath::Clamp(Q.P.X, O.X + 26, O.X + W - 26), FMath::Max(13., Q.Y) }, Str(G.Roster[Q.I].Name), 13, NameOf(Q.I), 1, 4);
}
