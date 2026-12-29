"""Lays out the island in the dark painted look. Everything stands exactly where the rules and the Godot game have it.
UnrealEditor-Cmd LastTide.uproject -run=pythonscript -script=<this file> [-map=Night]"""
import json, math, random, unreal
lib = unreal.EditorAssetLibrary; rnd = random.Random(11); unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game'], True); line = unreal.SystemLibrary.get_command_line()
def say(*a): unreal.log('LT ' + ' '.join(str(x) for x in a))
HERE = 'C:/Lasttideunreal/LastTide/Import/'; MAP = '/Game/Maps/' + (line.split('-map=')[-1].split()[0].strip('"') if '-map=' in line else 'Night'); L = '/Game/Look/'
data = json.load(open(HERE + 'island.json')); grow = json.load(open(HERE + 'night/growth.json')); levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if lib.does_asset_exist(MAP): levels.load_level(MAP); [actors.destroy_actor(a) for a in actors.get_all_level_actors()]
else: levels.new_level(MAP)
def spawn(cls, name, at=(0, 0, 0), folder='World'): a = actors.spawn_actor_from_class(cls, unreal.Vector(*at), unreal.Rotator()); a.set_actor_label(name); a.set_folder_path(folder); return a
def give(o, **k):
    for n, v in k.items():
        try: o.set_editor_property(n, v)
        except Exception as e: say('PROPERTY', o.get_name(), n, str(e)[:140])
def place(t, k=1.): # three rows of a Godot matrix and a place: Godot's up is our z
    X, Y, Z, o = t[0:3], t[3:6], t[6:9], t[9:12]; f = lambda v: unreal.Plane(v[0] * k, v[2] * k, v[1] * k, 0); return unreal.Matrix(f(X), f(Z), f(Y), unreal.Plane(o[0] * 100, o[2] * 100, o[1] * 100, 1)).transform()
meshes = {}
for p in lib.list_assets('/Game/Night', recursive=True) + lib.list_assets('/Game/Shapes', recursive=True):
    q = p.split('.')[0].split('/')
    if 'StaticMeshes' in q: meshes.setdefault(q[3], {})[q[-1].lower()] = lib.load_asset(p)
def scatter(owner, m, at, shadow=True, far=0): return unreal.LtTools.scatter(owner, m, at, None, None, shadow, far) if m and at else None
ALL = unreal.LightingChannels(channel0=True, channel1=True, channel2=True); MOV = unreal.ComponentMobility.MOVABLE

# ---- Light: the last of the sun under broken cloud. The blue of the night is in the materials themselves (LtAir), so it costs nothing.
SUN = (-.55, -.72, .42); sun = spawn(unreal.DirectionalLight, 'Sun', (0, 0, 3000)); sun.set_actor_rotation(unreal.MathLibrary.make_rot_from_x(unreal.Vector(*[-v for v in SUN])), False); c = sun.get_component_by_class(unreal.DirectionalLightComponent); c.set_mobility(MOV)
give(c, intensity=7.5, light_color=unreal.Color(r=0xff, g=0x9a, b=0x5c), light_source_angle=.30, dynamic_shadow_distance_movable_light=9000, atmosphere_sun_light=False, volumetric_scattering_intensity=0., indirect_lighting_intensity=0., lighting_channels=ALL, light_function_material=lib.load_asset(L + 'N_Clouds'), light_function_fade_distance=100000.)
fog = spawn(unreal.ExponentialHeightFog, 'Mist', (0, 0, -100)); give(fog.get_component_by_class(unreal.ExponentialHeightFogComponent), fog_density=.012, fog_height_falloff=.10, fog_inscattering_luminance=unreal.LinearColor(.010, .045, .085, 1), start_distance=4600, fog_max_opacity=.75, fog_cutoff_distance=200000., enable_volumetric_fog=False)
ppv = spawn(unreal.PostProcessVolume, 'Grade'); ppv.set_editor_property('unbound', True); s = ppv.get_editor_property('settings')
# The film curve was fitted to the approved picture (Tools/look/view/fitfilm.py): on average it is within half a percent of it.
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=0., vignette_intensity=.34, motion_blur_amount=0., lens_flare_intensity=0., ambient_occlusion_intensity=0., expand_gamut=0., blue_correction=0.,
        film_slope=1.4, film_toe=.602, film_shoulder=.501, film_black_clip=0., film_white_clip=.014, tone_curve_amount=.872, color_saturation=unreal.Vector4(1.177, 1.177, 1.177, 1), color_contrast=unreal.Vector4(.6, .6, .6, 1), color_gamma=unreal.Vector4(1.035, 1.035, 1.035, 1),
        dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.NONE, reflection_method=unreal.ReflectionMethod.NONE,
        bloom_method=unreal.BloomMethod.BM_SOG, bloom_intensity=1., bloom_threshold=1., bloom_size_scale=1., bloom1_size=.6, bloom1_tint=unreal.LinearColor(0, 0, 0, 1), bloom2_size=1.25, bloom2_tint=unreal.LinearColor(.20, .20, .20, 1), bloom3_size=2.5, bloom3_tint=unreal.LinearColor(0, 0, 0, 1), bloom4_size=4.4, bloom4_tint=unreal.LinearColor(.16, .16, .16, 1), bloom5_size=9., bloom5_tint=unreal.LinearColor(0, 0, 0, 1), bloom6_size=14.4, bloom6_tint=unreal.LinearColor(.14, .14, .14, 1)).items():
    try: s.set_editor_property('override_' + k, True); s.set_editor_property(k, v)
    except Exception as e: say('GRADE', k, str(e)[:140])
