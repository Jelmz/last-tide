#include "LtScreen.h"
#include "LtFighter.h"
#include "LtHands.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
namespace
{
	FLinearColor Hex(uint32 C, double A = 1) { FLinearColor L(FColor(C >> 16 & 255, C >> 8 & 255, C & 255)); L.A = A; return L; }
	const FLinearColor Bone = Hex(0xfff3df), Dim = Hex(0xb3abd0), Panel = Hex(0x0f0b22, .93), Line = Hex(0x4b4180), Ally = Hex(0x58a6ff), Foe = Hex(0xff5560), Brass = Hex(0xffc264);
	FLinearColor Fade(FLinearColor C, double A) { C.A *= A; return C; }
	FString Str(const char8_t* S) { return FString(UTF8_TO_TCHAR(reinterpret_cast<const char*>(S))); }
	FString Str(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
}

void SLtScreen::Construct(const FArguments&, ALtHands* InHands)
{
	Hands = InHands; const TCHAR* Files[3] = { TEXT("grenze-gotisch-latin-500-normal"), TEXT("alegreya-sans-latin-500-normal"), TEXT("alegreya-sans-latin-700-normal") };
	for (int32 I = 0; I < 3; I++) { TSharedRef<FStandaloneCompositeFont> F = MakeShared<FStandaloneCompositeFont>(); F->DefaultTypeface.AppendFont(TEXT("Regular"), FPaths::ProjectContentDir() / TEXT("Fonts") / Files[I] + TEXT(".ttf"), EFontHinting::Default, EFontLoadingPolicy::LazyLoad); Faces[I] = F; }
}

// ---- The pen ----
void SLtScreen::FPen::Fan(const TArray<FVector2D>& Q, const FLinearColor& C)
{
	if (Q.Num() < 3 || C.A <= .003) return;
	TArray<FSlateVertex> V; TArray<SlateIndex> I; V.Reserve(Q.Num()); const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform(); const FColor K = C.ToFColor(true);
	for (const FVector2D& A : Q) V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(A * Scale), FVector2f(.5f, .5f), K));
	for (int32 N = 2; N < Q.Num(); N++) { I.Add(0); I.Add(N - 1); I.Add(N); }
	FSlateDrawElement::MakeCustomVerts(Out, Layer++, White, V, I, nullptr, 0, 0);
}
void SLtScreen::FPen::Edge(double X, double Y, double W, double H, const FLinearColor& C, double T) { Rect(X - T / 2, Y - T / 2, W + T, T, C); Rect(X - T / 2, Y + H - T / 2, W + T, T, C); Rect(X - T / 2, Y, T, H, C); Rect(X + W - T / 2, Y, T, H, C); }
void SLtScreen::FPen::Lean(double X, double Y, double W, double H, const FLinearColor& C, double K) { if (W < .5 || H < .5) return; const double D = H * K; Fan({ { X + D, Y }, { X + W + D, Y }, { X + W, Y + H }, { X, Y + H } }, C); }
void SLtScreen::FPen::Disc(FVector2D M, double R, const FLinearColor& C, double Sq)
{
	const int32 N = FMath::Clamp(int32(R * 2.5), 12, 96); TArray<FVector2D> P; for (int32 I = 0; I < N; I++) { const double A = I * TWO_PI / N; P.Add(M + FVector2D(FMath::Cos(A) * R, FMath::Sin(A) * R * Sq)); } Fan(P, C);
}
void SLtScreen::FPen::Arc(FVector2D M, double R, const FLinearColor& C, double T, double Sq)
{
	const int32 N = 96; TArray<FVector2f> P; for (int32 I = 0; I <= N; I++) { const double A = I * TWO_PI / N; P.Add(FVector2f((M + FVector2D(FMath::Cos(A) * R, FMath::Sin(A) * R * Sq)) * Scale)); }
	FSlateDrawElement::MakeLines(Out, Layer++, Geo.ToPaintGeometry(), P, ESlateDrawEffect::None, C, true, float(T * Scale));
}
void SLtScreen::FPen::Bar(double X, double Y, double W, double H, double K, const FLinearColor& C, double Trail)
{
	K = FMath::Clamp(K, 0., 1.); Lean(X - 2, Y - 2, W + 4, H + 4, Hex(0x120c26, .9)); if (Trail > K + .004) Lean(X, Y, W * FMath::Min(1., Trail), H, Hex(0xffe6c4)); if (K <= .005) return;
	Lean(X, Y, W * K, H, FLinearColor(C.R * .55, C.G * .55, C.B * .55)); Lean(X + H * .16, Y, W * K, H * .5, FMath::Lerp(C, FLinearColor::White, .10f));
}
void SLtScreen::FPen::Text(EFace F, FVector2D P, const FString& T, double Size, FLinearColor C, int32 Align, double Border)
{
	if (C.A <= .01 || T.IsEmpty()) return;
	const int32 O = Border > 0 ? FMath::Max(1, FMath::RoundToInt(Border / 3.5 * Scale)) : 0; FSlateFontInfo Font(S.Faces[int(F)], float(Size * .75), TEXT("Regular"), FFontOutlineSettings(O, FLinearColor(0, 0, 0, .85 * C.A)));
	const TSharedRef<FSlateFontMeasure> M = FSlateApplication::Get().GetRenderer()->GetFontMeasureService(); FSlateFontInfo Bare = Font; Bare.OutlineSettings = FFontOutlineSettings();
	const FVector2D Full(M->Measure(T, Bare, 1)); const double Rise = M->GetMaxCharacterHeight(Bare, 1) + M->GetBaseline(Bare, 1); // from the top of the box down to the line the letters stand on
	FSlateDrawElement::MakeText(Out, Layer++, Geo.ToPaintGeometry(Full, FSlateLayoutTransform(float(Scale), FVector2D((P.X - Full.X * Align / 2) * Scale, (P.Y - Rise) * Scale))), T, Font, ESlateDrawEffect::None, C);
}
void SLtScreen::FPen::Icon(const FString& Id, double X, double Y, double Size, const FLinearColor& C)
{
	TSharedPtr<FSlateBrush>& B = S.Brushes.FindOrAdd(Id);
	if (!B) { const TObjectPtr<UTexture2D>* T = S.Hands->Icons.Find(Id); if (!T || !*T) return; B = MakeShared<FSlateBrush>(); B->SetResourceObject(*T); B->ImageSize = FVector2D(128, 128); B->DrawAs = ESlateBrushDrawType::Image; }
	FSlateDrawElement::MakeBox(Out, Layer++, Geo.ToPaintGeometry(FVector2D(Size, Size), FSlateLayoutTransform(float(Scale), FVector2D(X, Y) * Scale)), B.Get(), ESlateDrawEffect::None, C);
}

