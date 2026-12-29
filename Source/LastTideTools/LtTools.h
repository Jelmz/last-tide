#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "LtTools.generated.h"

class UAnimSequence;
class UInstancedStaticMeshComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class UMaterialInterface;
class UStaticMesh;

UCLASS()
class ULtTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	// Makes or remakes a toon profile. Each stop is where on the ramp (0..1), then red, green, blue.
	UFUNCTION(BlueprintCallable, Category = "Last Tide")
	static UObject* ToonProfile(const FString& Path, const TArray<FVector4>& Diffuse, const TArray<FVector4>& Specular, float Extinction, float Bounce, float Gleam, bool bShadowInRamp);

	// Adds many copies of one model to an actor, saved with the map.
	UFUNCTION(BlueprintCallable, Category = "Last Tide")
	static UInstancedStaticMeshComponent* Scatter(AActor* Owner, UStaticMesh* Mesh, const TArray<FTransform>& At, UMaterialInterface* Material, UMaterialInterface* Overlay, bool bShadow, float Far);

	// Gives a body a simpler twin with this share of its triangles, for when it is small on the screen.
	UFUNCTION(BlueprintCallable, Category = "Last Tide")
	static int32 Simpler(USkeletalMesh* Mesh, float Share);

	// Holds a body still at one moment of a movement, for a picture.
	UFUNCTION(BlueprintCallable, Category = "Last Tide")
	static void Pose(USkeletalMeshComponent* Body, UAnimSequence* Clip, float At);
};
