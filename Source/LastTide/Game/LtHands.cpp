#include "LtHands.h"
#include "LtBuild.h"
#include "HAL/PlatformProcess.h"
#include "Misc/Paths.h"
#include "LtSay.h"
#include "LtFighter.h"
#include "LtFx.h"
#include "LtMirror.h"
#include "LtNoise.h"
#include "LtPrefs.h"
#include "LtScreen.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
namespace
{
	const FVector CamDir = FVector(.4545, .4545, .766); constexpr double HalfFov = 15;
	const FVector2D Stand(-66, 10.2); // among the lilies on the west shore, between the wrecks and a lit chapel: where whoever you pick in the menu stands
	const FVector StandFrom = LtLook::At(-61.45, 15.95, 1.35), StandTo = LtLook::At(-65.83, 10.05, 1.93); // seen from low down, looking straight into the sunset
	const double Back[4] = { 0, 0, 1.75, 1.25 }; // tiles further away for those with a tall staff
	FString Str(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
	std::string Std(const FString& S) { return std::string(TCHAR_TO_UTF8(*S)); }
	double Toward(double A, double B, double D) { return A < B ? FMath::Min(B, A + D) : FMath::Max(B, A - D); }
	const FLinearColor Bone(FColor(0xff, 0xf3, 0xdf));
	const Random Rnd = []() { return double(FMath::FRand()) * .999999; };
	void Set(const TCHAR* Name, double V) { if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(Name)) C->Set(*FString::SanitizeFloat(V, 0), ECVF_SetByConsole); else LT_SAY(Warning, TEXT("LT no setting %s"), Name); }
}

ALtMode::ALtMode() { PlayerControllerClass = ALtHands::StaticClass(); DefaultPawnClass = nullptr; SpectatorClass = nullptr; HUDClass = nullptr; }
ALtHands::ALtHands() { bShowMouseCursor = true; bAutoManageActiveCameraTarget = false; PrimaryActorTick.TickGroup = TG_PrePhysics; }

