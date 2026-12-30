// Everything the player can set, kept in one small file. The same choices as ui/prefs.gd in the Godot game.
#pragma once
#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "../Rules/LtClient.h"

struct FLtAct { FName Id; const TCHAR* Label; FKey Key; };
// One part of the picture that can be turned up or down: what it can be, and which of those Low, Medium, High and Ultra take.
struct FLtGfx { const TCHAR* Id; const TCHAR* Label; TArray<FString> Of; int32 At[4]; };
namespace LtGfx { enum EPart { Lines, Edges, Shadows, Lamps, Mirror, Mist, Bloom, Outline, Growth, Model, Count }; } // in the order of FLtPrefs::Gfx
class UMeshComponent;

struct FLtPrefs
{
	static FLtPrefs& Get();
	static const TArray<FLtAct>& Acts();
	static const TArray<FLtGfx>& Gfx();
	static void Outlined(UMeshComponent* M); // the ink round a body, if the player wants it
	static FString Called(const FKey& K); // what a key is called on the screen

	FString Name, Id, Server;
	lt::Cls Kind = lt::Cls::Mill;
	lt::Slots Use[4];
	TMap<FName, FKey> Keys;
	int32 Window = 1, VSync = 0, MaxFps = 0, Quality = 3; // 4: Custom, every part as in Fine
	int32 Fine[LtGfx::Count] = {}; bool bFine = false; // whether Fine was ever chosen, part by part
	int32 Has(int32 Part) const { return Quality < 4 ? Gfx()[Part].At[Quality] : Fine[Part]; }
	void Mine(); // go on from the level that is set, as Custom
	void Custom() { if (bFine) Quality = 4; else Mine(); } // back to what was chosen before, which the levels in between leave alone
	void Choose(int32 Part, int32 To); // one part, leaving the others as they are
	double Drawn(int32 High) const; // how many lines are really drawn on a screen this tall
	double Bright = 1, UiScale = 1, Master = 1, Music = 1, Sfx = 1;
	bool bSuited = false; // has the picture been fitted to this computer's graphics card, or chosen by the player?
	bool bMute = false, bLock = true, bShake = true, bFps = false;

	void Load();
	void Save() const;
	void KeysBack();
	FString PlayerName() const; // never empty
	bool OwnServer() const; // somebody else's server than the usual one
	FString Address() const; // http, for the leaderboard
	FString Socket() const; // ws, for matches
	FString Mark() const; // how the leaderboard knows you, without giving your id away

private:
	FString File() const;
	void FromGodot(const FString& Path); // the name, the id and the fighter of the game this one replaces
};
