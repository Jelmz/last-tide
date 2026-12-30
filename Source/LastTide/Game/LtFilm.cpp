// Films the skills for the main menu, by the game's own rules, in the practice room: LastTide.uproject /Game/Maps/... -game -ltfilm=all
// -UseFixedTimeStep -FPS=30 -RenderOffscreen -windowed -ResX=1280 -ResY=720 -ForceRes. Or -ltfilm=mill_whirl,sea_levi. Run it again when a skill's look
// changes. The films land in Content/Clips, and a sheet of pictures from each in Saved/Film to look over.
#include "LtHands.h"
#include "LtReel.h"
#include "Engine/GameViewportClient.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "ShaderCompiler.h"
#include "UnrealClient.h"
#pragma warning(disable : 4305 4244) // numbers are worked out in double and handed over in float

using namespace lt;
namespace
{
	constexpr int32 Lead = 75, Melt = 7; // pictures before the camera rolls, while light and shadow settle, and how many the end shares with the beginning
	FString Title(const Reel& R) { return FString(ANSI_TO_TCHAR(ClsIds[int(R.C)])) + TEXT("_") + ANSI_TO_TCHAR(SkillIds[int(R.S)]); }
	TArray64<uint8> Pack(const TArray<FColor>& Px, int32 W, int32 H, int32 Quality)
	{
		static IImageWrapperModule& Wrap = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper")); const TSharedPtr<IImageWrapper> Q = Wrap.CreateImageWrapper(EImageFormat::JPEG);
		if (!Q || !Q->SetRaw(Px.GetData(), int64(Px.Num()) * 4, W, H, ERGBFormat::BGRA, 8)) return TArray64<uint8>(); return Q->GetCompressed(Quality);
	}
}
void ALtHands::FilmBegin(const FString& Which)
{
	TArray<FString> Want; Which.ParseIntoArray(Want, TEXT(",")); for (const Reel& R : Reels()) if (Which == TEXT("all") || Want.Contains(Title(R))) ToFilm.Add(R);
	bScript = bFilm = true; Zoom = .6; UGameViewportClient::OnScreenshotCaptured().AddUObject(this, &ALtHands::Caught); UE_LOG(LogTemp, Display, TEXT("LT filming %d skills"), ToFilm.Num());
}
// Once a frame, before the match moves on.
void ALtHands::Filming()
{
	if (ToFilm.IsEmpty()) return; const Reel& R = ToFilm[0];
	if (!bRolling) { bRolling = true; Rolled = -Lead; Strip.Reset(); StartRoom(R.C); Act.Open(R, *Local->Game, Game); return; }
	if (++Rolled < 0) return; const int32 All = FMath::RoundToInt32(R.Secs * FLtReel::Rate); Act.Tick(double(Rolled) / FLtReel::Rate, Game);
	if (Rolled < All) FScreenshotRequest::RequestScreenshot(false); else if (Rolled > All) Cut(); // the last picture comes back at the end of its own frame
}
void ALtHands::Caught(int32 W, int32 H, const TArray<FColor>& Px)
{
	const int32 K = FMath::Max(1, W / FLtReel::W); if (W != FLtReel::W * K || H != FLtReel::H * K) { UE_LOG(LogTemp, Error, TEXT("LT FAILED: a film needs a window of %d by %d times something, not %d by %d"), FLtReel::W, FLtReel::H, W, H); ToFilm.Reset(); Quit(); return; }
	TArray<FColor>& S = Strip.AddDefaulted_GetRef(); S.SetNumUninitialized(FLtReel::W * FLtReel::H);
	for (int32 Y = 0; Y < FLtReel::H; Y++) for (int32 X = 0; X < FLtReel::W; X++)
	{
		int32 R = 0, G = 0, B = 0; for (int32 J = 0; J < K; J++) for (int32 I = 0; I < K; I++) { const FColor& C = Px[(Y * K + J) * W + X * K + I]; R += C.R; G += C.G; B += C.B; } const int32 N = K * K, Half = N / 2; S[Y * FLtReel::W + X] = FColor((R + Half) / N, (G + Half) / N, (B + Half) / N, 255);
	}
}
void ALtHands::Cut()
{
	if (!bRehearsed) // a run through first: what it needs is made ready while nobody keeps the pictures
	{
#if WITH_EDITOR
		if (GShaderCompilingManager) GShaderCompilingManager->FinishAllCompilation();
#endif
		bRehearsed = true; bRolling = false; return;
	}
	bRehearsed = false; const FString Name = Title(ToFilm[0]); const int32 N = Strip.Num() - Melt, Want = FMath::RoundToInt32(ToFilm[0].Secs * FLtReel::Rate); TArray<TArray64<uint8>> Film; int64 Size = 0;
	if (Strip.Num() != Want) UE_LOG(LogTemp, Error, TEXT("LT FAILED: %s has %d pictures, not %d"), *Name, Strip.Num(), Want);
	for (int32 I = 0; I < N; I++)
	{
		if (I < Melt) { TArray<FColor>& A = Strip[I]; const TArray<FColor>& B = Strip[N + I]; const int32 K = (I + 1) * 256 / (Melt + 1); const auto Mix = [K](uint8 P, uint8 Q) { return uint8((P * (256 - K) + Q * K) >> 8); }; for (int32 Q = 0; Q < A.Num(); Q++) A[Q] = FColor(Mix(B[Q].R, A[Q].R), Mix(B[Q].G, A[Q].G), Mix(B[Q].B, A[Q].B), 255); } // the end melts into the beginning
		Size += Film.Add_GetRef(Pack(Strip[I], FLtReel::W, FLtReel::H, 88)).Num();
	}
	FString Moment, MoA, MoB; if (FParse::Value(FCommandLine::Get(), TEXT("ltmoment="), Moment, false) && Moment.Split(TEXT(","), &MoA, &MoB) && N > 0)
	{
		constexpr int32 Sw = FLtReel::W, Sh = FLtReel::H; const int32 A = FMath::RoundToInt32(FCString::Atod(*MoA) * FLtReel::Rate), B = FMath::RoundToInt32(FCString::Atod(*MoB) * FLtReel::Rate); TArray<FColor> Sheet; Sheet.SetNumZeroed(Sw * 4 * Sh * 4);
		for (int32 I = 0; I < 16; I++) { const TArray<FColor>& S = Strip[FMath::Clamp(A + I * (B - A) / 15, 0, N - 1)]; for (int32 Y = 0; Y < Sh; Y++) FMemory::Memcpy(&Sheet[((I >> 2) * Sh + Y) * Sw * 4 + (I & 3) * Sw], &S[Y * Sw], Sw * sizeof(FColor)); }
		FFileHelper::SaveArrayToFile(Pack(Sheet, Sw * 4, Sh * 4, 90), *(FPaths::ProjectSavedDir() / TEXT("Film") / TEXT("moment_") + Name + TEXT(".jpg"))); UE_LOG(LogTemp, Display, TEXT("LT moment of %s"), *Name);
		ToFilm.RemoveAt(0); bRolling = false; if (ToFilm.IsEmpty()) Quit(); return;
	}
	const bool bOk = N > 0 && FLtReel::Save(Name, Film);
	if (N > 0) // eight moments of it, to look over
	{
		constexpr int32 Sw = FLtReel::W / 2, Sh = FLtReel::H / 2; TArray<FColor> Sheet; Sheet.SetNumZeroed(Sw * 4 * Sh * 2); for (int32 I = 0; I < 8; I++) { const TArray<FColor>& S = Strip[I * N / 8]; for (int32 Y = 0; Y < Sh; Y++) for (int32 X = 0; X < Sw; X++) Sheet[((I >> 2) * Sh + Y) * Sw * 4 + (I & 3) * Sw + X] = S[Y * 2 * FLtReel::W + X * 2]; }
		const TArray64<uint8> J = Pack(Sheet, Sw * 4, Sh * 2, 92); FFileHelper::SaveArrayToFile(J, *(FPaths::ProjectSavedDir() / TEXT("Film") / TEXT("clip_") + Name + TEXT(".jpg")));
	}
	UE_LOG(LogTemp, Display, TEXT("LT film %s: %d pictures, %lld KB, %s"), *Name, N, Size / 1024, bOk ? TEXT("saved") : TEXT("NOT SAVED")); ToFilm.RemoveAt(0); bRolling = false; if (ToFilm.IsEmpty()) { UE_LOG(LogTemp, Display, TEXT("LT all films done")); Quit(); }
}
