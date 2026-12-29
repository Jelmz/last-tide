#include "LtMenu.h"
#include "LtHands.h"
#include "LtPrefs.h"
#include "HAL/PlatformApplicationMisc.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
using namespace LtInk;
namespace
{
	const FLinearColor Tint[4] = { Hex(0xc8324a), Hex(0x2f7ae0), Hex(0x17a09a), Hex(0x8a4a6e) }; // the colour each fighter wears in the menu
	const TCHAR* Crews[2] = { TEXT("Port crew"), TEXT("Starboard crew") };
	const FLinearColor Lilac = Hex(0x8c6a3c), Soft = Hex(0xd8cfb8), Tell = Hex(0xffd08a);
	FString Str(const char8_t* S) { return FString(UTF8_TO_TCHAR(reinterpret_cast<const char*>(S))); }
	FString Str(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
	double Out(double K, double C) { return 1 - FMath::Pow(1 - FMath::Clamp(K, 0., 1.), 1 / C); } // fast at first, then settling
	FLinearColor Mix(const FLinearColor& A, const FLinearColor& B, double K) { return FMath::Lerp(A, B, float(K)); }
	FString Commas(int64 N) { FString S = FString::Printf(TEXT("%lld"), N); for (int32 I = S.Len() - 3; I > 0; I -= 3) S.InsertAt(I, TEXT(",")); return S; }
	double Swell(double X, double N) { X += .32 * FMath::Sin(X * 2 + N); const double A = 1 - FMath::Abs(FMath::Sin(X)), B = .5 + .5 * FMath::Sin(X * .37 + N * 2.3); return A * A * (.55 + .45 * B) + B * .35; } // pointed crests that lean the way they travel
}

// ---- Turning the pages ----
void FLtMenu::Fresh() { PageAge = 0; Field.Reset(); Shut(); }
void FLtMenu::Open(EOver O)
{
	if (O == EOver::Settings && Over != EOver::Settings) { bFromPause = Over == EOver::Pause; Tab = 0; }
	Over = O; OverAge = 0; Roll = 0; Field.Reset(); Bind = NAME_None; Bad.Reset(); Grab.Reset(); H.Game.Drop();
	if (O == EOver::Private) Field = TEXT("code"); if (O == EOver::Board) Ask();
}
void FLtMenu::Shut() { Over = EOver::None; Field.Reset(); Bind = NAME_None; Grab.Reset(); }
void FLtMenu::Escape()
{
	if (Over == EOver::None) { if (H.Stage == ELtStage::Menu) Open(EOver::Settings); else Open(EOver::Pause); }
	else if (Over == EOver::Settings) { FLtPrefs::Get().Save(); if (bFromPause) Open(EOver::Pause); else Shut(); }
	else if (Over == EOver::Result) { if (H.bNet) Open(EOver::Pause); else H.ToMenu(); }
	else Shut();
}
void FLtMenu::Bound(const FKey& K)
{
	FLtPrefs& F = FLtPrefs::Get(); const FName To = Bind; Bind = NAME_None; const FKey N = K == EKeys::Escape ? EKeys::Invalid : K;
	if (N.IsValid()) for (auto& Q : F.Keys) if (Q.Value == N) Q.Value = EKeys::Invalid; // one job for each key
	F.Keys.Add(To, N); F.Save();
}
bool FLtMenu::Spot(const FString& Id, FVector2D& At) const { const FBox2D* B = Spots.Find(Id); if (!B) return false; At = B->GetCenter(); return true; }
FString FLtMenu::Said() const { TArray<FString> K; Spots.GetKeys(K); return FString::Join(K, TEXT(" ")); }

void FLtMenu::Tick(double Dt, bool bClick, bool bHeld, double Wheel)
{
	Wide = H.Eye.Wide; Clock += Dt; PageAge += Dt; OverAge += Dt; PickAge += Dt; P = nullptr; bClicked = bClick && !Binding(); bDown = bHeld; Now_.Reset(); Next = nullptr; Spots.Reset();
	if (Wheel != 0) Roll -= Wheel * 90;
	if (Grab != TEXT("ui_scale")) Ui = FLtPrefs::Get().UiScale; // the page keeps still under the slider that resizes it
	if (bClicked || FVector2D::Distance(H.Mouse, LastMouse) > 1.5) bKeys = false; LastMouse = H.Mouse; bPress = false; Turn = 0;
	const FString Was = Field; bool bAway = bClicked; for (const ENav N : Moves) if (!Binding()) { if (!Field.IsEmpty()) { Aim = Field; bKeys = bAway = true; } Go(N); } Moves.Reset();
	if (bAway) Field.Reset(); // a click anywhere else, or another button, leaves the box you were writing in
	Stops.Reset(); Turns.Reset(); Lay();
	if (bKeys && Stops.Num() && !Stops.ContainsByPredicate([this](const FStop& S) { return S.Id == Aim; }))
	{
		Aim = Stops[0].Id; static const TCHAR* First[] = { TEXT("play"), TEXT("resume"), TEXT("ready"), TEXT("again"), TEXT("make"), TEXT("tab0"), TEXT("back"), TEXT("tomenu") }; bool bFound = false;
		for (const TCHAR* F : First) for (const FStop& S : Stops) if (!bFound && S.Id == F) { Aim = F; bFound = true; }
	}
	if (bAway && Was == TEXT("name") && Field != Was) FLtPrefs::Get().Save();
	if (!bDown && !Grab.IsEmpty()) { Grab.Reset(); FLtPrefs::Get().Save(); }
	Typed.Reset(); Roll = FMath::Clamp(Roll, 0., FMath::Max(0., RollMost));
	for (const auto& Q : Spots) { double& K = Glow.FindOrAdd(Q.Key); K = FMath::Lerp(K, Now_ == Q.Key ? 1. : 0., 1 - FMath::Exp(-Dt * 16)); }
	bClicked = false; if (Next) { TFunction<void()> F = MoveTemp(Next); Next = nullptr; H.Sound(TEXT("select"), -8); F(); }
}
void FLtMenu::Paint(FLtPen& Pen) { P = &Pen; Wide = Pen.Wide; Lay(); P = nullptr; }
void FLtMenu::Zone(double K, FVector2D At) { ZoneK = K; ZoneAt = At; Pt = (H.Mouse - At) / K + At; if (P) P->Zoom(K, At); }
void FLtMenu::Go(ENav N)
{
	const FStop* Me = Stops.FindByPredicate([this](const FStop& S) { return S.Id == Aim; });
	if (!bKeys) { bKeys = true; if (!Now_.IsEmpty()) Aim = Now_; return; } // the first key only shows where you are
	if (!Me) return; if (N == ENav::Press) { bPress = true; return; }
	if (N == ENav::Left || N == ENav::Right) if (Turns.Contains(Aim)) { Turn = N == ENav::Left ? -1 : 1; return; }
	if (Over == EOver::Board && (N == ENav::Up || N == ENav::Down)) { Roll += N == ENav::Up ? -79 : 79; return; }
	const FStop* To = nullptr;
	if (N == ENav::Next || N == ENav::Prev) To = &Stops[(int32(Me - Stops.GetData()) + (N == ENav::Next ? 1 : Stops.Num() - 1)) % Stops.Num()];
	else
	{
		const bool bUp = N == ENav::Up || N == ENav::Down; const double Way = N == ENav::Down || N == ENav::Right ? 1 : -1; double Best = 1e9; bool bBest = false;
		for (const FStop& S : Stops)
		{
			if (&S == Me || (!Me->bList && S.bList && !S.bSeen)) continue; const FVector2D D = S.B.GetCenter() - Me->B.GetCenter(); const double Ahead = (bUp ? D.Y : D.X) * Way; if (Ahead < 6) continue;
			const double Gap = bUp ? (Way > 0 ? S.B.Min.Y - Me->B.Max.Y : Me->B.Min.Y - S.B.Max.Y) : (Way > 0 ? S.B.Min.X - Me->B.Max.X : Me->B.Min.X - S.B.Max.X); if (Gap < -(bUp ? Me->B.Max.Y - Me->B.Min.Y : Me->B.Max.X - Me->B.Min.X) * .5) continue;
			const double Beside = bUp ? FMath::Max(S.B.Min.X - Me->B.Max.X, Me->B.Min.X - S.B.Max.X) : FMath::Max(S.B.Min.Y - Me->B.Max.Y, Me->B.Min.Y - S.B.Max.Y), Cost = FMath::Max(0., Gap) + 2.2 * FMath::Max(0., Beside) + .12 * FMath::Abs(bUp ? D.X : D.Y); const bool bGood = Me->bList && S.bList; // a list is walked to its end before you leave it
			if (To && (bBest && !bGood || bBest == bGood && Cost >= Best)) continue; To = &S; Best = Cost; bBest = bGood;
		}
	}
	if (!To) return; Aim = To->Id; H.Sound(TEXT("select"), -16);
	if (To->bList) { if (To->B.Max.Y > PaneAt.Max.Y - 8) Roll += (To->B.Max.Y - PaneAt.Max.Y + 12) / PaneK; else if (To->B.Min.Y < PaneAt.Min.Y + 8) Roll -= (PaneAt.Min.Y - To->B.Min.Y + 12) / PaneK; }
}
void FLtMenu::Lay()
{
	bLive = Over == EOver::None; bPane = bBare = false; Zone();
	if (H.Stage == ELtStage::Menu) MainPage(); else if (H.Stage == ELtStage::Lobby) LobbyPage(); Zone(); Pages(); Zone();
	if (!P || !bKeys || bBare) return; const FBox2D* B = Spots.Find(Aim); if (!B) return; // the keyboard's place: gold corners round the button it is on
	const double G = 7, L = 13, X[2] = { B->Min.X - G, B->Max.X + G }, Q[2] = { B->Min.Y - G, B->Max.Y + G }; for (int32 I = 0; I < 4; I++) { const double Cx = X[I & 1], Cy = Q[I >> 1], Sx = I & 1 ? -L : L, Sy = I >> 1 ? -L : L; for (int32 K = 0; K < 2; K++) P->Path({ { Cx + Sx, Cy }, { Cx, Cy }, { Cx, Cy + Sy } }, K ? Gold : Ink, K ? 3 : 7); }
}
void FLtMenu::Pages()
{
	if (Over == EOver::None) return;
	bLive = true; if (P) { P->A = FMath::Clamp(OverAge / .12, 0., 1.); P->Rect(0, 0, Wide, 1080, Hex(0x04060f, .68)); }
	switch (Over) { case EOver::Pause: PausePage(); break; case EOver::Private: PrivatePage(); break; case EOver::Board: BoardPage(); break; case EOver::Settings: SettingsPage(); break; case EOver::Result: ResultPage(); break; default: break; }
	if (P) P->A = 1;
}

// ---- Pieces ----
bool FLtMenu::Hot(const FString& Id, const FBox2D& B)
{
	if (!bLive || P) return false; const bool bSeen = !bPane || Pane.Intersect(B); const auto Seen = [this](const FBox2D& Q) { return FBox2D((Q.Min - ZoneAt) * ZoneK + ZoneAt, (Q.Max - ZoneAt) * ZoneK + ZoneAt); };
	if (!Id.EndsWith(TEXT("_back"))) Stops.Add({ Id, Seen(B), bPane, bSeen }); if (!bSeen) return false; Spots.Add(Id, Seen(bPane ? Pane.Overlap(B) : B));
	if (bKeys) { if (Aim != Id) return false; Now_ = Id; return bPress; }
	if (!B.IsInside(Pt) || (bPane && !Pane.IsInside(Pt))) return false; Now_ = Id; return bClicked;
}
void FLtMenu::Line(ELtFace F, double X, const FString& T, double Size, const FLinearColor& C, int32 Align)
{
	const bool bTitle = F == ELtFace::Title; if (P) P->Text(F, { X, Y + Size * (bTitle ? .80 : .95) }, T, Size, C, Align, 0); Y += Size * (bTitle ? 1.05 : 1.24);
}
void FLtMenu::Para(double X, double W, const FString& T, double Size, const FLinearColor& C, int32 Align) { for (const FString& L : FLtPen::Wrap(ELtFace::Body, T, Size, W)) Line(ELtFace::Body, X + W * Align / 2, L, Size, C, Align); }
void FLtMenu::Frame(double X, double Yy, double W, double Hi)
{
	if (!P) return; auto Cut = [&](double G, double Z) { return TArray<FVector2D>{ { X + G + Z, Yy + G }, { X + W - G - Z, Yy + G }, { X + W - G, Yy + G + Z }, { X + W - G, Yy + Hi - G - Z }, { X + W - G - Z, Yy + Hi - G }, { X + G + Z, Yy + Hi - G }, { X + G, Yy + Hi - G - Z }, { X + G, Yy + G + Z } }; };
	P->Fan(Cut(-4, 26), Fade(Ink, .8)); P->Fan(Cut(0, 25), Hex(0x070914, .97)); P->Ringed(Cut(0, 25), Hex(0xc99a54), 2.6); P->Path(Cut(9, 25), Hex(0x6e5230), 1.2, true);
	for (const FVector2D& C : { FVector2D(X + W / 2, Yy), FVector2D(X + W / 2, Yy + Hi) }) P->Gem(C, 11, Gold); for (const FVector2D& C : { FVector2D(X, Yy + Hi / 2), FVector2D(X + W, Yy + Hi / 2) }) P->Gem(C, 7, Hex(0xc8324a));
}
void FLtMenu::Sheet(const TCHAR* Id, double W)
{
	const double Hi = Tall.FindOrAdd(FString(Id), 560.); Zone(FMath::Min3(Ui, 1056 / (Hi + 56), (Wide - 24) / (W + 84)), { Wide / 2, 540 }); SheetW = W; SheetX = (Wide - W) / 2; SheetTop = Y = (1080 - Hi) / 2; Frame(SheetX - 42, SheetTop - 28, W + 84, Hi + 56); SheetId = Id;
}
void FLtMenu::Done(double Gap) { if (!P) Tall.Add(SheetId, Y - Gap - SheetTop); }

// A line of the menu: words on a ribbon that runs in from the edge of the screen.
bool FLtMenu::Entry(const TCHAR* Id, double X, double Yy, const TCHAR* Text, bool bLead, double Born)
{
	const double Hi = bLead ? 88 : 52, Wd = 430; const bool bHit = Hot(Id, FBox2D(FVector2D(X - 20, Yy), FVector2D(X + (bLead ? Wd : FMath::Max(250., FLtPen::Long(ELtFace::Title, Text, 35) + 60)), Yy + Hi)));
	if (!P) return bHit; if (bKeys && Aim == Id) bBare = true; // its own ribbon says enough
	const double K = Lit(Id), E = Out(Came(Born, .35), .3); P->A = E; P->Off = FVector2D(X - 70 * (1 - E), Yy);
	const double X0 = -160, Long = bLead ? Wd - 26 + 22 * K : Wd * .86 * K;
	if (Long > 6)
	{
		const double Sway = FMath::Sin(Clock * 1.8) * 4, A = bLead ? 1 : FMath::Min(1., K * 1.6); const TArray<FVector2D> R = { { X0, 5 }, { Long + 26 + Sway, 0 }, { Long - 8, Hi * .5 }, { Long + 8 - Sway, Hi - 2 }, { X0, Hi - 7 } };
		TArray<FVector2D> S = R; for (FVector2D& Q : S) Q += FVector2D(5, 7); P->Fan(S, Fade(Ink, .75 * A)); P->Fan(R, Fade(bLead ? Mix(Blood, Hex(0xe04838), K) : Hex(0x5a1a22), A));
		P->Fan({ { X0, Hi * .56 }, { Long - 5, Hi * .56 }, { Long + 8 - Sway, Hi - 2 }, { X0, Hi - 7 } }, Fade(Ink, .2 * A)); P->Path(R, Fade(Ink, A), 7, true); P->Path(R, Fade(Brass, A), 3, true);
	}
	const double Fs = bLead ? 52 : 35; FVector2D At(6 + 16 * K, Hi * .5 + Fs * .29); if (!bLead && K > .02) { P->Stud({ -10 + 14 * K, Hi * .5 - 1 }, 8.5, Fade(Brass, K)); At.X += 10 * K; }
	P->Text(ELtFace::Title, At + FVector2D(2, 3), Text, Fs, Ink, 0, 9, Ink); P->Text(ELtFace::Title, At, Text, Fs, Mix(Bone, FLinearColor::White, K), 0, 0); P->A = 1; P->Off = FVector2D::ZeroVector; return false;
}
bool FLtMenu::Button(const FString& Id, double X, double Yy, double W, double Hi, const FString& Text, bool bBig, bool bOn, const FString& Icon)
{
	const bool bHit = Hot(Id, FBox2D(FVector2D(X, Yy), FVector2D(X + W, Yy + Hi))); if (!P) return bHit;
	const double K = Lit(Id), Sk = .16, D = Hi * Sk; const FLinearColor Face = bBig ? Mix(Blood, Hex(0xd83a34), K) : Mix(bOn ? Picked : Hex(0x10131f), Hex(0x3a2418), K), Rim = bBig ? Mix(Brass, Bone, K) : Mix(bOn ? Brass : Hex(0x7a5a34), Brass, K);
	P->Lean(X - D / 2, Yy, W, Hi, Face, Sk); P->Lean(X - D / 2 + Hi * .58 * Sk, Yy, W, Hi * .42, Fade(FLinearColor::White, bBig ? .10 : .035), Sk); if (bBig || bOn) P->Path({ { X + D / 2, Yy }, { X + W + D / 2, Yy }, { X + W - D / 2, Yy + Hi }, { X - D / 2, Yy + Hi } }, Ink, 6, true); P->Path({ { X + D / 2, Yy }, { X + W + D / 2, Yy }, { X + W - D / 2, Yy + Hi }, { X - D / 2, Yy + Hi } }, Rim, bOn ? 2.2 : 1.5, true); P->Fan({ { X + D / 2, Yy }, { X + D / 2 + 5, Yy }, { X - D / 2 + 5, Yy + Hi }, { X - D / 2, Yy + Hi } }, Rim);
	double L = X, Room = W; if (!Icon.IsEmpty()) { P->Icon(Icon, X + 8, Yy + (Hi - 58) / 2, 58, FLinearColor::White); L += 62; Room -= 62; }
	double Fs = bBig ? 25 : 19; while (Fs > 12 && FLtPen::Long(ELtFace::Bold, Text, Fs) > Room - 14) Fs--; P->Text(ELtFace::Bold, { L + Room / 2, Yy + Hi / 2 + Fs * .34 }, Text, Fs, Mix(Bone, FLinearColor::White, K), 1, 0); return false;
}
bool FLtMenu::Input(const FString& Id, double X, double Yy, double W, double Hi, FString& Value, int32 Most, const TCHAR* Empty, double Size, bool bMiddle, bool bPlain)
{
	if (Hot(Id, FBox2D(FVector2D(X, Yy), FVector2D(X + W, Yy + Hi)))) Field = Id;
	const bool bHere = bLive && Field == Id; bool bEnter = false;
	if (!P)
	{
		if (bHere) for (const TCHAR C : Typed)
		{
			if (C == 8) { if (Value.Len()) Value.LeftChopInline(1); } else if (C == 13) bEnter = true;
			else if (C == 22) { FString S; FPlatformApplicationMisc::ClipboardPaste(S); for (const TCHAR Q : S) if (Q >= 32 && Value.Len() < Most) Value.AppendChar(Q); } // Ctrl and V
			else if (C >= 32 && Value.Len() < Most) Value.AppendChar(C);
		}
		return bEnter;
	}
	const ELtFace F = bPlain ? ELtFace::Body : ELtFace::Title; P->Rect(X, Yy, W, Hi, bPlain ? Hex(0x070914) : Hex(0x05060d, .6)); if (bPlain) P->Edge(X, Yy, W, Hi, bHere ? Brass : Hex(0x7a5a34), 1.5); else P->Rect(X, Yy + Hi - 3, W, 3, bHere ? Brass : Hex(0x8c6a3c));
	const bool bNone = Value.IsEmpty(); const FString Seen = bNone ? FString(bHere ? TEXT("") : Empty) : Value; const double L = FLtPen::Long(F, Seen, Size), At = bMiddle ? X + (W - L) / 2 : X + 12, Base = Yy + Hi / 2 + Size * (bPlain ? .33 : .28);
	P->Text(F, { At, Base }, Seen, Size, bNone ? Hex(0x8d8474) : Bone, 0, 0); if (bHere && FMath::Fmod(Clock, 1.) < .6) P->Rect(At + L + 2, Yy + Hi * .2, 2, Hi * .6, Brass); return false;
}
int32 FLtMenu::Choice(const FString& Id, double X, double Yy, double W, const TArray<FString>& Of, int32 At)
{
	const double Hi = 42; const bool bBack = Hot(Id + TEXT("_back"), FBox2D(FVector2D(X, Yy), FVector2D(X + 46, Yy + Hi))), bNext = Hot(Id, FBox2D(FVector2D(X + 46, Yy), FVector2D(X + W, Yy + Hi)));
	if (!P) { Turns.Add(Id); const int32 T = Aim == Id ? Turn : 0; return bBack || T < 0 ? (At + Of.Num() - 1) % Of.Num() : bNext || T > 0 ? (At + 1) % Of.Num() : -1; }
	const double K0 = Lit(Id + TEXT("_back")), K1 = Lit(Id), K = FMath::Max(K0, K1), D = Hi * .08; P->Lean(X - D, Yy, W, Hi, Mix(Hex(0x10131f), Hex(0x3a2418), K), .16); P->Path({ { X + D, Yy }, { X + W + D, Yy }, { X + W - D, Yy + Hi }, { X - D, Yy + Hi } }, Mix(Hex(0x7a5a34), Brass, K), 1.5, true);
	P->Text(ELtFace::Bold, { X + W / 2, Yy + 27.5 }, Of.IsValidIndex(At) ? Of[At] : FString(), 19, Bone, 1, 0); for (int32 S = 0; S < 2; S++) { const double M = S ? X + W - 22 : X + 22, G = S ? 1 : -1; P->Path({ { M - 4 * G, Yy + 13 }, { M + 4 * G, Yy + 21 }, { M - 4 * G, Yy + 29 } }, Mix(Lilac, Brass, S ? K1 : K0), 3); } return -1;
}
bool FLtMenu::Slide(const FString& Id, double X, double Yy, double W, double& Value, double Lo, double Hi)
{
	const double L = W - 74; if (Hot(Id, FBox2D(FVector2D(X, Yy), FVector2D(X + L, Yy + 42))) && !bKeys) Grab = Id;
	if (!P) { Turns.Add(Id); if (Turn && Aim == Id) { Value = FMath::Clamp(FMath::RoundToDouble((Value + Turn * .05) * 20) / 20, Lo, Hi); FLtPrefs::Get().Save(); return true; } if (Grab != Id) return false; const double V = FMath::RoundToDouble(FMath::Lerp(Lo, Hi, FMath::Clamp((Pt.X - X - 8) / (L - 16), 0., 1.)) * 20) / 20; if (V == Value) return false; Value = V; return true; }
	const double K = (Value - Lo) / (Hi - Lo), M = X + 8 + (L - 16) * K, G = FMath::Max(Lit(Id), Grab == Id ? 1. : 0.); P->Lean(X, Yy + 17, L, 8, Hex(0x070914)); P->Lean(X, Yy + 17, M - X, 8, Mix(Blood, Hex(0xe04838), G)); P->Stud({ M, Yy + 21 }, 13 + 2 * G, Ink); P->Stud({ M, Yy + 21 }, 9.5 + 2 * G, Mix(Brass, FLinearColor::White, G * .4));
	P->Text(ELtFace::Bold, { X + W, Yy + 27 }, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Value * 100)), 18, Bone, 2, 0); return false;
}

