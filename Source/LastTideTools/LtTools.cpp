#include "LtTools.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "LODUtilities.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Engine/ToonProfile.h"
#include "GameFramework/Actor.h"
#include "Misc/PackageName.h"
#include "Modules/ModuleManager.h"
#include "UObject/Package.h"
#include "UObject/UnrealType.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, LastTideTools)

static void Fill(FRuntimeCurveLinearColor& Ramp, const TArray<FVector4>& Stops)
{
	for (int32 C = 0; C < 4; C++)
	{
		FRichCurve& Curve = Ramp.ColorCurves[C]; Curve.Reset();
		for (const FVector4& S : Stops)
		{
			const double V[4] = { S.Y, S.Z, S.W, 1.0 };
			const FKeyHandle K = Curve.AddKey(float(S.X), float(V[C])); Curve.SetKeyInterpMode(K, RCIM_Linear);
		}
	}
}

UObject* ULtTools::ToonProfile(const FString& Path, const TArray<FVector4>& Diffuse, const TArray<FVector4>& Specular, float Extinction, float Bounce, float Gleam, bool bShadowInRamp)
{
	const FString Name = FPackageName::GetShortName(Path);
	UPackage* Package = CreatePackage(*Path); Package->FullyLoad();
	UToonProfile* P = FindObject<UToonProfile>(Package, *Name);
	const bool bNew = P == nullptr;
	if (bNew) { P = NewObject<UToonProfile>(Package, *Name, RF_Public | RF_Standalone); P->Guid = FGuid::NewGuid(); }
	Fill(P->Settings.DiffuseRamp, Diffuse); Fill(P->Settings.SpecularRamp, Specular);
	P->Settings.ShadowExtinctionCoefficient = Extinction;
	P->Settings.DiffuseIndirectScale = Bounce; P->Settings.SpecularIndirectScale = Gleam;
	P->Settings.bDiffuseRampIncludeShadow = bShadowInRamp;
	FPropertyChangedEvent Changed(UToonProfile::StaticClass()->FindPropertyByName(TEXT("Settings"))); P->PostEditChangeProperty(Changed);
	Package->MarkPackageDirty();
	if (bNew) FAssetRegistryModule::AssetCreated(P);
	return P;
}

UInstancedStaticMeshComponent* ULtTools::Scatter(AActor* Owner, UStaticMesh* Mesh, const TArray<FTransform>& At, UMaterialInterface* Material, UMaterialInterface* Overlay, bool bShadow, float Far)
{
	if (!Owner || !Mesh) return nullptr;
	const bool bNanite = Mesh->IsNaniteEnabled(); // Nanite sorts its own copies; anything else needs the tree of clusters
	UInstancedStaticMeshComponent* C = bNanite ? NewObject<UInstancedStaticMeshComponent>(Owner, NAME_None, RF_Transactional) : NewObject<UHierarchicalInstancedStaticMeshComponent>(Owner, NAME_None, RF_Transactional);
	C->SetStaticMesh(Mesh); C->SetMobility(EComponentMobility::Static); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetGenerateOverlapEvents(false);
	C->SetCastShadow(bShadow); C->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid; /* a shadow that does not sway costs nothing after the first frame */ if (Far > 0) C->SetCullDistances(int32(Far * .8f), int32(Far));
	if (Material) for (int32 I = 0; I < C->GetNumMaterials(); I++) C->SetMaterial(I, Material);
	if (Overlay) C->SetOverlayMaterial(Overlay);
	Owner->AddInstanceComponent(C); if (USceneComponent* R = Owner->GetRootComponent()) { R->SetMobility(EComponentMobility::Static); C->SetupAttachment(R); } else Owner->SetRootComponent(C);
	C->RegisterComponent(); C->AddInstances(At, false, true); Owner->MarkPackageDirty();
	return C;
}

int32 ULtTools::Simpler(USkeletalMesh* M, float Share)
{
	if (!M) return 0;
	if (M->GetLODNum() < 2) FLODUtilities::RegenerateLOD(M, nullptr, 2, false, false);
	FSkeletalMeshLODInfo* Info = M->GetLODInfo(1); if (!Info) return 0;
	Info->ReductionSettings.TerminationCriterion = SMTC_NumOfTriangles; Info->ReductionSettings.NumOfTrianglesPercentage = Share; Info->ReductionSettings.BaseLOD = 0; Info->ReductionSettings.bLockEdges = false; Info->ScreenSize = .3f;
	FLODUtilities::RegenerateLOD(M, nullptr, 0, true, false); M->MarkPackageDirty();
	const FSkeletalMeshRenderData* R = M->GetResourceForRendering(); return R && R->LODRenderData.Num() > 1 ? R->LODRenderData[1].GetTotalFaces() : -1;
}

void ULtTools::Pose(USkeletalMeshComponent* Body, UAnimSequence* Clip, float At)
{
	if (!Body || !Clip) return;
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetUpdateAnimationInEditor(true);
	if (Body->GetAnimationMode() != EAnimationMode::AnimationSingleNode) Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	if (!Body->GetSingleNodeInstance() || Body->GetSingleNodeInstance()->GetAnimationAsset() != Clip) Body->SetAnimation(Clip);
	Body->SetPosition(At, false); Body->SetPlayRate(0.f);
	Body->TickAnimation(0.f, false); Body->RefreshBoneTransforms(); Body->UpdateComponentToWorld(); Body->FinalizeBoneTransform(); Body->MarkRenderDynamicDataDirty();
}
