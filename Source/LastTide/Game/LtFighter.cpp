#include "LtFighter.h"
#include "LtSay.h"
#include "LtPrefs.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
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
	Body->SetCustomPrimitiveDataFloat(Slot, V);
}

void ALtFighter::Setup(Cls InKind, int32 InSide, bool bInDummy)
{
	Kind = InKind; Side = InSide; bDummy = bInDummy;
	const FLinearColor C = LtLook::Side(Side);
	if (bDummy)
	{
		// The straw man: one painted body with a mark to aim at, front and back. It has no movements of its own; it rocks on its foot (ShowDummy).
		Body->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Heroes/dummy/dummy/SkeletalMeshes/dummy.dummy"))); Body->SetRelativeScale3D(FVector(LtLook::Size));
		if (!Body->GetSkeletalMeshAsset()) LT_SAY(Error, TEXT("LT no body for the dummy"));
	}
	else
	{
		const FString N = ClsIds[int(Kind)], Base = FString::Printf(TEXT("/Game/Heroes/%s/%s/SkeletalMeshes/%s"), *N, *N, *N);
		auto Load = [&](const FString& Tail) { const FString P = Base + Tail; return P + TEXT(".") + N + Tail; };
		Body->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, *Load(FString()))); Body->SetRelativeScale3D(FVector(LtLook::Size));
		Body->SetAnimInstanceClass(ULtBody::StaticClass());
		if (ULtBody* B = Mover())
		{
			for (const TCHAR* C2 : { TEXT("idle"), TEXT("run"), TEXT("whirl"), TEXT("stun"), TEXT("hit"), TEXT("cast"), TEXT("cast2"), TEXT("slice"), TEXT("vault"), TEXT("die") })
				if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, *Load(C2), nullptr, LOAD_NoWarn | LOAD_Quiet)) B->Clips.Add(C2, A);
			B->Play(NIdle, 1, 0, true); B->At = FMath::FRand() * B->Long();
		}
		else LT_SAY(Error, TEXT("LT no body for %s"), *N);
	}
	Number(0, C.R); Number(1, C.G); Number(2, C.B);
	FLtPrefs::Outlined(Body);
	// Lamps light the ground and the walls (channel 0). Bodies are lit by the sun and the sky alone (channel 1), so nobody burns out under a lamp.
	Body->SetLightingChannels(false, true, false);
	// A soft haze of the crew's colour behind the body. Nothing is drawn under anybody's feet.
	Mark = NewObject<UStaticMeshComponent>(this); Mark->SetupAttachment(Foot); Mark->SetUsingAbsoluteLocation(true); Mark->SetUsingAbsoluteRotation(true); Mark->SetUsingAbsoluteScale(true);
	Mark->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Shapes/fx/fx/StaticMeshes/g_flat.g_flat"))); Mark->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Look/X_Haze.X_Haze")));
	Mark->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mark->SetCastShadow(false); Mark->bAffectDynamicIndirectLighting = false; Mark->SetWorldScale3D(FVector(2.5)); Mark->SetVisibility(false);
	const float V[8] = { C.R, C.G, C.B, float(Side), FMath::FRand() * 6, 0, 0, 0 }; for (int32 I = 0; I < 8; I++) Mark->SetCustomPrimitiveDataFloat(I, V[I]);
	Mark->RegisterComponent();
}
void ALtFighter::Warm(const FVector2D& Dir, double K, float Dt)
{
	Glow = FMath::Lerp(Glow, Dir * K, Ease(14, Dt)); // passes from one lamp to the next without a jump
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
	case Skill::Vault: Act(NVault, VaultLong, .16); break;
	case Skill::Slice: Act(NSlice, 0, .14); break; // the blade gets there as the damage does
	case Skill::Puddle: case Skill::Levi: case Skill::Geyser: case Skill::Storm: case Skill::Wave: case Skill::Ammo: Act(Mover() && Mover()->Clips.Contains(NCast2) ? NCast2 : NCast, T, .20); Charge = 1; break;
	default: Act(NCast, T, .20); Charge = 1;
	}
}

// There is no way between the two places: the body melts where it stands, and is whole again at the other end.
void ALtFighter::Jumped()
{
	if (bDummy) return;
	TrailOn = 0; Melt = 0; Gone = 1; Charge = 1.4; bPlaced = false; bUnseen = true; Tilt = Lean = LeanTo = LeanV = FVector2D::ZeroVector; Unwind = YawV = Twist = TwistV = 0; Squat = .16; SquatV = 0;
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
	// Gives way in the direction of the blow. Running legs do not miss a step for it, and quick light blows do not start it over and over.
	const FVector2D Off(GetActorLocation() - From), Way = Off.Size() < 10 ? -FVector2D(-FMath::Sin(Yaw), FMath::Cos(Yaw)) : Off.GetSafeNormal();
	LeanTo = FVector2D(Way | FVector2D(-FMath::Sin(Yaw), FMath::Cos(Yaw)), -(Way | FVector2D(FMath::Cos(Yaw), FMath::Sin(Yaw)))) * FMath::Clamp(Amt / 700, .04, .22);
	ULtBody* B = Mover(); const double Into = B ? B->Into(NHit) : -1;
	if (Acting <= .05 && !bSpinning && Amt > 40 && (Into < 0 || Into > .16)) { if (Speed > 2 && B) B->Flinch(NHit, .34f, .14f); else Act(NHit, .3f, .14f); }
}

