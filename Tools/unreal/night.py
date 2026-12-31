"""The dark painted look: brings in the baked art and makes every material from the shader files the viewer shares (Shaders/LtNight.ush, LtSpells.ush).
UnrealEditor-Cmd LastTide.uproject -run=pythonscript -script=<this file> [-night=bring,textures,masters,instances,dress]"""
import glob, json, os, re, time, unreal
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Interchange', '/Game'], True)
line = unreal.SystemLibrary.get_command_line(); only = line.split('-night=')[-1].split()[0].strip('"').split(',') if '-night=' in line else ['bring', 'textures', 'masters', 'instances', 'dress']
def say(*a): unreal.log('LT ' + ' '.join(str(x) for x in a))
def lin(h): f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; return [f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
HERE = 'C:/Lasttideunreal/LastTide/Import/night/'; N_ = '/Game/Night/'; L = '/Game/Look/'; t0 = time.time()

# ---- The models and the pictures
if 'bring' in only:
    def pipeline(name, nanite):
        path = '/Game/Tools/' + name
        if lib.does_asset_exist(path): lib.delete_asset(path)
        p = lib.duplicate_asset('/Interchange/Pipelines/DefaultGLTFAssetsPipeline', path)
        for where, vals in dict(material_pipeline=dict(import_materials=False), animation_pipeline=dict(import_animations=False), mesh_pipeline=dict(combine_static_meshes=False, build_nanite=nanite, collision=False, generate_lightmap_u_vs=False),
                common_meshes_properties=dict(recompute_normals=False, recompute_tangents=True, use_full_precision_u_vs=True)).items():
            for k, v in vals.items():
                try: p.get_editor_property(where).set_editor_property(k, v)
                except Exception as e: say('PROPERTY', where, k, e)
        lib.save_asset(path); return p
    solid, thin = pipeline('PL_Night', True), pipeline('PL_NightThin', False); body = pipeline('PL_Hero', False)
    for where, vals in dict(animation_pipeline=dict(import_animations=True, use30_hz_to_bake_bone_animation=False, custom_bone_animation_sample_rate=60), mesh_pipeline=dict(create_physics_asset=False), common_meshes_properties=dict(use_high_precision_tangent_basis=True)).items():
        for k, v in vals.items(): body.get_editor_property(where).set_editor_property(k, v)
    lib.save_asset('/Game/Tools/PL_Hero'); man = unreal.InterchangeManager.get_interchange_manager_scripted()
    for f in sorted(glob.glob(HERE + 'heroes/*.glb')): # the four fighters, with every movement
        n = os.path.basename(f)[:-4]; q = unreal.ImportAssetParameters(); q.is_automated = True; q.replace_existing = True; q.override_pipelines = [unreal.SoftObjectPath(body.get_path_name())]; man.import_asset('/Game/Heroes/' + n, unreal.InterchangeManager.create_source_data(f), q); say('hero', n, round(time.time() - t0))
    for f in sorted(glob.glob(HERE + '*.glb')):
        n = os.path.basename(f)[:-4]; q = unreal.ImportAssetParameters(); q.is_automated = True; q.replace_existing = True; q.override_pipelines = [unreal.SoftObjectPath((thin if n in ('land', 'growth') else solid).get_path_name())]
        man.import_asset(N_ + n, unreal.InterchangeManager.create_source_data(f), q); say('model', n, round(time.time() - t0))
    for d in ('/Game/Heroes', '/Game/Night'): lib.save_directory(d, only_if_is_dirty=True, recursive=True) # the movements and the skeletons too
if 'textures' in only:
    C = unreal.TextureCompressionSettings
    for f in sorted(glob.glob(HERE + '*.jpg') + glob.glob(HERE + '*.png') + glob.glob(HERE + 'heroes/*.jpg') + glob.glob(HERE + 'heroes/*.png')):
        n = os.path.splitext(os.path.basename(f))[0]; task = unreal.AssetImportTask(); task.filename = f; task.destination_path = N_ + 'tex'; task.destination_name = n; task.automated = True; task.replace_existing = True; task.save = False; tools.import_asset_tasks([task]); a = lib.load_asset(N_ + 'tex/' + n)
        if not a: say('MISSING', f); continue
        data = n in ('brush', 'map', 'shade') or n.endswith(('_m', '_orm', '_k')) or n.startswith('hero_') and n.endswith('_n'); a.set_editor_property('srgb', not data); a.set_editor_property('compression_settings', C.TC_NORMALMAP if n.startswith('hero_') and n.endswith('_n') else C.TC_BC7)
        if n.startswith('hero_') and n.endswith('_n'): a.set_editor_property('flip_green_channel', True) # painted the glTF way up
        if n in ('map', 'shade') or n.startswith('face_'): a.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); a.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
        lib.save_asset(N_ + 'tex/' + n)
    for f in sorted(glob.glob(HERE + 'icons/*.png') + glob.glob(HERE + 'menu/*.png')): # the pictures of the skills, the portraits and the painted pieces of the menu
        n = 'i_' + os.path.basename(f)[:-4]; task = unreal.AssetImportTask(); task.filename = f; task.destination_path = '/Game/Screen'; task.destination_name = n; task.automated = True; task.replace_existing = True; task.save = False; tools.import_asset_tasks([task]); a = lib.load_asset('/Game/Screen/' + n)
        a.set_editor_property('compression_settings', C.TC_EDITOR_ICON); a.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_SHARPEN0); a.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI); lib.save_asset('/Game/Screen/' + n)
    import shutil; os.makedirs('C:/Lasttideunreal/LastTide/Content/Cursors', exist_ok=True); [shutil.copy(f, 'C:/Lasttideunreal/LastTide/Content/Cursors/') for f in glob.glob(HERE + 'cursors/*.png')] # plain pictures: Windows draws these itself
    say('textures', round(time.time() - t0))
