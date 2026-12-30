"""Draws the game's real display and menus to a picture without Unreal: the game's own LtScreen, LtMenu and LtPen, compiled against small stand-ins.
python3 make.py <build folder> [godot game folder]   then, in that folder:   ./rig fight a.svg && node shot.js a.svg,a.png,background.png
Pages: fight room menu board settings keys lobby private result pause. After the file: width height fighter(0-3) lock mouse-x mouse-y. Anywhere: size=1.4 (interface size), nav=ddrp (keys: u d l r, t for Tab, p to press).
./rig check   goes over every page at every size and screen shape, with the mouse and with the keyboard."""
import glob, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE + '/../..'; B = os.path.abspath(sys.argv[1]); GODOT = sys.argv[2] if len(sys.argv) > 2 else ROOT + '/../last-tide'
os.makedirs(B + '/src/Game', exist_ok=True); shutil.copytree(HERE + '/inc', B + '/inc', dirs_exist_ok=True); shutil.copytree(ROOT + '/Source/LastTide/Rules', B + '/src/Rules', dirs_exist_ok=True); os.makedirs(B + '/pic', exist_ok=True); G = ROOT + '/Source/LastTide/Game/'
for f in ('LtPen.h', 'LtPen.cpp', 'LtScreen.h', 'LtScreen.cpp', 'LtMenu.h', 'LtBuild.h', 'LtPrefs.h'): shutil.copy(G + f, B + '/src/Game/' + f)
shutil.copy(HERE + '/src/main.cpp', B + '/src/Game/main.cpp'); shutil.copy(HERE + '/shot.js', B + '/shot.js')
s = open(G + 'LtMenu.cpp', encoding='utf-8').read(); i = s.index('void FLtMenu::Ask()'); j = s.index('\n}\n', i) # the leaderboard is made up here, never fetched
s = s[:i] + '''void FLtMenu::Ask()
{
	Board = EBoard::Ready; const char* N[14] = { "Lofty", "Marlow", "Brine", "Rusk", "Wick", "Tamsin", "Castaway", "Hollis", "Pike", "Senna", "Odd", "Garrick", "Fen", "Ash" }; Rows.Reset(); BoardAge = 9;
	for (int I = 0; I < 14; I++) { FLtRow R; R.Rank = I + 1; R.Name = N[I]; R.C = lt::Cls(I * 5 % 4); R.Kills = 412 / (I + 1) + 14 - I; R.Damage = R.Kills * 5213ll; R.bYou = I == 6; Rows.Add(R); } bMine = bMineShown = true;''' + s[j:]
s = re.sub(r'void FLtMenu::News\(\)\n\{.*?\n\}\n', 'void FLtMenu::News() {}\n', s, flags=re.S)
open(B + '/src/Game/LtMenu.cpp', 'w', encoding='utf-8').write(s)
p = open(G + 'LtPrefs.cpp', encoding='utf-8').read(); p = p[p.index('FLtPrefs& FLtPrefs::Get()'):p.index('FString FLtPrefs::Called')]; p = re.sub(r'void FLtPrefs::Outlined.*\n', '', p)
open(B + '/src/Game/LtPrefs.cpp', 'w', encoding='utf-8').write('#include "LtPrefs.h"\nusing namespace lt;\n' + re.sub(r'EKeys::(\w+)', lambda m: 'FKey("%s")' % ('' if m[1] == 'Invalid' else m[1]), p) + '''
FString FLtPrefs::Called(const FKey& K) { if (!K.IsValid()) return "None"; std::string n = K.N; if (n == "LeftMouseButton") return "Left click"; if (n == "RightMouseButton") return "Right click"; if (n == "LeftShift") return "Shift"; const char* W[] = { "One", "Two", "Three", "Four", "Five" }; for (int i = 0; i < 5; i++) if (n == W[i]) return FString::FromInt(i + 1); return FString(n); }
void FLtPrefs::KeysBack() { Keys.Reset(); for (const FLtAct& A : Acts()) Keys.Add(A.Id, A.Key); }
void FLtPrefs::Load() { KeysBack(); Name = "Castaway"; } void FLtPrefs::Save() const {} FString FLtPrefs::PlayerName() const { return Name; } FString FLtPrefs::Address() const { return ""; } FString FLtPrefs::Socket() const { return ""; } FString FLtPrefs::Mark() const { return ""; }
''')
h = open(G + 'LtHands.h', encoding='utf-8').read(); i = h.index('struct FLtEye'); j = h.index('UCLASS()', i); k = h.index('	lt::Client Game;'); l = h.index('	UPROPERTY() TMap<FString, TObjectPtr<UTexture2D>> Icons;')
open(B + '/src/Game/LtHands.h', 'w').write('#pragma once\n#include "CoreMinimal.h"\n#include "LtMenu.h"\n#include "LtPrefs.h"\n#include "../Rules/LtClient.h"\n#include "../Rules/LtWire.h"\n' + h[i:j] + '''class ALtHands { public: bool bFilm = false, bBare = false; void Renew() {} void ToMenu(const FString& = FString()) {} void StartRoom(lt::Cls) {} void StartBots(lt::Cls) {} void Join(const FString&, const FString&) {} void Present(lt::Cls, bool) {} void Quit() {} void Say(const std::string&) {} void Sound(const TCHAR*, float) {} void Apply() {} void Levels() {}
''' + h[k:l] + '''	TMap<FString, TObjectPtr<UTexture2D>> Icons; TUniquePtr<FLtMenu> Menu; };\n''')
open(B + '/src/Game/LtReel.h', 'w').write('#pragma once\n#include "CoreMinimal.h"\nclass FLtReel { public: UTexture2D* Show(const FString& N, double) { static UTexture2D* T = new UTexture2D{ "film" }; T->Id = "film_" + N.S; return std::filesystem::exists("pic/film_" + N.S + ".png") ? T : nullptr; } };\n') # still pictures stand in for the films
open(B + '/src/Game/LtFighter.h', 'w').write('#pragma once\nnamespace LtLook { inline FVector At(double X, double Y, double Up = 0) { return FVector(X * 100, Y * 100, Up * 100); } }\n')
for f in glob.glob(GODOT + '/game/art/icons/card_*.png'): shutil.copy(f, B + '/pic/')
for f in glob.glob(ROOT + '/Import/night/icons/*.png'): shutil.copy(f, B + '/pic/')
for f in glob.glob(ROOT + '/Import/night/menu/*.png'): shutil.copy(f, B + '/pic/')
for f in glob.glob(B + '/pic/card_*.png'): shutil.copy(f, B + '/pic/cls_' + os.path.basename(f)[5:])
src = ['src/Game/%s.cpp' % n for n in ('LtPen', 'LtScreen', 'LtMenu', 'LtPrefs', 'main')] + ['src/Rules/%s.cpp' % n for n in ('LtClient', 'LtRules', 'LtWire')]
sys.exit(subprocess.run(['clang++', '-std=c++20', '-O1', '-w', '-Iinc'] + [f for f in src if os.path.exists(B + '/' + f)] + ['-o', 'rig'], cwd=B).returncode)