void ALtHands::BeginPlay()
{
	Super::BeginPlay(); FLtPrefs::Get().Load(); Menu = MakeUnique<FLtMenu>(*this); Wall = FPlatformTime::Seconds();
	// Set here and not only in the project's settings, because the engine's quality levels write over those when the game starts.
	const TPair<const TCHAR*, float> Looks[] = {
		// A drawn shadow has one clean edge: plenty of detail, and no grainy softening.
		{ TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), 0 }, { TEXT("r.Shadow.Virtual.SMRT.RayCountLocal"), 0 }, { TEXT("r.TSR.History.ScreenPercentage"), 100 },
		// Mist and bounce light change slowly across a drawn picture, so they are worked out coarsely.
		{ TEXT("r.VolumetricFog.GridPixelSize"), 16 }, { TEXT("r.VolumetricFog.GridSizeZ"), 64 }, { TEXT("r.VolumetricFog.HistoryMissSupersampleCount"), 1 },
		{ TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"), 32 }, { TEXT("r.Lumen.ScreenProbeGather.TracingOctahedronResolution"), 8 }, { TEXT("r.Lumen.TranslucencyVolume.GridPixelSize"), 64 }, { TEXT("r.LumenScene.SurfaceCache.CardCaptureRefreshFraction"), .06f },
		{ TEXT("r.Lumen.ScreenProbeGather.IntegrateDownsampleFactor"), 2 }, { TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO.DownsampleFactor"), 2 }, { TEXT("r.LumenScene.DirectLighting.UpdateFactor"), 64 } };
	for (const auto& Q : Looks) Set(Q.Key, Q.Value);
	World = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Look/World.World"));
	Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->bConstrainAspectRatio = false; Cam->GetCameraComponent()->bOverrideAspectRatioAxisConstraint = true; Cam->GetCameraComponent()->SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV); /* the angle handed over is the one across, whatever the shape of the screen */ SetViewTarget(Cam);
	Hero = NewObject<UPointLightComponent>(Cam); Hero->SetMobility(EComponentMobility::Movable); Hero->bUseInverseSquaredFalloff = false; Hero->LightFalloffExponent = 2.2f; Hero->SetAttenuationRadius(945); Hero->SetLightColor(FLinearColor(1, .64f, .39f)); Hero->SetIntensity(0); Hero->SetCastShadows(false); Hero->VolumetricScatteringIntensity = 0; Hero->SetLightingChannels(true, true, false); Hero->RegisterComponent();
	Sun = NewObject<UStaticMeshComponent>(Cam); Sun->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); Sun->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Look/X_Sun.X_Sun"))); Sun->SetCollisionEnabled(ECollisionEnabled::NoCollision); Sun->SetCastShadow(false); Sun->bVisibleInRayTracing = false; Sun->bAffectDynamicIndirectLighting = false; Sun->RegisterComponent();
	{ // a sheet far out over the sea, square to the menu's camera and just off the middle of its picture
		const FVector F = (StandTo - StandFrom).GetSafeNormal(), R = FVector::CrossProduct(FVector::UpVector, F).GetSafeNormal(), U = FVector::CrossProduct(F, R); const double T = FMath::Tan(FMath::DegreesToRadians(HalfFov));
		Sun->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXY(R, -U).ToQuat(), StandFrom + (F - R * .03 * T * 16 / 9 - U * .02 * T) * 26000, FVector(176)));
	}
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It) if (UPointLightComponent* L = Cast<UPointLightComponent>(It->GetLightComponent())) { Lamps.Add(L); Lit.Add(L->Intensity); }
	float Lampish = 1; if (FParse::Value(FCommandLine::Get(), TEXT("-ltlamps="), Lampish)) for (float& Q : Lit) Q *= Lampish; // -ltlamps=3 to try them brighter
	Mirror = GetWorld()->SpawnActor<ALtMirror>(); Fx = GetWorld()->SpawnActor<ALtFx>(); Fx->Ready(); Noise = NewObject<ULtNoise>(this); Noise->Begin(GetWorld());
	for (const char* S : SkillIds) { const FString N(S); if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Screen/i_%s.i_%s"), *N, *N))) Icons.Add(N, T); }
	for (const TCHAR* N : { TEXT("logo"), TEXT("logo_wet"), TEXT("logo_foam"), TEXT("stroke"), TEXT("swash"), TEXT("rule") }) if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Screen/i_%s.i_%s"), N, N))) Icons.Add(N, T);
	for (const char* S : ClsIds) { const FString N = FString(TEXT("card_")) + S; if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Screen/i_%s.i_%s"), *N, *N))) Icons.Add(N, T); }
	Game.OnEvent = [this](const lt::Event& E, const Snapshot& S) { Happened(E, S); };
	Game.Pick = [this]() { int32 I = PickAt(Mouse); if (I < 0 && std::hypot(Game.Glide.X, Game.Glide.Y) > .3) { const FVector2D G = Ground(Mouse) - FVector2D(Game.Glide.X, Game.Glide.Y); I = PickAt(Eye.Screen(LtLook::At(G.X, G.Y))); } return I; }; // while the camera is still coming after a teleport, whoever will be under the mouse when it gets there
	Game.Aim = [this]() { const FVector2D G = Ground(Mouse); return Vec{ G.X - Game.Glide.X, G.Y - Game.Glide.Y }; }; // measured from where you are, not from the camera
	SAssignNew(Screen, SLtScreen, this); Screen->SetVisibility(EVisibility::HitTestInvisible);
	if (UGameViewportClient* V = GetWorld()->GetGameViewport()) { V->AddViewportWidgetContent(Screen.ToSharedRef(), 5); V->SetMouseCaptureMode(EMouseCaptureMode::NoCapture); V->SetHideCursorDuringCapture(false); }
#if UE_BUILD_SHIPPING
	Herald = LtBuild::News;
#endif
	FParse::Value(FCommandLine::Get(), TEXT("-ltfeed="), Herald); if (FParse::Value(FCommandLine::Get(), TEXT("-ltlauncher="), Launcher) && !FPaths::FileExists(Launcher)) Launcher.Reset();
	LT_SAY(Display, TEXT("LT build %d%s"), LtBuild::Number, Launcher.IsEmpty() ? TEXT("") : TEXT(", from the launcher")); TestBegin(); Apply();
	FString Try; if (FParse::Value(FCommandLine::Get(), TEXT("-ltset="), Try, false)) // -ltset=name:value,name:value, to compare settings without building again
	{
		TArray<FString> P; Try.ParseIntoArray(P, TEXT(",")); for (const FString& Q : P) { FString K, V; if (Q.Split(TEXT(":"), &K, &V)) { Set(*K, FCString::Atod(*V)); LT_SAY(Display, TEXT("LT set %s to %s"), *K, *V); } }
	}
	if (Queue.Num()) { const Cls K = Queue[0]; Queue.RemoveAt(0); if (FParse::Param(FCommandLine::Get(), TEXT("ltbots"))) StartBots(K); else StartRoom(K); } else ToMenu();
}
void ALtHands::EndPlay(const EEndPlayReason::Type Why)
{
	FLtPrefs::Get().Save(); Line.Close(); if (UGameViewportClient* V = GetWorld()->GetGameViewport(); V && Screen) V->RemoveViewportWidgetContent(Screen.ToSharedRef());
	Screen.Reset(); Menu.Reset(); Local.reset(); Super::EndPlay(Why);
}
void ALtHands::Quit() { FLtPrefs::Get().Save(); Line.Close(); ConsoleCommand(TEXT("quit")); }
void ALtHands::Renew()
{
	LT_SAY(Display, TEXT("LT over to the launcher")); if (FPlatformProcess::CreateProc(*FPaths::ConvertRelativePathToFull(Launcher), TEXT("--play"), true, false, false, nullptr, 0, nullptr, nullptr).IsValid()) Quit(); else Menu->Note = TEXT("The launcher would not start. Close the game and open it yourself.");
}

// ---- Settings ----
// The first start on a computer. The menu is drawn like the match and is nearly as heavy, so timing it for a moment tells which level will keep a fight smooth. Whoever chooses a level first is left alone.
void ALtHands::Suit(double Raw)
{
	FLtPrefs& F = FLtPrefs::Get(); static double Watched = 0; static TArray<double> Readings; static const bool bTry = FParse::Param(FCommandLine::Get(), TEXT("ltsuit"));
	if (F.bSuited || F.Quality != 3 || Stage != ELtStage::Menu || (bScript && !bTry)) return;
	if (Watched == 0) { Set(TEXT("r.VSync"), 0); Set(TEXT("t.MaxFPS"), 0); } // a held-back card looks like a weak one
	Watched += FMath::Min(Raw, .25); if (Watched < 4) return; const double Card = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)); Readings.Add(Card > .1 ? Card : Raw * 1000); if (Watched < 6 || Readings.Num() < 8) return;
	Readings.Sort(); const double Mid = Readings[Readings.Num() / 8]; // the quicker frames, because other programs only ever make it slower
	 static const double Heavier[4] = { .6, 1, 1.35, 1.65 }; int32 Q = 3; while (Q > 0 && Mid * Heavier[Q] > 13) Q--; // a busy fight at each level next to this menu at the highest (Tools/tests/levels.txt), and 13 ms is about 75 frames a second
	F.bSuited = true; F.Quality = Q; F.Save(); if (!bScript) { Set(TEXT("r.VSync"), F.VSync); Set(TEXT("t.MaxFPS"), F.MaxFps); }
	LT_SAY(Display, TEXT("LT the menu takes this card %.1f ms, so the picture is set to level %d"), Mid, Q); if (Q != 3) Apply();
}
void ALtHands::Levels()
{
	const FLtPrefs& F = FLtPrefs::Get(); Noise->Master = F.bMute ? 0 : F.Master; Noise->Tune = F.Music; Noise->Fight = F.Sfx;
	FPostProcessSettings& P = Cam->GetCameraComponent()->PostProcessSettings; P.bOverride_AutoExposureBias = true; P.AutoExposureBias = FMath::Log2(F.Bright); P.bOverride_BloomIntensity = !F.Has(LtGfx::Bloom); P.BloomIntensity = 0;
}
void ALtHands::Apply()
{
	const FLtPrefs& F = FLtPrefs::Get(); Levels(); Held = -1; Drawn = 0;
	const int32 Sh = F.Has(LtGfx::Shadows), Ed = F.Has(LtGfx::Edges), Mo = F.Has(LtGfx::Model); static const double Bias[5] = { 0, 0, -.5, -1.25, -2 }; static const int32 Way[5] = { 0, 1, 2, 4, 4 };
	Set(TEXT("r.ShadowQuality"), Sh ? 5 : 0); Set(TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"), Bias[Sh]); Set(TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving"), Bias[Sh]); Set(TEXT("r.Shadow.Virtual.PageMarkingPixelStrideX"), Sh > 1 ? 1 : 2); Set(TEXT("r.Shadow.Virtual.PageMarkingPixelStrideY"), Sh > 1 ? 1 : 2);
	Set(TEXT("r.DynamicGlobalIlluminationMethod"), 0); Set(TEXT("r.ReflectionMethod"), 0); Set(TEXT("r.VolumetricFog"), 0); // the night's blue, the glow and the water's mirror are all painted: with and without these the picture is the same
	Set(TEXT("r.Nanite.MaxPixelsPerEdge"), Mo > 1 ? 1 : Mo ? 1.5 : 2);
	Set(TEXT("sg.AntiAliasingQuality"), Ed == 3 ? 0 : 3); Set(TEXT("r.AntiAliasingMethod"), Way[Ed]); for (UPointLightComponent* Lamp : Lamps) if (Lamp) Lamp->SetCastShadows(F.Has(LtGfx::Lamps) > 0);
	for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It) It->SetActorHiddenInGame(!F.Has(LtGfx::Mist));
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UMeshComponent*> All(*It); // what belongs to a part that can be left out is known by its name
		for (UMeshComponent* M : All)
			if (const UStaticMeshComponent* S = Cast<UStaticMeshComponent>(M)) { const FString N = S->GetStaticMesh() ? S->GetStaticMesh()->GetName().ToLower() : FString(); if (N.EndsWith(TEXT("_ink"))) M->SetVisibility(F.Has(LtGfx::Outline) > 0); else if (N.StartsWith(TEXT("tuft_"))) M->SetVisibility(FCString::Atoi(*N.Mid(5)) <= F.Has(LtGfx::Growth)); }
			else FLtPrefs::Outlined(M);
	}
	if (bScript || IsRunningCommandlet()) return; // a test chooses its own window and speed
	Set(TEXT("r.VSync"), F.VSync); Set(TEXT("t.MaxFPS"), F.MaxFps);
	if (UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr; S && Windowed != F.Window && !FParse::Param(FCommandLine::Get(), TEXT("RenderOffscreen")))
	{
		Windowed = F.Window; const FIntPoint Desk = S->GetDesktopResolution(); S->SetFullscreenMode(F.Window == 0 ? EWindowMode::Fullscreen : F.Window == 1 ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
		const int32 High = Desk.Y * 3 / 4; S->SetScreenResolution(F.Window == 2 ? FIntPoint(FMath::Min(Desk.X * 3 / 4, High * 16 / 9), High) : Desk); S->ApplyResolutionSettings(false); S->SaveSettings();
	}
}
// The drawn pointer. It is the system's own cursor with our picture, so it never lags behind the mouse. Sized to the screen, so it looks the same at 1080p and at 4K.
void ALtHands::Pointers()
{
	UGameViewportClient* V = GetWorld()->GetGameViewport(); FVector2D S; if (!V) return; V->GetViewportSize(S); if (S.Y < 1) return;
	const double Want = S.Y / 1080 * 62; int32 Best = 48; for (int32 Z : { 62, 83, 124 }) if (FMath::Abs(Z - Want) < FMath::Abs(Best - Want)) Best = Z;
	if (Best == Pointer) return; Pointer = Best;
	const struct { EMouseCursor::Type K; const TCHAR* N; double Tip; } All[] = { { EMouseCursor::Default, TEXT("arrow"), 34. / 128 }, { EMouseCursor::Hand, TEXT("arrow"), 34. / 128 }, { EMouseCursor::Crosshairs, TEXT("enemy"), 34. / 128 }, { EMouseCursor::GrabHandClosed, TEXT("locked"), 34. / 128 }, { EMouseCursor::TextEditBeam, TEXT("text"), .5 } };
	for (const auto& Q : All) if (!V->SetHardwareCursor(Q.K, *FString::Printf(TEXT("Cursors/%s_%d"), Q.N, Best), FVector2D(Q.Tip))) LT_SAY(Warning, TEXT("LT no pointer picture %s"), Q.N);
}
void ALtHands::Hold()
{
	Pointers();
	const FLtPrefs& F = FLtPrefs::Get(); const int32 Want = F.bLock && Stage == ELtStage::Play ? 1 : 0;
	if (Want != Held) { Held = Want; FInputModeGameAndUI M; M.SetLockMouseToViewportBehavior(Want ? EMouseLockMode::LockAlways : EMouseLockMode::DoNotLock); M.SetHideCursorDuringCapture(false); SetInputMode(M); }
	if (!FSlateApplication::IsInitialized() || (bScript && !bReal)) return; const bool bHas = Screen->HasKeyboardFocus(); // letters go to the screen while you write, and to the game when you do not
	if (Menu->Typing() && !bHas) FSlateApplication::Get().SetKeyboardFocus(Screen); else if (!Menu->Typing() && bHas) FSlateApplication::Get().SetAllUserFocusToGameViewport();
}
void ALtHands::Sound(const TCHAR* Name, float Db) { Noise->Play(Name, Db); }

