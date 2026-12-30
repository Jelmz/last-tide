// Main menu, lobby, the Esc menu, settings, the leaderboard and the end-of-match table. Each page is one function that is run twice
// a frame: once to see what the mouse is on, and once to draw. So a button can never be somewhere else than where it is seen.
#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "LtPen.h"
#include "LtReel.h"
#include "../Rules/LtWire.h"

class ALtHands;
struct FLtRow { int32 Rank = 0; FString Name; lt::Cls C = lt::Cls::Mill; int64 Kills = 0, Damage = 0; bool bYou = false; };

class FLtMenu
{
public:
	enum class EOver : uint8 { None, Pause, Private, Board, Settings, Result };
	explicit FLtMenu(ALtHands& InHands) : H(InHands) {}
	void Tick(double Dt, bool bClick, bool bHeld, double Wheel);
	void Paint(FLtPen& Pen);
	enum class ENav : uint8 { Up, Down, Left, Right, Next, Prev, Press };
	void Nav(ENav N) { Moves.Add(N); } // the keyboard: arrows and Tab go from button to button, Enter and Space press

	void Fresh(); // another page: everything arrives again
	void Open(EOver O);
	void Shut();
	void Escape(); // one step back, or the menu itself
	bool Typing() const { return !Field.IsEmpty(); }
	void Type(TCHAR C) { Typed.Add(C); }
	bool Binding() const { return !Bind.IsNone(); }
	bool Pointing() const { return !bKeys && !Now_.IsEmpty(); } // at something that can be pressed
	void Bound(const FKey& K); // the key that was asked for
	bool Spot(const FString& Id, FVector2D& Out) const; // where a button is, for the tests
	FString Said() const; // every button there is, for the tests

	FString Note; // what the main menu has to tell you
	int32 Newer = 0; // a build that came out since this one
	EOver Over = EOver::None;

private:
	enum class EBoard : uint8 { Asking, Failed, Early, Empty, Ready };
	void Lay(); void Pages();
	void MainPage(); void LobbyPage(); void PausePage(); void PrivatePage(); void BoardPage(); void SettingsPage(); void ResultPage();
	void Drift(); void Logo(double X, double Y, double W); void Dark(double From, double To, double K);
	void Best(double X, double W, double A); void Show(double X, double W, double A); void Row(const FLtRow& Q, double X, double Y, double W, double Rh, double A); FString BoardSays(FString& More) const;
	void Head(const FString& T, double Size); void Rule(double X, double Y, double W, const FLinearColor& C = LtInk::Brass); void Face(lt::Cls C, FVector2D M, double R, const FLinearColor& Rim, double Br = 1);
	void Zone(double K = 1, FVector2D At = FVector2D::ZeroVector); // what follows is this much larger, growing out of this place
	void Go(ENav N); // to the next button that way
	void Ask(); // for the leaderboard
	void News(); double NewsAt = -1e9; TSharedPtr<bool> NewsAsked;

	// ---- Pieces ----
	bool Hot(const FString& Id, const FBox2D& B); // true when it has just been clicked
	double Lit(const FString& Id) const { return bLive ? Glow.FindRef(Id) : 0; }
	bool Entry(const TCHAR* Id, double X, double Y, const TCHAR* Text, bool bLead, double Born);
	bool Button(const FString& Id, double X, double Y, double W, double Hi, const FString& Text, bool bBig = false, bool bOn = false, const FString& Icon = FString());
	bool Input(const FString& Id, double X, double Y, double W, double Hi, FString& Value, int32 Most, const TCHAR* Empty, double Size, bool bMiddle, bool bPlain); // true on Enter
	int32 Choice(const FString& Id, double X, double Y, double W, const TArray<FString>& Of, int32 At); // -1 unless it was changed
	bool Slide(const FString& Id, double X, double Y, double W, double& Value, double Lo, double Hi);
	void Line(ELtFace F, double X, const FString& T, double Size, const FLinearColor& C, int32 Align = 0); // one line of words, and down to the next
	void Para(double X, double W, const FString& T, double Size, const FLinearColor& C, int32 Align = 0);
	void Sheet(const TCHAR* Id, double W, bool bAside = false); // a panel in the middle, or to the right of whoever stands there, that is as tall as what is in it
	void Done(double Gap = 0);
	void Frame(double X, double Y, double W, double Hi);
	void Then(TFunction<void()> F) { Next = MoveTemp(F); } // once the page has been gone through: it may be about to go away
	double Came(double After, double For) const { return FMath::Clamp((PageAge - After) / For, 0., 1.); }

	ALtHands& H;
	FLtPen* P = nullptr;
	double Wide = 1920, Clock = 0, PageAge = 0, OverAge = 0, PickAge = 9, Y = 0;
	bool bLive = true, bClicked = false, bDown = false;
	TMap<FString, FBox2D> Spots; TMap<FString, double> Glow, Tall;
	double ZoneK = 1, Ui = 1; FVector2D ZoneAt = FVector2D::ZeroVector, Pt = FVector2D::ZeroVector; // Pt: the mouse, as the part being laid out sees it
	struct FStop { FString Id; FBox2D B; bool bList, bSeen; }; TArray<FStop> Stops; TArray<ENav> Moves; TSet<FString> Turns; // everything the keyboard can stop at, in reading order
	FString Aim; bool bKeys = false, bPress = false, bBare = false; int32 Turn = 0; FVector2D LastMouse = FVector2D::ZeroVector; FBox2D PaneAt; double PaneK = 1;
	FBox2D Pane; bool bPane = false; // buttons in a list that scrolls only count where they can be seen
	FString Now_, SheetId, Grab, Field, Code, Bad; TArray<TCHAR> Typed; FName Bind;
	TFunction<void()> Next;
	double SheetX = 0, SheetW = 0, SheetTop = 0, Roll = 0, RollMost = 0; int32 Tab = 0, Told = 0; bool bFromPause = false;
	lt::Cls Drawn = lt::Cls::Mill;
	FLtReel Reel; double FilmK = 0, FilmT = 0, FilmHold = 0; // how far the film of a skill has come up, how long it has run
	double BoardAge = 0; bool bAsk = true; EBoard Board = EBoard::Asking; TArray<FLtRow> Rows; FLtRow Mine; bool bMine = false, bMineShown = false; TSharedPtr<bool> Asked;
};
