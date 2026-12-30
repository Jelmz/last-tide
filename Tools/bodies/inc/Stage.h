// Stand-ins for the few parts of Unreal that LtBody and LtFighter lean on, just true enough to move real skeletons with the game's own code.
#pragma once
#include "../../screens/inc/CoreMinimal.h"
#include <fstream>
#include <type_traits>
#define UCLASS(...)
#define USTRUCT(...)
#define UPROPERTY(...)
#define GENERATED_BODY()
#define UE_LOG(...)
#define INDEX_NONE (-1)
template<class T> using TObjPtr2 = T*;
enum { LOAD_NoWarn = 1, LOAD_Quiet = 2 }; enum class ECollisionEnabled { NoCollision }; enum class EVisibilityBasedAnimTickOption { AlwaysTickPoseAndRefreshBones };
struct FQuat
{
	double X = 0, Y = 0, Z = 0, W = 1; static const FQuat Identity; FQuat() {} FQuat(double x, double y, double z, double w) : X(x), Y(y), Z(z), W(w) {}
	FQuat(const FVector& A, double T) { const double S = std::sin(T / 2); X = A.X * S; Y = A.Y * S; Z = A.Z * S; W = std::cos(T / 2); }
	FQuat operator*(const FQuat& B) const { return { W * B.X + X * B.W + Y * B.Z - Z * B.Y, W * B.Y - X * B.Z + Y * B.W + Z * B.X, W * B.Z + X * B.Y - Y * B.X + Z * B.W, W * B.W - X * B.X - Y * B.Y - Z * B.Z }; }
	FQuat operator-() const { return { -X, -Y, -Z, -W }; } FQuat operator*(double K) const { return { X * K, Y * K, Z * K, W * K }; } FQuat operator+(const FQuat& B) const { return { X + B.X, Y + B.Y, Z + B.Z, W + B.W }; } double operator|(const FQuat& B) const { return X * B.X + Y * B.Y + Z * B.Z + W * B.W; }
	FQuat Inverse() const { return { -X, -Y, -Z, W }; } FQuat GetNormalized() const { const double L = std::sqrt(*this | *this); return { X / L, Y / L, Z / L, W / L }; } void Normalize() { *this = GetNormalized(); }
	FVector RotateVector(const FVector& V) const { const FQuat R = *this * FQuat(V.X, V.Y, V.Z, 0) * Inverse(); return { R.X, R.Y, R.Z }; }
	FVector ToRotationVector() const { FQuat Q = W < 0 ? *this * -1. : *this; const double S = std::sqrt(Q.X * Q.X + Q.Y * Q.Y + Q.Z * Q.Z), K = S < 1e-9 ? 2 : 2 * std::atan2(S, Q.W) / S; return { Q.X * K, Q.Y * K, Q.Z * K }; }
	static FQuat MakeFromRotationVector(const FVector& V) { const double A = V.Size(), K = A < 1e-9 ? .5 : std::sin(A / 2) / A; return { V.X * K, V.Y * K, V.Z * K, std::cos(A / 2) }; }
	static FQuat FindBetweenNormals(const FVector&, const FVector&) { return {}; }
	static FQuat Slerp(const FQuat& A, const FQuat& B, double K) { FQuat D = B * A.Inverse(); return MakeFromRotationVector(D.ToRotationVector() * K) * A; }
};
inline const FQuat FQuat::Identity;
struct FRotator { double Pitch = 0, Yaw = 0, Roll = 0; static const FRotator ZeroRotator; FRotator() {} explicit FRotator(const FQuat&) {} FRotator(double P, double Y, double R) : Pitch(P), Yaw(Y), Roll(R) {} FQuat Quaternion() const { return FQuat(FVector(0, 0, 1), Yaw * PI / 180); } operator FQuat() const { return Quaternion(); } };
inline const FRotator FRotator::ZeroRotator; inline FRotator FVector::Rotation() const { return { 0, std::atan2(Y, X) * 180 / PI, 0 }; } struct FVector4 { double X, Y, Z, W; FVector4(double x, double y, double z, double w) : X(x), Y(y), Z(z), W(w) {} };
struct FTransform
{
	FQuat Q; FVector P, S = FVector(1, 1, 1); FTransform() {} FTransform(const FQuat& q, const FVector& p, const FVector& s = FVector(1, 1, 1)) : Q(q), P(p), S(s) {} const FQuat& GetRotation() const { return Q; } const FVector& GetTranslation() const { return P; } const FVector& GetLocation() const { return P; } const FVector& GetScale3D() const { return S; } void SetRotation(const FQuat& R) { Q = R; } void SetTranslation(const FVector& T) { P = T; } void AddToTranslation(const FVector& T) { P = P + T; }
	FTransform operator*(const FTransform& O) const { FTransform R; R.Q = O.Q * Q; R.S = S * O.S; R.P = O.TransformPosition(P); return R; } FVector TransformPosition(const FVector& V) const { return Q.RotateVector(V * S) + P; }
	FTransform GetRelativeTransform(const FTransform& O) const { FTransform R; R.Q = O.Q.Inverse() * Q; R.P = O.Q.Inverse().RotateVector(P - O.P); return R; }
};
struct FCompactPoseBoneIndex { int32 I; explicit FCompactPoseBoneIndex(int32 i) : I(i) {} int32 GetInt() const { return I; } bool IsValid() const { return I >= 0; } bool operator==(const FCompactPoseBoneIndex& O) const { return I == O.I; } }; using FMeshPoseBoneIndex = FCompactPoseBoneIndex;
struct FReferenceSkeleton { std::vector<std::string> N; FName GetBoneName(int32 I) const { return FName(N[size_t(I)].c_str()); } };
struct FBoneContainer { FReferenceSkeleton Ref; std::vector<int32> Up; int32 GetCompactPoseNumBones() const { return int32(Up.size()); } const FReferenceSkeleton& GetReferenceSkeleton() const { return Ref; } FMeshPoseBoneIndex MakeMeshPoseIndex(FCompactPoseBoneIndex I) const { return I; } FCompactPoseBoneIndex GetParentBoneIndex(FCompactPoseBoneIndex I) const { return FCompactPoseBoneIndex(Up[size_t(I.I)]); } };
struct FCompactPose { const FBoneContainer* C = nullptr; std::vector<FTransform> B; const FBoneContainer& GetBoneContainer() const { return *C; } FTransform& operator[](FCompactPoseBoneIndex I) { return B[size_t(I.I)]; } const FTransform& operator[](FCompactPoseBoneIndex I) const { return B[size_t(I.I)]; } int32 GetNumBones() const { return int32(B.size()); } };
struct FPoseContext { FCompactPose Pose; void ResetToRefPose() { for (FTransform& T : Pose.B) T = FTransform(); } };
struct FAnimationPoseData { FPoseContext& C; explicit FAnimationPoseData(FPoseContext& c) : C(c) {} };
struct FAnimExtractContext { double T; FAnimExtractContext(double t, bool) : T(t) {} };
struct UAnimSequence
#ifdef LT_STRICT
	: UObject