// ---- Where you are ----
void ALtHands::Clear()
{
	for (ALtFighter* F : Fighters) if (F) F->Destroy();
	Fighters.Reset(); Fx->Clear(); Numbers.Reset(); Feed.Reset(); Tally = {}; Soft.Reset(); Banner.Reset(); BannerA = 0; Veil = 1; Watch = 0; Cds = {}; for (FLtPulse& P : Pulse) P = {}; bFinished = false; Chime = NextAt = 0; Took.Reset(); Acc = 0; Shake = Shook = 0; Hover = -1;
	if (GEngine) GEngine->ForceGarbageCollection(true); // now, while nobody is playing: tidying up in the middle of a fight costs a few frames
	if (PlayerCameraManager) PlayerCameraManager->SetGameCameraCutThisFrame();
}
void ALtHands::ToMenu(const FString& Note)
{
	FLtPrefs& F = FLtPrefs::Get(); F.Save(); Line.Close(); Local.reset(); Game.Drop(); bNet = bRoom = false; Stage = ELtStage::Menu; Wins[0] = Wins[1] = 0; Menu->Note = Note; Menu->Fresh(); StageUp(F.Kind);
}
void ALtHands::StageUp(Cls Kind)
{
	static const uint32 Tint[4] = { 0xc8324a, 0x2f7ae0, 0x17a09a, 0x8a4a6e }; Clear(); // Tint: how the light round the sun leans
	ALtFighter* A = GetWorld()->SpawnActor<ALtFighter>(); A->Setup(Kind, 0, false); A->FollowTick(this); Fighters.Add(A); StageT = 0; SunAt = Now;
	const FLinearColor C(FColor(Tint[int(Kind)] >> 16 & 255, Tint[int(Kind)] >> 8 & 255, Tint[int(Kind)] & 255)); Sun->SetCustomPrimitiveDataVector3(0, FVector(C.R, C.G, C.B)); Sun->SetVisibility(true); Pan = FVector::ZeroVector;
}
void ALtHands::Present(Cls Kind, bool bNew) { if (Stage == ELtStage::Play) return; if (bNew || Fighters.IsEmpty()) StageUp(Kind); if (Fighters.Num() && Fighters[0]) Fighters[0]->Flourish(); }
void ALtHands::StartRoom(Cls Kind)
{
	Line.Close(); bNet = false; bRoom = true; Wins[0] = Wins[1] = 0; Round = 1; Mine = Kind; const std::vector<Seat> R = { { Std(FLtPrefs::Get().PlayerName()), Kind, 0, false }, { "Target dummy", Cls::Mill, 1, false } };
	Local = std::make_unique<LocalGame>(Game, R, true, Rnd); Menu->Shut(); Begin();
}
void ALtHands::StartBots(Cls Kind)
{
	Line.Close(); bNet = bRoom = false; Goal = WinAt; Round = Wins[0] + Wins[1] + 1; Mine = Kind; const std::vector<Seat> R = FillRoster({ { Std(FLtPrefs::Get().PlayerName()), Kind, 0, false } }, Rnd);
	Local = std::make_unique<LocalGame>(Game, R, false, Rnd); Menu->Shut(); Begin();
}
void ALtHands::Begin()
{
	for (int32 I = 0; I < Lamps.Num(); I++) if (Lamps[I]) Lamps[I]->SetIntensity(Lit[I]);
	Stage = ELtStage::Play; Clear(); Sun->SetVisibility(false); Mine = Game.Me >= 0 ? Game.Roster[Game.Me].C : FLtPrefs::Get().Kind; Game.Use = FLtPrefs::Get().Use[int(Mine)]; Menu->Note.Reset(); if (Menu->Over == FLtMenu::EOver::Result) Menu->Shut();
	for (int32 I = 0; I < int32(Game.Roster.size()); I++) { ALtFighter* F = GetWorld()->SpawnActor<ALtFighter>(); F->Setup(Game.Roster[I].C, Game.TeamOf(Game.Roster[I].Team), bRoom && I == 1); F->FollowTick(this); F->bMine = I == Game.Me; Fighters.Add(F); }
}