int32 SLtScreen::OnPaint(const FPaintArgs&, const FGeometry& Geo, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
	const ALtHands* H = Hands.Get(); if (!H || H->Game.Shown.U.empty()) return Layer;
	const FVector2D Size(Geo.GetLocalSize()); if (Size.Y < 10) return Layer;
	FPen P{ Geo, Out, Layer + 1, Size.Y / 1080, Size.X / Size.Y * 1080, *this, FSlateApplication::Get().GetRenderer()->GetResourceHandle(*FCoreStyle::Get().GetBrush("WhiteBrush")) };
	const double V = H->Veil; if (V > 0) P.Rect(0, 0, P.Wide, 1080, Hex(0x120a26, V * V * (3 - 2 * V)));
	Plates(P); Numbers(P); Top(P); Map(P); Notes(P); Skills(P); Target(P);
	if (H->BannerA > .01) P.Text(EFace::Title, { P.Wide / 2, 1080 * .27 }, H->Banner, 52, Fade(Bone, H->BannerA), 1, 14);
	if (H->bFps) P.Text(EFace::Bold, { 14, 1066 }, FString::Printf(TEXT("%d frames a second"), FMath::RoundToInt(H->Fps)), 16, Bone);
	if (H->bMenu) Menu(P);
	return P.Layer;
}
FLinearColor SLtScreen::Of(int32 I) const { const Client& C = Hands->Game; return I == C.Me ? Bone : C.TeamOf(C.Roster[I].Team) ? Foe : Ally; }
FLinearColor SLtScreen::NameOf(int32 I) const { const Client& C = Hands->Game; return I == C.Me ? Bone : C.TeamOf(C.Roster[I].Team) ? Hex(0xffa0a4) : Hex(0xa8d2ff); }

