#include "LtHands.h"
#include "LtFighter.h"
#include "LtFx.h"
#include "LtNoise.h"
#include "LtScreen.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/PointLight.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UnrealClient.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
namespace
{
	const FVector CamDir = FVector(.4545, .4545, .766); constexpr double HalfFov = 15;
	FString Str(const std::string& S) { return FString(UTF8_TO_TCHAR(S.c_str())); }
	double Toward(double A, double B, double D) { return A < B ? FMath::Min(B, A + D) : FMath::Max(B, A - D); }
	const FLinearColor Bone(FColor(0xff, 0xf3, 0xdf));
}

ALtMode::ALtMode() { PlayerControllerClass = ALtHands::StaticClass(); DefaultPawnClass = nullptr; SpectatorClass = nullptr; HUDClass = nullptr; }
ALtHands::ALtHands() { bShowMouseCursor = true; bAutoManageActiveCameraTarget = false; PrimaryActorTick.TickGroup = TG_PrePhysics; }

TArray<FString> ALtHands::MenuItems() { return { TEXT("Back to the fight"), TEXT("Millwright"), TEXT("Lampwright"), TEXT("Sea Channeler"), TEXT("Floodmancer"), TEXT("Practice room"), TEXT("Fight bots, 4 against 4"), TEXT("Leave the game") }; }
FBox2D ALtHands::MenuSpot(int32 I, double Wide) { const double X = Wide / 2 - 170, Y = 300 + I * 60 + (I >= 1 ? 14 : 0) + (I >= 5 ? 14 : 0) + (I >= 7 ? 14 : 0); return FBox2D(FVector2D(X, Y), FVector2D(X + 340, Y + 48)); }