// ---- Online ----
void ALtHands::Join(const FString& Mode, const FString& Code)
{
	FLtPrefs& F = FLtPrefs::Get(); F.Save(); bNet = true; Menu->Note = TEXT("Connecting. A sleeping server can take up to a minute to wake."); Line.Open(F.Address(), F.Socket(), SayJoin(Std(F.Id), Std(F.PlayerName()), F.Kind, Std(Mode), Std(Code)));
}
void ALtHands::Hear()
{
	const TArray<std::string> Got = MoveTemp(Line.Heard); Line.Heard.Reset();
	for (const std::string& Text : Got)
	{
		const Json M = Json::Parse(Text); const std::string& T = M["t"].S; Heard++;
		if (T == "s") { Snapshot S; if (Stage == ELtStage::Play && ReadSnapshot(M, S)) { if (bScript) for (size_t I = 0; I < S.U.size() && I < Game.Latest.U.size() && I < 8; I++) if (std::hypot(S.U[I].X - Game.Latest.U[I].X, S.U[I].Y - Game.Latest.U[I].Y) > 2.5) Leapt[I] = Now; const lt::Snapshot Old = bScript ? Game.Latest : lt::Snapshot(); Game.Take(S, M["ack"].Int(), Now); if (Game.LastCorrection > .02) { Fixes++; BigFixes += Game.LastCorrection > .5; WorstFix = FMath::Max(WorstFix, Game.LastCorrection); if (bScript && Game.LastCorrection > .5 && Game.Me >= 0) { FString W; for (const lt::Event& E : S.Events) if (E.A == Game.Me || E.B == Game.Me) W +=  FString::Printf(TEXT(" %d(%d,%d,%.0f)"), int32(E.E), E.A, E.B, E.Amt); W += TEXT(", just teleported:"); for (int32 I = 0; I < 8; I++) if (Now - Leapt[I] < .5) W += FString::Printf(TEXT(" %d%s"), I, I == Game.Me ? TEXT(" (me)") : TEXT("")); const lt::UnitRow& U = S.U[Game.Me]; const lt::Unit& P = *Game.Own(); double Least = 1e9, Moved = 0; int32 By = -1; for (int32 I = 0; I < int32(S.U.size()); I++) if (I != Game.Me) { const double D = std::hypot(S.U[I].X - P.X, S.U[I].Y - P.Y); if (D < Least) { Least = D; By = I; Moved = I < int32(Old.U.size()) ? std::hypot(S.U[I].X - Old.U[I].X, S.U[I].Y - Old.U[I].Y) : 0; } }
				LT_SAY(Display, TEXT("LT corrected %.2f tiles at %.2f, health %.0f, flags %d, lock %d, slot %d, events%s | now %.2f from where the server has me and %.2f from fighter %d, who moved %.2f in this update | %d inputs on the way"), Game.LastCorrection, S.K, U.Hp, U.Flags, U.Lock, Game.Use.Right, *W, std::hypot(P.X - U.X, P.Y - U.Y), Least, By, Moved, Game.Seq - M["ack"].Int()); } } } }
		else if (T == "begin")
		{
			const Opening O = ReadOpening(M); if (O.Roster.empty() || O.You >= int32(O.Roster.size())) continue;
			Game.Begin(O.Roster, O.You, true); bRoom = false; Goal = O.Goal; Round = O.Round; for (int32 I = 0; I < 2; I++) Wins[Game.TeamOf(I)] = O.Wins[I]; Begin();
			if (!O.Was.empty() && O.You >= 0) { Took = FString::Printf(TEXT("You took over %s, a %s"), *Str(O.Was), UTF8_TO_TCHAR(reinterpret_cast<const char*>(Classes[int(Mine)].Name))); TookTill = Now + 4; }
		}
		else if (T == "roster")
		{
			const std::vector<Seat> R = ReadRoster(M["roster"]); for (size_t I = 0; I < R.size() && I < Game.Roster.size(); I++) { Game.Roster[I].Name = R[I].Name; Game.Roster[I].Bot = R[I].Bot; }
			const int32 J = M["joined"].Int(-1); if (J >= 0 && J < int32(Game.Roster.size())) Feed.Add({ Now, Str(Game.Roster[J].Name) + TEXT(" joined the fight"), Bone });
		}
		else if (T == "end") Finish(ReadEnding(M));
		else if (T == "err") { ToMenu(Str(M["m"].S)); return; }
		else if (T == "room")
		{
			Lobby = ReadRoom(M); if (Lobby.Phase != "lobby" || Stage == ELtStage::Lobby) continue;
			Stage = ELtStage::Lobby; bRoom = false; Menu->Note.Reset(); Menu->Fresh(); if (Fighters.Num() != 1) StageUp(FLtPrefs::Get().Kind);
		}
	}
	if (Line.bLost) ToMenu(Line.bEver ? TEXT("Lost the connection to the server.") : FLtPrefs::Get().OwnServer() ? TEXT("Could not reach that game server. Check its address in Settings, under Game.") : TEXT("Could not reach the game server. Try again in a minute."));
}
void ALtHands::Finish(const Ending& E) { Last = E; for (int32 I = 0; I < 2; I++) Wins[Game.TeamOf(I)] = E.Wins[I]; bFinished = true; NextAt = E.Final ? 0 : Now + E.Wait; Chime = Now + 1.6; }

