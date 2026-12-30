#include "LtFx.h"
#include "LtSay.h"
#include "LtPrefs.h"
#include "LtBody.h"
#include "LtFighter.h"
#include "Animation/AnimSequence.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
using LtLook::At;
namespace
{
	constexpr int32 MostQuads = 5000;
	constexpr double Candles = 7; // what one unit of a skill's light is worth beside the lamps of the island
	// Count, seconds, spread, slowest, fastest, pull, smallest, largest, three colours, shape, long along its flight. Colours are light, not screen values.
	struct FRecipe { int32 N; float Life, Spread, V0, V1, Fall, S0, S1; FVector3f A, B, C; uint8 Kind; bool bLong, bThree; float Box = 0, BoxUp = 0; };
	const FRecipe Recipes[int(ELtPuff::Count)] = {
		{ 34, .70f, 65, 3, 10, -19, .10f, .30f, { .72f, .008f, .035f }, { .36f, 0, .02f }, {}, 0, true, false },
		{ 7, .45f, 80, .8f, 3, -2, .5f, 1.2f, { .62f, .012f, .04f }, { .30f, 0, .02f }, {}, 2, false, false },
		{ 110, 1, 85, 3, 13, -20, .12f, .42f, { .75f, .008f, .035f }, { .34f, 0, .02f }, {}, 0, true, false },
		{ 11, .70f, 88, 1.5f, 6, .6f, .45f, 1.15f, { .33f, .255f, .235f }, { .19f, .145f, .165f }, {}, 2, false, false },
		{ 22, .45f, 80, 4, 13, -9, .16f, .42f, { 1, 1, 1 }, { 1, 1, 1 }, {}, 1, false, false },
		{ 26, .80f, 60, .4f, 2.8f, 2.4f, .08f, .22f, { 1, 1, 1 }, { 1, 1, 1 }, {}, 1, false, false },
		{ 26, .75f, 75, 2, 9, -14, .10f, .36f, { .75f, .95f, 1 }, { .22f, .55f, .75f }, {}, 0, true, false },
		{ 7, .50f, 70, 1.5f, 5, -13, .07f, .20f, { .95f, 1, 1 }, { .35f, .75f, .95f }, {}, 0, true, false },
		{ 18, .80f, 75, 3, 9, -18, .08f, .22f, { .85f, .74f, .60f }, { .45f, .35f, .40f }, {}, 0, false, false },
		{ 30, .75f, 35, .8f, 3.6f, 3.2f, .08f, .26f, { .95f, 1, 1 }, { .35f, .72f, .95f }, {}, 0, false, false, .42f, 1 },
		{ 60, .80f, 105, .8f, 3.6f, -8, .09f, .30f, { .85f, .98f, 1 }, { .16f, .60f, 1 }, { .04f, .24f, .72f }, 0, true, true, .30f, .6f } };
	enum EKey : uint64 { KShot = 1, KLamp, KField, KPet, KStorm, KMill, KSwirl, KExtra };
	uint64 Key(EKey K, int64 Id) { return (uint64(K) << 40) | uint64(Id & 0xffffffff); }
	float Rnd(float A, float B) { return FMath::FRandRange(A, B); }
	double Bell() { return FMath::Sqrt(-2 * FMath::Loge(FMath::Max(1e-6, double(FMath::FRand())))) * FMath::Cos(TWO_PI * FMath::FRand()); } // mostly near the middle
	double Wide(double X) { return FMath::Clamp(X, 0., 1.); }
}