ppv.set_editor_property('settings', s)

# ---- Ground, sea, sky
def plain(m, name, scale=1., shadow=False):
    if not m: say('NO MODEL', name); return
    a = spawn(unreal.StaticMeshActor, name); q = a.static_mesh_component; q.set_mobility(unreal.ComponentMobility.STATIC); q.set_static_mesh(m); a.set_actor_scale3d(unreal.Vector(scale, scale, scale)); q.set_cast_shadow(shadow); q.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); return a
land = meshes.get('land', {}); plain(land.get('earth'), 'Earth'); plain(land.get('flags'), 'Flagstones'); plain(land.get('pools'), 'Pools'); plain(meshes['sea']['sea'], 'Sea'); d = plain(meshes['dome']['dome'], 'Sky', 5200); d and d.static_mesh_component.set_editor_property('affect_dynamic_indirect_lighting', False)
for n, m in meshes.get('plaza', {}).items(): plain(m, 'Plaza ' + n, shadow=n == 'plaza')

# ---- What stands on it
owner, count, lost, lamps = {}, 0, set(), []
def dress(kind, file, parts, at):
    global count
    if kind not in owner: owner[kind] = spawn(unreal.Actor, kind.capitalize(), folder='Island')
    for n, m in parts.items(): scatter(owner[kind], m, at, shadow=not n.endswith(('_ink', '_glow')), far=0 if kind in ('crypt', 'chapel', 'house', 'tower', 'tree', 'street') else 7000); count += len(at)
for key, ts in data['models'].items():
    file, part = key.split('/'); kind = file.split('_')[0]; at = [place(t, .80 if kind == 'tree' else 1.) for t in ts]
    if kind in ('crypt', 'chapel', 'house', 'tower', 'tree', 'street'):
        f = 'street_lamp' if kind == 'street' else file
        if f not in meshes: lost.add(f); continue
        dress(kind, f, meshes[f], at)
        if kind == 'street': lamps += [(t[9] + t[0] * 1.07, t[11] + t[2] * 1.07, 2.35, 130., 'ff8c38', 12.) for t in ts]
    else:
        f = 'graves' if part.startswith('grave') else file; all_ = meshes.get(f)
        if not all_: lost.add(f); continue
        one = len([n for n in all_ if not n.endswith('_ink')]) == 1; mine = {n: m for n, m in all_.items() if one or n in (part.lower(), part.lower() + '_ink')}
        if mine: dress(kind, f, mine, at)
        else: lost.add(key)
say('standing', count, 'no model for', sorted(lost))

# ---- What grows
green = spawn(unreal.Actor, 'Meadow', folder='Growth'); g = meshes.get('growth', {})
def plant(kind, rows, shadow, far): [scatter(green, g.get('%s_%d' % (kind, k)), [unreal.Transform(unreal.Vector(x * 100, z * 100, -7), unreal.Rotator(roll=0, pitch=0, yaw=-a), unreal.Vector(q, q, q)) for x, z, a, q in rows[k::3]], shadow, far) for k in range(3)]
plant('tuft', grow['tufts'], False, 6800); plant('lily', grow['lilies'], True, 7500)
scatter(green, g.get('fallen'), [unreal.Transform(unreal.Vector(t[9] * 100, t[11] * 100, 4.5), unreal.Rotator(roll=rnd.uniform(-8, 8), pitch=rnd.uniform(-8, 8), yaw=rnd.uniform(0, 360)), unreal.Vector(*[rnd.uniform(.08, .14)] * 3)) for t in data['plants']['fallen_leaves']], False, 6000)

# ---- Fire where people are, cold light where the dead are
for l in data['lights']:
    if l['street'] or l['at'] == [0, 0, 0]: continue # thirteen at the middle of the map are the Godot game's spare lights for skills
    cold = l['color'] == '8ce6bf'; lamps.append((l['at'][0], l['at'][2], l['at'][1], l['energy'] * (9 if cold else 7), '22e8cc' if cold else 'ff8c38', l['range'] * 1.1))
for i, (x, y, z, cd, h, far) in enumerate(lamps):
    a = spawn(unreal.PointLight, 'Lamp %d' % i, (x * 100, y * 100, z * 100), 'Lamps'); c = a.get_component_by_class(unreal.PointLightComponent); c.set_mobility(MOV)
    give(c, use_inverse_squared_falloff=True, intensity_units=unreal.LightUnits.CANDELAS, intensity=cd, light_color=unreal.Color(r=int(h[0:2], 16), g=int(h[2:4], 16), b=int(h[4:6], 16)), attenuation_radius=far * 100, source_radius=4., soft_source_radius=10., cast_shadows=False, volumetric_scattering_intensity=0., indirect_lighting_intensity=0., max_draw_distance=6800., max_distance_fade_range=1000.) # channel 0 only: a body beside a lamp gets a drawn edge of its light instead of burning out
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); ok = unreal.EditorLoadingAndSavingUtils.save_map(w, MAP); say('FILE saved' if ok else 'FILE NOT SAVED', MAP, 'lamps', len(lamps), 'actors', len(actors.get_all_level_actors())); say('finished')