// ---- Between the screen and the ground ----
FVector2D ALtHands::Ground(const FVector2D& S) const { const FVector D = Eye.Ray(S); if (D.Z > -.01) return FVector2D(Focus) / 100; const FVector H = Eye.P + D * (Eye.P.Z / -D.Z); return FVector2D(H) / 100; }
double ALtHands::Near(const FVector2D& S, double X, double Y, double H, double R) const
{
	const FVector2D A = Eye.Screen(LtLook::At(X, Y, .2)), B = Eye.Screen(LtLook::At(X, Y, H)); const double Px = FVector2D::Distance(A, Eye.Screen(LtLook::At(X, Y, .2) + Eye.R * 100)) * R; return FMath::PointDistToSegment(FVector(S, 0), FVector(A, 0), FVector(B, 0)) / FMath::Max(1., Px);
}
int32 ALtHands::PickAt(const FVector2D& S) const
{
	int32 Best = -1; double D = 1; if (Game.Me < 0) return -1;
	for (int32 I = 0; I < int32(Game.Shown.U.size()); I++) { const ViewUnit& U = Game.Shown.U[I]; if (!U.Is(Alive) || Game.Roster[I].Team == Game.Roster[Game.Me].Team) continue; const double Q = Near(S, U.X, U.Y, 2.3, 1); if (Q < D) { D = Q; Best = I; } }
	for (const PetRow& M : Game.Shown.M) { if (!M.Team) continue; const double Q = .1 + Near(S, M.X, M.Y, 3.8, 1.5); if (Q < D) { D = Q; Best = 8 + M.Id; } }
	return Best;
}

// ---- Hands ----
void ALtHands::Keys()
{
	FLtPrefs& F = FLtPrefs::Get(); const auto Key = [&F](const TCHAR* Id) { return F.Keys.FindRef(FName(Id)); }; const auto Down = [&](const TCHAR* Id) { const FKey K = Key(Id); return K.IsValid() && WasInputKeyJustPressed(K); }; const auto Up = [&](const TCHAR* Id) { const FKey K = Key(Id); return K.IsValid() && WasInputKeyJustReleased(K); };
	if (Menu->Binding())
	{
		static TArray<FKey> All; if (All.IsEmpty()) { EKeys::GetAllKeys(All); All.RemoveAll([](const FKey& K) { return K.IsAxis1D() || K.IsAxis2D() || K.IsAxis3D() || K.IsVirtual() || K.IsTouch() || K.IsGesture() || K.IsDeprecated() || K == EKeys::AnyKey; }); }
		for (const FKey& K : All) if (WasInputKeyJustPressed(K)) { Menu->Bound(K); return; } return;
	}
	if (WasInputKeyJustPressed(EKeys::Escape)) { Menu->Escape(); return; }
	if (Menu->Typing()) return;
	if (Down(TEXT("mute"))) { F.bMute = !F.bMute; Levels(); F.Save(); }
	if (Down(TEXT("fps"))) { F.bFps = !F.bFps; F.Save(); }
	if (Up(TEXT("run"))) { Game.LetGo(Side::Left); Game.StopRun(); } if (Up(TEXT("right"))) Game.LetGo(Side::Right); if (Up(TEXT("left_direct"))) Game.LetGo(Side::Direct);
	if (Paged()) // the arrows, Tab, Enter and Space work the pages; an arrow held down goes on by itself
	{
		using N = FLtMenu::ENav; struct FWay { FKey Key; N Value; }; static const FWay Ways[] = { { EKeys::Up, N::Up }, { EKeys::Down, N::Down }, { EKeys::Left, N::Left }, { EKeys::Right, N::Right }, { EKeys::Tab, N::Next }, { EKeys::Enter, N::Press }, { EKeys::SpaceBar, N::Press } }; const double T = GetWorld()->GetRealTimeSeconds();
		for (const FWay& W : Ways) { const bool bNew = WasInputKeyJustPressed(W.Key); if (!bNew && (W.Value == N::Press || !IsInputKeyDown(W.Key) || T < AgainAt)) continue; AgainAt = T + (bNew ? .38 : .09); Menu->Nav(W.Value == N::Next && (IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::RightShift)) ? N::Prev : W.Value); }
		return;
	}
	const bool bRun = Down(TEXT("run")), bRight = Down(TEXT("right"));
	if (!Game.Predicting()) { if (bRun || bRight) Watch++; }
	else
	{
		if (bRun) { const FKey L = Key(TEXT("left")); if (L.IsValid() && IsInputKeyDown(L)) Game.StartCast(Side::Left); else Game.StartRun(); }
		if (bRight) Game.StartCast(Side::Right); if (Down(TEXT("left_direct"))) Game.StartCast(Side::Direct);
	}
	if (Game.Me < 0) return; static const TCHAR* Rs[5] = { TEXT("r0"), TEXT("r1"), TEXT("r2"), TEXT("r3"), TEXT("r4") }; static const TCHAR* Ls[5] = { TEXT("l0"), TEXT("l1"), TEXT("l2"), TEXT("l3"), TEXT("l4") };
	for (int32 I = 0; I < Classes[int(Mine)].Skills; I++) { if (Down(Rs[I])) { Game.Use.Right = I; Noise->Play(TEXT("select"), -8); } if (Down(Ls[I])) { Game.Use.Left = I; Noise->Play(TEXT("select"), -8); } }
	F.Use[int(Mine)] = Game.Use;
}

