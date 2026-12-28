# Last Tide

A dark, bloody, isometric online 4v4 dueling game on a huge drowned island, drawn in real-time 3D. One life each per round, first crew to five rounds. The sea closes in after a minute, so every match ends.

## Play it on Windows

**[Download LastTide.exe](https://github.com/Jelmz/last-tide/releases/latest/download/LastTide.exe)**, put it somewhere you can write to, such as your Desktop, and run it. Windows may warn about an unknown publisher, because the file is not signed: choose **More info**, then **Run anyway**.

It is a launcher. Each time it starts it fetches the newest build from this repository's releases, and it will not start the game on an old one. It needs a graphics card with Vulkan or DirectX 12, and about 400 MB of disk.

Every push to `main` that touches `game/` is built, tried out on a real Windows machine, and published by `.github/workflows/build.yml`. Every build is kept.

### If an update breaks the game

On GitHub, open **Actions > Roll back > Run workflow** and type the number of a build that worked ([all builds](https://github.com/Jelmz/last-tide/releases)). It puts the game, the website and the server back to that build together, and everyone's launcher fetches it on the next start. Nothing is deleted, so a higher number brings you forward again. Tick **rehearse** to check it without changing anything.

- **Esc** opens the menu: settings, leave, exit. Graphics, every key, sound and the game server's address are in **Settings**.
- The website and the Windows game share one server and one set of rules, so their players meet in the same matches.
- To host on your own network, run the server as below and set **Settings > Game > Game server** to your machine's address.

Working on it: the client is a [Godot](https://godotengine.org) 4.7.1 project in `game/`. `core/sim.gd` is a port of `public/sim.js`; after changing the rules, run `node game/tools/export_data.js` and the parity check in the workflow. Models, textures and sounds are made by the scripts in `game/tools/art`. If you change `game/launcher` or the engine, raise `LAUNCHER` in `game/launcher/boot.gd` so everyone's exe replaces itself. Credits are in [game/CREDITS.md](game/CREDITS.md).

## Run the server and the browser version

    npm install
    npm start

Open http://localhost:3000. Other people on your network can join at your machine's address.

- **Find a match** puts you in a public lobby. It starts once everyone is ready, or after 45 seconds with those who are.
- **Make a private room** gives you a four-letter code to share. It starts when everyone is ready. The host can turn bots off, for 1v1, 2v2 or any other size.
- **Fight bots** runs entirely in your browser.

Bots fill empty places, and take over for anyone who leaves mid-match. Anyone who arrives late takes over a living bot. If you have already died in a round, rejoining only lets you watch until the next. Without bots, late arrivals join at the next round, and leaving forfeits.

The server refuses a client with other rules (`PROTO` in `public/sim.js`): raise it whenever the rules or messages change.

## Controls

Everything happens at the mouse. Keys only choose which skills your two buttons hold.

- **Left click**: run there. Hold to keep running after the mouse.
- **Right click**: use your right skill. **Shift + left click**: use your left skill. Hold either to repeat.
- **Q W E R A S** put a skill on the right button, **1 to 6** on the left. Click a key label under the skill bar to change it.
- **Teleport** is the first skill (Q or 1) for every fighter. It is free and unlimited, and the main way to get around.
- **M** toggles sound. **Graphics** steps through High, Medium and Low; until you pick one it adjusts itself. Medium adds displacement-mapped stone, bloom, ambient occlusion and shadows; High adds planar reflections in the puddles and sea, finer occlusion and self-shadowing stone.

**Casting speed:** each fighter has one casting speed, counted in frames of a classic 25-frames-a-second game: Millwright and Floodmancer 12 (0.48s), Sea Channeler and Lampwright 13 (0.52s). Teleport and spells share that clock, so one cannot start until the last has finished. Mill turn and Vault are movement, and chain straight out of anything; Mill slice is one slow swing of 25 frames. The numbers are `frames` in `public/sim.js`.

**Name-locking:** press a skill while the mouse is on an enemy and keep holding. Every cast follows that enemy, wherever they or your mouse go, until you let go. Swap skills with the hotkeys while holding and the lock stays. Teleport uses the lock for one jump each time you swap to it; after that it goes where your mouse is, so keep the mouse on someone to chase them.

**Hit recovery:** being hit briefly stops you starting a skill and slows your run, longest for core skills. Heavy hits also break off the spell you were casting. A live puddle leaves its victims marked with a swirl for four seconds, and everything holds them longer meanwhile. Teleport always gets you out, a touch slower than usual. A lock breaks for good once its target is two screens away. Sea creatures can be locked and killed too.

**Stuns** stop you using skills and halve your speed, but you can always walk out (left click, even while holding a skill).

## Fighters

Everyone has Teleport.

- **Millwright**: Mill turn (core, cannot be locked: steer small circles around your target, because the blade bites with its tip and only while you travel), Vault (six second cooldown; the landing briefly stuns every enemy on screen), Mill slice.
- **Lampwright**: Storm lamp (core; lamps go out when their owner is two screens, 56 tiles, away), Live puddle (a spammable stun that marks), Water bomb (the farther you throw it, the longer it hangs).
- **Sea Channeler**: Waterspout (core), Drowning ring (25 seconds, recast to keep it up), Geyser (light, but holds a marked target), and a Leviathan. It lands on whoever you teleport onto, stops ammonites and Mill slices, and a few seconds after your last teleport it goes hunting.
- **Floodmancer** (`fossil` in the code): Tusk lance (core, very heavy), Shard wave (no recovery, two screens), Ammonite.

On a phone: tap or drag to run, hold a skill to lock the nearest enemy, and Teleport takes you toward your last tap.

## How online play stays smooth

The server decides everything, but your browser runs the same rules on your own fighter the moment you press a button, then replays any inputs the server has not confirmed yet (`adopt` and `foresee` in `sim.js`, `take` and `sendInput` in `client.js`). Other fighters are drawn slightly in the past, by an amount that adapts to the connection.

## Files

- `public/sim.js`: every rule and number. Shared by the server, the browser and the bots. Class stats are in `CLASSES`, effects in `fire()`.
- `server.js`: web server, lobbies, and the authoritative 30-steps-a-second match loop.
- `public/client.js`: input, movement prediction, HUD, menus.
- `public/scene.js`: the 3D world. Textures, buildings, characters, water and blood are all generated in code.
- `public/three.module.min.js`: [three.js](https://threejs.org) 0.170.0, MIT licence in `three.LICENSE.txt`.

`npm test` checks the rules and the network. `npm run balance` plays 200 bot matches and prints win rates per class.

## Host it

Any host that runs Node and allows WebSockets works. `render.yaml` is ready for Render.
Run a single instance: rooms live in that process's memory.