void ALtHands::BeginPlay()
{
	Super::BeginPlay();
	// Set here and not only in the project's settings, because the engine's quality levels write over those when the game starts.
	const TPair<const TCHAR*, float> Looks[] = {
		// A drawn shadow has one clean edge: plenty of detail, and no grainy softening.
		{ TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), 0 }, { TEXT("r.Shadow.Virtual.SMRT.RayCountLocal"), 0 }, { TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectional"), -2 }, { TEXT("r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving"), -2 },
		{ TEXT("r.TSR.History.ScreenPercentage"), 100 },
		// Mist and bounce light change slowly across a drawn picture, so they are worked out coarsely.
		{ TEXT("r.VolumetricFog.GridPixelSize"), 16 }, { TEXT("r.VolumetricFog.GridSizeZ"), 64 }, { TEXT("r.VolumetricFog.HistoryMissSupersampleCount"), 1 },
		{ TEXT("r.Lumen.ScreenProbeGather.DownsampleFactor"), 32 }, { TEXT("r.Lumen.ScreenProbeGather.TracingOctahedronResolution"), 8 }, { TEXT("r.Lumen.TranslucencyVolume.GridPixelSize"), 64 }, { TEXT("r.LumenScene.SurfaceCache.CardCaptureRefreshFraction"), .06f },
		{ TEXT("r.Lumen.ScreenProbeGather.IntegrateDownsampleFactor"), 2 }, { TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO.DownsampleFactor"), 2 }, { TEXT("r.LumenScene.DirectLighting.UpdateFactor"), 64 } };
	for (const auto& Q : Looks) if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Q.Key)) V->Set(*FString::SanitizeFloat(Q.Value, 0), ECVF_SetByConsole); else UE_LOG(LogTemp, Warning, TEXT("LT no setting %s"), Q.Key);
	FString Try; if (FParse::Value(FCommandLine::Get(), TEXT("-ltset="), Try, false)) // -ltset=name:value,name:value, to compare settings without building again
	{
		TArray<FString> P; Try.ParseIntoArray(P, TEXT(",")); for (const FString& Q : P) { FString K, V; if (Q.Split(TEXT(":"), &K, &V)) if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(*K)) { C->Set(*V, ECVF_SetByConsole); UE_LOG(LogTemp, Display, TEXT("LT set %s to %s"), *K, *V); } else UE_LOG(LogTemp, Warning, TEXT("LT no setting %s"), *K); }
	}
	World = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Look/World.World"));
	Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->bConstrainAspectRatio = false; SetViewTarget(Cam);
	Hero = NewObject<UPointLightComponent>(Cam); Hero->SetMobility(EComponentMobility::Movable); Hero->bUseInverseSquaredFalloff = false; Hero->LightFalloffExponent = 2.2f; Hero->SetAttenuationRadius(945); Hero->SetLightColor(FLinearColor(1, .64f, .39f)); Hero->SetIntensity(.4f); Hero->SetCastShadows(false); Hero->VolumetricScatteringIntensity = 0; Hero->RegisterComponent();
	for (TActorIterator<APointLight> It(GetWorld()); It; ++It) if (UPointLightComponent* L = Cast<UPointLightComponent>(It->GetLightComponent())) { Lamps.Add(L); Lit.Add(L->Intensity); }
	float Lampish = 1; if (FParse::Value(FCommandLine::Get(), TEXT("-ltlamps="), Lampish)) for (float& Q : Lit) Q *= Lampish; // -ltlamps=3 to try them brighter, -ltlampshade to try them without shadows
	if (FParse::Param(FCommandLine::Get(), TEXT("ltlampshade"))) for (UPointLightComponent* L : Lamps) L->SetCastShadows(false);
	UE_LOG(LogTemp, Display, TEXT("LT lamps %d, the first burns at %.2f"), Lamps.Num(), Lit.Num() ? Lit[0] : 0);
	Fx = GetWorld()->SpawnActor<ALtFx>(); Noise = NewObject<ULtNoise>(this); Noise->Begin(GetWorld());
	for (const char* S : SkillIds) { const FString N(S); if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Screen/i_%s.i_%s"), *N, *N))) Icons.Add(N, T); }
	Game.OnEvent = [this](const lt::Event& E, const Snapshot& S) { Happened(E, S); };
	Game.Pick = [this]() { int32 I = PickAt(Mouse); if (I < 0 && std::hypot(Game.Glide.X, Game.Glide.Y) > .3) { const FVector2D G = Ground(Mouse) - FVector2D(Game.Glide.X, Game.Glide.Y); I = PickAt(Eye.Screen(LtLook::At(G.X, G.Y))); } return I; }; // while the camera is still coming after a teleport, whoever will be under the mouse when it gets there
	Game.Aim = [this]() { const FVector2D G = Ground(Mouse); return Vec{ G.X - Game.Glide.X, G.Y - Game.Glide.Y }; }; // measured from where you are, not from the camera
	SAssignNew(Screen, SLtScreen, this); Screen->SetVisibility(EVisibility::HitTestInvisible);
	if (UGameViewportClient* V = GetWorld()->GetGameViewport()) { V->AddViewportWidgetContent(Screen.ToSharedRef(), 5); V->SetMouseCaptureMode(EMouseCaptureMode::NoCapture); V->SetHideCursorDuringCapture(false); }
	FInputModeGameAndUI M; M.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways); M.SetHideCursorDuringCapture(false); SetInputMode(M);
	FString Who; if (FParse::Value(FCommandLine::Get(), TEXT("-ltplay="), Who)) { bScript = true; FString S; FParse::Value(FCommandLine::Get(), TEXT("-ltout="), Out); if (FParse::Value(FCommandLine::Get(), TEXT("-ltshots="), S, false)) { TArray<FString> P; S.ParseIntoArray(P, TEXT(",")); for (const FString& Q : P) Shots.Add(FCString::Atod(*Q)); } }
	Cls K = Cls::Mill; for (int32 I = 0; I < 4; I++) if (Who == ClsIds[I] || Who == TEXT("all")) Cast_.Add(Cls(I));
	if (Cast_.Num()) { K = Cast_[0]; Cast_.RemoveAt(0); } Left = Shots;
	if (FParse::Param(FCommandLine::Get(), TEXT("ltbots"))) StartBots(K); else StartRoom(K);
}
void ALtHands::EndPlay(const EEndPlayReason::Type Why)
{
	if (UGameViewportClient* V = GetWorld()->GetGameViewport(); V && Screen) V->RemoveViewportWidgetContent(Screen.ToSharedRef());
	Screen.Reset(); Local.reset(); Super::EndPlay(Why);
}

