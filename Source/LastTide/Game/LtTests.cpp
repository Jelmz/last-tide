// The game playing itself, for the tests. Nothing here runs unless it is asked for when the game is started.
#include "LtHands.h"
#include "LtSay.h"
#include "LtFighter.h"
#include "LtMirror.h"
#include "LtPrefs.h"
#include "LtScreen.h"
#include "DynamicRHI.h"
#include "Framework/Application/SlateApplication.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "UnrealClient.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include "Windows/MinWindows.h"
#include "Windows/HideWindowsPlatformTypes.h"
#endif
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
static const TCHAR* Places[3] = { TEXT("menu"), TEXT("lobby"), TEXT("play") };

void ALtHands::TestBegin()
{
	const TCHAR* L = FCommandLine::Get(); FString Who, S; FParse::Value(L, TEXT("-ltout="), Out);
	if (FParse::Value(L, TEXT("-ltdo="), S)) { bScript = true; bReal = FParse::Param(L, TEXT("lthands")); if (!FFileHelper::LoadFileToStringArray(Do, *S)) LT_SAY(Error, TEXT("LT no steps in %s"), *S); return; }
	if (FParse::Value(L, TEXT("-ltfilm="), S, false)) { FilmBegin(S); return; }
	if (!FParse::Value(L, TEXT("-ltplay="), Who)) return; bScript = true;
	if (FParse::Value(L, TEXT("-ltshots="), S, false)) { TArray<FString> P; S.ParseIntoArray(P, TEXT(",")); for (const FString& Q : P) Shots.Add(FCString::Atod(*Q)); } Left = Shots;
	for (int32 I = 0; I < 4; I++) if (Who == ClsIds[I] || Who == TEXT("all")) Queue.Add(Cls(I)); if (Queue.IsEmpty()) Queue.Add(Cls::Mill);
}
void ALtHands::Test(float Dt) { if (bFilm) Filming(); else if (Do.Num()) Steps(Dt); else Script(Dt); }
void ALtHands::Shoot(const FString& Name) const { FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Film") / Name + TEXT(".png"), true, false); }

// A hidden game has a pointer of its own. A test may only move that one, never the pointer of whoever is using the computer, so it first makes sure they are two.
static double Apart = 1e9; static int32 Looked = 0;
static void LookAtPointer()
{
#if PLATFORM_WINDOWS
	if (Looked >= 20) return; POINT O{}; const bool bGot = ::GetCursorPos(&O) != 0; const FVector2D S = FSlateApplication::Get().GetCursorPos(); Apart = FMath::Min(Apart, bGot ? FMath::Max(FMath::Abs(S.X - O.x), FMath::Abs(S.Y - O.y)) : 0.);
	if (++Looked == 20) LT_SAY(Display, TEXT("LT the test has %s"), Apart > 3 ? TEXT("a pointer of its own") : TEXT("no pointer of its own, so it leaves it alone"));
#else
	Apart = 0; Looked = 20;
#endif
}
// With -lthands the mouse and keys go in where Windows would put them, so that everything between there and the game is tested too.
void ALtHands::Hand(const FVector2D& To)
{
	if (!bReal) { Mouse = To; return; } const FGeometry& Geo = Screen->GetCachedGeometry(); const FVector2D P(Geo.LocalToAbsolute(To * (Geo.GetLocalSize().Y / 1080)));
	static FVector2D Was = P; FSlateApplication::Get().ProcessMouseMoveEvent(FPointerEvent(FSlateApplication::CursorPointerIndex, P, Was, TSet<FKey>(), EKeys::Invalid, 0, FModifierKeysState())); Was = P; if (Apart > 3 && Looked >= 20) FSlateApplication::Get().SetCursorPos(P);
}
void ALtHands::Finger(const FKey& K, bool bDown)
{
	FSlateApplication& A = FSlateApplication::Get(); const FGeometry& Geo = Screen->GetCachedGeometry(); const FVector2D P(Geo.LocalToAbsolute(Mouse * (Geo.GetLocalSize().Y / 1080))); TSet<FKey> On; if (bDown) On.Add(K);
	if (K.IsMouseButton()) { const FPointerEvent E(FSlateApplication::CursorPointerIndex, P, P, On, K, 0, FModifierKeysState()); if (bDown) A.ProcessMouseButtonDownEvent(nullptr, E); else A.ProcessMouseButtonUpEvent(E); }
	else { const FKeyEvent E(K, FModifierKeysState(), 0, false, 0, 0); if (bDown) A.ProcessKeyDownEvent(E); else A.ProcessKeyUpEvent(E); }
}
// One line at a time, the way a person would: the mouse goes to a button and presses it.
void ALtHands::Steps(float Dt)
{
	if (bReal) LookAtPointer();
	if (bFighting) Fight(Dt); if (Lift.IsValid()) { Finger(Lift, false); Lift = EKeys::Invalid; } if (DoAt >= Do.Num()) return; const FString L = Do[DoAt].TrimStartAndEnd(); FString C, A; if (!L.Split(TEXT(" "), &C, &A)) C = L; const double T = Now; if (DoFrom < 0) DoFrom = T; const double Been = T - DoFrom;
	const auto Next = [this] { DoAt++; DoFrom = -1; }; const auto Fail = [this, &L](const FString& Why) { LT_SAY(Display, TEXT("LT FAILED at '%s': %s | on the page: %s"), *L, *Why, *Menu->Said()); DoAt = Do.Num(); Quit(); };
	if (C.IsEmpty() || C.StartsWith(TEXT("#"))) Next();
	else if (C == TEXT("wait")) { if (Been >= FCString::Atod(*A)) Next(); }
	else if (C == TEXT("shot")) { Shoot(Out + TEXT("_") + A); Next(); }
	else if (C == TEXT("over") || C == TEXT("click") || C == TEXT("hold")) // hold: keep the button down, for sliders
	{
		FString Id = A, K; double Along = .5; if (A.Split(TEXT(" "), &Id, &K)) Along = FCString::Atod(*K); FVector2D P;
		if (!Menu->Spot(Id, P)) { if (Been > 5) Fail(TEXT("no such button")); return; } Hand(P + FVector2D((Along - .5) * 300, 0)); if (C == TEXT("over")) { Next(); return; }
		if (Been > .15) { if (bReal) { Finger(EKeys::LeftMouseButton, true); Lift = EKeys::LeftMouseButton; } else bPress = true; LT_SAY(Display, TEXT("LT %s %s"), *C, *Id); Next(); }
	}
	else if (C == TEXT("away")) { Hand(FVector2D(Eye.Wide / 2, 300)); if (Been > .15) Next(); } // held for a moment: with no real mouse behind it, one move alone is taken back
	else if (C == TEXT("down")) { Finger(FKey(*A), true); Next(); } else if (C == TEXT("up")) { Finger(FKey(*A), false); Next(); } else if (C == TEXT("tap")) { Lift = FKey(*A); Finger(Lift, true); Next(); }
	else if (C == TEXT("aim")) { FString Dx, Dy; A.Split(TEXT(" "), &Dx, &Dy); const lt::ViewUnit& U = Game.Shown.U[FMath::Clamp(int32(FCString::Atoi(*Dx)), 0, int32(Game.Shown.U.size()) - 1)]; Hand(Eye.Screen(LtLook::At(U.X, U.Y, FCString::Atod(*Dy)))); if (Been > .15) Next(); } // aim 1 1: at fighter 1, one tile up
	else if (C == TEXT("type")) { for (const TCHAR Q : A) if (bReal) FSlateApplication::Get().ProcessKeyCharEvent(FCharacterEvent(Q, FModifierKeysState(), 0, false)); else Menu->Type(Q); Next(); }
	else if (C == TEXT("back")) { for (int32 I = 0; I < FCString::Atoi(*A); I++) if (bReal) FSlateApplication::Get().ProcessKeyCharEvent(FCharacterEvent(8, FModifierKeysState(), 0, false)); else Menu->Type(8); Next(); }
	else if (C == TEXT("enter")) { if (bReal) FSlateApplication::Get().ProcessKeyCharEvent(FCharacterEvent(13, FModifierKeysState(), 0, false)); else Menu->Type(13); Next(); }
	else if (C == TEXT("esc")) { Menu->Escape(); Next(); }
	else if (C == TEXT("bind")) { Menu->Bound(FKey(*A)); Next(); }
	else if (C == TEXT("fight")) { bFighting = A != TEXT("off"); if (!bFighting) { Game.LetGo(Side::Right); Game.StopRun(); } Next(); }
	else if (C == TEXT("until"))
	{
		FString W = A, Most; double Max = 60; if (A.Split(TEXT(" "), &W, &Most)) Max = FCString::Atod(*Most); bool bThere = false;
		for (int32 I = 0; I < 3; I++) if (W == Places[I]) bThere = int32(Stage) == I; if (W == TEXT("over")) bThere = bFinished; else if (W == TEXT("newer")) bThere = Menu->Newer > 0; else if (W == TEXT("fresh")) bThere = Stage == ELtStage::Play && !bFinished && Game.bAny; else if (W == TEXT("result")) bThere = Menu->Over == FLtMenu::EOver::Result; else if (W == TEXT("dead")) bThere = Stage == ELtStage::Play && Game.bAny && !Game.bOwn; else if (W == TEXT("fighting")) bThere = Stage == ELtStage::Play && Game.Shown.K > 1; else if (W == TEXT("note")) bThere = !Menu->Note.IsEmpty() && !Menu->Note.StartsWith(TEXT("Connecting"));
		if (bThere) { LT_SAY(Display, TEXT("LT reached %s after %.1f s"), *W, Been); Next(); } else if (Been > Max) Fail(TEXT("never happened"));
	}
	else if (C == TEXT("say"))
	{
		FString Crew; for (const Seat& Q : Game.Roster) Crew += FString::Printf(TEXT(" %s%s/%s/%d"), UTF8_TO_TCHAR(Q.Name.c_str()), Q.Bot ? TEXT("*") : TEXT(""), ANSI_TO_TCHAR(ClsIds[int(Q.C)]), Q.Team);
		LT_SAY(Display, TEXT("LT %s | %s net %d | round %d, %d to %d of %d | you %d | banner '%s' | note '%s' | members %d%s |%s"), *A, Places[int(Stage)], bNet, Round, Wins[0], Wins[1], Goal, Game.Me, *Banner, *Menu->Note, int32(Lobby.Members.size()), Lobby.Bots ? TEXT("") : TEXT(" no bots"), *Crew);
		LT_SAY(Display, TEXT("LT %s | heard %d, sent %d, corrections %d, large %d, worst %.2f tiles, others drawn %.0f ms late, teleports %d, %.0f frames a second, game code %.2f ms, processor %.1f ms, graphics card %.1f ms"), *A, Heard, Steps_, Fixes, BigFixes, WorstFix, Game.Delay * 1000, Jumps, Fps, Spent / Frames, FPlatformTime::ToMilliseconds(FMath::Max(GGameThreadTime, GRenderThreadTime)), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)));
	}
	else if (C == TEXT("lens")) // is a place on the ground where the game thinks it is on the screen?
	{
		int32 W = 1, H = 1; GetViewportSize(W, H); double Off = 0; for (int32 I = 0; I < 9; I++) { const FVector At = Focus + FVector((I % 3 - 1) * 700, (I / 3 - 1) * 700, 0); if (((At - Eye.P) | Eye.F) < 200) continue; /* behind the camera */ FVector2D S; if (ProjectWorldLocationToScreen(At, S)) Off = FMath::Max(Off, FVector2D::Distance(S * (1080. / H), Eye.Screen(At))); else Off = 1e9; }
		LT_SAY(Display, TEXT("LT %s, %d by %d: aim is off by %.2f points at most"), *A, W, H, Off); if (Off > 2) { Fail(TEXT("the mouse would miss")); return; } Next(); return;
	}
	else if (C == TEXT("stand")) { FString Dx, Dy; A.Split(TEXT(" "), &Dx, &Dy); if (Local && Local->Game) { Local->Game->Units[0].X = FCString::Atod(*Dx); Local->Game->Units[0].Y = FCString::Atod(*Dy); } if (Been > .1) Next(); return; } // practice room only
	else if (C == TEXT("bots")) { StartBots(Cls(FMath::Clamp(FCString::Atoi(*A), 0, 3))); Next(); return; }
	else if (C == TEXT("bare")) { bBare = A != TEXT("off"); Next(); return; } // no display, for a picture
	else if (C == TEXT("place")) // place 1 .8 -.3: one more fighter on the menu's stage, so far to the right and so far back
	{
		TArray<FString> Q; A.ParseIntoArray(Q, TEXT(" ")); if (Q.Num() < 3) { Fail(TEXT("who, how far right, how far back?")); return; } const Cls K = Cls(FMath::Clamp(FCString::Atoi(*Q[0]), 0, 3));
		if (Posed.IsEmpty()) StageUp(K); else { ALtFighter* N = GetWorld()->SpawnActor<ALtFighter>(); N->Setup(K, 0, false); N->FollowTick(this); Fighters.Add(N); } Posed.Add(FVector2D(FCString::Atod(*Q[1]), FCString::Atod(*Q[2]))); Next(); return;
	}
	else if (C == TEXT("zoom")) { Zoom = FCString::Atod(*A); Next(); return; } // .3 is close by
	else if (C == TEXT("mirror")) { if (Mirror) Mirror->bAllowed = A != TEXT("off"); Next(); return; }
	else if (C == TEXT("gfx")) // gfx shadows 0: one part of the picture; gfx quality 3: all of them at once
	{
		FString K, V; FLtPrefs& F = FLtPrefs::Get(); if (!A.Split(TEXT(" "), &K, &V)) { Fail(TEXT("which part, and how much?")); return; }
		bool bKnown = K == TEXT("quality"); if (bKnown) F.Quality = FMath::Clamp(FCString::Atoi(*V), 0, 4); for (int32 I = 0; I < LtGfx::Count; I++) if (K == FLtPrefs::Gfx()[I].Id) { F.Choose(I, FCString::Atoi(*V)); bKnown = true; }
		if (!bKnown) { Fail(TEXT("no such part")); return; } Apply(); Next(); return;
	}
	else if (C == TEXT("do")) { ConsoleCommand(A); Next(); return; }
	else if (C == TEXT("measure")) // measure NAME SECONDS: how long a frame takes, on average and at worst
	{
		FString Name, For; if (!A.Split(TEXT(" "), &Name, &For)) { Name = A; For = TEXT("3"); } static double Tick = 0; const double Real_ = FPlatformTime::Seconds();
		static TArray<FString> Lagged; const double One = Real_ - Tick; if (Been <= 0) { Lagged.Reset(); MeasGpu = MeasCpu = MeasWall = MeasWorst = 0; MeasN = 0; Tick = Real_; return; }
		MeasGpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)); MeasCpu += FPlatformTime::ToMilliseconds(FMath::Max(GGameThreadTime, GRenderThreadTime)); MeasWall += Real_ - Tick; MeasWorst = FMath::Max(MeasWorst, Real_ - Tick); Tick = Real_; MeasN++;
		if (One > .016) Lagged.Add(FString::Printf(TEXT("+%.2fs %.0f ms (game %.1f, drawing %.1f, sending %.1f, card %.1f)"), Been, One * 1000, FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GRHIThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0))));
		if (Been > FCString::Atod(*For)) { LT_SAY(Display, TEXT("LT speed %-22s %5.1f frames a second, graphics %5.2f ms, processor %5.2f ms, slowest frame %4.0f ms"), *Name, MeasN / FMath::Max(.001, MeasWall), MeasGpu / MeasN, MeasCpu / MeasN, MeasWorst * 1000); for (int32 I = 0; I < FMath::Min(6, Lagged.Num()); I++) LT_SAY(Display, TEXT("LT slow %s %s"), *Name, *Lagged[I]); if (Lagged.Num() > 6) LT_SAY(Display, TEXT("LT slow %s and %d more"), *Name, Lagged.Num() - 6); Next(); } return;
	}
	else if (C == TEXT("spots")) { LT_SAY(Display, TEXT("LT buttons: %s"), *Menu->Said()); Next(); return; }
	else if (C == TEXT("me")) { const TCHAR* Over[] = { TEXT("no page"), TEXT("Esc page"), TEXT("private"), TEXT("board"), TEXT("settings"), TEXT("result") }; const FVector2D P = Game.Shown.U.empty() ? FVector2D::ZeroVector : FVector2D(Game.Shown.U[0].X, Game.Shown.U[0].Y); LT_SAY(Display, TEXT("LT %s | at %.1f %.1f, %d teleports, damage %.0f, slots %d %d, locked %d, %s, name '%s', mouse %.0f %.0f, sound %s"), *A, P.X, P.Y, Jumps, Tally.Sum, Game.Use.Left, Game.Use.Right, Game.Locked, Over[int32(Menu->Over)], *FLtPrefs::Get().Name, Mouse.X, Mouse.Y, FLtPrefs::Get().bMute ? TEXT("off") : TEXT("on")); Next(); return; }
	else if (C == TEXT("quit")) { LT_SAY(Display, TEXT("LT all %d steps done"), Do.Num()); DoAt = Do.Num(); Quit(); return; }
	else Fail(TEXT("not a step"));
	if (C == TEXT("say")) Next();
}
// Goes for the nearest enemy with everything there is.
void ALtHands::Fight(float Dt)
{
	if (Stage != ELtStage::Play || !Game.bOwn || Menu->Over != FLtMenu::EOver::None) return; const View& V = Game.Shown; const ViewUnit& Me = V.U[Game.Me]; double Best = 1e9; const ViewUnit* T = nullptr;
	for (int32 I = 0; I < int32(V.U.size()); I++) if (V.U[I].Is(Alive) && Game.TeamOf(Game.Roster[I].Team) == 1) { const double D = std::hypot(V.U[I].X - Me.X, V.U[I].Y - Me.Y); if (D < Best) { Best = D; T = &V.U[I]; } }
	if (!T) return; Mouse = Eye.Screen(LtLook::At(T->X, T->Y, 1)); Mouse.X = FMath::Clamp(Mouse.X, 20., Eye.Wide - 20); Mouse.Y = FMath::Clamp(Mouse.Y, 20., 1060.);
	FightAt += Dt; if (FightAt < .45) return; FightAt = 0; Game.LetGo(Side::Right); Game.StopRun(); const int32 N = Classes[int(Mine)].Skills, K = Best > 16 ? (FMath::FRand() < .5 ? 0 : -1) : FMath::RandHelper(N);
	if (K < 0) Game.StartRun(); else { Game.Use.Right = K; Game.StartCast(Side::Right); }
}

