#include "LtNoise.h"
#include "LtFighter.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
static float Lin(float Db) { return FMath::Pow(10.f, Db / 20); }

USoundBase* ULtNoise::Get(const FString& Name)
{
	if (const TObjectPtr<USoundBase>* F = Have.Find(Name)) return *F;
	USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Sound/s_%s.s_%s"), *Name, *Name)); if (!S) UE_LOG(LogTemp, Error, TEXT("LT missing sound %s"), *Name); Have.Add(Name, S); return S;
}
void ULtNoise::Begin(UWorld* InWorld)
{
	World = InWorld; Around = NewObject<USoundAttenuation>(this); Around->Attenuation.bAttenuate = false; Around->Attenuation.bSpatialize = true; // loudness is worked out here, only the direction is left to the engine
	for (const TCHAR* N : { TEXT("hit_0"), TEXT("hit_1"), TEXT("hit_2"), TEXT("whirl"), TEXT("tele"), TEXT("slice"), TEXT("vault"), TEXT("boom"), TEXT("spout"), TEXT("splash"), TEXT("tusk"), TEXT("wave"), TEXT("ammo"), TEXT("lamp"), TEXT("bomb"), TEXT("puddle"), TEXT("geyser"), TEXT("levi"), TEXT("storm"), TEXT("zap_0"), TEXT("zap_1"), TEXT("puff"), TEXT("plop"), TEXT("block"), TEXT("bite"), TEXT("stun"), TEXT("kill"), TEXT("select") }) Get(N); // now, not from the disk in the middle of a fight
	if (USoundBase* S = Get(TEXT("ambience"))) { Air = UGameplayStatics::CreateSound2D(World, S, 1, 1, 0, nullptr, true, false); if (Air) Air->FadeIn(1.2f, .5f); }
	for (int32 I = 0; I < 8; I++)
	{
		UAudioComponent* A = NewObject<UAudioComponent>(World->GetWorldSettings()); A->SetSound(Get(TEXT("whirl"))); A->AttenuationSettings = Around; A->bAutoDestroy = false; A->bAutoActivate = false; A->SetPitchMultiplier(1 / LtLook::SpinEvery / 3.5); // recorded at 3.5 turns a second
		A->RegisterComponentWithWorld(World); Whirls.Add(A); Loud.Add(-40);
	}
}
FVector ULtNoise::Place(double X, double Y, float& Gain) const
{
	const FVector P = Eye + (LtLook::At(X, Y) - Focus) * .55 + (Focus - Eye).GetSafeNormal() * 400; Gain = FMath::Min(1.41, 900 / FMath::Max(1., FVector::Dist(P, Eye))); return P;
}
void ULtNoise::Play(const TCHAR* Name, float Db) { if (!bMute && World) if (USoundBase* S = Get(Name)) UGameplayStatics::PlaySound2D(World, S, Lin(Db)); }
void ULtNoise::Out(const FString& Name, double X, double Y, float Db, int32 Many)
{
	if (bMute || !World || FVector::Dist2D(LtLook::At(X, Y), Focus) > 4200) return;
	double& R = Recent.FindOrAdd(Name, -1); if (Time - R < .028) return; // the same sound twice in a breath is only louder, not better
	R = Time; float G; const FVector P = Place(X, Y, G);
	if (USoundBase* S = Get(Many == 1 ? Name : FString::Printf(TEXT("%s_%d"), *Name, FMath::RandHelper(Many)))) UGameplayStatics::PlaySoundAtLocation(World, S, P, FRotator::ZeroRotator, Lin(Db) * G, FMath::FRandRange(.93f, 1.07f), 0, Around);
}
void ULtNoise::Frame(const View& V, float Dt, const FVector& InEye, const FVector& InFocus)
{
	Time += Dt; Eye = InEye; Focus = InFocus; if (Air) Air->SetVolumeMultiplier(bMute ? 0 : 1);
	if (LastK < Tide::Start && V.K >= Tide::Start && V.K < Tide::Start + 2) Play(TEXT("bell"), -5); // a drowned bell when the water starts to rise
	LastK = V.K; if (Time > Thunder) { Thunder = Time + FMath::FRandRange(9., 26.); Play(*FString::Printf(TEXT("thunder_%d"), FMath::RandHelper(3)), -9); }
	for (int32 I = 0; I < Whirls.Num(); I++)
	{
		const bool bOn = I < int32(V.U.size()) && V.U[I].Is(Spinning) && V.U[I].Is(Alive); UAudioComponent* A = Whirls[I];
		if (bOn)
		{
			if (!A->IsPlaying()) { Loud[I] = -14; A->Play(); }
			Loud[I] = FMath::Min(0.f, Loud[I] + Dt * 280);
		}
		else if (A->IsPlaying()) { Loud[I] -= Dt * 380; if (Loud[I] < -34) A->Stop(); } // let the last of it die away: cut dead, it clicks
		if (A->IsPlaying() && I < int32(V.U.size())) { float G; A->SetWorldLocation(Place(V.U[I].X, V.U[I].Y, G)); A->SetVolumeMultiplier(bMute ? 0 : Lin(Loud[I]) * G); }
	}
}
void ULtNoise::Event(const lt::Event& E, const Snapshot& S, const Client& C, bool bWet)
{
	auto Of = [&](int32 I) { return I >= 0 && I < int32(S.U.size()) ? FVector2D(S.U[I].X, S.U[I].Y) : FVector2D(E.X, E.Y); };
	switch (E.E)
	{
	case Ev::Hit: if (E.Amt > 12) Out(TEXT("hit"), E.X, E.Y, FMath::Clamp(E.Amt / 30 - 7, -7., 2.), 3); break;
	case Ev::PetHit: Out(TEXT("hit"), E.X, E.Y, -9, 3); break;
	case Ev::Kill: Out(TEXT("kill"), E.X, E.Y, 3); break;
	case Ev::Tele: Out(TEXT("tele"), E.X2, E.Y2, -5); break;
	case Ev::Swell: Out(TEXT("splash"), E.X, E.Y, -13); break;
	case Ev::Land: Out(TEXT("boom"), E.X, E.Y, -1); break;
	case Ev::Zap: Out(TEXT("zap"), E.X, E.Y, -7, 2); break;
	case Ev::Stun: { const FVector2D P = Of(E.A); Out(TEXT("stun"), P.X, P.Y, -4); break; }
	case Ev::Burst: Out(E.K == Skill::Puddle ? TEXT("puddle") : E.K == Skill::Geyser ? TEXT("geyser") : TEXT("splash"), E.X, E.Y, -3); break;
	case Ev::Puff: if (bWet) Out(TEXT("plop"), E.X, E.Y, -6); else Out(TEXT("puff"), E.X, E.Y, -12); break;
	case Ev::Block: if (bWet) Out(TEXT("plop"), E.X, E.Y, -6); else Out(TEXT("block"), E.X, E.Y, -5); break;
	case Ev::Bite: Out(TEXT("bite"), E.X, E.Y, -8); break;
	case Ev::PetDead: Out(TEXT("kill"), E.X, E.Y, -5); break;
	case Ev::Cast:
	{
		if (E.A < 0 || E.A >= int32(C.Roster.size())) break;
		const Skill K = Classes[int(C.Roster[E.A].C)].S[E.B].Id; const FVector2D P = Of(E.A); if (K != Skill::Tele && K != Skill::Whirl && K != Skill::Puddle && K != Skill::Geyser) Out(SkillIds[int(K)], P.X, P.Y, -4); break;
	}
	default: break;
	}
}