ALtFx::ALtFx()
{
	PrimaryActorTick.bCanEverTick = false;
	Here = CreateDefaultSubobject<USceneComponent>(TEXT("Here")); RootComponent = Here;
	Small = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Small")); Small->SetupAttachment(Here); Small->SetCastShadow(false); Small->bUseAsyncCooking = false; Small->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

template <class T> static T* Fetch(TMap<FName, TObjectPtr<UObject>>& Have, const FString& Path)
{
	const FName K(*Path); if (const TObjectPtr<UObject>* F = Have.Find(K)) return Cast<T>(F->Get());
	T* O = LoadObject<T>(nullptr, *Path); if (!O) LT_SAY(Error, TEXT("LT missing %s"), *Path); Have.Add(K, O); return O;
}

void ALtFx::Ready()
{
	for (const TCHAR* M : { TEXT("b_ball"), TEXT("b_bomb"), TEXT("b_jet"), TEXT("b_orb"), TEXT("g_crest"), TEXT("g_flat"), TEXT("w_figure"), TEXT("w_geyser"), TEXT("w_in"), TEXT("w_mill"), TEXT("w_mill2"), TEXT("w_out"), TEXT("w_storm"), TEXT("w_storm2"), TEXT("w_swirl") }) Fetch<UStaticMesh>(Loaded, FString::Printf(TEXT("/Game/Shapes/fx/fx/StaticMeshes/%s.%s"), M, M));
	for (const TCHAR* M : { TEXT("X_Basin"), TEXT("X_Charged"), TEXT("X_Crest"), TEXT("X_Flow"), TEXT("X_Maelstrom"), TEXT("X_Ring"), TEXT("X_Vapor"), TEXT("X_Water") }) Fetch<UMaterialInterface>(Loaded, FString::Printf(TEXT("/Game/Look/%s.%s"), M, M));
}

// ---- Models ----
UStaticMeshComponent* ALtFx::Model(FThing& T, const TCHAR* Mesh, const TCHAR* Stuff, int32 Team, float A, float B, float C)
{
	UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(this); M->SetupAttachment(T.Root); M->SetStaticMesh(Fetch<UStaticMesh>(Loaded, FString::Printf(TEXT("/Game/Shapes/fx/fx/StaticMeshes/%s.%s"), Mesh, Mesh)));
	M->SetMaterial(0, Fetch<UMaterialInterface>(Loaded, FString::Printf(TEXT("/Game/Look/%s.%s"), Stuff, Stuff))); M->SetCollisionEnabled(ECollisionEnabled::NoCollision); M->SetCastShadow(false); M->bAffectDynamicIndirectLighting = false; M->BoundsScale = 3;
	const FLinearColor K = LtLook::Side(Team); const float V[8] = { K.R, K.G, K.B, float(Team), Rnd(0, 9), A, B, C }; for (int32 I = 0; I < 8; I++) M->SetCustomPrimitiveDataFloat(I, V[I]);
	M->RegisterComponent(); T.Parts.Add(M); return M;
}
void ALtFx::Shine(FThing& T, int32 Team, double Power, double Reach, double Up)
{
	UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetupAttachment(T.Root); L->SetMobility(EComponentMobility::Movable); L->IntensityUnits = ELightUnits::Candelas; L->SetSourceRadius(12);
	L->SetCastShadows(false); L->SetAttenuationRadius(Reach * 105); L->SetLightColor(FMath::Lerp(LtLook::Side(Team), FLinearColor::White, .15f)); L->SetRelativeLocation(FVector(0, 0, Up * 100)); L->SetIntensity(Power * Candles); L->VolumetricScatteringIntensity = 0;
	L->RegisterComponent(); T.Light = L; T.Power = Power;
}
ALtFx::FThing& ALtFx::Keep(uint64 K, int32 Team)
{
	FThing* F = Things.Find(K);
	if (!F) { FThing N; N.Root = NewObject<USceneComponent>(this); N.Root->SetupAttachment(Here); N.Root->SetUsingAbsoluteLocation(true); N.Root->SetUsingAbsoluteRotation(true); N.Root->SetUsingAbsoluteScale(true); N.Root->RegisterComponent(); N.Born = Time; N.Team = Team; F = &Things.Add(K, N); }
	else F->bKnown = true;
	F->bSeen = true; return *F;
}
void ALtFx::Drop(FThing& T) { for (UPrimitiveComponent* P : T.Parts) if (P) P->DestroyComponent(); if (T.Light) T.Light->DestroyComponent(); if (T.Root) T.Root->DestroyComponent(); T.Parts.Reset(); T.Light = nullptr; T.Root = nullptr; }
double ALtFx::Grown(const FThing& T, double Secs) const { const double K = Wide((Time - T.Born) / Secs); return .35 + .65 * (1 - (1 - K) * (1 - K)); }

void ALtFx::Clear()
{
	for (auto& Q : Things) Drop(Q.Value);
	Things.Reset(); Motes.Reset(); Marks.Reset(); Towed.Reset(); Wakes.Reset(); for (FFlash& F : Flashes) { F.Age = F.Life; if (F.L) F.L->SetVisibility(false); }
}

// ---- Small things ----
void ALtFx::One(ELtPuff K, const FVector& P, const FLinearColor& Tint, const FQuat& Turn, float Wait)
{
	if (Motes.Num() >= MostQuads - 800) return;
	const FRecipe& R = Recipes[int(K)]; FMote M; const FVector D = Turn.RotateVector(FMath::VRandCone(FVector::UpVector, FMath::DegreesToRadians(FMath::Min(R.Spread, 179.f))));
	M.V = D * Rnd(R.V0, R.V1); const FVector Off = R.Box > 0 ? Turn.RotateVector(FVector(Rnd(-R.Box, R.Box), Rnd(-R.Box, R.Box), Rnd(-R.BoxUp, R.BoxUp))) : FMath::VRand() * .18 * FMath::Pow(FMath::FRand(), .333f);
	M.P = P + Off * 100; M.C0 = R.A; M.C1 = R.B; M.C2 = R.C; M.Bright = 1;
	if (K == ELtPuff::Spark || K == ELtPuff::Ash) { const FLinearColor C = FMath::Lerp(Tint, FLinearColor::White, .35f); M.C0 = M.C1 = FVector3f(C.R, C.G, C.B); M.Bright = 1.35f; }
	if ((K == ELtPuff::Spray || K == ELtPuff::Drops || K == ELtPuff::Tail || K == ELtPuff::Steam) && Tint.R > Tint.B * 1.5f) { M.C0 = { 1, .80f, .75f }; M.C1 = { .66f, .035f, .06f }; M.C2 = { .24f, .006f, .03f }; } // the other crew's water
	M.Age = -Wait; M.Life = R.Life; M.Size = Rnd(R.S0, R.S1); M.Fall = R.Fall; M.Drag = Rnd(.6f, 2); M.Turn = Rnd(0, 6.283f); M.Seed = FMath::FRand(); M.Kind = R.Kind; M.bLong = R.bLong; M.bThree = R.bThree; Motes.Add(M);
}
void ALtFx::Puff(ELtPuff K, const FVector& P, const FLinearColor& Tint, const FVector& Dir)
{
	if (FVector::Dist2D(P, Focus) > 4000) return;
	const FQuat Q = FQuat::FindBetweenNormals(FVector::UpVector, Dir.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector)); const FRecipe& R = Recipes[int(K)];
	for (int32 I = 0; I < R.N; I++) One(K, P, Tint, Q, FMath::FRand() * .05f * R.Life);
}
void ALtFx::Glow(const FVector& P, const FLinearColor& C, double Power, double Reach, double Life)
{
	if (Flashes.IsEmpty()) for (int32 I = 0; I < 14; I++)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetupAttachment(Here); L->SetUsingAbsoluteLocation(true); L->IntensityUnits = ELightUnits::Candelas; L->SetSourceRadius(12); L->SetCastShadows(false); L->SetVisibility(false); L->RegisterComponent(); FFlash F; F.L = L; Flashes.Add(F);
	}
	FFlash& F = Flashes[NextFlash]; NextFlash = (NextFlash + 1) % Flashes.Num(); F.Age = 0; F.Life = Life; F.Power = Power * Candles; F.L->SetWorldLocation(P); F.L->SetLightColor(C); F.L->SetAttenuationRadius(Reach * 105); F.L->SetIntensity(F.Power); F.L->SetVisibility(true);
}
void ALtFx::Burst(uint8 Kind, const FVector& P, double W, const FLinearColor& C, double Life, float From) { Marks.Add({ P, FVector(W * 50, 0, 0), FVector(0, W * 50, 0), C, 0, float(Life), From, Kind }); }
void ALtFx::Streak(const FVector& A, const FVector& B, double W, const FLinearColor& C, double Life, uint8 Kind)
{
	const FVector X = B - A; if (X.Size() < 5) return;
	const FVector M = (A + B) / 2, Side = FVector::CrossProduct(X, Eye - M).GetSafeNormal(); Marks.Add({ M, X * .53, Side * W * 50, C, 0, float(Life), 0, Kind });
}
void ALtFx::Bolt(const FVector& A, const FVector& B, const FLinearColor& C)
{
	// One strong stroke with two thinner ones wandering beside it, each throwing short forks that die out.
	auto Run = [&](auto& Self, const FVector& P, const FVector& Q, double W, float Fork) -> void
	{
		const double Len = FVector::Dist(P, Q); if (Len < 5) return; const FVector D = (Q - P) / Len, Side = FVector::CrossProduct(D, FVector::UpVector).GetSafeNormal(); const int32 N = FMath::Max(3, int32(Len / 50)); FVector Prev = P;
		for (int32 I = 1; I <= N; I++)
		{
			FVector X = FMath::Lerp(P, Q, double(I) / N); if (I < N) X += Side * Bell() * 24 + FVector(0, 0, Bell() * 16);
			Streak(Prev, X, W * (1 - .5 * I / N), C, .17, 4); if (Fork > 0 && FMath::FRand() < Fork) Self(Self, X, X + D * Rnd(60, 160) + Side * Rnd(-130, 130) + FVector(0, 0, Rnd(-70, 30)), W * .5, 0);
			Prev = X;
		}
	};
	Run(Run, A, B, .30, .45f); Run(Run, A, B + FVector(Bell() * 20, Bell() * 20, -50), .16, .3f); Run(Run, A, B + FVector(Bell() * 20, Bell() * 20, 50), .14, .2f);
}
void ALtFx::Vapor(const FVector& P, int32 Team, bool bCome)
{
	FThing& T = Keep(Key(KExtra, ++Extra), Team); T.Root->SetWorldLocation(FVector(P.X, P.Y, 5)); Model(T, TEXT("w_figure"), TEXT("X_Vapor"), Team, 0, bCome); T.Dying = Time; T.DieFor = bCome ? .26 : .55;
}
bool ALtFx::WetAt(double X, double Y) const { for (const auto& Q : Things) if (Q.Value.bWet && FVector::Dist2D(Q.Value.Was, At(X, Y)) < 300) return true; return false; }

