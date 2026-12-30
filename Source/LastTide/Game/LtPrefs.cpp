#include "LtPrefs.h"
#include "LtSay.h"
#include "../Rules/LtHash.h"
#include "../Rules/LtWire.h"
#include "Components/MeshComponent.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

using namespace lt;
static const TCHAR* Home = TEXT("https://last-tide.onrender.com");

FLtPrefs& FLtPrefs::Get() { static FLtPrefs P; return P; }
const TArray<FLtAct>& FLtPrefs::Acts()
{
	static const TArray<FLtAct> A = {
		{ "run", TEXT("Run"), EKeys::LeftMouseButton }, { "right", TEXT("Use right skill"), EKeys::RightMouseButton }, { "left", TEXT("Use left skill: hold with Run"), EKeys::LeftShift }, { "left_direct", TEXT("Use left skill: single button"), EKeys::Invalid },
		{ "r0", TEXT("Right skill 1 (Teleport)"), EKeys::Q }, { "r1", TEXT("Right skill 2"), EKeys::W }, { "r2", TEXT("Right skill 3"), EKeys::E }, { "r3", TEXT("Right skill 4"), EKeys::R }, { "r4", TEXT("Right skill 5"), EKeys::A },
		{ "l0", TEXT("Left skill 1 (Teleport)"), EKeys::One }, { "l1", TEXT("Left skill 2"), EKeys::Two }, { "l2", TEXT("Left skill 3"), EKeys::Three }, { "l3", TEXT("Left skill 4"), EKeys::Four }, { "l4", TEXT("Left skill 5"), EKeys::Five },
		{ "mute", TEXT("Sound on or off"), EKeys::M }, { "fps", TEXT("Show frame rate"), EKeys::F3 } };
	return A;
}
const TArray<FLtGfx>& FLtPrefs::Gfx()
{
	static const TArray<FString> Two = { TEXT("Off"), TEXT("On") }, Three = { TEXT("Low"), TEXT("Medium"), TEXT("High") };
	static const TArray<FLtGfx> A = {
		{ TEXT("lines"), TEXT("Render resolution"), { TEXT("720p"), TEXT("900p"), TEXT("1080p"), TEXT("1260p"), TEXT("1440p"), TEXT("Full") }, { 0, 2, 3, 4 } },
		{ TEXT("edges"), TEXT("Anti-aliasing"), { TEXT("Off"), TEXT("FXAA"), TEXT("TAA"), TEXT("TSR"), TEXT("TSR, finest") }, { 3, 4, 4, 4 } },
		{ TEXT("shadows"), TEXT("Shadows"), { TEXT("Off"), TEXT("Low"), TEXT("Medium"), TEXT("High"), TEXT("Ultra") }, { 1, 2, 3, 4 } },
		{ TEXT("lamps"), TEXT("Shadows from lamps"), Two, { 0, 0, 0, 0 } },
		{ TEXT("bounce"), TEXT("Bounced light"), Two, { 0, 1, 1, 1 } },
		{ TEXT("mirror"), TEXT("Reflections in water"), { TEXT("Off"), TEXT("Low"), TEXT("High"), TEXT("Full resolution") }, { 0, 1, 2, 2 } },
		{ TEXT("mist"), TEXT("Mist"), Two, { 1, 1, 1, 1 } }, { TEXT("bloom"), TEXT("Bloom"), Two, { 1, 1, 1, 1 } }, { TEXT("outline"), TEXT("Drawn outlines"), Two, { 1, 1, 1, 1 } },
		{ TEXT("growth"), TEXT("Grass"), Three, { 0, 1, 2, 2 } }, { TEXT("model"), TEXT("Model detail"), Three, { 0, 1, 2, 2 } } };
	return A;
}
void FLtPrefs::Mine() { for (int32 I = 0; I < LtGfx::Count; I++) Fine[I] = Has(I); Quality = 4; }
void FLtPrefs::Choose(int32 Part, int32 To) { Mine(); Fine[Part] = FMath::Clamp(To, 0, Gfx()[Part].Of.Num() - 1); }
double FLtPrefs::Drawn(int32 High) const { static const double L[] = { 720, 900, 1080, 1260, 1440, 1e6 }; return FMath::Clamp(L[Has(LtGfx::Lines)], High * .5, double(High)); }
void FLtPrefs::Outlined(UMeshComponent* M) { M->SetOverlayMaterialMaxDrawDistance(Get().Has(LtGfx::Outline) ? 0 : 1); } // 0 is however far, 1 is a centimetre: never
FString FLtPrefs::Called(const FKey& K)
{
	if (!K.IsValid()) return TEXT("None");
	static const TMap<FKey, FString> Short = { { EKeys::LeftMouseButton, TEXT("Left click") }, { EKeys::RightMouseButton, TEXT("Right click") }, { EKeys::MiddleMouseButton, TEXT("Middle click") }, { EKeys::ThumbMouseButton, TEXT("Mouse 4") }, { EKeys::ThumbMouseButton2, TEXT("Mouse 5") }, { EKeys::MouseScrollUp, TEXT("Wheel up") }, { EKeys::MouseScrollDown, TEXT("Wheel down") }, { EKeys::LeftShift, TEXT("Shift") }, { EKeys::LeftControl, TEXT("Ctrl") }, { EKeys::LeftAlt, TEXT("Alt") } };
	if (const FString* S = Short.Find(K)) return *S; return K.GetDisplayName(false).ToString();
}
void FLtPrefs::KeysBack() { Keys.Reset(); for (const FLtAct& A : Acts()) Keys.Add(A.Id, A.Key); }
FString FLtPrefs::File() const { FString P; if (!FParse::Value(FCommandLine::Get(), TEXT("-ltprefs="), P)) P = FPaths::ProjectSavedDir() / TEXT("settings.txt"); return P; } // -ltprefs=file keeps a test out of the player's own settings