#endif
{
	float L = 1; int32 N = 0; std::vector<FTransform> K; float GetPlayLength() const { return L; } inline static int Reads = 0;
	void GetAnimationPose(FAnimationPoseData& D, const FAnimExtractContext& X) const // thirty drawn poses a second with straight lines between, as the engine plays them
	{
		++Reads; const size_t Bn = D.C.Pose.B.size(); const int32 Last = (N - 1) / 2; const double F = std::clamp(X.T * 30, 0., double(Last)); const int32 I = std::min(int32(F), Last - 1); const double A = F - I;
		for (size_t J = 0; J < Bn; J++) { const FTransform &P = K[size_t(I) * 2 * Bn + J], &Q = K[size_t(I + 1) * 2 * Bn + J]; FTransform& O = D.C.Pose.B[J]; O.P = P.P * (1 - A) + Q.P * A; O.Q = (P.Q * (1 - A) + Q.Q * ((P.Q | Q.Q) < 0 ? -A : A)).GetNormalized(); O.S = FVector(1, 1, 1); }
	}
};
struct AActor; struct USceneComponent; struct UAnimInstance;
struct FAnimInstanceProxy { UAnimInstance* Of = nullptr; FTransform World; FAnimInstanceProxy() {} explicit FAnimInstanceProxy(UAnimInstance* I) : Of(I) {} virtual ~FAnimInstanceProxy() {} virtual void PreUpdate(UAnimInstance*, float) {} virtual bool Evaluate(FPoseContext&) { return false; } const FTransform& GetComponentTransform() const { return World; } };
struct UAnimInstance { virtual ~UAnimInstance() {} FAnimInstanceProxy* Proxy = nullptr; virtual FAnimInstanceProxy* CreateAnimInstanceProxy() { return nullptr; } };
template<class T, class F> T* CastChecked(F* P) { return static_cast<T*>(P); } template<class T, class F> T* Cast(F* P) { return dynamic_cast<T*>(P); }
struct UWorld;
#ifdef LT_STRICT
struct UStaticMesh; struct UMaterialInterface; struct USkeletalMesh;
#else
struct UStaticMesh {}; struct UMaterialInterface {}; struct USkeletalMesh { std::string Id; };
#endif
struct FTick { int TickGroup = 0; bool bCanEverTick = false; void AddPrerequisite(AActor*, FTick&) {} };
struct USceneComponent { virtual ~USceneComponent() {} FTick PrimaryComponentTick; FQuat Q; FVector P, S = FVector(1, 1, 1); bool bSeen = true; void SetupAttachment(USceneComponent*) {} void DestroyComponent(bool = false) {} void RegisterComponent() {} void SetUsingAbsoluteLocation(bool) {} void SetUsingAbsoluteRotation(bool) {} void SetUsingAbsoluteScale(bool) {} void SetRelativeLocation(const FVector&) {} void SetRelativeRotation(const FRotator&) {} void SetRelativeRotation(const FQuat&) {} void SetWorldLocation(const FVector&) {} void SetWorldRotation(const FRotator&) {} void SetWorldRotation(const FQuat&) {} void SetWorldLocationAndRotation(const FVector&, const FRotator&) {} void SetWorldLocationAndRotation(const FVector&, const FQuat&) {} void SetWorldScale3D(const FVector&) {} void SetWorldTransform(const FTransform&) {} FVector GetComponentLocation() const { return P; } FQuat GetComponentQuat() const { return Q; } void UpdateBounds() {} void SetVisibility(bool b, bool = false) { bSeen = b; } bool IsVisible() const { return bSeen; } void SetRelativeScale3D(const FVector& V) { S = V; } void SetRelativeLocationAndRotation(const FVector& V, const FQuat& R) { P = V; Q = R; } };
struct UPrimitiveComponent : USceneComponent
{
	bool bAffectDynamicIndirectLighting = true; float BoundsScale = 1; void SetCollisionEnabled(ECollisionEnabled) {} void SetGenerateOverlapEvents(bool) {} void SetCustomPrimitiveDataFloat(int32 I, float V) { D[I] = V; } void SetLightingChannels(bool, bool, bool) {} bool bVisibleInRayTracing = true; void SetCustomPrimitiveDataVector3(int32, const FVector&) {} void SetCustomPrimitiveDataVector4(int32, const FVector4&) {}
	void SetMaterial(int32, UMaterialInterface*) {} void SetCastShadow(bool) {} float D[40] = {};
};
struct UMeshComponent : UPrimitiveComponent { void SetOverlayMaterialMaxDrawDistance(float) {} };
struct UStaticMeshComponent : UMeshComponent { bool SetStaticMesh(UStaticMesh*) { return true; } UStaticMesh* GetStaticMesh() const { return nullptr; } };
struct USkeletalMeshComponent : UMeshComponent
{
	EVisibilityBasedAnimTickOption VisibilityBasedAnimTickOption; UAnimInstance* I = nullptr; USkeletalMesh* M = nullptr; UAnimInstance* GetAnimInstance() const { return I; } void SetAnimInstanceClass(std::function<UAnimInstance*()> F) { I = F(); I->Proxy = I->CreateAnimInstanceProxy(); }
	void SetSkeletalMeshAsset(USkeletalMesh* m) { M = m; } USkeletalMesh* GetSkeletalMeshAsset() const { return M; } void SetForcedLOD(int32) {} int32 GetBoneIndex(const FName&) const { return -1; } FTransform GetBoneTransform(const FName&) const { return {}; }
};
struct APlayerCameraManager { FVector GetCameraLocation() const { return {}; } void SetGameCameraCutThisFrame() {} };
#ifdef LT_STRICT
struct APlayerController; struct AWorldSettings; struct UGameViewportClient; struct UWorld { APlayerController* GetFirstPlayerController() const { return nullptr; } AWorldSettings* GetWorldSettings() const { return nullptr; } UGameViewportClient* GetGameViewport() const { return nullptr; } double GetRealTimeSeconds() const { return 0; } float GetDeltaSeconds() const { return 0; } template<class T> T* SpawnActor() { return nullptr; } };
#else
struct APlayerController { APlayerCameraManager* PlayerCameraManager = nullptr; }; struct UWorld { APlayerController* GetFirstPlayerController() { return nullptr; } };
#endif
struct AActor
{
	virtual ~AActor() {} virtual void BeginPlay() {} bool Destroy() { return true; } FTick PrimaryActorTick; USceneComponent* RootComponent = nullptr; FVector Loc; FQuat Rotn; bool bHid = false; UWorld* GetWorld() const { static UWorld W; return &W; } template<class T> T* CreateDefaultSubobject(const char*) { return new T(); }
	void SetActorLocationAndRotation(const FVector& V, const FQuat& R) { Loc = V; Rotn = R; } FVector GetActorLocation() const { return Loc; } void SetActorHiddenInGame(bool b) { bHid = b; }
};
template<class T> T* NewObject(void*) { return new T(); } struct FRotationMatrix { static FRotationMatrix MakeFromZX(const FVector&, const FVector&) { return {}; } static FRotationMatrix MakeFromXY(const FVector&, const FVector&) { return {}; } static FRotationMatrix MakeFromXZ(const FVector&, const FVector&) { return {}; } static FRotationMatrix MakeFromX(const FVector&) { return {}; } FQuat ToQuat() const { return {}; } FRotator Rotator() const { return {}; } };
template<class T> T* LoadObject(void*, const char* Path, void* = nullptr, int = 0);
