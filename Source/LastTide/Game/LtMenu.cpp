#include "LtMenu.h"
#include "LtBuild.h"
#include "LtHands.h"
#include "LtPrefs.h"
#include "HAL/PlatformApplicationMisc.h"
#include "Misc/DateTime.h"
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
	double Any(double N) { N = FMath::Sin(N * 127.1) * 43758.5453; return N - FMath::FloorToDouble(N); } // a number from 0 to 1 that is always the same for the same N
	double Ease(double K) { K = FMath::Clamp(K, 0., 1.); return K * K * (3 - 2 * K); }
	const FLinearColor Place[3] = { Hex(0xffc85e), Hex(0xd3dcf0), Hex(0xe0905c) }; // gold, silver, bronze
	const FLinearColor Shadow = Hex(0x05060d, .62);
}

// ---- Turning the pages ----
void FLtMenu::Fresh() { PageAge = 0; Field.Reset(); Shut(); bAsk = true; if (!Note.IsEmpty()) NewsAt = -1e9; if (H.Stage == ELtStage::Menu) News(); }
void FLtMenu::Open(EOver O)
{
	if (O == EOver::Settings && Over != EOver::Settings) { bFromPause = Over == EOver::Pause; Tab = 0; }
	Over = O; OverAge = 0; Roll = 0; Field.Reset(); Bind = NAME_None; Bad.Reset(); Grab.Reset(); H.Game.Drop();
	if (O == EOver::Private) Field = TEXT("code"); if (O == EOver::Board) Ask();
}
void FLtMenu::Shut() { if (Over != EOver::None && H.Stage == ELtStage::Menu) PageAge = FMath::Min(PageAge, .08); Over = EOver::None; Field.Reset(); Bind = NAME_None; Grab.Reset(); }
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
	Wide = H.Eye.Wide; Clock += Dt; PageAge += Dt; OverAge += Dt; PickAge += Dt; BoardAge += Dt; P = nullptr; if (bAsk && H.Stage == ELtStage::Menu && !H.bFilm) { bAsk = false; Ask(); } bClicked = bClick && !Binding(); bDown = bHeld; Now_.Reset(); Next = nullptr; Spots.Reset();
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
	// A skill that is pointed at is shown at work, and stays a moment after, so going from one to the next does not flicker.
	if (Now_.StartsWith(TEXT("skill"))) { const int32 I = Now_[5] - '0'; if (Told != I || FilmK <= 0) FilmT = 0; Told = I; FilmHold = .12; } else FilmHold -= Dt; FilmT += Dt; FilmK = FMath::Clamp(FilmK + (FilmHold > 0 ? Dt / .18 : -Dt / .22), 0., 1.);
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
	if (Over == EOver::Board && (N == ENav::Up || N == ENav::Down)) { Roll += N == ENav::Up ? -58 : 58; return; }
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
	if (H.Stage == ELtStage::Menu) { if (!P || bLive) MainPage(); } else if (H.Stage == ELtStage::Lobby) LobbyPage(); Zone(); Pages(); Zone();
	if (!P || !bKeys || bBare) return; const FBox2D* B = Spots.Find(Aim); if (!B) return; // the keyboard's place: gold corners round the button it is on
	const double G = 7, L = 13, X[2] = { B->Min.X - G, B->Max.X + G }, Q[2] = { B->Min.Y - G, B->Max.Y + G }; for (int32 I = 0; I < 4; I++) { const double Cx = X[I & 1], Cy = Q[I >> 1], Sx = I & 1 ? -L : L, Sy = I >> 1 ? -L : L; for (int32 K = 0; K < 2; K++) P->Path({ { Cx + Sx, Cy }, { Cx, Cy }, { Cx, Cy + Sy } }, K ? Gold : Ink, K ? 3 : 7); }
}
void FLtMenu::Pages()
{
	if (Over == EOver::None) return;
	bLive = true; if (P) { P->A = FMath::Clamp(OverAge / .12, 0., 1.); P->Rect(0, 0, Wide, 1080, Hex(0x03050c, H.Stage == ELtStage::Menu ? .66 : .80)); }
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
// A panel: one gold line with its corners cut, on ink, and nothing else.
void FLtMenu::Frame(double X, double Yy, double W, double Hi)
{
	if (!P) return; auto Cut = [&](double G, double Z) { return TArray<FVector2D>{ { X + G + Z, Yy + G }, { X + W - G - Z, Yy + G }, { X + W - G, Yy + G + Z }, { X + W - G, Yy + Hi - G - Z }, { X + W - G - Z, Yy + Hi - G }, { X + G + Z, Yy + Hi - G }, { X + G, Yy + Hi - G - Z }, { X + G, Yy + G + Z } }; };
	for (int32 I = 4; I > 0; I--) P->Fan(Cut(-I * 7, 20 + I * 4), Fade(Ink, .10)); P->Fan(Cut(0, 20), Hex(0x080b17, .97)); P->Path(Cut(0, 20), Hex(0x8a6a3c), 1.6, true); P->Path(Cut(7, 17), Hex(0x8a6a3c, .22), 1, true);
}
// The heading of a page over a line of paint that thins away.
void FLtMenu::Head(const FString& T, double Size) { Line(ELtFace::Title, SheetX, T, Size, Bone); Rule(SheetX, Y - Size * .08, SheetW); Y += 14; }
void FLtMenu::Rule(double X, double Yy, double W, const FLinearColor& C) { if (P) P->Stroke(TEXT("rule"), X, Yy, W, 11, C); }
// The night closing in from one side, with no line to see where it ends.
void FLtMenu::Dark(double From, double To, double K)
{
	constexpr int32 N = 10; const double D = (To - From) / N; const auto At = [K](double U) { return K * (1 - Ease((U - .22) / .78)); }; for (int32 I = 0; I < N; I++) { const double A = At(double(I) / N), B = At(double(I + 1) / N), X = From + D * I; if (D > 0) P->Shade(X, 0, D, 1080, Fade(Ink, A), Fade(Ink, B)); else P->Shade(X + D, 0, -D, 1080, Fade(Ink, B), Fade(Ink, A)); }
}
void FLtMenu::Face(Cls C, FVector2D M, double R, const FLinearColor& Rim, double Br)
{
	TArray<FVector2D> Q; const int32 N = R > 40 ? 56 : 32; for (int32 I = 0; I < N; I++) { const double B = I * TWO_PI / N; Q.Add(M + FVector2D(FMath::Cos(B), FMath::Sin(B)) * R); }
	P->Disc(M, R + 4, Ink); P->Picture(FString(TEXT("card_")) + ClsIds[int(C)], Q, M + FVector2D(0, R * .10), R * 2.5, FLinearColor(Br, Br, Br)); P->Path(Q, Rim, R > 40 ? 3 : 1.8, true);
}
void FLtMenu::Sheet(const TCHAR* Id, double W, bool bAside)
{
	const double Hi = Tall.FindOrAdd(FString(Id), 560.); bAside &= Wide > W * 2; Zone(FMath::Min3(Ui, 1056 / (Hi + 56), (Wide - 24) / (W + 84)), { bAside ? Wide - 60 : Wide / 2, 540 }); SheetW = W; SheetX = bAside ? Wide - 102 - W : (Wide - W) / 2; SheetTop = Y = (1080 - Hi) / 2; Frame(SheetX - 42, SheetTop - 28, W + 84, Hi + 56); SheetId = Id;
}
void FLtMenu::Done(double Gap) { if (!P) Tall.Add(SheetId, Y - Gap - SheetTop); }

// A line of the menu: words on a stroke of paint that comes in from the edge of the screen. The first is always painted, the others while you point at them.
bool FLtMenu::Entry(const TCHAR* Id, double X, double Yy, const TCHAR* Text, bool bLead, double Born)
{
	const double Hi = bLead ? 92 : 54, Fs = bLead ? 58 : 37, Wd = FLtPen::Long(ELtFace::Title, Text, Fs); const bool bHit = Hot(Id, FBox2D(FVector2D(X - 24, Yy), FVector2D(X + (bLead ? 420 : FMath::Max(250., Wd + 60)), Yy + Hi)));
	if (!P) return bHit; if (bKeys && Aim == Id) bBare = true; // its own paint says enough
	const double K = Ease(Lit(Id)), E = Out(Came(Born, .5), .3); P->A = E; P->Off = FVector2D(X - 46 * (1 - E), Yy);
	if (bLead) { P->Stroke(TEXT("stroke"), -X - 30, -20, X + 30 + 500 + 34 * K, Hi + 40, Mix(Hex(0xb3202f), Hex(0xe23c38), K)); }
	else if (K > .01) { P->A = E * FMath::Min(1., K * 1.5); P->Stroke(TEXT("swash"), -X - 30, -5, X + 30 + (Wd + 150) * (.72 + .28 * K), Hi + 10, Hex(0x7c1826)); P->A = E; }
	const FVector2D At(12 * K, Hi * .5 + Fs * .285); P->Text(ELtFace::Title, At + FVector2D(1.5, 3), Text, Fs, Fade(Ink, .75), 0, 0); P->Text(ELtFace::Title, At, Text, Fs, Mix(bLead ? Hex(0xfff6e6) : Hex(0xe8dcc6), FLinearColor::White, K), 0, 0); P->A = 1; P->Off = FVector2D::ZeroVector; return false;
}
bool FLtMenu::Button(const FString& Id, double X, double Yy, double W, double Hi, const FString& Text, bool bBig, bool bOn, const FString& Icon)
{
	const bool bHit = Hot(Id, FBox2D(FVector2D(X, Yy), FVector2D(X + W, Yy + Hi))); if (!P) return bHit; const double K = Ease(Lit(Id));
	if (bBig) P->Stroke(TEXT("stroke"), X - 14, Yy - 11, W + 44 + 14 * K, Hi + 22, Mix(Hex(0xb3202f), Hex(0xe23c38), K));
	else
	{
		const double D = Hi * .08; const TArray<FVector2D> R = { { X + D, Yy }, { X + W + D, Yy }, { X + W - D, Yy + Hi }, { X - D, Yy + Hi } };
		P->Fan(R, bOn ? Mix(Hex(0x4a1c22), Hex(0x64242a), K) : Mix(Hex(0x11162a), Hex(0x222a44), K)); P->Path(R, bOn ? Mix(Brass, Gold, K) : Mix(Hex(0x47402f), Brass, K), bOn ? 1.8 : 1.2, true);
	}
	double L = X, Room = W; if (!Icon.IsEmpty()) { const double S = Hi - 14; P->Icon(Icon, X + 12, Yy + 7, S, FLinearColor::White); L += S + 8; Room -= S + 8; }
	double Fs = bBig ? 25 : 19; while (Fs > 12 && FLtPen::Long(ELtFace::Bold, Text, Fs) > Room - 14) Fs--; const FVector2D At(L + Room / 2, Yy + Hi / 2 + Fs * .34); if (bBig) P->Text(ELtFace::Bold, At + FVector2D(1, 2), Text, Fs, Fade(Ink, .7), 1, 0); P->Text(ELtFace::Bold, At, Text, Fs, bBig || bOn ? Bone : Mix(Hex(0xd9cdb6), FLinearColor::White, K), 1, 0); return false;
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
	const ELtFace F = bPlain ? ELtFace::Body : ELtFace::Title; const double K = FMath::Max(Ease(Lit(Id)), bHere ? 1. : 0.); if (bPlain) { P->Rect(X, Yy, W, Hi, Hex(0x05070f)); P->Edge(X, Yy, W, Hi, Mix(Hex(0x47402f), Brass, K), 1.3); } else P->Rect(X, Yy + Hi - 2, W, 1.5, Mix(Hex(0xfff3df, .22), Brass, K));
	const bool bNone = Value.IsEmpty(); const FString Seen = bNone ? FString(bHere ? TEXT("") : Empty) : Value; const double L = FLtPen::Long(F, Seen, Size), At = bMiddle ? X + (W - L) / 2 : X + (bPlain ? 12 : 0), Base = Yy + Hi / 2 + Size * (bPlain ? .33 : .28);
	P->Text(F, { At, Base }, Seen, Size, bNone ? Hex(0x8d8474) : Bone, 0, 0); if (bHere && FMath::Fmod(Clock, 1.) < .6) P->Rect(At + L + 2, Yy + Hi * .2, 2, Hi * .6, Brass); return false;
}
int32 FLtMenu::Choice(const FString& Id, double X, double Yy, double W, const TArray<FString>& Of, int32 At)
{
	const double Hi = 42; const bool bBack = Hot(Id + TEXT("_back"), FBox2D(FVector2D(X, Yy), FVector2D(X + 46, Yy + Hi))), bNext = Hot(Id, FBox2D(FVector2D(X + 46, Yy), FVector2D(X + W, Yy + Hi)));
	if (!P) { Turns.Add(Id); const int32 T = Aim == Id ? Turn : 0; return bBack || T < 0 ? (At + Of.Num() - 1) % Of.Num() : bNext || T > 0 ? (At + 1) % Of.Num() : -1; }
	const double K0 = Lit(Id + TEXT("_back")), K1 = Lit(Id), K = FMath::Max(K0, K1), D = Hi * .08; const TArray<FVector2D> R = { { X + D, Yy }, { X + W + D, Yy }, { X + W - D, Yy + Hi }, { X - D, Yy + Hi } }; P->Fan(R, Mix(Hex(0x11162a), Hex(0x222a44), K)); P->Path(R, Mix(Hex(0x47402f), Brass, K), 1.2, true);
	P->Text(ELtFace::Bold, { X + W / 2, Yy + 27.5 }, Of.IsValidIndex(At) ? Of[At] : FString(), 19, Bone, 1, 0); for (int32 S = 0; S < 2; S++) { const double M = S ? X + W - 22 : X + 22, G = S ? 1 : -1; P->Path({ { M - 4 * G, Yy + 13 }, { M + 4 * G, Yy + 21 }, { M - 4 * G, Yy + 29 } }, Mix(Lilac, Brass, S ? K1 : K0), 3); } return -1;
}
bool FLtMenu::Slide(const FString& Id, double X, double Yy, double W, double& Value, double Lo, double Hi)
{
	const double L = W - 74; if (Hot(Id, FBox2D(FVector2D(X, Yy), FVector2D(X + L, Yy + 42))) && !bKeys) Grab = Id;
	if (!P) { Turns.Add(Id); if (Turn && Aim == Id) { Value = FMath::Clamp(FMath::RoundToDouble((Value + Turn * .05) * 20) / 20, Lo, Hi); FLtPrefs::Get().Save(); return true; } if (Grab != Id) return false; const double V = FMath::RoundToDouble(FMath::Lerp(Lo, Hi, FMath::Clamp((Pt.X - X - 8) / (L - 16), 0., 1.)) * 20) / 20; if (V == Value) return false; Value = V; return true; }
	const double K = (Value - Lo) / (Hi - Lo), M = X + 8 + (L - 16) * K, G = FMath::Max(Lit(Id), Grab == Id ? 1. : 0.); P->Rect(X, Yy + 19, L, 4, Hex(0x2a2f42)); P->Rect(X, Yy + 19, M - X, 4, Mix(Hex(0xb3202f), Hex(0xe23c38), G)); P->Disc({ M, Yy + 21 }, 11 + 2 * G, Ink); P->Disc({ M, Yy + 21 }, 8 + 2 * G, Mix(Brass, Gold, G));
	P->Text(ELtFace::Bold, { X + W, Yy + 27 }, FString::Printf(TEXT("%d%%"), FMath::RoundToInt32(Value * 100)), 18, Bone, 2, 0); return false;
}

// ---- Main menu ----
// Leaves off the red tree and sparks off the lamps, going by on the wind between you and whoever stands there.
void FLtMenu::Drift()
{
	const double In = Ease(PageAge / 1.2);
	for (int32 I = 0; I < 26; I++)
	{
		const double S = Any(I + 1), Q = Any(I + 40), U = FMath::Frac(Any(I + 80) + Clock * (.012 + .012 * S)), X = Wide * .62 + FMath::Sin(Clock * (.2 + .2 * Q) + I) * 40 + (Q - .7) * Wide * .9, Yy = 1000 - U * (420 + 420 * S), F = FMath::Sin(U * PI) * (.55 + .45 * FMath::Sin(Clock * (3 + 4 * S) + I * 2.4));
		P->Disc({ X, Yy }, 1.2 + 1.5 * S, Hex(0xffb050, .75 * F * In)); P->Disc({ X, Yy }, 4 + 3 * S, Hex(0xff7a30, .10 * F * In));
	}
	for (int32 I = 0; I < 17; I++)
	{
		const double S = Any(I + 200), Q = Any(I + 240), U = FMath::Frac(Any(I + 280) + Clock * (.022 + .020 * S)), R = 7 + 11 * S * S, X = Wide * 1.04 - U * Wide * 1.16, Yy = -40 + Q * 520 + U * (330 + 260 * S) + FMath::Sin(Clock * (.7 + S) + I) * 26, A = Clock * (.5 + .9 * Q) + I * 1.7, Flat = FMath::Cos(Clock * (1.1 + 1.3 * S) + I * 2.1), Al = FMath::Min(1., FMath::Sin(U * PI) * 3) * In;
		const FVector2D L(FMath::Cos(A), FMath::Sin(A)), W(-L.Y * Flat, L.X * Flat), M(X, Yy); const auto At = [&](double Y0, double X0) { return M + L * R * Y0 + W * R * X0; }; const FLinearColor C = Mix(Hex(0x6e0f24), Hex(0xe8412c), .5 + .5 * Flat);
		P->Fan({ At(1.25, 0), At(.45, .40), At(-.35, .46), At(-1, 0) }, Fade(C, Al)); P->Fan({ At(1.25, 0), At(-1, 0), At(-.35, -.46), At(.45, -.40) }, Fade(Mix(C, Ink, .32), Al));
	}
}
// The name of the game, with the tide coming and going inside its letters.
void FLtMenu::Logo(double X, double Yy, double W)
{
	const FVector2D Size(W, W * 740 / 980), At(X, Yy); const double Step = 6, E = Out(PageAge / 1.6, .35); const int32 N = int32(W / Step) + 2; TArray<double> Top, Line, Foam, Foot; Top.Init(0, N); Foot.Init(Size.Y, N); Line.SetNum(N); Foam.SetNum(N);
	const double Sea = Size.Y * (.93 - .245 * E - .018 * FMath::Sin(Clock * .42)), Big = W * (.012 + .03 * (1 - E)); for (int32 I = 0; I < N; I++) { const double Q = I * Step / W * 980; Line[I] = Sea + Big * FMath::Sin(Q / 92 - Clock * 1.25) + Big * .45 * FMath::Sin(Q / 37 + Clock * 1.9); Foam[I] = Line[I] + W * .0085 + W * .005 * FMath::Sin(Q / 51 - Clock * 2.3); }
	P->A = Ease(PageAge / .5); P->Flow(TEXT("logo"), At, Size, Step, Top, Line, FLinearColor::White); P->Flow(TEXT("logo_wet"), At, Size, Step, Line, Foot, FLinearColor::White); P->Flow(TEXT("logo_foam"), At, Size, Step, Line, Foam, FLinearColor::White); P->A = 1;
}
// One name on the leaderboard.
void FLtMenu::Row(const FLtRow& Q, double X, double Yy, double W, double Rh, double A)
{
	if (!P || A <= 0) return; const double Was = P->A, M = Yy + Rh / 2; P->A *= A; const FLinearColor Tone = Q.Rank <= 3 ? Place[FMath::Max(0, Q.Rank - 1)] : Hex(0xa99c84);
	if (Q.bYou) P->Stroke(TEXT("swash"), X - 14, Yy - 3, W + 60, Rh + 6, Hex(0x74202a)); else P->Rect(X, Yy + Rh - .5, W, 1, Hex(0xfff3df, .07));
	P->Text(ELtFace::Title, { X + 22, M + 9 }, Commas(Q.Rank), Q.Rank < 100 ? 29 : 21, Tone, 1, 0); Face(Q.C, { X + 68, M }, Rh * .37, Q.Rank <= 3 ? Tone : Hex(0x6a5a40)); double Fs = 21; const double Room = W - 380 + (W < 700 ? 58 : 0); while (Fs > 13 && FLtPen::Long(ELtFace::Bold, Q.Name, Fs) > Room) Fs--;
	P->Text(ELtFace::Bold, { X + 100, M + 7 }, Q.Name, Fs, Q.bYou ? FLinearColor::White : Bone, 0, 0); if (Q.bYou) P->Text(ELtFace::Body, { X + 109 + FLtPen::Long(ELtFace::Bold, Q.Name, Fs), M + 7 }, TEXT("You"), 17, Gold, 0, 0);
	P->Text(ELtFace::Title, { X + W - (W < 700 ? 132 : 190), M + 9 }, Commas(Q.Kills), 29, Q.Rank <= 3 ? Tone : Bone, 2, 0); P->Text(ELtFace::Body, { X + W - 6, M + 7 }, Commas(Q.Damage), 19, Q.bYou ? Bone : Hex(0xb9ae98), 2, 0); P->A = Was;
}
FString FLtMenu::BoardSays(FString& More) const
{
	More = TEXT("A sleeping server can take up to a minute to wake."); if (Board == EBoard::Failed) { More = TEXT("The game server did not answer."); return TEXT("No word from the sea"); } if (Board == EBoard::Early) { More = TEXT("The scores are still being fetched."); return TEXT("Reading the log"); }
	if (Board == EBoard::Empty) { More = TEXT("Finish a round online and yours will be the first name here."); return TEXT("No blood drawn yet"); } return TEXT("Reading the log");
}
// The best of them, in the corner of the main menu. All of it opens the whole list.
void FLtMenu::Best(double X, double W, double A)
{
	if (Hot(TEXT("best"), FBox2D(FVector2D(X - 18, 52), FVector2D(X + W + 18, 446)))) Then([this] { Open(EOver::Board); }); if (!P || A <= 0) return; const double K = Ease(Lit(TEXT("best"))), Was = P->A, E = Out(Came(.25, .5), .3); P->A = A * E; P->Off = FVector2D(30 * (1 - E), 0);
	P->Text(ELtFace::Title, { X, 100 }, TEXT("Leaderboard"), 44, Bone, 0, 3, Shadow); const double Sx = X + W - 14 + 4 * K; P->Text(ELtFace::Bold, { Sx - 10, 98 }, TEXT("See all"), 18, Mix(Brass, Gold, K), 2, 0); P->Path({ { Sx, 86 }, { Sx + 6, 92 }, { Sx, 98 } }, Mix(Brass, Gold, K), 2.4); Rule(X, 114, W);
	if (Board != EBoard::Ready)
	{
		FString More; const FString T = BoardSays(More); P->Text(ELtFace::Title, { X, 176 }, T, 30, Bone, 0, 3, Shadow); P->Text(ELtFace::Body, { X, 206 }, More, 19, Hex(0xc9bda6), 0, 3, Shadow);
		if (Board == EBoard::Asking) for (int32 I = 0; I < 3; I++) P->Disc({ X + 7 + I * 20, 236 }, 3.5, Fade(Brass, .25 + .75 * FMath::Max(0., FMath::Sin(Clock * 4 - I * .8)))); P->A = Was; P->Off = FVector2D::ZeroVector; return;
	}
	P->Text(ELtFace::Body, { X + W - 132, 146 }, TEXT("Kills"), 16, Hex(0xb9ae98), 2, 0); P->Text(ELtFace::Body, { X + W - 6, 146 }, TEXT("Damage"), 16, Hex(0xb9ae98), 2, 0); const FLtRow* You = bMine ? &Mine : nullptr;
	for (int32 I = 0; I < FMath::Min(5, Rows.Num()); I++) { Row(Rows[I], X, 154 + I * 47, W, 47, FMath::Clamp((BoardAge - .05 * I) / .25, 0., 1.)); if (Rows[I].bYou) You = nullptr; } for (int32 I = 5; I < Rows.Num(); I++) if (Rows[I].bYou) You = &Rows[I];
	if (You) Row(*You, X, 396, W, 47, FMath::Clamp((BoardAge - .3) / .25, 0., 1.)); else if (!bMine && !bMineShown && !Rows.ContainsByPredicate([](const FLtRow& Q) { return Q.bYou; })) P->Text(ELtFace::Body, { X, 424 }, TEXT("You are not on it yet. Finish a round online to join."), 18, Hex(0xd9b87c), 0, 0); P->A = Was; P->Off = FVector2D::ZeroVector;
}
// A skill at work: its film, its name and its key, and what it does.
void FLtMenu::Show(double X, double W, double A)
{
	if (!P || A <= 0) return; const int32 Me = int32(FLtPrefs::Get().Kind); const ClassDef& D = Classes[Me]; const int32 I = FMath::Clamp(Told, 0, D.Skills - 1); const SkillDef& S = D.S[I]; const double E = Ease(A), Was = P->A, Hi = W * 9 / 16, T = 58, Lean = 26; P->A = E; P->Off = FVector2D(26 * (1 - E), 0);
	const TArray<FVector2D> R = { { X + Lean, T }, { X + W, T }, { X + W - Lean, T + Hi }, { X, T + Hi } }; TArray<FVector2D> Sh = R; for (FVector2D& Q : Sh) Q += FVector2D(6, 9); P->Fan(Sh, Fade(Ink, .55)); P->Path(R, Ink, 9, true); P->Fan(R, Hex(0x0a1020));
	UTexture2D* Tex = Reel.Show(FString(ClsIds[Me]) + TEXT("_") + SkillIds[int(S.Id)], FilmT); if (Tex) { H.Icons.Add(TEXT("film"), Tex); P->Picture(TEXT("film"), R, { X + W / 2, T + Hi / 2 }, W, FLinearColor::White, Hi); }
	else { P->Picture(SkillIds[int(S.Id)], R, { X + W / 2, T + Hi / 2 }, W, FLinearColor(.55f, .55f, .6f)); } // not filmed yet
	P->Path(R, Mix(Brass, Gold, .25), 2.4, true); const FString Cap = FLtPrefs::Called(FLtPrefs::Get().Keys.FindRef(*FString::Printf(TEXT("r%d"), I))); const double Cw = FMath::Max(34., FLtPen::Long(ELtFace::Bold, Cap, 19) + 20), Yy = T + Hi;
	P->Text(ELtFace::Title, { X, Yy + 48 }, Str(S.Name), 40, Bone, 0, 3, Shadow); P->Rect(X + W - Cw, Yy + 21, Cw, 32, Hex(0x11162a)); P->Edge(X + W - Cw, Yy + 21, Cw, 32, Brass, 1.4); P->Text(ELtFace::Bold, { X + W - Cw / 2, Yy + 43.5 }, Cap, 19, Bone, 1, 0);
	const TArray<FString> Tx = FLtPen::Wrap(ELtFace::Body, Str(S.Text), 19.5, W); for (int32 L = 0; L < Tx.Num(); L++) P->Text(ELtFace::Body, { X, Yy + 80 + L * 24.5 }, Tx[L], 19.5, Hex(0xe9dfca), 0, 3, Shadow); P->A = Was; P->Off = FVector2D::ZeroVector;
}
void FLtMenu::MainPage()
{
	FLtPrefs& F = FLtPrefs::Get(); const double L = 84, W = 560, X0 = Wide - 84 - W; const int32 Me = int32(F.Kind); const ClassDef& D = Classes[Me]; if (Drawn != F.Kind) { Drawn = F.Kind; Told = 0; FilmK = 0; }
	// The name grows from the top left, the menu from the bottom left, the fighter from the bottom right, and what is above the fighter takes the room that is left.
	const double Kl = FMath::Min(Ui, 1.18), Kr = FMath::Min3(Ui, 1.18, (Wide - 600) / 720), Ku = FMath::Min(Kr, (1080 - 508 * Kr) / 560);
	if (P)
	{
		const double Rw = 940 * FMath::Max(1., Kr); Drift(); Dark(0, 820 * FMath::Max(1., Kl), .80); Dark(Wide, Wide - Rw, .90); P->Fall(800, 280, Fade(Ink, 0), Fade(Ink, .72)); Zone(Kl); Logo(L - 34, 34, 440);
		Zone(Kl, { 0, 1000 }); const TArray<FString> N = FLtPen::Wrap(ELtFace::Body, Note, 20, 430); for (int32 I = 0; I < N.Num(); I++) P->Text(ELtFace::Body, { L, 500. - (N.Num() - 1 - I) * 25 }, N[I], 20, Tell, 0, 3, Shadow);
		P->Text(ELtFace::Body, { L, 548 }, TEXT("Playing as"), 20, Hex(0xc9bda6), 0, 3, Shadow);
	}
	Zone(Kl, { 0, 1000 }); const double Nx = L + FLtPen::Long(ELtFace::Body, TEXT("Playing as"), 20) + 12, Nw = FMath::Max(120., FLtPen::Long(ELtFace::Title, F.Name.IsEmpty() ? FString(TEXT("Castaway")) : F.Name, 32) + 14); if (Input(TEXT("name"), Nx, 520, Nw, 40, F.Name, 14, TEXT("Castaway"), 32, false, false)) { Field.Reset(); F.Save(); }
	if (P && Field != TEXT("name")) { const FVector2D Q(Nx + Nw + 13, 540); const FLinearColor C = Mix(Hex(0x9a8e78), Gold, Lit(TEXT("name"))); P->Fan({ Q + FVector2D(-8, 8), Q + FVector2D(-6.4, 2.4), Q + FVector2D(-2.4, 6.4) }, C); P->Fan({ Q + FVector2D(-5.4, 1.4), Q + FVector2D(2.4, -6.4), Q + FVector2D(6.4, -2.4), Q + FVector2D(-1.4, 5.4) }, C); P->Fan({ Q + FVector2D(3.4, -7.4), Q + FVector2D(5, -9), Q + FVector2D(9, -5), Q + FVector2D(7.4, -3.4) }, C); } // a pencil: it can be changed
	if (Entry(TEXT("play"), L, 584, TEXT("Find a match"), true, .1)) Then([this] { H.Join(TEXT(""), TEXT("")); });
	if (Entry(TEXT("private"), L, 696, TEXT("Private room"), false, .16)) Then([this] { Open(EOver::Private); });
	if (Entry(TEXT("practice"), L, 754, TEXT("Practice room"), false, .21)) Then([this] { H.StartRoom(FLtPrefs::Get().Kind); });
	if (Entry(TEXT("board"), L, 812, TEXT("Leaderboard"), false, .26)) Then([this] { Open(EOver::Board); });
	if (Entry(TEXT("settings"), L, 870, TEXT("Settings"), false, .31)) Then([this] { Open(EOver::Settings); });
	if (Entry(TEXT("exit"), L, 928, TEXT("Exit game"), false, .36)) Then([this] { H.Quit(); });
	if (Newer)
	{
		const bool bHelp = !H.Launcher.IsEmpty(); if (bHelp && Button(TEXT("renew"), L + 4, 1002, 226, 42, TEXT("Restart and update"))) Then([this] { H.Renew(); });
		if (P) P->Text(ELtFace::Bold, { L + (bHelp ? 254 : 0), 1030 }, FString::Printf(TEXT("Build %d is out"), Newer) + (bHelp ? TEXT("") : TEXT(". Close the game and open the launcher to get it.")), 20, Gold, 0, 3, Shadow);
	}
	else if (P) P->Text(ELtFace::Body, { L, 1030 }, FString::Printf(TEXT("Build %d"), LtBuild::Number), 17, Hex(0x9a8e78), 0, 3, Shadow);

	Zone(Ku, { Wide, 0 }); Best(X0, W, 1 - Ease(FilmK)); Show(X0, W, FilmK);

	// The fighter you have picked: who they are, what they can do, and all four to choose from.
	Zone(Kr, { Wide, 1080 }); const double In = Ease(PickAge / .3);
	if (P)
	{
		P->A = In; P->Off = FVector2D(22 * (1 - Out(PickAge / .45, .3)), 0); const FString N = Str(D.Name); P->Text(ELtFace::Title, { X0 - 2, 652 }, N, 86, Bone, 0, 4, Shadow); P->Text(ELtFace::Bold, { X0, 686 }, Str(D.Role), 20, Mix(Tint[Me], FLinearColor::White, .42), 0, 3, Shadow);
		P->Text(ELtFace::Body, { X0 + FLtPen::Long(ELtFace::Bold, Str(D.Role), 20) + 16, 686 }, FString::Printf(TEXT("Casts in %d frames"), FMath::RoundToInt32(D.S[0].Cast * 25)), 19, Hex(0xb9ae98), 0, 3, Shadow);
		const TArray<FString> Bl = FLtPen::Wrap(ELtFace::Body, Str(D.Blurb), 21, W); for (int32 I = 0; I < Bl.Num(); I++) P->Text(ELtFace::Body, { X0, 717 + I * 26. }, Bl[I], 21, Hex(0xe9dfca), 0, 3, Shadow); P->A = 1; P->Off = FVector2D::ZeroVector;
	}
	for (int32 I = 0; I < D.Skills; I++)
	{
		const FString Id = FString::Printf(TEXT("skill%d"), I); const double Sz = 82; const FBox2D B(FVector2D(X0 + I * 96, 764), FVector2D(X0 + I * 96 + 92, 858)); Hot(Id, B); if (!P) continue;
		const double K = Ease(Lit(Id)), E = Out((PickAge - I * .04) / .4, .3), S = Sz * .16; P->A = E; const FVector2D O(B.Min.X + 26 * (1 - E), B.Min.Y + 4 - 4 * K); const TArray<FVector2D> R = { O + FVector2D(S, 0), O + FVector2D(88, 0), O + FVector2D(88 - S, Sz), O + FVector2D(0, Sz) };
		TArray<FVector2D> Sh = R; for (FVector2D& Q : Sh) Q += FVector2D(3, 5); P->Fan(Sh, Fade(Ink, .6)); P->Path(R, Ink, 6, true); const double Br = FMath::Pow(.80 + .20 * K, 2.2); P->Picture(SkillIds[int(D.S[I].Id)], R, O + FVector2D(44, Sz / 2), 88 * (1.04 + .10 * K), FLinearColor(Br, Br, Br)); P->Path(R, Mix(Hex(0x8c6f42), Gold, K), 1.6 + K, true);
		const FString Cap = FLtPrefs::Called(F.Keys.FindRef(*FString::Printf(TEXT("r%d"), I))); double Fs = 16; while (Fs > 9 && FLtPen::Long(ELtFace::Bold, Cap, Fs) > 68) Fs--; const double Cw = FMath::Max(26., FLtPen::Long(ELtFace::Bold, Cap, Fs) + 14), Cx = O.X + (76 - Cw) / 2, Cy = O.Y + Sz - 13; P->Rect(Cx - 2, Cy - 2, Cw + 4, 26, Ink); P->Rect(Cx, Cy, Cw, 22, Mix(Hex(0x1a2036), Hex(0x7c1826), K)); P->Text(ELtFace::Bold, { Cx + Cw / 2, Cy + 16.5 }, Cap, Fs, Bone, 1, 0); P->A = 1;
	}
	for (int32 I = 0; I < 4; I++)
	{
		const double Cw = 128, Ch = 118, Gap = (W - 4 * Cw) / 3; const FString Id = FString(TEXT("pick_")) + ClsIds[I]; const FBox2D B(FVector2D(X0 + I * (Cw + Gap), 886), FVector2D(X0 + I * (Cw + Gap) + Cw, 1036)); if (Hot(Id, B)) Then([this, I] { FLtPrefs& Q = FLtPrefs::Get(); const bool bNew = int32(Q.Kind) != I; if (bNew) { Q.Kind = Cls(I); Q.Save(); PickAge = 0; } H.Present(Cls(I), bNew); }); if (!P) continue;
		const bool bOn = I == Me; const double K = Ease(Lit(Id)), On = FMath::Max(K, bOn ? 1. : 0.), E = Out(Came(.15 + I * .05, .45), .3), S = Ch * .16; const FVector2D O(B.Min.X, B.Min.Y + 6 - 6 * On + 34 * (1 - E)); P->A = E; const TArray<FVector2D> R = { O + FVector2D(S, 0), O + FVector2D(Cw, 0), O + FVector2D(Cw - S, Ch), O + FVector2D(0, Ch) };
		TArray<FVector2D> Sh = R; for (FVector2D& Q : Sh) Q += FVector2D(3, 6); P->Fan(Sh, Fade(Ink, .6)); if (bOn) for (int32 G = 3; G > 0; G--) P->Path(R, Fade(Mix(Tint[I], FLinearColor::White, .2), .16), 5 + G * 6, true); P->Path(R, Ink, 6, true);
		const double Br = FMath::Pow(.52 + .48 * On, 2.2); P->Picture(FString(TEXT("card_")) + ClsIds[I], R, O + FVector2D(Cw / 2, Ch / 2 + 2), Cw * (1.02 + .06 * K), FLinearColor(Br, Br, Br)); P->Path(R, bOn ? Gold : Mix(Hex(0x6a5a40), Bone, K), bOn ? 2.6 : 1.5, true);
		P->Text(bOn ? ELtFace::Bold : ELtFace::Body, { O.X + (Cw - S) / 2, B.Min.Y + Ch + 27 }, Str(Classes[I].Name), 18, bOn ? Bone : Mix(Hex(0xb9ae98), Bone, K), 1, 3, Shadow); P->A = 1;
	}
	Zone();
}
void FLtMenu::PrivatePage()
{
	Sheet(TEXT("private"), 520); Head(TEXT("Private room"), 58); Para(SheetX, SheetW, TEXT("Make a room and send its code to your friends, or type in the code they sent you."), 20, Soft); Y += 14;
	if (Button(TEXT("make"), SheetX, Y, SheetW, 58, TEXT("Make a private room"), true)) Then([this] { Shut(); H.Join(TEXT("create"), TEXT("")); }); Y += 72;
	const bool bEnter = Input(TEXT("code"), SheetX, Y, 170, 58, Code, 4, TEXT("Code"), 28, true, true); if (!P) Code.ToUpperInline(); const bool bGo = Button(TEXT("join"), SheetX + 184, Y, SheetW - 184, 58, TEXT("Join with code")); Y += 66;
	if (bEnter || bGo) { if (Code.TrimStartAndEnd().Len() == 4) Then([this] { const FString C = Code.TrimStartAndEnd(); Shut(); H.Join(TEXT("code"), C); }); else Bad = TEXT("Room codes are four letters."); }
	Line(ELtFace::Body, SheetX, Bad, 18, Tell); Y += 6; if (Button(TEXT("back"), SheetX, Y, SheetW, 44, TEXT("Back"))) Then([this] { Shut(); }); Y += 44; Done();
}

// ---- Lobby ----
static const TArray<FString> Tips = { TEXT("Hold a skill on an enemy to lock on. The pointer gains a ring while you are locked."), TEXT("Teleport carries you out of hit recovery, always at the same speed."), TEXT("A teleport ends your lock. Keep the mouse on yourself and click them again to follow."), TEXT("A locked teleport always lands right behind them."), TEXT("Leviathan's body stops an Undertow."), TEXT("A swirl over an enemy's head means every hit holds them longer."), TEXT("Buildings and wrecks stop shots. Fight from behind them."), TEXT("Storm lamps go out if you travel too far away."), TEXT("A waterbomb lands sooner the closer you throw it.") };
void FLtMenu::LobbyPage()
{
	const Room& R = H.Lobby; if (R.Members.empty()) return; const Member* Me = &R.Members[0]; int32 Ready = 0; for (const Member& M : R.Members) { if (M.You) Me = &M; Ready += M.Ready; } const bool bHost = R.Members[0].You; const int32 All = int32(R.Members.size());
	if (P) { P->A = Came(0, .25); Drift(); Dark(Wide, Wide * .30, .80); P->Fall(800, 280, Fade(Ink, 0), Fade(Ink, .6)); P->A = Came(0, .25); } Sheet(TEXT("lobby"), 760, true); Head(R.Public ? FString(TEXT("Gathering crews")) : TEXT("Room ") + Str(R.Code), 54);
	FString Say; if (R.Go) Say = FString::Printf(TEXT("Everyone is ready. Starting in %d."), R.Wait); else if (!R.Able) Say = TEXT("Without bots, both crews need at least one person.");
	else if (R.Public) Say = FString::Printf(TEXT("%d of %d ready. Starts when everyone is, or in %d for those who are. Bots take the empty places."), Ready, All, R.Wait); else Say = FString::Printf(TEXT("%d of %d ready. It starts when everyone is.%s"), Ready, All, bHost ? TEXT(" Share the code first.") : TEXT(""));
	Para(SheetX, SheetW, Say, 19, Bone); Y += 2; Para(SheetX, SheetW, FString::Printf(TEXT("First crew to win %d rounds takes the match. %s"), R.Goal, R.Public ? TEXT("") : R.Bots ? TEXT("Bots fill the empty places.") : TEXT("No bots: only the people here fight.")), 17, Dim); Y += 14;
	const double Top = Y, W = (SheetW - 18) / 2;
	for (int32 T = 0; T < 2; T++)
	{
		const double X = SheetX + T * (W + 18); Y = Top; if (P) { P->Rect(X, Y, W, 206, Hex(0x11162a, .8)); P->Edge(X, Y, W, 206, T == Me->Team ? Brass : Hex(0x47402f), 1.2); } Y += 14; Line(ELtFace::Title, X + 22, Crews[T], 28, Bone); Y += 8;
		TArray<const Member*> List; for (const Member& M : R.Members) if (M.Team == T) List.Add(&M);
		for (int32 I = 0; I < 4; I++, Y += 34)
		{
			if (!P) continue; if (I >= List.Num()) { P->Text(ELtFace::Body, { X + 22, Y + 22 }, R.Bots ? TEXT("Bot") : TEXT("Open place"), 19, Dim, 0, 0); continue; }
			const Member& M = *List[I]; P->Icon(FString(TEXT("card_")) + ClsIds[int(M.C)], X + 20, Y + 1, 30, FLinearColor::White); P->Text(ELtFace::Body, { X + 58, Y + 22 }, FString::Printf(TEXT("%s%s, %s"), *Str(M.Name), M.You ? TEXT(" (you)") : TEXT(""), *Str(Classes[int(M.C)].Name)), 18, Bone, 0, 0); P->Text(ELtFace::Bold, { X + W - 18, Y + 22 }, M.Ready ? TEXT("Ready") : TEXT("Not ready"), 17, M.Ready ? Hex(0x7fe8b0) : Hex(0xffab5e), 2, 0);
		}
	}
	Y = Top + 206 + 16; const double Cw = (SheetW - 30) / 4; for (int32 I = 0; I < 4; I++) if (Button(FString(TEXT("cls_")) + ClsIds[I], SheetX + I * (Cw + 10), Y, Cw, 64, Str(Classes[I].Name), false, int32(Me->C) == I, FString(TEXT("card_")) + ClsIds[I])) Then([this, I] { FLtPrefs& F = FLtPrefs::Get(); F.Kind = Cls(I); F.Save(); H.Say(std::string("{\"t\":\"cls\",\"cls\":\"") + ClsIds[I] + "\"}"); H.Present(Cls(I), true); }); Y += 80;
	double X = SheetX; const auto Foot = [&](const TCHAR* Id, const TCHAR* T, bool bBig, double Wd) { const bool bHit = Button(Id, X, Y + (bBig ? 0 : 7), Wd, bBig ? 58 : 44, T, bBig); X += Wd + 12; return bHit; };
	const bool bReady = Me->Ready, bBots = R.Bots; if (Foot(TEXT("ready"), bReady ? TEXT("Not ready") : TEXT("Ready"), !bReady, 170)) Then([this, bReady] { H.Say(bReady ? "{\"t\":\"ready\",\"on\":false}" : "{\"t\":\"ready\",\"on\":true}"); });
	if (bHost && !R.Public) if (Foot(TEXT("bots"), bBots ? TEXT("Bots: on") : TEXT("Bots: off"), false, 120)) Then([this, bBots] { H.Say(bBots ? "{\"t\":\"bots\",\"on\":false}" : "{\"t\":\"bots\",\"on\":true}"); });
	if (Foot(TEXT("team"), TEXT("Switch crew"), false, 140)) Then([this] { H.Say("{\"t\":\"team\"}"); });
	if (!R.Public) if (Foot(TEXT("copy"), TEXT("Copy the code"), false, 156)) Then([this, C = Str(R.Code)] { FPlatformApplicationMisc::ClipboardCopy(*C); });
	if (Foot(TEXT("leave"), TEXT("Leave"), false, 110)) Then([this] { H.ToMenu(); }); Y += 58 + 34;
	if (P) { const double At = Clock / 8, Part = FMath::Frac(At), Was = P->A; P->A *= FMath::Clamp(FMath::Min(Part, 1 - Part) * 14, 0., 1.); const double Lead = FLtPen::Long(ELtFace::Bold, TEXT("Tip"), 17); P->Text(ELtFace::Bold, { SheetX + 2, Y - 8 }, TEXT("Tip"), 17, Brass, 0, 0); P->Text(ELtFace::Body, { SheetX + 14 + Lead, Y - 8 }, Tips[int32(At) % Tips.Num()], 17, Dim, 0, 0); P->A = Was; } // something to read while the others get ready
	Done(); if (P) P->A = 1;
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
		for (const Json& Q : J["top"].A) { Rows.Add(Read(Q)); bMineShown |= Rows.Last().bYou; } if (J["me"]) { Mine = Read(J["me"]); bMine = true; } Board = EBoard::Ready; BoardAge = 0; Roll = 0;
	});
	if (!R->ProcessRequest()) Board = EBoard::Failed;
}
// A build can come out while you play. The main menu says so, and the launcher fetches it.
void FLtMenu::News()
{
	if (H.Herald.IsEmpty() || H.Now - NewsAt < 300) return; NewsAt = H.Now; NewsAsked = MakeShared<bool>(true);
	const FHttpRequestRef R = FHttpModule::Get().CreateRequest(); R->SetURL(FString::Printf(TEXT("%s?t=%lld"), *H.Herald, FDateTime::UtcNow().ToUnixTimestamp())); R->SetVerb(TEXT("GET")); R->SetTimeout(20);
	R->OnProcessRequestComplete().BindLambda([this, W = TWeakPtr<bool>(NewsAsked)](FHttpRequestPtr, FHttpResponsePtr A, bool bOk)
	{
		if (!W.IsValid() || !bOk || !A || A->GetResponseCode() != 200) return; const TArray<uint8>& B = A->GetContent(); const Json J = Json::Parse(std::string_view(reinterpret_cast<const char*>(B.GetData()), size_t(B.Num())));
		if (J["game"].S == "last-tide-unreal") Newer = J["build"].Int() > LtBuild::Number ? J["build"].Int() : 0;
	});
	R->ProcessRequest();
}
void FLtMenu::BoardPage()
{
	Sheet(TEXT("board"), 1040); Head(TEXT("Leaderboard"), 62); Y -= 4; Line(ELtFace::Body, SheetX, TEXT("Lifetime kills in online matches. Practice does not count."), 19, Hex(0xb9ae98)); const double Top = Y + 14, High = 236, List = Top + High + 40, Hi = 319;
	if (Board == EBoard::Ready)
	{
		RollMost = FMath::Max(0, Rows.Num() - 3) * 53. - Hi;
		if (P)
		{
			static const int32 Who[3] = { 1, 0, 2 }; const double Cw = SheetW / 3; // second, first, third: the best stands in the middle, and higher
			for (int32 I = 0; I < 3; I++) if (Rows.IsValidIndex(Who[I]))
			{
				const FLtRow& Q = Rows[Who[I]]; const bool bFirst = !Who[I]; const double A = Ease((BoardAge - .06 * (2 - Who[I])) / .35), R = bFirst ? 72 : 57, M = SheetX + Cw * (I + .5), Cy = Top + (bFirst ? 74 : 92) + 18 * (1 - A), By = Top + 188; const FLinearColor Tone = Place[Who[I]]; const double Was = P->A; P->A *= A;
				for (int32 G = 14; G > 0; G--) P->Disc({ M, Cy }, R + G * 3, Fade(Tone, .015)); Face(Q.C, { M, Cy }, R, Tone); P->Disc({ M, Cy + R }, 21, Ink); P->Disc({ M, Cy + R }, 18, Tone); P->Text(ELtFace::Title, { M, Cy + R + 9 }, FString::FromInt(Q.Rank), 28, Ink, 1, 0);
				double Fs = bFirst ? 36 : 31; while (Fs > 16 && FLtPen::Long(ELtFace::Title, Q.Name, Fs) > Cw - 30) Fs--; P->Text(ELtFace::Title, { M, By + 14 }, Q.Name, Fs, Q.bYou ? Gold : Bone, 1, 0);
				const FString Kl = Commas(Q.Kills) + (Q.Kills == 1 ? TEXT(" kill") : TEXT(" kills")), Dm = Commas(Q.Damage) + TEXT(" damage"); const double L0 = FLtPen::Long(ELtFace::Bold, Kl, 20), L1 = FLtPen::Long(ELtFace::Body, Dm, 18), X = M - (L0 + 14 + L1) / 2; P->Text(ELtFace::Bold, { X, By + 43 }, Kl, 20, Tone, 0, 0); P->Text(ELtFace::Body, { X + L0 + 14, By + 43 }, Dm, 18, Hex(0xb9ae98), 0, 0); P->A = Was;
			}
			const double X = SheetX + 14, W = SheetW - 40; P->Rect(SheetX, Top + High + 4, SheetW, 1, Hex(0xfff3df, .14)); P->Text(ELtFace::Body, { X + 100, List - 10 }, TEXT("Fighter"), 16, Hex(0xb9ae98), 0, 0); P->Text(ELtFace::Body, { X + W - 190, List - 10 }, TEXT("Kills"), 16, Hex(0xb9ae98), 2, 0); P->Text(ELtFace::Body, { X + W - 6, List - 10 }, TEXT("Lifetime damage"), 16, Hex(0xb9ae98), 2, 0);
			P->Clip(SheetX - 8, List, SheetW + 16, Hi); for (int32 I = 3; I < Rows.Num(); I++) { const double Yy = List + (I - 3) * 53 - Roll; if (Yy + 53 > List && Yy < List + Hi) Row(Rows[I], X, Yy, W, 53, I < 12 ? Ease((BoardAge - .12 - .03 * I) / .25) : 1); } P->Unclip();
			if (Rows.Num() < 4) P->Text(ELtFace::Body, { SheetX + SheetW / 2, List + 90 }, TEXT("There is room here for more names."), 19, Hex(0xb9ae98), 1, 0);
			if (RollMost > 0) { const double Kn = FMath::Max(40., Hi * Hi / (Hi + RollMost)); P->Rect(SheetX + SheetW - 5, List, 3, Hi, Hex(0xfff3df, .08)); P->Rect(SheetX + SheetW - 5, List + (Hi - Kn) * Roll / RollMost, 3, Kn, Brass); }
		}
	}
	else { RollMost = 0; if (P) { FString More; const FString T = BoardSays(More); if (Board == EBoard::Failed || Board == EBoard::Early) More += TEXT(" Press Refresh to try again."); P->Text(ELtFace::Title, { Wide / 2, Top + 270 }, T, 44, Bone, 1, 0); P->Text(ELtFace::Body, { Wide / 2, Top + 304 }, More, 20, Hex(0xb9ae98), 1, 0); if (Board == EBoard::Asking) for (int32 I = 0; I < 3; I++) P->Disc({ Wide / 2 - 20 + I * 20, Top + 336 }, 4, Fade(Brass, .25 + .75 * FMath::Max(0., FMath::Sin(Clock * 4 - I * .8)))); } }
	Y = List + Hi + 14; if (P && Board == EBoard::Ready) { if (!bMine && !bMineShown) P->Text(ELtFace::Body, { SheetX + SheetW, Y + 34 }, TEXT("You are not on it yet. Finish a round online to join."), 18, Hex(0xd9b87c), 2, 0); else if (!bMineShown) Row(Mine, SheetX + 360, Y + 2, SheetW - 386, 53, 1); }
	if (Button(TEXT("back"), SheetX, Y, 150, 58, TEXT("Back"), true)) Then([this] { Shut(); }); if (Button(TEXT("refresh"), SheetX + 184, Y + 7, 140, 44, TEXT("Refresh"))) Then([this] { Ask(); }); Y += 58; Done();
}

