"""Lays the whole island out as /Game/Maps/Island: ground, sea, sky, light, every building, rock, plant and lamp, where the Godot game has them.
UnrealEditor-Cmd LastTide.uproject -run=pythonscript -script=<this file>"""
import json, math, random, unreal
lib = unreal.EditorAssetLibrary; rnd = random.Random(11)
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game'], True)
def say(*a): unreal.log('LT ' + ' '.join(str(x) for x in a))
HERE = 'C:/Lasttideunreal/LastTide/Import/'; MAP = '/Game/Maps/Island'
data = json.load(open(HERE + 'island.json')); levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if lib.does_asset_exist(MAP): levels.load_level(MAP); [actors.destroy_actor(a) for a in actors.get_all_level_actors()]
else: levels.new_level(MAP)

def spawn(cls, name, at=(0, 0, 0), rot=(0, 0, 0), folder='World'):
    a = actors.spawn_actor_from_class(cls, unreal.Vector(*at), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])); a.set_actor_label(name); a.set_folder_path(folder); return a
def V(x, y, z): return unreal.Vector(x * 100, z * 100, y * 100) # Godot's up is our z
def place(t, grow=1.0):
    X, Y, Z = t[0:3], t[3:6], t[6:9]; f = lambda v: unreal.Plane(v[0] * grow, v[2] * grow, v[1] * grow, 0); o = t[9:12]
    return unreal.Matrix(f(X), f(Z), f(Y), unreal.Plane(o[0] * 100, o[2] * 100, o[1] * 100, 1)).transform()
meshes = {}
for p in lib.list_assets('/Game/Island', recursive=True) + lib.list_assets('/Game/Shapes', recursive=True):
    q = p.split('.')[0].split('/')
    if 'StaticMeshes' in q: meshes[(q[3], q[-1].lower())] = lib.load_asset(p)
def mesh(file, part):
    m = meshes.get((file, part.lower())) or meshes.get((file, file.lower()))
    if not m:
        all_ = [v for (f, _), v in meshes.items() if f == file]; m = all_[0] if len(all_) == 1 else None
    if not m: say('NO MODEL', file, part)
    return m
S = lambda n: lib.load_asset('/Game/Look/Surfaces/' + n)
def scatter(owner, m, at, mat=None, shadow=True, far=0): return unreal.LtTools.scatter(owner, m, at, mat, None, shadow, far) if m and at else None

BOTH = unreal.LightingChannels(channel0=True, channel1=True, channel2=True) # 0 is the island, 1 is whoever walks on it, 2 is the lamp posts
# ---- Light: a low sun from the left, a violet sky for the shade, mist over the water
import_sun = unreal.Vector(-.62, .42, .52)
world = lib.load_asset('/Game/Look/World')
for v in world.get_editor_property('vector_parameters'):
    if str(v.get_editor_property('parameter_name')) == 'ToSun': c = v.get_editor_property('default_value'); import_sun = unreal.Vector(c.r, c.g, c.b)
aim = unreal.MathLibrary.make_rot_from_x(unreal.Vector(-import_sun.x, -import_sun.y, -import_sun.z))
sun = spawn(unreal.DirectionalLight, 'Sun', (0, 0, 3000)); sun.set_actor_rotation(aim, False); c = sun.get_component_by_class(unreal.DirectionalLightComponent)
c.set_mobility(unreal.ComponentMobility.MOVABLE)
for k, v in dict(intensity=5.6, light_color=unreal.Color(r=255, g=217, b=180), light_source_angle=.18, dynamic_shadow_distance_movable_light=12000, atmosphere_sun_light=False, volumetric_scattering_intensity=1.6, indirect_lighting_intensity=1.2, lighting_channels=BOTH).items(): c.set_editor_property(k, v)
# The shade is lit too: a broad violet light from the player's side, with no shadow of its own.
fill = spawn(unreal.DirectionalLight, 'Shade', (0, 0, 2800)); fill.set_actor_rotation(unreal.MathLibrary.make_rot_from_x(unreal.Vector(-.40, -.62, -.68)), False); c = fill.get_component_by_class(unreal.DirectionalLightComponent); c.set_mobility(unreal.ComponentMobility.MOVABLE)
for k, v in dict(intensity=.80, light_color=unreal.Color(r=164, g=164, b=246), cast_shadows=False, atmosphere_sun_light=False, volumetric_scattering_intensity=0., specular_scale=0., forward_shading_priority=-1, lighting_channels=BOTH).items(): c.set_editor_property(k, v)
sky = spawn(unreal.SkyLight, 'Sky light'); c = sky.get_component_by_class(unreal.SkyLightComponent); c.set_mobility(unreal.ComponentMobility.MOVABLE)
for k, v in dict(real_time_capture=True, intensity=.88, light_color=unreal.Color(r=200, g=204, b=250), lower_hemisphere_is_black=False).items(): c.set_editor_property(k, v)
fog = spawn(unreal.ExponentialHeightFog, 'Mist', (0, 0, -100)); c = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
for k, v in dict(fog_density=.016, fog_height_falloff=.12, fog_inscattering_luminance=unreal.LinearColor(.52, .22, .28, 1), start_distance=4500, fog_max_opacity=.80, fog_cutoff_distance=200000., directional_inscattering_exponent=6., directional_inscattering_luminance=unreal.LinearColor(.45, .20, .12, 1), enable_volumetric_fog=True, volumetric_fog_distance=9000, volumetric_fog_extinction_scale=.45, volumetric_fog_scattering_distribution=.35, volumetric_fog_albedo=unreal.Color(r=235, g=205, b=235)).items():
    try: c.set_editor_property(k, v)
    except Exception as e: say('FOG', k, e)
