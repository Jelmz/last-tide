// Everything that flies, bursts, shines or splashes. Small things share one sheet that is redrawn every frame; the rest are models.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ProceduralMeshComponent.h"
#include "../Rules/LtClient.h"
#include "LtFx.generated.h"

class ALtFighter;
class UMaterialInterface;
class UPointLightComponent;
class UPrimitiveComponent;
class UStaticMeshComponent;

enum class ELtPuff : uint8 { Blood, Mist, Gush, Dust, Spark, Ash, Spray, Drops, Chips, Steam, Tail, Count };

UCLASS()
class ALtFx : public AActor
{
	GENERATED_BODY()
public:
	ALtFx();
	void Ready(); // everything a skill can need, off the disk before the first fight: the first use of a skill must not stop the picture
	void Clear();
	void Event(const lt::Event& E, const lt::Snapshot& S, const lt::Client& C, const TArray<TObjectPtr<ALtFighter>>& Fighters);
	bool WetAt(double X, double Y) const; // is one of the Floodmancer's waters near?
	void Frame(const lt::View& V, const lt::Client& C, const TArray<TObjectPtr<ALtFighter>>& Fighters, float Dt, const FVector& InEye, const FVector& InFocus);

private:
	struct FThing
	{
		USceneComponent* Root = nullptr; TArray<UPrimitiveComponent*> Parts; UPointLightComponent* Light = nullptr;
		double Power = 0, Born = 0, Dying = -1, DieFor = .12, Up = 0, Tail = 0; FVector Was = FVector::ZeroVector, Go = FVector::ZeroVector, Size = FVector::OneVector; FVector Cut = FVector::ZeroVector; double CutAt = 0, Run = 0; bool bFlat = false, bWet = false, bSeen = false, bKnown = false; int32 Team = 0;
	};
	struct FMote { FVector P, V; FVector3f C0, C1, C2; float Age, Life, Size, Fall, Drag, Turn, Seed, Bright; uint8 Kind; bool bLong, bThree; };
	struct FMark { FVector A, X, Y; FLinearColor C; float Age, Life, From; uint8 Kind; };
	struct FTowed { FVector A, B; double Ta, Tb, Da, Db; float Seed; int32 Team; bool bOpen; }; // one length of the water behind a lance: where, since when, and how far along
	struct FFlash { TObjectPtr<UPointLightComponent> L; double Age = 1, Life = 1, Power = 0; };
	struct FWake { TArray<TTuple<FVector, FVector, double>> P; };

	void Puff(ELtPuff K, const FVector& At, const FLinearColor& Tint = FLinearColor::White, const FVector& Dir = FVector::UpVector);
	void One(ELtPuff K, const FVector& At, const FLinearColor& Tint, const FQuat& Turn, float Wait);
	void Glow(const FVector& At, const FLinearColor& C, double Power, double Reach, double Life);
	void Burst(uint8 Kind, const FVector& At, double Wide, const FLinearColor& C, double Life, float From = 0);
	void Streak(const FVector& A, const FVector& B, double Wide, const FLinearColor& C, double Life, uint8 Kind);
	void Bolt(const FVector& A, const FVector& B, const FLinearColor& C);
	void Vapor(const FVector& At, int32 Team, bool bCome);

	FThing& Keep(uint64 Key, int32 Team);
	UStaticMeshComponent* Model(FThing& T, const TCHAR* Mesh, const TCHAR* Stuff, int32 Team, float A = 0, float B = 0, float C = 0);
	void Shine(FThing& T, int32 Team, double Power, double Reach, double Up);
	void Drop(FThing& T);
	double Grown(const FThing& T, double Secs) const;
	void Field(const lt::FieldRow& Q);
	void Sheet(const TArray<TObjectPtr<ALtFighter>>& Fighters, float Dt);

	UPROPERTY() TObjectPtr<USceneComponent> Here;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Small;
	UPROPERTY() TMap<FName, TObjectPtr<UObject>> Loaded;
	TMap<uint64, FThing> Things;
	TArray<FMote> Motes;
	TArray<FMark> Marks;
	TArray<FTowed> Towed;
	TArray<FFlash> Flashes;
	TArray<FWake> Wakes;
	int32 NextFlash = 0;
	uint64 Extra = 0;
	double Time = 0;
	FVector Eye = FVector::ZeroVector, Focus = FVector::ZeroVector;
	TArray<FVector> Pts, Nrm; TArray<FVector2D> Uv0, Uv1, Uv2, Uv3; TArray<FColor> Cols; TArray<FProcMeshTangent> Tan;
};
