# Riptide, light enough for a match
The approved Blender model (2.99 million triangles) cut to 99,496, on the game's own skeleton (152 joints, the same names and all 11 movements).
Order: `bind.py` stands the full model as the skeleton rests, `low.py` cuts it down and hangs the cloth on the game's strands, `bake.py` paints four 4K sheets, `maps.py` and `write.py` make the files in `Import/night/heroes`. `moves.py` compares every movement with the old fighter.
- `hero_mill_c` colour, `hero_mill_orm` shade / roughness / metal, `hero_mill_n` relief, `hero_mill_k` crew cloth / glow.
- In Unreal: `N_Forged` in `Tools/unreal/night.py`, drawn by `LtForged` in `Shaders/LtNight.ush`. NOT YET RUN IN UNREAL: checked only in the project's own viewer, which compiles the same shader file.
- The old sheets (`hero_mill.jpg`, `_s`, `_m`) stay until this has been seen in the game. The old model is in this branch's history.
- The haft behind his grip is 36 cm shorter than on the approved model, so it clears his body as he moves.
The scripts name the folders of the machine they were written on.
