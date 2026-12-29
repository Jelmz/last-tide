// Everything drawn over the island: names, health, damage numbers, skills and the map in a match, and the menu's pages on top.
// All of it is laid out in a picture 1080 high and scaled to the real screen.
#pragma once
#include "CoreMinimal.h"
#include "LtPen.h"
#include "Widgets/SLeafWidget.h"

class ALtHands;

class SLtScreen : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SLtScreen) {}
	SLATE_END_ARGS()
	void Construct(const FArguments& Args, ALtHands* InHands);
	virtual ~SLtScreen() override { FLtPen::End(); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(100, 100); }
	virtual bool SupportsKeyboardFocus() const override { return true; } // only while a name or a code is being written
	virtual FReply OnKeyChar(const FGeometry& Geo, const FCharacterEvent& E) override;
	virtual FReply OnKeyDown(const FGeometry& Geo, const FKeyEvent& E) override;

private:
	void Plates(FLtPen& P) const; void Numbers(FLtPen& P) const; void Top(FLtPen& P) const; void Map(FLtPen& P) const; void Notes(FLtPen& P) const; void Skills(FLtPen& P) const; void Target(FLtPen& P) const;
	FLinearColor Of(int32 I) const; FLinearColor NameOf(int32 I) const;

	TWeakObjectPtr<ALtHands> Hands;
	mutable TMap<int32, double> Lifts; mutable double LiftAt = 0; // how far each name plate has moved up to clear the ones in front
};