// ---- What the state of the match says is out there ----
void ALtFx::Frame(const View& V, const Client& C, const TArray<TObjectPtr<ALtFighter>>& Fighters, float Dt, const FVector& InEye, const FVector& InFocus)
{
	Time += Dt; Eye = InEye; Focus = InFocus; const double T = Time;
	for (auto& Q : Things) Q.Value.bSeen = false;
	Towed.RemoveAll([](const FTowed& Q) { return Q.bOpen; });
	for (const ShotRow& Q : V.P)
	{
		FThing& N = Keep(Key(KShot, Q.Id), Q.Team); const FVector P = At(Q.X, Q.Y), Dir(FMath::Cos(Q.A), FMath::Sin(Q.A), 0); const double Yaw = FMath::RadiansToDegrees(Q.A) - 90;
		if (!N.bKnown) switch (Q.K)
		{
		case Skill::Spout: Model(N, TEXT("w_in"), TEXT("X_Water"), Q.Team, 4, 5, .95f); Model(N, TEXT("w_out"), TEXT("X_Water"), Q.Team, 2.6f, 5, .62f); for (UPrimitiveComponent* W : N.Parts) W->SetCustomPrimitiveDataFloat(4, -Rnd(1, 9)); Shine(N, Q.Team, 2.6, 6.5, 1.5); break; // a seed below zero is the Sea Channeler's green water
		case Skill::Tusk: Model(N, TEXT("b_jet"), TEXT("X_Flow"), Q.Team, 5, 2.6f, .34f); N.bWet = true; Shine(N, Q.Team, 2.2, 5, .2); break;
		case Skill::Ammo: Model(N, TEXT("b_ball"), TEXT("X_Flow"), Q.Team, 1.6f, 3, 0); Model(N, TEXT("b_orb"), TEXT("X_Water"), Q.Team, 5, 4, .55f); N.bWet = true; Shine(N, Q.Team, 2.4, 6, .4); break;
		default: { UStaticMeshComponent* M = Model(N, TEXT("g_crest"), TEXT("X_Crest"), Q.Team, 1, 0, 1); M->BoundsScale = 200; M->UpdateBounds(); N.bFlat = true; Shine(N, Q.Team, 1.6, 7, .8); }
		}
		else if (Dt > 0) N.Go = (P - N.Was) / Dt;
		N.Was = P; const double Big = Grown(N, .1); N.Size = FVector(Big); FVector To = P;
		switch (Q.K)
		{
		case Skill::Spout: N.Root->SetWorldLocation(To); break;
		case Skill::Tusk:
		{
			To.Z = 135; N.Root->SetWorldLocationAndRotation(To, FRotator(0, Yaw, 0)); N.Parts[0]->SetRelativeRotation(FQuat(FVector::YAxisVector, -T * 14));
			const FVector End = To - Dir * 110; if (!N.bKnown) { N.Cut = End; N.CutAt = T; }
			const double Gone = FVector::Dist(N.Cut, End); if (Gone > 1) { const bool bOpen = Gone < 55; Towed.Add({ N.Cut, End, N.CutAt, T, N.Run, N.Run + Gone / 100, float(Q.Id % 17) * .37f, Q.Team, bOpen }); if (!bOpen) { N.Cut = End; N.CutAt = T; N.Run += Gone / 100; } }
			if (FMath::FRand() < Dt * 30) Puff(ELtPuff::Drops, To - Dir * 140, LtLook::Side(Q.Team));
			const FQuat Lie = FQuat::FindBetweenNormals(FVector::UpVector, Dir); for (N.Tail += Dt * 80; N.Tail >= 1; N.Tail -= 1) if (FVector::Dist2D(P, Focus) < 4500) One(ELtPuff::Tail, To - Dir * 150 - N.Go * Dt * FMath::FRand(), LtLook::Side(Q.Team), Lie, 0); // left hanging in the air when the lance is gone
			break;
		}
		case Skill::Ammo:
			To.Z = 75 + 8 * FMath::Sin(T * 6); N.Root->SetWorldLocationAndRotation(To, FRotator(0, Yaw, 0)); N.Parts[0]->SetRelativeRotation(FQuat(FVector::XAxisVector, -T * 7));
			if (FMath::FRand() < Dt * 14) Puff(ELtPuff::Drops, P + FVector(0, 0, 40) - Dir * 60, LtLook::Side(Q.Team));
			break;
		default:
			N.Size = FVector::OneVector; N.Root->SetWorldLocation(P); N.Parts[0]->SetCustomPrimitiveDataFloat(5, Q.Rr); N.Parts[0]->SetCustomPrimitiveDataFloat(6, FMath::DegreesToRadians(Yaw)); N.Parts[0]->SetCustomPrimitiveDataFloat(7, Big); if (N.Light) N.Light->SetRelativeLocation(Dir * Q.Rr * 100 + FVector(0, 0, 80));
			if (FMath::FRand() < Dt * 45) { const double A = Q.A + Rnd(-.52f, .52f); Puff(ELtPuff::Drops, At(Q.X + FMath::Cos(A) * (Q.Rr + .3), Q.Y + FMath::Sin(A) * (Q.Rr + .3), .9), LtLook::Side(Q.Team)); }
		}
		N.Root->SetWorldScale3D(N.Size);
	}
	for (const LampRow& Q : V.L)
	{
		FThing& N = Keep(Key(KLamp, Q.Id), Q.Team);
		if (!N.bKnown)
		{
			USkeletalMeshComponent* B = NewObject<USkeletalMeshComponent>(this); B->SetupAttachment(N.Root); B->SetSkeletalMeshAsset(Fetch<USkeletalMesh>(Loaded, TEXT("/Game/Heroes/trap/trap/SkeletalMeshes/trap.trap"))); B->SetCollisionEnabled(ECollisionEnabled::NoCollision); FLtPrefs::Outlined(B); B->RegisterComponent(); N.Parts.Add(B);
			const FLinearColor K = LtLook::Side(Q.Team); B->SetCustomPrimitiveDataFloat(0, K.R); B->SetCustomPrimitiveDataFloat(1, K.G); B->SetCustomPrimitiveDataFloat(2, K.B); Shine(N, Q.Team, 3.4, 7.5, 1.1); Puff(ELtPuff::Dust, At(Q.X, Q.Y, .2));
		}
		const double K = Wide((T - N.Born) / .16); N.Was = At(Q.X, Q.Y); N.Size = FVector(1.15 + .2 * FMath::Sin(K * PI)); N.Root->SetWorldLocation(At(Q.X, Q.Y, (1 - K) * 1.2)); N.Root->SetWorldScale3D(N.Size); N.Light->SetIntensity((2.8 + FMath::Sin(T * 31 + Q.Id) * .7) * Candles);
	}
	for (const FieldRow& Q : V.F) Field(Q);
	for (const PetRow& Q : V.M)
	{
		FThing& N = Keep(Key(KPet, Q.Id), Q.Team); const FVector P = At(Q.X, Q.Y);
		if (!N.bKnown)
		{
			USkeletalMeshComponent* B = NewObject<USkeletalMeshComponent>(this); B->SetupAttachment(N.Root); B->SetSkeletalMeshAsset(Fetch<USkeletalMesh>(Loaded, TEXT("/Game/Heroes/levi/levi/SkeletalMeshes/levi.levi"))); B->SetLightingChannels(false, true, false); B->SetForcedLOD(2); B->SetCollisionEnabled(ECollisionEnabled::NoCollision); B->SetRelativeScale3D(FVector(1.25)); B->SetAnimInstanceClass(ULtBody::StaticClass()); FLtPrefs::Outlined(B); B->RegisterComponent(); N.Parts.Add(B);
			if (ULtBody* A = Cast<ULtBody>(B->GetAnimInstance())) { for (const TCHAR* S : { TEXT("idle"), TEXT("bite") }) A->Clips.Add(S, Fetch<UAnimSequence>(Loaded, FString::Printf(TEXT("/Game/Heroes/levi/levi/SkeletalMeshes/levi%s.levi%s"), S, S))); A->bSwings = false; A->Play("idle", 1, 0, true); A->At = FMath::FRand(); }
			const FLinearColor K = LtLook::Side(Q.Team); B->SetCustomPrimitiveDataFloat(0, K.R); B->SetCustomPrimitiveDataFloat(1, K.G); B->SetCustomPrimitiveDataFloat(2, K.B);
			UStaticMeshComponent* W = Model(N, TEXT("g_flat"), TEXT("X_Basin"), Q.Team, 1); W->SetUsingAbsoluteRotation(true); W->SetRelativeLocation(FVector(0, 0, 9)); Shine(N, Q.Team, 1.4, 5, 3.6); Puff(ELtPuff::Spray, P + FVector(0, 0, 40), LtLook::Side(Q.Team)); N.Was = P; // it rises out of its own patch of deep water
		}
		N.Up = FMath::Min(1., N.Up + Dt * 3.2); const FVector D = P - N.Was; const double Gap = D.Size();
		if (Gap > 600 && N.Up >= 1) { N.Up = .3; Puff(ELtPuff::Spray, P + FVector(0, 0, 50)); Puff(ELtPuff::Dust, P); }
		if (Gap > 2 && Gap < 400) N.Root->SetWorldRotation(FQuat::Slerp(N.Root->GetComponentQuat(), FRotator(0, D.Rotation().Yaw - 90, 0).Quaternion(), FMath::Min(1., Dt * 9.)));
		N.Was = P; N.Root->SetWorldLocation(P); N.Parts[0]->SetRelativeLocation(FVector(0, 0, (-1 - (1 - N.Up) * (1 - N.Up) * 4 + .07 * FMath::Sin(T * 1.7)) * 100)); N.Parts[1]->SetRelativeScale3D(FVector(5.2 * FMath::Clamp(.2 + N.Up, .2, 1.)));
		N.Parts[0]->SetCustomPrimitiveDataFloat(6, (1 - Q.Hp) * .8); N.Parts[0]->SetCustomPrimitiveDataFloat(7, 0); if (Gap > 1 && FMath::FRand() < Dt * 12) Puff(ELtPuff::Spray, P + FVector(Bell() * 80, Bell() * 80, 10), LtLook::Side(Q.Team));
		if (ULtBody* A = Cast<ULtBody>(Cast<USkeletalMeshComponent>(N.Parts[0])->GetAnimInstance())) { if (A->Playing == "bite" && A->At >= A->Long() - .001) A->Play("idle", 1, .15f, true); A->Advance(Dt); }
	}
	for (int32 I = 0; I < int32(V.U.size()); I++)
	{
		const ViewUnit& U = V.U[I]; const int32 Team = C.TeamOf(C.Roster[I].Team); const bool bLives = U.Is(Alive); const double Up = U.Is(Vaulting) ? FMath::Sin(U.VaultT * PI) * U.VaultH : 0;
		if (bLives && U.Is(Swirling)) // the mark a live puddle leaves on you: water turning over your head
		{
			FThing& N = Keep(Key(KSwirl, I), Team);
			if (!N.bKnown) { UStaticMeshComponent* M = Model(N, TEXT("w_swirl"), TEXT("X_Water"), 0, 5, 2, 2.2f); M->SetCustomPrimitiveDataFloat(0, .17f); M->SetCustomPrimitiveDataFloat(1, 1); M->SetCustomPrimitiveDataFloat(2, .69f); }
			N.Size = FVector(Grown(N, .18)); N.Was = At(U.X, U.Y); N.Root->SetWorldLocationAndRotation(At(U.X, U.Y, 2.65 + .05 * FMath::Sin(T * 5) + Up), FRotator(0, T * 515, 0)); N.Root->SetWorldScale3D(N.Size);
		}
		if (bLives && U.Is(Storming))
		{
			FThing& N = Keep(Key(KStorm, I), Team); if (!N.bKnown) { Model(N, TEXT("w_storm"), TEXT("X_Water"), Team, 2.2f, 1.5f, .34f); Model(N, TEXT("w_storm2"), TEXT("X_Water"), Team, 3.4f, 1.5f, .34f); Shine(N, Team, 1.3, 6.5, .7); N.Size = FVector(.2); }
			N.Size = FMath::Lerp(N.Size, FVector(U.Storm > 3 ? 1 : .86 + .08 * FMath::Sin(T * 9)), 1 - FMath::Exp(-Dt * 7)); N.Root->SetWorldLocationAndRotation(At(U.X, U.Y, .05), FRotator(0, T * 149, 0)); N.Root->SetWorldScale3D(N.Size);
		}
		if (bLives && U.Is(Spinning)) // a spin drags the water round with it, low and open enough to see the fight through
		{
			FThing& N = Keep(Key(KMill, I), Team);
			if (!N.bKnown) // a whirlpool on the ground, and two low walls of spray round it
			{
				UStaticMeshComponent* Pool = Model(N, TEXT("g_flat"), TEXT("X_Maelstrom"), Team); Pool->SetRelativeLocation(FVector(0, 0, 6)); Pool->SetRelativeScale3D(FVector(7.4));
				Model(N, TEXT("w_mill"), TEXT("X_Water"), Team, 3, 1.2f, .55f); Model(N, TEXT("w_mill2"), TEXT("X_Water"), Team, 4, 1.2f, .40f); Shine(N, Team, 1.2, 6, .9); N.Size = FVector(.3);
			}
			N.Size = FMath::Lerp(N.Size, FVector::OneVector, FMath::Min(1., Dt * 14.)); N.Root->SetWorldLocationAndRotation(At(U.X, U.Y, .06), FRotator(0, T * 630, 0)); N.Root->SetWorldScale3D(N.Size);
			if (FMath::FRand() < Dt * 40) { const double A = FMath::FRand() * TWO_PI; Puff(ELtPuff::Drops, At(U.X + FMath::Cos(A) * 3, U.Y + FMath::Sin(A) * 3, .6), LtLook::Side(Team), FVector(FMath::Sin(A), -FMath::Cos(A), .7)); }
		}
		if (bLives && U.Is(Wet) && FMath::FRand() < Dt * 14) Puff(ELtPuff::Spray, At(U.X, U.Y, .2));
		if (bLives && U.Is(Stunned) && FMath::FRand() < Dt * 16) Puff(ELtPuff::Spark, At(U.X, U.Y, 1.4), FLinearColor(1, .7f, .10f));
	}
	// Gone from the match: let it shrink away in a breath instead of blinking out.
	for (auto It = Things.CreateIterator(); It; ++It)
	{
		FThing& N = It.Value(); if (N.bSeen && It.Key() >> 40 != KExtra) { N.Dying = -1; continue; }
		if (N.Dying < 0) { N.Dying = Time; const uint64 K = It.Key() >> 40; N.DieFor = K == KPet || K == KStorm ? .3 : K == KSwirl ? .18 : .12; }
		const double K = (Time - N.Dying) / N.DieFor; if (K >= 1) { Drop(N); It.RemoveCurrent(); continue; }
		if (It.Key() >> 40 == KExtra) { N.Parts[0]->SetCustomPrimitiveDataFloat(5, K); continue; }
		const double E = FMath::Max(.01, 1 - K * K); if (N.bFlat) N.Parts[0]->SetCustomPrimitiveDataFloat(7, E); else N.Root->SetWorldScale3D(N.Size * E);
		if (N.Light) N.Light->SetIntensity(N.Power * Candles * (1 - K));
	}
	for (FFlash& F : Flashes) if (F.Age < F.Life) { F.Age += Dt; const double K = Wide(F.Age / F.Life); F.L->SetIntensity(F.Power * (1 - K) * (1 - K)); if (K >= 1) F.L->SetVisibility(false); }
	Sheet(Fighters, Dt);
}

