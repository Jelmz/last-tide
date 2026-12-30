# The look the finished game aims for

Dark painted fantasy: the last of the sun, deep blue-green night, fire where people are, cold light where the dead are.
`target.jpg` is a mock-up drawn in Blender from the real match camera. It is not a picture of the game.

- `kit.py` meshes from plain numbers, and materials painted the way a painter works: a tone for each stone, broken brush colour, ink in the hollows, worn light on the edges.
- `art.py` the crypt, street lamp, trees, lilies, graves, anchor and plaza. Footprints match the rules in `LtData.h`.
- `heroes.py` the four fighters under the new light: ink-dark shade shapes, a warm key, a hot rim from the low sun, an ink line.
- `fx.py` skill effects as brushwork. `icon.py` skill icons made from them. `hud.py` the on-screen display.
- `scene.py` sets the plaza and a fight, `line.py` the four fighters up close, `finish.py` the glow and colours.

Needs `pip install bpy==5.3.1 scipy pillow`, a folder called `out`, and the Godot project beside this one.
Example: `python scene.py w=1280 spp=12 at=-3.6,-1.4 out=/full/path/out/a.exr && python finish.py out/a.exr out/a.png`

## Turning it into game art

- `town.py` houses, towers and chapels. `props.py` repaints the scanned props. `land.py` lays paving, earth, pools and plants from the island map.
- `bake.py NAME SIZE` drops faces nobody can see, unwraps, and bakes the painted colour into one texture. `batch.sh` and `batch2.sh` do all of them.
- `view/` is a small viewer that runs the game's own shader files (`Shaders/LtNight.ush`, `Shaders/LtSpells.ush`) on the processor, so the look can be judged before Unreal is opened. Run `build.sh` after any shader change, then `pack.py out.png [at=x,z zoom= heroes= fx=]`. `stage.py` stands one fighter in the menu's place (`who= eye= to= yaw= dusk=`), and `clip.py` a whirlwind on the dummy (`clip=1`).
- `menu_art.py` paints the name of the game (dry, drowned and its foam) and the strokes behind the menu into `Import/night/menu`.

## The four fighters
The bodies, skeletons and every movement come from `Import/fighters/*.glb`. What they wear is made here.

- `body.py` opens a fighter, changes proportions, takes parts off, puts parts on, and writes the file back with the same skeleton and movements.
- `sculpt.py` hair, armour, weapons and ornaments. `cloth.py` the painted cloth, piping and crests. `faces.js` and `crests.js` draw the faces and the badges (`node faces.js 2048`, `node crests.js`).
- `wear.py WHO view out.png [yaw zoom height]` shows one fighter in a few seconds. `sheet.sh` puts several views on one page.
- `finish_hero.py WHO 4096 4` drops hidden faces, unwraps, and paints everything onto one sheet: `hero_WHO.jpg` (lit colour), `_s.jpg` (shade colour), `_m.png` (red metal, green cloth in the crew's colour, blue hair or skin). The results go in `Import/night/heroes/`.
- `beasts.py` the Leviathan, Hydrokineticist's storm lamp and the straw man, made and finished the same way (`finish_hero.py levi 2048 3`).
- `trim.py in.glb -` lists small pieces of a finished fighter that hang in the air; `trim.py in.glb out.glb "[(x,y,z)]"` takes out the ones at those places.
- `check_moves.py WHO` compares every movement with the original: nothing may tear, no movement may be missing, feet stay on the ground.
- `posed.py out.png "WHO:MOVE:FRAME:YAW,..."` draws the finished files in any frame of any movement. `card.py WHO out.png` paints the portrait.

## Seeing the screens without Unreal
`Tools/screens/make.py` compiles the game's own display and menu code against small stand-ins for Unreal's types and draws any page as a picture. It is a check of layout and colour, not a picture of the running game.

## The mirror in the water

`python3 Tools/look/pools.py land.glb [picture]` finds the pools in the ground and writes `Source/LastTide/Game/LtPools.h`, so the game only draws the mirror while water is in sight. In the viewer, `mirror=1` shows it.

The launcher's background is the four of them on the shore, drawn by the viewer at twice its size: `pack.py shore.png w=3840 h=2160 ss=2 far=125 who=mill eye=-61.3,1.45,16.2 to=-65.55,2.05,9.75 at=-65.0,9.6 yaw=.95 'more=sea:-1.25:.75:-.1;fossil:1.5:.95:-.5;lamp:2.75:1.2:-.8'`, saved as `Tools/launcher/back.jpg`. `crowd.py` (`crowd=sea part=1 zoom=.42 at=2,3`) puts one fighter where three of the other crew's skills land, to see whether they can still be made out; `part` is how far the water has opened.
