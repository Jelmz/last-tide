// The island turned over at the water's face. A second camera stands under the water, exactly as far below it as yours is above, and
// what it sees is what the sea and the pools are painted with. All the water lies at one height, so one picture serves everywhere.
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LtMirror.generated.h"

struct FLtEye;
class UMaterialParameterCollection;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;

UCLASS()
class ALtMirror : public AActor
{
	GENERATED_BODY()
public:
	ALtMirror();
	virtual void BeginPlay() override;
	// Once a frame, after the camera has moved. Lines: how high the main picture is drawn. Costs nothing while no water is in sight.
	void Look(const FLtEye& Eye, double Tide, int32 Finest, double Lines); // Finest: 0 off, 1 low, 2 high, 3 as fine as the picture itself
	bool bAllowed = true; // the tests turn it off to see what it costs

private:
	bool Wet(const FLtEye& Eye, double Tide) const;
	UPROPERTY() TObjectPtr<USceneCaptureComponent2D> Lens;
	UPROPERTY() TObjectPtr<UTextureRenderTarget2D> Picture;
	UPROPERTY() TObjectPtr<UMaterialParameterCollection> World;
	float Shown = -1;
};
