// The little films of the skills in the main menu: files of small pictures, one after another, in Content/Clips. LtFilm.cpp makes them.
#pragma once
#include "CoreMinimal.h"
class UTexture2D;

class FLtReel
{
public:
	static constexpr int32 W = 640, H = 360, Rate = 30;
	UTexture2D* Show(const FString& Name, double T); // the film at this second, going round and round. Always the same texture. Nothing when there is no such film
	static bool Save(const FString& Name, const TArray<TArray64<uint8>>& Pictures);
	static FString Folder();

private:
	bool Open(const FString& Name);
	FString Now; TArray<uint8> Data; TArray<FIntPoint> From; /* where each picture starts, and its length */ int32 At = -1; TWeakObjectPtr<UTexture2D> Tex; // whoever shows it keeps it alive
};
