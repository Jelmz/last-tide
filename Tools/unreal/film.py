"""Takes pictures of the island in the editor, from the same places as the Godot baselines.
UnrealEditor-Cmd LastTide.uproject /Game/Maps/Island -ExecutePythonScript="film.py" -RenderOffscreen -shots=play,near,face -size=1920x1080 -tag=a
Pictures land in Saved/Film as TAG_SHOT.png. -set="k=v;k=v" runs console commands first.
A shot named face@ShowFlag.Fog=0 is taken with that setting, which is then put back to 2 (as the game has it)."""
import math, os, unreal
line = unreal.SystemLibrary.get_command_line()
def arg(k, d): return line.split('-%s=' % k)[1].split('"')[0 if not line.split('-%s=' % k)[1].startswith('"') else 1].split(' -')[0].strip() if '-%s=' % k in line else d
def say(*a): unreal.log('LT ' + ' '.join(str(x) for x in a))
OUT = 'C:/Lasttideunreal/LastTide/Saved/Film/'; os.makedirs(OUT, exist_ok=True)
W, H = [int(x) for x in arg('size', '1920x1080').split('x')]; tag = arg('tag', 'a'); shots = arg('shots', 'play,near,face').split(',')
lib = unreal.EditorAssetLibrary; actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_set_viewport_realtime(True)
run = lambda c: unreal.SystemLibrary.execute_console_command(world, c)
for c in ('r.Shadow.Virtual.ResolutionLodBiasDirectional -2;r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving -2;r.Shadow.Virtual.SMRT.RayCountDirectional 0;r.Shadow.Virtual.SMRT.RayCountLocal 0;' + arg('set', '')).split(';'):
    if c: run(c.replace('=', ' '))
P0 = (-75.39, -46.11); TEAM = ((.050, .262, 1.0), (1.0, .061, .080))
poses = []
def fighter(cls, x, y, face, team, clip='idle', at=1.0, z=0.0):
    b = '/Game/Fighters/%s/%s/SkeletalMeshes/' % (cls, cls); a = actors.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(x * 100, y * 100, z), unreal.Rotator(roll=0, pitch=0, yaw=math.degrees(face) - 90)); c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(lib.load_asset(b + cls)); a.set_actor_scale3d(unreal.Vector(1.36, 1.36, 1.36)); an = lib.load_asset(b + cls + clip); unreal.LtTools.pose(c, an, at); poses.append((c, an, at))
    for i, v in enumerate(TEAM[team]): c.set_custom_primitive_data_float(i, v)
    return a
def look(eye, to, vfov):
    r = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*eye), unreal.Vector(*to)); cam.set_actor_location_and_rotation(unreal.Vector(*eye), r, False, True)
    cam.camera_component.set_editor_property('field_of_view', math.degrees(2 * math.atan(math.tan(math.radians(vfov / 2)) * W / H))); cam.camera_component.set_editor_property('constrain_aspect_ratio', False)
cam = actors.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 0)); X, Y = P0[0] * 100, P0[1] * 100
cast = [fighter('fossil', P0[0], P0[1], .9, 0), fighter('lamp', P0[0] + 3.2, P0[1] - 2.2, 1.6, 1)]
def off(dx, dy, h): return (X + dx * 100, Y + dy * 100, h * 100)
def aim(shot):
    if shot == 'play':
        k = 18 / (math.tan(math.radians(15)) * min(2, max(1.2, W / H))); look(off(.4545 * k, .4545 * k, .9 + .766 * k), off(0, 0, .9), 30)
    elif shot == 'near': look(off(6.5, 7.5, 3.4), off(.6, -.8, 1.7), 32)
    elif shot == 'face': look(off(2.6, 4.4, 2.7), off(0, 0, 2.1), 22)
    elif shot == 'low': look(off(-7, 9, 1.6), off(2, -8, 2.6), 40)
    elif shot == 'court': k = 18 / (math.tan(math.radians(15)) * 1.78); look((.4545 * k * 100, .4545 * k * 100, (.9 + .766 * k) * 100), (0, 0, 90), 30)
    elif shot == 'wide': look(off(38, 40, 26), off(-20, -30, 0), 40)
    elif shot == 'cast': look(off(5.2, 9.2, 2.3), off(5.2, 0, 1.6), 26)
state = dict(i=0, t=0, task=None)
if 'cast' in shots:
    for i, (c, f) in enumerate((('mill', 1.45), ('sea', 1.7))): cast.append(fighter(c, P0[0] + 5.6 + i * 2.6, P0[1] + .5, f, i))
def tick(dt):
    s = state; s['t'] += 1
    if s['t'] % 20 == 2: [unreal.LtTools.pose(*q) for q in poses]
    if s['i'] >= len(shots): unreal.unregister_slate_post_tick_callback(handle); say('finished'); unreal.SystemLibrary.quit_editor(); return
    shot, _, extra = shots[s['i']].partition('@')
    if s['task'] is None:
        if s['t'] == 1:
            if extra: run(extra.replace('=', ' '))
            aim(shot); unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).pilot_level_actor(cam); return
        left = unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets()
        if s['t'] < (260 if s['i'] == 0 else 60) or left: return
        run('r.TextureStreaming 0'); f = OUT + '%s_%s%s.png' % (tag, shot, '_' + extra.split('.')[-1].split('=')[0] if extra else '')
        if os.path.exists(f): os.remove(f)
        s['task'] = unreal.AutomationLibrary.take_high_res_screenshot(W, H, f, cam, False, False, unreal.ComparisonTolerance.LOW, '', 1.5); s['t'] = 0
    elif s['task'].is_task_done(): say('took', shot, extra); s['i'] += 1; run(extra.split('=')[0] + ' 2') if extra else None; s['t'] = 0; s['task'] = None
handle = unreal.register_slate_post_tick_callback(tick)
