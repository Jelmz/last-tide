#pragma once
#include "slate.h"
#include "InputCoreTypes.h"
struct FCharacterEvent { char GetCharacter() const { return 0; } }; struct FKeyEvent { FKey GetKey() const { return {}; } bool IsShiftDown() const { return false; } }; struct FReply { static FReply Handled() { return {}; } static FReply Unhandled() { return {}; } };
class SLeafWidget { public: virtual ~SLeafWidget() {} virtual int32 OnPaint(const FPaintArgs&, const FGeometry&, const FSlateRect&, FSlateWindowElementList&, int32, const FWidgetStyle&, bool) const = 0; virtual FVector2D ComputeDesiredSize(float) const { return {}; } virtual bool SupportsKeyboardFocus() const { return false; } virtual FReply OnKeyChar(const FGeometry&, const FCharacterEvent&) { return {}; } virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent&) { return {}; } };
#define SLATE_BEGIN_ARGS(T) struct FArguments { FArguments()
#define SLATE_END_ARGS() };