// ---- Settings ----
void FLtMenu::SettingsPage()
{
	FLtPrefs& F = FLtPrefs::Get(); Sheet(TEXT("settings"), 860); Head(TEXT("Settings"), 50); static const TCHAR* Tabs[4] = { TEXT("Graphics"), TEXT("Keys"), TEXT("Sound"), TEXT("Game") };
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
		Level(TEXT("bright"), TEXT("Brightness"), F.Bright, .6, 1.6); const auto Look = [this] { FLtPrefs::Get().Save(); H.Apply(); };
		Label(TEXT("Quality")); if (const int32 N = Choice(TEXT("quality"), Cx, Y, Cw, { TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Ultra"), TEXT("Custom") }, F.Quality); N >= 0) { if (N == 4) F.Custom(); else F.Quality = N; Then(Look); } Y += 50;
		if (P) P->Rect(SheetX + 6, Y + 5, SheetW - 26, 1, Hex(0xfff3df, .14)); Y += 14;
		for (int32 I = 0; I < LtGfx::Count; I++) { const FLtGfx& Q = FLtPrefs::Gfx()[I]; Label(Q.Label); if (const int32 N = Choice(FString(TEXT("gfx_")) + Q.Id, Cx, Y, Cw, Q.Of, F.Has(I)); N >= 0) { F.Choose(I, N); Then(Look); } Y += 50; }
		Y += 6; Para(SheetX + 6, SheetW - 40, TEXT("Quality sets everything below it at once. Change one of them by itself and Quality becomes Custom. If fights are not smooth, lower Render resolution first, then Shadows."), 17, Dim);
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
	Line(ELtFace::Title, SheetX, E.Winner < 0 ? FString(TEXT("The sea takes everyone")) : Us < 0 ? FString(Crews[E.Winner]) + TEXT(" wins") : E.Winner == Us ? FString(TEXT("Your crew wins the match")) : FString(TEXT("Your crew is lost")), 56, Bone); Rule(SheetX, Y - 4, SheetW); Y += 14;
	Line(ELtFace::Title, SheetX, FString::Printf(TEXT("%d \u2013 %d"), H.Wins[0], H.Wins[1]), 34, Bone); Y += 6; Line(ELtFace::Body, SheetX, TEXT("Kills and damage in the last round"), 16, Dim); Y += 8;
	const double Cols[4] = { SheetX, SheetX + 250, SheetX + 520, SheetX + SheetW }; static const TCHAR* Heads[4] = { TEXT("Fighter"), TEXT("Class"), TEXT("Kills"), TEXT("Damage") }; if (P) for (int32 I = 0; I < 4; I++) P->Text(ELtFace::Body, { Cols[I], Y + 16 }, Heads[I], 16, Dim, I < 2 ? 0 : 2, 0); Y += 28;
	TArray<int32> Order; for (int32 I = 0; I < int32(FMath::Min(E.Stats.size(), G.Roster.size())); I++) Order.Add(I); Order.Sort([&E](int32 A, int32 B) { return E.Stats[A].Dealt > E.Stats[B].Dealt; });
	for (const int32 I : Order)
	{
		if (P) { const FLinearColor C = I == G.Me ? Bone : G.TeamOf(G.Roster[I].Team) ? Hex(0xffb3a4) : Hex(0xbfe2ff); const FString Q[4] = { Str(G.Roster[I].Name), Str(Classes[int(G.Roster[I].C)].Name), FString::FromInt(E.Stats[I].Kills), Commas(E.Stats[I].Dealt) }; if (I == G.Me) P->Stroke(TEXT("swash"), SheetX - 16, Y - 4, SheetW + 70, 37, Hex(0x74202a)); for (int32 K = 0; K < 4; K++) P->Text(I == G.Me ? ELtFace::Bold : ELtFace::Body, { Cols[K], Y + 21 }, Q[K], 19, C, K < 2 ? 0 : 2, 0); }
		Y += 32;
	}
	Y += 12; if (H.bNet) { Line(ELtFace::Body, SheetX, TEXT("Back to the lobby in a few seconds."), 17, Dim); Y += 10; if (Button(TEXT("tomenu"), SheetX, Y, 180, 44, TEXT("Leave room"))) Then([this] { H.ToMenu(); }); Y += 44; }
	else { if (Button(TEXT("again"), SheetX, Y, 200, 58, TEXT("Fight again"), true)) Then([this] { H.Wins[0] = H.Wins[1] = 0; H.StartBots(H.Mine); }); if (Button(TEXT("tomenu"), SheetX + 216, Y + 7, 180, 44, TEXT("Back to menu"))) Then([this] { H.ToMenu(); }); Y += 58; } Done();
}
