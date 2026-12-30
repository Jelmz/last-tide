#include "LtNoise.h"
#include "LtSay.h"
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
	USoundBase* S = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Sound/s_%s.s_%s"), *Name, *Name)); if (!S) LT_SAY(Error, TEXT("LT missing sound %s"), *Name); Have.Add(Name, S); return S;
}
void ULtNoise::Begin(UWorld* InWorld)
{
	World = InWorld; Around = NewObject<USoundAttenuation>(this); Around->Attenuation.bAttenuate = false; Around->Attenuation.bSpatialize = true; // loudness is worked out here, only the direction is left to the engine
	for (const TCHAR* N : { TEXT("hit_0"), TEXT("hit_1"), TEXT("hit_2"), TEXT("whirl"), TEXT("tele"), TEXT("slice"), TEXT("vault"), TEXT("boom"), TEXT("spout"), TEXT("splash"), TEXT("tusk"), TEXT("wave"), TEXT("ammo"), TEXT("lamp"), TEXT("bomb"), TEXT("puddle"), TEXT("geyser"), TEXT("levi"), TEXT("storm"), TEXT("zap_0"), TEXT("zap_1"), TEXT("puff"), TEXT("plop"), TEXT("block"), TEXT("bite"), TEXT("stun"), TEXT("kill"), TEXT("select"), TEXT("bell"), TEXT("win"), TEXT("lose") }) Get(N); // now, not from the disk in the middle of a fight
	if (USoundBase* S = Get(TEXT("ambience"))) Air = UGameplayStatics::CreateSound2D(World, S, .001f, 1, 0, nullptr, true, false);
	if (USoundBase* S = Get(TEXT("menu"))) Song = UGameplayStatics::CreateSound2D(World, S, .001f, 1, 0, nullptr, true, false);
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
void ULtNoise::Play(const TCHAR* Name, float Db) { if (Master * Fight > 0 && World) if (USoundBase* S = Get(Name)) UGameplayStatics::PlaySound2D(World, S, Lin(Db) * Master * Fight); }
void ULtNoise::Breathe(float Dt, bool bSong, bool bAir)
{
	const auto One = [Dt](UAudioComponent* A, float& At, float Want, float Full) { if (!A) return; At = At < Want ? FMath::Min(Want, At + Dt * .45f) : FMath::Max(Want, At - Dt * .45f); if (At > 0 && !A->IsPlaying()) A->Play(); else if (At <= 0 && A->IsPlaying()) A->Stop(); if (A->IsPlaying()) A->SetVolumeMultiplier(FMath::Max(.0001f, At * Full)); };
	One(Song, SongAt, bSong ? .3f : 0, Master * Tune); One(Air, AirAt, bAir ? .5f : 0, Master * Fight); // the song is mastered loud
}
void ULtNoise::Out(const FString& Name, double X, double Y, float Db, int32 Many)
{
	if (Master * Fight <= 0 || !World || FVector::Dist2D(LtLook::At(X, Y), Focus) > 4200) return;
	double& R = Recent.FindOrAdd(Name, -1); if (Time - R < .028) return; // the same sound twice in a breath is only louder, not better
	R = Time; float G; const FVector P = Place(X, Y, G);
	if (USoundBase* S = Get(Many == 1 ? Name : FString::Printf(TEXT("%s_%d"), *Name, FMath::RandHelper(Many)))) UGameplayStatics::PlaySoundAtLocation(World, S, P, FRotator::ZeroRotator, Lin(Db) * G * Master * Fight, FMath::FRandRange(.93f, 1.07f), 0, Around);
}
void ULtNoise::Frame(const View& V, float Dt, const FVector& InEye, const FVector& InFocus)
{
	Time += Dt; Eye = InEye; Focus = InFocus;
	if (LastK < Tide::Start && V.K >= Tide::Start && V.K < Tide::Start + 2) Play(TEXT("bell"), -5); // a drowned bell when the water starts to rise
	LastK = V.K; if (Time > Thunder && !V.U.empty()) { Thunder = Time + FMath::FRandRange(9., 26.); Play(*FString::Printf(TEXT("thunder_%d"), FMath::RandHelper(3)), -9); }
	for (int32 I = 0; I < Whirls.Num(); I++)
	{
		const bool bOn = I < int32(V.U.size()) && V.U[I].Is(Spinning) && V.U[I].Is(Alive); UAudioComponent* A = Whirls[I];
		if (bOn)
		{
			if (!A->IsPlaying()) { Loud[I] = -14; A->Play(); }
			Loud[I] = FMath::Min(0.f, Loud[I] + Dt * 280);
		}
		else if (A->IsPlaying()) { Loud[I] -= Dt * 380; if (Loud[I] < -34) A->Stop(); } // let the last of it die away: cut dead, it clicks
		if (A->IsPlaying() && I < int32(V.U.size())) { float G; A->SetWorldLocation(Place(V.U[I].X, V.U[I].Y, G)); A->SetVolumeMultiplier(Lin(Loud[I]) * G * Master * Fight); }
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
