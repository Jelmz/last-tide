// How a body moves: one drawn movement for all of it, or one for the legs and another for everything above the belt. Every change runs out
// with the weight it had (Rules/LtMelt.h), and cloth and hair swing.
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "../Rules/LtMelt.h"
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
	struct FPart { double At = 0, Rate = 1, Phase = 0; bool bLoop = false; }; // Phase: where a run is joined, so that the feet carry on from where they are
	struct FReel { const UAnimSequence* Of = nullptr; int32 I = -99; TArray<FTransform> K[4]; }; // the four drawn poses round this moment
	void Learn(const FCompactPose& Pose);
	void Load(const UAnimSequence* Of, int32 Key, bool bLoop, FPoseContext& Like, TArray<FTransform>& Into) const;
	void Take(FReel& Reel, const UAnimSequence* Of, const FPart& P, double Ahead, FPoseContext& Like, TArray<FTransform>& Into);
	void Aim(double Ahead, FPoseContext& Like, TArray<FTransform>& Into); // where the movements want every bone
	void Join(FPoseContext& Like);
	void Melt(FPoseContext& Out, float Dt);
	void Swing(FCompactPose& Pose, float Dt);

	UPROPERTY(Transient) TObjectPtr<const UAnimSequence> Clip;
	UPROPERTY(Transient) TObjectPtr<const UAnimSequence> Over;
	FPart Whole, Upper; FReel WholeReel, UpperReel;
	lt::Melter Carry;
	float Step = 0, Twist = 0, LastStep = 1;
	bool bAfresh = true, bSwings = true, bJoin = false;
	int32 Known = 0, Chest = -1; // Chest: the first bone above the belt
	TArray<int32> Flesh, Above; // bones that are not cloth or hair; those of them that hang from the chest
	TArray<bool> Low; TArray<float> Loose; TArray<TArray<FQuat>> Stride; const UAnimSequence* StrideOf = nullptr;
	TArray<FTransform> Now3, Soon3, Mix3;
	TArray<FStrand> Strands;
	TArray<FVector> Now, Was; // the end of every link, in the world
	int32 Legs[6] = { -1, -1, -1, -1, -1, -1 }; // left thigh, calf, foot, then right
};

UCLASS(Transient, NotBlueprintable)
class ULtBody : public UAnimInstance
{
	GENERATED_BODY()
public:
	// Starts a movement of the whole body. Blend: how long the last one takes to run out. 0: at once, for when nobody can see it.
	void Play(FName Name, float Speed, float Blend, bool bLoop);
	void Free(FName Under, float Speed, float Blend); // the legs go their own way; what the arms were doing, they finish
	void Flinch(FName Name, float Secs, float Blend); // above the belt only: the legs do not miss a step
	double Into(FName Name) const { return Over && Above == Name ? OverAt : Clip && Playing == Name ? At : -1; } // how far into a movement, or -1
	void Advance(float Dt); // once a frame, before the body is posed
	void Afresh() { bAfresh = true; } // after a jump: cloth starts again here instead of being dragged across the map

	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Clip;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Over;
	FName Playing, Above;
	double At = 0, OverAt = 0;
	float Rate = 1, OverRate = 1, Twist = 0; // Twist: how far the chest is ahead of the hips in a turn
	bool bLooping = false, bSwings = true;
	double Long() const;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FLtBodyProxy(this); }

private:
	friend struct FLtBodyProxy;
	void Ask(float Blend) { MeltAsk = Blend; } // the latest change decides how fast the rest runs out
	float MeltAsk = -1;
	bool bAfresh = true, bJoin = false;
};
