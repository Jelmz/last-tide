// Writes the numbers the game shares with the server (classes, map, tide) out of public/sim.js.
const fs = require('fs'), path = require('path'), S = require('../../public/sim.js');
fs.writeFileSync(path.join(__dirname, '../core/data.json'), JSON.stringify({ CLASSES: S.CLASSES, CLASS_IDS: S.CLASS_IDS, SOLIDS: S.SOLIDS, TIDE: S.TIDE, REC: S.REC, PETS: S.PETS, ARENA: S.ARENA, SPAWN: S.SPAWN, SPIN_DMG: S.SPIN_DMG, PROTO: S.PROTO, WIN_AT: S.WIN_AT }));