// Puddles, geysers and bombs: first the warning, then the burst, then nothing.
void ALtFx::Field(const FieldRow& Q)
{
	const bool bPuddle = Q.K == Skill::Puddle, bGeyser = Q.K == Skill::Geyser; const double R = bPuddle ? kPuddleR : bGeyser ? kGeyserR : kBombR, T = Time; FThing& N = Keep(Key(KField, Q.Id), Q.Team);
	if (!N.bKnown)
	{
		Model(N, TEXT("g_flat"), bPuddle ? TEXT("X_Charged") : TEXT("X_Basin"), Q.Team, 1)->SetRelativeLocation(FVector(0, 0, 9)); Model(N, TEXT("g_flat"), TEXT("X_Ring"), Q.Team)->SetRelativeLocation(FVector(0, 0, 10)); N.Parts[1]->SetRelativeScale3D(FVector(R * 2.38)); Shine(N, Q.Team, 2, R * 2, .9);
		if (bGeyser) Model(N, TEXT("w_geyser"), TEXT("X_Water"), Q.Team, 1.2f, 1, 1);
		if (!bPuddle && !bGeyser) { UStaticMeshComponent* B = Model(N, TEXT("b_bomb"), TEXT("X_Water"), Q.Team, 2, 3, 1.8f); B->SetUsingAbsoluteLocation(true); B->SetCastShadow(true); }
		N.Was = At(Q.X, Q.Y); N.Root->SetWorldLocation(N.Was);
	}
	const double K = Wide(Q.T / Q.D), After = FMath::Max(0., Q.T - Q.D);
	if (bPuddle)
	{
		const double E = FMath::Clamp(After / .14, .12, 1.); N.Size = FVector(E, E, 1); N.Root->SetWorldScale3D(N.Size); N.Parts[0]->SetRelativeScale3D(FVector(R * 2.08)); N.Parts[0]->SetCustomPrimitiveDataFloat(5, .55 - After); N.Parts[1]->SetVisibility(After < .3); N.Light->SetIntensity((4.5 + FMath::Sin(T * 37) + .6 * FMath::Sin(T * 61)) * Wide(1 - After / .55) * Candles);
	}
	else if (bGeyser)
	{
		N.Parts[0]->SetRelativeScale3D(FVector(R * 2.08 * (.35 + .65 * K))); N.Parts[0]->SetCustomPrimitiveDataFloat(5, .8 - After); N.Parts[1]->SetVisibility(After < .2); N.Parts[2]->SetVisibility(After > 0); N.Parts[2]->SetRelativeScale3D(FVector(1, 1, FMath::Clamp(FMath::Sin(FMath::Min(1., After / .8) * PI) * 1.15, .01, 1.)));
		N.Light->SetIntensity((2 + 3 * K * Wide(1 - After / .8)) * Candles); if (After == 0 && FMath::FRand() < .35) Puff(ELtPuff::Drops, At(Q.X + Bell() * .9, Q.Y + Bell() * .9, .1), LtLook::Side(Q.Team));
	}
	else
	{
		N.Parts[0]->SetVisibility(false); N.Parts[2]->SetVisibility(After == 0); N.Parts[1]->SetRelativeScale3D(FVector(R * 2.38 * (1.25 - .25 * K)));
		N.Parts[2]->SetWorldLocationAndRotation(At(FMath::Lerp(Q.X0, Q.X, K), FMath::Lerp(Q.Y0, Q.Y, K), 1.6 * (1 - K) + .3 + FMath::Sin(K * PI) * (1.5 + 5.5 * (Q.D - .4))), FRotator(Q.T * 378, Q.T * 240, 0));
	}
}

