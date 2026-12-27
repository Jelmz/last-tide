# Last Tide

An isometric online 4v4 dueling game on a huge island. One life each. The sea closes in after a minute, so every match ends.

## Run it

    npm install
    npm start

Open http://localhost:3000. Other people on your network can join at your machine's address.

- **Find a match** puts you in a public lobby. It starts after 20 seconds, or 4 seconds once eight people are in.
- **Make a private room** gives you a four-letter code to share. The host starts the match.
- **Fight bots** runs entirely in your browser.

Bots fill empty places, and take over for anyone who leaves mid-match. Anyone who arrives late takes over a living bot. If you have already died in a match, rejoining it only lets you watch.

## Controls

Everything happens at the mouse. Keys only choose which skills your two buttons hold.

- **Left click**: run there. Hold to keep running after the mouse.
- **Right click**: use your right skill. **Shift + left click**: use your left skill. Hold either to repeat.
- **Q W E R A S** put a skill on the right button, **1 to 6** on the left. Click a key label under the skill bar to change it.
- **Teleport** is the first skill (Q or 1) for every fighter. It is free and unlimited, and the main way to get around.
- **M** toggles sound.

**Name-locking:** press a skill while the mouse is on an enemy and keep holding. Every cast follows that enemy, wherever they or your mouse go, until you let go. While you hold you cannot run, teleport or change skill. The server enforces this.

On a phone: tap or drag to run, hold a skill to lock the nearest enemy, and Teleport takes you toward your last tap.

## Files

- `public/sim.js`: every rule and number. Shared by the server, the browser and the bots. Class stats are in `CLASSES`, effects in `fire()`.
- `server.js`: web server, lobbies, and the authoritative 30-steps-a-second match loop.
- `public/client.js`: input, movement prediction, drawing order, HUD, menus.
- `public/art.js`: all the artwork, drawn in code.

`npm test` checks the rules and the network. `npm run balance` plays 200 bot matches and prints win rates per class.

## Host it

Any host that runs Node and allows WebSockets works. `render.yaml` is ready for Render.
Run a single instance: rooms live in that process's memory.