// ---- Main menu ----
void FLtMenu::Water()
{
	const double Lift = 1 - FMath::Pow(1 - FMath::Min(1., PageAge / .9), 3), Step = 5; const int32 N = int32(Wide / Step) + 2; TArray<double> Top, Foot, End; Top.SetNum(N); Foot.SetNum(N); End.Init(1084, N);
	static const uint32 Body[4] = { 0x12506a, 0x0e3a5a, 0x0a2440, 0x050e20 }, Crest[4] = { 0xc8f4ec, 0xff9a4c, 0xc8f4ec, 0x2e8a98 };
	for (int32 I = 0; I < 4; I++)
	{
		const double S = I, T = Clock * (.16 + S * .07) * (I % 2 ? -.7 : 1); for (int32 Q = 0; Q < N; Q++) { const double X = Q * Step; Top[Q] = 1080 - ((92 - S * 22 + FMath::Sin(Clock * .45 + S * 1.7) * 6) * Lift + Swell(X / (150 - S * 14) + T * 1.4 + S * 9.1, S) * (40 - S * 5) * Lift - 14); }
		for (int32 Q = 0; Q < N; Q++) Foot[Q] = Top[Q] - 4; P->Strip(0, Step, Foot, End, Hex(0x05060d)); P->Strip(0, Step, Top, End, Hex(Body[I]));
		for (int32 Q = 0; Q < N; Q++) Foot[Q] = Top[Q] + 5 + 5 * Swell(Q * Step / 61 + T * 2, S + 3); P->Strip(0, Step, Top, Foot, Hex(Crest[I]));
		TArray<double> A = Top, B = Top; for (int32 Q = 0; Q < N; Q++) { A[Q] += 15 + 8 * Swell(Q * Step / 90 - T, S + 1); B[Q] = A[Q] + 3; } P->Strip(0, Step, A, B, Mix(Hex(Body[I]), Hex(Crest[I]), .34));
	}
}
// The name of the game over a line of water that breaks at its end.
void FLtMenu::Logo(double X, double Yy)
{
	const TCHAR* T = TEXT("Last Tide"); const double Fs = 148, Long = FLtPen::Long(ELtFace::Title, T, Fs), Go = Out(PageAge / .9, .35); P->Off = FVector2D(X, Yy);
	for (int32 L = 0; L < 2; L++)
	{
		const double D = L * 13, X1 = Long - 8 - D * 3; TArray<FVector2D> Q; for (int32 I = 0; I <= 64; I++) { const double U = I / 64.; Q.Add({ FMath::Lerp(-160., X1, U), 172 + D + FMath::Sin(U * 15 - Clock * 1.1) * 5 * (1 - U * U) }); }
		if (!L) { const FVector2D C = Q.Last() + FVector2D(0, -24); for (int32 I = 1; I < 30; I++) { const double U = I / 29., A = HALF_PI - U * 3.5; Q.Add(C + FVector2D(FMath::Cos(A), FMath::Sin(A)) * 24 * (1 - U * .5)); } } // the crest: a spiral, closing as it goes
		Q.SetNum(FMath::Max(2, int32(Q.Num() * Go))); P->Path(Q, Ink, L ? 12 : 14); P->Path(Q, L ? Hex(0xd8482e) : Brass, L ? 4 : 6);
	}
	P->Text(ELtFace::Title, { 7, 137 }, T, Fs, Ink, 0, 20, Ink); P->Text(ELtFace::Title, { 6, 135 }, T, Fs, Hex(0xb8262e), 0, 6, Hex(0xb8262e)); P->Text(ELtFace::Title, { 0, 128 }, T, Fs, Bone, 0, 14, Ink); P->Off = FVector2D::ZeroVector;
}
void FLtMenu::MainPage()
{
	FLtPrefs& F = FLtPrefs::Get(); const double L = 56, X0 = Wide - 56 - 566; const int32 Me = int32(F.Kind); const ClassDef& D = Classes[Me]; if (Drawn != F.Kind) { Drawn = F.Kind; Told = 1; }
	const double Kl = FMath::Min(Ui, 1.18), Kr = FMath::Min(Ui, (Wide - 600) / 640); // the name grows from the top left, the menu from the bottom left and the fighter from the bottom right
	if (P)
	{
		const double Sh = Wide * .44 * FMath::Max(1., Kr); P->Shade(0, 0, Wide * .38 * FMath::Max(1., Kl), 1080, Hex(0x04060f, .72), Hex(0x04060f, 0)); P->Shade(Wide - Sh, 0, Sh, 1080, Hex(0x04060f, 0), Hex(0x04060f, .93)); Water(); Zone(Kl); Logo(L, 34);
		P->Text(ELtFace::Body, { L, 266 }, TEXT("Four against four. One life each. The sea takes the rest."), 21, Bone, 0, 5);
		Zone(Kl, { 0, 960 }); const TArray<FString> N = FLtPen::Wrap(ELtFace::Body, Note, 20, 430); for (int32 I = 0; I < N.Num(); I++) P->Text(ELtFace::Body, { L, 506. - (N.Num() - 1 - I) * 25 }, N[I], 20, Tell, 0, 6, Ink);
		P->Text(ELtFace::Body, { L, 551 }, TEXT("Your name"), 19, Soft, 0, 4);
	}
	Zone(Kl, { 0, 960 }); const double Nx = L + FLtPen::Long(ELtFace::Body, TEXT("Your name"), 19) + 14; if (Input(TEXT("name"), Nx, 522, 250, 44, F.Name, 14, TEXT("Castaway"), 30, false, false)) { Field.Reset(); F.Save(); }
	if (Entry(TEXT("play"), L, 572, TEXT("Find a match"), true, .1)) Then([this] { H.Join(TEXT(""), TEXT("")); });
	if (Entry(TEXT("private"), L, 666, TEXT("Private room"), false, .15)) Then([this] { Open(EOver::Private); });
	if (Entry(TEXT("practice"), L, 724, TEXT("Practice room"), false, .2)) Then([this] { H.StartRoom(FLtPrefs::Get().Kind); });
	if (Entry(TEXT("board"), L, 782, TEXT("Leaderboard"), false, .25)) Then([this] { Open(EOver::Board); });
	if (Entry(TEXT("settings"), L, 840, TEXT("Settings"), false, .3)) Then([this] { Open(EOver::Settings); });
	if (Entry(TEXT("exit"), L, 898, TEXT("Exit game"), false, .35)) Then([this] { H.Quit(); });

	// The fighter you have picked: who they are, what they can do, and the other three.
	Zone(Kr, { Wide, 1080 }); const double In = FMath::Clamp(PickAge / .25, 0., 1.);
	for (int32 I = 0; I < D.Skills; I++)
	{
		const FString Id = FString::Printf(TEXT("skill%d"), I); const FBox2D B(FVector2D(X0 + I * 92, 584), FVector2D(X0 + I * 92 + 88, 680)); Hot(Id, B); if (!P && Now_ == Id) Told = I; if (!P) continue;
		const double K = Lit(Id), E = Out((PickAge - I * .04) / .35, .3), S = 78 * .16; const bool bOn = Told == I; P->A = E; const FVector2D O(B.Min.X + 24 * (1 - E), B.Min.Y + 4 - 4 * K); const TArray<FVector2D> R = { O + FVector2D(S, 0), O + FVector2D(88, 0), O + FVector2D(88 - S, 78), O + FVector2D(0, 78) };
		TArray<FVector2D> Sh = R; for (FVector2D& Q : Sh) Q += FVector2D(4, 6); P->Fan(Sh, Fade(Ink, .8)); const double Br = FMath::Pow(bOn ? 1 : .66 + .34 * K, 2.2); P->Picture(SkillIds[int(D.S[I].Id)], R, O + FVector2D(44, 39), 88 * (1.04 + .08 * K), FLinearColor(Br, Br, Br * 1.05));
		const FLinearColor Rim = bOn ? Brass : Mix(Lilac, Bone, K); P->Path(R, Ink, bOn ? 8 : 7, true); P->Path(R, Rim, bOn ? 3 : 2, true);
		const FString Cap = FLtPrefs::Called(F.Keys.FindRef(*FString::Printf(TEXT("r%d"), I))); double Fs = 16; while (Fs > 9 && FLtPen::Long(ELtFace::Bold, Cap, Fs) > 68) Fs--; const double W = FMath::Max(26., FLtPen::Long(ELtFace::Bold, Cap, Fs) + 14), Cx = O.X + (76 - W) / 2, Cy = O.Y + 66; P->Rect(Cx, Cy, W, 24, Ink); P->Edge(Cx, Cy, W, 24, bOn ? Brass : Lilac, 2); P->Text(ELtFace::Bold, { Cx + W / 2, Cy + 17.5 }, Cap, Fs, Bone, 1, 0); P->A = 1;
	}
	if (P)
	{
		const TArray<FString> Bl = FLtPen::Wrap(ELtFace::Body, Str(D.Blurb), 22, 566); const double Top = 550 - Bl.Num() * 27; P->A = In; P->Text(ELtFace::Title, { X0 + 4, Top - 19 }, Str(D.Name), 88, Tint[Me], 0, 0); P->Text(ELtFace::Title, { X0, Top - 24 }, Str(D.Name), 88, Bone, 0, 12, Ink);
		for (int32 I = 0; I < Bl.Num(); I++) P->Text(ELtFace::Body, { X0, Top + 21 + I * 27 }, Bl[I], 22, Bone, 0, 4); P->Text(ELtFace::Body, { X0, 572 }, FString::Printf(TEXT("%s. Casts in %d frames."), *Str(D.Role), FMath::RoundToInt(D.S[0].Cast * 25)), 18, Brass, 0, 4);
		const SkillDef& K = D.S[FMath::Clamp(Told, 0, D.Skills - 1)]; P->Text(ELtFace::Title, { X0, 718 }, Str(K.Name), 32, Bone, 0, 5); const TArray<FString> Tx = FLtPen::Wrap(ELtFace::Body, Str(K.Text), 19, 566); for (int32 I = 0; I < Tx.Num(); I++) P->Text(ELtFace::Body, { X0, 744. + I * 23.5 }, Tx[I], 19, Hex(0xe6dcc4), 0, 4); P->A = 1;
	}
	for (int32 I = 0; I < 4; I++)
	{
		const FString Id = FString(TEXT("pick_")) + ClsIds[I]; const FBox2D B(FVector2D(X0 + I * 138, 868), FVector2D(X0 + I * 138 + 134, 1040)); if (Hot(Id, B)) Then([this, I] { FLtPrefs& Q = FLtPrefs::Get(); const bool bNew = int32(Q.Kind) != I; if (bNew) { Q.Kind = Cls(I); Q.Save(); PickAge = 0; } H.Present(Cls(I), bNew); }); if (!P) continue;
		const bool bOn = I == Me; const double K = Lit(Id), E = Out(Came(.1 + I * .05, .35), .3), Up = 12 * FMath::Max(K, bOn ? 1. : 0.), Hi = 160, S = Hi * .16, A = S * 34 / Hi; const FVector2D O(B.Min.X, B.Min.Y + 12 - Up + 40 * (1 - E)); P->A = E;
		const TArray<FVector2D> R = { O + FVector2D(S, 0), O + FVector2D(134, 0), O + FVector2D(134 - S, Hi), O + FVector2D(0, Hi) }; TArray<FVector2D> Sh = R; for (FVector2D& Q : Sh) Q += FVector2D(4, 6); P->Fan(Sh, Fade(Ink, .8));
		const double Br = FMath::Pow(bOn ? 1 : .6 + .4 * K, 2.2); P->Picture(FString(TEXT("card_")) + ClsIds[I], R, O + FVector2D(67, 68), 136 * (1 + .1 * K), FLinearColor(Br, Br, Br * 1.05)); P->Fan({ O + FVector2D(A, Hi - 34), O + FVector2D(134 - S + A, Hi - 34), O + FVector2D(134 - S, Hi), O + FVector2D(0, Hi) }, bOn ? Tint[I] : Hex(0x0a0c18, .95));
		P->Path(R, Ink, bOn ? 9 : 7.5, true); P->Path(R, bOn ? Brass : Mix(Lilac, Bone, K), bOn ? 4 : 2.5, true); const FString T = Str(Classes[I].Name); double Fs = 18; while (Fs > 12 && FLtPen::Long(ELtFace::Bold, T, Fs) > 134 - S - 14) Fs--; P->Text(ELtFace::Bold, { O.X + A / 2 + (134 - S) / 2, O.Y + Hi - 11 }, T, Fs, bOn || K > .3 ? Bone : Hex(0xd8cfb8), 1, 0); P->A = 1;
	}
}
void FLtMenu::PrivatePage()
{
	Sheet(TEXT("private"), 520); Line(ELtFace::Title, SheetX, TEXT("Private room"), 64, Bone); Y += 6; Para(SheetX, SheetW, TEXT("Make a room and send its code to your friends, or type in the code they sent you."), 20, Soft); Y += 14;
	if (Button(TEXT("make"), SheetX, Y, SheetW, 58, TEXT("Make a private room"), true)) Then([this] { Shut(); H.Join(TEXT("create"), TEXT("")); }); Y += 72;
	const bool bEnter = Input(TEXT("code"), SheetX, Y, 170, 58, Code, 4, TEXT("Code"), 28, true, true); if (!P) Code.ToUpperInline(); const bool bGo = Button(TEXT("join"), SheetX + 184, Y, SheetW - 184, 58, TEXT("Join with code")); Y += 66;
	if (bEnter || bGo) { if (Code.TrimStartAndEnd().Len() == 4) Then([this] { const FString C = Code.TrimStartAndEnd(); Shut(); H.Join(TEXT("code"), C); }); else Bad = TEXT("Room codes are four letters."); }
	Line(ELtFace::Body, SheetX, Bad, 18, Tell); Y += 6; if (Button(TEXT("back"), SheetX, Y, SheetW, 44, TEXT("Back"))) Then([this] { Shut(); }); Y += 44; Done();
}

