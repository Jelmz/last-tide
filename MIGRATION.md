# Last Tide: Godot 4.7.1 to Unreal Engine 5.8

The Godot game stays the source of truth. It lives on `main`; this branch shares no files with it. The rules on the server (`sim.js`) stay the master copy for both.

## What exists today

| Part | Size | How it moves |
|---|---|---|
| Combat rules (`core/sim.gd`) | 845 lines | **Done.** Rebuilt in C++ (`Source/LastTide/Rules`), no Unreal types, checked against `sim.js` |
| Online server (`server.js`, `sim.js`, `scores.js`) | 968 lines | Stays as it is. Unreal speaks the same messages, so both games can play together |
| Game flow, prediction, input (`main.gd`) | 438 | Rebuild in C++ |
| World, camera, light, decoration (`world.gd`) | 313 | Rebuild in C++; layout exported from the Godot project |
| Skill effects (`fx.gd`) | 444 | Rebuild: Niagara, meshes and materials |
| Fighters, blending, cloth, dummy | 470 | Rebuild: animation blueprint logic, Chaos cloth or bone chains |
| Menus, HUD, launcher, settings | 1,020 | Rebuild in UMG with C++ base classes |
| Sound (`sound.gd`) | 98 | Rebuild; 39 sound files import (ogg to wav) |
| Shaders | 26 files | None transfer. Each look is redesigned as an Unreal material |
| Models | 4 fighters, leviathan, trap, 35 scenery | glTF imports directly: meshes, skeletons, animations, vertex colours |
| Animations | 9 to 11 a fighter | Import with the models. The Riptide's slice and vault live in a Godot file and must be baked out first |
| Textures | 512 to 1024 px | Import, but too small for close views: sources re-fetched at higher resolution |
| Fonts | Alegreya Sans, Grenze Gotisch | Convert woff2 to ttf |
| Plugins | None | |
| Physics engine | Not used: the rules do their own collision | Same in Unreal |
| Saved data | Name, player id, fighter, skill slots, keys, graphics, sound | Unreal SaveGame; the player id carries the leaderboard place across |

Screens: launcher, main menu (portraits, skill clips), private room, lobby, leaderboard, settings (graphics, keys, sound, game), pause, practice room, match HUD, round and match results.

## Architecture

- `Rules` (plain C++): combat, bots, prediction. Runs at 30 steps a second, drawn smoothly between steps.
- `Net`: WebSocket client, JSON messages, protocol 11, prediction and correction exactly as `main.gd`.
- `Game`: game mode, player controller (Enhanced Input), camera, practice room, local match.
- `View`: one actor per fighter, shot, field and creature, drawn from the rules' state. Never decides anything.
- `UI`: UMG widgets on C++ base classes.
- Content is built by Python editor scripts in `Tools`, so it can be rebuilt and reviewed as text.
- Scale: 1 tile = 100 units. Rules x, y = Unreal X, Y. Both turn clockwise seen from above.

C++ for rules, net, flow and drawing the state. Blueprints and data assets only for tuning: colours, curves, widget layout.

## The look

What must survive: dusk over a drowned graveyard island, orange sky against violet shadow, ink lines, team colour round the edge, readable fights from a high camera where a fighter is about 12% of the screen.

What is weak in the Godot version, seen in its own Ultra pictures: flat purple shade, no contact shadow, lamps that light nothing, spiky grass, patterned ground, streaked sea, plain hair and faces.

1. **Fighters.** Own toon material on Substrate: hand-set shadow ramp per material (skin, hair, cloth, metal), face shadow from a painted mask so it never breaks up, ring highlights on hair, layered eyes with depth, thin ink lines whose width and colour follow the surface. Sides are told by light alone: a slight blue glow round your crew and a slight red one round the enemy, with no mark on the ground (`LtCrewed`, `LtHaze`).
2. **Light.** One low sun, violet sky fill, real light from street lamps and windows, rim light on fighters only. The bounced light is painted (Lumen was tried first), Virtual Shadow Maps for shadows.
3. **World.** Higher-detail ground with height, wet paving, modelled grass that bends, broken-up stone, painted colour variation, a sea with depth, foam and reflection.
4. **Air.** Low mist, sun shafts, drifting leaves and embers, layered distance.
5. **Image.** Exposure fixed by hand, soft highlight rolloff, restrained bloom, graded shadows, TSR. No motion blur; depth of field only in the menu.