void SLtScreen::Plates(FPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& C = H->Game; const View& V = C.Shown;
	auto Soft = [&](int32 K, double D) { const FVector2D* S = H->Soft.Find(K); return S ? *S : FVector2D(D, D); };
	const double Ease = 1 - FMath::Exp(-14 * FMath::Clamp(H->Now - LiftAt, 0., .1)); LiftAt = H->Now; TArray<FVector2D, TInlineAllocator<8>> Put;
	for (int32 N = 0; N < int32(V.U.size()); N++)
	{
		const int32 I = C.Me < 0 || C.Me >= int32(V.U.size()) ? N : N == 0 ? C.Me : N <= C.Me ? N - 1 : N; // yours first, so it never moves
		const ViewUnit& U = V.U[I]; if (!U.Is(Alive)) { Lifts.Remove(I); continue; }
		FVector2D A = H->Eye.Screen(LtLook::At(U.X, U.Y, 2.95 + (U.Is(Vaulting) ? FMath::Sin(U.VaultT * PI) * U.VaultH : 0))); if (A.X < -80 || A.X > P.Wide + 80 || A.Y < -40 || A.Y > 1140) continue;
		double Y = A.Y; for (int32 Pass = 0; Pass < 8; Pass++) { bool bMoved = false; for (const FVector2D& Q : Put) if (FMath::Abs(Q.X - A.X) < 84 && FMath::Abs(Q.Y - Y) < 27.9) { Y = Q.Y - 28; bMoved = true; } if (!bMoved) break; }
		double& Lift = Lifts.FindOrAdd(I, A.Y - Y); Lift += (A.Y - Y - Lift) * Ease; Put.Add({ A.X, Y }); A.Y -= Lift;
		const double W = I == C.Me ? 74 : 62; const FVector2D S = Soft(I, U.Hp / U.Max); P.Bar(A.X - W / 2, A.Y, W, 5, S.X, Of(I), S.Y); P.Text(EFace::Bold, { A.X, A.Y - 7 }, Str(C.Roster[I].Name), 16, NameOf(I), 1);
	}
	for (const PetRow& Q : V.M)
	{
		if (Q.Hp > .995 && H->Hover != 8 + Q.Id && C.Locked != 8 + Q.Id) continue;
		const FVector2D A = H->Eye.Screen(LtLook::At(Q.X, Q.Y, 5.1)); if (A.X < -80 || A.X > P.Wide + 80 || A.Y < -40 || A.Y > 1140) continue;
		const FVector2D S = Soft(100 + Q.Id, Q.Hp); P.Bar(A.X - 35, A.Y, 70, 4, S.X, Q.Team ? Foe : Ally, S.Y);
	}
}
void SLtScreen::Numbers(FPen& P) const
{
	const ALtHands* H = Hands.Get();
	for (const FLtNumber& N : H->Numbers)
	{
		const double K = (H->Now - N.T) / N.D; if (K < 0 || K >= 1) continue;
		P.Text(EFace::Title, H->Eye.Screen(N.W) + FVector2D(N.Off * (1 + K), -46 * (1 - FMath::Pow(1 - K, 2.5))), N.V, FMath::RoundToInt(N.Size * (1.35 - .35 * FMath::Min(1., K * 6))), Fade(N.C, 1 - K * K * K), 1, 7);
	}
}
void SLtScreen::Top(FPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const double C = P.Wide / 2;
	if (H->bRoom)
	{
		P.Fan({ { C - 190, 0 }, { C + 190, 0 }, { C + 166, 72 }, { C - 166, 72 } }, Panel); P.Rect(C - 166, 71, 332, 3, Brass); const FLtTally& T = H->Tally;
		if (!T.N) { P.Text(EFace::Title, { C, 34 }, TEXT("Hit the dummy"), 32, Bone, 1, 0); P.Text(EFace::Body, { C, 58 }, TEXT("It never dies. Esc to change fighter or leave"), 16, Dim, 1, 0); }
		else
		{
			P.Text(EFace::Title, { C, 34 }, FString::Printf(TEXT("%d a second"), FMath::RoundToInt(T.Sum / FMath::Max(1., T.Last - T.From))), 34, Bone, 1, 0);
			P.Text(EFace::Body, { C, 58 }, FString::Printf(TEXT("%d damage in %d hit%s. Hardest %d"), FMath::RoundToInt(T.Sum), T.N, T.N == 1 ? TEXT("") : TEXT("s"), FMath::RoundToInt(T.Best)), 16, Dim, 1, 0);
		}
		return;
	}
	for (int32 T = 0; T < 2; T++) for (int32 I = 0; I < WinAt; I++) { const FVector2D M(C + (T ? 100. + I * 18 : -100. - I * 18), 52); P.Disc(M, 6.5, FLinearColor(0, 0, 0, .85)); P.Disc(M, 4.5, I < H->Wins[T] ? (T ? Foe : Ally) : Hex(0x3b3368)); }
	const double K = G.Shown.K, V = K < Tide::Start ? FMath::Clamp(Tide::Start - K, 0., Tide::Start) : FMath::Max(0., Tide::End - K);
	P.Fan({ { C - 90, 0 }, { C + 90, 0 }, { C + 66, 68 }, { C - 66, 68 } }, Panel); P.Rect(C - 66, 67, 132, 3, Brass);
	P.Text(EFace::Title, { C, 36 }, FString::Printf(TEXT("%d:%02d"), int32(V) / 60, int32(V) % 60), 34, Bone, 1, 0); P.Text(EFace::Body, { C, 57 }, K < Tide::Start ? TEXT("until the tide") : K < Tide::End ? TEXT("tide rising") : TEXT("high tide"), 15, Dim, 1, 0);
	int32 N[2] = { 0, 0 };
	for (int32 I = 0; I < int32(G.Shown.U.size()); I++)
	{
		const int32 T = G.TeamOf(G.Roster[I].Team); const double X = T ? C + 96 + N[1] * 92 : C - 96 - (N[0] + 1) * 92; N[T]++; const ViewUnit& U = G.Shown.U[I]; const bool bLives = U.Is(Alive);
		P.Rect(X, 0, 88, 40, Panel); P.Rect(X, 38, 88, 2, bLives ? Of(I) : Line); P.Text(EFace::Bold, { X + 44, 18 }, Str(G.Roster[I].Name).Left(10), 15, bLives ? Of(I) : Hex(0x7d759f), 1, 0);
		if (bLives) { const FVector2D* S = H->Soft.Find(I); P.Bar(X + 6, 28, 76, 5, S ? S->X : 1, Of(I), S ? S->Y : 1); } else P.Text(EFace::Body, { X + 44, 34 }, TEXT("dead"), 13, Foe, 1, 0);
	}
}
void SLtScreen::Notes(FPen& P) const
{
	const ALtHands* H = Hands.Get();
	for (const FLtNote& F : H->Feed) { const double A = H->Now - F.T, Fresh = FMath::Clamp(A / .18, 0., 1.); P.Text(EFace::Bold, { P.Wide - 16 + 30 * (1 - Fresh) * (1 - Fresh), F.Y }, F.M, 17, Fade(F.C, FMath::Clamp(7 - A, 0., 1.) * Fresh), 2); }
}
void SLtScreen::Skills(FPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; if (G.Me < 0) return;
	const ViewUnit& U = G.Shown.U[G.Me]; const ClassDef& D = Classes[int(G.Roster[G.Me].C)]; const bool bOwn = G.bOwn; const double S = 74, Gap = 12, W = D.Skills * S + (D.Skills - 1) * Gap, X0 = (P.Wide - W) / 2, Y = 1080 - S - 34;
	const FVector2D* Q = H->Soft.Find(G.Me); P.Bar(X0, Y - 50, W, 17, Q ? Q->X : 1, Hex(0xe2385a), Q ? Q->Y : 1); P.Text(EFace::Bold, { P.Wide / 2, Y - 36 }, bOwn ? FString::FromInt(int32(U.Hp)) : FString(TEXT("You are down. Click to follow another crewmate")), 15, FLinearColor::White, 1, 4);
	static const TCHAR* Names[5] = { TEXT("Q"), TEXT("W"), TEXT("E"), TEXT("R"), TEXT("A") };
	for (int32 I = 0; I < D.Skills; I++)
	{
		const SkillDef& K = D.S[I]; const double X = X0 + I * (S + Gap); const bool L = G.Use.Left == I, R = G.Use.Right == I; const FString Id(SkillIds[int(K.Id)]);
		P.Rect(X, Y, S, S, Hex(0x171132)); P.Icon(Id, X + 2, Y + 2, S - 4, bOwn ? FLinearColor::White : FLinearColor(.1, .1, .1));
		const double Cd = U.Cd[I]; if (K.Cd > 0 && Cd > 0) { P.Rect(X, Y, S, S * FMath::Min(1., Cd / K.Cd), FLinearColor(0, 0, 0, .72)); P.Text(EFace::Title, { X + S / 2, Y + S / 2 + 12 }, FString::FromInt(FMath::CeilToInt(Cd)), 34, Bone, 1); }
		const FLtPulse& B = H->Pulse[I]; const double J = 1 - (H->Now - B.T) / B.For; if (J > 0 && J <= 1) P.Rect(X, Y, S, S, Fade(B.C, .5 * J * J));
		const FLinearColor Edge = R ? Brass : L ? Hex(0x9fdcff) : Line; P.Edge(X, Y, S, S, Edge, R || L ? 3 : 1.5);
		FString Mark; FLinearColor Hot = Bone;
		if (K.Id == Skill::Storm) { if (U.Storm > 0) Mark = FString::Printf(TEXT("%ds"), int32(U.Storm)); if (bOwn && U.Storm < 5) { Hot = Hex(0xff5b62); P.Edge(X - 2, Y - 2, S + 4, S + 4, FLinearColor(1, .05, .03, .55 + .45 * FMath::Sin(H->Now * 8)), 3); } }
		else if (K.Id == Skill::Lamp) { int32 N = 0; for (const LampRow& A : G.Shown.L) N += A.By == G.Me; Mark = FString::Printf(TEXT("%d/5"), N); }
		else if (K.Id == Skill::Levi) for (const PetRow& A : G.Shown.M) if (A.By == G.Me) Mark = FString::Printf(TEXT("%d%%"), FMath::RoundToInt(A.Hp * 100));
		if (!Mark.IsEmpty()) P.Text(EFace::Bold, { X + S - 6, Y + S - 8 }, Mark, 17, Hot, 2);
		if (R || L) P.Text(EFace::Bold, { X + S / 2, Y - 9 }, L && R ? TEXT("Both") : R ? TEXT("Right") : TEXT("Left"), 15, Edge, 1);
		P.Text(EFace::Bold, { X + 6, Y + 19 }, Names[I], 16, Hex(0xffe09a)); P.Text(EFace::Body, { X + S / 2, Y + S + 18 }, Str(K.Name), 15, bOwn ? Bone : Dim, 1);
	}
}
void SLtScreen::Target(FPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const int32 I = G.Locked >= 0 ? G.Locked : H->Hover; if (I < 0) return; FString T; double K = 0;
	if (I < 8 && I < int32(G.Roster.size())) { if (H->bRoom) { T = Str(G.Roster[I].Name); K = 1; } else { T = Str(G.Roster[I].Name) + TEXT(", ") + Str(Classes[int(G.Roster[I].C)].Name); K = G.Shown.U[I].Hp / G.Shown.U[I].Max; } }
	else for (const PetRow& Q : G.Shown.M) if (Q.Id == I - 8) { T = Str(G.Roster[Q.By].Name) + TEXT("\u2019s Leviathan"); K = Q.Hp; }
	if (T.IsEmpty()) return;
	const double C = P.Wide / 2, Y = H->bRoom ? 116 : 92; P.Bar(C - 150, Y, 300, 10, K, Foe); P.Text(EFace::Bold, { C, Y - 6 }, (G.Locked >= 0 ? TEXT("Locked: ") : TEXT("")) + T, 18, G.Locked >= 0 ? Hex(0xffd9a0) : Bone, 1);
}
// Everyone, all the time, with names. Turned the same way as your view.
void SLtScreen::Map(FPen& P) const
{
	const ALtHands* H = Hands.Get(); const Client& G = H->Game; const double W = 330, Hi = 250, K = (W / 2 - 6) / Arena, Sq = .68; const FVector2D O(P.Wide - W - 14, 14), M = O + FVector2D(W / 2, Hi / 2 + 8);
	auto At = [&](double X, double Y) { return M + FVector2D((X - Y) * .7071, (X + Y) * .7071 * Sq) * K; };
	const double R = H->bRoom ? Arena : TideRadius(G.Shown.K); P.Disc(M, Arena * K + 3, Hex(0x0d0d2b, .92), Sq); P.Disc(M, R * K, Hex(0x2f3a5c), Sq); P.Arc(M, R * K, Hex(0x9fe0f0), 2, Sq); if (R > Tide::Min + 1) P.Arc(M, Tide::Min * K, Fade(Brass, .5), 1, Sq);
	for (const Solid& Q : Solids)
	{
		if (Q.Kind == SolidKind::Tree) { P.Disc(At(Q.X, Q.Y), 1.5, Hex(0xe0647a)); continue; } if (Q.R > 0) { P.Disc(At(Q.X, Q.Y), Q.R * K * 1.1, Hex(0xa99fd0)); continue; }
		TArray<FVector2D> V; for (const FVector2D& C : { FVector2D(-1, -1), FVector2D(1, -1), FVector2D(1, 1), FVector2D(-1, 1) }) { const double A = C.X * Q.Hw, B = C.Y * Q.Hh; V.Add(At(Q.X + A * Q.Cos - B * Q.Sin, Q.Y + A * Q.Sin + B * Q.Cos)); } P.Fan(V, Hex(0xa99fd0));
	}
	struct FSpot { int32 I; FVector2D P; double Y; }; TArray<FSpot> S;
	for (int32 I = 0; I < int32(G.Shown.U.size()); I++) if (G.Shown.U[I].Is(Alive)) { const FVector2D A = At(G.Shown.U[I].X, G.Shown.U[I].Y); S.Add({ I, A, A.Y - 8 }); }
	S.Sort([](const FSpot& A, const FSpot& B) { return A.P.Y > B.P.Y; });
	for (int32 N = 0; N < S.Num(); N++) { bool bAgain = true; for (int32 J = 0; bAgain && J < 9; J++) { bAgain = false; for (int32 Q = 0; Q < N; Q++) if (FMath::Abs(S[Q].P.X - S[N].P.X) < 54 && FMath::Abs(S[Q].Y - S[N].Y) < 13) { S[N].Y = S[Q].Y - 13; bAgain = true; } } } // where a crew is bunched up, stack the names
	for (const FSpot& Q : S) { const bool bMe = Q.I == G.Me; P.Disc(Q.P, bMe ? 6.5 : 5.5, FLinearColor::Black); P.Disc(Q.P, bMe ? 5 : 4, bMe ? FLinearColor::White : Of(Q.I)); }
	for (const FSpot& Q : S) P.Text(EFace::Bold, { FMath::Clamp(Q.P.X, O.X + 26, O.X + W - 26), FMath::Max(13., Q.Y) }, Str(G.Roster[Q.I].Name), 13, Q.I == G.Me ? FLinearColor::White : NameOf(Q.I), 1, 4);
}
void SLtScreen::Menu(FPen& P) const
{
	const ALtHands* H = Hands.Get(); P.Rect(0, 0, P.Wide, 1080, Hex(0x0d0a1e, .62)); const TArray<FString> Items = ALtHands::MenuItems(); const FBox2D A = ALtHands::MenuSpot(0, P.Wide), Z = ALtHands::MenuSpot(Items.Num() - 1, P.Wide);
	P.Rect(A.Min.X - 40, A.Min.Y - 110, A.GetSize().X + 80, Z.Max.Y - A.Min.Y + 150, Panel); P.Edge(A.Min.X - 40, A.Min.Y - 110, A.GetSize().X + 80, Z.Max.Y - A.Min.Y + 150, Brass, 2); P.Text(EFace::Title, { P.Wide / 2, A.Min.Y - 40 }, TEXT("Last Tide"), 60, Bone, 1, 0);
	for (int32 I = 0; I < Items.Num(); I++)
	{
		const FBox2D B = ALtHands::MenuSpot(I, P.Wide); const bool bOver = B.IsInside(H->Mouse), bMine = I >= 1 && I <= 4 && int(H->Mine) == I - 1; const FVector2D S = B.GetSize();
		P.Lean(B.Min.X - 2, B.Min.Y - 2, S.X + 4, S.Y + 4, bOver || bMine ? Brass : Line, .16); P.Lean(B.Min.X, B.Min.Y, S.X, S.Y, bOver ? Hex(0x38297a) : bMine ? Hex(0x5a2f7a) : Hex(0x1f1840), .16); P.Text(EFace::Bold, { B.Min.X + S.X / 2 + 4, B.Min.Y + S.Y / 2 + 8 }, Items[I], 23, bOver ? FLinearColor::White : Bone, 1, 0);
	}
}
