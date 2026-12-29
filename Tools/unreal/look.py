"""Makes every material: the toon ramps, the masters and one instance for each named surface, then dresses the models with them.
UnrealEditor-Cmd LastTide.uproject -run=pythonscript -script=<this file> [-only=ramps,masters,instances,dress]"""
import unreal, sys
lib = unreal.EditorAssetLibrary; mel = unreal.MaterialEditingLibrary; tools = unreal.AssetToolsHelpers.get_asset_tools()
unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game'], True)
line = unreal.SystemLibrary.get_command_line(); only = line.split('-only=')[-1].split()[0].split(',') if '-only=' in line else ['ramps', 'masters', 'instances', 'dress']
def say(*a): unreal.log('LT ' + ' '.join(str(x) for x in a))
def lin(h): # a colour as written in the Godot game, turned into light
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return [f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
L = '/Game/Look/'
T = lambda n: lib.load_asset('/Game/Scans/' + n)

# ---- Ramps: where on a surface the light turns to shade, and through which colours
V = unreal.Vector4
def ramp(name, diffuse, spec=((0, 0, 0, 0), (.50, 0, 0, 0), (.62, .45, .45, .45), (.75, .60, .60, .60), (.85, 1, 1, 1), (1, 1, 1, 1)), extinction=100., bounce=1., gleam=1.):
    p = unreal.LtTools.toon_profile(L + 'ramp_' + name, [V(*s) for s in diffuse], [V(*s) for s in spec], extinction, bounce, gleam, True); lib.save_loaded_asset(p, False); return p
if 'ramps' in only:
    ramp('skin', ((0, .28, .15, .21), (.36, .32, .17, .23), (.44, .62, .32, .31), (.49, .98, .72, .60), (.57, 1, .93, .88), (1, 1.04, 1.0, .97)), bounce=.9)
    ramp('face', ((0, .66, .45, .50), (.30, .70, .48, .52), (.40, .84, .60, .58), (.47, .99, .80, .72), (.56, 1, .95, .92), (1, 1.03, 1.0, .98)), bounce=.8)
    ramp('cloth', ((0, .07, .055, .12), (.38, .09, .07, .15), (.46, .30, .21, .28), (.51, .86, .74, .72), (.64, .97, .93, .91), (1, 1.05, 1.03, 1.0)))
    ramp('hair', ((0, .16, .13, .26), (.36, .19, .15, .29), (.45, .42, .32, .46), (.50, .90, .80, .82), (.66, .98, .95, .95), (1, 1.06, 1.04, 1.02)))
    ramp('metal', ((0, .15, .11, .22), (.40, .19, .14, .25), (.50, .34, .24, .24), (.56, .85, .72, .62), (1, 1.05, 1, .95)), ((0, 0, 0, 0), (.10, 0, 0, 0), (.16, .35, .33, .32), (.42, .40, .38, .36), (.50, 1, 1, 1), (1, 1, 1, 1)))
    ramp('scene', ((0, .035, .028, .060), (.42, .045, .036, .070), (.50, .24, .17, .22), (.57, .72, .62, .64), (.74, .92, .89, .88), (1, 1.05, 1.02, .98)))
    ramp('ground', ((0, .030, .026, .050), (.20, .075, .062, .095), (.38, .30, .25, .29), (.52, .64, .56, .58), (.70, .92, .88, .87), (1, 1.05, 1.02, .98))) # the ground lies flat, so light from a lamp thins out across it instead of stopping at a line
    ramp('leaf', ((0, .07, .040, .10), (.34, .09, .055, .12), (.46, .42, .28, .30), (.54, .84, .76, .70), (1, 1.08, 1.04, .96)))
R = lambda n: lib.load_asset(L + 'ramp_' + n)

# ---- What every material needs to know about the world
def world():
    path = L + 'World'; c = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('World', L[:-1], unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    vec, sc = [], []
    for n, v in (('ToSun', (-.62, .42, .52, 0)), ('Hero', (0, 0, -99999, 0)), ('RimWarm', (1.0, .52, .26, 0)), ('RimCool', (.30, .34, .85, 0))): q = unreal.CollectionVectorParameter(); q.set_editor_property('parameter_name', n); q.set_editor_property('default_value', unreal.LinearColor(*v)); vec.append(q)
    for n, v in (('Tide', 106.0),): q = unreal.CollectionScalarParameter(); q.set_editor_property('parameter_name', n); q.set_editor_property('default_value', v); sc.append(q)
    if len(c.get_editor_property('vector_parameters')) != len(vec): c.set_editor_property('vector_parameters', vec); c.set_editor_property('scalar_parameters', sc)
    lib.save_loaded_asset(c, False); return c

class Mat:
    """A few short words for drawing a material's graph."""
    def __init__(s, name, **props):
        path = L + name
        if lib.does_asset_exist(path): s.m = lib.load_asset(path); mel.delete_all_material_expressions(s.m)
        else: s.m = tools.create_asset(name, L[:-1], unreal.Material, unreal.MaterialFactoryNew())
        s.y = 0; s.name = name
        for k, v in props.items(): s.m.set_editor_property(k, v)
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
    def tex(s, name, t, kind, uv=None, obj=False):
        e = s.add('TextureObjectParameter' if obj else 'TextureSampleParameter2D', parameter_name=name, texture=t, sampler_type=getattr(unreal.MaterialSamplerType, 'SAMPLERTYPE_' + kind))
        if not obj: e.set_editor_property('sampler_source', unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        if uv: s.link(uv, '', e, 'UVs')
        return e
    def know(s, name): e = s.add('CollectionParameter'); e.set_editor_property('collection', WORLD); e.set_editor_property('parameter_name', name); return e
    def link(s, a, out, b, into):
        if not mel.connect_material_expressions(a, out, b, into): say('NOT JOINED', s.name, a.get_class().get_name(), out, '->', into, [str(x) for x in mel.get_material_expression_input_names(b)])
    def code(s, text, kind='FLOAT3', more={}, **ins):
        e = s.add('Custom', code=text, output_type=getattr(unreal.CustomMaterialOutputType, 'CMOT_' + kind), include_file_paths=['/Lt/LtFx.ush'])
        q = []
        for k in ins: i = unreal.CustomInput(); i.set_editor_property('input_name', k); q.append(i)
        e.set_editor_property('inputs', q); o = []
        for k, t in more.items(): i = unreal.CustomOutput(); i.set_editor_property('output_name', k); i.set_editor_property('output_type', getattr(unreal.CustomMaterialOutputType, 'CMOT_' + t)); o.append(i)
        e.set_editor_property('additional_outputs', o)
        for k, a in ins.items(): s.link(a[0], a[1], e, k) if isinstance(a, tuple) else s.link(a, '', e, k)
        return e
    def toon(s, ramp_, **ins):
        e = s.add('SubstrateToonBSDF', toon_profile=R(ramp_))
        for k, a in ins.items(): s.link(a[0], a[1], e, NAMES[k]) if isinstance(a, tuple) else s.link(a, '', e, NAMES[k])
        if not mel.connect_material_property(e, '', unreal.MaterialProperty.MP_FRONT_MATERIAL): say('NO FRONT', s.name)
        return e
    def out(s, a, prop, name=''):
        if not mel.connect_material_property(a, name, getattr(unreal.MaterialProperty, 'MP_' + prop)): say('NOT JOINED', s.name, prop)
    def done(s):
        mel.layout_material_expressions(s.m); mel.recompile_material(s.m); lib.save_loaded_asset(s.m, False); say('made', s.name, 'errors:', [str(x) for x in mel.get_material_compile_errors(s.m)] if hasattr(mel, 'get_material_compile_errors') else '?')
NAMES = dict(color='BaseColor', metal='Metallic', spec='Specular', rough='Roughness', normal='Normal', glow='EmissiveColor', along='Tangent')
WORLD = world()

def fighter(name, ramp_, hair=False):
    m = Mat(name, two_sided=True, used_with_skeletal_mesh=True, blend_mode=unreal.BlendMode.BLEND_MASKED)
    uv = m.code('return UV * G;', 'FLOAT2', UV=m.add('TextureCoordinate'), G=m.num('Repeat', 2)); vc = m.add('VertexColor'); vcol = m.code('return float4(C, 1);', 'FLOAT4', C=vc)
    n = m.tex('Weave', T('linen_n'), 'NORMAL', uv); a = m.tex('WeaveARM', T('linen_a'), 'MASKS', uv); face = m.tex('Face', lib.load_asset('/Game/Fighters/faces/face_mill'), 'COLOR', m.add('TextureCoordinate'))
    c = m.code('return LtStruck(LtWear(VC, UV, Lit, Tip, Tips, Crew, Team, Face, IsFace, ARM, WeaveK, Worn), WP, Root, Flash, Hurt, Crew);', VC=vcol, UV=m.add('TextureCoordinate'), Lit=m.col('Lit', (.5, .5, .5)), Tip=m.col('Tip', (1, 1, 1)), Tips=m.num('Tips', 0), Crew=m.num('Crew', 0), WP=m.add('WorldPosition'), Root=m.add('ActorPositionWS'), Flash=m.num('Flash', 0, 4), Hurt=m.num('Hurt', 0, 6), Team=m.col('Team', lin('3f8cff'), 0), Face=(face, 'RGBA'), IsFace=m.num('IsFace', 0), ARM=a, WeaveK=m.num('WeaveK', .7), Worn=m.num('Worn', 0))
    # A drawn face is never lit across its small shapes: the nose and cheeks lean towards the front of the head.
    nn = m.code('float3 q = float3(N.xy * Bump, N.z); q = normalize(q); float3 w = mul(q, Parameters.TangentToWorld); w = normalize(lerp(w, float3(w.xy, w.z * .15 + .12), Calm)); return normalize(mul(Parameters.TangentToWorld, w));', N=n, Bump=m.num('Bump', 1), Calm=m.num('Calm', 0))
    see = 'float3 w = normalize(mul(N, Parameters.TangentToWorld)), v = Parameters.CameraVector; '
    left = m.code('return LtMelted(WP, Root, Foot, Gone);', 'FLOAT1', WP=m.add('WorldPosition'), Root=m.add('ActorPositionWS'), Foot=m.num('Foot', 0, 7), Gone=m.num('Gone', 0, 3)); m.out(m.code('return step(0, L);', 'FLOAT1', L=left), 'OPACITY_MASK')
    glow = m.code(see + 'float3 e = LtRim(w, v, Sun, Warm, Cool, VC.r) * (C * .8 + .10) * Rim + C * Glow + LtSpell(w, v, Team, Charge, Left, Flash) + LtLampLit(w, v, C, Lamp, VC.r);' + (' float3 b = cross(w, Parameters.TangentToWorld[0]); e += LtGloss(w, v, normalize(b), UV, Sun, C) * Shine * VC.r;' if hair else '') + ' return e;',
        N=nn, C=c, Sun=m.know('ToSun'), Warm=m.know('RimWarm'), Cool=m.know('RimCool'), VC=vcol, UV=m.add('TextureCoordinate'), Rim=m.num('Rim', 1), Glow=m.num('Glow', 0), Shine=m.num('Shine', .8), Team=m.col('Team', lin('3f8cff'), 0), Charge=m.num('Charge', 0, 5), Flash=m.num('Flash', 0, 4), Left=left, Lamp=m.col('Lamp', (1, 0, 0), 8))
    m.toon(ramp_, color=c, metal=m.num('Metal', 0), spec=m.num('Specular', .25), rough=m.code('return saturate(R * lerp(1, .6 + .55 * A.g, .6));', 'FLOAT1', R=m.num('Rough', .7), A=a), normal=nn, glow=glow); m.done()

def island(name, masked=False):
    m = Mat(name, two_sided=masked, used_with_nanite=True, used_with_instanced_static_meshes=True, blend_mode=unreal.BlendMode.BLEND_MASKED if masked else unreal.BlendMode.BLEND_OPAQUE)
    uv = m.code('return UV * G;', 'FLOAT2', UV=m.add('TextureCoordinate'), G=m.num('Repeat', 1)); d = m.tex('Scan', T('stone_d'), 'COLOR', uv); d.set_editor_property('mip_value_mode', unreal.TextureMipValueMode.TMVM_MIP_BIAS); d.set_editor_property('const_mip_value', 1); n = m.tex('ScanN', T('stone_n'), 'NORMAL', uv); a = m.tex('ScanARM', T('stone_a'), 'MASKS', uv); mean = m.tex('Scan', T('stone_d'), 'COLOR', uv); mean.set_editor_property('mip_value_mode', unreal.TextureMipValueMode.TMVM_MIP_LEVEL); mean.set_editor_property('const_mip_value', 12)
    vc = m.add('VertexColor'); wp = m.add('WorldPosition'); nn = m.code('return normalize(float3(N.xy * B, N.z));', N=n, B=m.num('Bump', 1))
    c = m.code('float3 w = normalize(mul(N, Parameters.TangentToWorld)); return LtPaint(D, M, Lit, Shade, Real, WP * .01, w, A.r * lerp(1, VC.r, VertexAO), Moss);', D=d, M=mean, Lit=m.col('Lit', (.3, .25, .35)), Shade=m.col('Shade', (.05, .04, .12)), Real=m.num('Real', .35), WP=wp, N=nn, A=a, VC=vc, VertexAO=m.num('VertexAO', 1), Moss=m.num('Moss', 0))
    m.toon('scene', color=c, metal=m.code('return M * lerp(.4, 1, A.b);', 'FLOAT1', M=m.num('Metal', 0), A=a), spec=m.code('return lerp(.10, .9, saturate(M));', 'FLOAT1', M=m.num('Metal', 0)), rough=m.code('return saturate(R * lerp(1, A.g * 1.25, .75));', 'FLOAT1', R=m.num('Rough', .9), A=a), normal=nn, glow=m.code('return C * G;', C=c, G=m.num('Glow', 0)))
    if masked: m.out(m.tex('Cut', T('dutch_ship_medium_sails_o'), 'LINEAR_GRAYSCALE', uv), 'OPACITY_MASK', 'R')
    m.done()

def growing(name, leaf=False):
    m = Mat(name, two_sided=True, used_with_instanced_static_meshes=True, used_with_nanite=True)
    vc = m.add('VertexColor'); wp = m.add('WorldPosition'); root = m.add('ObjectPositionWS')
    if leaf: c = m.code('float k = saturate(VC.r * .75 + (VC.g - .5) * .55 + (LtNoise(WP.xy * .004 + WP.z * .006) - .5) * .5 + .08); float3 c = lerp(Dark, Mid, smoothstep(.05, .45, k)); return lerp(c, Lite, smoothstep(.55, .95, k));', VC=vc, WP=wp, Dark=m.col('Dark', lin('4a1d54')), Mid=m.col('Mid', lin('9e2f55')), Lite=m.col('Lite', lin('dc6a50')))
    else: c = m.code('return LtBlade(VC.r, VC.g, WP, Dark, Mid, Lite);', VC=vc, WP=wp, Dark=m.col('Dark', (.024, .066, .074)), Mid=m.col('Mid', (.060, .165, .115)), Lite=m.col('Lite', (.19, .33, .15)))
    # Light through a leaf held against the low sun.
    glow = m.code('float3 v = Parameters.CameraVector; float t = pow(saturate(dot(-v, normalize(Sun))), 3) * .5 + .06; return C * float3(1.0, .62, .30) * t * Through * U;', C=c, Sun=m.know('ToSun'), Through=m.num('Through', .5), U=m.code('return VC.r;', 'FLOAT1', VC=vc))
    m.toon('leaf', color=c, spec=m.num('Specular', .1), rough=m.num('Rough', .75), normal=m.code('return float3(0, 0, Parameters.TwoSidedSign);'), glow=glow)
    m.out(m.code('float t = View.GameTime; ' + ('float2 p = WP.xy * .01; float g = LtNoise(p * .13 - float2(t * .55, t * .25)); return float3(sin(t * 2.3 + p.x * 2 + WP.z * .02), cos(t * 1.9 + p.y * 2), sin(t * 2.9 + p.x + p.y) * .6) * (1 + 3 * g) * Sway;' if leaf else 'return LtWind(WP, Root, saturate(VC.r), t, Sway, Hero);'), WP=wp, Sway=m.num('Sway', 2.0 if leaf else .22), **({} if leaf else dict(Root=root, VC=vc, Hero=m.know('Hero')))), 'WORLD_POSITION_OFFSET')
    m.done()

if 'masters' in only:
    fighter('M_Skin', 'skin'); fighter('M_Face', 'face'); fighter('M_Cloth', 'cloth'); fighter('M_Hair', 'hair', True); fighter('M_Metal', 'metal'); island('M_Island'); island('M_Sail', True); growing('M_Grass'); growing('M_Leaf', True)
    m = Mat('M_Ground'); obj = {}
    for k, t in (('Turf', 'grass'), ('Mud', 'mud'), ('Shore', 'shore'), ('Slab', 'trim')):
        obj[k + 'D'] = m.tex(k + 'D', T(t + '_d'), 'COLOR', obj=True); obj[k + 'N'] = m.tex(k + 'N', T(t + '_n'), 'NORMAL', obj=True); obj[k + 'A'] = m.tex(k + 'A', T(t + '_a'), 'MASKS', obj=True)
    g = m.code('SamplerState S = View.MaterialTextureBilinearWrapedSampler; LtGroundOut o = LtGround(WP, View.GameTime, Tide, S, Splat, TurfD, TurfN, TurfA, MudD, MudN, MudA, ShoreD, ShoreN, ShoreA, SlabD, SlabN, SlabA); Rough = o.rough; Norm = o.normal; Wet = o.wet; Glow = LtPuddle(o, Parameters.CameraVector, normalize(Sun), View.GameTime); return o.color;', more=dict(Rough='FLOAT1', Norm='FLOAT3', Wet='FLOAT1', Glow='FLOAT3'), Sun=m.know('ToSun'),
        WP=m.add('WorldPosition'), Tide=m.know('Tide'), Splat=m.tex('Splat', lib.load_asset('/Game/Island/splat'), 'LINEAR_COLOR', obj=True), **obj)
    # The ground is flat and lies along the world's own axes, so its normals can be given in them.
    m.m.set_editor_property('tangent_space_normal', False); m.toon('ground', color=g, rough=(g, 'Rough'), normal=(g, 'Norm'), spec=m.code('return lerp(.12, .35, W);', 'FLOAT1', W=(g, 'Wet')), glow=(g, 'Glow')); m.done()
    m = Mat('M_Sea', blend_mode=unreal.BlendMode.BLEND_MASKED, two_sided=False)
    g = m.code('LtSeaOut o = LtSea(WP, View.GameTime, Tide); Rough = o.rough; Norm = o.normal; Cut = o.alpha; Foam = o.foam; float far = LtOffing(WP, Cam); Glow = LtSeaHaze(WP, Cam, normalize(Sun), View.GameTime); Shine = .6 * (1 - far); return o.color * (1 - far);', more=dict(Rough='FLOAT1', Norm='FLOAT3', Cut='FLOAT1', Foam='FLOAT1', Glow='FLOAT3', Shine='FLOAT1'), WP=m.add('WorldPosition'), Tide=m.know('Tide'), Cam=m.add('CameraPositionWS'), Sun=m.know('ToSun'))
    m.m.set_editor_property('tangent_space_normal', False); m.toon('scene', color=g, rough=(g, 'Rough'), normal=(g, 'Norm'), spec=(g, 'Shine'), glow=(g, 'Glow')); m.out(g, 'OPACITY_MASK', 'Cut'); m.out(m.code('return LtSeaMove(WP, View.GameTime, Tide);', WP=m.add('WorldPosition'), Tide=m.know('Tide')), 'WORLD_POSITION_OFFSET'); m.done()
    m = Mat('M_Sky', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, is_sky=True, two_sided=True); m.out(m.code('return LtSky(-Parameters.CameraVector, normalize(Sun), View.GameTime) * K;', Sun=m.know('ToSun'), K=m.num('Bright', 1)), 'EMISSIVE_COLOR'); m.done()
    m = Mat('M_Window', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, used_with_nanite=True, used_with_instanced_static_meshes=True); m.out(m.code('return LtWindow(UV, WP * .01, View.GameTime);', UV=m.add('TextureCoordinate'), WP=m.add('WorldPosition')), 'EMISSIVE_COLOR'); m.done()
    m = Mat('M_Flame', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, used_with_nanite=True, used_with_instanced_static_meshes=True, used_with_skeletal_mesh=True); m.out(m.code('return C * K;', C=m.col('Lit', lin('ffcf80')), K=m.num('Glow', 4)), 'EMISSIVE_COLOR'); m.done()
    # Ink: the back of the body, swollen by the same few pixels at any distance.
    m = Mat('M_Ink', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED, used_with_skeletal_mesh=True, used_with_instanced_static_meshes=True)
    m.out(m.code('return lerp(C, T * .40 + .004, K * smoothstep(.02, .05, dot(T, 1)));', C=m.col('Ink', (.010, .0045, .016)), T=m.col('Team', (0, 0, 0), 0), K=m.num('Crew', .85)), 'EMISSIVE_COLOR'); m.out(m.code('return S > 0 ? 0 : step(0, LtMelted(WP, Root, Foot, Gone));', 'FLOAT1', S=m.add('TwoSidedSign'), WP=m.add('WorldPosition'), Root=m.add('ActorPositionWS'), Foot=m.num('Foot', 0, 7), Gone=m.num('Gone', 0, 3)), 'OPACITY_MASK')
    m.out(m.code('float d = max(1, dot(WP - Cam, View.ViewForward)); float s = 2 * d / (View.ViewToClip[1][1] * 1080); return normalize(N) * min(s * Px, 4.5) + normalize(WP - Cam) * 45 * smoothstep(1200, 3000, d);', WP=m.add('WorldPosition'), Cam=m.add('CameraPositionWS'), N=m.add('VertexNormalWS'), Px=m.num('Pixels', 2.1)), 'WORLD_POSITION_OFFSET'); m.done()

# ---- Skills: unlit, hard-edged. The numbers in slots 0 to 7 are given by the game to each thing it draws
def spell(name, draw, move=None, clear=False, slots=(), fog=True):
    m = Mat(name, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT if clear else unreal.BlendMode.BLEND_MASKED)
    if clear: m.m.set_editor_property('disable_depth_test', False)
    if not fog: m.m.set_editor_property('use_translucency_vertex_fog', False)
    q = lambda: dict(UV=m.add('TextureCoordinate'), Seed=m.num('Seed', 0, 4), **{k: m.num(k, 0, 5 + i) for i, k in enumerate(slots)})
    c = m.code('float t = View.GameTime; ' + draw, 'FLOAT4', Col=m.col('Col', lin('3f8cff'), 0), Foe=m.num('Foe', 0, 3), Front=m.add('TwoSidedSign'), N=m.add('VertexNormalWS'), **q())
    m.out(m.code('return C.rgb * K;', C=c, K=m.num('Bright', 1.2)), 'EMISSIVE_COLOR'); m.out(m.code('return C.a;', 'FLOAT1', C=c), 'OPACITY' if clear else 'OPACITY_MASK')
    if move: m.out(m.code('float t = View.GameTime; ' + move, N=m.add('VertexNormalWS'), **q()), 'WORLD_POSITION_OFFSET')
    m.done()
if 'masters' in only or 'spells' in only:
    spell('X_Water', 'return LtWater(UV, Col, Foe, Seed, Swirl, Twist, Density, t, Front);', 'return LtWaterMove(UV, t, Seed);', slots=('Swirl', 'Twist', 'Density'))
    spell('X_Flow', 'return LtFlow(UV, Col, Foe, Seed, Speed, Wind, Torn, t, dot(normalize(N), Parameters.CameraVector));', 'return LtFlowMove(UV, N, t, Seed);', slots=('Speed', 'Wind', 'Torn'))
    spell('X_Crest', 'return LtCrest(UV, Col, Foe, Seed, Rolled, t, Front);', 'return LtCrestMove(UV, t, Seed, Rolled, Yaw, Grow);', slots=('Rolled', 'Yaw', 'Grow'))
    spell('X_Vapor', 'return LtVapor(UV, Col, Foe, Seed, K, Come, Front);', 'return LtVaporMove(UV, t, K, Come, Seed);', slots=('K', 'Come'))
    spell('X_Basin', 'return LtBasin(UV, Col, Foe, Life, t);', clear=True, slots=('Life',)); spell('X_Charged', 'return LtCharged(UV, Col, Foe, Life, t);', clear=True, slots=('Life',)); spell('X_Ring', 'return LtRing(UV, Col);', clear=True); spell('X_Foot', 'return LtFoot(UV, Col, Own, Seen, Up, t);', clear=True, slots=('Own', 'Seen', 'Up')); spell('X_Sun', 'return LtSun(UV, Col, Rise, t);', clear=True, slots=('Rise',), fog=False)
    m = Mat('X_Motes', shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, blend_mode=unreal.BlendMode.BLEND_MASKED)
    c = m.code('return LtMote(floor(A.x + .5), UV, A.y, C, B.x, B.y);', 'FLOAT4', UV=m.add('TextureCoordinate'), A=m.add('TextureCoordinate', coordinate_index=1), B=m.add('TextureCoordinate', coordinate_index=2), C=m.add('VertexColor'))
    m.out(m.code('return C.rgb * K;', C=c, K=m.num('Bright', 1.2)), 'EMISSIVE_COLOR'); m.out(m.code('return C.a;', 'FLOAT1', C=c), 'OPACITY_MASK'); m.done()

# ---- One instance for each surface, named as the models name them
def inst(name, master, nums={}, cols={}, texs={}):
    path = L + 'Surfaces/' + name; i = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, L + 'Surfaces', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.clear_all_material_instance_parameters(i); mel.set_material_instance_parent(i, lib.load_asset(L + master))
    for k, v in nums.items(): mel.set_material_instance_scalar_parameter_value(i, k, v)
    for k, v in cols.items(): mel.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*(lin(v) if isinstance(v, str) else v), 1))
    for k, v in texs.items():
        if v: mel.set_material_instance_texture_parameter_value(i, k, v)
        else: say('NO TEXTURE', name, k)
    mel.update_material_instance(i); lib.save_loaded_asset(i, False)
cloth = dict(team=('ffffff', 'linen', 2, 1.0, .8, 0), black=('2a2433', 'leather', 1.5, 1.0, .55, .7), navy=('434d78', 'linen', 2, .8, .8, .3), night=('2c2547', 'velvet', 2, .8, .85, .2), night_s=('2c2547', 'velvet', 2, .8, .85, .2), leather=('8a5338', 'leather', 1.5, 1.2, .55, 1), coat=('463750', 'leather', 1, 1.0, .7, .5), lining=('d9b27c', 'velvet', 2, .7, .8, 0), cream=('ead8b8', 'linen', 2, .8, .8, 0), fur=('f4ead9', 'fur', 2, 1.2, .95, 0),
    violet=('4c3c72', 'velvet', 2, .8, .8, .1), violet_in=('64407c', 'velvet', 2, .6, .5, 0), amber=('f0a63c', 'velvet', 2, .6, .5, 0), wood=('7d5542', 'wood', 1, 1, .6, .3), deep=('184a66', 'velvet', 2, .8, .8, .1), teal=('22a8a8', 'velvet', 2, .6, .45, 0), pearl=('e8f3ee', 'linen', 3, .3, .25, 0), foam=('bfeee4', 'linen', 3, .3, .45, 0), coral=('ff8a7a', 'linen', 3, .3, .4, 0), plum=('45203f', 'velvet', 2, .9, .8, .1), cope=('20263f', 'velvet', 2, .9, .75, .1), bone=('efe3c8', 'linen', 1, .4, .45, .3), sail=('f3e3c4', 'linen', 1.5, 1, .9, .2),
    flesh=('1c7f8c', 'scales', 1, 1, .3, 0), bone_dark=('ff6a66', 'linen', 1, .3, .45, 0), gum=('b8385a', 'linen', 1, .2, .2, 0), weed=('2f8a78', 'linen', 1, .4, .35, 0), gore=('c8102e', 'linen', 1, .2, .15, 0))
metal = dict(gold=('ffc04c', 'iron', 1, .35, .34, .6), brass=('f0b850', 'iron', 1, .35, .36, .6), iron=('8a96b0', 'iron', 1, .6, .42, .8), steel=('dfe8f4', 'iron', 1, .25, .28, .3))
if 'instances' in only:
    for k, (c, w, g, b, r, worn) in cloth.items():
        w = w if lib.does_asset_exist('/Game/Scans/%s_n' % w) else 'leather'
        inst('F_' + k, 'M_Cloth', dict(Repeat=g, Bump=b, Rough=r, Worn=worn, Specular=.1, Crew=float(k in ('team', 'bone_dark'))), dict(Lit=c), dict(Weave=T(w + '_n'), WeaveARM=T(w + '_a')))
    for k, (c, w, g, b, r, worn) in metal.items(): inst('F_' + k, 'M_Metal', dict(Repeat=g, Bump=b, Rough=r, Worn=worn, Metal=.72, Specular=.9, WeaveK=.35), dict(Lit=c), dict(Weave=T(w + '_n'), WeaveARM=T(w + '_a')))
    for k, c in dict(mill='f6c19c', lamp='b47350', sea='d59a70', fossil='f7e6e6').items():
        for part, face in (('skin', 0.), ('face', 1.)): inst('F_%s_%s' % (part, k), 'M_Face' if face else 'M_Skin', dict(Repeat=3, Bump=.0, WeaveK=0, Rough=.5, IsFace=face, Calm=.85 * face, Rim=.7), dict(Lit=c), dict(Face=lib.load_asset('/Game/Fighters/faces/face_' + k)))
    for k, (c, t, a) in dict(hair_mill=('d6d0dc', 'ffffff', 0.), hair_lamp=('34479a', '43dcea', .6), hair_lit=('52e4f2', 'c8ffff', .5), hair_sea=('18808e', '6ff0d2', .9), hair_foam=('7ff0d6', 'e8fff4', .6), hair_flood=('dcdff5', 'b9a0f0', .55)).items():
        inst('F_' + k, 'M_Hair', dict(Repeat=1, Bump=0, WeaveK=0, Rough=.5, Tips=a, Shine=.55 if k in ('hair_mill', 'hair_flood', 'hair_foam') else 1.0), dict(Lit=c, Tip=t))
    for k, c, g in (('glow', '6feaff', 2.2), ('glow_sea', '5cf5cf', 2.2), ('glow_flood', 'b46cff', 2.4), ('eye', 'ffb020', 2.4), ('lampglow', '7cc0ff', 2.6), ('glass_dark', '101018', 1)): inst('F_' + k, 'M_Flame', dict(Glow=g), dict(Lit=c))
    tiles = dict(stone=('9c95a3', '43416a', 'stone', 1, .75, .95, 0, .55, .14), trim=('cdc1b8', '615c7c', 'trim', 1, .7, .85, 0, .30, .16), slate=('46568c', '1d214c', 'slate', 1, 1.3, .62, 0, .28, .25), wood=('80584c', '33233a', 'wood', 1, 1.1, .85, 0, .12, .45), iron=('56617c', '262848', 'rust', 1, 1, .6, .7, 0, .35), brass=('e6b04a', '7d4a35', 'iron', 1, .5, .35, .9, 0, .1), bark=('624a5c', '281d38', 'bark', 1, 1.5, .95, 0, .55, .45), bone=('efe3cd', '9c87a0', 'trim', 1, .3, .6, 0, .10, .1), coal=('ff8a3a', 'c03010', 'rock', 1, 1, .9, 0, 0, .3))
    for k, (c, d, t, g, b, r, me, mo, real) in tiles.items(): inst('I_' + k, 'M_Island', dict(Repeat=g, Bump=b, Rough=r, Metal=me, Moss=mo, Real=real, Glow=6. if k == 'coal' else 0.), dict(Lit=c, Shade=d), dict(Scan=T(t + '_d'), ScanN=T(t + '_n'), ScanARM=T(t + '_a')))
    props = dict(dutch_ship_medium_hull=('80504a', '3a2642', .8, 0, .3), dutch_ship_medium_rigging=('5c4250', '2c2140', .9, 0, 0), dutch_ship_medium_sails=('d3c2c0', '7c6790', .95, 0, 0), gothic_statue=('a79fbd', '4c4476', .8, 0, .45), cannon_01=('4f5a78', '20223f', .55, .7, .15), rock_moss_set_02=('6f7a94', '2f3260', .9, 0, .6), boulder_03=('857da0', '3a3364', .9, 0, .55), coast_land_rocks_03=('7a7396', '2f2b58', .8, 0, .35), coastal_cliff_02=('8b7f9f', '3a3266', .9, 0, .45), dead_tree_trunk_02=('6d5268', '302246', .95, 0, .5), root_cluster_02=('5f465c', '2a1e40', .95, 0, .5), dry_branches_medium_01=('6a5062', '2c2040', .95, 0, .3),
        street_lamp_01=('4a5274', '1c1d38', .5, .75, 0), treasure_chest=('a06a48', '4c2c44', .7, .2, 0), wooden_crate_02=('97705a', '46304c', .85, 0, .1), wooden_barrels_01_barrel01=('8d604c', '3f2a46', .8, .2, .1), wooden_barrels_01_barrel02=('7d5a54', '382846', .8, .2, .1), wooden_barrels_01_pieces=('8d604c', '3f2a46', .85, 0, .1), large_castle_door=('7a5450', '38263f', .8, .2, 0), large_iron_gate=('4f5a78', '20223f', .55, .7, 0), brass_candleholders_01=('e6b04a', '7d4a35', .4, .8, 0), brass_candleholders_02=('e6b04a', '7d4a35', .4, .8, 0), brass_candleholders_03=('e6b04a', '7d4a35', .4, .8, 0), brass_candleholders_candles=('f6e6cc', 'b48a96', .6, 0, 0))
    for k, (c, d, r, me, mo) in props.items():
        t = dict(Scan=T(k + '_d'), ScanN=T(k + '_n'), ScanARM=T(k + '_a')); sail = k.endswith('sails')
        if sail: t['Cut'] = T(k + '_o')
        inst('I_' + k, 'M_Sail' if sail else 'M_Island', dict(Repeat=1, Bump=1., Rough=r, Metal=me, Moss=mo, Real=.14), dict(Lit=c, Shade=d), t)
    for k, c, g in (('street_lamp_01_glass', 'ffa24a', 1.5), ('street_lamp_01_bulb', 'ffe2a0', 9), ('Lantern_01_glass', 'ffae58', 1.7), ('brass_candleholders_flame', 'ffb84a', 12)): inst('I_' + k, 'M_Flame', dict(Glow=g), dict(Lit=c))
    inst('I_Lantern_01_brass', 'M_Island', dict(Metal=.9, Rough=.4, Real=.1), dict(Lit='e6b04a', Shade='7d4a35'), dict(Scan=T('iron_d'), ScanN=T('iron_n'), ScanARM=T('iron_a')))
    inst('I_grass', 'M_Grass'); inst('I_lawn', 'M_Grass', dict(Sway=.12), dict(Dark=(.034, .092, .088), Mid=(.066, .165, .115), Lite=(.15, .28, .14))); inst('I_nettle', 'M_Grass', dict(Sway=.14), dict(Dark=(.020, .060, .080), Mid=(.045, .150, .130), Lite=(.17, .36, .20))); inst('I_fern', 'M_Grass', dict(Sway=.12), dict(Dark=(.018, .050, .085), Mid=(.038, .125, .145), Lite=(.14, .32, .25))); inst('I_leaf', 'M_Leaf')
    say('instances made')
S = lambda n: lib.load_asset(L + 'Surfaces/' + n) if lib.does_asset_exist(L + 'Surfaces/' + n) else None
if 'dress' in only:
    lost = set()
    for p in lib.list_assets('/Game/Fighters', recursive=True) + lib.list_assets('/Game/Island', recursive=True) + lib.list_assets('/Game/Shapes', recursive=True):
        a = lib.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh):
            cls = p.split('/')[3]; ms = a.get_editor_property('materials'); new = []
            for m in ms:
                k = str(m.get_editor_property('material_slot_name')); s = S('F_%s_%s' % (k, cls) if k in ('skin', 'face') else 'F_' + k)
                if s: m.set_editor_property('material_interface', s)
                else: lost.add(k)
                new.append(m)
            ed = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
            for sec in range(ed.get_num_sections(a, 0)):
                try:
                    if str(new[ed.get_lod_material_slot(a, 0, sec)].get_editor_property('material_slot_name')) == 'face': ed.set_section_cast_shadow(a, 0, sec, False); say('face throws no shadow', cls)
                except Exception as e: say('FACE', cls, sec, str(e)[:120])
            a.set_editor_property('materials', new); a.set_editor_property('overlay_material', lib.load_asset(L + 'M_Ink')); lib.save_loaded_asset(a, False)
        elif isinstance(a, unreal.StaticMesh):
            for i, m in enumerate(a.get_editor_property('static_materials')):
                k = str(m.get_editor_property('material_slot_name')); s = {'glass': lib.load_asset(L + 'M_Window'), 'ground': lib.load_asset(L + 'M_Ground'), 'sea': lib.load_asset(L + 'M_Sea'), 'sky': lib.load_asset(L + 'M_Sky')}.get(k) or S('I_' + k)
                if s: a.set_material(i, s)
                else: lost.add(k)
            lib.save_loaded_asset(a, False)
    say('dressed; no surface for', sorted(lost))
say('finished')
