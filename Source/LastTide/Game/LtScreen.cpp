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
	TArray<FVector2D> Slab(double X, double Y, double W, double H, double K = .16) { const double D = H * K; return { { X + D, Y }, { X + W, Y }, { X + W - D, Y + H }, { X, Y + H } }; } // everything on the screen leans the same way
	// A mouse, with the button that casts this lit.
	void Mouse(FLtPen& P, FVector2D M, bool bLeft, bool bRight)
	{
		const auto Half = [&](double S, double G) { TArray<FVector2D> Q = { M + FVector2D(0, -11 - G) }; for (int32 I = 0; I <= 6; I++) { const double A = I * HALF_PI / 6; Q.Add(M + FVector2D(S * (FMath::Sin(A) * (8 + G)), -3 - FMath::Cos(A) * (8 + G))); } Q.Add(M + FVector2D(S * (8 + G), 0)); Q.Add(M + FVector2D(0, 0)); return Q; };
		const auto Foot = [&](double G) { TArray<FVector2D> Q = { M + FVector2D(-8 - G, 0), M + FVector2D(8 + G, 0) }; for (int32 I = 0; I <= 8; I++) { const double A = I * PI / 8; Q.Add(M + FVector2D(FMath::Cos(A) * (8 + G), 4 + FMath::Sin(A) * (8 + G))); } return Q; };
		P.Fan(Half(-1, 2.5), Ink); P.Fan(Half(1, 2.5), Ink); P.Fan(Foot(2.5), Ink); P.Fan(Half(-1, 0), bLeft ? Hex(0x8fdcff) : Hex(0x3a4258)); P.Fan(Half(1, 0), bRight ? Gold : Hex(0x3a4258)); P.Fan(Foot(0), Hex(0x5a6480)); P.Rect(M.X - .8, M.Y - 11, 1.6, 11, Ink); P.Rect(M.X - 8, M.Y - .8, 16, 1.6, Ink);
	}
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
	const ALtHands* H = Hands.Get(); const FVector2D Size(Geo.GetLocalSize()); if (!H || !H->Menu || Size.Y < 10 || H->bFilm || H->bBare) return Layer;
	FLtPen P{ Geo, Out, Layer + 1, Size.Y / 1080, Size.X / Size.Y * 1080, FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")) };
	const bool bPlay = H->Stage == ELtStage::Play; const double V = H->Veil; if (V > 0) P.Rect(0, 0, P.Wide, 1080, Hex(0x120a26, V * V * (3 - 2 * V)));
	if (bPlay && !H->Game.Shown.U.empty())
	{
		// Every part grows out of its own edge of the screen. The crews and the map share the top, so there they stop where they would meet.
		const double K = FLtPrefs::Get().UiScale, Kt = FMath::Min(K, (P.Wide / 2 - 20) / 706); const FVector2D Mid(P.Wide / 2, 0), Corner(P.Wide, 0);
		P.Fall(0, 150 * K, Hex(0x03050e, .62), Hex(0x03050e, 0)); P.Fall(1080 - 230 * K, 230 * K, Hex(0x03050e, 0), Hex(0x03050e, .80));
		Plates(P); Numbers(P); P.Zoom(Kt, Mid); Top(P); P.Zoom(Kt, Corner); Map(P); Notes(P); P.Zoom(K, { P.Wide / 2, 1080 }); Skills(P); P.Zoom(Kt, Mid); Target(P); P.Zoom(K, { P.Wide / 2, 1080 * .27 });
		const bool bNext = H->bFinished && H->NextAt > 0; const double A = FMath::Max(H->BannerA, bNext ? 1. : 0.), Bx = P.Wide / 2, By = 1080 * .27;
		if (A > .01)
		{
			const double Long = FMath::Max(300., FLtPen::Long(ELtFace::Title, H->Banner, 56) / 2 + 190), Top = By - 58, Hi = bNext ? 116 : 84; const FLinearColor Mid_ = Fade(Hex(0x05060f), .84 * A), None = Fade(Mid_, 0), Lit = Fade(Brass, .9 * A);
			P.Shade(Bx - Long, Top, Long * .6, Hi, None, Mid_); P.Rect(Bx - Long * .4, Top, Long * .8, Hi, Mid_); P.Shade(Bx + Long * .4, Top, Long * .6, Hi, Mid_, None); for (const double Y : { Top, Top + Hi - 1.6 }) { P.Shade(Bx - Long, Y, Long, 1.6, Fade(Lit, 0), Lit); P.Shade(Bx, Y, Long, 1.6, Lit, Fade(Lit, 0)); }
			P.Text(ELtFace::Title, { Bx, By }, H->Banner, 56, Fade(Bone, H->BannerA), 1, 0); if (bNext) P.Text(ELtFace::Body, { Bx, By + 36 }, FString::Printf(TEXT("%d \u2013 %d.  Next round in %d"), H->Wins[0], H->Wins[1], FMath::Max(0, FMath::CeilToInt32(H->NextAt - H->Now))), 24, Hex(0xd9cdb6), 1, 0);
		}
		P.Zoom();
	}
	H->Menu->Paint(P);
	P.Zoom(FLtPrefs::Get().UiScale, { 0, 1080 }); if (FLtPrefs::Get().bFps) P.Text(ELtFace::Bold, { 14, 1066 }, FString::Printf(TEXT("%d frames a second"), FMath::RoundToInt32(H->Fps)), 16, Bone);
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
		const FVector2D At = H->Eye.Screen(N.W); P.Zoom(FLtPrefs::Get().UiScale, At); P.Text(ELtFace::Title, At + FVector2D(N.Off * (1 + K), -46 * (1 - FMath::Pow(1 - K, 2.5))), N.V, FMath::RoundToInt32(N.Size * (1.35 - .35 * FMath::Min(1., K * 6))), Fade(N.C, 1 - K * K * K), 1, 11, Hex(0x0a0512, .95));
	}
	P.Zoom();
}
void SLtScreen::Top(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const double C = P.Wide / 2;
	auto Plaque = [&](double W, double Hi) { const double D = Hi * .30; P.Fan({ { C - W, 0 }, { C + W, 0 }, { C + W - D, Hi }, { C - W + D, Hi } }, Hex(0x070a15, .90)); P.Path({ { C - W, -4 }, { C - W + D, Hi }, { C + W - D, Hi }, { C + W, -4 } }, Hex(0x8a6a3c), 1.6); }; // what the time is on
	if (H->bRoom)
	{
		Plaque(196, 72); const FLtTally& T = H->Tally;
		if (!T.N) { P.Text(ELtFace::Title, { C, 38 }, TEXT("Hit the dummy"), 34, Bone, 1, 0); P.Text(ELtFace::Body, { C, 60 }, TEXT("It never dies. Esc to change fighter or leave"), 16, Hex(0xb9ae98), 1, 0); }
		else
		{
			P.Text(ELtFace::Title, { C, 38 }, FString::Printf(TEXT("%d a second"), FMath::RoundToInt32(T.Sum / FMath::Max(1., T.Last - T.From))), 36, Bone, 1, 0);
			P.Text(ELtFace::Body, { C, 60 }, FString::Printf(TEXT("%d damage in %d hit%s. Hardest %d"), FMath::RoundToInt32(T.Sum), T.N, T.N == 1 ? TEXT("") : TEXT("s"), FMath::RoundToInt32(T.Best)), 16, Hex(0xb9ae98), 1, 0);
		}
		return;
	}
	Plaque(116, 84); const double K = G.Shown.K, V = K < Tide::Start ? FMath::Clamp(Tide::Start - K, 0., Tide::Start) : FMath::Max(0., Tide::End - K); const bool bSoon = K < Tide::Start && V < 10;
	P.Text(ELtFace::Title, { C, 42 }, FString::Printf(TEXT("%d:%02d"), int32(V) / 60, int32(V) % 60), 46, bSoon ? Hex(0xff8a6a) : Hex(0xfff1dc), 1, 0); P.Text(ELtFace::Body, { C, 60 }, K < Tide::Start ? TEXT("until the tide") : K < Tide::End ? TEXT("tide rising") : TEXT("high tide"), 15, Hex(0xb9ae98), 1, 0);
	for (int32 T = 0; T < 2; T++) for (int32 I = 0; I < H->Goal; I++) { const double Step = FMath::Min(16., 80. / H->Goal), X = C + (T ? 6 + I * Step : -6 - (I + 1) * Step + 2); P.Fan(Slab(X, 69, Step - 2, 7, .35), I < H->Wins[T] ? (T ? Hex(0xff4f3a) : Hex(0x3f97ff)) : Hex(0xfff3df, .16)); } // rounds won
	int32 N[2] = { 0, 0 };
	for (int32 I = 0; I < int32(G.Shown.U.size()); I++)
	{
		const int32 T = G.TeamOf(G.Roster[I].Team); const double X = T ? C + 130 + N[1] * 74 : C - 130 - 64 - N[0] * 74, Y = 8; N[T]++; const ViewUnit& U = G.Shown.U[I]; const bool bLives = U.Is(Alive), bMe = I == G.Me; const double Br = bLives ? 1 : .07;
		const TArray<FVector2D> R = Slab(X, Y, 64, 54); P.Path(R, Ink, 5, true); P.Picture(FString(TEXT("card_")) + ClsIds[int(G.Roster[I].C)], R, { X + 32, Y + 30 }, 72, FLinearColor(Br, Br, Br)); P.Path(R, !bLives ? Hex(0x3a3d4c) : bMe ? Gold : Hex(0x8c6f42), bMe ? 2.4 : 1.5, true);
		if (bLives) { const FVector2D* S = H->Soft.Find(I); P.Bar(X + 1, Y + 60, 54, 5, S ? S->X : 1, Of(I), S ? S->Y : 1); } P.Text(bMe ? ELtFace::Bold : ELtFace::Body, { X + 28, Y + 82 }, Str(G.Roster[I].Name).Left(9), 14.5, bLives ? NameOf(I) : Hex(0x77727a), 1, 3);
	}
}
void SLtScreen::Notes(FLtPen& P) const
{
	const ALtHands* H = Hands.Get();
	for (const FLtNote& F : H->Feed) { const double A = H->Now - F.T, Fresh = FMath::Clamp(A / .18, 0., 1.); P.Text(ELtFace::Bold, { P.Wide - 16 + 30 * (1 - Fresh) * (1 - Fresh), F.Y }, F.M, 18, Fade(F.C, FMath::Clamp(7 - A, 0., 1.) * Fresh), 2); }
}
void SLtScreen::Skills(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; if (G.Me < 0) return;
	const ViewUnit& U = G.Shown.U[G.Me]; const ClassDef& D = Classes[int(G.Roster[G.Me].C)]; const bool bOwn = G.bOwn; const double S = 96, Tall = 88, Gap = 14, W = D.Skills * S + (D.Skills - 1) * Gap, X0 = (P.Wide - W) / 2, Y = 938, C = P.Wide / 2;
	{ // your own health
		const FVector2D* Q = H->Soft.Find(G.Me); const double Hp = Q ? Q->X : 1, Was = Q ? Q->Y : 1, Hw = 262, T = 886, Hi = 28, X = C - Hw; const TArray<FVector2D> R = Slab(X, T, Hw * 2, Hi, .32); const double Low = bOwn && Hp < .25 ? .35 + .3 * FMath::Sin(H->Now * 7) : 0;
		for (int32 I = 3; Low > 0 && I > 0; I--) P.Path(R, FLinearColor(1, .05, .03, Low * .4), 6 + I * 6, true); P.Path(R, Ink, 7, true); P.Fan(R, Hex(0x14101e));
		const auto Band = [&](double A, double B, double K, const FLinearColor& Z) { const double X1 = X + Hw * 2 * FMath::Clamp(K, 0., 1.), D0 = Hi * .32; if (X1 < X + D0 + 1) return; const auto At = [&](double E, double V) { return FVector2D(E + D0 * (1 - V), T + Hi * V); }; P.Fan({ At(X, A), At(X1 - D0, A), At(X1 - D0, B), At(X, B) }, Z); };
		if (Was > Hp + .002) Band(0, 1, Was, Hex(0xffe6c4)); Band(0, 1, Hp, Hex(0xc4203a)); Band(0, .34, Hp, Hex(0xe8434c)); Band(.80, 1, Hp, Hex(0x8e1230)); P.Path(R, Hex(0xa98350), 1.6, true);
		const FString Says = bOwn ? FString::Printf(TEXT("%d / %d"), int32(U.Hp), int32(U.Max)) : FString(TEXT("You are down. Click to follow another crewmate")); P.Text(ELtFace::Bold, { C, T + 20.5 }, Says, 19, FLinearColor::White, 1, 3);
	}
	static const TCHAR* Names[5] = { TEXT("r0"), TEXT("r1"), TEXT("r2"), TEXT("r3"), TEXT("r4") };
	for (int32 I = 0; I < D.Skills; I++)
	{
		const SkillDef& K = D.S[I]; const double X = X0 + I * (S + Gap); const bool L = G.Use.Left == I, R = G.Use.Right == I; const FString Id(SkillIds[int(K.Id)]); const TArray<FVector2D> Q = Slab(X, Y, S, Tall); const FLinearColor Edge = !bOwn ? Hex(0x3a3d4c) : R ? Gold : L ? Hex(0x8fdcff) : Hex(0x8c6f42);
		const double Br = bOwn ? 1 : .10; if ((R || L) && bOwn) for (int32 J = 3; J > 0; J--) P.Path(Q, Fade(Edge, .13), 4 + J * 5, true); P.Path(Q, Ink, 7, true); P.Picture(Id, Q, { X + S / 2, Y + Tall / 2 }, S, FLinearColor(Br, Br, Br));
		const double Cd = U.Cd[I]; if (K.Cd > 0 && Cd > 0) { P.Clip(X, Y, S, Tall * FMath::Min(1., Cd / K.Cd)); P.Fan(Q, FLinearColor(0, 0, .01, .78)); P.Unclip(); P.Text(ELtFace::Title, { X + S / 2, Y + Tall / 2 + 12 }, FString::FromInt(FMath::CeilToInt32(Cd)), 44, Bone, 1, 6); }
		const FLtPulse& B = H->Pulse[I]; const double J = 1 - (H->Now - B.T) / B.For; if (J > 0 && J <= 1) P.Fan(Q, Fade(B.C, .5 * J * J)); P.Path(Q, Edge, R || L ? 2.6 : 1.5, true);
		FString Mark; FLinearColor Hot = Bone;
		if (K.Id == Skill::Storm) { if (U.Storm > 0) Mark = FString::Printf(TEXT("%ds"), int32(U.Storm)); if (bOwn && U.Storm < 5) { Hot = Hex(0xff6a52); P.Path(Q, FLinearColor(1, .05, .03, .55 + .45 * FMath::Sin(H->Now * 8)), 5, true); } }
		else if (K.Id == Skill::Lamp) { int32 N = 0; for (const LampRow& A : G.Shown.L) N += A.By == G.Me; Mark = FString::Printf(TEXT("%d/5"), N); }
		else if (K.Id == Skill::Levi) for (const PetRow& A : G.Shown.M) if (A.By == G.Me) Mark = FString::Printf(TEXT("%d%%"), FMath::RoundToInt32(A.Hp * 100));
		if (!Mark.IsEmpty()) P.Text(ELtFace::Bold, { X + S - 8, Y + 24 }, Mark, 18, Hot, 2, 5); if ((R || L) && bOwn) Mouse(P, { X + 28, Y + 19 }, L, R);
		const FString Cap = FLtPrefs::Called(FLtPrefs::Get().Keys.FindRef(Names[I])); double Fs = 17; while (Fs > 9 && FLtPen::Long(ELtFace::Bold, Cap, Fs) > S - 26) Fs--; const double Cw = FMath::Max(27., FLtPen::Long(ELtFace::Bold, Cap, Fs) + 14), Cx = X + (S - Tall * .16 - Cw) / 2, Cy = Y + Tall - 14;
		P.Rect(Cx - 2, Cy - 2, Cw + 4, 28, Ink); P.Rect(Cx, Cy, Cw, 24, Hex(0x1a2036)); P.Text(ELtFace::Bold, { Cx + Cw / 2, Cy + 17.8 }, Cap, Fs, !bOwn ? Hex(0x77727a) : R || L ? Edge : Bone, 1, 0);
		P.Text(R || L ? ELtFace::Bold : ELtFace::Body, { X + (S - Tall * .16) / 2, Y + Tall + 33 }, Str(K.Name), 16.5, !bOwn ? Hex(0x77727a) : R ? Hex(0xffd68a) : L ? Hex(0xb4e6ff) : Hex(0xd9cdb6), 1, 3);
	}
}
void SLtScreen::Target(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const int32 I = G.Locked >= 0 ? G.Locked : H->Hover; if (I < 0) return; FString T; double K = 0;
	if (I < 8 && I < int32(G.Roster.size())) { if (H->bRoom) { T = Str(G.Roster[I].Name); K = 1; } else { T = Str(G.Roster[I].Name) + TEXT(", ") + Str(Classes[int(G.Roster[I].C)].Name); K = G.Shown.U[I].Hp / G.Shown.U[I].Max; } }
	else for (const PetRow& Q : G.Shown.M) if (Q.Id == I - 8) { T = Str(G.Roster[Q.By].Name) + TEXT("\u2019s Leviathan"); K = Q.Hp; }
	if (T.IsEmpty()) return;
	const double C = P.Wide / 2, Y = H->bRoom ? 116 : 128; P.Bar(C - 150, Y, 300, 11, K, Hex(0xff4632)); P.Text(ELtFace::Bold, { C, Y - 8 }, (G.Locked >= 0 ? TEXT("Locked: ") : TEXT("")) + T, 18, G.Locked >= 0 ? Hex(0xffd9a0) : Bone, 1);
}
// Everyone, all the time, with names. Turned the same way as your view.
void SLtScreen::Map(FLtPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const double W = 272, K = (W / 2 - 15) / Arena, Sq = 1; const FVector2D O(P.Wide - W - 20, 18), M = O + FVector2D(W / 2, W / 2);
	auto At = [&](double X, double Y) { return M + FVector2D((X - Y) * .7071, (X + Y) * .7071 * Sq) * K; };
	const double R = H->bRoom ? Arena : TideRadius(G.Shown.K); P.Disc(M, W / 2, Hex(0x04050c, .80)); P.Disc(M, W / 2 - 4, Hex(0x0a1c30, .96)); { TArray<FVector2D> Q; for (int32 I = 0; I < 90; I++) { const double A = I * TWO_PI / 90; Q.Add(M + FVector2D(FMath::Cos(A), FMath::Sin(A)) * K * (R - 1.6 + 1.6 * FMath::Sin(A * 7 + 1) * FMath::Sin(A * 11))); } P.Fan(Q, Hex(0x222c36)); P.Path(Q, Hex(0x5cc8c4), 1.6, true); }
	P.Disc(M, 13 * K, Hex(0x3a4350)); if (R > Tide::Min + 1) P.Arc(M, Tide::Min * K, Fade(Brass, .45), 1, Sq); P.Arc(M, W / 2 - 4, Hex(0xa98350), 1.8, 1);
	for (const Solid& Q : Solids)
	{
		if (Q.Kind == SolidKind::Tree) { P.Disc(At(Q.X, Q.Y), 1.8, Hex(0x94304a)); continue; } if (Q.R > 0) { P.Disc(At(Q.X, Q.Y), Q.R * K * 1.1, Hex(0x66747f)); continue; }
		TArray<FVector2D> V; for (const FVector2D& C : { FVector2D(-1, -1), FVector2D(1, -1), FVector2D(1, 1), FVector2D(-1, 1) }) { const double A = C.X * Q.Hw, B = C.Y * Q.Hh; V.Add(At(Q.X + A * Q.Cos - B * Q.Sin, Q.Y + A * Q.Sin + B * Q.Cos)); } P.Fan(V, Hex(0x66747f));
	}
	struct FSpot { int32 I; FVector2D P; double Y; }; TArray<FSpot> S;
	for (int32 I = 0; I < int32(G.Shown.U.size()); I++) if (G.Shown.U[I].Is(Alive)) { const FVector2D A = At(G.Shown.U[I].X, G.Shown.U[I].Y); S.Add({ I, A, A.Y - 8 }); }
	S.Sort([](const FSpot& A, const FSpot& B) { return A.P.Y > B.P.Y; });
	for (int32 N = 0; N < S.Num(); N++) { bool bAgain = true; for (int32 J = 0; bAgain && J < 9; J++) { bAgain = false; for (int32 Q = 0; Q < N; Q++) if (FMath::Abs(S[Q].P.X - S[N].P.X) < 54 && FMath::Abs(S[Q].Y - S[N].Y) < 13) { S[N].Y = S[Q].Y - 13; bAgain = true; } } } // where a crew is bunched up, stack the names
	for (const FSpot& Q : S) { const bool bMe = Q.I == G.Me; P.Disc(Q.P, bMe ? 7 : 6, Ink); P.Disc(Q.P, bMe ? 5 : 4.2, bMe ? Hex(0xffdf7a) : Of(Q.I)); }
	for (const FSpot& Q : S) if (Q.I != G.Me) P.Text(ELtFace::Bold, { FMath::Clamp(Q.P.X, O.X + 26, O.X + W - 26), FMath::Max(13., Q.Y) }, Str(G.Roster[Q.I].Name), 13, NameOf(Q.I), 1, 4);
}