// Every drop, spark and mark, turned to face the eye and handed over in one go.
void ALtFx::Sheet(const TArray<TObjectPtr<ALtFighter>>& Fighters, float Dt)
{
	const int32 Max = MostQuads * 4;
	if (Pts.Num() != Max)
	{
		Pts.Init(FVector::ZeroVector, Max); Nrm.Init(FVector::UpVector, Max); Uv0.Init(FVector2D::ZeroVector, Max); Uv1 = Uv0; Uv2 = Uv0; Uv3 = Uv0; Cols.Init(FColor::Black, Max); Tan.Init(FProcMeshTangent(1, 0, 0), Max); TArray<int32> I; I.Reserve(MostQuads * 6);
		for (int32 Q = 0; Q < MostQuads; Q++) for (int32 K : { 0, 1, 2, 2, 1, 3 }) I.Add(Q * 4 + K);
		Small->CreateMeshSection(0, Pts, I, Nrm, Uv0, Uv1, Uv2, Uv3, Cols, Tan, false); Small->SetMaterial(0, Fetch<UMaterialInterface>(Loaded, TEXT("/Game/Look/X_Motes.X_Motes")));
	}
	static int32 Used = 0; int32 N = 0;
	auto Quad = [&](const FVector& M, const FVector& X, const FVector& Y, const FLinearColor& C, float Kind, float K, float Bright, float Seed)
	{
		if (N >= MostQuads) return; const int32 V = N++ * 4; const FColor F = C.ToFColor(false);
		Pts[V] = M - X - Y; Pts[V + 1] = M + X - Y; Pts[V + 2] = M - X + Y; Pts[V + 3] = M + X + Y; Uv0[V] = { 0, 0 }; Uv0[V + 1] = { 1, 0 }; Uv0[V + 2] = { 0, 1 }; Uv0[V + 3] = { 1, 1 };
		for (int32 I = 0; I < 4; I++) { Cols[V + I] = F; Uv1[V + I] = { Kind, K }; Uv2[V + I] = { Bright, Seed }; }
	};
	const FVector Fwd = (Focus - Eye).GetSafeNormal(), Right = FVector::CrossProduct(FVector::UpVector, Fwd).GetSafeNormal(), Up = FVector::CrossProduct(Fwd, Right);
	for (int32 I = Motes.Num() - 1; I >= 0; I--)
	{
		FMote& M = Motes[I]; M.Age += Dt; if (M.Age >= M.Life) { Motes.RemoveAtSwap(I, EAllowShrinking::No); continue; } if (M.Age < 0) continue;
		M.V.Z += M.Fall * Dt; const double Sp = M.V.Size(); if (Sp > .01) M.V *= FMath::Max(0., Sp - M.Drag * Dt) / Sp; M.P += M.V * (100 * Dt);
		const float K = M.Age / M.Life, S = M.Size * 50 * (K < .18f ? FMath::Lerp(.35f, 1.f, K / .18f) : 1 - (K - .18f) / .82f); const FVector3f C = M.bThree ? (K < .5f ? FMath::Lerp(M.C0, M.C1, K * 2) : FMath::Lerp(M.C1, M.C2, K * 2 - 1)) : FMath::Lerp(M.C0, M.C1, K);
		FVector X, Y; if (M.bLong && Sp > .05) { Y = M.V / Sp; X = FVector::CrossProduct(Y, Eye - M.P).GetSafeNormal() * S * .45; Y *= S * 1.6; } else { const float A = M.Turn, Cs = FMath::Cos(A), Sn = FMath::Sin(A); if (M.Kind == 2) { X = Right * S; Y = -Up * S; } else { X = (Right * Cs + Up * Sn) * S; Y = (Up * Cs - Right * Sn) * S; } }
		Quad(M.P, X, Y, FLinearColor(C.X, C.Y, C.Z), M.Kind, K, M.Bright, M.Seed);
	}
	for (int32 I = Marks.Num() - 1; I >= 0; I--) { FMark& M = Marks[I]; M.Age += Dt; const float K = M.Age / M.Life; if (K >= 1) { Marks.RemoveAtSwap(I, EAllowShrinking::No); continue; } Quad(M.A, M.X, M.Y, M.C, M.Kind, FMath::Lerp(M.From, 1.f, K), 1, 0); }
	// The water behind a lance: it spreads and thins where it hangs, and every length of it meets the next.
	constexpr double Hang = .70; for (int32 I = Towed.Num() - 1; I >= 0; I--)
	{
		const FTowed& M = Towed[I]; const double Ka = (Time - M.Ta) / Hang, Kb = (Time - M.Tb) / Hang; if (Kb >= 1) { Towed.RemoveAtSwap(I, EAllowShrinking::No); continue; } if (N >= MostQuads || FVector::Dist2D(M.B, Focus) > 4500) continue;
		const FVector X = FVector::CrossProduct(M.B - M.A, Eye - (M.A + M.B) / 2).GetSafeNormal(); const auto W = [](double K, double D) { return (40 - 8 * Wide(K)) * FMath::Sqrt(Wide(.08 + D / 1.6)); }; const FVector Xa = X * W(Ka, M.Da), Xb = X * W(Kb, M.Db), Up_(0, 0, 14); const int32 V = N * 4;
		Quad(FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, LtLook::Side(M.Team), 8, Wide(Kb), M.Seed, M.Db); Pts[V] = M.A - Xa + Up_ * Wide(Ka); Pts[V + 1] = M.A + Xa + Up_ * Wide(Ka); Pts[V + 2] = M.B - Xb + Up_ * Wide(Kb); Pts[V + 3] = M.B + Xb + Up_ * Wide(Kb); Uv1[V].Y = Uv1[V + 1].Y = Wide(Ka); Uv2[V].Y = Uv2[V + 1].Y = M.Da;
	}
	// The wake of a mill blade: a crescent, never a closed disc.
	Wakes.SetNum(Fighters.Num());
	for (int32 F = 0; F < Fighters.Num(); F++)
	{
		auto& P = Wakes[F].P; ALtFighter* A = Fighters[F]; if (!A) continue; const double Keep = A->bSpinning ? FMath::Min(.2, LtLook::SpinEvery * .7) : .2; FVector Tip, Root;
		if (A->TrailOn > 0 && A->BladeEnds(Tip, Root))
		{
			const double Turned = TWO_PI / LtLook::SpinEvery * Dt; const int32 Steps = FMath::Clamp(FMath::CeilToInt32(Turned / .09), 1, 32); // a mark every five degrees, so the ring stays round at any speed
			if (A->bSpinning) for (int32 J = Steps - 1; J > 0; J--) { const FQuat Back(FVector::UpVector, -Turned * J / Steps); const FVector O = A->GetActorLocation(); P.Add({ O + Back.RotateVector(Tip - O), O + Back.RotateVector(Root - O), Time - Dt * J / Steps }); }
			P.Add({ Tip, Root, Time });
		}
		while (P.Num() && Time - P[0].Get<2>() > Keep) P.RemoveAt(0, EAllowShrinking::No);
		const int32 Fine = A->bSpinning ? 1 : 4, Last = P.Num() - 1; const FLinearColor C = LtLook::Side(A->Side); FVector Pa = FVector::ZeroVector, Pb = Pa; double Pk = 0;
		for (int32 I = 0; I <= Last * Fine && Last > 0; I++)
		{
			const int32 J = FMath::Min(I / Fine, Last - 1); const double W = double(I - J * Fine) / Fine; const auto &O = P[FMath::Max(J - 1, 0)], &Q = P[J], &R = P[J + 1], &S = P[FMath::Min(J + 2, Last)];
			auto Curve = [W](const FVector& Z, const FVector& B, const FVector& G, const FVector& H) { return FMath::CubicInterp(B, (G - Z) * .5, G, (H - B) * .5, W); };
			const FVector Na = Curve(O.Get<0>(), Q.Get<0>(), R.Get<0>(), S.Get<0>()), Nb = Curve(O.Get<1>(), Q.Get<1>(), R.Get<1>(), S.Get<1>()); const double K = 1 - (Time - FMath::Lerp(Q.Get<2>(), R.Get<2>(), W)) / Keep;
			if (I && N < MostQuads) { const int32 V = N * 4; Quad(FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, C, 7, K, 1, 0); Pts[V] = Pa; Pts[V + 1] = Na; Pts[V + 2] = Pb; Pts[V + 3] = Nb; Uv1[V].Y = Uv1[V + 2].Y = Pk; }
			Pa = Na; Pb = Nb; Pk = K;
		}
	}
	if (!N && !Used) return;
	for (int32 I = N; I < Used; I++) for (int32 K = 0; K < 4; K++) Pts[I * 4 + K] = Focus;
	for (int32 I = FMath::Max(N, Used); I < MostQuads && I < FMath::Max(N, Used) + 1; I++) for (int32 K = 0; K < 4; K++) Pts[I * 4 + K] = Focus;
	Used = N; Small->UpdateMeshSection(0, Pts, Nrm, Uv0, Uv1, Uv2, Uv3, Cols, Tan);
}

