// Generated from sim.js by Tools/gen_data.js. Do not edit: change sim.js and run it again.
#pragma once

namespace lt
{
enum class Skill : int { Tele, Whirl, Vault, Slice, Lamp, Puddle, Bomb, Spout, Storm, Levi, Geyser, Tusk, Wave, Ammo, Count };
enum class Cls : int { Mill, Lamp, Sea, Fossil, Count };
enum class SolidKind : int { Ship, Chapel, House, Tower, Crypt, Tree };
inline constexpr const char* SkillIds[] = { "tele", "whirl", "vault", "slice", "lamp", "puddle", "bomb", "spout", "storm", "levi", "geyser", "tusk", "wave", "ammo" };
inline constexpr const char* ClsIds[] = { "mill", "lamp", "sea", "fossil" };
inline constexpr const char* SolidIds[] = { "ship", "chapel", "house", "tower", "crypt", "tree" };
struct SkillDef { Skill Id; const char8_t* Name; const char8_t* Text; double At, Cast, Cd; bool Move; };
struct ClassDef { Cls Id; const char8_t* Name; const char8_t* Role; const char8_t* Blurb; double Hp, Speed; int Left, Right, Skills; SkillDef S[5]; };
struct Solid { SolidKind Kind; double X, Y, A, Hw, Hh, H, B, R, Cos, Sin; };
inline constexpr ClassDef Classes[] = {
	{ Cls::Mill, u8"Riptide", u8"Spinning melee", u8"He took the blade from a drowned mill and never set it down.", 2350.0, 11.0, 3, 1, 4, {
		{ Skill::Tele, u8"Teleport", u8"Melt into water and appear at your mouse. No cost and no limit. On a locked enemy you always land right behind them, and the lock ends: click them again to follow.", 0.08, 0.48, 0.0, false },
		{ Skill::Whirl, u8"Mill turn", u8"Hold and steer the spin with your mouse. The blade cuts everyone in reach just over six times a second, always just as hard. Nothing can stun or stagger you while you spin, and starting to spin breaks you out of both. You travel a little slower than you run. Cannot be locked.", 0.0, 0.0, 0.0, true },
		{ Skill::Vault, u8"Vault", u8"Leap to the spot: slow and high over a distance, quick and low where you stand. The landing hurts anyone close, and jolts every enemy on the screen back a step.", 0.0, 0.0, 0.0, true },
		{ Skill::Slice, u8"Mill slice", u8"Heavy overhead swings at close range, almost three a second.", 0.2, 0.36, 0.0, false },
	} },
	{ Cls::Lamp, u8"Hydrokineticist", u8"Trap layer", u8"Keeps the storm in glass, and lets it out near people.", 2300.0, 11.0, 2, 1, 4, {
		{ Skill::Tele, u8"Teleport", u8"Melt into water and appear at your mouse. No cost and no limit. On a locked enemy you always land right behind them, and the lock ends: click them again to follow.", 0.08, 0.52, 0.0, false },
		{ Skill::Lamp, u8"Storm lamp", u8"Plant a lamp that shocks the nearest enemy. Five at most. They go out if you travel 56 tiles away.", 0.08, 0.24, 0.0, false },
		{ Skill::Puddle, u8"Live puddle", u8"A wide burst of charged water, as often as you like. Barely hurts, but stuns, and leaves enemies swirling for 4 seconds: every hit then holds them far longer.", 0.2, 0.52, 0.0, false },
		{ Skill::Bomb, u8"Waterbomb", u8"Lob a heavy shell of water into the air. The farther you throw it, the longer it takes to come down, so stand close.", 0.2, 0.52, 0.0, false },
	} },
	{ Cls::Sea, u8"Sea Channeler", u8"Storm caster", u8"The drowned taught her their prayers. The sea answers them.", 2750.0, 11.0, 2, 1, 5, {
		{ Skill::Tele, u8"Teleport", u8"Melt into water and appear at your mouse. No cost and no limit. On a locked enemy you always land right behind them, and the lock ends: click them again to follow.", 0.08, 0.52, 0.0, false },
		{ Skill::Spout, u8"Waterspout", u8"A slow, wandering column of black water. It tears at anyone it touches once a second, and bursts outward every 0.6 seconds, hitting everyone around it.", 0.2, 0.52, 0.0, false },
		{ Skill::Storm, u8"Drowning ring", u8"A storm of water circles you and batters anyone close. Lasts 25 seconds. Recast it before it ends and it never drops.", 0.2, 0.52, 0.0, false },
		{ Skill::Levi, u8"Leviathan", u8"Raise a sea monster twice your size. It crashes down wherever you teleport, then after a few seconds goes hunting nearby. Its body stops an Undertow and gets in the way of a Mill slice.", 0.2, 0.52, 5.0, false },
		{ Skill::Geyser, u8"Geyser", u8"The ground bursts under them. Light damage, but it holds them in place. Anyone still swirling from a live puddle is stunned outright.", 0.2, 0.52, 10.0, false },
	} },
	{ Cls::Fossil, u8"Floodmancer", u8"Water caster", u8"The flood took his whole parish. He taught it to give them back.", 1950.0, 11.0, 2, 1, 4, {
		{ Skill::Tele, u8"Teleport", u8"Melt into water and appear at your mouse. No cost and no limit. On a locked enemy you always land right behind them, and the lock ends: click them again to follow.", 0.08, 0.48, 0.0, false },
		{ Skill::Tusk, u8"Tide lance", u8"A long jet of water that hits brutally hard. Straight, and it pierces everyone in line.", 0.2, 0.48, 0.0, false },
		{ Skill::Wave, u8"Tidal wave", u8"A wide, breaking wave. Light damage, no recovery. It rolls slowly, and a very long way.", 0.2, 0.48, 0.0, false },
		{ Skill::Ammo, u8"Undertow", u8"A slow, heavy ball of churning water that hunts enemies for about 100 tiles, then bursts.", 0.2, 0.48, 0.0, false },
	} },
};
inline constexpr Solid Solids[] = {
	{ SolidKind::Ship, -85.33, -0.19, 1.64, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, -0.06914844865406194, 0.9976063813191737 },
	{ SolidKind::Ship, 85.33, 0.19, 4.781592653589793, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, 0.0691484486540616, -0.9976063813191737 },
	{ SolidKind::Ship, 30.97, 18.05, 2.09, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, -0.49618891270599885, 0.8682145834456126 },
	{ SolidKind::Ship, -30.97, -18.05, 5.231592653589793, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, 0.49618891270599874, -0.8682145834456126 },
	{ SolidKind::Ship, -37.01, -44.05, 1.87, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, -0.294759352997261, 0.955571516852944 },
	{ SolidKind::Ship, 37.01, 44.05, 5.011592653589793, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, 0.29475935299726086, -0.955571516852944 },
	{ SolidKind::Ship, -58.17, -15.56, 0.99, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, 0.5486898605815875, 0.8360259786005205 },
	{ SolidKind::Ship, 58.17, 15.56, 4.131592653589793, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, -0.5486898605815875, -0.8360259786005205 },
	{ SolidKind::Ship, -43.71, 77.98, 2.34, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, -0.695563326462902, 0.7184647930691261 },
	{ SolidKind::Ship, 43.71, -77.98, 5.481592653589793, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, 0.695563326462902, -0.7184647930691264 },
	{ SolidKind::Ship, 15.98, 65.92, 0.71, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, 0.7583618759905082, 0.6518337710215366 },
	{ SolidKind::Ship, -15.98, -65.92, 3.851592653589793, 7.0, 2.3, 4.0, 7.368174807915459, 0.0, -0.7583618759905083, -0.6518337710215366 },
	{ SolidKind::Chapel, -64.79, -46.11, 0.0, 5.6, 3.6, 6.5, 6.6573267908372955, 0.0, 1.0, 0.0 },
	{ SolidKind::Chapel, 64.79, 46.11, 3.141592653589793, 5.6, 3.6, 6.5, 6.6573267908372955, 0.0, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Chapel, 61.24, -42.62, 1.57, 5.6, 3.6, 6.5, 6.6573267908372955, 0.0, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::Chapel, -61.24, 42.62, 4.711592653589793, 5.6, 3.6, 6.5, 6.6573267908372955, 0.0, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::Chapel, -49.86, 13.36, 1.57, 5.6, 3.6, 6.5, 6.6573267908372955, 0.0, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::Chapel, 49.86, -13.36, 4.711592653589793, 5.6, 3.6, 6.5, 6.6573267908372955, 0.0, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::House, 16.29, -30.83, 1.57, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::House, -16.29, 30.83, 4.711592653589793, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::House, 34.61, 85.52, 0.0, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, 1.0, 0.0 },
	{ SolidKind::House, -34.61, -85.52, 3.141592653589793, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::House, 40.62, 65.49, 1.57, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::House, -40.62, -65.49, 4.711592653589793, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::House, 67.14, 65.43, 1.57, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::House, -67.14, -65.43, 4.711592653589793, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::House, 8.13, 31.24, 0.0, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, 1.0, 0.0 },
	{ SolidKind::House, -8.13, -31.24, 3.141592653589793, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::House, 83.44, -21.86, 1.57, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::House, -83.44, 21.86, 4.711592653589793, 3.5, 2.8, 4.6, 4.4821869662029945, 0.0, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::Tower, -17.71, 73.05, 0.0, 0.0, 0.0, 8.5, 2.6, 2.6, 1.0, 0.0 },
	{ SolidKind::Tower, 17.71, -73.05, 3.141592653589793, 0.0, 0.0, 8.5, 2.6, 2.6, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Tower, 13.64, -52.51, 0.0, 0.0, 0.0, 8.5, 2.6, 2.6, 1.0, 0.0 },
	{ SolidKind::Tower, -13.64, 52.51, 3.141592653589793, 0.0, 0.0, 8.5, 2.6, 2.6, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Tower, 17.06, -90.11, 0.0, 0.0, 0.0, 8.5, 2.6, 2.6, 1.0, 0.0 },
	{ SolidKind::Tower, -17.06, 90.11, 3.141592653589793, 0.0, 0.0, 8.5, 2.6, 2.6, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Crypt, -79.91, -20.4, 0.0, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, 1.0, 0.0 },
	{ SolidKind::Crypt, 79.91, 20.4, 3.141592653589793, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Crypt, 67.68, -67.07, 0.0, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, 1.0, 0.0 },
	{ SolidKind::Crypt, -67.68, 67.07, 3.141592653589793, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Crypt, 13.61, -13.77, 0.0, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, 1.0, 0.0 },
	{ SolidKind::Crypt, -13.61, 13.77, 3.141592653589793, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Crypt, -20.8, -1.09, 0.0, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, 1.0, 0.0 },
	{ SolidKind::Crypt, 20.8, 1.09, 3.141592653589793, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Crypt, 5.22, 12.59, 1.57, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::Crypt, -5.22, -12.59, 4.711592653589793, 2.7, 2.3, 3.3, 3.54682957019364, 0.0, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::Tree, -94.97, 14.16, 0.0, 0.0, 0.0, 0.0, 0.85, 0.85, 1.0, 0.0 },
	{ SolidKind::Tree, 94.97, -14.16, 3.141592653589793, 0.0, 0.0, 0.0, 0.85, 0.85, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Tree, -47.01, -78.54, 1.57, 0.0, 0.0, 0.0, 0.85, 0.85, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::Tree, 47.01, 78.54, 4.711592653589793, 0.0, 0.0, 0.0, 0.85, 0.85, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::Tree, -1.89, -79.6, 0.0, 0.0, 0.0, 0.0, 0.85, 0.85, 1.0, 0.0 },
	{ SolidKind::Tree, 1.89, 79.6, 3.141592653589793, 0.0, 0.0, 0.0, 0.85, 0.85, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Tree, -8.53, -48.27, 1.57, 0.0, 0.0, 0.0, 0.85, 0.85, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::Tree, 8.53, 48.27, 4.711592653589793, 0.0, 0.0, 0.0, 0.85, 0.85, -0.0007963267107331637, -0.9999996829318346 },
	{ SolidKind::Tree, -84.12, -33.11, 0.0, 0.0, 0.0, 0.0, 0.85, 0.85, 1.0, 0.0 },
	{ SolidKind::Tree, 84.12, 33.11, 3.141592653589793, 0.0, 0.0, 0.0, 0.85, 0.85, -1.0, 1.2246467991473532e-16 },
	{ SolidKind::Tree, -65.73, 0.26, 1.57, 0.0, 0.0, 0.0, 0.85, 0.85, 0.0007963267107332633, 0.9999996829318346 },
	{ SolidKind::Tree, 65.73, -0.26, 4.711592653589793, 0.0, 0.0, 0.0, 0.85, 0.85, -0.0007963267107331637, -0.9999996829318346 },
};
namespace Rec { inline constexpr double Whirl = 0.42, Slice = 0.7, Tusk = 0.5, Spout = 0.45, Zap = 0.15, Ammo = 0.3, Wave = -1.0, Storm = 0.06, Bomb = 0.5, Geyser = 0.4, Vault = 0.16; } // hit recovery, in seconds
namespace Tide { inline constexpr double Start = 60.0, End = 210.0, Gone = 240.0, Min = 9.0; }
namespace Levi { inline constexpr double Hp = 900.0, R = 0.95, Orbit = 1.35, Bite = 12.0, Every = 1.0, Reach = 2.2, Stomp = 20.0; }
namespace Leap { inline constexpr double Range = 11.0, Quick = 0.36, Slow = 0.94, Low = 0.9, High = 4.6, Push = 0.4; }
// How long a skill must wait before it can hurt the same target again. 0 means once per shot.
inline constexpr double HitDelay(Skill K)
{
	switch (K)
	{
	case Skill::Spout: return 1.0;
	default: return 0.0;
	}
}
inline constexpr double Arena = 105.0, Spawn = 38.0, SpinDmg = 120.0;
inline constexpr int Proto = 11, WinAt = 5;
}