// ---- Matches ----
void ALtHands::StartRoom(Cls Kind)
{
	Mine = Kind; bRoom = true; const std::vector<Seat> R = { { "You", Kind, 0, false }, { "Target dummy", Cls::Mill, 1, false } };
	Local = std::make_unique<LocalGame>(Game, R, true, []() { return double(FMath::FRand()) * .999999; }); Begin();
}
void ALtHands::StartBots(Cls Kind)
{
	Mine = Kind; bRoom = false; const Random Rnd = []() { return double(FMath::FRand()) * .999999; }; const std::vector<Seat> R = FillRoster({ { "You", Kind, 0, false } }, Rnd);
	Local = std::make_unique<LocalGame>(Game, R, false, Rnd); Begin();
}
void ALtHands::Begin()
{
	for (ALtFighter* F : Fighters) if (F) F->Destroy();
	Fighters.Reset(); Fx->Clear(); Game.Use = { Classes[int(Mine)].Left, Classes[int(Mine)].Right }; bMenu = false; Numbers.Reset(); Feed.Reset(); Tally = {}; Soft.Reset(); Banner.Reset(); BannerA = 0; Veil = 1; Watch = 0; Cds = {}; for (FLtPulse& P : Pulse) P = {};
	for (int32 I = 0; I < int32(Game.Roster.size()); I++) { ALtFighter* F = GetWorld()->SpawnActor<ALtFighter>(); F->Setup(Game.Roster[I].C, Game.TeamOf(Game.Roster[I].Team), bRoom && I == 1); F->FollowTick(this); Fighters.Add(F); }
}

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
void ALtHands::MenuPick(int32 I)
{
	Noise->Play(TEXT("select"), -8);
	if (I == 0) bMenu = false; else if (I <= 4) { if (bRoom) StartRoom(Cls(I - 1)); else StartBots(Cls(I - 1)); } else if (I == 5) StartRoom(Mine); else if (I == 6) { Wins[0] = Wins[1] = 0; StartBots(Mine); } else ConsoleCommand(TEXT("quit"));
}
bool ALtHands::MenuClick() { for (int32 I = 0; I < MenuItems().Num(); I++) if (MenuSpot(I, Eye.Wide).IsInside(Mouse)) { MenuPick(I); return true; } return false; }
void ALtHands::Keys()
{
	if (WasInputKeyJustPressed(EKeys::Escape)) { bMenu = !bMenu; Game.Drop(); return; }
	if (WasInputKeyJustPressed(EKeys::M)) Noise->bMute = !Noise->bMute;
	if (WasInputKeyJustPressed(EKeys::F3)) bFps = !bFps;
	if (bMenu) { if (WasInputKeyJustPressed(EKeys::LeftMouseButton)) MenuClick(); return; }
	const bool bRunDown = WasInputKeyJustPressed(EKeys::LeftMouseButton), bRightDown = WasInputKeyJustPressed(EKeys::RightMouseButton);
	if (!Game.Predicting()) { if (bRunDown || bRightDown) Watch++; }
	else
	{
		if (bRunDown) { if (IsInputKeyDown(EKeys::LeftShift)) Game.StartCast(Side::Left); else Game.StartRun(); }
		if (bRightDown) Game.StartCast(Side::Right);
	}
	if (WasInputKeyJustReleased(EKeys::LeftMouseButton)) { Game.LetGo(Side::Left); Game.StopRun(); }
	if (WasInputKeyJustReleased(EKeys::RightMouseButton)) Game.LetGo(Side::Right);
	static const FKey Rs[5] = { EKeys::Q, EKeys::W, EKeys::E, EKeys::R, EKeys::A }, Ls[5] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five };
	for (int32 I = 0; I < Classes[int(Mine)].Skills; I++) { if (WasInputKeyJustPressed(Rs[I])) { Game.Use.Right = I; Noise->Play(TEXT("select"), -8); } if (WasInputKeyJustPressed(Ls[I])) { Game.Use.Left = I; Noise->Play(TEXT("select"), -8); } }
}