T = lambda n: lib.load_asset(N_ + 'tex/' + n)

# ---- What every material may ask of the world
def world():
    path = L + 'World'; c = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('World', L[:-1], unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); vec, sc = [], []; had = {str(v.get_editor_property('parameter_name')): v for v in c.get_editor_property('vector_parameters')}
    for n, v in (('ToSun', (-.55, -.72, .42, 0)), ('Hero', (0, 0, -99999, 0)), ('Aim', (0, 0, -99999, 0)), ('RimWarm', (1.0, .52, .26, 0)), ('RimCool', (.18, .55, .85, 0))): q = had.get(n) or unreal.CollectionVectorParameter(); q.set_editor_property('parameter_name', n); q.set_editor_property('default_value', unreal.LinearColor(*v)); vec.append(q)
    c.set_editor_property('vector_parameters', vec)
    has = {str(v.get_editor_property('parameter_name')): v for v in c.get_editor_property('scalar_parameters')}
    for n, v in (('Tide', 106.), ('Mirror', 0.)): q = has.get(n) or unreal.CollectionScalarParameter(); q.set_editor_property('parameter_name', n); q.set_editor_property('default_value', v); sc.append(q)
    c.set_editor_property('scalar_parameters', sc)
    lib.save_loaded_asset(c, False); return c
WORLD = world()
def mirror(): # what the camera under the water paints on. The game gives it its real size.
    if lib.does_asset_exist(L + 'Mirror'): return lib.load_asset(L + 'Mirror')
    r = tools.create_asset('Mirror', L[:-1], unreal.TextureRenderTarget2D, unreal.TextureRenderTargetFactoryNew()); [r.set_editor_property(k, v) for k, v in dict(render_target_format=unreal.TextureRenderTargetFormat.RTF_RGBA16F, size_x=960, size_y=540, clear_color=unreal.LinearColor(0, 0, 0, 0), auto_generate_mips=False, address_x=unreal.TextureAddress.TA_CLAMP, address_y=unreal.TextureAddress.TA_CLAMP).items()]
    lib.save_loaded_asset(r, False); return r
