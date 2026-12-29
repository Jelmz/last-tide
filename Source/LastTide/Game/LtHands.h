// You: the mouse and keys, the camera, and the match itself. Everything else on the island is told what to do from here, once a frame.
#pragma once
#include <memory>
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "../Rules/LtClient.h"
#include "LtHands.generated.h"

class ACameraActor;
class ALtFighter;
class ALtFx;
class SLtScreen;
class ULtNoise;
class UMaterialParameterCollection;
class UPointLightComponent;
class UTexture2D;

// Where the camera is this very frame, for going between the screen and the ground. Screen places are in a picture 1080 high.
struct FLtEye
{
	FVector P = FVector::ZeroVector, F = FVector::ForwardVector, R = FVector::RightVector, U = FVector::UpVector; double Tan = .2679, Wide = 1920;
	FVector2D Screen(const FVector& W) const { const FVector D = W - P; const double Z = FMath::Max(1., D | F); return FVector2D(Wide / 2 + (D | R) / Z / Tan * 540, 540 - (D | U) / Z / Tan * 540); }
	FVector Ray(const FVector2D& S) const { return (F + R * ((S.X - Wide / 2) / 540 * Tan) + U * ((540 - S.Y) / 540 * Tan)).GetSafeNormal(); }
};
struct FLtNumber { double T, D; FVector W; FString V; double Size; FLinearColor C; double Off; };
struct FLtNote { double T; FString M; FLinearColor C; double Y = 330; };
struct FLtTally { double From = 0, Last = -99, Sum = 0, Best = 0; int32 N = 0; };
struct FLtPulse { double T = -9, For = .16; FLinearColor C = FLinearColor::White; };

UCLASS()
class ALtHands : public APlayerController
{
	GENERATED_BODY()
public:
	ALtHands();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;
	virtual void PlayerTick(float Dt) override;

	void StartRoom(lt::Cls Kind);
	void StartBots(lt::Cls Kind);
	// ---- Read by the screen ----
	lt::Client Game;
	std::unique_ptr<lt::LocalGame> Local;
	FLtEye Eye;
	double Now = 0, BannerA = 0, Veil = 1, Fps = 0;
	bool bRoom = true, bMenu = false, bFps = false;
	int32 Hover = -1, Wins[2] = { 0, 0 };
	lt::Cls Mine = lt::Cls::Mill;
	FString Banner;
	TArray<FLtNumber> Numbers; TArray<FLtNote> Feed; FLtTally Tally; FLtPulse Pulse[5]; TMap<int32, FVector2D> Soft;
	FVector2D Mouse = FVector2D::ZeroVector;
	UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> Icons;
	static TArray<FString> MenuItems();
	static FBox2D MenuSpot(int32 I, double Wide);

private:
	void Begin();
	void Keys();
	void MenuPick(int32 I);
	bool MenuClick(); // whatever is under the mouse
	void Happened(const lt::Event& E, const lt::Snapshot& S);
	void Frame(float Dt);
	void Watching(float Dt); // the camera
	void Words(float Dt);
	FVector2D Ground(const FVector2D& S) const;
	int32 PickAt(const FVector2D& S) const;
	double Near(const FVector2D& S, double X, double Y, double H, double R) const;
	double Close(double X, double Y) const { return FMath::Max(0., 1 - FVector::Dist2D(FVector(X * 100, Y * 100, 0), Focus) / 2000); }
	void Script(float Dt);

	UPROPERTY() TArray<TObjectPtr<ALtFighter>> Fighters;
	UPROPERTY() TObjectPtr<ALtFx> Fx;
	UPROPERTY() TObjectPtr<ULtNoise> Noise;
	UPROPERTY() TObjectPtr<ACameraActor> Cam;
	UPROPERTY() TObjectPtr<UPointLightComponent> Hero;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps; TArray<float> Lit; // every flame on the island, and how bright it burns when steady
	UPROPERTY() TObjectPtr<UMaterialParameterCollection> World;
	TSharedPtr<SLtScreen> Screen;
	FVector Focus = FVector::ZeroVector, Pan = FVector::ZeroVector;
	double Shake = 0, ShakeT = 0;
	int32 Watch = 0;
	bool bDown = false; // Shift was held when the run button went down
	std::array<double, 5> Cds{};
	// ---- A played-out test: -ltplay=mill -ltout=folder -ltshots=3.2,3.4 ----
	bool bScript = false, bAimSet = false; FVector2D AimAt = FVector2D::ZeroVector; TArray<double> Shots, Left; TArray<lt::Cls> Cast_; double From = 0, Gpu = 0, Cpu = 0, Draw_ = 0, Real = 0, Slow = 0; int32 Seen = 0, Drawn = 0; FString Out; double Dealt[5] = {}; int32 Jumps = 0; int32 Stage = -1; double WorstGap = 0; FVector2D LastPos = FVector2D::ZeroVector; double Spent = 0; int32 Frames = 0;
};

UCLASS()
class ALtMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ALtMode();
};
