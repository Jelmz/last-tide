#include "LtFighter.h"
#include "LtBody.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
namespace
{
	const FName NIdle("idle"), NRun("run"), NWhirl("whirl"), NStun("stun"), NHit("hit"), NCast("cast"), NCast2("cast2"), NSlice("slice"), NVault("vault"), NDie("die");
	constexpr double VaultLong = .84, VaultLands = .62; // the leap as it was drawn, and when in it he lands
	constexpr double Rise = 5.2; // how fast a body gathers itself out of the water again
	double Ease(double Rate, double Dt) { return 1 - FMath::Exp(-Dt * Rate); }
	double Angle(double From, double To) { return FMath::DegreesToRadians(FMath::FindDeltaAngleDegrees(FMath::RadiansToDegrees(From), FMath::RadiansToDegrees(To))); }
	double Turns(double A) { A = FMath::Fmod(A, TWO_PI); return A < 0 ? A + TWO_PI : A; }
}

ALtFighter::ALtFighter()
{
	PrimaryActorTick.bCanEverTick = false;
	Foot = CreateDefaultSubobject<USceneComponent>(TEXT("Foot")); RootComponent = Foot;
	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body")); Body->SetupAttachment(Foot);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetGenerateOverlapEvents(false); Body->BoundsScale = 2;
}
ULtBody* ALtFighter::Mover() const { return ::Cast<ULtBody>(Body->GetAnimInstance()); }

void ALtFighter::Number(int32 Slot, float V)
{
	if (bDummy) { for (UStaticMeshComponent* S : Straw) S->SetCustomPrimitiveDataFloat(Slot, V); }
	else Body->SetCustomPrimitiveDataFloat(Slot, V);
}

void ALtFighter::Setup(Cls InKind, int32 InSide, bool bInDummy)
{
	Kind = InKind; Side = InSide; bDummy = bInDummy;
	const FLinearColor C = LtLook::Side(Side);
	if (bDummy)
	{
		Body->SetVisibility(false); Foot->SetRelativeScale3D(FVector(LtLook::Size));
		UStaticMesh* Rod = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")); UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		UMaterialInterface* Ink = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Look/M_Ink.M_Ink"));
		auto Part = [&](UStaticMesh* M, double R, double H, const TCHAR* Stuff, FVector At, FRotator Turn = FRotator::ZeroRotator)
		{
			UStaticMeshComponent* P = NewObject<UStaticMeshComponent>(this); P->SetupAttachment(Foot); P->SetStaticMesh(M); P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			P->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Look/Surfaces/F_%s.F_%s"), Stuff, Stuff))); P->SetOverlayMaterial(Ink);
			P->SetRelativeLocationAndRotation(At * 100, Turn); P->SetRelativeScale3D(FVector(R * 2, R * 2, H)); P->RegisterComponent(); Straw.Add(P);
		};
		Part(Rod, .062, 1.75, TEXT("wood"), { 0, 0, .875 }); Part(Rod, .045, 1.35, TEXT("wood"), { 0, -.02, 1.32 }, FRotator(90, 0, 0)); Part(Rod, .33, .07, TEXT("wood"), { 0, 0, .035 });
		Part(Ball, .27, .78, TEXT("sail"), { 0, .02, 1.08 }); Part(Ball, .19, .40, TEXT("sail"), { 0, .02, 1.66 });
		for (double X : { -.5, .5 }) Part(Ball, .10, .44, TEXT("sail"), { X, 0, 1.32 }, FRotator(90, 0, 0));
		for (double Y : { .84, 1.46 }) Part(Rod, .17, .05, TEXT("leather"), { 0, .02, Y });
		struct { double R; const TCHAR* S; } Rings[] = { { .20, TEXT("team") }, { .135, TEXT("cream") }, { .065, TEXT("team") } };
		for (auto& Q : Rings) for (double Z : { 1., -1. }) Part(Rod, Q.R, .02, Q.S, { 0, .02 + Z * (.275 + (.2 - Q.R) * .12), 1.10 }, FRotator(0, 0, 90)); // the mark to aim at, front and back
	}
	else
	{
		const FString N = ClsIds[int(Kind)], Base = FString::Printf(TEXT("/Game/Fighters/%s/%s/SkeletalMeshes/%s"), *N, *N, *N);
		auto Load = [&](const FString& Tail) { const FString P = Base + Tail; return P + TEXT(".") + N + Tail; };
		Body->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, *Load(FString()))); Body->SetRelativeScale3D(FVector(LtLook::Size));
		Body->SetAnimInstanceClass(ULtBody::StaticClass());
		if (ULtBody* B = Mover())
		{
			for (const TCHAR* C2 : { TEXT("idle"), TEXT("run"), TEXT("whirl"), TEXT("stun"), TEXT("hit"), TEXT("cast"), TEXT("cast2"), TEXT("slice"), TEXT("vault"), TEXT("die") })
				if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, *Load(C2), nullptr, LOAD_NoWarn | LOAD_Quiet)) B->Clips.Add(C2, A);
			B->Play(NIdle, 1, 0, true); B->At = FMath::FRand() * B->Long();
		}
		else UE_LOG(LogTemp, Error, TEXT("LT no body for %s"), *N);
	}
	Number(0, C.R); Number(1, C.G); Number(2, C.B);
	// Lamps light the ground and the walls (channel 0). Bodies are lit by the sun and the sky alone (channel 1), so nobody burns out under a lamp.
	Body->SetLightingChannels(false, true, false); for (UStaticMeshComponent* S : Straw) S->SetLightingChannels(false, true, false);
	Mark = NewObject<UStaticMeshComponent>(this); Mark->SetupAttachment(Foot); Mark->SetUsingAbsoluteLocation(true); Mark->SetUsingAbsoluteRotation(true); Mark->SetUsingAbsoluteScale(true);
	Mark->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Shapes/fx/fx/StaticMeshes/g_flat.g_flat"))); Mark->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Look/X_Foot.X_Foot")));
	Mark->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mark->SetCastShadow(false); Mark->bAffectDynamicIndirectLighting = false; Mark->SetWorldScale3D(FVector(2.5)); Mark->SetVisibility(false);
	const float V[8] = { C.R, C.G, C.B, float(Side), FMath::FRand() * 6, 0, 0, 0 }; for (int32 I = 0; I < 8; I++) Mark->SetCustomPrimitiveDataFloat(I, V[I]);
	Mark->RegisterComponent();
}
void ALtFighter::Warm(const FVector2D& Dir, double K)
{
	Glow = FMath::Lerp(Glow, Dir * K, .2); // passes from one lamp to the next without a jump
	const double L = Glow.Size(); const FVector2D D = L > .001 ? Glow / L : FVector2D(1, 0); Number(LtLook::Lamp, D.X); Number(LtLook::Lamp + 1, D.Y); Number(LtLook::Lamp + 2, L);
}
void ALtFighter::Detail(int32 L) { if (L != Lod && !bDummy) { Lod = L; Body->SetForcedLOD(L); } }