**Direction chosen by the owner: dark painted fantasy** (`Tools/look/target.jpg`). The last of the sun, deep blue-green night, warm fire, cold light from the crypts, skills as brushwork. It replaces the scanned, near-photographic surfaces of the first Unreal version.

| Part | State |
|---|---|
| Island: buildings, ships, lamps, trees, graves, props, ground, pools, plants | Made, in `Import/night` |
| Four fighters, Leviathan, storm lamp, straw man: new models, one painted sheet each, every old movement tested | Made, in `Import/night/heroes` |
| Shaders for all of it, and for the skills | Written, `Shaders/LtNight.ush` and `LtSpells.ush`; seen only in the small viewer, not yet in Unreal |
| Skill pictures, portraits, health bars, map, menus | Made; menus checked with `Tools/screens` |
| Brought into Unreal, run, measured | **Not yet.** `Tools/unreal/night.py`, then `night_island.py` |

Every step is judged on pictures from the same three views as the Godot baseline: match, scene, portrait.

**Performance target:** 4K output at 120 frames a second on an RTX 4090 at the top setting, with lower settings for friends' computers.

## Order

1. Rules in C++, proven. **Done.**
   Online timing, prediction and drawing between steps, proven against the real server. **Done.**
2. Unreal project builds and opens; assets imported; same three views captured. **Done.**
3. One fighter and the chapel shore brought to final quality. This sets the bar. *Begun: see "Still weak" below.*
4. Playable practice room: input, camera, all four fighters, all skills. **Done.**
5. Bot match, tide, HUD, sound. **Done.** Nobody has judged the sound by ear yet, or played by hand.
6. Online play. **Built** and proven on a private copy of the server. On the live server only the leaderboard and opening a private room have been tried; no match with Godot players yet.
7. Menus, settings, leaderboard, saves. **Built.** The missing parts are listed below.
8. Whole island and all effects to the bar set in step 3. **Done**: the dark painted look runs in Unreal (`/Game/Maps/Night`), compared picture by picture with the targets.
9. Performance, packaging (**done**, see "The .exe"), updater, full test pass, final report.

## Not carried over yet

| In the Godot game | In Unreal |
|---|---|
| Launcher and updater | Live since December 30, with build 2: see "The launcher" below |

