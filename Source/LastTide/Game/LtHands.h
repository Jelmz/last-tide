// You: the mouse and keys, the camera, the line to the server, and the match itself. Everything else on the island is told what to do
// from here, once a frame.
#pragma once
#include <memory>
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "LtLine.h"
#include "LtMenu.h"
#include "../Rules/LtReels.h"
#include "../Rules/LtWire.h"
#include "LtHands.generated.h"

class ACameraActor;
class ALtFighter;
class ALtFx;
class ALtMirror;
class SLtScreen;
class ULtNoise;
class UMaterialParameterCollection;
class UPointLightComponent;
class UStaticMeshComponent;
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
enum class ELtStage : uint8 { Menu, Lobby, Play };

UCLASS()
class ALtHands : public APlayerController
{
	GENERATED_BODY()
public:
	ALtHands();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;
	virtual void PlayerTick(float Dt) override;

	// ---- Where to go ----
	void ToMenu(const FString& Note = FString());
	void StartRoom(lt::Cls Kind);
	void StartBots(lt::Cls Kind);
	void Join(const FString& Mode, const FString& Code); // Mode: empty for anyone's match, "create" or "code"
	void Present(lt::Cls Kind, bool bNew); // a fighter steps up in the menu and shows a move
	void Quit();
	void Renew(); // hand over to the launcher, which fetches the newest build and starts it
	void Say(const std::string& Text) { Line.Say(Text); }
	void Sound(const TCHAR* Name, float Db);
	void Apply(); // the settings
	void Suit(double Raw);
	void Levels(); // the ones that change while you drag

	// ---- Read by the screen and the menu ----
	lt::Client Game;
	std::unique_ptr<lt::LocalGame> Local;
	ELtStage Stage = ELtStage::Menu;
	lt::Room Lobby; lt::Ending Last;
	FLtEye Eye; double Zoom = 1; // Zoom: how near the match is seen from, for films and tests
	double Now = 0, BannerA = 0, Veil = 1, Fps = 0, NextAt = 0, AgainAt = 0;
	bool bNet = false, bRoom = false, bFinished = false;
	int32 Hover = -1, AimAt = -1, Wins[2] = { 0, 0 }, Goal = 5, Round = 1; // Wins: yours first
	lt::Cls Mine = lt::Cls::Mill;
	FString Banner;
	TArray<FLtNumber> Numbers; TArray<FLtNote> Feed; FLtTally Tally; FLtPulse Pulse[5]; TMap<int32, FVector2D> Soft;
	FVector2D Mouse = FVector2D::ZeroVector;
	double AimK = 0; // how far the water has parted for whoever you aim at (AimAt)
	FString Launcher, Herald; // where the launcher that started the game is, and where to ask for a newer build
	UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> Icons;
	TUniquePtr<FLtMenu> Menu;
	bool bFilm = false, bBare = false; // a film of the skills is being made, or a picture: no display over it
	bool Paged() const { return Stage != ELtStage::Play || Menu->Over != FLtMenu::EOver::None; } // the mouse belongs to a page, not to the fight

private:
	void Begin();
	void Clear();
	void StageUp(lt::Cls Kind);
	void Hear();
	void Finish(const lt::Ending& E);
	void Keys();
	void Play(float Dt, double Raw);
	void Happened(const lt::Event& E, const lt::Snapshot& S);
	void Frame(float Dt);
	void Idle(float Dt);
	void Flames();
	void Look(const FVector& At, const FVector& From);
	void Watching(float Dt); // the camera
	void Words(float Dt);
	void Pointers(); int32 Pointer = 0; // the drawn mouse pointers, and the size they were last made
	void Hold(); // who has the keyboard, and whether the cursor may leave
	FVector2D Ground(const FVector2D& S) const;
	int32 PickAt(const FVector2D& S) const;
	double Near(const FVector2D& S, double X, double Y, double H, double R) const;
	double Close(double X, double Y) const { return FMath::Max(0., 1 - FVector::Dist2D(FVector(X * 100, Y * 100, 0), Focus) / 2000); }

	UPROPERTY() TArray<TObjectPtr<ALtFighter>> Fighters; // in a match, or the one who stands in the menu
	UPROPERTY() TObjectPtr<ALtFx> Fx;
	UPROPERTY() TObjectPtr<ALtMirror> Mirror; double Sea = 106; // what the water shows, and how far from the middle the sea stands
	UPROPERTY() TObjectPtr<ULtNoise> Noise;
	UPROPERTY() TObjectPtr<ACameraActor> Cam;
	UPROPERTY() TObjectPtr<UPointLightComponent> Hero;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Sun; // the low one behind whoever stands in the menu
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps; void Warmth(); TArray<float> Lit; // every flame on the island, and how bright it burns when steady
	UPROPERTY() TObjectPtr<UMaterialParameterCollection> World;
	TSharedPtr<SLtScreen> Screen;
	FLtLine Line;
	FVector Focus = FVector::ZeroVector, Pan = FVector::ZeroVector;
	double Shake = 0, Shook = 0, ShakeT = 0, StageT = 0, SunAt = 0, Aside = 0, Chime = 0, TookTill = 0, Acc = 0, Wall = 0;
	int32 Watch = 0, Drawn = 0, Windowed = -1, Held = -1;
	FString Took;
	std::array<double, 5> Cds{};

	// ---- Filming the skills for the main menu, in LtFilm.cpp ----
	void FilmBegin(const FString& Which); void Filming(); void FilmLens(); void Caught(int32 W, int32 H, const TArray<FColor>& Px); void Cut();
	lt::Director Act; TArray<lt::Reel> ToFilm; bool bRehearsed = false; TArray<TArray<FColor>> Strip; int32 Rolled = 0; bool bRolling = false;

	// ---- Played-out tests, in LtTests.cpp ----
	void TestBegin();
	void Test(float Dt);
	void Script(float Dt); // -ltplay=mill -ltout=folder -ltshots=3.2,3.4: every skill at the dummy
	void Steps(float Dt); // -ltdo=file: goes through the pages and online matches, one line at a time
	void Fight(float Dt);
	void Shoot(const FString& Name) const;
	void Hand(const FVector2D& To); void Finger(const FKey& K, bool bDown); // the mouse and keys of a test
	bool bScript = false, bReal = false, bPress = false, bGrip = false; FKey Lift; double From = 0, Spent = 0; int32 Frames = 0, Jumps = 0; double Dealt[5] = {}; int32 Turn = -1; FString Out;
	TArray<double> Shots, Left; TArray<lt::Cls> Queue;
	double Gpu = 0, Cpu = 0, Pace = 0, Real = 0, Slow = 0, WorstGap = 0; int32 Seen = 0; FVector2D LastPos = FVector2D::ZeroVector;
	TArray<FVector2D> Posed; // several fighters on the menu's stage, for a picture: how far to the right and how far back each one is
	TArray<FString> Do; int32 DoAt = 0; double DoFrom = -1, FightAt = 0; bool bFighting = false; int32 Heard = 0, Steps_ = 0, Fixes = 0, BigFixes = 0; double WorstFix = 0; double MeasGpu = 0, MeasCpu = 0, MeasWall = 0, MeasWorst = 0; int32 MeasN = 0; double Leapt[8] = { -9, -9, -9, -9, -9, -9, -9, -9 };
};

UCLASS()
class ALtMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	ALtMode();
};