// ---- Lobby ----
void FLtMenu::LobbyPage()
{
	const Room& R = H.Lobby; if (R.Members.empty()) return; const Member* Me = &R.Members[0]; int32 Ready = 0; for (const Member& M : R.Members) { if (M.You) Me = &M; Ready += M.Ready; } const bool bHost = R.Members[0].You; const int32 All = int32(R.Members.size());
	if (P) P->A = Came(0, .18); Sheet(TEXT("lobby"), 760); Line(ELtFace::Title, SheetX, R.Public ? FString(TEXT("Gathering crews")) : TEXT("Room ") + Str(R.Code), 54, Bone); Y += 4;
	FString Say; if (R.Go) Say = FString::Printf(TEXT("Everyone is ready. Starting in %d."), R.Wait); else if (!R.Able) Say = TEXT("Without bots, both crews need at least one person.");
	else if (R.Public) Say = FString::Printf(TEXT("%d of %d ready. Starts when everyone is, or in %d for those who are. Bots take the empty places."), Ready, All, R.Wait); else Say = FString::Printf(TEXT("%d of %d ready. It starts when everyone is.%s"), Ready, All, bHost ? TEXT(" Share the code first.") : TEXT(""));
	Para(SheetX, SheetW, Say, 19, Bone); Y += 2; Para(SheetX, SheetW, FString::Printf(TEXT("First crew to win %d rounds takes the match. %s"), R.Goal, R.Bots ? TEXT("Bots fill the empty places.") : TEXT("No bots: only the people here fight.")), 17, Dim); Y += 14;
	const double Top = Y, W = (SheetW - 18) / 2;
	for (int32 T = 0; T < 2; T++)
	{
		const double X = SheetX + T * (W + 18); Y = Top; if (P) { P->Rect(X, Y, W, 206, Panel); P->Edge(X, Y, W, 206, T == Me->Team ? Mix(LtInk::Line, Brass, .5) : LtInk::Line, 1.5); } Y += 14; Line(ELtFace::Title, X + 22, Crews[T], 28, Bone); Y += 8;
		TArray<const Member*> List; for (const Member& M : R.Members) if (M.Team == T) List.Add(&M);
		for (int32 I = 0; I < 4; I++, Y += 34)
		{
			if (!P) continue; if (I >= List.Num()) { P->Text(ELtFace::Body, { X + 22, Y + 22 }, R.Bots ? TEXT("Bot") : TEXT("Open place"), 19, Dim, 0, 0); continue; }
			const Member& M = *List[I]; P->Icon(FString(TEXT("card_")) + ClsIds[int(M.C)], X + 20, Y + 1, 30, FLinearColor::White); P->Text(ELtFace::Body, { X + 58, Y + 22 }, FString::Printf(TEXT("%s%s, %s"), *Str(M.Name), M.You ? TEXT(" (you)") : TEXT(""), *Str(Classes[int(M.C)].Name)), 18, Bone, 0, 0); P->Text(ELtFace::Bold, { X + W - 18, Y + 22 }, M.Ready ? TEXT("Ready") : TEXT("Not ready"), 16, M.Ready ? Hex(0x7fe8b0) : Hex(0xffab5e), 2, 0);
		}
	}
	Y = Top + 206 + 16; const double Cw = (SheetW - 30) / 4; for (int32 I = 0; I < 4; I++) if (Button(FString(TEXT("cls_")) + ClsIds[I], SheetX + I * (Cw + 10), Y, Cw, 64, Str(Classes[I].Name), false, int32(Me->C) == I, FString(TEXT("card_")) + ClsIds[I])) Then([this, I] { FLtPrefs& F = FLtPrefs::Get(); F.Kind = Cls(I); F.Save(); H.Say(std::string("{\"t\":\"cls\",\"cls\":\"") + ClsIds[I] + "\"}"); H.Present(Cls(I), true); }); Y += 80;
	double X = SheetX; const auto Foot = [&](const TCHAR* Id, const TCHAR* T, bool bBig, double Wd) { const bool bHit = Button(Id, X, Y + (bBig ? 0 : 7), Wd, bBig ? 58 : 44, T, bBig); X += Wd + 12; return bHit; };
	const bool bReady = Me->Ready, bBots = R.Bots; if (Foot(TEXT("ready"), bReady ? TEXT("Not ready") : TEXT("Ready"), !bReady, 170)) Then([this, bReady] { H.Say(bReady ? "{\"t\":\"ready\",\"on\":false}" : "{\"t\":\"ready\",\"on\":true}"); });
	if (bHost && !R.Public) if (Foot(TEXT("bots"), bBots ? TEXT("Bots: on") : TEXT("Bots: off"), false, 120)) Then([this, bBots] { H.Say(bBots ? "{\"t\":\"bots\",\"on\":false}" : "{\"t\":\"bots\",\"on\":true}"); });
	if (Foot(TEXT("team"), TEXT("Switch crew"), false, 140)) Then([this] { H.Say("{\"t\":\"team\"}"); });
	if (!R.Public) if (Foot(TEXT("copy"), TEXT("Copy the code"), false, 156)) Then([this, C = Str(R.Code)] { FPlatformApplicationMisc::ClipboardCopy(*C); });
	if (Foot(TEXT("leave"), TEXT("Leave"), false, 110)) Then([this] { H.ToMenu(); }); Y += 58; Done(); if (P) P->A = 1;
}