Gone through once more on December 30, part by part: settings, keys, sounds, effects, messages, pages. Every sound plays for the same event at the same strength, and every key is there. That found three gaps, now filled but **not yet run in Unreal**: ten separate graphics options with a Custom quality (`FLtPrefs::Gfx`, tried one by one by `Tools/tests/parts.txt`), the nine tips (now under the lobby's buttons), and a message for a server address that does not work.

What stays different:

| In the Godot game | In Unreal | Why |
|---|---|---|
| Capes and skirts as simulated cloth, or simple | Strands of bones that swing, always | It costs very little, also on slower computers. It moves less freely than the simulated cloth did |
| "Surface detail and shine", "Texture filtering" | Model detail; filtering is left to the engine | The painted look has no such layer to switch off |
| Vertical sync: Adaptive | Off or On | Unreal has no such mode on DirectX 12 |
| Render resolution in per cent | In lines, 720p to 1440p, or Full | The picture is built up to the screen's size from there |
| Bounced light | No option | The night's blue is painted into the materials. With Unreal's bounced light on and off the picture was the same, so it is off |
| Mist: Off, On, High | Off, On | The blue of the distance is painted into the materials |
| Tips while the island loads | Tips in the lobby | There is no loading page to read them on |

Also on purpose: the first start copies the name, player id and fighter from the Godot game's settings, so the leaderboard place carries over. The Godot file is only read.

The main menu is new: whoever you pick stands among red lilies on the west shore, between the wrecks and a lit chapel, with a painted sun behind them (`X_Sun`, `LtDusk` in `Shaders/LtNight.ush`). The tide comes and goes inside the letters of the name, the choices sit on strokes of paint, and the five best of the leaderboard are always in sight, with your own place under them. Pointing at a skill puts its film there instead. The whole leaderboard has a podium for the first three. The art is made by `Tools/look/menu_art.py`; the films by `LtFilm.cpp` from the scenes in `Rules/LtReels.h`, which `Tools/reels.cpp` checks: every skill must land in its film.

The match display follows the menu: leaning tiles, one thin gold line, no gems. A small mouse on a skill shows which button casts it. A crewmate who is down keeps their name, greyed, and your own name is left off the map.

The menus go further than Godot's here: arrows, Tab, Enter and Space reach and work every button, slider and key binding, and **Interface size** (Settings, Game, 70 to 140%) scales the match display as well as the pages. Parts that would run into each other stop growing first. Checked with `Tools/screens` and in Unreal itself.

## How it feels

Nothing about the fight itself changed: same numbers, same thirty steps a second. What changed is what happens between them. The numbers are measured without Unreal, on the game's own code. It runs in Unreal and the teleport has been looked at frame by frame (`-ltfilm=mill_tele -ltmoment=.17,.7`); **nobody has felt it by hand yet**.

| | Before | Now | Measured with |
|---|---|---|---|
| Click to the first step, average / worst | 22.8 / 34.7 ms | 11.8 / 13.9 ms | `Tools/feel.cpp` |
| Click to a skill beginning, worst | 34.7 ms | 6.9 ms, the next picture | `Tools/feel.cpp` |
| Teleport, landing to landing | 500 ms | 500 ms, on purpose | `Tools/feel.cpp` |
| Camera's worst jolt, starting and turning | 22.0 | 2.4 tiles a second | `Tools/feel.cpp` |
| Hands and feet's worst jolt, Riptide running in and out of swings | 24.0 | 9.2 m/s | `Tools/bodies` |
| The same, turning hard while running, worst fighter | 39.0 | 7.1 m/s | `Tools/bodies` |

- **Your own fighter** is drawn between the last step and a look at the next one with what your hands do now (`Client::Forecast`).
- **Movements** keep their weight (`Rules/LtMelt.h`): each bone remembers how far off and how fast it was, and that runs out. The drawn poses are joined by curves instead of straight lines.
- **Running out of a skill**, the legs run at once, in step with where the feet are, and the arms finish the blow (`ULtBody::Free`). A blow while running only rocks the upper body (`Flinch`), away from whoever struck.
- **Teleport:** a ring of water is drawn in, the body thins upwards into steam and comes to rest at the other end like a drop. No blend and no path between the two places. If the server disagrees about where you landed, you form again there instead of popping.
- **Hitches:** effects are loaded before the first fight, and memory is tidied between matches.

## Water that mirrors

The sea and the pools show the island upside down: `ALtMirror` draws the scene once more from under the water, small and without shadows or mist, and only while water is in sight. Low quality leaves it out. `Tools/look/pools.py` makes the map of where the pools are (`Game/LtPools.h`). On an RTX 4090 at 4K it costs about 1 ms, and only while water is in sight.

## Still weak

A big enemy wave smears a little at its edge while the camera pans fast. The Riptide is a bit pale from the match camera. When four enemies cast at one spot, their red water used to hide who stands in it; it now parts in front of you and whoever you aim at (`LtParted`), seen working in real fights.

Measured on December 30: bounced light, screen reflections and volumetric mist no longer change the picture, so all three are off at every level.

Speed on the RTX 4090 at 4K, drawn at 1440 lines and sharpened up: 150 to 175 frames a second in four-against-four fights with the card otherwise free, 102 to 118 with another game taking nearly half of it. Target 120. One or two frames in a five-second stretch still take 15 to 25 ms. Not measured on a weaker card. Low draws 720 lines with coarser shadows and smoothing, and asks for 40 to 55% of what Ultra does. The packaged build 2 made 152 to 208 in the same fights with the card free, slowest frame 18 ms.

## The .exe

What friends get: a folder with `Last Tide.exe`, a how-to and the credits. Nothing to install; Microsoft's runtime files lie beside the game. `Config/DefaultGame.ini` says what goes in: the island, and everything the code asks for by name, which `Tools/compile/looks.py` checks. After a change to the art or the code:

```
Build.bat LastTide Win64 Shipping -Project=...LastTide.uproject
RunUAT.bat BuildCookRun -project=...LastTide.uproject -noP4 -platform=Win64 -clientconfig=Shipping -skipbuild -nocompileeditor -cook -map=/Game/Maps/Night -stage -pak -iostore -compressed -archive -archivedirectory=PACKAGE -applocaldirectory=ENGINE/Binaries/ThirdParty/AppLocalDependencies -nodebuginfo -unattended
python Tools/package/pack.py PACKAGE/Windows "Releases/build 2"
```

`Tools/package/art.py` makes the icon and the start-up picture. The skill films (`Content/Clips`, made by `-ltfilm=all`) have to be there first.

A finished build keeps no log, so in a test (`-ltout=NAME`) the game writes what it has to say to `Saved/Film/NAME.log`. `-UserDir=FOLDER` keeps a test out of the player's own folder, `%LOCALAPPDATA%/LastTide`.

On the first start the game times the menu for two seconds and picks a graphics level (`ALtHands::Suit`). It goes by the quicker frames, lifts any frame limit meanwhile, and leaves alone whoever has settings already. `suit.txt` with `-ltsuit` tries it.

## The launcher

`Tools/launcher` is a small Windows program (C#, nothing to install) that players open instead of the game. It asks which build is the newest, fetches what is missing, and only then offers **Enter game**.

- **The list** is `manifest.json` on the `unreal-live` branch. Launchers and the game read only that file; the rest of the branch is a copy of `unreal` from the day it was made, and the `manifest.json` on `unreal` counts for nothing. Changing the one on `unreal-live` is what puts a build live; pushing to `unreal` never does. It names the first full zip, one update file for each build since, and every file's size and sum.
- **The files** are on GitHub releases marked as pre-releases, so the Godot launcher, which follows the newest ordinary release, never sees them.
- **An update file** holds only what changed between two builds. `Make.exe patch` writes it and makes the new files from it once to be sure.
- **Safe to cut off:** new files are made beside the old ones and checked against their sums. Only then are they swapped in, and an interrupted swap is finished on the next start. A download carries on where it stopped. A damaged game is fetched again whole.
- **Going back:** put the last `manifest.json` back. Launchers then take players back to that build.
- **Itself:** raise `Updater.Version` when the launcher changes, and everyone's replaces itself.

To put a build out: raise `LtBuild::Number`, build and pack as above, then

```
Tools/launcher/build.bat
Intermediate/launcher/Tests.exe Intermediate/launcher
python Tools/launcher/rehearse.py Intermediate
python Tools/package/release.py "Releases/build 2/Last Tide" "Releases/build 3/Last Tide" "To upload/build 3" unreal-build-3 "What is new|on a few lines" LAST_MANIFEST.json
```

`rehearse.py` goes through a whole release on this computer: with small made-up builds, or with the real folders and the full zip as arguments, which is worth doing before anything is uploaded.

Build 2 on December 30, with the real files on this computer: the update from test 1 is 10.6 MB, someone new fetches 781 MB, and the updated game matches the packaged one file for file. Started by the launcher's own code it went through every page, a whole online match, a private room and a dropped connection. With the live list and the files from GitHub, a copy of test 1 was brought to build 2 in 3 seconds and a whole new game in 12, both the same as the packaged one. Not tried yet: the launcher's window opened by hand.

Build 3 on December 31 brought the four remade fighters: Riptide (`mill`, was the Millwright), the Hydrokineticist (`lamp`, was the Lampwright), the Sea Channeler (`sea`) and the Floodmancer (`fossil`). Only the names shown changed; the short ones in the code and all the rules are the same. The update is 274.9 MB. The packaged game played a whole match on a private server and made 172 to 200 frames a second in the 4K bot fights, and with the live list a copy of build 2 became build 3. `Tools/riptide_game/bring_in.py` brings these fighters and their portraits into Unreal without touching the rest. The launcher's backdrop (`Tools/launcher/back.jpg`) still shows the old four.

Upload the update file to a pre-release with that tag, check it arrived whole, then push the new `manifest.json` to `unreal-live`. Keep each build's folder: the next update is made from it.

The launcher keeps the game in `%LOCALAPPDATA%/Programs/Last Tide`, or uses the folder it lies in if the game is there. `--picture=FOLDER` draws its pages to files, `--quiet` updates without a window, `--home=` and a `--feed=` on this computer are for tests. The game gets `-ltlauncher=` from it, and with that the main menu can offer **Restart and update** when a newer build is out.

## Known risks

- Unreal builds need the owner's PC on and connected.
- The game grows from about 200 MB to 0.9 GB (770 MB zipped), and friends need a DirectX 12 graphics card. Only an RTX 4090 has been tried.
- The .exe is not signed, so Windows warns about it the first time.
- Until Unreal reaches step 6, balance changes have to be made in `sim.js` and copied to both games.
- Cloth is a custom compute shader in Godot and will not move identically.

## Checks

```
node Tools/gen_data.js SIM.js Source/LastTide/Rules/LtData.h
node Tools/golden.js SIM.js OUT.txt 120
clang++ -std=c++20 -O2 -ffp-contract=off Tools/parity.cpp Source/LastTide/Rules/LtRules.cpp -o parity && ./parity OUT.txt
clang++ -std=c++20 -O2 -ffp-contract=off Tools/practice.cpp Source/LastTide/Rules/LtClient.cpp Source/LastTide/Rules/LtRules.cpp -o practice && ./practice
clang++ -std=c++20 -O2 -ffp-contract=off Tools/online.cpp Source/LastTide/Rules/Lt*.cpp -o online && node Tools/online.js GODOT_REPO ./online
clang++ -std=c++20 -O2 -ffp-contract=off Tools/feel.cpp Source/LastTide/Rules/LtClient.cpp Source/LastTide/Rules/LtRules.cpp -o feel && ./feel     # clicks, camera, teleports, flight
python3 Tools/moves.py moves.bin && python3 Tools/bodies/make.py OUT moves.bin [COMMIT to compare with]     # the real bodies, moved by LtFighter and LtBody
clang++ -std=c++20 -O2 Tools/moves.cpp -o moves && ./moves moves.bin     # one movement into the next, on its own
python3 Tools/screens/make.py OUT GODOT_REPO && cd OUT && ./rig check     # every page at 4 sizes and 4 screen shapes, by mouse and by keyboard
python3 Tools/compile/check.py OUT     # a compiler reads every file of the game against stand-ins for Unreal: wrong names, arguments, number sizes, unwritten functions
python3 -B Tools/compile/looks.py OUT DXC LIBDXCOMPILER GODOT_REPO     # night.py and night_island.py against a pretend Unreal, every shader through Unreal's own compiler, every asset the code names
```

In the game itself, `-ltdo=FILE` plays a list of steps from `Tools/tests` and saves pictures to `Saved/Film`. Always pass `-ltprefs=` a copy of `Tools/tests/settings.txt`, which points at a private server on this computer, so no test touches the real leaderboard or the player's own settings.

| Steps | What they prove | Needs |
|---|---|---|
| `pages.txt` | Every menu page, setting and key change | `Tools/testserver.js` |
| `match.txt`, `late.txt`, `private.txt` | A full match, joining halfway, room codes, a lost connection | `Tools/testserver.js` |
| `hands.txt` with `-lthands` | Real mouse and keyboard events | |
| `sizes.txt` with other `-ResX -ResY` | Layout and exact aiming on wide and square screens | |
| `keyboard.txt` with `-lthands` | Menus worked by the keyboard alone, and the interface at its largest | |
| `levels.txt`, `lighter.txt` | What each graphics level costs, and single settings side by side | |
| `suit.txt` with `-ltsuit` | The graphics level chosen on the first start | settings with `quality=3` and `suited=0` |
| `live.txt` with no `server=` line in the settings | The live server can be reached. Never starts a match | |

A large correction in the log is expected when a locked teleport is on its way and the enemy teleports first: the server lands you beside where they really are.
