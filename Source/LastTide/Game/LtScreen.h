// Everything drawn over a match: names, health, damage numbers, skills, the island map, and the small menu behind Esc.
// All of it is laid out in a picture 1080 high and scaled to the real screen.
#pragma once
#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Fonts/SlateFontInfo.h"
#include "Widgets/SLeafWidget.h"

class ALtHands;

class SLtScreen : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SLtScreen) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& Args, ALtHands* InHands);
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(100, 100); }

private:
	enum class EFace : uint8 { Title, Body, Bold };
	struct FPen
	{
		const FGeometry& Geo; FSlateWindowElementList& Out; int32 Layer; double Scale, Wide; const SLtScreen& S; FSlateResourceHandle White;
		void Fan(const TArray<FVector2D>& P, const FLinearColor& C);
		void Rect(double X, double Y, double W, double H, const FLinearColor& C) { Fan({ { X, Y }, { X + W, Y }, { X + W, Y + H }, { X, Y + H } }, C); }
		void Edge(double X, double Y, double W, double H, const FLinearColor& C, double T);
		void Lean(double X, double Y, double W, double H, const FLinearColor& C, double K = .32);
		void Disc(FVector2D M, double R, const FLinearColor& C, double Sq = 1);
		void Arc(FVector2D M, double R, const FLinearColor& C, double T, double Sq);
		void Bar(double X, double Y, double W, double H, double K, const FLinearColor& C, double Trail = 0);
		void Text(EFace F, FVector2D P, const FString& T, double Size, FLinearColor C, int32 Align = 0, double Edge = 5);
		void Icon(const FString& Id, double X, double Y, double Size, const FLinearColor& C);
	};
	void Plates(FPen& P) const; void Numbers(FPen& P) const; void Top(FPen& P) const; void Map(FPen& P) const; void Notes(FPen& P) const; void Skills(FPen& P) const; void Target(FPen& P) const; void Menu(FPen& P) const;
	FLinearColor Of(int32 I) const; FLinearColor NameOf(int32 I) const;

	TWeakObjectPtr<ALtHands> Hands;
	TSharedPtr<const FCompositeFont> Faces[3];
	mutable TMap<FString, TSharedPtr<FSlateBrush>> Brushes;
	mutable TMap<int32, double> Lifts; mutable double LiftAt = 0; // how far each name plate has moved up to clear the ones in front
};
