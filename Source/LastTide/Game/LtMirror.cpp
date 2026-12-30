#include "LtMirror.h"
#include "LtSay.h"
#include "LtHands.h"
#include "LtPools.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

namespace { constexpr double Face = -13; } // how high the water lies, in cm: between the pools and the sea, which are a hand apart

ALtMirror::ALtMirror()
{
	PrimaryActorTick.bCanEverTick = false;
	Lens = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("Lens")); RootComponent = Lens;
	Lens->bCaptureEveryFrame = false; Lens->bCaptureOnMovement = false; Lens->bAlwaysPersistRenderingState = true;
	Lens->CaptureSource = ESceneCaptureSource::SCS_SceneColorSceneDepth; // light, and how far away it is: water with nothing over it stays as it was painted
	Lens->PostProcessBlendWeight = 0;
	// A picture that is about to be broken up by brushstrokes needs no shadows, mist, bounced light or fine edges.
	FEngineShowFlags& S = Lens->ShowFlags;
	S.SetDynamicShadows(false); S.SetContactShadows(false); S.SetLumenGlobalIllumination(false); S.SetLumenReflections(false); S.SetGlobalIllumination(false); S.SetAmbientOcclusion(false); S.SetDistanceFieldAO(false);
	S.SetScreenSpaceReflections(false); S.SetReflectionEnvironment(false); S.SetFog(false); S.SetVolumetricFog(false); S.SetAtmosphere(false); S.SetAntiAliasing(false); S.SetTemporalAA(false);
	S.SetMotionBlur(false); S.SetBloom(false); S.SetEyeAdaptation(false); S.SetDepthOfField(false); S.SetDecals(false);
}
void ALtMirror::BeginPlay()
{
	Super::BeginPlay();
	Picture = LoadObject<UTextureRenderTarget2D>(nullptr, TEXT("/Game/Look/Mirror.Mirror")); World = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Look/World.World")); Lens->TextureTarget = Picture;
	if (!Picture) { LT_SAY(Warning, TEXT("LT no picture for the mirror to paint on")); return; }
	// Seen from below, the ground would hide everything. The water must not see itself, and it paints its own sky. Grass is too fine to matter.
	static const TCHAR* Not[] = { TEXT("earth"), TEXT("flags"), TEXT("pools"), TEXT("sea"), TEXT("dome"), TEXT("fallen") };
	int32 N = 0; for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UStaticMeshComponent*> All(*It);
		for (UStaticMeshComponent* C : All) if (const UStaticMesh* M = C->GetStaticMesh())
		{
			const FString Name = M->GetName().ToLower(); bool bOut = Name.StartsWith(TEXT("tuft")); for (const TCHAR* Q : Not) bOut |= Name == Q; if (bOut) { Lens->HideComponent(C); N++; }
		}
	}
	LT_SAY(Display, TEXT("LT the mirror leaves out %d pieces of ground and water"), N);
}
bool ALtMirror::Wet(const FLtEye& Eye, double Tide) const
{
	for (int32 Y = 0; Y <= 16; Y++) for (int32 X = 0; X <= 28; X++)
	{
		const FVector D = Eye.Ray(FVector2D(Eye.Wide * X / 28, 1080. * Y / 16)); if (D.Z > -.004) continue;
		const FVector2D G = FVector2D(Eye.P + D * ((Eye.P.Z - Face) / -D.Z)) / 100; if (G.SizeSquared() > FMath::Square(Tide - 2) || LtPools::At(G.X, G.Y)) return true;
	}
	return false;
}
void ALtMirror::Look(const FLtEye& Eye, double Tide, int32 Quality, double Lines)
{
	static const double Part[4] = { 0, .40, .45, .50 }; const bool bOn = bAllowed && Picture && Quality > 0 && Wet(Eye, Tide);
	if (World && Shown != float(bOn)) { Shown = bOn; UKismetMaterialLibrary::SetScalarParameterValue(this, World, TEXT("Mirror"), Shown); }
	if (!bOn) return;
	const int32 H = FMath::Clamp(FMath::RoundToInt32(Lines * Part[FMath::Clamp(Quality, 0, 3)]), 64, 1200), W = FMath::RoundToInt32(H * Eye.Wide / 1080);
	if (Picture->SizeX != W || Picture->SizeY != H) Picture->ResizeTarget(W, H);
	// Turned over, right stays right and up becomes down, so the water reads this picture upside down (see N_Pool and N_Sea).
	const FVector Over(1, 1, -1), P = Eye.P * Over + FVector(0, 0, 2 * Face);
	Lens->SetWorldLocationAndRotation(P, FRotationMatrix::MakeFromXZ(Eye.F * Over, -(Eye.U * Over)).ToQuat()); Lens->FOVAngle = FMath::RadiansToDegrees(2 * FMath::Atan(Eye.Tan * W / H));
	Lens->CaptureSceneDeferred();
}
