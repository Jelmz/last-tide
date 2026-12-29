// What the fight sounds like. Sounds are placed round you, not at the far-off camera.
#pragma once
#include "CoreMinimal.h"
#include "../Rules/LtClient.h"
#include "LtNoise.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundBase;

UCLASS()
class ULtNoise : public UObject
{
	GENERATED_BODY()
public:
	void Begin(UWorld* InWorld);
	void Frame(const lt::View& V, float Dt, const FVector& Eye, const FVector& Focus);
	void Event(const lt::Event& E, const lt::Snapshot& S, const lt::Client& C, bool bWet);
	void Play(const TCHAR* Name, float Db = 0);
	void Breathe(float Dt, bool bSong, bool bAir); // the song of the menu and the wind of the island, one fading into the other
	float Master = 1, Tune = 1, Fight = 1; // how loud everything, the song and the fight are

private:
	USoundBase* Get(const FString& Name);
	FVector Place(double X, double Y, float& Gain) const;
	void Out(const FString& Name, double X, double Y, float Db = 0, int32 Many = 1);
	UPROPERTY() TObjectPtr<UWorld> World;
	UPROPERTY() TMap<FString, TObjectPtr<USoundBase>> Have;
	UPROPERTY() TObjectPtr<USoundAttenuation> Around;
	UPROPERTY() TObjectPtr<UAudioComponent> Air;
	UPROPERTY() TObjectPtr<UAudioComponent> Song;
	float AirAt = 0, SongAt = 0;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Whirls;
	TArray<float> Loud;
	TMap<FString, double> Recent;
	FVector Eye = FVector::ZeroVector, Focus = FVector::ZeroVector;
	double Time = 0, Thunder = 12, LastK = 0;
};