// ---- Every frame ----
void ALtHands::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt); if (Dt > 0) Fps = FMath::Lerp(Fps, 1. / Dt, .05); Dt = FMath::Min(Dt, .1f); Now += Dt;
	int32 W = 1920, H = 1080; GetViewportSize(W, H);
	if (H != Drawn && H > 0) // Every pixel is drawn up to 1440 lines; above that the picture is drawn at 1440 and built up over a few frames. The window only has its real size once the game is running.
	{
		Drawn = H; float Part = FMath::Clamp(144000.f / H, 50.f, 100.f); FParse::Value(FCommandLine::Get(), TEXT("-ltscale="), Part);
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) V->Set(Part, ECVF_SetByConsole); UE_LOG(LogTemp, Display, TEXT("LT window %d by %d, drawn at %.0f%%"), W, H, Part);
	}
	Eye.Wide = 1080. * W / FMath::Max(1, H); double X, Y; if (GetMousePosition(X, Y)) Mouse = FVector2D(X, Y) * (1080. / FMath::Max(1, H));
	if (bScript) Script(Dt); else Keys();
	const uint64 T0 = FPlatformTime::Cycles64();
	if (Local && !(bMenu && !bScript)) Local->Advance(Dt, Now);
	if (Local && !bRoom && Local->Game->Over) // a breath between rounds
	{
		static double Rest = 0; if (Rest == 0) { Rest = Now + 5; if (Local->Game->Winner >= 0) Wins[Game.TeamOf(Local->Game->Winner)]++; Noise->Play(Local->Game->Winner == Game.Roster[Game.Me].Team ? TEXT("win") : TEXT("lose"), -6); }
		else if (Now > Rest) { Rest = 0; if (FMath::Max(Wins[0], Wins[1]) >= WinAt) Wins[0] = Wins[1] = 0; StartBots(Mine); }
	}
	if (Local && Game.Draw(Now, bMenu ? 0 : Dt, Local->Share())) Frame(Dt);
	Spent += FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - T0); Frames++;
}
void ALtHands::Frame(float Dt)
{
	const View& V = Game.Shown; for (int32 I = 0; I < Fighters.Num() && I < int32(V.U.size()); I++) if (Fighters[I]) Fighters[I]->Show(V.U[I], Dt);
	Watching(Dt); Fx->Frame(V, Game, Fighters, Dt, Eye.P, Focus); Noise->Frame(V, Dt, Eye.P, Focus);
	static const bool bSteady = FParse::Param(FCommandLine::Get(), TEXT("ltsteady"));
	if (!bSteady) for (int32 I = 0; I < Lamps.Num(); I++) if (Lamps[I] && FVector::DistSquared2D(Lamps[I]->GetComponentLocation(), Focus) < FMath::Square(4500.)) Lamps[I]->SetIntensity(Lit[I] * (.86 + .1 * FMath::Sin(Now * 7 + I * 2.1) + .08 * FMath::Sin(Now * 17 + I))); // flames are never still
	Hover = Game.bOwn && !bMenu ? PickAt(Mouse) : -1; CurrentMouseCursor = !bMenu && (Game.Locked >= 0 || Hover >= 0) ? EMouseCursor::Crosshairs : EMouseCursor::Default; Words(Dt);
	if (World) { UKismetMaterialLibrary::SetVectorParameterValue(this, World, TEXT("Hero"), FLinearColor(Focus.X, Focus.Y, Game.bOwn ? Focus.Z : -99999, 0)); UKismetMaterialLibrary::SetScalarParameterValue(this, World, TEXT("Tide"), bRoom ? Arena + 1.5 : TideRadius(V.K) + (V.K > Tide::Start ? 0 : 1.5)); }
}
void ALtHands::Watching(float Dt)
{
	const View& V = Game.Shown; const ViewUnit* T = nullptr;
	static const bool bFight = FParse::Param(FCommandLine::Get(), TEXT("ltwatch")); // in a test the camera keeps to the thick of the fight
	if (bFight && !bRoom) { double Least = 1e9; for (int32 I = 0; I < int32(V.U.size()); I++) if (V.U[I].Is(Alive) && I != Game.Me) { double D = I == Watch ? -4 : 0; for (int32 J = 0; J < int32(V.U.size()); J++) if (V.U[J].Is(Alive) && J != Game.Me) D += FMath::Min(40., std::hypot(V.U[J].X - V.U[I].X, V.U[J].Y - V.U[I].Y)); if (D < Least) { Least = D; T = &V.U[I]; } } if (T) Watch = int32(T - V.U.data()); }
	else if (Game.bOwn) T = &V.U[Game.Me];
	else { TArray<const ViewUnit*> L; for (int32 Any = 0; Any < 2 && L.IsEmpty(); Any++) for (int32 I = 0; I < int32(V.U.size()); I++) if (V.U[I].Is(Alive) && (Any || Game.Roster[I].Team == Game.Roster[Game.Me].Team)) L.Add(&V.U[I]); if (L.Num()) T = L[Watch % L.Num()]; }
	if (T)
	{
		const FVector P = LtLook::At(T->X, T->Y);
		if (Game.bOwn && !(bFight && !bRoom)) { Focus = P + LtLook::At(Game.Glide.X, Game.Glide.Y); Pan = FVector::ZeroVector; } else if (FVector::Dist(Focus, P) > 8000) { Focus = P; Pan = FVector::ZeroVector; }
		else { const FVector Off = Focus - P, C = Pan + Off * 9; Pan = (Pan - C * 9 * Dt) * FMath::Exp(-9 * Dt); Focus = P + (Off + C * Dt) * FMath::Exp(-9 * Dt); } // sets off and settles gently, whoever it goes to next
	}
	Shake = FMath::Max(0., Shake - Dt * 3.2); ShakeT += Dt; const FVector J = FVector(FMath::Sin(ShakeT * 41), FMath::Sin(ShakeT * 33 + 1.3), 0) * Shake * Shake * 14;
	Eye.Tan = FMath::Tan(FMath::DegreesToRadians(HalfFov)); const double Asp = Eye.Wide / 1080, Zoom = 1800 / (Eye.Tan * FMath::Clamp(Asp, 1.2, 2.)); const FVector At = Focus + FVector(0, 0, 90) + J;
	Eye.P = At + CamDir * Zoom; Eye.F = (At - Eye.P).GetSafeNormal(); Eye.R = FVector::CrossProduct(FVector::UpVector, Eye.F).GetSafeNormal(); Eye.U = FVector::CrossProduct(Eye.F, Eye.R);
	Cam->SetActorLocationAndRotation(Eye.P, FRotationMatrix::MakeFromXZ(Eye.F, Eye.U).ToQuat()); Cam->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2 * FMath::Atan(Eye.Tan * Asp))); Hero->SetWorldLocation(Focus + FVector(80, 80, 420));
}
void ALtHands::Happened(const lt::Event& E, const Snapshot& S)
{
	Fx->Event(E, S, Game, Fighters); Noise->Event(E, S, Game, (E.E == Ev::Puff || E.E == Ev::Block) && Fx->WetAt(E.X, E.Y));
	auto F = [&](int32 I) -> ALtFighter* { return Fighters.IsValidIndex(I) ? Fighters[I].Get() : nullptr; }; const FVector W = LtLook::At(E.X, E.Y, 2.4); const auto Col = [](uint32 C) { return FLinearColor(FColor(C >> 16 & 255, C >> 8 & 255, C & 255)); };
	switch (E.E)
	{
	case Ev::Cast: if (ALtFighter* Q = F(E.A)) Q->CastSkill(Classes[int(Game.Roster[E.A].C)].S[E.B].Id); if (E.A == Game.Me && E.B >= 0 && E.B < 5) Pulse[E.B] = { Now, .16, FLinearColor::White }; break;
	case Ev::Tele: if (ALtFighter* Q = F(E.A)) Q->Jumped(); if (E.A == Game.Me) Jumps++; break;
	case Ev::Hit:
		if (ALtFighter* Q = F(E.A)) Q->Hit(E.Amt, Focus);
		if (E.A == Game.Me) Shake = FMath::Max(Shake, FMath::Clamp(E.Amt / 400, 0., .8)); // quick light hits do not pile up
		if (bRoom && E.A != Game.Me) { if (!Tally.N || Now - Tally.Last > 3) { Tally = {}; Tally.From = Now; } Tally.Last = Now; Tally.Sum += E.Amt; Tally.Best = FMath::Max(Tally.Best, E.Amt); Tally.N++; if (Stage >= 0 && Stage < 5) Dealt[Stage] += E.Amt; }
		if (E.B == Game.Me || E.A == Game.Me) Numbers.Add({ Now, .8, W, FString::FromInt(FMath::RoundToInt(E.Amt)), 20 + FMath::Min(20., E.Amt / 11), E.A == Game.Me ? Col(0xff5b62) : Col(0xfff0c8), FMath::FRandRange(-14., 14.) }); break;
	case Ev::PetHit: if (E.A == Game.Me) Numbers.Add({ Now, .6, W, FString::FromInt(FMath::RoundToInt(E.Amt)), 18, Col(0x9fe0f0), FMath::FRandRange(-10., 10.) }); break;
	case Ev::Stun: if (E.A >= 0 && E.A < int32(S.U.size())) Numbers.Add({ Now, .9, LtLook::At(S.U[E.A].X, S.U[E.A].Y, 2.4), TEXT("Stunned"), 22, Col(0x9feaff), 0 }); break;
	case Ev::Block: Numbers.Add({ Now, .6, W, TEXT("Blocked"), 20, Col(0xd9d2ff), 0 }); break;
	case Ev::Kill:
	{
		if (ALtFighter* Q = F(E.A)) Q->Die(); Shake = FMath::Min(1., Shake + .5 * Close(E.X, E.Y)); if (E.A < 0) break; const bool bBy = E.B >= 0; const bool bFoe = bBy && Game.TeamOf(Game.Roster[E.B].Team);
		Feed.Add({ Now, bBy ? Str(Game.Roster[E.B].Name) + TEXT(" butchered ") + Str(Game.Roster[E.A].Name) : TEXT("The tide took ") + Str(Game.Roster[E.A].Name), !bBy ? Col(0xb3abd0) : E.B == Game.Me ? Bone : bFoe ? Col(0xff5560) : Col(0x58a6ff) }); if (Feed.Num() > 5) Feed.RemoveAt(0); break;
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
	FString B; const double K = V.K; const bool bOver = Local && !bRoom && Local->Game->Over;
	if (bOver) B = Local->Game->Winner < 0 ? TEXT("Nobody takes the round") : Local->Game->Winner == Game.Roster[Game.Me].Team ? TEXT("Your crew takes the round") : TEXT("The round is lost");
	else if (bRoom) { if (K < 2.5) B = TEXT("Practice room"); } else if (K < 0) B = FString::Printf(TEXT("Round %d in %d"), Wins[0] + Wins[1] + 1, FMath::CeilToInt(-K)); else if (K < 1) B = TEXT("Fight");
	else if (Game.bOwn) { if (V.U[Game.Me].Is(Wet)) B = TEXT("Get out of the water"); else if (K < 4) B = TEXT("The enemy is far to the right"); else if (K > Tide::Start - 5 && K < Tide::Start + 2) B = TEXT("The tide is rising"); }
	if (!B.IsEmpty()) Banner = B; BannerA = Toward(BannerA, B.IsEmpty() ? 0 : 1, Dt * (B.IsEmpty() ? 4 : 9)); Numbers.RemoveAll([&](const FLtNumber& N) { return Now - N.T >= N.D; });
	double Y = 330; Feed.RemoveAll([&](const FLtNote& F) { return Now - F.T >= 7; }); for (FLtNote& F : Feed) { F.Y = FMath::Lerp(F.Y, Y, .25); Y += 24; }
}

// Plays the practice room by itself: every skill at the dummy in turn, then a chain of teleports, then a run, taking pictures on the way.
void ALtHands::Script(float Dt)
{
	const double Lead = 4, Each = 2.4, T = Now - From - Lead; const int32 N = Classes[int(Mine)].Skills; const View& V = Game.Shown;
	while (Left.Num() && Now - From >= Left[0]) { FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("C:/Lasttideunreal/LastTide/Saved/Film/%s_%s_%05.2f.png"), *Out, ANSI_TO_TCHAR(ClsIds[int(Mine)]), Left[0]), true, false); Left.RemoveAt(0); }
	if (Game.Predicting() && V.U.size() > 1) { const FVector2D P(V.U[0].X, V.U[0].Y); if (Dt > 0 && !LastPos.IsZero()) { const double G = FVector2D::Distance(P, LastPos) / Dt; if (G < 60) WorstGap = FMath::Max(WorstGap, G); } LastPos = P; }
	static const double Stop = [] { float Q = 0; FParse::Value(FCommandLine::Get(), TEXT("-ltstop="), Q); return double(Q); }(); if (Stop > 0 && Now - From > Stop) { UE_LOG(LogTemp, Display, TEXT("LT started and stopped cleanly")); ConsoleCommand(TEXT("quit")); return; }
	static const bool bMenus = FParse::Param(FCommandLine::Get(), TEXT("ltmenu")); // opens the Esc menu and clicks its way through it
	if (bMenus)
	{
		static int32 Step = 0; static const int32 Picks[] = { 2, 6, 4, 5, 0, 7 }; if (Step >= 12) return; const int32 I = Picks[Step / 2]; Mouse = MenuSpot(I, Eye.Wide).GetCenter();
		if (Now - From > 2 + Step * 1.2)
		{
			if (Step++ % 2 == 0) { bMenu = true; Game.Drop(); }
			else { const bool bHit = MenuClick(); UE_LOG(LogTemp, Display, TEXT("LT menu '%s' hit %d, menu %s, %s, %s, %d fighters"), *MenuItems()[I], bHit, bMenu ? TEXT("open") : TEXT("shut"), bRoom ? TEXT("practice") : TEXT("bots"), ANSI_TO_TCHAR(ClsIds[int(Mine)]), int32(Game.Roster.size())); }
		}
		return;
	}
	if (T < 0 || V.U.size() < 2) { Mouse = FVector2D(Eye.Wide / 2, 300); if (bRoom && Mine == Cls::Sea && T > -3 && T < -2.5) { Local->Game->Units[0].X = .2; Local->Game->Units[0].Y = -.2; } return; }
	static bool bAsked = false; if (!bAsked && T > .5 && FParse::Param(FCommandLine::Get(), TEXT("ltprofile"))) { bAsked = true; ConsoleCommand(TEXT("r.ProfileGPU.ShowUI 0")); ConsoleCommand(TEXT("ProfileGPU")); }
	const double Wall = FPlatformTime::Seconds(); if (Real > 0) { Seen++; Draw_ += Wall - Real; Slow = FMath::Max(Slow, Wall - Real); if (Wall - Real > .045) UE_LOG(LogTemp, Display, TEXT("LT hitch %.0f ms at %.2f"), (Wall - Real) * 1000, Now - From); Gpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)); Cpu += FPlatformTime::ToMilliseconds(FMath::Max(GGameThreadTime, GRenderThreadTime)); } Real = Wall;
	if (!bRoom) { if (Left.IsEmpty() && T > 60) { UE_LOG(LogTemp, Display, TEXT("LT bots t %.1f rounds %d %d game %.3f ms a frame, %.0f frames a second, slowest %.0f ms"), T, Wins[0], Wins[1], Spent / Frames, Seen / FMath::Max(.001, Draw_), Slow * 1000); ConsoleCommand(TEXT("quit")); } return; }
	const FVector2D You(V.U[0].X, V.U[0].Y), Foe(V.U[1].X, V.U[1].Y); const int32 S = int32(T / Each); const double In = FMath::Fmod(T, Each); FVector2D Aim = Foe;
	if (S < N - 1) { if (S != Stage) { Stage = S; Game.Use.Right = S + 1; Game.StartCast(Side::Right); } if (In > 1.5) Game.LetGo(Side::Right); }
	else if (S == N - 1) { if (S != Stage && In > .1) { Stage = S; Game.Use.Right = 0; Game.StartCast(Side::Right); } Aim = Foe + FVector2D(FMath::Cos(T * 2), FMath::Sin(T * 2)) * 7; if (In > 2.1) Game.LetGo(Side::Right); }
	else if (S <= N) { if (S != Stage) { Stage = S; Game.StartRun(); } Aim = You + FVector2D(FMath::Cos(T * 1.6), FMath::Sin(T * 1.6)) * 6; }
	else
	{
		FString D; for (int32 I = 0; I < N - 1; I++) D += FString::Printf(TEXT(" %s %d"), ANSI_TO_TCHAR(SkillIds[int(Classes[int(Mine)].S[I + 1].Id)]), FMath::RoundToInt(Dealt[I]));
		UE_LOG(LogTemp, Display, TEXT("LT played %s:%s | teleports %d | fastest step %.1f tiles a second | game code %.3f ms a frame"), ANSI_TO_TCHAR(ClsIds[int(Mine)]), *D, Jumps, WorstGap, Spent / Frames);
		if (Seen) UE_LOG(LogTemp, Display, TEXT("LT speed: %.0f frames a second, graphics card %.2f ms, processor %.2f ms, slowest frame %.0f ms"), Seen / Draw_, Gpu / Seen, Cpu / Seen, Slow * 1000); Seen = 0; Draw_ = Gpu = Cpu = Slow = Real = 0;
		if (Cast_.Num()) { const Cls K = Cast_[0]; Cast_.RemoveAt(0); From = Now; Left = Shots; Stage = -1; Jumps = 0; WorstGap = 0; LastPos = FVector2D::ZeroVector; for (double& Q : Dealt) Q = 0; StartRoom(K); } else ConsoleCommand(TEXT("quit"));
		return;
	}
	Mouse = Eye.Screen(LtLook::At(Aim.X + Game.Glide.X, Aim.Y + Game.Glide.Y, FVector2D::Distance(Aim, Foe) < .01 ? 1 : 0));
}
