// Everything the player can set, kept in one small file. The same choices as ui/prefs.gd in the Godot game.
#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "../Rules/LtClient.h"

struct FLtAct { FName Id; const TCHAR* Label; FKey Key; };

struct FLtPrefs
{
	static FLtPrefs& Get();
	static const TArray<FLtAct>& Acts();
	static FString Called(const FKey& K); // what a key is called on the screen

	FString Name, Id, Server;
	lt::Cls Kind = lt::Cls::Mill;
	lt::Slots Use[4];
	TMap<FName, FKey> Keys;
	int32 Window = 1, VSync = 0, MaxFps = 0, Quality = 3;
	double Bright = 1, UiScale = 1, Master = 1, Music = 1, Sfx = 1;
	bool bSuited = false; // has the picture been fitted to this computer's graphics card, or chosen by the player?
	bool bMute = false, bLock = true, bShake = true, bFps = false;

	void Load();
	void Save() const;
	void KeysBack();
	FString PlayerName() const; // never empty
	FString Address() const; // http, for the leaderboard
	FString Socket() const; // ws, for matches
	FString Mark() const; // how the leaderboard knows you, without giving your id away

private:
	FString File() const;
	void FromGodot(const FString& Path); // the name, the id and the fighter of the game this one replaces
};