void ALtFighter::Act(FName Clip, float Secs, float Blend)
{
	ULtBody* B = Mover(); if (!B || !B->Clips.Contains(Clip)) return;
	const double Long = B->Clips[Clip]->GetPlayLength();
	B->Play(Clip, Secs > 0 ? Long / Secs : 1, Blend, Clip == NWhirl); Acting = Secs > 0 ? Secs : Long; LastAct = Clip;
}

void ALtFighter::FollowTick(AActor* Leader) { Body->PrimaryComponentTick.AddPrerequisite(Leader, Leader->PrimaryActorTick); }
void ALtFighter::CastSkill(Skill K)
{
	if (bDummy) return;
	double T = .5; const ClassDef& D = Classes[int(Kind)]; for (int32 I = 0; I < D.Skills; I++) if (D.S[I].Id == K) T = D.S[I].Cast;
	switch (K)
	{
	case Skill::Whirl: break;
	case Skill::Tele: Melt = .2; break;
	case Skill::Vault: Act(NVault, VaultLong, .12); break;
	case Skill::Slice: Act(NSlice, 0, .07); break; // the blade gets there as the damage does
	case Skill::Puddle: case Skill::Levi: case Skill::Geyser: case Skill::Storm: case Skill::Wave: case Skill::Ammo: Act(Mover() && Mover()->Clips.Contains(NCast2) ? NCast2 : NCast, T, .12); Charge = 1; break;
	default: Act(NCast, T, .12); Charge = 1;
	}
}

// There is no way between the two places: the body melts where it stands, and is whole again at the other end.
void ALtFighter::Jumped()
{
	if (bDummy) return;
	TrailOn = 0; Melt = 0; Gone = 1; Charge = 1.4; bPlaced = false; Tilt = FVector2D::ZeroVector; Unwind = 0;
	if (ULtBody* B = Mover()) B->Afresh();
	if (!bSpinning) Acting = 0;
}