void ALtFighter::Flourish() { if (Acting > 0) return; if (Kind == Cls::Mill) CastSkill(Skill::Slice); else Act(Mover() && Mover()->Clips.Contains(NCast2) ? NCast2 : NCast, .95f, .12f); }
void ALtFighter::Die()
{
	if (bDummy || !bAlive) return;
	bAlive = false; bSpinning = false; Melt = 0; Squat = SquatV = 0; Body->SetRelativeScale3D(FVector(LtLook::Size)); Body->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);
	Act(NDie, 1.1f, .1f); Hurt = 1; TrailOn = 0;
}

void ALtFighter::Show(const ViewUnit& U, float Dt)
{
	if (bDummy) { ShowDummy(U, Dt); return; }
	SetActorHiddenInGame(!bPlaced && !U.Is(Alive)); // somebody who fell before you came is not there
	if (!bAlive || !U.Is(Alive)) { if (ULtBody* B = Mover()) B->Advance(Dt); Fade(Dt); return; }
	const FVector2D P(U.X, U.Y); const double Gap = bPlaced ? FVector2D::Distance(P, Last) : 0;
	if (bPlaced && Gap <= 2.4 && Dt > 0)
	{
		const double Was = Speed; Speed = FMath::Lerp(Speed, Gap / Dt, Ease(18, Dt));
		Tilt.X = FMath::Lerp(Tilt.X, FMath::Clamp(Speed * .006 + (Speed - Was) / Dt * .0016, -.12, .16), Ease(10, Dt));
	}
	else if (Gap > 2.4) Jumped(); // a new round, or the server had them somewhere else: they form out of the water there as well, never pop
	Last = P; bPlaced = true;
	Height = U.Is(Vaulting) ? FMath::Sin(FMath::Clamp(U.VaultT, 0., 1.) * PI) * U.VaultH : 0;
	if (bLeapt && !U.Is(Vaulting)) SquatV -= 2.2; // the knees take the landing
	bLeapt = U.Is(Vaulting);
	Hurt = 1 - U.Hp / U.Max;
	const bool bRec = U.Is(Recovering) && !U.Is(Spinning) && !U.Is(Stunned); // caught by a heavy blow: the body folds and the spell is gone
	if (bRec && !bStaggered && Gone < .3) { if (Speed > 2 && Mover()) Mover()->Flinch(NHit, .45f, .12f); else Act(NHit, .45f, .12f); Flash = 1; }
	bStaggered = bRec;
	const bool bWas = bSpinning; bSpinning = U.Is(Spinning); const double Want = U.Face - HALF_PI;
	if (bSpinning)
	{
		TrailOn = .1; if (!bWas) Act(NWhirl, 0, .1f);
		YawV = FMath::Lerp(YawV, TWO_PI / LtLook::SpinEvery, Ease(30, Dt)); Yaw = FMath::Fmod(Yaw + YawV * Dt, TWO_PI); Acting = 0; Unwind = 0; Settle(Twist, TwistV, 20, Dt); // winds up in a few hundredths
	}
	else
	{
		if (bWas) // come out of the turn the way it was going instead of whipping back
		{
			if (Acting <= 0) if (ULtBody* B = Mover()) B->Play(Speed > 2 ? NRun : NIdle, 1, .22f, true);
			Unwind = Turns(Want - Yaw); if (Acting > 0 && Unwind > TWO_PI - 1.2) Unwind = 0; // a little past it, with a blow already on its way: the hips swing back to it
		}
		if (Unwind > .02) { const double Turning = FMath::Min(TWO_PI / LtLook::SpinEvery, Unwind * (Acting > 0 ? 28 : 16) + 1); Unwind = FMath::Max(0., Unwind - Turning * Dt); Yaw = Want - Unwind; YawV = Turning; }
		else
		{
			// The hips turn like something with weight: they gather speed and lose it again. The chest looks where it is going first.
			Unwind = 0; double Left = bUnseen ? 0 : Angle(Want, Yaw), Ahead = Twist - FMath::Clamp(-Left * .45, -.5, .5); if (bUnseen) YawV = 0;
			const double Y0 = Yaw; Settle(Left, YawV, 27, Dt); Yaw = Want + Left; Settle(Ahead, TwistV, 34, Dt); Twist = Ahead + FMath::Clamp(-Left * .45, -.5, .5);
			if (Dt > 0) Tilt.Y = FMath::Lerp(Tilt.Y, FMath::Clamp(bUnseen ? 0 : Angle(Y0, Yaw) / Dt * .012 * FMath::Min(1., Speed / 8), -.12, .12), Ease(10, Dt));
		}
	}
	SetActorLocationAndRotation(LtLook::At(U.X, U.Y, Height), FRotator(0, FMath::RadiansToDegrees(Yaw), 0));
	Pose(U, Dt);
}