// ---- Esc ----
void FLtMenu::PausePage()
{
	Sheet(TEXT("pause"), 360); const double M = SheetX + SheetW / 2; Line(ELtFace::Title, M, TEXT("Last Tide"), 54, Bone, 1); if (H.bNet && H.Stage == ELtStage::Play) Line(ELtFace::Body, M, TEXT("The match goes on while this is open."), 16, Dim, 1); Y += 14;
	if (Button(TEXT("resume"), SheetX, Y, SheetW, 58, TEXT("Resume"), true)) Then([this] { Shut(); }); Y += 70;
	if (H.bRoom && H.Stage == ELtStage::Play)
	{
		Line(ELtFace::Body, SheetX, TEXT("Practise as"), 16, Dim); Y += 4; const double W = (SheetW - 14) / 2;
		for (int32 I = 0; I < 4; I++) if (Button(FString(TEXT("as_")) + ClsIds[I], SheetX + (I & 1) * (W + 14), Y + (I >> 1) * 52, W, 44, Str(Classes[I].Name), false, int32(H.Mine) == I)) Then([this, I] { FLtPrefs& F = FLtPrefs::Get(); F.Kind = Cls(I); F.Save(); H.StartRoom(Cls(I)); }); Y += 116;
	}
	if (Button(TEXT("settings"), SheetX, Y, SheetW, 44, TEXT("Settings"))) Then([this] { Open(EOver::Settings); }); Y += 56; if (Button(TEXT("tomenu"), SheetX, Y, SheetW, 44, TEXT("Leave to main menu"))) Then([this] { H.ToMenu(); }); Y += 56; if (Button(TEXT("exit"), SheetX, Y, SheetW, 44, TEXT("Exit game"))) Then([this] { H.Quit(); }); Y += 44; Done();
}