void ALtFighter::Hit(double Amt, const FVector& From)
{
	Flash = FMath::Clamp(Amt / 300, .25, 1.);
	if (bDummy)
	{
		FVector Away = GetActorLocation() - From; Away.Z = 0; if (Away.Size() < 10) Away = FVector::ForwardVector;
		SwayV += FVector2D(Away.GetSafeNormal()) * FMath::Clamp(Amt / 60, .8, 4.); return;
	}
	LeanTo = FVector2D(FMath::FRandRange(-1., 1.), FMath::FRandRange(-1., 1.)).GetSafeNormal() * FMath::Clamp(Amt / 700, .04, .22);
	if (Acting <= .05 && !bSpinning && Amt > 40) Act(NHit, .3f, .1f);
}

void ALtFighter::Flourish() { if (Acting > 0) return; if (Kind == Cls::Mill) CastSkill(Skill::Slice); else Act(Mover() && Mover()->Clips.Contains(NCast2) ? NCast2 : NCast, .95f, .12f); }
void ALtFighter::Die()
{
	if (bDummy || !bAlive) return;
	bAlive = false; bSpinning = false; Melt = 0; Body->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
	Act(NDie, 1.1f, .1f); Hurt = 1; TrailOn = 0;
}

void ALtFighter::Show(const ViewUnit& U, float Dt)
{
	if (bDummy) { ShowDummy(U, Dt); return; }
	SetActorHiddenInGame(!bPlaced && !U.Is(Alive)); // somebody who fell before you came is not there
	if (!bAlive || !U.Is(Alive)) { if (ULtBody* B = Mover()) B->Advance(Dt); Fade(Dt); return; }
	const FVector2D P(U.X, U.Y); const double Gap = bPlaced ? FVector2D::Distance(P, Last) : 0;
	if (bPlaced && Gap <= 3 && Dt > 0)
	{
		const double Was = Speed; Speed = FMath::Lerp(Speed, Gap / Dt, Ease(18, Dt));
		Tilt.X = FMath::Lerp(Tilt.X, FMath::Clamp(Speed * .006 + (Speed - Was) / Dt * .0016, -.12, .16), Ease(10, Dt));
	}
	else if (Gap > 3) { if (ULtBody* B = Mover()) B->Afresh(); }
	Last = P; bPlaced = true;
	Height = U.Is(Vaulting) ? FMath::Sin(FMath::Clamp(U.VaultT, 0., 1.) * PI) * U.VaultH : 0;
	Hurt = 1 - U.Hp / U.Max;
	const bool bRec = U.Is(Recovering) && !U.Is(Spinning) && !U.Is(Stunned); // caught by a heavy blow: the body folds and the spell is gone
	if (bRec && !bStaggered && Gone < .3) { Act(NHit, .45f, .1f); Flash = 1; }
	bStaggered = bRec;
	const bool bWas = bSpinning; bSpinning = U.Is(Spinning); const double Want = U.Face - HALF_PI;
	if (bSpinning)
	{
		TrailOn = .1; if (!bWas) Act(NWhirl, 0, .1f);
		Yaw = FMath::Fmod(Yaw + TWO_PI / LtLook::SpinEvery * Dt, TWO_PI); Acting = 0; Unwind = 0;
	}
	else
	{
		if (bWas) // come out of the turn the way it was going instead of whipping back
		{
			if (Acting <= 0) if (ULtBody* B = Mover()) B->Play(Speed > 2 ? NRun : NIdle, 1, .22f, true);
			Unwind = Turns(Want - Yaw);
		}
		if (Unwind > .02) { Unwind = FMath::Max(0., Unwind - FMath::Min(TWO_PI / LtLook::SpinEvery, Unwind * 16 + 1) * Dt); Yaw = Want - Unwind; }
		else
		{
			Unwind = 0; const double Y0 = Yaw; Yaw += Angle(Yaw, Want) * Ease(22, Dt);
			if (Dt > 0) Tilt.Y = FMath::Lerp(Tilt.Y, FMath::Clamp(Angle(Y0, Yaw) / Dt * .012 * FMath::Min(1., Speed / 8), -.12, .12), Ease(10, Dt));
		}
	}
	SetActorLocationAndRotation(LtLook::At(U.X, U.Y, Height), FRotator(0, FMath::RadiansToDegrees(Yaw), 0));
	Pose(U, Dt);
}

