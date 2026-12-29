#include "LtReel.h"
#include "Engine/Texture2D.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"

// A film: "LTR1", how many pictures, then for each its length and its JPEG.
static constexpr int32 Mark = 0x3152544c;

FString FLtReel::Folder() { return FPaths::ProjectContentDir() / TEXT("Clips"); }
bool FLtReel::Open(const FString& Name)
{
	Now = Name; At = -1; From.Reset(); Data.Reset(); if (!FFileHelper::LoadFileToArray(Data, *(Folder() / Name + TEXT(".reel")), FILEREAD_Silent)) return false;
	const auto Read = [this](int64 P) { int32 V = 0; if (P + 4 <= Data.Num()) FMemory::Memcpy(&V, Data.GetData() + P, 4); return V; }; const int32 N = Read(4); if (Read(0) != Mark || N < 1 || N > 3000) return false;
	int64 P = 8; for (int32 I = 0; I < N; I++) { const int32 L = Read(P); P += 4; if (L < 1 || P + L > Data.Num()) { From.Reset(); return false; } From.Add(FIntPoint(int32(P), L)); P += L; } return true;
}
UTexture2D* FLtReel::Show(const FString& Name, double T)
{
	if (Name != Now) Open(Name); const int32 N = From.Num(); if (N < 1) return nullptr;
	if (!Tex.IsValid()) { UTexture2D* New = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8); if (!New) return nullptr; New->SRGB = true; New->NeverStream = true; New->UpdateResource(); Tex = New; At = -1; }
	const int32 I = int32(FMath::Max(0., T) * Rate) % N; if (I == At) return Tex.Get(); At = I;
	static IImageWrapperModule& Wrap = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper")); const TSharedPtr<IImageWrapper> Q = Wrap.CreateImageWrapper(EImageFormat::JPEG); TArray64<uint8> Raw;
	if (!Q || !Q->SetCompressed(Data.GetData() + From[I].X, From[I].Y) || Q->GetWidth() != W || Q->GetHeight() != H || !Q->GetRaw(ERGBFormat::BGRA, 8, Raw)) return Tex.Get();
	TArray64<uint8>* Px = new TArray64<uint8>(MoveTemp(Raw)); FUpdateTextureRegion2D* Rg = new FUpdateTextureRegion2D(0, 0, 0, 0, W, H);
	Tex->UpdateTextureRegions(0, 1, Rg, W * 4, 4, Px->GetData(), [Px](uint8*, const FUpdateTextureRegion2D* R) { delete Px; delete R; }); return Tex.Get();
}
bool FLtReel::Save(const FString& Name, const TArray<TArray64<uint8>>& Pictures)
{
	TArray<uint8> Out; const auto Put = [&Out](int32 V) { Out.Append(reinterpret_cast<const uint8*>(&V), 4); }; Put(Mark); Put(Pictures.Num()); for (const TArray64<uint8>& P : Pictures) { Put(int32(P.Num())); Out.Append(P.GetData(), int32(P.Num())); }
	return FFileHelper::SaveArrayToFile(Out, *(Folder() / Name + TEXT(".reel")));
}