// ---- Leaderboard ----
void FLtMenu::Ask()
{
	Board = EBoard::Asking; Rows.Reset(); bMine = bMineShown = false; Asked = MakeShared<bool>(true); const FLtPrefs& F = FLtPrefs::Get();
	const FHttpRequestRef R = FHttpModule::Get().CreateRequest(); R->SetURL(F.Address() + TEXT("/top?me=") + F.Mark()); R->SetVerb(TEXT("GET")); R->SetTimeout(75); R->SetActivityTimeout(75);
	R->OnProcessRequestComplete().BindLambda([this, W = TWeakPtr<bool>(Asked)](FHttpRequestPtr, FHttpResponsePtr A, bool bOk)
	{
		if (!W.IsValid()) return; Json J; if (bOk && A && A->GetResponseCode() == 200) { const TArray<uint8>& B = A->GetContent(); J = Json::Parse(std::string_view(reinterpret_cast<const char*>(B.GetData()), size_t(B.Num()))); }
		if (J["top"].K != Json::Kind::List) { Board = EBoard::Failed; return; } if (J["ready"] && !J["ready"].Yes()) { Board = EBoard::Early; return; } if (!J["top"].Size()) { Board = EBoard::Empty; return; }
		const auto Read = [](const Json& Q) { FLtRow O; O.Rank = Q["rank"].Int(); O.Name = Str(Q["name"].S); O.C = ClassOf(Q["cls"].S); O.Kills = int64(Q["kills"].Num()); O.Damage = int64(Q["damage"].Num()); O.bYou = Q["you"].Yes(); return O; };
		for (const Json& Q : J["top"].A) { Rows.Add(Read(Q)); bMineShown |= Rows.Last().bYou; } if (J["me"]) { Mine = Read(J["me"]); bMine = true; } Board = EBoard::Ready; OverAge = .12; Roll = 0;
	});
	if (!R->ProcessRequest()) Board = EBoard::Failed;
}
void FLtMenu::BoardPage()
{
	static const FLinearColor Place[3] = { Hex(0xffc264), Hex(0xcfd8f2), Hex(0xe08a5c) }; // gold, silver, bronze
	Sheet(TEXT("board"), 880); Line(ELtFace::Title, SheetX, TEXT("Leaderboard"), 64, Bone); Line(ELtFace::Body, SheetX, TEXT("Lifetime kills in online matches. Practice does not count."), 19, Dim); Y += 8; const double Top = Y, Hi = 540;
	const auto One = [&](const FLtRow& Q, double Yy, double A)
	{
		const bool bHigh = Q.Rank <= 3; const double Rh = bHigh ? 72 : 48, X = SheetX + 8, W = SheetW - 32, M = Yy + Rh / 2; const FLinearColor Tone = bHigh ? Place[Q.Rank - 1] : LtInk::Line; const double Was = P->A; P->A *= A;
		P->Lean(X - Rh * .08, Yy, W, Rh, Q.bYou ? Hex(0x3a2418) : Hex(0x10131f), .16); P->Lean(X - Rh * .08, Yy, W * FMath::Clamp(double(Q.Kills) / FMath::Max<int64>(1, Rows[0].Kills), 0., 1.), Rh, Fade(bHigh ? Tone : Hex(0x7a5a34), .16), .16); // how close they are to the best
		P->Path({ { X + Rh * .08, Yy }, { X + W + Rh * .08, Yy }, { X + W - Rh * .08, Yy + Rh }, { X - Rh * .08, Yy + Rh } }, Q.bYou && !bHigh ? Bone : Tone, 1.5, true); P->Text(ELtFace::Title, { X + 78, M + (bHigh ? 14 : 8) }, Commas(Q.Rank), bHigh ? 44 : 24, bHigh ? Tone : Dim, 2, 0);
		const double Ic = bHigh ? 62 : 40; P->Icon(FString(TEXT("card_")) + ClsIds[int(Q.C)], X + 92, M - Ic / 2, Ic, FLinearColor::White); const double Nx = X + 106 + Ic; P->Text(bHigh ? ELtFace::Title : ELtFace::Body, { Nx, M + (bHigh ? 10 : 8) }, Q.Name, bHigh ? 34 : 23, Bone, 0, 0); if (Q.bYou) P->Text(ELtFace::Bold, { Nx + 14 + FLtPen::Long(bHigh ? ELtFace::Title : ELtFace::Body, Q.Name, bHigh ? 34 : 23), M + 7 }, TEXT("You"), 17, Brass, 0, 0);
		P->Text(ELtFace::Title, { X + W - 240, M + (bHigh ? 12 : 8) }, Commas(Q.Kills), bHigh ? 40 : 26, Bone, 2, 0); P->Text(ELtFace::Body, { X + W - 18, M + 7 }, Commas(Q.Damage), bHigh ? 23 : 20, Soft, 2, 0); P->A = Was;
	};
	if (Board == EBoard::Ready)
	{
		double Long = 0; for (const FLtRow& Q : Rows) Long += (Q.Rank <= 3 ? 72 : 48) + 7; RollMost = Long - (Hi - 26);
		if (P)
		{
			const double W = SheetX + 8 + SheetW - 32; P->Text(ELtFace::Body, { SheetX + 100, Top + 16 }, TEXT("Fighter"), 16, Dim, 0, 0); P->Text(ELtFace::Body, { W - 240, Top + 16 }, TEXT("Kills"), 16, Dim, 2, 0); P->Text(ELtFace::Body, { W - 18, Top + 16 }, TEXT("Lifetime damage"), 16, Dim, 2, 0);
			P->Clip(SheetX - 8, Top + 24, SheetW + 16, Hi - 24); double Yy = Top + 26 - Roll; for (const FLtRow& Q : Rows) { const double Rh = Q.Rank <= 3 ? 72 : 48; if (Yy + Rh > Top && Yy < Top + Hi) One(Q, Yy, Q.Rank <= 10 ? FMath::Clamp((OverAge - .12 - .035 * Q.Rank) / .18, 0., 1.) : 1); Yy += Rh + 7; } P->Unclip();
			if (RollMost > 0) { const double Track = Hi - 30, Kn = FMath::Max(40., Track * (Hi - 26) / Long); P->Rect(SheetX + SheetW - 8, Top + 28, 4, Track, Hex(0x070914)); P->Rect(SheetX + SheetW - 8, Top + 28 + (Track - Kn) * Roll / RollMost, 4, Kn, Lilac); }
		}
	}
	else
	{
		RollMost = 0; const TCHAR* A = TEXT("Reading the log"); const TCHAR* B = TEXT("A sleeping server can take up to a minute to wake."); if (Board == EBoard::Failed) { A = TEXT("No word from the sea"); B = TEXT("The game server did not answer. Press Refresh to try again."); } else if (Board == EBoard::Early) B = TEXT("The scores are still being fetched. Press Refresh in a moment."); else if (Board == EBoard::Empty) { A = TEXT("No blood drawn yet"); B = TEXT("Finish a round online and yours will be the first name here."); }
		if (P) { P->Text(ELtFace::Title, { Wide / 2, Top + Hi / 2 - 8 }, A, 40, Bone, 1, 0); P->Text(ELtFace::Body, { Wide / 2, Top + Hi / 2 + 24 }, B, 19, Dim, 1, 0); }
	}
	Y = Top + Hi + 10; if (P && Board == EBoard::Ready) { if (!bMine) P->Text(ELtFace::Body, { SheetX + 8, Y + 30 }, TEXT("You are not on it yet. Finish a round online to join."), 18, Brass, 0, 0); else if (!bMineShown) One(Mine, Y, 1); } Y += bMine && !bMineShown ? 60 : Board == EBoard::Ready && !bMine ? 46 : 0;
	if (Button(TEXT("back"), SheetX, Y, 150, 58, TEXT("Back"), true)) Then([this] { Shut(); }); if (Button(TEXT("refresh"), SheetX + 166, Y + 7, 150, 44, TEXT("Refresh"))) Then([this] { Ask(); }); Y += 58; Done();
}