void ALtFighter::Pose(const ViewUnit& U, float Dt)
{
	ULtBody* B = Mover(); if (!B) return;
	Acting = FMath::Max(0., Acting - Dt);
	if (B->Playing == NSlice && B->At > .1 && B->At < .24) TrailOn = Dt + .001; // only the blow itself leaves a mark
	bool bHeld = false;
	if (U.Is(Vaulting) && B->Playing == NVault) // in the air for as long as the leap takes: the blade comes down as he does
	{
		B->At = FMath::Clamp(U.VaultT, 0., 1.) * VaultLands * B->Long() / VaultLong; bHeld = true; Acting = VaultLong - VaultLands; if (U.VaultT > .7) TrailOn = Dt + .001;
	}
	const bool bBusy = U.Is(Busy) || U.Is(Vaulting) || U.Is(Stunned) || U.Is(Recovering) || U.Is(Spinning), bSkill = B->Playing == NCast || B->Playing == NCast2 || B->Playing == NSlice || B->Playing == NVault || B->Playing == NHit;
	// Free to run again and already moving: let the legs go, or the body skates along in the end of the last skill.
	if (Acting > 0 && !(B->Playing == NSlice && Acting > .32) && Speed > 4 && !bBusy && bSkill) Acting = 0;
	if (Acting <= 0 && !bSpinning)
	{
		const bool bGoing = Speed > (B->Playing == NRun ? 1.4 : 2.4); // two limits, so a slow step does not flicker between them
		const FName N = U.Is(Stunned) && Speed < 2 ? NStun : bGoing ? NRun : NIdle;
		if (B->Playing != N) B->Play(N, 1, .2f, true);
		B->Rate = N == NRun ? FMath::Clamp(Speed / 8.5, .8, 1.75) : 1;
	}
	if (!bHeld) B->Advance(Dt);
	LeanTo = FMath::Lerp(LeanTo, FVector2D::ZeroVector, Ease(10, Dt)); Lean = FMath::Lerp(Lean, LeanTo, Ease(30, Dt));
	if (bSpinning) Tilt = FMath::Lerp(Tilt, FVector2D::ZeroVector, Ease(10, Dt));
	Body->SetRelativeLocationAndRotation(FVector(0, 0, Gone * Gone * 30), FQuat(FVector::YAxisVector, -(Lean.Y + Tilt.Y)) * FQuat(FVector::XAxisVector, -(Lean.X + Tilt.X)));
	Fade(Dt);
}

void ALtFighter::Fade(float Dt)
{
	if (Melt > 0) { Melt = FMath::Max(0., Melt - Dt); Gone = FMath::Min(1., Gone + Dt * 13); }
	else Gone = FMath::Max(0., Gone - Dt * Rise);
	Flash = FMath::Max(0., Flash - Dt * 5.5); Charge = FMath::Max(0., Charge - Dt * 3.2); TrailOn = FMath::Max(0., TrailOn - Dt);
	Number(LtLook::Gone, Gone); Number(LtLook::Flash, Flash); Number(LtLook::Charge, Charge); Number(LtLook::Hurt, bDummy ? 0 : Hurt); Number(LtLook::Foot, GetActorLocation().Z);
	if (Mark) { const FVector P = GetActorLocation(); const bool bSeen = bAlive && bPlaced && Gone < .6; if (Mark->IsVisible() != bSeen) Mark->SetVisibility(bSeen); if (bSeen) { Mark->SetWorldLocation(FVector(P.X, P.Y, 7)); Mark->SetCustomPrimitiveDataFloat(5, bMine); Mark->SetCustomPrimitiveDataFloat(6, 1 - Gone); Mark->SetCustomPrimitiveDataFloat(7, FMath::Clamp(P.Z / 250, 0., 1.)); } }
}

void ALtFighter::ShowDummy(const ViewUnit& U, float Dt)
{
	for (float Left = Dt; Left > 0; Left -= 1 / 120.f) { const double H = FMath::Min(Left, 1 / 120.f); SwayV += (Sway * -130 - SwayV * 6) * H; Sway += SwayV * H; }
	Sway = Sway.GetClampedToMaxSize(.5); bPlaced = true;
	const FVector Axis = FVector::CrossProduct(FVector::UpVector, FVector(Sway, 0)).GetSafeNormal(); // rocks away from the blow
	SetActorLocationAndRotation(LtLook::At(U.X, U.Y), FQuat(Axis, Sway.Size()) * FRotator(0, FMath::RadiansToDegrees(U.Face) - 90, 0).Quaternion());
	Fade(Dt);
}

bool ALtFighter::BladeEnds(FVector& Tip, FVector& Root) const
{
	static const FName Blade("weapon");
	if (bDummy || Kind != Cls::Mill || Body->GetBoneIndex(Blade) == INDEX_NONE) return false;
	const FTransform T = Body->GetBoneTransform(Blade); Tip = T.TransformPosition(FVector(0, 200, 0)); Root = T.TransformPosition(FVector(0, 50, 0)); return true;
}
FVector ALtFighter::Middle(double Up) const { return GetActorLocation() + FVector(0, 0, Up * 100); }
