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
- `view/` is a small viewer that runs the game's own shader files (`Shaders/LtNight.ush`, `Shaders/LtSpells.ush`) on the processor, so the look can be judged before Unreal is opened. Run `build.sh` after any shader change, then `pack.py out.png [at=x,z zoom= heroes= fx=]`.

## Seeing the screens without Unreal
`Tools/screens/make.py` compiles the game's own display and menu code against small stand-ins for Unreal's types and draws any page as a picture. It is a check of layout and colour, not a picture of the running game.
