#include "LtPen.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/Paths.h"
#include "Rendering/SlateRenderer.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

namespace
{
	TSharedPtr<const FCompositeFont> Faces[3];
	TMap<FString, TSharedPtr<FSlateBrush>> Brushes;
	const TMap<FString, TObjectPtr<UTexture2D>>* Pictures = nullptr;
	FSlateFontInfo FontOf(ELtFace F, double Size, const FFontOutlineSettings& O = FFontOutlineSettings()) { return FSlateFontInfo(Faces[int(F)], float(Size * .75), TEXT("Regular"), O); }
	TSharedRef<FSlateFontMeasure> Ruler() { return FSlateApplication::Get().GetRenderer()->GetFontMeasureService(); }
}
using namespace LtInk;

void FLtPen::Begin(const TMap<FString, TObjectPtr<UTexture2D>>* Icons)
{
	Pictures = Icons; Brushes.Reset(); const TCHAR* Files[3] = { TEXT("grenze-gotisch-latin-500-normal"), TEXT("alegreya-sans-latin-500-normal"), TEXT("alegreya-sans-latin-700-normal") };
	for (int32 I = 0; I < 3; I++) { TSharedRef<FStandaloneCompositeFont> F = MakeShared<FStandaloneCompositeFont>(); F->DefaultTypeface.AppendFont(TEXT("Regular"), FPaths::ProjectContentDir() / TEXT("Fonts") / Files[I] + TEXT(".ttf"), EFontHinting::Default, EFontLoadingPolicy::LazyLoad); Faces[I] = F; }
}
void FLtPen::End() { Brushes.Reset(); Pictures = nullptr; for (auto& F : Faces) F.Reset(); }
TSharedPtr<FSlateBrush> FLtPen::Brush(const FString& Id)
{
	TSharedPtr<FSlateBrush>& B = Brushes.FindOrAdd(Id);
	if (!B) { const TObjectPtr<UTexture2D>* T = Pictures ? Pictures->Find(Id) : nullptr; if (!T || !*T) return nullptr; B = MakeShared<FSlateBrush>(); B->SetResourceObject(*T); B->ImageSize = FVector2D(128, 128); B->DrawAs = ESlateBrushDrawType::Image; }
	return B;
}

double FLtPen::Long(ELtFace F, const FString& T, double Size) { return Ruler()->Measure(T, FontOf(F, Size), 1).X; }
TArray<FString> FLtPen::Wrap(ELtFace F, const FString& T, double Size, double W)
{
	TArray<FString> Words, Lines; T.ParseIntoArray(Words, TEXT(" ")); FString L;
	for (const FString& Q : Words) { const FString Try = L.IsEmpty() ? Q : L + TEXT(" ") + Q; if (!L.IsEmpty() && Long(F, Try, Size) > W) { Lines.Add(L); L = Q; } else L = Try; }
	if (!L.IsEmpty()) Lines.Add(L); return Lines;
}

