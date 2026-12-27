# Last Tide

An isometric online 4v4 arena game. One life each. The sea closes in after 45 seconds, so every match ends.

## Run it

    npm install
    npm start

Open http://localhost:3000. Other people on your network can join at your machine's address.

- **Find a match** puts you in a public lobby. It starts after 20 seconds, or 4 seconds once eight people are in.
- **Make a private room** gives you a four-letter code to share. The host starts the match.
- **Fight bots** runs entirely in your browser.

Bots fill empty places, and take over for anyone who leaves mid-match.

## Controls

WASD or arrows to move, mouse to aim, left click, right click (or Space), Q and E for skills, M for sound.
On a phone: left stick to move, buttons for skills, attacks aim at the nearest enemy.

## Files

- `public/sim.js`: every rule and number. Shared by the server, the browser and the bots. Class stats are in `CLASSES`, effects in `cast()`.
- `server.js`: web server, lobbies, and the authoritative 30-steps-a-second match loop.
- `public/client.js`: input, movement prediction, drawing order, HUD, menus.
- `public/art.js`: all the artwork, drawn in code.

`npm test` checks the rules and the network. `npm run balance` plays 400 bot matches and prints win rates per class.

## Host it

Any host that runs Node and allows WebSockets works. `render.yaml` is ready for Render.
Run a single instance: rooms live in that process's memory.