MIRROR = mirror()
class Mat:
    """A few short words for drawing a material's graph."""
    def __init__(s, name, **props):
        path = L + name; s.y = 0; s.name = name
        if lib.does_asset_exist(path): s.m = lib.load_asset(path); mel.delete_all_material_expressions(s.m)
        else: s.m = tools.create_asset(name, L[:-1], unreal.Material, unreal.MaterialFactoryNew())
        base = dict(shading_model=unreal.MaterialShadingModel.MSM_DEFAULT_LIT, blend_mode=unreal.BlendMode.BLEND_OPAQUE, two_sided=False, tangent_space_normal=True, used_with_nanite=True, used_with_instanced_static_meshes=True); base.update(props)
        for k, v in base.items(): s.m.set_editor_property(k, v)
    def add(s, kind, **props):
        e = mel.create_material_expression(s.m, getattr(unreal, 'MaterialExpression' + kind), -900, s.y); s.y += 110
        for k, v in props.items(): e.set_editor_property(k, v)
        return e
    def num(s, name, v, slot=None):
        e = s.add('ScalarParameter', parameter_name=name, default_value=v)
        if slot is not None: e.set_editor_property('use_custom_primitive_data', True); e.set_editor_property('primitive_data_index', slot)
        return e
    def col(s, name, v, slot=None):
        e = s.add('VectorParameter', parameter_name=name, default_value=unreal.LinearColor(*v, 1))
        if slot is not None: e.set_editor_property('use_custom_primitive_data', True); e.set_editor_property('primitive_data_index', slot)
        return e
    def pic(s, name, t, kind='COLOR', uv=None):
        e = s.add('TextureSampleParameter2D', parameter_name=name, texture=t, sampler_type=getattr(unreal.MaterialSamplerType, 'SAMPLERTYPE_' + kind)); e.set_editor_property('sampler_source', unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        if uv: s.link(uv, '', e, 'UVs')
        return e
    def obj(s, name, t): return s.add('TextureObjectParameter', parameter_name=name, texture=t, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    def know(s, name): e = s.add('CollectionParameter'); e.set_editor_property('collection', WORLD); e.set_editor_property('parameter_name', name); return e
    def link(s, a, out, b, into):
        if not mel.connect_material_expressions(a, out, b, into): say('NOT JOINED', s.name, a.get_class().get_name(), out, '->', into, [str(x) for x in mel.get_material_expression_input_names(b)])
    def code(s, text, kind='FLOAT3', more={}, **ins):
        e = s.add('Custom', code='SamplerState S = View.MaterialTextureBilinearWrapedSampler; ' + text, output_type=getattr(unreal.CustomMaterialOutputType, 'CMOT_' + kind), include_file_paths=['/Lt/LtFx.ush', '/Lt/LtNight.ush', '/Lt/LtSpells.ush']); q, o = [], []
        for k in ins: i = unreal.CustomInput(); i.set_editor_property('input_name', k); q.append(i)
        e.set_editor_property('inputs', q)
        for k, t in more.items(): i = unreal.CustomOutput(); i.set_editor_property('output_name', k); i.set_editor_property('output_type', getattr(unreal.CustomMaterialOutputType, 'CMOT_' + t)); o.append(i)
        e.set_editor_property('additional_outputs', o)
        for k, a in ins.items(): s.link(a[0], a[1], e, k) if isinstance(a, tuple) else s.link(a, '', e, k)
        return e
    def out(s, a, prop, name=''):
        if isinstance(a, tuple): a, name = a
        if not mel.connect_material_property(a, name, getattr(unreal.MaterialProperty, 'MP_' + prop)): say('NOT JOINED', s.name, prop)
    def surface(s, **k):
        for n, p in dict(color='BASE_COLOR', rough='ROUGHNESS', spec='SPECULAR', glow='EMISSIVE_COLOR', normal='NORMAL', move='WORLD_POSITION_OFFSET', cut='OPACITY_MASK').items():
            if n in k: s.out(k[n], p)
        return s
    def done(s): mel.layout_material_expressions(s.m); mel.recompile_material(s.m); lib.save_loaded_asset(s.m, False); say('made', s.name, 'errors:', [str(x) for x in mel.get_material_compile_errors(s.m)] if hasattr(mel, 'get_material_compile_errors') else '?')
UNLIT = dict(shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
SURF = dict(Rough='FLOAT1', Spec='FLOAT1', Norm='FLOAT3', Glow='FLOAT3'); GIVE = 'Rough = s.rough; Spec = s.spec; Norm = s.normal; Glow = s.glow + LtAir(s.color, s.normal); return s.color;'

if 'masters' in only:
    seen = lambda m: dict(Scr=m.add('ScreenPosition'), Show=m.know('Mirror'), Mirror=m.obj('Mirror', MIRROR)) # the mirror, where this spot is on the screen, and whether there is one
    BR = lambda m: m.obj('Brush', T('brush')); W = lambda m: m.add('WorldPosition'); NV = lambda m: m.add('VertexNormalWS'); UV = lambda m, i=0: m.add('TextureCoordinate', coordinate_index=i); VC = 'float4 vc = float4(A, B); float3 wp = WP * .01; '
    m = Mat('N_Baked'); p = m.pic('Paint', T('crypt_0'), uv=UV(m)); m.surface(color=p, rough=m.num('Rough', .75), spec=m.num('Specular', .35), glow=m.code('return LtAir(C, normalize(N));', C=p, N=NV(m))).done()
    m = Mat('N_Ink', **UNLIT); m.surface(glow=m.code('return LtHex(0x06050e);')).done()
    m = Mat('N_Glow', **UNLIT); m.surface(glow=m.code('float f = 1 - saturate(dot(normalize(N), Parameters.CameraVector)); return lerp(Core, Edge, smoothstep(.1, .8, f)) * K * (.94 + .06 * sin(View.GameTime * 7 + WP.x));', N=NV(m), WP=W(m), Core=m.col('Core', lin('d8fff0')), Edge=m.col('Edge', lin('18d8c0')), K=m.num('Glow', 9))).done()
    for name, call, more in (('N_Flags', 'float sh = Shade.Sample(S, wp.xy / 260 + .5).r; LtSurf s = LtFlags(wp, normalize(N), vc, sh, Brush, S); ', dict(Shade='shade')), ('N_Earth', 'float2 q = wp.xy / 260 + .5; LtSurf s = LtEarth(wp, normalize(N), vc, Map.Sample(S, q).rgb, Shade.Sample(S, q).r, Brush, S); ', dict(Shade='shade', Map='map')), ('N_Pool', 'LtSurf s = LtPool(wp, vc, Parameters.CameraVector, normalize(Sun), View.GameTime, float3(Scr.x, 1 - Scr.y, Show), Mirror, Brush, S); ', {})):
        m = Mat(name, tangent_space_normal=False); g = m.code(VC + call + GIVE, more=SURF, A=UV(m), B=UV(m, 1), WP=W(m), N=NV(m), Brush=BR(m), Sun=m.know('ToSun'), **{k: m.obj(k, T(v)) for k, v in more.items()}, **(seen(m) if name == 'N_Pool' else {})); m.surface(color=g, rough=(g, 'Rough'), spec=(g, 'Spec'), normal=(g, 'Norm'), glow=(g, 'Glow')).done()
    m = Mat('N_Sea', tangent_space_normal=False, blend_mode=unreal.BlendMode.BLEND_MASKED); g = m.code('float3 wp = WP * .01; float cut; LtSurf s = LtSeaPaint(wp, Parameters.CameraVector, normalize(Sun), View.GameTime, Tide, cut, float3(Scr.x, 1 - Scr.y, Show), Mirror, Brush, S); Cut = cut; float far_ = smoothstep(180, 1300, length(WP.xy - Cam.xy) * .01); Rough = s.rough; Spec = s.spec * (1 - far_); Norm = s.normal; Glow = lerp(s.glow + LtAir(s.color, s.normal), LtNightSky(float3(normalize(WP.xy - Cam.xy), .01), normalize(Sun), View.GameTime, Brush, S), far_); return s.color * (1 - far_);', more=dict(SURF, Cut='FLOAT1'), WP=W(m), Tide=m.know('Tide'), Cam=m.add('CameraPositionWS'), Brush=BR(m), Sun=m.know('ToSun'), **seen(m))
    m.surface(color=g, rough=(g, 'Rough'), spec=(g, 'Spec'), normal=(g, 'Norm'), glow=(g, 'Glow'), cut=(g, 'Cut'), move=m.code('return LtSeaMove(WP, View.GameTime, Tide);', WP=W(m), Tide=m.know('Tide'))).done()
    # Plants: lit as if they all faced the sky, so a meadow reads as one painted shape and not as a thousand blades.
    for name, call, own, sway in (('N_Grass', 'LtGrassy(U.x, R, WP * .01, Brush, S)', 'c * .10', .20), ('N_Lily', 'LtLilied(U.x)', 'c * smoothstep(.4, 1, U.x) * .55', .10), ('N_Leaf', 'LtLeafy(U.x > 0 ? U.x : R * .7)', 'c * .14', 0)):
        leaf = name == 'N_Leaf'; m = Mat(name, two_sided=True, tangent_space_normal=False); g = m.code('float3 n = normalize(N); %s float3 c = %s; Norm = n; Glow = LtAir(c, n) + %s; return c;' % ('' if leaf else 'n = normalize(n * (F > 0 ? .45 : -.45) + float3(0, 0, 1));', call, own), more=dict(Norm='FLOAT3', Glow='FLOAT3'), U=UV(m), N=NV(m), F=m.add('TwoSidedSign'), R=m.add('PerInstanceRandom'), WP=W(m), Brush=BR(m))
        move = m.code('float t = View.GameTime; float2 p = WP.xy * .01; return float3(sin(t * 2.3 + p.x * 2 + WP.z * .02), cos(t * 1.9 + p.y * 2), sin(t * 2.9 + p.x + p.y) * .6) * 1.6 * step(1, WP.z * .05);', WP=W(m)) if leaf else m.code('return LtWind(WP, Root, saturate(U.x), View.GameTime, Sway, Hero);', U=UV(m), WP=W(m), Root=m.add('ObjectPositionWS'), Sway=m.num('Sway', sway), Hero=m.know('Hero'))
        m.surface(color=g, rough=m.num('Rough', .85), spec=m.num('Specular', .1), normal=(g, 'Norm'), glow=(g, 'Glow'), move=move).done()
    m = Mat('N_Sky', is_sky=True, two_sided=True, **UNLIT); m.surface(glow=m.code('return LtNightSky(-Parameters.CameraVector, normalize(Sun), View.GameTime, Brush, S) * K;', Sun=m.know('ToSun'), Brush=BR(m), K=m.num('Bright', 1))).done()
    m = Mat('N_Clouds', material_domain=unreal.MaterialDomain.MD_LIGHT_FUNCTION, used_with_nanite=False, used_with_instanced_static_meshes=False, **UNLIT); m.surface(glow=m.code('return LtGobo(WP * .01, normalize(Sun), View.GameTime, Brush, S).xxx;', WP=W(m), Sun=m.know('ToSun'), Brush=BR(m))).done()
    # A fighter: drawn by LtHero, with a little of its colour left for real light to fall on.
    m = Mat('N_Hero', two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, used_with_skeletal_mesh=True); vc = m.add('VertexColor'); left = m.code('return LtMelted(WP, Root, Foot, Gone);', 'FLOAT1', WP=W(m), Root=m.add('ActorPositionWS'), Foot=m.num('Foot', 0, 7), Gone=m.num('Gone', 0, 3))
    g = m.code('float3 n = normalize(N) * F, v = Parameters.CameraVector, b = lerp(Lit, Team, Crew), d = lerp(Shade, Team.r > Team.b ? LtHex(0x5a0a26) : LtHex(0x10225e), Crew); float3 c = LtHero(WP * .01, n, v, VC.r, b, d, Kind, Face, normalize(Sun), Root * .01, Brush, S); c = LtStruck(c, WP, Root, Flash, Hurt, Crew); Glow = c * Level + LtCrewed(n, v, Team) + LtSpell(n, v, Team, Charge, Left, Flash) + LtLampLit(n, v, b, Lamp, VC.r); return b * .30;', more=dict(Glow='FLOAT3'),
        N=m.add('VertexNormalWS'), F=m.add('TwoSidedSign'), VC=vc, WP=W(m), Root=m.add('ActorPositionWS'), Lit=m.col('Lit', (.5, .5, .5)), Shade=m.col('Shade', (.1, .1, .2)), Kind=m.num('Kind', 0), Crew=m.num('Crew', 0), Level=m.num('Level', .84), Team=m.col('Team', lin('2f86ff'), 0), Face=(m.pic('Face', T('face_mill'), uv=UV(m)), 'RGBA'), Sun=m.know('ToSun'), Brush=BR(m), Flash=m.num('Flash', 0, 4), Hurt=m.num('Hurt', 0, 6), Charge=m.num('Charge', 0, 5), Left=left, Lamp=m.col('Lamp', (1, 0, 0), 8))
    m.surface(color=g, rough=m.num('Rough', .9), spec=m.num('Specular', .05), glow=(g, 'Glow'), cut=m.code('return step(0, L);', 'FLOAT1', L=left)).done()
    # The same fighter, painted on one sheet instead of dressed in a dozen flat colours.
    m = Mat('N_Sheet', two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, used_with_skeletal_mesh=True, used_with_nanite=False); left = m.code('return LtMelted(WP, Root, Foot, Gone);', 'FLOAT1', WP=W(m), Root=m.add('ActorPositionWS'), Foot=m.num('Foot', 0, 7), Gone=m.num('Gone', 0, 3))
    g = m.code('float3 n = normalize(N) * F, v = Parameters.CameraVector, b; float3 c = LtHeroSheet(WP * .01, n, v, Paint, Dark, Map, Team, Root * .01, Brush, S, b); c = LtStruck(c, WP, Root, Flash, Hurt, Map.g); Glow = c * Level + LtCrewed(n, v, Team) + LtSpell(n, v, Team, Charge, Left, Flash) + LtLampLit(n, v, b, Lamp, 1); return b * .30;', more=dict(Glow='FLOAT3'),
        N=m.add('VertexNormalWS'), F=m.add('TwoSidedSign'), WP=W(m), Root=m.add('ActorPositionWS'), Paint=m.pic('Paint', T('hero_mill'), uv=UV(m)), Dark=m.pic('Dark', T('hero_mill_s'), uv=UV(m)), Map=m.pic('Map', T('hero_mill_m'), 'LINEAR_COLOR', UV(m)), Level=m.num('Level', .84), Team=m.col('Team', lin('2f86ff'), 0), Brush=BR(m), Flash=m.num('Flash', 0, 4), Hurt=m.num('Hurt', 0, 6), Charge=m.num('Charge', 0, 5), Left=left, Lamp=m.col('Lamp', (1, 0, 0), 8))
    m.surface(color=g, rough=m.num('Rough', .9), spec=m.num('Specular', .05), glow=(g, 'Glow'), cut=m.code('return step(0, L);', 'FLOAT1', L=left)).done()
    # A fighter with real materials: colour; shade, roughness and metal; relief; crew cloth and glow. Four sheets, painted from the full model.
    m = Mat('N_Forged', two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, used_with_skeletal_mesh=True, used_with_nanite=False); left = m.code('return LtMelted(WP, Root, Foot, Gone);', 'FLOAT1', WP=W(m), Root=m.add('ActorPositionWS'), Foot=m.num('Foot', 0, 7), Gone=m.num('Gone', 0, 3)); blank = (T('hero_mill'), T('hero_mill_m'))
    relief = m.pic('Relief', T('hero_mill_n') or lib.load_asset('/Engine/EngineMaterials/DefaultNormal'), 'NORMAL', UV(m)); sheet = m.pic('Sheet', T('hero_mill_orm') or blank[1], 'LINEAR_COLOR', UV(m))
    g = m.code('float3 n = normalize(N), v = Parameters.CameraVector, b; float3 c = LtForged(n, v, Paint, Sheet, Mark, Team, b); c = LtStruck(c, WP, Root, Flash, Hurt, Mark.r); float3 r = normalize(Round) * F; Glow = c * Level + LtCrewed(r, v, Team) * .55 + LtSpell(r, v, Team, Charge, Left, Flash) + LtLampLit(n, v, b, Lamp, Sheet.r); return b * .30;', more=dict(Glow='FLOAT3'),
        N=m.add('PixelNormalWS'), Round=NV(m), F=m.add('TwoSidedSign'), WP=W(m), Root=m.add('ActorPositionWS'), Paint=m.pic('Paint', blank[0], uv=UV(m)), Sheet=sheet, Mark=m.pic('Mark', T('hero_mill_k') or blank[1], 'LINEAR_COLOR', UV(m)), Level=m.num('Level', .84), Team=m.col('Team', lin('2f86ff'), 0), Flash=m.num('Flash', 0, 4), Hurt=m.num('Hurt', 0, 6), Charge=m.num('Charge', 0, 5), Left=left, Lamp=m.col('Lamp', (1, 0, 0), 8))
    m.surface(color=g, rough=(sheet, 'G'), spec=m.num('Specular', .25), normal=relief, glow=(g, 'Glow'), cut=m.code('return step(0, L);', 'FLOAT1', L=left)).done()
    m = Mat('N_Lit', blend_mode=unreal.BlendMode.BLEND_MASKED, used_with_skeletal_mesh=True, used_with_nanite=False, **UNLIT); left = m.code('return LtMelted(WP, Root, Foot, Gone);', 'FLOAT1', WP=W(m), Root=m.add('ActorPositionWS'), Foot=m.num('Foot', 0, 7), Gone=m.num('Gone', 0, 3)) # flames, lanterns and eyes: they go up in steam with whoever carries them
    m.surface(glow=m.code('float f = 1 - saturate(dot(normalize(N), Parameters.CameraVector)); return lerp(1, Edge, smoothstep(.1, .8, f)) * K * (.94 + .06 * sin(View.GameTime * 7 + Root.x));', N=NV(m), Root=m.add('ActorPositionWS'), Edge=m.col('Edge', lin('8ff6ff')), K=m.num('Glow', 5)), cut=m.code('return step(0, L);', 'FLOAT1', L=left)).done()
    m = Mat('N_Line', two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, used_with_skeletal_mesh=True, used_with_nanite=False, used_with_instanced_static_meshes=False, **UNLIT) # the back of the body, swollen by the same few pixels at any distance
    m.surface(glow=m.code('return LtHex(0x07060f) + T * Tint;', T=m.col('Team', (0, 0, 0), 0), Tint=m.num('Tint', .035)), cut=m.code('return Front > 0 ? 0 : step(0, LtMelted(WP, Root, Foot, Gone));', 'FLOAT1', Front=m.add('TwoSidedSign'), WP=W(m), Root=m.add('ActorPositionWS'), Foot=m.num('Foot', 0, 7), Gone=m.num('Gone', 0, 3)))
    m.out(m.code('float d = max(1, dot(WP - Cam, View.ViewForward)); float s = 2 * d / (View.ViewToClip[1][1] * 1080); return normalize(N) * min(s * Px, 4.5) + normalize(WP - Cam) * 45 * smoothstep(1200, 3000, d);', WP=W(m), Cam=m.add('CameraPositionWS'), N=m.add('VertexNormalWS'), Px=m.num('Pixels', 1.8)), 'WORLD_POSITION_OFFSET'); m.done()
    m = Mat('X_Haze', two_sided=True, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, used_with_nanite=False, **UNLIT); m.out(m.code('return LtHaze(UV, Team) * Seen;', UV=UV(m), Team=m.col('Team', lin('2f86ff'), 0), Seen=m.num('Seen', 0, 6)), 'EMISSIVE_COLOR'); m.done()
    # ---- Skills. The numbers in slots 0 to 7 are given by the game to each thing it draws; a seed below zero is the Sea Channeler's green water.
    def spell(name, draw, move=None, clear=False, slots=(), bright=1.2, parts=False): # parts: gives way in front of you and whoever you aim at
        m = Mat(name, two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED if not clear else unreal.BlendMode.BLEND_TRANSLUCENT if clear is True else clear, used_with_nanite=False, **UNLIT); q = lambda: dict(UV=UV(m), Seed=m.num('Seed', 0, 4), **{k: m.num(k, 0, 5 + i) for i, k in enumerate(slots)})
        c = m.code('float t = View.GameTime, nv = dot(normalize(N), Parameters.CameraVector); ' + (draw if not parts else draw.replace('return ', 'float4 o = ') + ' return LtParted(o, Foe, WP * .01, float4(Me.xyz * .01, Me.w), float4(Aim.xyz * .01, Aim.w), Parameters.CameraVector, t, Brush, S);'), 'FLOAT4', **(dict(WP=W(m), Me=m.know('Hero'), Aim=m.know('Aim')) if parts else {}), Col=m.col('Col', lin('3f8cff'), 0), Foe=m.num('Foe', 0, 3), Front=m.add('TwoSidedSign'), N=NV(m), Brush=BR(m), **q()); m.out(m.code('return C.rgb * K;', C=c, K=m.num('Bright', bright)), 'EMISSIVE_COLOR'); m.out(m.code('return C.a;', 'FLOAT1', C=c), 'OPACITY' if clear else 'OPACITY_MASK')
        if name == 'X_Sun': m.m.set_editor_property('use_translucency_vertex_fog', False)
        if move: m.out(m.code('float t = View.GameTime; ' + move, N=NV(m), **q()), 'WORLD_POSITION_OFFSET')
        m.done()
    spell('X_Water', 'return LtSpunWater(UV, Foe, step(Seed, -.001), abs(Seed), Swirl, Twist, Density, t, Front, nv, Brush, S);', 'return LtWaterMove(UV, t, Seed);', slots=('Swirl', 'Twist', 'Density'), parts=True); spell('X_Flow', 'return LtRushing(UV, Foe, Seed, Speed, Wind, Torn, t, nv, Brush, S);', 'return LtFlowMove(UV, N, t, Seed);', slots=('Speed', 'Wind', 'Torn'))
    spell('X_Crest', 'return LtBreaking(UV, Foe, Seed, Rolled, t, Front, Brush, S);', 'return LtCrestMove(UV, t, Seed, Rolled, Yaw, Grow);', slots=('Rolled', 'Yaw', 'Grow'), parts=True); spell('X_Vapor', 'return LtMelting(UV, Foe, Seed, K, Come, Front, Brush, S);', 'return LtVaporMove(UV, t, K, Come, Seed);', slots=('K', 'Come'))
    spell('X_Basin', 'return LtDeepWater(UV, Foe, Life, t, Brush, S);', clear=True, slots=('Life',)); spell('X_Charged', 'return LtCharged2(UV, Foe, Life, t, Brush, S);', clear=True, slots=('Life',)); spell('X_Ring', 'return LtDrawnRune(UV, Foe, t);', clear=True); spell('X_Maelstrom', 'return LtMaelstrom(UV, Foe, Seed, t, Brush, S);')
    spell('X_Sun', 'return LtDusk(UV, Col, Rise, t, Brush, S);', clear=unreal.BlendMode.BLEND_ALPHA_COMPOSITE, slots=('Rise',), bright=1.) # the low sun behind the menu: its colour is already weighed by how solid it is
    m = Mat('X_Motes', two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, used_with_nanite=False, **UNLIT); c = m.code('float kind = floor(A.x + .5), foe = step(C.b, C.r); if (kind > 7.5) return LtTowed(UV.x, A.y, foe, B.y, B.x, Brush, S, View.GameTime); if (kind > 6.5) return LtParted(LtSlashed(UV.y, A.y, foe, Brush, S, View.GameTime * .7), foe, WP * .01, float4(Me.xyz * .01, Me.w), float4(Aim.xyz * .01, Aim.w), Parameters.CameraVector, View.GameTime, Brush, S); if (abs(kind - 4) < .5) return LtLightning(UV, A.y, foe); return LtMote(kind, UV, A.y, C, B.x, B.y);', 'FLOAT4', UV=UV(m), A=UV(m, 1), B=UV(m, 2), C=m.add('VertexColor'), Brush=BR(m), WP=W(m), Me=m.know('Hero'), Aim=m.know('Aim')); m.out(m.code('return C.rgb * K;', C=c, K=m.num('Bright', 1.2)), 'EMISSIVE_COLOR'); m.out(m.code('return C.a;', 'FLOAT1', C=c), 'OPACITY_MASK'); m.done()

def inst(name, master, nums={}, cols={}, texs={}):
    path = L + 'Surfaces/' + name; i = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, L + 'Surfaces', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.clear_all_material_instance_parameters(i); mel.set_material_instance_parent(i, lib.load_asset(L + master))
    for k, v in nums.items(): mel.set_material_instance_scalar_parameter_value(i, k, v)
    for k, v in cols.items(): mel.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*lin(v), 1))
    for k, v in texs.items(): mel.set_material_instance_texture_parameter_value(i, k, v) if v else say('NO TEXTURE', name, k)
    mel.update_material_instance(i); lib.save_loaded_asset(i, False)
WEAR = json.load(open(HERE + 'wear.json')) if os.path.exists(HERE + 'wear.json') else {}
if 'instances' in only:
    for f in glob.glob(HERE + '*.jpg'): n = os.path.basename(f)[:-4]; inst('P_' + n, 'N_Baked', texs=dict(Paint=T(n)))
    inst('G_glow_t', 'N_Glow', dict(Glow=9.), dict(Core='d8fff0', Edge='18d8c0')); inst('G_glow_a', 'N_Glow', dict(Glow=15.), dict(Core='ffe2a0', Edge='ff7a1c'))
    [inst('F_' + k, 'N_Lit', dict(Glow=g), dict(Edge=c)) for k, c, g in (('glow', '8ff6ff', 5.), ('glow_sea', '7dffe0', 4.), ('glow_flood', 'c78bff', 5.))]
    for k, (a, b) in WEAR.items(): # skin_mill gives both the skin and the face of the Riptide
        kind = 2. if k.startswith('hair') else 1. if k in ('gold', 'iron', 'steel', 'brass') else 0.
        if k.startswith('skin_'): inst('F_' + k, 'N_Hero', dict(Kind=0.), dict(Lit=a, Shade=b)); inst('F_face_' + k[5:], 'N_Hero', dict(Kind=3.), dict(Lit=a, Shade=b), dict(Face=T('face_' + k[5:])))
        else: inst('F_' + k, 'N_Hero', dict(Kind=kind), dict(Lit=a, Shade=b))
    [inst('F_' + k, 'N_Hero', dict(Crew=1.)) for k in ('team', 'bone_dark')]; [inst('H_' + c, 'N_Forged', texs=dict(Paint=T('hero_%s_c' % c), Sheet=T('hero_%s_orm' % c), Relief=T('hero_%s_n' % c), Mark=T('hero_%s_k' % c))) if T('hero_%s_orm' % c) else inst('H_' + c, 'N_Sheet', texs=dict(Paint=T('hero_' + c), Dark=T('hero_%s_s' % c), Map=T('hero_%s_m' % c))) for c in ('mill', 'lamp', 'sea', 'fossil', 'levi', 'trap', 'dummy')]; say('instances', round(time.time() - t0))
if 'dress' in only:
    S_ = lambda n: lib.load_asset(L + 'Surfaces/' + n) if lib.does_asset_exist(L + 'Surfaces/' + n) else None; whole = dict(ink='N_Ink', leaf='N_Leaf', grass='N_Grass', lily='N_Lily', flags='N_Flags', earth='N_Earth', pools='N_Pool'); lost = set()
    for p in lib.list_assets('/Game/Night', recursive=True):
        a = lib.load_asset(p); file = p.split('/')[3]
        if not isinstance(a, unreal.StaticMesh): continue
        for i, m in enumerate(a.get_editor_property('static_materials')):
            k = re.sub(r'[._]0\d\d$', '', str(m.get_editor_property('material_slot_name'))); s = lib.load_asset(L + whole[k]) if k in whole else S_('G_' + k) if k.startswith('glow_') else S_('P_' + k.replace('paint_', '')) if k.startswith('paint_') else S_('P_%s__%s' % (file, k)) or S_('P_' + file)
            a.set_material(i, s) if s else lost.add(file + '/' + k)
        lib.save_loaded_asset(a, False)
    for p in lib.list_assets('/Game/Shapes', recursive=True):
        a = lib.load_asset(p)
        if isinstance(a, unreal.StaticMesh):
            for i, m in enumerate(a.get_editor_property('static_materials')):
                k = {'sea': 'N_Sea', 'sky': 'N_Sky'}.get(str(m.get_editor_property('material_slot_name')))
                if k: a.set_material(i, lib.load_asset(L + k)); lib.save_loaded_asset(a, False)
    for p in lib.list_assets('/Game/Heroes', recursive=True):
        a = lib.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh):
            cls = p.split('/')[3]; ms = [m for m in a.get_editor_property('materials')] # copies: they count only once handed back
            for m in ms: k = str(m.get_editor_property('material_slot_name')); s = S_({'lamp': 'F_glow', 'trap': 'F_glow', 'sea': 'F_glow_sea', 'levi': 'F_glow_sea', 'fossil': 'F_glow_flood'}[cls] if k.startswith('hero_glow') else 'H_' + cls); m.set_editor_property('material_interface', s) if s else lost.add('hero ' + cls + '/' + k)
            a.set_editor_property('materials', ms); a.set_editor_property('overlay_material', None if T('hero_%s_orm' % cls) else lib.load_asset(L + 'N_Line')); lib.save_loaded_asset(a, False); say('hero', cls, [(str(m.get_editor_property('material_slot_name')), m.get_editor_property('material_interface').get_name() if m.get_editor_property('material_interface') else 'NOTHING') for m in a.get_editor_property('materials')])
            if cls in ('trap', 'dummy'): continue
            now = unreal.LtTools.simpler(a, .45); lib.save_loaded_asset(a, False); say('hero', cls, 'from far away', now, 'triangles') # what a match shows, where a fighter is some 130 points tall
    for p in lib.list_assets('/Game/Fighters', recursive=True):
        a = lib.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh):
            cls = p.split('/')[3]; ms = [m for m in a.get_editor_property('materials')]
            for m in ms:
                k = str(m.get_editor_property('material_slot_name')); s = S_('F_%s_%s' % (k, cls) if k in ('skin', 'face') else 'F_' + k)
                if s: m.set_editor_property('material_interface', s)
                else: lost.add(cls + '/' + k)
            a.set_editor_property('materials', ms); a.set_editor_property('overlay_material', lib.load_asset(L + 'M_Ink')); lib.save_loaded_asset(a, False)
    say('dressed; no surface for', sorted(lost))
for d in ('/Game/Heroes', '/Game/Night', '/Game/Look'): lib.save_directory(d, only_if_is_dirty=True, recursive=True)
say('finished', round(time.time() - t0))