void FLtPen::Fan(const TArray<FVector2D>& Q, const FLinearColor& C)
{
	if (Q.Num() < 3 || C.A * A <= .003) return;
	TArray<FSlateVertex> V; TArray<SlateIndex> I; V.Reserve(Q.Num()); const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform(); const FColor K = Fade(C, A).ToFColor(true);
	for (const FVector2D& P : Q) V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(Real(P)), FVector2f(.5f, .5f), K));
	for (int32 N = 2; N < Q.Num(); N++) { I.Add(0); I.Add(N - 1); I.Add(N); }
	FSlateDrawElement::MakeCustomVerts(Out, Layer++, White, V, I, nullptr, 0, 0);
}
void FLtPen::Shade(double X, double Y, double W, double H, const FLinearColor& From, const FLinearColor& To)
{
	const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform(); TArray<FSlateVertex> V; const FColor K[2] = { Fade(From, A).ToFColor(true), Fade(To, A).ToFColor(true) };
	for (int32 I = 0; I < 4; I++) V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(Real(FVector2D(X + (I & 1) * W, Y + (I >> 1) * H) - Off)), FVector2f(.5f, .5f), K[I & 1]));
	FSlateDrawElement::MakeCustomVerts(Out, Layer++, White, V, { 0, 1, 2, 1, 3, 2 }, nullptr, 0, 0);
}
void FLtPen::Fall(double Y, double H, const FLinearColor& From, const FLinearColor& To)
{
	const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform(); TArray<FSlateVertex> V; const FColor K[2] = { Fade(From, A).ToFColor(true), Fade(To, A).ToFColor(true) };
	for (int32 I = 0; I < 4; I++) V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(FVector2D((I & 1) * Wide, Y + (I >> 1) * H) * Scale), FVector2f(.5f, .5f), K[I >> 1]));
	FSlateDrawElement::MakeCustomVerts(Out, Layer++, White, V, { 0, 1, 2, 1, 3, 2 }, nullptr, 0, 0);
}
void FLtPen::Gem(FVector2D M, double R, const FLinearColor& C) { Stud(M, R + 3, Ink); Stud(M, R + 1, Brass); Stud(M, R - 1, C); }
void FLtPen::Ringed(const TArray<FVector2D>& P, const FLinearColor& C, double T, double Glow)
{
	for (int32 I = 3; Glow > .01 && I > 0; I--) Path(P, Fade(C, .13 * Glow), T + I * 5, true);
	Path(P, Ink, T + 6, true); Path(P, C, T, true);
}
void FLtPen::Strip(double X, double Step, const TArray<double>& Top, const TArray<double>& Foot, const FLinearColor& C)
{
	if (Top.Num() < 2) return; const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform(); const FColor K = Fade(C, A).ToFColor(true); TArray<FSlateVertex> V; TArray<SlateIndex> I; V.Reserve(Top.Num() * 2); I.Reserve(Top.Num() * 6);
	for (int32 N = 0; N < Top.Num(); N++)
	{
		for (const double Y : { Top[N], Foot[N] }) V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(Real(FVector2D(X + N * Step, Y))), FVector2f(.5f, .5f), K));
		if (N) { const SlateIndex Q = N * 2; I.Append({ SlateIndex(Q - 2), Q, SlateIndex(Q - 1), Q, SlateIndex(Q + 1), SlateIndex(Q - 1) }); }
	}
	FSlateDrawElement::MakeCustomVerts(Out, Layer++, White, V, I, nullptr, 0, 0);
}
void FLtPen::Path(TArray<FVector2D> P, const FLinearColor& C, double T, bool bClosed)
{
	if (P.Num() < 2 || C.A * A <= .003) return; if (bClosed) { const FVector2D P0 = P[0], P1 = P[1]; P.Add(P0); P.Add(P0 + (P1 - P0) * .5); }
	TArray<FVector2f> Q; Q.Reserve(P.Num()); for (const FVector2D& S : P) Q.Add(FVector2f(Real(S)));
	FSlateDrawElement::MakeLines(Out, Layer++, Geo.ToPaintGeometry(), Q, ESlateDrawEffect::None, Fade(C, A), true, float(T * Scale * Z));
}
void FLtPen::Edge(double X, double Y, double W, double H, const FLinearColor& C, double T) { Rect(X - T / 2, Y - T / 2, W + T, T, C); Rect(X - T / 2, Y + H - T / 2, W + T, T, C); Rect(X - T / 2, Y, T, H, C); Rect(X + W - T / 2, Y, T, H, C); }
void FLtPen::Lean(double X, double Y, double W, double H, const FLinearColor& C, double K) { if (W < .5 || H < .5) return; const double D = H * K; Fan({ { X + D, Y }, { X + W + D, Y }, { X + W, Y + H }, { X, Y + H } }, C); }
void FLtPen::Disc(FVector2D M, double R, const FLinearColor& C, double Sq)
{
	const int32 N = FMath::Clamp(int32(R * 2.5), 12, 96); TArray<FVector2D> P; for (int32 I = 0; I < N; I++) { const double B = I * TWO_PI / N; P.Add(M + FVector2D(FMath::Cos(B) * R, FMath::Sin(B) * R * Sq)); } Fan(P, C);
}
void FLtPen::Arc(FVector2D M, double R, const FLinearColor& C, double T, double Sq)
{
	const int32 N = 96; TArray<FVector2D> P; for (int32 I = 0; I <= N; I++) { const double B = I * TWO_PI / N; P.Add(M + FVector2D(FMath::Cos(B) * R, FMath::Sin(B) * R * Sq)); } Path(P, C, T);
}
void FLtPen::Bar(double X, double Y, double W, double H, double K, const FLinearColor& C, double Trail)
{
	// Three flat tones, light over dark, like everything else that is painted. A blow just taken stays behind it in pale gold.
	constexpr double Sk = .32; const double D = H * Sk; K = FMath::Clamp(K, 0., 1.); auto Band = [&](double Top, double Foot, const FLinearColor& Q, double U) { Lean(X + (H - H * Foot) * Sk, Y + H * Top, W * U, H * (Foot - Top), Q, Sk); };
	Lean(X - 3, Y - 2.5, W + 6, H + 5, Ink, Sk); Path({ { X + D - 1, Y - 1 }, { X + W + D + 1, Y - 1 }, { X + W + 1, Y + H + 1 }, { X - 1, Y + H + 1 } }, Fade(Brass, .7), 1, true); Band(0, 1, Hex(0x140a14), 1); if (Trail > K + .004) Band(0, 1, Hex(0xfff1d0), FMath::Min(1., Trail)); if (K <= .005) return;
	Band(0, .38, FMath::Lerp(C, FLinearColor::White, .32f), K); Band(.38, .70, C, K); Band(.70, 1, FLinearColor(C.R * .34, C.G * .30, C.B * .42), K);
}
void FLtPen::Text(ELtFace F, FVector2D P, const FString& T, double Size, FLinearColor C, int32 Align, double Border, FLinearColor Ring)
{
	C.A *= A; if (C.A <= .01 || T.IsEmpty()) return; P = Real(P); Ring.A *= C.A; const double Big = Scale * Z;
	const int32 O = Border > 0 ? FMath::Max(1, FMath::RoundToInt32(Border / 3.5 * Big)) : 0; const FSlateFontInfo Font = FontOf(F, Size, FFontOutlineSettings(O, Ring)), Bare = FontOf(F, Size); const TSharedRef<FSlateFontMeasure> M = Ruler();
	const FVector2D Full(M->Measure(T, Bare, 1)); const double Rise = M->GetMaxCharacterHeight(Bare, 1) + M->GetBaseline(Bare, 1); // from the top of the box down to the line the letters stand on
	FSlateDrawElement::MakeText(Out, Layer++, Geo.ToPaintGeometry(Full, FSlateLayoutTransform(float(Big), FVector2D(P.X - Full.X * Align / 2 * Big, P.Y - Rise * Big))), T, Font, ESlateDrawEffect::None, C);
}
void FLtPen::Icon(const FString& Id, double X, double Y, double Size, const FLinearColor& C)
{
	if (const TSharedPtr<FSlateBrush> B = Brush(Id)) FSlateDrawElement::MakeBox(Out, Layer++, Geo.ToPaintGeometry(FVector2D(Size, Size), FSlateLayoutTransform(float(Scale * Z), Real(FVector2D(X, Y)))), B.Get(), ESlateDrawEffect::None, Fade(C, A));
}
void FLtPen::Picture(const FString& Id, const TArray<FVector2D>& P, FVector2D Middle, double Across, const FLinearColor& C, double Down)
{
	const TSharedPtr<FSlateBrush> B = Brush(Id); if (!B) return; const FSlateResourceHandle H = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*B); if (!H.IsValid()) return;
	TArray<FSlateVertex> V; TArray<SlateIndex> I; const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform(); const FColor K = Fade(C, A).ToFColor(true);
	for (const FVector2D& Q : P) V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(Real(Q)), FVector2f((Q - Middle) / FVector2D(Across, Down > 0 ? Down : Across) + FVector2D(.5, .5)), K));
	for (int32 N = 2; N < P.Num(); N++) { I.Add(0); I.Add(N - 1); I.Add(N); }
	FSlateDrawElement::MakeCustomVerts(Out, Layer++, H, V, I, nullptr, 0, 0);
}
void FLtPen::Flow(const FString& Id, FVector2D At, FVector2D Size, double Step, const TArray<double>& Top, const TArray<double>& Foot, const FLinearColor& C)
{
	const TSharedPtr<FSlateBrush> B = Brush(Id); if (!B || Top.Num() < 2) return; const FSlateResourceHandle H = FSlateApplication::Get().GetRenderer()->GetResourceHandle(*B); if (!H.IsValid()) return;
	TArray<FSlateVertex> V; TArray<SlateIndex> I; const FSlateRenderTransform& T = Geo.GetAccumulatedRenderTransform(); const FColor K = Fade(C, A).ToFColor(true);
	for (int32 N = 0; N < Top.Num(); N++)
	{
		for (const double Y : { Top[N], Foot[N] }) { const FVector2D Q(FMath::Min(N * Step, Size.X), FMath::Clamp(Y, 0., Size.Y)); V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, FVector2f(Real(At + Q)), FVector2f(Q / Size), K)); }
		if (N) { const SlateIndex Q = N * 2; I.Append({ SlateIndex(Q - 2), Q, SlateIndex(Q - 1), Q, SlateIndex(Q + 1), SlateIndex(Q - 1) }); }
	}
	FSlateDrawElement::MakeCustomVerts(Out, Layer++, H, V, I, nullptr, 0, 0);
}
void FLtPen::Clip(double X, double Y, double W, double H) { Out.PushClip(FSlateClippingZone(Geo.ToPaintGeometry(FVector2D(W, H) * Scale * Z, FSlateLayoutTransform(Real(FVector2D(X, Y) - Off))))); }
void FLtPen::Unclip() { Out.PopClip(); }