// ---- Settings ----
void FLtMenu::SettingsPage()
{
	FLtPrefs& F = FLtPrefs::Get(); Sheet(TEXT("settings"), 860); Line(ELtFace::Title, SheetX, TEXT("Settings"), 46, Bone); Y += 4; static const TCHAR* Tabs[4] = { TEXT("Graphics"), TEXT("Keys"), TEXT("Sound"), TEXT("Game") };
	for (int32 I = 0; I < 4; I++) if (Button(FString::Printf(TEXT("tab%d"), I), SheetX + 4 + I * 142, Y, 132, 44, Tabs[I], false, Tab == I)) Then([this, I] { Tab = I; Roll = 0; Bind = NAME_None; }); Y += 58;
	const double Top = Y, Hi = 520, Cx = SheetX + SheetW - 400, Cw = 380; Pane = FBox2D(FVector2D(SheetX, Top), FVector2D(SheetX + SheetW, Top + Hi)); PaneAt = FBox2D((Pane.Min - ZoneAt) * ZoneK + ZoneAt, (Pane.Max - ZoneAt) * ZoneK + ZoneAt); PaneK = ZoneK; bPane = true; if (P) P->Clip(SheetX - 8, Top, SheetW + 16, Hi); Y = Top + 4 - Roll;
	const auto Label = [&](const FString& T) { if (P) P->Text(ELtFace::Body, { SheetX + 6, Y + 27 }, T, 19, Bone, 0, 0); }; const TArray<FString> On = { TEXT("Off"), TEXT("On") };
	const auto Pick = [&](const TCHAR* Id, const TCHAR* T, const TArray<FString>& Of, int32& At) { Label(T); const int32 N = Choice(Id, Cx, Y, Cw, Of, At); Y += 50; if (N >= 0) { At = N; Then([this] { FLtPrefs::Get().Save(); H.Apply(); }); } };
	const auto Flip = [&](const TCHAR* Id, const TCHAR* T, bool& bAt) { Label(T); const int32 N = Choice(Id, Cx, Y, Cw, On, bAt ? 1 : 0); Y += 50; if (N >= 0) { bAt = N == 1; Then([this] { FLtPrefs::Get().Save(); H.Apply(); }); } };
	const auto Level = [&](const TCHAR* Id, const TCHAR* T, double& V, double Lo, double Up) { Label(T); if (Slide(Id, Cx, Y, Cw, V, Lo, Up)) H.Levels(); Y += 50; };
	if (Tab == 0)
	{
		Pick(TEXT("window"), TEXT("Window"), { TEXT("Fullscreen"), TEXT("Borderless fullscreen"), TEXT("Window") }, F.Window); Pick(TEXT("vsync"), TEXT("Vertical sync"), On, F.VSync);
		static const TArray<int32> Caps = { 0, 60, 120, 144, 165, 240 }; int32 At = FMath::Max(0, Caps.Find(F.MaxFps)); const int32 Was = At; Pick(TEXT("max_fps"), TEXT("Frame rate limit"), { TEXT("None"), TEXT("60"), TEXT("120"), TEXT("144"), TEXT("165"), TEXT("240") }, At); if (At != Was) F.MaxFps = Caps[At];
		Pick(TEXT("quality"), TEXT("Quality"), { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Ultra") }, F.Quality); Level(TEXT("bright"), TEXT("Brightness"), F.Bright, .6, 1.6);
		Y += 6; Para(SheetX + 6, SheetW - 40, TEXT("Quality sets how finely the picture is drawn, and how much bounced light, mist and shadow detail it has. Low is meant for older graphics cards."), 17, Dim);
	}
	else if (Tab == 1)
	{
		Para(SheetX + 6, SheetW - 40, TEXT("Click a key, then press the new key or mouse button. Esc clears it. The left and right skills are the two you have ready: these keys choose which."), 17, Dim); Y += 8;
		for (const FLtAct& A : FLtPrefs::Acts()) { Label(A.Label); if (Button(TEXT("key_") + A.Id.ToString(), Cx, Y, Cw, 42, Bind == A.Id ? FString(TEXT("Press a key")) : FLtPrefs::Called(F.Keys.FindRef(A.Id)), false, Bind == A.Id)) Then([this, Id = A.Id] { Bind = Id; }); Y += 48; }
		Y += 4; if (Button(TEXT("keysback"), SheetX + 6, Y, 240, 44, TEXT("Put every key back"))) Then([this] { FLtPrefs::Get().KeysBack(); FLtPrefs::Get().Save(); }); Y += 48;
	}
	else if (Tab == 2) { bool bOn = !F.bMute; Flip(TEXT("sound"), TEXT("Sound"), bOn); F.bMute = !bOn; Level(TEXT("master"), TEXT("Master volume"), F.Master, 0, 1); Level(TEXT("music"), TEXT("Menu music"), F.Music, 0, 1); Level(TEXT("sfx"), TEXT("Effects"), F.Sfx, 0, 1); }
	else
	{
		Flip(TEXT("lock"), TEXT("Keep the cursor inside the game"), F.bLock); Flip(TEXT("shake"), TEXT("Screen shake"), F.bShake); Flip(TEXT("fps"), TEXT("Show frame rate"), F.bFps); Level(TEXT("ui_scale"), TEXT("Interface size"), F.UiScale, .7, 1.4);
		Label(TEXT("Game server")); if (Input(TEXT("server"), Cx, Y, Cw, 42, F.Server, 120, TEXT("https://last-tide.onrender.com"), 19, false, true)) { Field.Reset(); F.Save(); } Y += 56;
		Para(SheetX + 6, SheetW - 40, TEXT("Leave the server as it is to play with everyone. To host a match on your own network, run the server there and put its address here, such as http://192.168.1.20:3000. Clear it to go back to the usual one."), 17, Dim);
	}
	RollMost = Y + Roll - Top - Hi + 8; if (P) { P->Unclip(); if (RollMost > 0) { const double Kn = Hi * Hi / (Hi + RollMost); P->Rect(SheetX + SheetW - 4, Top, 4, Hi, Hex(0x070914)); P->Rect(SheetX + SheetW - 4, Top + (Hi - Kn) * Roll / RollMost, 4, Kn, Lilac); } } bPane = false;
	Y = Top + Hi + 14; if (Button(TEXT("done"), SheetX + 4, Y, 160, 58, TEXT("Done"), true)) Then([this] { Escape(); }); Y += 58; Done();
}

// ---- End of a match ----
void FLtMenu::ResultPage()
{
	const Ending& E = H.Last; const Client& G = H.Game; const int32 Us = G.Me >= 0 ? G.Roster[G.Me].Team : -1; Sheet(TEXT("result"), 700);
	Line(ELtFace::Title, SheetX, E.Winner < 0 ? FString(TEXT("The sea takes everyone")) : Us < 0 ? FString(Crews[E.Winner]) + TEXT(" wins") : E.Winner == Us ? FString(TEXT("Your crew wins the match")) : FString(TEXT("Your crew is lost")), 56, Bone);
	Line(ELtFace::Title, SheetX, FString::Printf(TEXT("%d \u2013 %d"), H.Wins[0], H.Wins[1]), 34, Bone); Y += 6; Line(ELtFace::Body, SheetX, TEXT("Kills and damage in the last round"), 16, Dim); Y += 8;
	const double Cols[4] = { SheetX, SheetX + 250, SheetX + 520, SheetX + SheetW }; static const TCHAR* Heads[4] = { TEXT("Fighter"), TEXT("Class"), TEXT("Kills"), TEXT("Damage") }; if (P) for (int32 I = 0; I < 4; I++) P->Text(ELtFace::Body, { Cols[I], Y + 16 }, Heads[I], 16, Dim, I < 2 ? 0 : 2, 0); Y += 28;
	TArray<int32> Order; for (int32 I = 0; I < int32(FMath::Min(E.Stats.size(), G.Roster.size())); I++) Order.Add(I); Order.Sort([&E](int32 A, int32 B) { return E.Stats[A].Dealt > E.Stats[B].Dealt; });
	for (const int32 I : Order)
	{
		if (P) { const FLinearColor C = I == G.Me ? Bone : G.TeamOf(G.Roster[I].Team) ? Hex(0xffb3a4) : Hex(0xbfe2ff); const FString Q[4] = { Str(G.Roster[I].Name), Str(Classes[int(G.Roster[I].C)].Name), FString::FromInt(E.Stats[I].Kills), Commas(E.Stats[I].Dealt) }; if (I == G.Me) P->Lean(SheetX - 14, Y - 1, SheetW + 22, 30, Hex(0x3a2418), .16); for (int32 K = 0; K < 4; K++) P->Text(I == G.Me ? ELtFace::Bold : ELtFace::Body, { Cols[K], Y + 21 }, Q[K], 19, C, K < 2 ? 0 : 2, 0); }
		Y += 32;
	}
	Y += 12; if (H.bNet) { Line(ELtFace::Body, SheetX, TEXT("Back to the lobby in a few seconds."), 17, Dim); Y += 10; if (Button(TEXT("tomenu"), SheetX, Y, 180, 44, TEXT("Leave room"))) Then([this] { H.ToMenu(); }); Y += 44; }
	else { if (Button(TEXT("again"), SheetX, Y, 200, 58, TEXT("Fight again"), true)) Then([this] { H.Wins[0] = H.Wins[1] = 0; H.StartBots(H.Mine); }); if (Button(TEXT("tomenu"), SheetX + 216, Y + 7, 180, 44, TEXT("Back to menu"))) Then([this] { H.ToMenu(); }); Y += 58; } Done();
}