// ---- Every frame ----
void ALtHands::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt); if (Dt > 0) Fps = FMath::Lerp(Fps, 1. / Dt, .05); Dt = FMath::Min(Dt, .1f);
	const double Clock = FPlatformTime::Seconds(), Raw = Clock - Wall; Wall = Clock; Now += bNet ? Raw : Dt; // the server does not wait for a slow frame
	Suit(Raw);
	int32 W = 1920, H = 1080; GetViewportSize(W, H);
	const double Fineness = FLtPrefs::Get().Drawn(FMath::Max(1, H));
	if (H != Drawn && H > 0) // At Ultra every pixel is drawn up to 1440 lines; above that the picture is drawn at 1440 and built up over a few frames. The window only has its real size once the game is running.
	{
		Drawn = H; float Part = Fineness * 100 / H; FParse::Value(FCommandLine::Get(), TEXT("-ltscale="), Part); Set(TEXT("r.ScreenPercentage"), Part); LT_SAY(Display, TEXT("LT window %d by %d, drawn at %.0f%%"), W, H, Part);
	}
	Eye.Wide = 1080. * W / FMath::Max(1, H); double X, Y; if ((!bScript || bReal) && GetMousePosition(X, Y)) Mouse = FVector2D(X, Y) * (1080. / FMath::Max(1, H));
	const bool bTaken = Menu->Binding(), bPages = Paged(); if (bScript) Test(Dt); if (!bScript || bReal) Keys();
	const bool bFake = bScript && !bReal;
	const uint64 T0 = FPlatformTime::Cycles64();
	Menu->Tick(Dt, bPages && !bTaken && (bFake ? bPress : WasInputKeyJustPressed(EKeys::LeftMouseButton)), bFake ? bPress || bGrip : IsInputKeyDown(EKeys::LeftMouseButton), bFake ? 0 : (WasInputKeyJustPressed(EKeys::MouseScrollUp) ? 1 : 0) - (WasInputKeyJustPressed(EKeys::MouseScrollDown) ? 1 : 0)); bPress = false;
	Hold(); if (bNet) Hear();
	Noise->Breathe(Dt, Stage == ELtStage::Menu, Stage == ELtStage::Play);
	if (Stage == ELtStage::Play) Play(Dt, Raw); else Idle(Dt);
	if (Mirror) Mirror->Look(Eye, Sea, FLtPrefs::Get().Has(LtGfx::Mirror), Fineness);
	Spent += FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - T0); Frames++;
}
void ALtHands::Play(float Dt, double Raw)
{
	const bool bHalt = Local && Menu->Over != FLtMenu::EOver::None; double Share = 0; // a match of your own waits while a page is open; everybody's does not
	if (Local)
	{
		if (!bHalt) Local->Advance(Dt, Now); Share = Local->Share();
		if (!bRoom && Local->Game->Over && !bFinished) { Ending E; E.Winner = Local->Game->Winner; E.Goal = Goal; E.Round = Round; for (int32 I = 0; I < 2; I++) E.Wins[I] = Wins[I] + (E.Winner == I); E.Final = FMath::Max(E.Wins[0], E.Wins[1]) >= Goal; E.Wait = 5; E.Stats = Local->Game->Scores(); Finish(E); }
		if (bFinished && NextAt > 0 && Now > NextAt) { StartBots(Mine); return; }
	}
	else if (bNet && Game.Me >= 0 && Game.bAny)
	{
		Acc = FMath::Min(Acc + Raw, .15); while (Acc >= kDt) { Acc -= kDt; const Input I = Game.Step(); Line.Say(SayInput(I, Game.Seq)); Steps_++; } Share = Acc / kDt;
	}
	if (Chime > 0 && Now > Chime) { Chime = 0; Noise->Play(Game.Me < 0 || Game.Roster[Game.Me].Team == Last.Winner ? TEXT("win") : TEXT("lose"), -6); if (Last.Final) Menu->Open(FLtMenu::EOver::Result); }
	if (Game.Draw(Now, bHalt ? 0 : Dt, Share)) Frame(bHalt ? 0 : Dt);
}
void ALtHands::Flames()
{
	static const bool bSteady = FParse::Param(FCommandLine::Get(), TEXT("ltsteady")); if (bSteady) return;
	for (int32 I = 0; I < Lamps.Num(); I++) if (Lamps[I] && FVector::DistSquared2D(Lamps[I]->GetComponentLocation(), Focus) < FMath::Square(4500.)) Lamps[I]->SetIntensity(Lit[I] * (Stage == ELtStage::Play || FVector::DistSquared2D(Lamps[I]->GetComponentLocation(), Focus) > FMath::Square(1600.) ? 1 : .15) * (.86 + .1 * FMath::Sin(Now * 7 + I * 2.1) + .08 * FMath::Sin(Now * 17 + I))); // flames are never still
}
void ALtHands::Warmth() // the lamps do not light bodies themselves: each body is told which way its nearest flames are, and wears an amber edge on that side
{
	for (ALtFighter* F : Fighters) if (F)
	{
		const FVector P = F->GetActorLocation(); FVector2D To = FVector2D::ZeroVector; double K = 0;
		for (int32 I = 0; I < Lamps.Num(); I++) if (const UPointLightComponent* L = Lamps[I]; L && L->LightColor.R >= L->LightColor.B)
		{
			const FVector2D D(L->GetComponentLocation() - P); const double S = D.Size(), R = L->AttenuationRadius * .8; if (S >= R) continue; const double W = FMath::Square(1 - S / R) * Lit[I]; To += D / FMath::Max(1., S) * W; K += W;
		}
		F->Warm(To.GetSafeNormal(), FMath::Clamp(K / 5, 0., 1.), GetWorld()->GetDeltaSeconds()); F->Detail(Stage != ELtStage::Play || Zoom < .8 ? 1 : 2);
	}
}
void ALtHands::Frame(float Dt)
{
	const View& V = Game.Shown; for (int32 I = 0; I < Fighters.Num() && I < int32(V.U.size()); I++) if (Fighters[I]) Fighters[I]->Show(V.U[I], Dt);
	Watching(Dt); Fx->Frame(V, Game, Fighters, Dt, Eye.P, Focus); Noise->Frame(V, Dt, Eye.P, Focus); Flames(); Warmth();
	Hover = Game.bOwn && !Paged() ? PickAt(Mouse) : -1; CurrentMouseCursor = Paged() ? (Menu->Pointing() ? EMouseCursor::Hand : EMouseCursor::Default) : Game.Locked >= 0 ? EMouseCursor::GrabHandClosed : Hover >= 0 ? EMouseCursor::Crosshairs : EMouseCursor::Default; Words(Dt); // red over an enemy, with a ring once locked on
	Sea = bRoom ? Arena + 1.5 : TideRadius(V.K) + (V.K > Tide::Start ? 0 : 1.5); if (World) { UKismetMaterialLibrary::SetVectorParameterValue(this, World, TEXT("Hero"), FLinearColor(Focus.X, Focus.Y, Game.bOwn ? Focus.Z : -99999, Game.bOwn ? 1 : 0)); UKismetMaterialLibrary::SetScalarParameterValue(this, World, TEXT("Tide"), Sea); }
	const int32 Want = Game.Locked >= 0 ? Game.Locked : Hover; if (Want != AimAt) { AimK = Toward(AimK, 0, Dt * 9); if (AimK <= 0) AimAt = Want; } else AimK = Toward(AimK, AimAt >= 0 ? 1 : 0, Dt * 7); // water in the way of whoever you aim at opens and closes, it does not pop
	if (World && Fighters.IsValidIndex(AimAt) && Fighters[AimAt]) { const FVector A = Fighters[AimAt]->GetActorLocation(); UKismetMaterialLibrary::SetVectorParameterValue(this, World, TEXT("Aim"), FLinearColor(A.X, A.Y, A.Z, AimK)); } else if (World) UKismetMaterialLibrary::SetVectorParameterValue(this, World, TEXT("Aim"), FLinearColor(0, 0, -99999, 0));
}
// Behind the menu and the lobby: whoever you picked, on the shore, with the sun low behind them. In a lobby they stand to the left of the page.
void ALtHands::Idle(float Dt)
{
	static const View Nothing; StageT += Dt; Focus = LtLook::At(Stand.X, Stand.Y); Sun->SetCustomPrimitiveDataFloat(5, 1 - FMath::Pow(1 - FMath::Clamp((Now - SunAt) / .7, 0., 1.), 3)); Hero->SetIntensity(0);
	ViewUnit U; U.X = Stand.X; U.Y = Stand.Y; U.Hp = U.Max = 1; U.Flags = Alive; U.Face = HALF_PI - (.92 + FMath::Sin(StageT * .25) * .10); if (Posed.IsEmpty() && Fighters.Num() && Fighters[0]) Fighters[0]->Show(U, Dt);
	Aside = Toward(Aside, Stage == ELtStage::Lobby && Eye.Wide > 1520 ? 1 : 0, Dt * 1.6); const FVector R = FVector::CrossProduct(FVector::UpVector, StandTo - StandFrom).GetSafeNormal(), Sway = R * (FMath::Sin(StageT * .13) * 14) + FVector(0, 0, FMath::Sin(StageT * .19) * 4); // never quite still
	const double Far = (Fighters.Num() && Fighters[0] ? Back[int(Fighters[0]->Who())] * 100 : 0) + (Posed.Num() ? (Zoom - 1) * 400 : 0);
	for (int32 I = 0; I < FMath::Min(Posed.Num(), Fighters.Num()); I++) { const FVector W = Focus + (R * Posed[I].X + (StandTo - StandFrom).GetSafeNormal2D() * Posed[I].Y) * 100; U.X = W.X / 100; U.Y = W.Y / 100; if (Fighters[I]) Fighters[I]->Show(U, Dt); }
	Look(StandTo + Sway * .3 + FVector(0, 0, Far * .16) + R * (115 * FMath::SmoothStep(0., 1., Aside)), StandFrom + Sway - (StandTo - StandFrom).GetSafeNormal2D() * Far); Fx->Frame(Nothing, Game, Fighters, Dt, Eye.P, Focus); Noise->Frame(Nothing, Dt, Eye.P, Focus); Flames(); Warmth();
	Hover = -1; CurrentMouseCursor = Menu->Pointing() ? EMouseCursor::Hand : EMouseCursor::Default; Veil = Toward(Veil, 0, Dt * 2.2);
	Sea = Arena + 1.5; if (World) { UKismetMaterialLibrary::SetVectorParameterValue(this, World, TEXT("Hero"), FLinearColor(0, 0, -99999, 0)); UKismetMaterialLibrary::SetScalarParameterValue(this, World, TEXT("Tide"), Sea); }
}
void ALtHands::FilmLens() // the whole scene of a film, from where the match is seen
{
	const Vec M = Reel::Middle(); Focus = LtLook::At(M.X, M.Y); Pan = FVector::ZeroVector; const FVector At = Focus + FVector(0, 0, 90); Look(At, At + CamDir * (Act.R.Wide * 50 * 9 / 16 / FMath::Tan(FMath::DegreesToRadians(HalfFov)))); Hero->SetWorldLocation(Focus + FVector(80, 80, 420));
}
void ALtHands::Look(const FVector& At, const FVector& Place)
{
	Eye.Tan = FMath::Tan(FMath::DegreesToRadians(HalfFov)); Eye.P = Place; Eye.F = (At - Eye.P).GetSafeNormal(); Eye.R = FVector::CrossProduct(FVector::UpVector, Eye.F).GetSafeNormal(); Eye.U = FVector::CrossProduct(Eye.F, Eye.R);
	Cam->SetActorLocationAndRotation(Eye.P, FRotationMatrix::MakeFromXZ(Eye.F, Eye.U).ToQuat()); Cam->GetCameraComponent()->SetAspectRatio(Eye.Wide / 1080); Cam->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2 * FMath::Atan(Eye.Tan * Eye.Wide / 1080)));
}
void ALtHands::Watching(float Dt)
{
	if (bFilm) { FilmLens(); return; }
	const View& V = Game.Shown; const ViewUnit* T = nullptr;
	static const bool bFight = FParse::Param(FCommandLine::Get(), TEXT("ltwatch")); // in a test the camera keeps to the thick of the fight
	if (bFight && !bRoom) { double Least = 1e9; for (int32 I = 0; I < int32(V.U.size()); I++) if (V.U[I].Is(Alive) && I != Game.Me) { double D = I == Watch ? -4 : 0; for (int32 J = 0; J < int32(V.U.size()); J++) if (V.U[J].Is(Alive) && J != Game.Me) D += FMath::Min(40., std::hypot(V.U[J].X - V.U[I].X, V.U[J].Y - V.U[I].Y)); if (D < Least) { Least = D; T = &V.U[I]; } } if (T) Watch = int32(T - V.U.data()); }
	else if (Game.bOwn) T = &V.U[Game.Me];
	else { TArray<const ViewUnit*> L; for (int32 Any = 0; Any < 2 && L.IsEmpty(); Any++) for (int32 I = 0; I < int32(V.U.size()); I++) if (V.U[I].Is(Alive) && (Any || Game.Me < 0 || Game.Roster[I].Team == Game.Roster[Game.Me].Team)) L.Add(&V.U[I]); if (L.Num()) T = L[Watch % L.Num()]; }
	if (T)
	{
		const FVector P = LtLook::At(T->X, T->Y);
		if (Game.bOwn && !(bFight && !bRoom)) { Focus = P + LtLook::At(Game.Glide.X, Game.Glide.Y); Pan = FVector::ZeroVector; } else if (FVector::Dist(Focus, P) > 8000) { Focus = P; Pan = FVector::ZeroVector; }
		else { const FVector Off = Focus - P, C = Pan + Off * 9; Pan = (Pan - C * 9 * Dt) * FMath::Exp(-9 * Dt); Focus = P + (Off + C * Dt) * FMath::Exp(-9 * Dt); } // sets off and settles gently, whoever it goes to next
	}
	Shake = FLtPrefs::Get().bShake ? FMath::Max(0., Shake - Dt * 3.2) : 0; Shook += (Shake - Shook) * (1 - FMath::Exp(-Dt * 45)); ShakeT += Dt; const FVector J = FVector(FMath::Sin(ShakeT * 41), FMath::Sin(ShakeT * 33 + 1.3), 0) * Shook * Shook * 14, At = Focus + FVector(0, 0, 90) + J;
	Look(At, At + CamDir * Zoom * (1800 / (FMath::Tan(FMath::DegreesToRadians(HalfFov)) * FMath::Clamp(Eye.Wide / 1080, 1.2, 2.)))); Hero->SetWorldLocation(Focus + FVector(80, 80, 420));
}
void ALtHands::Happened(const lt::Event& E, const Snapshot& S)
{
	Fx->Event(E, S, Game, Fighters); Noise->Event(E, S, Game, (E.E == Ev::Puff || E.E == Ev::Block) && Fx->WetAt(E.X, E.Y)); const int32 Me = Game.Me < 0 ? -9 : Game.Me; // nobody is you when you only watch
	auto F = [&](int32 I) -> ALtFighter* { return Fighters.IsValidIndex(I) ? Fighters[I].Get() : nullptr; }; const FVector W = LtLook::At(E.X, E.Y, 2.4); const auto Col = [](uint32 C) { return FLinearColor(FColor(C >> 16 & 255, C >> 8 & 255, C & 255)); };
	switch (E.E)
	{
	case Ev::Cast: if (ALtFighter* Q = F(E.A)) Q->CastSkill(Classes[int(Game.Roster[E.A].C)].S[E.B].Id); if (E.A == Me && E.B >= 0 && E.B < 5) Pulse[E.B] = { Now, .16, FLinearColor::White }; break;
	case Ev::Tele: if (ALtFighter* Q = F(E.A)) Q->Jumped(); if (E.A == Me) Jumps++; break;
	case Ev::Hit:
		if (ALtFighter* Q = F(E.A)) Q->Hit(E.Amt, bRoom || E.B < 0 || E.B >= int32(S.U.size()) ? Focus : LtLook::At(S.U[E.B].X, S.U[E.B].Y));
		if (E.A == Me) Shake = FMath::Max(Shake, FMath::Clamp(E.Amt / 400, 0., .8)); // quick light hits do not pile up
		if (bRoom && E.A != Me) { if (!Tally.N || Now - Tally.Last > 3) { Tally = {}; Tally.From = Now; } Tally.Last = Now; Tally.Sum += E.Amt; Tally.Best = FMath::Max(Tally.Best, E.Amt); Tally.N++; if (Turn >= 0 && Turn < 5) Dealt[Turn] += E.Amt; }
		if (E.B == Me || E.A == Me) Numbers.Add({ Now, .8, W, FString::FromInt(FMath::RoundToInt32(E.Amt)), 24 + FMath::Min(30., E.Amt / 9), E.A == Me ? Col(0xff6a52) : E.Amt >= 150 ? Col(0xffd070) : Col(0x8fe8ff), FMath::FRandRange(-14., 14.) }); break;
	case Ev::PetHit: if (E.A == Me) Numbers.Add({ Now, .6, W, FString::FromInt(FMath::RoundToInt32(E.Amt)), 18, Col(0x9fe0f0), FMath::FRandRange(-10., 10.) }); break;
	case Ev::Stun: if (E.A >= 0 && E.A < int32(S.U.size())) Numbers.Add({ Now, .9, LtLook::At(S.U[E.A].X, S.U[E.A].Y, 2.4), TEXT("Stunned"), 22, Col(0x9feaff), 0 }); break;
	case Ev::Block: Numbers.Add({ Now, .6, W, TEXT("Blocked"), 20, Col(0xe6dcc4), 0 }); break;
	case Ev::Kill:
	{
		if (ALtFighter* Q = F(E.A)) Q->Die(); Shake = FMath::Min(1., Shake + .5 * Close(E.X, E.Y)); if (E.A < 0) break; const bool bBy = E.B >= 0; const bool bFoe = bBy && Game.TeamOf(Game.Roster[E.B].Team);
		Feed.Add({ Now, bBy ? Str(Game.Roster[E.B].Name) + TEXT(" butchered ") + Str(Game.Roster[E.A].Name) : TEXT("The tide took ") + Str(Game.Roster[E.A].Name), !bBy ? Col(0xb9ae98) : E.B == Me ? Bone : bFoe ? Col(0xffb3a4) : Col(0xbfe2ff) }); if (Feed.Num() > 5) Feed.RemoveAt(0); break;
	}
	case Ev::Land: Shake = FMath::Max(Shake, .6 * Close(E.X, E.Y)); break;
	case Ev::Burst: if (E.K != Skill::Puddle) Shake = FMath::Min(1., Shake + .4 * Close(E.X, E.Y)); break;
	case Ev::PetCrash: Shake = FMath::Min(1., Shake + .25 * Close(E.X, E.Y)); break;
	default: break;
	}
}
void ALtHands::Words(float Dt)
{
	const View& V = Game.Shown; Veil = Toward(Veil, 0, Dt * 2.2);
	auto Ease = [&](int32 K, double H) { FVector2D* S = Soft.Find(K); if (!S) { Soft.Add(K, FVector2D(H, H)); return; } S->X = FMath::Lerp(S->X, H, 1 - FMath::Exp(-Dt * 24)); S->Y = FMath::Max(S->X, FMath::Lerp(S->Y, H, 1 - FMath::Exp(-Dt * 5))); };
	for (int32 I = 0; I < int32(V.U.size()); I++) Ease(I, V.U[I].Hp / V.U[I].Max); for (const PetRow& Q : V.M) Ease(100 + Q.Id, Q.Hp);
	if (Game.bOwn) { const auto& C = V.U[Game.Me].Cd; for (int32 I = 0; I < Classes[int(Mine)].Skills; I++) if (Cds[I] > 0 && C[I] <= 0 && Classes[int(Mine)].S[I].Cd > 0) Pulse[I] = { Now, .35, FLinearColor(1, .745f, .323f) }; Cds = C; } // ready again
	FString B; const double K = V.K; const int32 Us = Game.Me >= 0 ? Game.Roster[Game.Me].Team : -1;
	if (bFinished) { if (NextAt > 0) B = Last.Winner < 0 ? TEXT("Nobody takes the round") : Us < 0 ? TEXT("Round over") : Last.Winner == Us ? TEXT("Your crew takes the round") : TEXT("The round is lost"); }
	else if (!Took.IsEmpty() && Now < TookTill) B = Took;
	else if (bRoom) { if (K < 2.5) B = TEXT("Practice room"); } else if (K < 0) B = FString::Printf(TEXT("Round %d in %d"), Round, FMath::CeilToInt32(-K)); else if (K < 1) B = TEXT("Fight");
	else if (Us < 0) B = TEXT("Watching this one");
	else if (Game.bOwn) { if (V.U[Game.Me].Is(Wet)) B = TEXT("Get out of the water"); else if (K < 4) B = Us ? TEXT("The enemy is far to the left") : TEXT("The enemy is far to the right"); else if (K > Tide::Start - 5 && K < Tide::Start + 2) B = TEXT("The tide is rising"); }
	if (!B.IsEmpty()) Banner = B; BannerA = Toward(BannerA, B.IsEmpty() ? 0 : 1, Dt * (B.IsEmpty() ? 4 : 9)); Numbers.RemoveAll([&](const FLtNumber& N) { return Now - N.T >= N.D; });
	double Y = 330; Feed.RemoveAll([&](const FLtNote& F) { return Now - F.T >= 7; }); for (FLtNote& F : Feed) { F.Y = FMath::Lerp(F.Y, Y, 1 - FMath::Exp(-Dt * 16)); Y += 24; }
}