ppv = spawn(unreal.PostProcessVolume, 'Grade'); ppv.set_editor_property('unbound', True); s = ppv.get_editor_property('settings')
for k, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=0., bloom_intensity=.45, bloom_threshold=1.0, vignette_intensity=.22, motion_blur_amount=0., lens_flare_intensity=0., ambient_occlusion_intensity=.0,
        film_slope=.80, film_toe=.30, film_shoulder=.24, film_black_clip=0., film_white_clip=.02, expand_gamut=.0, blue_correction=.0, tone_curve_amount=.65, color_saturation=unreal.Vector4(1.14, 1.14, 1.14, 1), color_contrast=unreal.Vector4(1.10, 1.10, 1.10, 1),
        lumen_scene_lighting_quality=2., lumen_final_gather_quality=2., lumen_reflection_quality=1.).items():
    try: s.set_editor_property('override_' + k, True); s.set_editor_property(k, v)
    except Exception as e: say('GRADE', k, str(e)[:160])
ppv.set_editor_property('settings', s)
def plain(m, name, scale=1.0, shadow=False):
    a = spawn(unreal.StaticMeshActor, name); q = a.static_mesh_component; q.set_mobility(unreal.ComponentMobility.STATIC); q.set_static_mesh(m); a.set_actor_scale3d(unreal.Vector(scale, scale, scale)); q.set_cast_shadow(shadow); q.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); return a
plain(mesh('ground', 'ground'), 'Ground', shadow=False); plain(mesh('sea', 'sea'), 'Sea'); d = plain(mesh('dome', 'dome'), 'Sky', 5200); d.static_mesh_component.set_editor_property('affect_dynamic_indirect_lighting', False)

# ---- What stands on it
n = 0; owner = {}
for key, ts in data['models'].items():
    file, part = key.split('/'); kind = file.split('_')[0]
    if kind not in owner: owner[kind] = spawn(unreal.Actor, kind.capitalize(), folder='Island')
    at = [place(t) for t in ts]
    if file.startswith('tree'): pass
    c = scatter(owner[kind], mesh(file, part), at)
    if c: n += len(at)
    if c and kind == 'street': c.set_lighting_channels(False, False, True) # a post stands outside its own light, or it would throw a hard strip on the ground beside it
