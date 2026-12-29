"""Brings the fighters, the island's models and every texture into the project. Run by the editor:
UnrealEditor-Cmd LastTide.uproject -run=pythonscript -script=<this file> [-only=fighters,models,textures]
Models come without materials; look.py makes those and dresses the models by the name of each slot."""
import glob, os, time, unreal
HERE = 'C:/Lasttideunreal/LastTide/Import/'; GODOT = 'C:/Lasttideunreal/Reference/last-tide/game/art/'
lib = unreal.EditorAssetLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
def say(*a): unreal.log('LT ' + ' '.join(str(x) for x in a))
only = unreal.SystemLibrary.get_command_line().split('-only=')[-1].split()[0].split(',') if '-only=' in unreal.SystemLibrary.get_command_line() else ['fighters', 'models', 'shapes', 'textures']

unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Interchange', '/Game'], True)
def pipeline(name, **sets):
    path = '/Game/Tools/' + name
    if lib.does_asset_exist(path): lib.delete_asset(path)
    p = lib.duplicate_asset('/Interchange/Pipelines/DefaultGLTFAssetsPipeline', path)
    for where, vals in sets.items():
        o = p if where == 'top' else p.get_editor_property(where)
        for k, v in vals.items():
            try: o.set_editor_property(k, v)
            except Exception as e: say('PROPERTY', where, k, e)
    lib.save_asset(path); return p
def bring(file, dest, pipe):
    m = unreal.InterchangeManager.get_interchange_manager_scripted()
    src = unreal.InterchangeManager.create_source_data(file)
    q = unreal.ImportAssetParameters(); q.is_automated = True; q.replace_existing = True
    q.override_pipelines = [unreal.SoftObjectPath(pipe.get_path_name())]
    return m.import_asset(dest, src, q)

fighters = pipeline('PL_Fighter', material_pipeline=dict(import_materials=False),
    animation_pipeline=dict(import_animations=True, use30_hz_to_bake_bone_animation=False, custom_bone_animation_sample_rate=60),
    common_meshes_properties=dict(vertex_color_import_option=unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE, recompute_normals=False, recompute_tangents=True, use_high_precision_tangent_basis=True, use_full_precision_u_vs=True),
    mesh_pipeline=dict(create_physics_asset=False))
models = pipeline('PL_Model', material_pipeline=dict(import_materials=False), animation_pipeline=dict(import_animations=False),
    common_meshes_properties=dict(vertex_color_import_option=unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE, recompute_normals=False, recompute_tangents=True, use_full_precision_u_vs=True),
    mesh_pipeline=dict(combine_static_meshes=False, build_nanite=True, collision=False, generate_lightmap_u_vs=False))
t = time.time()
if 'fighters' in only:
    for f in sorted(glob.glob(HERE + 'fighters/*.glb')) + [GODOT + 'models/levi.glb', GODOT + 'models/trap.glb']:
        n = os.path.basename(f)[:-4]; bring(f, '/Game/Fighters/' + n, fighters); say('fighter', n, round(time.time() - t))
if 'models' in only:
    for f in sorted(glob.glob(GODOT + 'models/*.glb')):
        n = os.path.basename(f)[:-4]
        if n in ('fossil', 'lamp', 'mill', 'sea', 'levi', 'trap'): continue
        bring(f, '/Game/Island/' + n, models)
    say('models', round(time.time() - t))
if 'shapes' in only:
    flat = pipeline('PL_Shape', material_pipeline=dict(import_materials=False), animation_pipeline=dict(import_animations=False),
        common_meshes_properties=dict(vertex_color_import_option=unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE, recompute_normals=False, recompute_tangents=True, use_full_precision_u_vs=True),
        mesh_pipeline=dict(build_nanite=False, collision=False, generate_lightmap_u_vs=False))
    for f in sorted(glob.glob(HERE + 'shapes/*.glb')): bring(f, '/Game/Shapes/' + os.path.basename(f)[:-4], flat)
    say('shapes', [str(p).split('.')[-1] for p in lib.list_assets('/Game/Shapes', recursive=True)])