void FLtPrefs::Load()
{
	Server = Home; KeysBack(); for (int32 I = 0; I < 4; I++) Use[I] = { Classes[I].Left, Classes[I].Right }; for (int32 I = 0; I < LtGfx::Count; I++) Fine[I] = Gfx()[I].At[3];
	TArray<FString> Lines; const bool bHave = FFileHelper::LoadFileToStringArray(Lines, *File()); bSuited = bHave; // whoever has played before keeps the picture they know
	for (const FString& L : Lines)
	{
		FString K, V; if (!L.Split(TEXT("="), &K, &V)) continue; const auto Num = [&V](double Lo, double Hi) { return FMath::Clamp(FCString::Atod(*V), Lo, Hi); }; const auto Int = [&V](int32 Lo, int32 Hi) { return FMath::Clamp(FCString::Atoi(*V), Lo, Hi); };
		if (K == TEXT("name")) Name = V.Left(14); else if (K == TEXT("id")) Id = V; else if (K == TEXT("server")) Server = V; else if (K == TEXT("fighter")) Kind = Cls(Int(0, 3));
		else if (K == TEXT("window")) Window = Int(0, 2); else if (K == TEXT("vsync")) VSync = Int(0, 1); else if (K == TEXT("max_fps")) MaxFps = Int(0, 1000); else if (K == TEXT("quality")) Quality = Int(0, 4); else if (K == TEXT("suited")) bSuited = Int(0, 1) == 1;
		else if (K == TEXT("bright")) Bright = Num(.6, 1.6); else if (K == TEXT("ui_scale")) UiScale = Num(.7, 1.4); else if (K == TEXT("master")) Master = Num(0, 1); else if (K == TEXT("music")) Music = Num(0, 1); else if (K == TEXT("sfx")) Sfx = Num(0, 1);
		else if (K == TEXT("mute")) bMute = Int(0, 1) == 1; else if (K == TEXT("lock_cursor")) bLock = Int(0, 1) == 1; else if (K == TEXT("shake")) bShake = Int(0, 1) == 1; else if (K == TEXT("fps")) bFps = Int(0, 1) == 1;
		else if (K.StartsWith(TEXT("gfx_"))) { for (int32 I = 0; I < LtGfx::Count; I++) if (K.Mid(4) == Gfx()[I].Id) Fine[I] = Int(0, Gfx()[I].Of.Num() - 1); }
		else if (K.StartsWith(TEXT("slots_"))) { FString A, B; const int32 C = FMath::Clamp(FCString::Atoi(*K.Mid(6)), 0, 3); if (V.Split(TEXT(","), &A, &B)) Use[C] = { FMath::Clamp(FCString::Atoi(*A), 0, Classes[C].Skills - 1), FMath::Clamp(FCString::Atoi(*B), 0, Classes[C].Skills - 1) }; }
		else if (K.StartsWith(TEXT("key_"))) { if (FKey* Q = Keys.Find(FName(*K.Mid(4)))) { const FKey N{ FName(*V) }; *Q = V.IsEmpty() ? EKeys::Invalid : N.IsValid() ? N : *Q; } }
	}
	if (Quality != 3) bSuited = true; // somebody chose it
	if (Server.TrimStartAndEnd().IsEmpty()) Server = Home;
	if (!bHave)
	{
		FString Old; if (!FParse::Value(FCommandLine::Get(), TEXT("-ltold="), Old) && !FParse::Param(FCommandLine::Get(), TEXT("ltfresh"))) Old = FPlatformMisc::GetEnvironmentVariable(TEXT("APPDATA")) / TEXT("Last Tide/settings.cfg");
		if (!Old.IsEmpty()) FromGodot(Old);
	}
	bool bGood = Id.Len() >= 8 && Id.Len() <= 40; for (const TCHAR C : Id) bGood &= FChar::IsAlnum(C) || C == '_' || C == '-';
	if (!bGood) Id = FGuid::NewGuid().ToString(EGuidFormats::Digits).ToLower();
	if (!bHave || !bGood) Save();
}
void FLtPrefs::FromGodot(const FString& Path)
{
	TArray<FString> Lines; if (!FPaths::FileExists(Path) || !FFileHelper::LoadFileToStringArray(Lines, *Path)) return;
	for (const FString& L : Lines)
	{
		FString K, V; if (!L.Split(TEXT("="), &K, &V) || V.Len() < 2 || V[0] != '"') continue; V = V.Mid(1, V.Len() - 2);
		if (K == TEXT("name")) Name = V.Left(14); else if (K == TEXT("id")) Id = V; else if (K == TEXT("cls")) Kind = ClassOf(TCHAR_TO_UTF8(*V));
	}
	LT_SAY(Display, TEXT("LT brought the player over from the Godot game"));
}
void FLtPrefs::Save() const
{
	TArray<FString> L; const auto Put = [&L](const TCHAR* K, const FString& V) { L.Add(FString(K) + TEXT("=") + V); }; const auto Num = [](double V) { return FString::SanitizeFloat(V); };
	Put(TEXT("name"), Name); Put(TEXT("id"), Id); Put(TEXT("server"), Server); Put(TEXT("fighter"), FString::FromInt(int32(Kind))); Put(TEXT("window"), FString::FromInt(Window)); Put(TEXT("vsync"), FString::FromInt(VSync)); Put(TEXT("max_fps"), FString::FromInt(MaxFps)); Put(TEXT("quality"), FString::FromInt(Quality)); Put(TEXT("suited"), FString::FromInt(bSuited || Quality != 3));
	Put(TEXT("bright"), Num(Bright)); Put(TEXT("ui_scale"), Num(UiScale)); Put(TEXT("master"), Num(Master)); Put(TEXT("music"), Num(Music)); Put(TEXT("sfx"), Num(Sfx)); Put(TEXT("mute"), FString::FromInt(bMute)); Put(TEXT("lock_cursor"), FString::FromInt(bLock)); Put(TEXT("shake"), FString::FromInt(bShake)); Put(TEXT("fps"), FString::FromInt(bFps));
	for (int32 I = 0; I < LtGfx::Count; I++) L.Add(FString::Printf(TEXT("gfx_%s=%d"), Gfx()[I].Id, Fine[I]));
	for (int32 I = 0; I < 4; I++) L.Add(FString::Printf(TEXT("slots_%d=%d,%d"), I, Use[I].Left, Use[I].Right));
	for (const auto& Q : Keys) L.Add(FString::Printf(TEXT("key_%s=%s"), *Q.Key.ToString(), Q.Value.IsValid() ? *Q.Value.ToString() : TEXT("")));
	FFileHelper::SaveStringArrayToFile(L, *File(), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
FString FLtPrefs::PlayerName() const { const FString N = Name.TrimStartAndEnd().Left(14); return N.IsEmpty() ? TEXT("Castaway") : N; }
bool FLtPrefs::OwnServer() const { return Server.TrimStartAndEnd() != Home; }
FString FLtPrefs::Address() const { FString S = Server.TrimStartAndEnd(); S.RemoveFromEnd(TEXT("/")); if (!S.Contains(TEXT("://"))) S = TEXT("http://") + S; return S; }
FString FLtPrefs::Socket() const { return Address().Replace(TEXT("https://"), TEXT("wss://")).Replace(TEXT("http://"), TEXT("ws://")); }
FString FLtPrefs::Mark() const { return FString(Sha256(std::string("last-tide:") + TCHAR_TO_UTF8(*Id)).c_str()); }