say('models', n)
plants = spawn(unreal.Actor, 'Plants', folder='Growth'); g = data['plants']
half = lambda ts, k: [place([c * (1.0 if i > 8 else .92) for i, c in enumerate(t)]) for i_, t in enumerate(ts) if i_ % 2 == k]
scatter(plants, mesh('growth', 'grass_a'), half(g['grass'], 0), S('I_grass'), True, 7500); scatter(plants, mesh('growth', 'grass_b'), half(g['grass'], 1), S('I_grass'), True, 7500)
scatter(plants, mesh('growth', 'nettle'), [place(t) for t in g['nettle']], S('I_nettle'), True, 8000); scatter(plants, mesh('growth', 'fern'), [place(t) for t in g['fern']], S('I_fern'), True, 8000)
lawn = json.load(open(HERE + 'shapes/lawn.json')); beds = ([], [])
for i in range(0, len(lawn), 4): x, y, a, k = lawn[i:i + 4]; beds[(i // 4) % 2].append(unreal.Transform(unreal.Vector(x * 100, y * 100, 0), unreal.Rotator(roll=0, pitch=0, yaw=a), unreal.Vector(k, k, k)))
turf = spawn(unreal.Actor, 'Lawn', folder='Growth'); scatter(turf, mesh('growth', 'lawn_a'), beds[0], S('I_lawn'), False, 6500); scatter(turf, mesh('growth', 'lawn_b'), beds[1], S('I_lawn'), False, 6500)
balls = ([], []); leaves = spawn(unreal.Actor, 'Leaves', folder='Growth')
for i, (x, y, z, r) in enumerate(data['clumps']): balls[i % 2].append(unreal.Transform(V(x, y, z), unreal.Rotator(roll=rnd.uniform(-12, 12), pitch=rnd.uniform(-12, 12), yaw=rnd.uniform(0, 360)), unreal.Vector(r * 1.08, r * 1.08, r * 1.08)))
for i, k in enumerate(('ball_a', 'ball_b')): scatter(leaves, mesh('leaves', k), balls[i], S('I_leaf'), False, 0)
# Thousands of leaves would throw speckles. An unseen solid crown inside them throws one clean, drawn shadow instead.
puffs = []
for x, y, z, r in data['clumps']:
    puffs.append((x, y, z, r * 1.45, r * 1.3))
    for j in range(9): a = j * .698 + rnd.uniform(-.3, .3); d = r * rnd.uniform(.62, .86); s_ = r * rnd.uniform(.42, .74); puffs.append((x + math.cos(a) * d, y + rnd.uniform(-.25, .25) * r, z + math.sin(a) * d, s_, s_ * .9))
crown = scatter(leaves, lib.load_asset('/Engine/BasicShapes/Sphere'), [unreal.Transform(V(x, y, z), unreal.Rotator(), unreal.Vector(w_, w_, h_)) for x, y, z, w_, h_ in puffs], None, True, 0)
crown.set_editor_property('cast_hidden_shadow', True); crown.set_visibility(False); crown.set_editor_property('hidden_in_game', True)
scatter(leaves, mesh('leaves', 'fallen'), [unreal.Transform(V(t[9], .02, t[11]), unreal.Rotator(roll=rnd.uniform(-9, 9), pitch=rnd.uniform(-9, 9), yaw=rnd.uniform(0, 360)), unreal.Vector(*[rnd.uniform(.10, .17)] * 3)) for t in g['fallen_leaves']], S('I_leaf'), False, 6000)

data['lights'] = [l for l in data['lights'] if l['at'] != [0, 0, 0]] # thirteen of them are the Godot game's spare lights for skills, all waiting switched off at the middle of the map
for i, l in enumerate(data['lights']):
    out = .34 if l['street'] else 0. # a street lamp's light hangs just outside the post, on the side you see, or the post would shut it in
    h = 'ffa552' if l['street'] else l['color'].replace('ff8533', 'ff9a48'); a = spawn(unreal.PointLight, 'Lamp %d' % i, [(l['at'][0] + out) * 100, (l['at'][2] + out) * 100, (l['at'][1] - out) * 100], folder='Lamps'); c = a.get_component_by_class(unreal.PointLightComponent); c.set_mobility(unreal.ComponentMobility.MOVABLE)
    street = l['street']; own = .80 if street else .62; h = ''.join('%02x' % round(int(h[i:i + 2], 16) * own + 255 * (1 - own)) for i in (0, 2, 4)) # a lamp lights a wall paler than its flame
    for k, v in dict(use_inverse_squared_falloff=False, light_falloff_exponent=2.6 if street else 3., max_draw_distance=6800., max_distance_fade_range=1000., intensity=l['energy'] * (1.35 if street else 1.3), light_color=unreal.Color(r=int(h[0:2], 16), g=int(h[2:4], 16), b=int(h[4:6], 16)), attenuation_radius=l['range'] * (95 if street else 105), source_radius=3., cast_shadows=street or l['energy'] > 2.5, volumetric_scattering_intensity=1.5 if street else .8).items(): c.set_editor_property(k, v)
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); ok = unreal.EditorLoadingAndSavingUtils.save_map(w, MAP); say('FILE saved' if ok else 'FILE NOT SAVED', w.get_path_name()); say('actors', len(actors.get_all_level_actors())); say('finished')