if 'textures' in only:
    C = unreal.TextureCompressionSettings
    def pic(file, dest, name, srgb=True, comp=C.TC_BC7, clamp=False, group=None):
        task = unreal.AssetImportTask(); task.filename = file; task.destination_path = dest; task.destination_name = name; task.automated = True; task.replace_existing = True; task.save = False
        tools.import_asset_tasks([task]); a = lib.load_asset(dest + '/' + name)
        if not a: say('MISSING', file); return
        a.set_editor_property('srgb', srgb); a.set_editor_property('compression_settings', comp)
        if clamp: a.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); a.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
        lib.save_asset(dest + '/' + name)
    for f in sorted(glob.glob(HERE + 'scans/*.*')):
        n, k = os.path.splitext(os.path.basename(f))[0].rsplit('_', 1)
        if k == 'd': pic(f, '/Game/Scans', n + '_d')
        elif k == 'n': pic(f, '/Game/Scans', n + '_n', False, C.TC_NORMALMAP)
        elif k == 'a': pic(f, '/Game/Scans', n + '_a', False, C.TC_MASKS)
        else: pic(f, '/Game/Scans', n + '_' + k, False, C.TC_GRAYSCALE if k == 'o' else C.TC_ALPHA)
    for c in ('fossil', 'lamp', 'mill', 'sea'): pic(GODOT + 'faces/%s.png' % c, '/Game/Fighters/faces', 'face_' + c, clamp=True)
    pic(GODOT + 'splat.png', '/Game/Island', 'splat', False, clamp=True); pic(GODOT + 'fx/sky.jpg', '/Game/Island', 'dusk')
    say('textures', round(time.time() - t))
if 'play' in only:
    import shutil
    for f in sorted(glob.glob(GODOT + 'icons/*.png')):
        task = unreal.AssetImportTask(); task.filename = f; task.destination_path = '/Game/Screen'; task.destination_name = 'i_' + os.path.basename(f)[:-4]; task.automated = True; task.replace_existing = True; tools.import_asset_tasks([task])
        a = lib.load_asset('/Game/Screen/i_' + os.path.basename(f)[:-4]); a.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON); a.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI); a.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SHARPEN0)
    for f in sorted(glob.glob(GODOT + 'snd/*.ogg')) + [HERE + 'sound/menu.ogg']:
        task = unreal.AssetImportTask(); task.filename = f; task.destination_path = '/Game/Sound'; task.destination_name = 's_' + os.path.basename(f)[:-4]; task.automated = True; task.replace_existing = True; tools.import_asset_tasks([task])
        a = lib.load_asset('/Game/Sound/s_' + os.path.basename(f)[:-4])
        if not a: say('NO SOUND', f); continue
        a.set_editor_property('looping', os.path.basename(f)[:-4] in ('ambience', 'whirl', 'menu'))
    os.makedirs('C:/Lasttideunreal/LastTide/Content/Fonts', exist_ok=True)
    for f in glob.glob(HERE + 'fonts/*'): shutil.copy(f, 'C:/Lasttideunreal/LastTide/Content/Fonts/')
    say('screen and sound', len(lib.list_assets('/Game/Screen')), len(lib.list_assets('/Game/Sound')))
lib.save_directory('/Game', only_if_is_dirty=True, recursive=True)
count = {}
for p in lib.list_assets('/Game', recursive=True):
    a = unreal.EditorAssetLibrary.find_asset_data(p); k = str(a.asset_class_path.asset_name); count[k] = count.get(k, 0) + 1
say('have', count)
for n in ('fossil', 'lamp', 'mill', 'sea', 'levi', 'trap'):
    for p in lib.list_assets('/Game/Fighters/' + n, recursive=True):
        a = lib.load_asset(p); k = a.get_class().get_name()
        if k == 'SkeletalMesh': say(p, [str(m.get_editor_property('material_slot_name')) for m in a.get_editor_property('materials')])
        if k == 'AnimSequence': say(p, round(a.get_play_length(), 3), unreal.AnimationLibrary.get_num_frames(a))
for p in lib.list_assets('/Game/Island/small', recursive=True): say(p, lib.load_asset(p).get_class().get_name())
for p in lib.list_assets('/Game/Island/chapel_0', recursive=True) + lib.list_assets('/Game/Island/grass_medium_01', recursive=True):
    a = lib.load_asset(p)
    if isinstance(a, unreal.StaticMesh): say(p, [str(m.get_editor_property('material_slot_name')) for m in a.get_editor_property('static_materials')], a.get_bounds().origin, a.get_bounds().box_extent)
say('finished', round(time.time() - t))
