// How a body moves: it plays one drawn movement at a time, melts every change into the last pose, and lets cloth and hair swing.
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "LtBody.generated.h"

class UAnimSequence;

// The part that works away from the game's main thread.
USTRUCT()
struct FLtBodyProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()
	FLtBodyProxy() {}
	explicit FLtBodyProxy(UAnimInstance* In) : FAnimInstanceProxy(In) {}

protected:
	virtual void PreUpdate(UAnimInstance* In, float Dt) override;
	virtual bool Evaluate(FPoseContext& Out) override;

private:
	struct FStrand { TArray<int32> Bones; float Stiff = 1, Pull = .22f; bool bLegs = true; int32 First = 0; };
	void Learn(const FCompactPose& Pose);
	void Melt(FCompactPose& Pose, float Dt);
	void Swing(FCompactPose& Pose, float Dt);

	UPROPERTY(Transient) TObjectPtr<const UAnimSequence> Clip;
	double At = 0;
	float Step = 0, MeltFor = 0, MeltLeft = -1;
	bool bMeltNew = false, bAfresh = true, bSwings = true;
	int32 Known = 0;
	TArray<int32> Flesh; // bones that are not cloth or hair
	TArray<FQuat> Turn, TurnOff;
	TArray<FVector> Place, PlaceOff;
	TArray<FStrand> Strands;
	TArray<FVector> Now, Was; // the end of every link, in the world
	int32 Legs[6] = { -1, -1, -1, -1, -1, -1 }; // left thigh, calf, foot, then right
	float LastStep = 1;
};

UCLASS(Transient, NotBlueprintable)
class ULtBody : public UAnimInstance
{
	GENERATED_BODY()
public:
	// Starts a movement. Blend is how long the old pose takes to melt into it.
	void Play(FName Name, float Speed, float Blend, bool bLoop);
	void Advance(float Dt); // once a frame, before the body is posed
	void Afresh() { bAfresh = true; } // after a jump: cloth starts again here instead of being dragged across the map

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Clip;
	FName Playing;
	double At = 0;
	float Rate = 1;
	bool bLooping = false, bSwings = true;
	double Long() const;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FLtBodyProxy(this); }

private:
	friend struct FLtBodyProxy;
	float MeltAsk = -1;
	bool bAfresh = true;
};
