// Just enough of Unreal's shape for a compiler to read the whole game without it: names, arguments and types, and nothing that works.
#pragma once
#define LT_STRICT 1
#include "../../screens/inc/CoreMinimal.h"
struct UObject { virtual ~UObject() {} FString GetName() const { return {}; } template<class T> static T* Any() { return nullptr; } };
#include "../../bodies/inc/Stage.h"
struct UStaticMesh : UObject {}; struct UMaterialInterface : UObject {}; struct USkeletalMesh : UObject {}; struct AWorldSettings : AActor {}; struct FUpdateTextureRegion2D;
enum EPixelFormat { PF_B8G8R8A8 }; struct UTexture2D : UObject { bool SRGB = false, NeverStream = false; std::string Id; static UTexture2D* CreateTransient(int32, int32, EPixelFormat) { return nullptr; } void UpdateResource() {} void UpdateTextureRegions(int32, uint32, const FUpdateTextureRegion2D*, uint32, uint32, uint8*, std::function<void(uint8*, const FUpdateTextureRegion2D*)>) {} };
#include "../../screens/inc/slate.h"
#include "../../screens/inc/InputCoreTypes.h"
template<class T, class F> T* Cast(const TObjectPtr<F>& P) { return Cast<T>(P.Get()); }
typedef int8_t int8; typedef char ANSICHAR;
#define UE_SMALL_NUMBER 1e-8
#undef UE_LOG
enum { LogTemp }; namespace LtLevel { enum { Display, Warning, Error, Log }; }
__attribute__((format(printf, 3, 4))) void LtLogged(int, int, const char*, ...); __attribute__((format(printf, 1, 2))) FString LtPrintf(const char*, ...);
#define UE_LOG(Cat, Level, Text, ...) LtLogged(Cat, LtLevel::Level, Text, ##__VA_ARGS__)
#define ANSI_TO_TCHAR(x) static_cast<const char*>(x)
#define TCHAR_TO_UTF8(x) static_cast<const char*>(x)
#undef UTF8_TO_TCHAR
#define UTF8_TO_TCHAR(x) static_cast<const char*>(x)
struct FTCHARToUTF8 { explicit FTCHARToUTF8(const char*) {} const char* Get() const { return ""; } int32 Length() const { return 0; } };
#define SAssignNew(V, T, ...) V = std::make_shared<T>(); V->Construct(typename T::FArguments(), __VA_ARGS__)
template<class S> struct TEvent; template<class... A> struct TEvent<void(A...)> { template<class F> requires std::is_invocable_v<F, A...> void AddLambda(F) {} template<class F> requires std::is_invocable_v<F, A...> void BindLambda(F) {} template<class O, class C> requires std::is_invocable_v<void (C::*)(A...), O*, A...> void AddUObject(O*, void (C::*)(A...)) {} };
template<class T> struct TArray64 : TArray<T> { using TArray<T>::TArray; int64 Num() const { return int64(this->size()); } };
struct FIntPoint { int32 X = 0, Y = 0; FIntPoint() {} FIntPoint(int32 x, int32 y) : X(x), Y(y) {} };
struct FVector3f { float X = 0, Y = 0, Z = 0; FVector3f() {} explicit FVector3f(const FVector& v) : X(v.X), Y(v.Y), Z(v.Z) {} FVector3f(float x, float y, float z) : X(x), Y(y), Z(z) {} FVector3f operator+(FVector3f o) const { return { X + o.X, Y + o.Y, Z + o.Z }; } FVector3f operator-(FVector3f o) const { return { X - o.X, Y - o.Y, Z - o.Z }; } FVector3f operator*(float k) const { return { X * k, Y * k, Z * k }; } };
template<class... T> struct TTuple : std::tuple<T...> { using std::tuple<T...>::tuple; template<int I> const auto& Get() const { return std::get<I>(*this); } template<int I> auto& Get() { return std::get<I>(*this); } };
template<class... T> TTuple<T...> MakeTuple(T... a) { return TTuple<T...>(a...); }
struct FProcHandle { bool IsValid() const { return false; } };
struct FPlatformProcess { static FProcHandle CreateProc(const TCHAR* Url, const TCHAR* Parms, bool bLaunchDetached, bool bLaunchHidden, bool bLaunchReallyHidden, uint32* OutProcessID, int32 PriorityModifier, const TCHAR* OptionalWorkingDirectory, void* PipeWriteChild, void* PipeReadChild = nullptr) { return {}; } };
struct FDateTime { static FDateTime UtcNow() { return {}; } int64 ToUnixTimestamp() const { return 0; } };
struct FPlatformTime { static double Seconds() { return 0; } static uint64 Cycles64() { return 0; } static double ToMilliseconds64(uint64) { return 0; } static uint32 Cycles() { return 0; } static float ToMilliseconds(uint32) { return 0; } };
struct FPlatformMisc { static FString GetEnvironmentVariable(const char*) { return {}; } }; struct FChar { static bool IsAlnum(char) { return false; } static bool IsDigit(char) { return false; } static bool IsAlpha(char) { return false; } static char ToUpper(char c) { return c; } };
enum class EGuidFormats { Digits }; struct FGuid { static FGuid NewGuid() { return {}; } FString ToString(EGuidFormats) const { return {}; } };
struct FMemory { static void* Memcpy(void*, const void*, size_t) { return nullptr; } };
struct FCommandLine { static const char* Get() { return ""; } }; struct FCString { static double Atod(const char*) { return 0; } static float Atof(const char*) { return 0; } static int32 Atoi(const char*) { return 0; } };
struct FParse { static bool Value(const char*, const char*, FString&, bool = true) { return false; } static bool Value(const char*, const char*, float&) { return false; } static bool Value(const char*, const char*, int32&) { return false; } static bool Param(const char*, const char*) { return false; } };
enum { FILEREAD_Silent = 1 }; enum { FILEWRITE_Append = 8 };
#define LINE_TERMINATOR TEXT("\n")
struct IFileManager { static IFileManager& Get() { static IFileManager M; return M; } bool Delete(const char*, bool = false, bool = false, bool = false) { return true; } };
struct FFileHelper { enum class EEncodingOptions { AutoDetect, ForceUTF8WithoutBOM }; static bool SaveStringToFile(const FString&, const char*, EEncodingOptions = EEncodingOptions::AutoDetect, IFileManager* = nullptr, uint32 = 0) { return true; } static bool LoadFileToArray(TArray<uint8>&, const char*, uint32 = 0) { return false; } static bool SaveArrayToFile(const TArray<uint8>&, const char*) { return false; } static bool SaveArrayToFile(const TArray64<uint8>&, const char*) { return false; } static bool LoadFileToString(FString&, const char*) { return false; } static bool SaveStringToFile(const FString&, const char*) { return false; } static bool LoadFileToStringArray(TArray<FString>&, const char*) { return false; } static bool SaveStringArrayToFile(const TArray<FString>&, const char*, EEncodingOptions = EEncodingOptions::AutoDetect) { return false; } };
enum { ECVF_SetByConsole = 1 }; struct IConsoleVariable { void Set(const char*, int) {} void Set(float, int) {} void Set(int32, int) {} float GetFloat() const { return 0; } int32 GetInt() const { return 0; } }; struct IConsoleManager { static IConsoleManager& Get() { static IConsoleManager M; return M; } IConsoleVariable* FindConsoleVariable(const char*) { return nullptr; } };
inline bool IsRunningCommandlet() { return false; }
struct FModuleManager { template<class T> static T& LoadModuleChecked(const char*) { static T* P = nullptr; return *P; } };
// ---- The line ----
struct IHttpResponse { int32 GetResponseCode() const { return 0; } FString GetContentAsString() const { return {}; } const TArray<uint8>& GetContent() const { static TArray<uint8> A; return A; } }; struct IHttpRequest; using FHttpRequestRef = TSharedRef<IHttpRequest>; using FHttpRequestPtr = TSharedPtr<IHttpRequest>; using FHttpResponsePtr = TSharedPtr<IHttpResponse>;
struct IHttpRequest { TEvent<void(FHttpRequestPtr, FHttpResponsePtr, bool)> E; auto& OnProcessRequestComplete() { return E; } void SetURL(const FString&) {} void SetVerb(const FString&) {} void SetTimeout(float) {} void SetActivityTimeout(float) {} void SetHeader(const FString&, const FString&) {} bool ProcessRequest() { return false; } };
struct FHttpModule { static FHttpModule& Get() { static FHttpModule M; return M; } FHttpRequestRef CreateRequest() { return MakeShared<IHttpRequest>(); } };
struct IWebSocket { TEvent<void()> A; TEvent<void(const FString&)> B; TEvent<void(int32, const FString&, bool)> C; auto& OnConnected() { return A; } auto& OnMessage() { return B; } auto& OnConnectionError() { return B; } auto& OnClosed() { return C; } void Connect() {} void Close(int32 = 1000, const FString& = FString()) {} bool IsConnected() { return false; } void Send(const FString&) {} };
struct FWebSocketsModule { TSharedRef<IWebSocket> CreateWebSocket(const FString&, const FString&) { return MakeShared<IWebSocket>(); } };
// ---- Pictures ----
enum class EImageFormat { JPEG, PNG }; enum class ERGBFormat { BGRA, RGBA };
struct IImageWrapper { bool SetCompressed(const void*, int64) { return false; } int64 GetWidth() const { return 0; } int64 GetHeight() const { return 0; } bool GetRaw(ERGBFormat, int32, TArray64<uint8>&) { return false; } bool SetRaw(const void*, int64, int32, int32, ERGBFormat, int32) { return false; } TArray64<uint8> GetCompressed(int32 = 0) { return {}; } };
struct IImageWrapperModule { TSharedPtr<IImageWrapper> CreateImageWrapper(EImageFormat) { return nullptr; } };
struct FUpdateTextureRegion2D { FUpdateTextureRegion2D(uint32, uint32, int32, int32, uint32, uint32) {} };
struct UTextureRenderTarget2D : UObject { int32 SizeX = 0, SizeY = 0; void ResizeTarget(uint32, uint32) {} };
struct FScreenshotRequest { static void RequestScreenshot(const FString&, bool, bool) {} static void RequestScreenshot(bool) {} };
// ---- Things in the world ----
enum class EComponentMobility { Movable }; struct UMaterialParameterCollection : UObject {};
enum class ELightUnits { Unitless, Candelas, Lumens }; struct ULightComponent : USceneComponent { void SetLightingChannels(bool, bool, bool) {} void SetIntensityUnits(ELightUnits) {} float Intensity = 0, VolumetricScatteringIntensity = 0; FColor LightColor; void SetIntensity(float) {} void SetLightColor(FLinearColor) {} void SetCastShadows(bool) {} void SetMobility(EComponentMobility) {} };
struct UPointLightComponent : ULightComponent { bool bUseInverseSquaredFalloff = true; ELightUnits IntensityUnits; float LightFalloffExponent = 0, AttenuationRadius = 0; void SetSourceRadius(float) {} void SetAttenuationRadius(float) {} };
struct FEngineShowFlags { void SetDynamicShadows(bool) {} void SetContactShadows(bool) {} void SetLumenGlobalIllumination(bool) {} void SetLumenReflections(bool) {} void SetGlobalIllumination(bool) {} void SetAmbientOcclusion(bool) {} void SetDistanceFieldAO(bool) {} void SetScreenSpaceReflections(bool) {} void SetReflectionEnvironment(bool) {} void SetFog(bool) {} void SetVolumetricFog(bool) {} void SetAtmosphere(bool) {} void SetAntiAliasing(bool) {} void SetTemporalAA(bool) {} void SetMotionBlur(bool) {} void SetBloom(bool) {} void SetEyeAdaptation(bool) {} void SetDepthOfField(bool) {} void SetDecals(bool) {} };
enum ESceneCaptureSource { SCS_SceneColorSceneDepth }; struct USceneCaptureComponent2D : USceneComponent { bool bCaptureEveryFrame = true, bCaptureOnMovement = true, bAlwaysPersistRenderingState = false; ESceneCaptureSource CaptureSource; float PostProcessBlendWeight = 0, FOVAngle = 90; FEngineShowFlags ShowFlags; UTextureRenderTarget2D* TextureTarget = nullptr; void HideComponent(UPrimitiveComponent*) {} void CaptureSceneDeferred() {} };
struct FPostProcessSettings { bool bOverride_AutoExposureBias = false, bOverride_BloomIntensity = false; float AutoExposureBias = 0, BloomIntensity = 0; }; enum class EAspectRatioAxisConstraint { AspectRatio_MaintainXFOV, AspectRatio_MaintainYFOV }; using enum EAspectRatioAxisConstraint;
struct UCameraComponent : USceneComponent { bool bConstrainAspectRatio = true, bOverrideAspectRatioAxisConstraint = false; FPostProcessSettings PostProcessSettings; void SetAspectRatioAxisConstraint(EAspectRatioAxisConstraint) {} void SetAspectRatio(float) {} void SetFieldOfView(float) {} };
struct ACameraActor : AActor { UCameraComponent* GetCameraComponent() const { return nullptr; } }; struct AExponentialHeightFog : AActor {}; struct APointLight : AActor { ULightComponent* GetLightComponent() const { return nullptr; } };
template<class T> struct TActorIterator { explicit TActorIterator(UWorld*) {} explicit operator bool() const { return false; } void operator++() {} T* operator*() const { return nullptr; } T* operator->() const { return nullptr; } };
template<class T> struct TInlineComponentArray : TArray<T> { explicit TInlineComponentArray(const AActor*) {} };
struct UKismetMaterialLibrary { static void SetScalarParameterValue(void*, UMaterialParameterCollection*, FName, float) {} static void SetVectorParameterValue(void*, UMaterialParameterCollection*, FName, const FLinearColor&) {} };
struct FProcMeshTangent { FProcMeshTangent() {} FProcMeshTangent(FVector, bool) {} FProcMeshTangent(float, float, float) {} }; struct UProceduralMeshComponent : UPrimitiveComponent { bool bUseAsyncCooking = false; typedef const TArray<FVector>& V3; typedef const TArray<FVector2D>& V2; void CreateMeshSection(int32, V3, const TArray<int32>&, V3, V2, V2, V2, V2, const TArray<FColor>&, const TArray<FProcMeshTangent>&, bool) {} void UpdateMeshSection(int32, V3, V3, V2, V2, V2, V2, const TArray<FColor>&, const TArray<FProcMeshTangent>&) {} void ClearMeshSection(int32) {} void ClearAllMeshSections() {} };
// ---- Sound ----
struct USoundBase : UObject {}; struct FSoundAttenuationSettings { bool bAttenuate = true, bSpatialize = true; }; struct USoundAttenuation : UObject { FSoundAttenuationSettings Attenuation; };
struct UAudioComponent : USceneComponent { USoundAttenuation* AttenuationSettings = nullptr; bool bAutoDestroy = false, bAutoActivate = false; void SetSound(USoundBase*) {} void SetPitchMultiplier(float) {} void RegisterComponentWithWorld(UWorld*) {} bool IsPlaying() const { return false; } void Play(float = 0) {} void Stop() {} void SetVolumeMultiplier(float) {} };
struct UGameplayStatics { static UAudioComponent* CreateSound2D(const void*, USoundBase*, float, float, float, void*, bool, bool) { return nullptr; } static void PlaySound2D(const void*, USoundBase*, float = 1) {} static void PlaySoundAtLocation(const void*, USoundBase*, FVector, FRotator, float, float, float, USoundAttenuation*) {} };
// ---- You ----
namespace EMouseCursor { enum Type { Default, Hand, Crosshairs, GrabHandClosed, TextEditBeam }; } namespace EEndPlayReason { enum Type { Quit }; } enum class EMouseCaptureMode { NoCapture }; enum class EMouseLockMode { LockAlways, DoNotLock }; enum ETickingGroup { TG_PrePhysics }; namespace EWindowMode { enum Type { Fullscreen, WindowedFullscreen, Windowed }; }
struct FViewport; struct UGameViewportClient { void AddViewportWidgetContent(TSharedRef<class SWidget>, int32) {} void RemoveViewportWidgetContent(TSharedRef<class SWidget>) {} void SetMouseCaptureMode(EMouseCaptureMode) {} void SetHideCursorDuringCapture(bool) {} void GetViewportSize(FVector2D&) const {} bool SetHardwareCursor(EMouseCursor::Type, FName, FVector2D) { return false; } static auto& OnScreenshotCaptured() { static TEvent<void(int32, int32, const TArray<FColor>&)> C; return C; } };
struct UGameUserSettings { FIntPoint GetDesktopResolution() const { return {}; } void SetFullscreenMode(EWindowMode::Type) {} void SetScreenResolution(FIntPoint) {} void ApplyResolutionSettings(bool) {} void SaveSettings() {} }; struct UEngine { UGameUserSettings* GetGameUserSettings() { return nullptr; } void ForceGarbageCollection(bool = false) {} }; inline UEngine* GEngine = nullptr;
struct FInputModeGameAndUI { void SetLockMouseToViewportBehavior(EMouseLockMode) {} void SetHideCursorDuringCapture(bool) {} };
struct FModifierKeysState {}; struct FPointerEvent { FPointerEvent(uint32, const FVector2D&, const FVector2D&, const TSet<FKey>&, FKey, float, const FModifierKeysState&) {} };
struct FCharacterEvent { FCharacterEvent(char, const FModifierKeysState&, uint32, bool) {} char GetCharacter() const { return 0; } }; struct FKeyEvent { FKeyEvent(FKey, const FModifierKeysState&, uint32, bool, uint32, uint32) {} FKey GetKey() const { return {}; } bool IsShiftDown() const { return false; } bool IsControlDown() const { return false; } };
struct FReply { static FReply Handled() { return {}; } static FReply Unhandled() { return {}; } }; enum class EVisibility { HitTestInvisible, Visible, Collapsed };
class SWidget { public: virtual ~SWidget() {} void SetVisibility(EVisibility) {} bool HasKeyboardFocus() const { return false; } const FGeometry& GetCachedGeometry() const { static FGeometry G; return G; } virtual int32 OnPaint(const FPaintArgs&, const FGeometry&, const FSlateRect&, FSlateWindowElementList&, int32, const FWidgetStyle&, bool) const = 0; virtual FVector2D ComputeDesiredSize(float) const = 0; virtual bool SupportsKeyboardFocus() const { return false; } virtual FReply OnKeyChar(const FGeometry&, const FCharacterEvent&) { return {}; } virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent&) { return {}; } }; class SLeafWidget : public SWidget {};
#define SLATE_BEGIN_ARGS(T) struct FArguments { FArguments()
#define SLATE_END_ARGS() };
struct FPlatformApplicationMisc { static void ClipboardPaste(FString&) {} static void ClipboardCopy(const char*) {} };
struct FHitResult; struct APlayerController : AActor
{
	APlayerCameraManager* PlayerCameraManager = nullptr; bool bShowMouseCursor = false, bAutoManageActiveCameraTarget = true; EMouseCursor::Type CurrentMouseCursor; virtual void EndPlay(const EEndPlayReason::Type) {} virtual void PlayerTick(float) {} void SetViewTarget(AActor*) {} FString ConsoleCommand(const FString&, bool = true) { return {}; } void SetInputMode(const FInputModeGameAndUI&) {} void GetViewportSize(int32&, int32&) const {} bool GetMousePosition(double&, double&) const { return false; }
	bool WasInputKeyJustPressed(FKey) const { return false; } bool WasInputKeyJustReleased(FKey) const { return false; } bool IsInputKeyDown(FKey) const { return false; } bool ProjectWorldLocationToScreen(FVector, FVector2D&, bool = false) const { return false; } static void* StaticClass() { return nullptr; }
};
struct AGameModeBase : AActor { void *PlayerControllerClass, *DefaultPawnClass, *SpectatorClass, *HUDClass; };
inline uint32 GGameThreadTime, GRenderThreadTime, GRHIThreadTime; inline uint32 RHIGetGPUFrameCycles(uint32 = 0) { return 0; }
