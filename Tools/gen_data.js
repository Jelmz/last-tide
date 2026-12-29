// Writes the numbers the Unreal game shares with the server (classes, map, tide) out of the Godot project's sim.js.
// node Tools/gen_data.js path/to/sim.js Source/LastTide/Rules/LtData.h
const fs = require('fs'), path = require('path'), S = require(path.resolve(process.argv[2]));
const cap = s => s[0].toUpperCase() + s.slice(1), n = v => { const s = String(v ?? 0); return /[.e]/.test(s) ? s : s + '.0'; };
const q = s => 'u8' + JSON.stringify(s ?? '').replace(/[^\x00-\x7f]/g, c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'));
const ids = [...new Set(S.CLASS_IDS.flatMap(c => S.CLASSES[c].skills.map(k => k.id)))], kinds = [...new Set(S.SOLIDS.map(o => o.kind))];
let o = `// Generated from sim.js by Tools/gen_data.js. Do not edit: change sim.js and run it again.\n#pragma once\n\nnamespace lt\n{\n`;
o += `enum class Skill : int { ${ids.map(cap).join(', ')}, Count };\nenum class Cls : int { ${S.CLASS_IDS.map(cap).join(', ')}, Count };\nenum class SolidKind : int { ${kinds.map(cap).join(', ')} };\n`;
o += `inline constexpr const char* SkillIds[] = { ${ids.map(i => `"${i}"`).join(', ')} };\ninline constexpr const char* ClsIds[] = { ${S.CLASS_IDS.map(i => `"${i}"`).join(', ')} };\ninline constexpr const char* SolidIds[] = { ${kinds.map(i => `"${i}"`).join(', ')} };\n`;
o += `struct SkillDef { Skill Id; const char8_t* Name; const char8_t* Text; double At, Cast, Cd; bool Move; };\nstruct ClassDef { Cls Id; const char8_t* Name; const char8_t* Role; const char8_t* Blurb; double Hp, Speed; int Left, Right, Skills; SkillDef S[5]; };\nstruct Solid { SolidKind Kind; double X, Y, A, Hw, Hh, H, B, R, Cos, Sin; };\n`;
o += `inline constexpr ClassDef Classes[] = {\n${S.CLASS_IDS.map(id => { const c = S.CLASSES[id]; return `\t{ Cls::${cap(id)}, ${q(c.name)}, ${q(c.role)}, ${q(c.blurb)}, ${n(c.hp)}, ${n(c.speed)}, ${c.left}, ${c.right}, ${c.skills.length}, {\n${c.skills.map(k => `\t\t{ Skill::${cap(k.id)}, ${q(k.name)}, ${q(k.text)}, ${n(k.at)}, ${n(k.cast)}, ${n(k.cd)}, ${!!k.move} },`).join('\n')}\n\t} },`; }).join('\n')}\n};\n`;
o += `inline constexpr Solid Solids[] = {\n${S.SOLIDS.map(s => `\t{ SolidKind::${cap(s.kind)}, ${['x', 'y', 'a', 'hw', 'hh', 'h', 'b', 'r', 'cos', 'sin'].map(k => n(s[k])).join(', ')} },`).join('\n')}\n};\n`;
o += `namespace Rec { inline constexpr double ${Object.entries(S.REC).map(([k, v]) => `${cap(k)} = ${n(v)}`).join(', ')}; } // hit recovery, in seconds\n`;
o += `namespace Tide { inline constexpr double ${Object.entries(S.TIDE).map(([k, v]) => `${cap(k)} = ${n(v)}`).join(', ')}; }\n`;
o += `namespace Levi { inline constexpr double ${Object.entries(S.PETS.levi).map(([k, v]) => `${cap(k)} = ${n(v)}`).join(', ')}; }\n`;
o += `namespace Leap { inline constexpr double ${Object.entries(S.VAULT).map(([k, v]) => `${cap(k)} = ${n(v)}`).join(', ')}; }\n`;
o += `// How long a skill must wait before it can hurt the same target again. 0 means once per shot.\ninline constexpr double HitDelay(Skill K)\n{\n\tswitch (K)\n\t{\n${Object.entries(S.HIT_DELAY).map(([k, v]) => `\tcase Skill::${cap(k)}: return ${n(v)};`).join('\n')}\n\tdefault: return 0.0;\n\t}\n}\n`;
o += `inline constexpr double Arena = ${n(S.ARENA)}, Spawn = ${n(S.SPAWN)}, SpinDmg = ${n(S.SPIN_DMG)};\ninline constexpr int Proto = ${S.PROTO}, WinAt = ${S.WIN_AT};\n}\n`;
fs.writeFileSync(process.argv[3], o);