// ---- What just happened ----
void ALtFx::Event(const lt::Event& E, const Snapshot& S, const Client& C, const TArray<TObjectPtr<ALtFighter>>& Fighters)
{
	auto TeamOf = [&](int32 I) { return I >= 0 && I < int32(C.Roster.size()) ? C.TeamOf(C.Roster[I].Team) : 0; }; const FVector P = At(E.X, E.Y); const FLinearColor White = FLinearColor::White; constexpr int32 Ring = 3;
	switch (E.E)
	{
	case Ev::Hit:
	{
		const FVector M = At(E.X, E.Y, 1.35); FVector Dir = FVector::UpVector; const bool bBy = E.B >= 0 && E.B < int32(S.U.size()), bWater = bBy && C.Roster[E.B].C == Cls::Fossil;
		if (bBy) Dir = FVector(E.X - S.U[E.B].X, E.Y - S.U[E.B].Y, .9).GetSafeNormal() + FVector(0, 0, .5);
		if (Fighters.IsValidIndex(E.A) && Fighters[E.A]->bDummy) { Puff(ELtPuff::Chips, M, White, Dir); if (E.Amt > 80) for (int32 I = 0; I < 3; I++) One(ELtPuff::Dust, M, White, FQuat::FindBetweenNormals(FVector::UpVector, Dir.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector)), 0); } // straw, not blood
		else { if (E.Amt > 25) Puff(ELtPuff::Blood, M, White, Dir); if (E.Amt > 80) Puff(ELtPuff::Mist, M); if (E.Amt > 200) Puff(ELtPuff::Gush, M, White, Dir); }
		if (bWater) Puff(ELtPuff::Spray, M, LtLook::Side(TeamOf(E.B)), Dir);
		break;
	}
	case Ev::PetHit: Puff(ELtPuff::Blood, P + FVector(0, 0, 120)); Puff(ELtPuff::Spray, P + FVector(0, 0, 100)); break;
	case Ev::Kill: for (double Z : { 120., 180. }) { Puff(ELtPuff::Gush, P + FVector(0, 0, Z)); Puff(ELtPuff::Mist, P + FVector(0, 0, Z)); } break;
	case Ev::Tele:
	{
		const int32 T = TeamOf(E.A); const FVector A = At(E.X, E.Y, 1.5), B = At(E.X2, E.Y2, .5); const FLinearColor K = LtLook::Side(T);
		Puff(ELtPuff::Steam, A, K); Vapor(B, T, true); Puff(ELtPuff::Drops, B, K); Glow(B + FVector(0, 0, 140), K, 2, 6, .3); Burst(Ring, At(E.X2, E.Y2, .12), 3, K, .3, .3f); break;
	}
	case Ev::Swell:
	{
		Burst(Ring, At(E.X, E.Y, .12), kSwellR * 2.3, LtLook::Side(C.TeamOf(E.A)), .45); for (int32 I = 0; I < 3; I++) { const double A = I * TWO_PI / 3 + FMath::FRand(); Puff(ELtPuff::Spray, At(E.X + FMath::Cos(A) * 1.1, E.Y + FMath::Sin(A) * 1.1, .3), LtLook::Side(C.TeamOf(E.A)), FVector(FMath::Cos(A), FMath::Sin(A), .9)); }
		break;
	}
	case Ev::Cast:
	{
		if (E.A < 0 || E.A >= int32(S.U.size())) break;
		const UnitRow& U = S.U[E.A]; const int32 T = TeamOf(E.A); const Skill K = Classes[int(C.Roster[E.A].C)].S[E.B].Id; if (K == Skill::Whirl || K == Skill::Vault || K == Skill::Slice) break;
		if (K == Skill::Tele) { Vapor(At(U.X, U.Y), T, false); Burst(Ring, At(U.X, U.Y, .12), .7, LtLook::Side(T), .18, 3.4f); Puff(ELtPuff::Steam, At(U.X, U.Y, .7), LtLook::Side(T)); break; } // the water is drawn in to them, and is there before the body has gone
		const FVector H = At(U.X + FMath::Cos(U.Face) * .8, U.Y + FMath::Sin(U.Face) * .8, 1.6); Glow(H, LtLook::Side(T), 4, 6, .3); Puff(K == Skill::Lamp || K == Skill::Puddle ? ELtPuff::Spark : ELtPuff::Spray, H, LtLook::Side(T)); break;
	}
	case Ev::Land:
	{
		const FLinearColor K = LtLook::Side(TeamOf(E.A)); Burst(6, At(E.X, E.Y, .14), 34, K, .42); Burst(Ring, At(E.X, E.Y, .12), E.Amt * 2.6, FMath::Lerp(K, White, .25f), .42); Glow(At(E.X, E.Y, 1), K, 5, 8, .3); Puff(ELtPuff::Dust, At(E.X, E.Y, .2)); Puff(ELtPuff::Chips, At(E.X, E.Y, .2));
		for (int32 I = 0; I < 6; I++) { const double A = I * TWO_PI / 6; Puff(ELtPuff::Drops, At(E.X + FMath::Cos(A) * 1.4, E.Y + FMath::Sin(A) * 1.4, .2), K, FVector(FMath::Cos(A), FMath::Sin(A), .8)); } break;
	}
	case Ev::Zap: { const FLinearColor K = LtLook::Side(C.TeamOf(E.A)); Bolt(At(E.X, E.Y, 1.7), At(E.X2, E.Y2, 1.2), K); Glow(At(E.X2, E.Y2, 1.4), K, 3, 5, .16); Puff(ELtPuff::Spark, At(E.X2, E.Y2, 1.2), K); break; }
	case Ev::Burst:
	{
		const FLinearColor K = LtLook::Side(C.TeamOf(E.A)); const double R = E.K == Skill::Puddle ? kPuddleR : E.K == Skill::Geyser ? kGeyserR : kBombR; Glow(P + FVector(0, 0, 100), K, 6, R * 3, .35); Burst(Ring, At(E.X, E.Y, .12), R * 2.5, FMath::Lerp(K, White, .3f), .45);
		if (E.K == Skill::Puddle) { Puff(ELtPuff::Spark, P + FVector(0, 0, 40), K); for (int32 I = 0; I < 5; I++) { const double A = I * TWO_PI / 5 + FMath::FRand(), D = R * Rnd(.5f, .95f); Bolt(P + FVector(0, 0, 60), At(E.X + FMath::Cos(A) * D, E.Y + FMath::Sin(A) * D, .15), K); } }
		else for (int32 I = 0; I < 6; I++) { const double A = I * TWO_PI / 6; Puff(ELtPuff::Spray, At(E.X + FMath::Cos(A) * R * .7, E.Y + FMath::Sin(A) * R * .7, .2), K, FVector(FMath::Cos(A), FMath::Sin(A), 1.2)); }
		if (E.K == Skill::Bomb) { Puff(ELtPuff::Dust, P); Puff(ELtPuff::Spark, P, K); } break;
	}
	case Ev::Puff: if (WetAt(E.X, E.Y)) { Puff(ELtPuff::Spray, P + FVector(0, 0, 90)); Puff(ELtPuff::Spray, P + FVector(0, 0, 40)); Puff(ELtPuff::Drops, P + FVector(0, 0, 120)); } else { Puff(ELtPuff::Dust, P + FVector(0, 0, 60)); Puff(ELtPuff::Spray, P + FVector(0, 0, 60)); } break;
	case Ev::Block: if (WetAt(E.X, E.Y)) { Puff(ELtPuff::Spray, P + FVector(0, 0, 120)); Puff(ELtPuff::Drops, P + FVector(0, 0, 120)); } else { Puff(ELtPuff::Chips, P + FVector(0, 0, 120)); Puff(ELtPuff::Spark, P + FVector(0, 0, 120), FLinearColor(1, .6f, .21f)); } break;
	case Ev::Stun: if (E.A >= 0 && E.A < int32(S.U.size())) Puff(ELtPuff::Spark, At(S.U[E.A].X, S.U[E.A].Y, 1.6), FLinearColor(1, .7f, .10f)); break;
	case Ev::Bite: if (FThing* T = Things.Find(Key(KPet, E.A))) { T->Root->SetWorldRotation(FRotator(0, (P - T->Was).Rotation().Yaw - 90, 0)); if (ULtBody* B = Cast<ULtBody>(Cast<USkeletalMeshComponent>(T->Parts[0])->GetAnimInstance())) B->Play("bite", 1, .05f, false); } break;
	case Ev::PetCrash: Puff(ELtPuff::Spray, P + FVector(0, 0, 15)); Burst(Ring, At(E.X, E.Y, .15), 6, FLinearColor(.21f, .45f, .60f), .5); break;
	case Ev::PetDead: Puff(ELtPuff::Gush, P + FVector(0, 0, 80)); Puff(ELtPuff::Spray, P + FVector(0, 0, 80)); break;
	default: break;
	}
}