// Plays the practice room by itself: every skill at the dummy in turn, then a chain of teleports, then a run, taking pictures on the way.
void ALtHands::Script(float Dt)
{
	const double Lead = 4, Each = 2.4, T = Now - From - Lead; const int32 N = Classes[int(Mine)].Skills; const View& V = Game.Shown;
	while (Left.Num() && Now - From >= Left[0]) { Shoot(FString::Printf(TEXT("%s_%s_%05.2f"), *Out, ANSI_TO_TCHAR(ClsIds[int(Mine)]), Left[0])); Left.RemoveAt(0); }
	if (Game.Predicting() && V.U.size() > 1) { const FVector2D P(V.U[0].X, V.U[0].Y); if (Dt > 0 && !LastPos.IsZero()) { const double G = FVector2D::Distance(P, LastPos) / Dt; if (G < 60) WorstGap = FMath::Max(WorstGap, G); } LastPos = P; }
	static const double Stop = [] { float Q = 0; FParse::Value(FCommandLine::Get(), TEXT("-ltstop="), Q); return double(Q); }(); if (Stop > 0 && Now - From > Stop) { LT_SAY(Display, TEXT("LT started and stopped cleanly")); ConsoleCommand(TEXT("quit")); return; }
	if (T < 0 || V.U.size() < 2) { Mouse = FVector2D(Eye.Wide / 2, 300); if (bRoom && Mine == Cls::Sea && T > -3 && T < -2.5) { Local->Game->Units[0].X = .2; Local->Game->Units[0].Y = -.2; } return; }
	static bool bAsked = false; if (!bAsked && T > .5 && FParse::Param(FCommandLine::Get(), TEXT("ltprofile"))) { bAsked = true; ConsoleCommand(TEXT("r.ProfileGPU.ShowUI 0")); ConsoleCommand(TEXT("ProfileGPU")); }
	const double Clock = FPlatformTime::Seconds(); if (Real > 0) { Seen++; Pace += Clock - Real; Slow = FMath::Max(Slow, Clock - Real); if (Clock - Real > .045) LT_SAY(Display, TEXT("LT hitch %.0f ms at %.2f"), (Clock - Real) * 1000, Now - From); Gpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)); Cpu += FPlatformTime::ToMilliseconds(FMath::Max(GGameThreadTime, GRenderThreadTime)); } Real = Clock;
	if (!bRoom) { if (Left.IsEmpty() && T > 60) { LT_SAY(Display, TEXT("LT bots t %.1f rounds %d %d game %.3f ms a frame, %.0f frames a second, slowest %.0f ms"), T, Wins[0], Wins[1], Spent / Frames, Seen / FMath::Max(.001, Pace), Slow * 1000); ConsoleCommand(TEXT("quit")); } return; }
	const FVector2D You(V.U[0].X, V.U[0].Y), Foe(V.U[1].X, V.U[1].Y); const int32 S = int32(T / Each); const double In = FMath::Fmod(T, Each); FVector2D Aim = Foe;
	if (S < N - 1) { if (S != Turn) { Turn = S; Game.Use.Right = S + 1; Game.StartCast(Side::Right); } if (In > 1.5) Game.LetGo(Side::Right); }
	else if (S == N - 1) { if (S != Turn && In > .1) { Turn = S; Game.Use.Right = 0; Game.StartCast(Side::Right); } Aim = Foe + FVector2D(FMath::Cos(T * 2), FMath::Sin(T * 2)) * 7; if (In > 2.1) Game.LetGo(Side::Right); }
	else if (S <= N) { if (S != Turn) { Turn = S; Game.StartRun(); } Aim = You + FVector2D(FMath::Cos(T * 1.6), FMath::Sin(T * 1.6)) * 6; }
	else
	{
		FString D; for (int32 I = 0; I < N - 1; I++) D += FString::Printf(TEXT(" %s %d"), ANSI_TO_TCHAR(SkillIds[int(Classes[int(Mine)].S[I + 1].Id)]), FMath::RoundToInt32(Dealt[I]));
		LT_SAY(Display, TEXT("LT played %s:%s | teleports %d | fastest step %.1f tiles a second | game code %.3f ms a frame"), ANSI_TO_TCHAR(ClsIds[int(Mine)]), *D, Jumps, WorstGap, Spent / Frames);
		if (Seen) LT_SAY(Display, TEXT("LT speed: %.0f frames a second, graphics card %.2f ms, processor %.2f ms, slowest frame %.0f ms"), Seen / Pace, Gpu / Seen, Cpu / Seen, Slow * 1000); Seen = 0; Pace = Gpu = Cpu = Slow = Real = 0;
		if (Queue.Num()) { const Cls K = Queue[0]; Queue.RemoveAt(0); From = Now; Left = Shots; Turn = -1; Jumps = 0; WorstGap = 0; LastPos = FVector2D::ZeroVector; for (double& Q : Dealt) Q = 0; StartRoom(K); } else ConsoleCommand(TEXT("quit"));
		return;
	}
	Mouse = Eye.Screen(LtLook::At(Aim.X + Game.Glide.X, Aim.Y + Game.Glide.Y, FVector2D::Distance(Aim, Foe) < .01 ? 1 : 0));
}