void ALtFighter::Pose(const ViewUnit& U, float Dt)
{
	ULtBody* B = Mover(); if (!B) return;
	Acting = FMath::Max(0., Acting - Dt);
	if (const double S = B->Into(NSlice); S > .1 && S < .24) TrailOn = Dt + .001; // only the blow itself leaves a mark
	bool bHeld = false;
	if (U.Is(Vaulting) && B->Playing == NVault) // in the air for as long as the leap takes: the blade comes down as he does
	{
		B->At = FMath::Clamp(U.VaultT, 0., 1.) * VaultLands * B->Long() / VaultLong; bHeld = true; Acting = VaultLong - VaultLands; if (U.VaultT > .7) TrailOn = Dt + .001;
	}
	const bool bBusy = U.Is(Busy) || U.Is(Vaulting) || U.Is(Stunned) || U.Is(Recovering) || U.Is(Spinning), bSkill = B->Playing == NCast || B->Playing == NCast2 || B->Playing == NSlice || B->Playing == NVault || B->Playing == NHit;
	// Free to run again and already moving: let the legs go, or the body skates along in the end of the last skill.
	// The arms finish what they were doing meanwhile.
	bool bFreed = false; if (Acting > 0 && !(B->Playing == NSlice && Acting > .32) && Speed > 4 && !bBusy && bSkill) { Acting = 0; bFreed = true; }
	if (Acting <= 0 && !bSpinning)
	{
		const bool bGoing = Speed > (B->Playing == NRun ? 1.4 : 2.4); // two limits, so a slow step does not flicker between them
		const FName N = U.Is(Stunned) && Speed < 2 ? NStun : bGoing ? NRun : NIdle;
		if (bUnseen) B->Play(N, 1, 0, true); else if (B->Playing != N) { if (bFreed || !B->Above.IsNone()) B->Free(N, 1, .24f); else B->Play(N, 1, .24f, true); }
		B->Rate = N == NRun ? FMath::Clamp(Speed / 8.5, .8, 1.75) : 1;
	}
	B->Twist = Twist; bUnseen = false; if (!bHeld) B->Advance(Dt);
	LeanTo = FMath::Lerp(LeanTo, FVector2D::ZeroVector, Ease(10, Dt)); Lean -= LeanTo; Settle(Lean.X, LeanV.X, 34, Dt); Settle(Lean.Y, LeanV.Y, 34, Dt); Lean += LeanTo;
	if (bSpinning) Tilt = FMath::Lerp(Tilt, FVector2D::ZeroVector, Ease(10, Dt));
	// Thins upwards into steam and comes down out of it, straight up and down: there is nothing between the two places. Comes to rest like a drop.
	for (float Rest = FMath::Min(Dt, .1f); Rest > 0; Rest -= 1 / 120.f) { const double H = FMath::Min(Rest, 1 / 120.f); SquatV += (Squat * -330 - SquatV * 23) * H; Squat += SquatV * H; }
	const double Tall = Squat + (Melt > 0 ? .14 * Shown() : 0); Body->SetRelativeScale3D(FVector(1 - Tall * .5, 1 - Tall * .5, 1 + Tall) * LtLook::Size);
	Body->SetRelativeLocationAndRotation(FVector(0, 0, Shown() * Shown() * 30), FQuat(FVector::YAxisVector, -(Lean.Y + Tilt.Y)) * FQuat(FVector::XAxisVector, -(Lean.X + Tilt.X)));
	Fade(Dt);
}

void ALtFighter::Fade(float Dt)
{
	if (Melt > 0) { Melt = FMath::Max(0., Melt - Dt); Gone = FMath::Min(1., Gone + Dt * 13); }
	else Gone = FMath::Max(0., Gone - Dt * Rise);
	Flash = FMath::Max(0., Flash - Dt * 5.5); Charge = FMath::Max(0., Charge - Dt * 3.2); TrailOn = FMath::Max(0., TrailOn - Dt);
	Number(LtLook::Gone, Shown()); Number(LtLook::Flash, Flash); Number(LtLook::Charge, Charge); Number(LtLook::Hurt, bDummy ? 0 : Hurt); Number(LtLook::Foot, GetActorLocation().Z);
	if (Mark)
	{
		const bool bSeen = bAlive && bPlaced && Gone < .6; if (Mark->IsVisible() != bSeen) Mark->SetVisibility(bSeen);
		if (const APlayerController* Pc = bSeen ? GetWorld()->GetFirstPlayerController() : nullptr; Pc && Pc->PlayerCameraManager)
		{
			const FVector P = GetActorLocation() + FVector(0, 0, 120), To = (Pc->PlayerCameraManager->GetCameraLocation() - P).GetSafeNormal(); // always square to the camera, a step behind them
			Mark->SetWorldLocationAndRotation(P - To * 35, FRotationMatrix::MakeFromZX(To, FVector::CrossProduct(FVector::UpVector, To)).Rotator()); Mark->SetWorldScale3D(FVector(2.7, 3.2, 1)); Mark->SetCustomPrimitiveDataFloat(6, 1 - Gone);
		}
	}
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
