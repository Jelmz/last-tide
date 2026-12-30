// One fighter on the island: its body, what it is doing, and how it shows a blow. The dummy of the practice room is one too.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "../Rules/LtClient.h"
#include "LtFighter.generated.h"

class ULtBody;
class USkeletalMeshComponent;
class UStaticMeshComponent;

namespace LtLook
{
	inline FLinearColor Ally() { return FLinearColor(FColor(0x2f, 0x86, 0xff)); }
	inline FLinearColor Foe() { return FLinearColor(FColor(0xff, 0x46, 0x32)); }
	inline FLinearColor Side(int32 Team) { return Team ? Foe() : Ally(); }
	inline FVector At(double X, double Y, double Up = 0) { return FVector(X * 100, Y * 100, Up * 100); }
	inline constexpr double Size = 1.36;
	inline constexpr double SpinEvery = .16; // seconds for one turn of the mill blade
	// What each slot of a component's own numbers holds. The same in look.py.
	enum ESlot { Team = 0, Gone = 3, Flash = 4, Charge = 5, Hurt = 6, Foot = 7, Lamp = 8 };
}

UCLASS()
class ALtFighter : public AActor
{
	GENERATED_BODY()
public:
	ALtFighter();
	void Setup(lt::Cls InKind, int32 InSide, bool bInDummy);
	lt::Cls Who() const { return Kind; }
	void Show(const lt::ViewUnit& U, float Dt);
	void CastSkill(lt::Skill K);
	void FollowTick(AActor* Leader); // is posed after the leader has said what to do
	void Hit(double Amt, const FVector& From);
	void Jumped();
	void Die();
	void Flourish(); // whoever has just been picked in the menu shows a move

	int32 Side = 0;
	bool bDummy = false, bAlive = true, bSpinning = false;
	double TrailOn = 0; // seconds the blade still marks the air
	bool BladeEnds(FVector& Tip, FVector& Root) const;
	FVector Middle(double Up) const;
	void Warm(const FVector2D& Dir, double K, float Dt); // which way the nearest flames are, and how strongly they reach here
	void Detail(int32 Lod); // 1 is every triangle, for the menu; 2 is plenty in a match
	bool bMine = false;

private:
	void Act(FName Clip, float Secs, float Blend);
	void Pose(const lt::ViewUnit& U, float Dt);
	void Fade(float Dt);
	void ShowDummy(const lt::ViewUnit& U, float Dt);
	void Number(int32 Slot, float V);
	double Shown() const { return Gone * FMath::Sqrt(Gone); } // most of it is back at once, and the last of it settles gently

	UPROPERTY() TObjectPtr<USceneComponent> Foot;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mark;
	int32 Lod = 0; FVector2D Glow = FVector2D::ZeroVector;
	ULtBody* Mover() const;
	lt::Cls Kind = lt::Cls::Mill;
	FVector2D Last = FVector2D::ZeroVector, Tilt = FVector2D::ZeroVector, Lean = FVector2D::ZeroVector, LeanTo = FVector2D::ZeroVector, LeanV = FVector2D::ZeroVector, Sway = FVector2D::ZeroVector, SwayV = FVector2D::ZeroVector;
	bool bPlaced = false, bStaggered = false, bUnseen = false, bLeapt = false; // bUnseen: just come out of a jump, nothing to show yet, so everything may snap into place
	double YawV = 0, TwistV = 0, Twist = 0, Squat = 0, SquatV = 0; // Squat: how far it is drawn out (above nought) or pressed down
	double Speed = 0, Acting = 0, Yaw = 0, Unwind = 0, Melt = 0, Gone = 0, Flash = 0, Charge = 0, Hurt = 0, Height = 0;
	FName LastAct;
};
