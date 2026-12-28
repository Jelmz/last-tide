# Last Tide

A dark, bloody, isometric online 4v4 dueling game on a huge drowned island, drawn in real-time 3D. One life each per round, first crew to five rounds. The sea closes in after a minute, so every match ends.

## Play it on Windows

**[Download LastTide.exe](https://github.com/Jelmz/last-tide/releases/latest/download/LastTide.exe)**, put it somewhere you can write to, such as your Desktop, and run it. Windows may warn about an unknown publisher, because the file is not signed: choose **More info**, then **Run anyway**.

It is a launcher. Each time it starts it fetches the newest build from this repository's releases, and it will not start the game on an old one. It needs a graphics card with Vulkan or DirectX 12, and about 400 MB of disk.

Every push to `main` that touches `game/` is built, tried out on a real Windows machine, and published by `.github/workflows/build.yml`. Every build is kept.

### If an update breaks the game

On GitHub, open **Actions > Roll back > Run workflow** and type the number of a build that worked ([all builds](https://github.com/Jelmz/last-tide/releases)). It puts the game and the server back to that build together, and everyone's launcher fetches it on the next start. Nothing is deleted, so a higher number brings you forward again. Tick **rehearse** to check it without changing anything. Builds 6 and older come from when there was also a browser version, so going back to one of those brings the website back too.

- **Esc** opens the menu: settings, leave, exit. Graphics, every key, sound and the game server's address are in **Settings**.
- To host on your own network, run the server as below and set **Settings > Game > Game server** to your machine's address.

Working on it: the client is a [Godot](https://godotengine.org) 4.7.1 project in `game/`. `core/sim.gd` is a port of `sim.js`; after changing the rules, run `node game/tools/export_data.js` and the parity check in the workflow. Models, textures and sounds are made by the scripts in `game/tools/art`. If you change `game/launcher` or the engine, raise `LAUNCHER` in `game/launcher/boot.gd` so everyone's exe replaces itself. Credits are in [game/CREDITS.md](game/CREDITS.md).

The main menu plays a short film of each skill. They are recorded from the game itself: after changing how a skill looks, run `game/tools/clips.sh`, or `game/tools/clips.sh sea_geyser` for just one. The Millwright's big swings are drawn by `game/tools/art/swing.gd`; run it again if his model changes.

## Run the server

    npm install
    npm start

The leaderboard is kept in the Postgres database that the `DATABASE_URL` environment variable points to. Without one it still works, but starts again whenever the server does.

It listens on port 3000. Set **Settings > Game > Game server** to `http://localhost:3000`, or to your machine's address for other people on your network.

- **Find a match** puts you in a public lobby. It starts once everyone is ready, or after 45 seconds with those who are.
- **Make a private room** gives you a four-letter code to share. It starts when everyone is ready. The host can turn bots off, for 1v1, 2v2 or any other size.
- **Leaderboard**, on the main menu, ranks everyone by lifetime kills in online matches and shows their lifetime damage.
- **Practice room** gives you a target dummy that never dies and counts your damage. There is no tide and no clock. Press Esc to change fighter. It runs entirely on your own computer.

Bots fill empty places, and take over for anyone who leaves mid-match. Anyone who arrives late takes over a living bot. If you have already died in a round, rejoining only lets you watch until the next. Without bots, late arrivals join at the next round, and leaving forfeits.

The server refuses a client with other rules (`PROTO` in `sim.js`): raise it whenever the rules or messages change.

## Controls

Everything happens at the mouse. Keys only choose which skills your two buttons hold.

- **Left click**: run there. Hold to keep running after the mouse.
- **Right click**: use your right skill. **Shift + left click**: use your left skill. Hold either to repeat.
- **Q W E R A S** put a skill on the right button, **1 to 6** on the left. Click a key label under the skill bar to change it.
- **Teleport** is the first skill (Q or 1) for every fighter. It is free and unlimited, and the main way to get around. You melt into water and are whole again at the mouse; nothing travels in between. It reaches 18 tiles, the distance from the middle of a standard 16:9 screen to its side, for everybody and in every direction, so a wider monitor does not jump farther. Locked on an enemy, it reaches anyone a standard screen shows and always lands on the same spot, just behind them as you see it (`STOMP`).
- **M** toggles sound.

**Casting speed:** each fighter has one casting speed, counted in frames of a classic 25-frames-a-second game: Millwright and Floodmancer 12 (0.48s), Sea Channeler and Lampwright 13 (0.52s). Teleport rounds that down to whole game steps, so jumps in a row are always evenly spaced (14 steps of a thirtieth of a second, or 15 for the slower two). Teleport and spells share that clock, so one cannot start until the last has finished. Storm lamps are the exception: they go down in 6 frames (0.24s). Mill turn and Vault are movement, and chain straight out of anything; Mill slice is one slow swing of 25 frames. The numbers are `frames` in `sim.js`.

**Name-locking:** press a skill while the mouse is on an enemy and keep holding. Every cast follows that enemy, wherever they or your mouse go, until you let go. Swap skills with the hotkeys while holding and the lock stays. A teleport ends the lock: you land on them with your mouse on yourself, so click them again, with Teleport or any other skill, to chain.

**Next hit delay:** a skill named in `HIT_DELAY` in `sim.js` cannot touch the same victim again for that many seconds, whichever shot or caster it comes from. Only the Waterspout's touch uses it for now; to give it to another shot, add its name there and run `node game/tools/export_data.js`.

**Hit recovery:** being hit briefly stops you starting a skill and slows your run, longest for core skills. Heavy hits also break off the spell you were casting. A live puddle leaves its victims marked with a swirl for four seconds, and everything holds them longer meanwhile. Teleport always gets you out, exactly as fast as ever. A lock breaks for good once its target is 56 tiles away. Sea creatures can be locked and killed too.

**Stuns** stop you using skills and halve your speed, but you can always walk out (left click, even while holding a skill), and a Millwright can spin out.

## Fighters

Everyone has Teleport.

- **Millwright**: Mill turn (core, cannot be locked: it cuts everyone in reach 6.25 times a second, always for the same damage, cannot be stunned or staggered, breaks out of both when it starts, and travels a little slower than running), Vault (no cooldown; slow and high over a distance, quick and low on the spot; the landing hurts those close by and jolts every enemy on screen 0.4 tiles back with 0.16s of hit recovery, but does not stun), Mill slice (2.77 swings a second, 225 each).
- **Lampwright**: Storm lamp (core; lamps go out when their owner is 56 tiles away), Live puddle (a spammable stun that marks), Water bomb (the farther you throw it, the longer it hangs).
- **Sea Channeler**: Waterspout (core; slow and wandering, it does 300 in two ways: a burst around it every 0.6s from its first moment, and a touch, at most once a second for each victim), Drowning ring (25 seconds, recast to keep it up), Geyser (light, but holds a marked target), and a Leviathan. It lands on whoever you teleport onto, stops an Undertow and Mill slices, and a few seconds after your last teleport it goes hunting.
- **Floodmancer** (`fossil` in the code): Tide lance (core, very heavy), Tidal wave (slow, no recovery, 55 tiles), Undertow (slow, hunts its target). All water; the code still calls them `tusk`, `wave` and `ammo`.

## How online play stays smooth

The server decides everything, but your game runs the same rules on your own fighter the moment you press a button, then replays any inputs the server has not confirmed yet. Other fighters are drawn slightly in the past, by an amount that adapts to the connection.

## Files

- `sim.js`: every rule and number, as the server runs them. Class stats are in `CLASSES`, effects in `fire()`.
- `game/`: the Windows game. `game/core/sim.gd` is its copy of the rules.
- `server.js`: lobbies and the authoritative 30-steps-a-second match loop.

`npm test` checks the rules and the network. `npm run balance` plays 200 bot matches and prints win rates per class.

## Host it

Any host that runs Node and allows WebSockets works. `render.yaml` is ready for Render.
Run a single instance: rooms live in that process's memory.
