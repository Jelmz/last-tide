"""Runs the scripts that build the look and the island against a pretend Unreal, and gives every line of shader they write to the compiler Unreal itself uses.
python3 -B Tools/compile/looks.py <scratch folder> <dxc> <libdxcompiler.so> <the Godot game>       (dxc: see dxc.cpp)
Then it looks up every model, material, movement, picture, pointer and sound the game's code asks for by name.
It finds missing pictures and models, surfaces nobody made, inputs that do not fit and shaders that will not compile. It cannot promise the names of Unreal's own properties."""
import glob, json, os, re, struct, subprocess, sys, types
ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../..'); B, DXC, LIB, GODOT = (os.path.abspath(p) for p in sys.argv[1:5]); os.makedirs(B, exist_ok=True); [os.remove(f) for f in glob.glob(B + '/*.hlsl')]
PC = 'C:/Lasttideunreal/LastTide/'; wrong, assets, jobs, spawned = [], {}, [], []
def bad(*a): wrong.append(' '.join(str(x) for x in a))

class Name(str): # any enum value
    def __getattr__(s, k):
        if k.startswith('__'): raise AttributeError(k)
        return Name(s + '.' + k)
class Obj:
    def __init__(s, kind='', *a, **k): s.__dict__.update(kind=kind, args=a, p=dict(k), path=k.get('path', ''))
    def set_editor_property(s, k, v): s.p[k] = v
    def get_editor_property(s, k):
        if k not in s.p: s.p[k] = Obj(k) if k not in ('vector_parameters', 'scalar_parameters', 'materials', 'static_materials') else []
        if k in ('materials', 'static_materials'): return Copies(s.p[k])
        return s.p[k]
    def get_name(s): return s.path.split('/')[-1] or s.kind
    def get_path_name(s): return s.path
    def get_class(s): return Obj(s.kind, path=s.kind)
    def __getattr__(s, k):
        if k.startswith('__'): raise AttributeError(k)
        return lambda *a, **q: Obj(k)
class Copies(list): # a list of Unreal's: whatever is read from it is a copy, and changing that changes nothing
    @staticmethod
    def one(m): o = Obj(m.kind); o.p.update(m.p); return o
    def __iter__(s): return (s.one(m) for m in list.__iter__(s))
    def __getitem__(s, i): return s.one(list.__getitem__(s, i))
KINDS = {}
def kind(name): # a class of Unreal's
    if name not in KINDS: KINDS[name] = type(name, (Obj,), dict(__init__=lambda s, *a, **k: Obj.__init__(s, name, *a, **k)))
    return KINDS[name]
def put(path, k, **p): path = path.split('.')[0]; assets[path] = o = kind(k)(path=path); o.p.update(p); return o
def glb(f): d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; return json.loads(d[20:20 + n])

loose = set() # made, but not on disk yet
def new(path, k, **p): o = put(path, k, **p); loose.add(o.path); return o
class Lib:
    does_asset_exist = staticmethod(lambda p: p.split('.')[0] in assets)
    @staticmethod
    def load_asset(p): return assets.get(p.split('.')[0]) or (None if p.startswith(('/Game/Night/tex/f', '/Game/Look/Surfaces')) else bad('nothing at', p))
    list_assets = staticmethod(lambda p, recursive=True: [a + '.' + a.split('/')[-1] for a in sorted(assets) if a.startswith(p + '/')])
    save_asset = staticmethod(lambda p, *a: loose.discard(p.split('.')[0]) or True); save_loaded_asset = staticmethod(lambda a, *b: loose.discard(a.path) or True)
    save_directory = staticmethod(lambda d, **k: [loose.discard(p) for p in list(loose) if p.startswith(d + '/')] and True)
    delete_asset = staticmethod(lambda p: assets.pop(p, None))
    duplicate_asset = staticmethod(lambda a, b: new(b, 'Pipeline'))
class Tools:
    def import_asset_tasks(s, ts):
        for t in ts:
            f = t.filename.replace(PC, ROOT + '/')
            if os.path.exists(f): new(t.destination_path + '/' + t.destination_name, 'Texture2D')
            else: bad('no picture', f)
    def create_asset(s, name, folder, cls, factory): return new(folder + '/' + name, cls.__name__)
def slots(j, m): return [kind('Slot')(material_slot_name=j['materials'][p['material']]['name'], material_interface=None) for p in m['primitives']]
class Interchange:
    def import_asset(s, where, src, q):
        f = src.path.replace(PC, ROOT + '/'); j = glb(f); n = where.split('/')[-1]; where += '/' + n
        if j.get('skins'): new(where + '/SkeletalMeshes/' + n + '_Skeleton', 'Skeleton'); [new(where + '/SkeletalMeshes/' + n + a['name'], 'AnimSequence') for a in j.get('animations', [])]; new(where + '/SkeletalMeshes/' + n, 'SkeletalMesh', materials=[x for m in j['meshes'] for x in slots(j, m)])
        else:
            for m in j['meshes']: new(where + '/StaticMeshes/' + m['name'], 'StaticMesh', static_materials=slots(j, m))
KIND = dict(ScalarParameter='float', VectorParameter='float3', TextureObjectParameter='Texture2D', WorldPosition='float3', VertexNormalWS='float3', TextureCoordinate='float2', ScreenPosition='float2', TwoSidedSign='float', PerInstanceRandom='float', ObjectPositionWS='float3', ActorPositionWS='float3', CameraPositionWS='float3', VertexColor='float3', TextureSampleParameter2D='float3')
def gives(a, out):
    if a.kind == 'Custom': return {'FLOAT' + str(i): 'float' + (str(i) if i > 1 else '') for i in range(1, 5)}[(a.p['output_type'] if not out else next((o.p['output_type'] for o in a.p['additional_outputs'] if o.p['output_name'] == out), 'NONE')).split('CMOT_')[-1]]
    if a.kind == 'CollectionParameter': c = a.p['collection']; n = a.p['parameter_name']; return 'float4' if any(v.p['parameter_name'] == n for v in c.p['vector_parameters']) else 'float' if any(v.p['parameter_name'] == n for v in c.p['scalar_parameters']) else bad('the world has no', n)
    if out: return {'RGBA': 'float4', 'RGB': 'float3', 'R': 'float', 'G': 'float', 'B': 'float', 'A': 'float'}[out]
    return KIND[a.kind] if a.kind in KIND else bad('what does', a.kind, 'give?')
class Mel:
    @staticmethod
    def create_material_expression(m, cls, x, y): e = cls(); e.kind = cls.__name__.replace('MaterialExpression', ''); e.p['of'] = m; m.p.setdefault('all', []).append(e); e.p['wires'] = {}; return e
    @staticmethod
    def delete_all_material_expressions(m): m.p['all'] = []
    @staticmethod
    def connect_material_expressions(a, out, b, into):
        if b.kind == 'Custom' and into not in [i.p['input_name'] for i in b.p['inputs']]: return False
        b.p['wires'][into] = (a, out); return True
    @staticmethod
    def connect_material_property(a, out, prop): a.p['of'].p.setdefault('ends', []).append((str(prop).split('MP_')[-1], a, out)); return True
    get_material_expression_input_names = staticmethod(lambda b: [])
    layout_material_expressions = update_material_instance = clear_all_material_instance_parameters = staticmethod(lambda *a: None)
    recompile_material = staticmethod(lambda m: shade(m))
    get_material_compile_errors = staticmethod(lambda m: [])
    @staticmethod
    def set_material_instance_parent(i, m): i.p['parent'] = m; i.p['said'] = {}; m or bad(i.path, 'has no master')
    @staticmethod
    def _tell(i, k, v, want):
        if i.p['parent'] and not any(e.kind in want and e.p.get('parameter_name') == k for e in i.p['parent'].p['all']): bad(i.path, 'sets', k, 'but', i.p['parent'].get_name(), 'has no such', want[0])
    set_material_instance_scalar_parameter_value = staticmethod(lambda i, k, v: Mel._tell(i, k, v, ['ScalarParameter']))
    set_material_instance_vector_parameter_value = staticmethod(lambda i, k, v: Mel._tell(i, k, v, ['VectorParameter']))
    set_material_instance_texture_parameter_value = staticmethod(lambda i, k, v: Mel._tell(i, k, v, ['TextureSampleParameter2D', 'TextureObjectParameter']))
def flat(f, seen):
    if f in seen: return ''
    seen.add(f); return re.sub(r'^#include "/Lt/([^"]+)".*$', lambda m: flat(m[1], seen), re.sub(r'^#pragma once.*$', '', open(ROOT + '/Shaders/' + f).read(), flags=re.M), flags=re.M)
SHARED = '''struct FView { float GameTime, RealTime, DeltaTime; float4 ViewSizeAndInvSize; float3 TranslatedWorldCameraOrigin; }; cbuffer V : register(b0) { FView View_; float4 Pn[32]; }; SamplerState Wrap_ : register(s0); struct FViewAll { float GameTime, RealTime, DeltaTime; float4 ViewSizeAndInvSize; float3 ViewForward; float4x4 ViewToClip; SamplerState MaterialTextureBilinearWrapedSampler, MaterialTextureBilinearClampedSampler; }; static FViewAll View;
struct FMaterialPixelParameters { float3 CameraVector; float3 WorldNormal; float TwoSidedSign; float4 SvPosition; }; struct FMaterialVertexParameters { float3 WorldPosition; float4 VertexColor; }; typedef float MaterialFloat; typedef float2 MaterialFloat2; typedef float3 MaterialFloat3; typedef float4 MaterialFloat4;
'''
def shade(m):
    slots = {}
    for e in m.p['all']:
        if e.p.get('use_custom_primitive_data'):
            i = e.p['primitive_data_index']; n = e.p['parameter_name']; w = range(i, i + (4 if e.kind == 'VectorParameter' else 1))
            for q in w:
                if slots.setdefault(q, (n, i)) != (n, i) and not (q == i + 3 and e.kind == 'VectorParameter') and not (slots[q][1] + 3 == q): bad(m.get_name(), 'uses slot', q, 'for both', slots[q][0], 'and', n)
        if e.kind != 'Custom': continue
        for i in e.p['inputs']:
            if i.p['input_name'] not in e.p['wires']: bad(m.get_name(), 'leaves', i.p['input_name'], 'loose')
        vertex, todo = False, [e] # does this end in moving points? Then it runs before there are pixels
        ends = m.p.get('ends', []); used = lambda x, seen: any(p == 'WORLD_POSITION_OFFSET' and a is x for p, a, _ in ends) or any(used(b, seen | {id(b)}) for b in m.p['all'] if id(b) not in seen and any(w[0] is x for w in b.p['wires'].values()))
        vertex = used(e, {id(e)}); par, arg, n = ['FMaterial%sParameters Parameters' % ('Vertex' if vertex else 'Pixel')], ['P'], 0; pre = ''
        for k, (a, out) in e.p['wires'].items():
            t = gives(a, out)
            if t == 'Texture2D': pre += 'Texture2D T_%s : register(t%d);\n' % (k, n); par.append('Texture2D %s, SamplerState %sSampler' % (k, k)); arg.append('T_%s, Wrap_' % k)
            else: par.append('%s %s' % (t, k)); arg.append('Pn[%d].%s' % (n, {'float': 'x', 'float2': 'xy', 'float3': 'xyz', 'float4': 'xyzw'}.get(t, 'x')))
            n += 1
        ty = gives(e, ''); outs = [(gives(e, o.p['output_name']), o.p['output_name']) for o in e.p['additional_outputs']]
        body = 'View.GameTime = View_.GameTime; View.ViewForward = Pn[29].xyz; View.ViewToClip = float4x4(Pn[25], Pn[26], Pn[27], Pn[28]); View.ViewSizeAndInvSize = View_.ViewSizeAndInvSize; View.MaterialTextureBilinearWrapedSampler = Wrap_; FMaterial%sParameters P = (FMaterial%sParameters)0; ' % (('Vertex',) * 2 if vertex else ('Pixel',) * 2) + ('P.CameraVector = normalize(Pn[30].xyz); ' if not vertex else '') + ''.join('%s o%d = 0; ' % (t, i) for i, (t, _) in enumerate(outs)) + 'float4 r = 0; r += (Custom(%s)).%s; ' % (', '.join(arg + ['o%d' % i for i in range(len(outs))]), {'float': 'xxxx', 'float2': 'xyxy', 'float3': 'xyzz', 'float4': 'xyzw'}[ty]) + ''.join('r += o%d%s; ' % (i, {'float': '', 'float2': '.xyxy', 'float3': '.xyzz', 'float4': ''}[t]) for i, (t, _) in enumerate(outs)) + 'return r;'
        code = SHARED + flat('Lt.ush', set()).join(['', '']) if False else SHARED; seen = set(); code += ''.join(flat(p.split('/')[-1], seen) for p in e.p['include_file_paths']) + pre + '\n#line 1 "the script"\n%s Custom(%s)\n{\n%s\n}\nfloat4 main() : %s { %s }\n' % (ty, ', '.join(par + ['inout %s %s' % o for o in outs]), e.p['code'], 'SV_Position' if vertex else 'SV_Target', body)
        f = '%s/%s_%d.hlsl' % (B, m.get_name(), m.p['all'].index(e)); open(f, 'w').write(code); jobs.append((f, 'vs_6_6' if vertex else 'ps_6_6'))

class Actor(Obj):
    def __init__(s, cls): Obj.__init__(s, cls.__name__); s.p['static_mesh_component'] = s.__dict__['static_mesh_component'] = Obj('StaticMeshComponent'); spawned.append(s)
    def get_component_by_class(s, c): return s.p.setdefault(c.__name__, c())
class LtTools:
    @staticmethod
    def scatter(owner, m, at, a, b, shadow, far): isinstance(m, kind('StaticMesh')) or bad('scatter was given', m); owner.p['many'] = owner.p.get('many', 0) + len(at); return Obj('Instances')
    simpler = staticmethod(lambda a, share: 9)
class Unreal(types.ModuleType):
    EditorAssetLibrary = Lib; MaterialEditingLibrary = Mel; LtTools = LtTools; log = staticmethod(lambda s: said.append(s))
    AssetToolsHelpers = types.SimpleNamespace(get_asset_tools=Tools); AssetRegistryHelpers = types.SimpleNamespace(get_asset_registry=lambda: types.SimpleNamespace(scan_paths_synchronous=lambda *a: None)); SystemLibrary = types.SimpleNamespace(get_command_line=lambda: '')
    InterchangeManager = types.SimpleNamespace(get_interchange_manager_scripted=Interchange, create_source_data=lambda f: Obj(path=f))
    @staticmethod
    def get_editor_subsystem(c): return types.SimpleNamespace(load_level=lambda m: True, new_level=lambda m: True, destroy_actor=lambda a: True, get_all_level_actors=lambda: spawned, spawn_actor_from_class=lambda cls, *a: Actor(cls), get_editor_world=lambda: None)
    EditorLoadingAndSavingUtils = types.SimpleNamespace(save_map=lambda w, m: True); MathLibrary = types.SimpleNamespace(make_rot_from_x=lambda v: v)
    def __getattr__(s, k):
        if k.startswith('__'): raise AttributeError(k)
        if k in ('BlendMode', 'MaterialShadingModel', 'MaterialSamplerType', 'SamplerSourceMode', 'CustomMaterialOutputType', 'MaterialProperty', 'MaterialDomain', 'TextureCompressionSettings', 'TextureAddress', 'TextureMipGenSettings', 'TextureGroup', 'TextureRenderTargetFormat', 'ComponentMobility', 'CollisionEnabled', 'AutoExposureMethod', 'BloomMethod', 'DynamicGlobalIlluminationMethod', 'ReflectionMethod', 'LightUnits'): return Name(k)
        return kind(k)
os.makedirs(B + '/shapes', exist_ok=True); q = open(ROOT + '/Tools/unreal/shapes.py', encoding='utf-8').read().replace("os.path.join(HERE, '..', '..', 'Import', 'shapes')", repr(B + '/shapes')).replace('C:/Lasttideunreal/Reference/last-tide', GODOT); open(B + '/shapes.py', 'w').write(q); subprocess.run([sys.executable, B + '/shapes.py'], check=True, stdout=subprocess.DEVNULL)
for f in glob.glob(B + '/shapes/*.glb'): j = glb(f); n = os.path.basename(f)[:-4]; [put('/Game/Shapes/%s/%s/StaticMeshes/%s' % (n, n, m['name']), 'StaticMesh', static_materials=slots(j, m)) for m in j['meshes']]
for p in ('/Game/Look/M_Ink',): put(p, 'Material')
sys.modules['unreal'] = Unreal('unreal')
real = glob.glob
for f in ('night.py', 'night_island.py'):
    said = []; s = open(ROOT + '/Tools/unreal/' + f, encoding='utf-8').read().replace(PC, ROOT + '/').replace("shutil.copy(f, '" + ROOT + "/Content/Cursors/')", 'None').replace("os.makedirs('" + ROOT + "/Content/Cursors', exist_ok=True)", 'None'); exec(compile(s, f, 'exec'), {'__name__': '__main__'})
    for l in said:
        if re.search(r'NOT JOINED|MISSING|NO TEXTURE|NO MODEL|PROPERTY|GRADE|no surface|no model|standing|FILE|finished', l): print(f, '|', l[3:300])
# ---- What the game asks for by name
for p in sorted(loose): bad(p, 'was made and never saved')
for k, a in assets.items():
    if k.startswith('/Game/Heroes/') and a.kind == 'SkeletalMesh':
        for m in a.p['materials']: m.p.get('material_interface') or bad(k, 'wears nothing on', m.p.get('material_slot_name'))
code = {os.path.basename(f): open(f, encoding='utf-8').read() for f in glob.glob(ROOT + '/Source/LastTide/Game/*.cpp')}; T = lambda t: re.findall(r'TEXT\("([^"]*)"\)', t); need = set(); fx = code['LtFx.cpp']
def ask(path): need.add(path); path in assets or bad('the game asks for', path, 'and nobody makes it')
for a, b in re.findall(r'TEXT\("([bgw]_\w+)"\)[^;]*?TEXT\("(X_\w+)"\)', fx): ask('/Game/Look/' + b)
for n in set(re.findall(r'TEXT\("([bgw]_\w+)"\)', fx)): ask('/Game/Shapes/fx/fx/StaticMeshes/' + n)
for n in set(re.findall(r'TEXT\("(X_\w+)"\)', fx)): ask('/Game/Look/' + n)
for t in code.values():
    for n in T(t):
        if n.startswith('/Game/') and '%' not in n and 'Maps' not in n: ask(n.split('.')[0])
want = T(re.search(r'for \(const TCHAR\* C2 : \{(.*?)\}', code['LtFighter.cpp'])[1])
for c in ('mill', 'lamp', 'sea', 'fossil'): # a movement only some have is allowed to be missing, but everyone stands, runs, is hit, is stunned and dies
    for a in want: k = '/Game/Heroes/%s/%s/SkeletalMeshes/%s%s' % (c, c, c, a); (a in ('idle', 'run', 'stun', 'hit', 'die') or (c == 'mill') == (a in ('whirl', 'slice', 'vault'))) and ask(k)
for a in ('idle', 'bite'): ask('/Game/Heroes/levi/levi/SkeletalMeshes/levi' + a)
data = open(ROOT + '/Source/LastTide/Rules/LtData.h', encoding='utf-8').read(); ids = re.findall(r'"([^"]+)"', re.search(r'SkillIds\[[^=]*=\s*\{(.*?)\}', data, re.S)[1])
for n in ids: ask('/Game/Screen/i_' + n)
for n in ('card_mill', 'card_lamp', 'card_sea', 'card_fossil') + tuple(T(re.search(r'for \(const TCHAR\* N : \{( TEXT\("logo"\).*?)\}', code['LtHands.cpp'])[1])): ask('/Game/Screen/i_' + n)
snd = {os.path.basename(f)[:-4] for f in glob.glob(GODOT + '/game/art/snd/*.ogg')} | {'menu'}; noise = code['LtNoise.cpp']
for n in set(T(noise)) - {'/Game/Sound/s_%s.s_%s', '%s_%d', 'thunder_%d', 'LT missing sound %s'}: n in snd or n + '_0' in snd or bad('no sound', n)
for n in ids: n in snd or n in ('tele', 'whirl') or bad('no sound for the skill', n)
for n in ('arrow', 'enemy', 'locked', 'text'):
    for z in (48, 62, 83, 124): os.path.exists(ROOT + '/Import/night/cursors/%s_%d.png' % (n, z)) or bad('no pointer', n, z)
kit = open(ROOT + '/Config/DefaultGame.ini', encoding='utf-8').read(); whole = re.findall(r'DirectoriesToAlwaysCook=\(Path="([^"]+)"', kit); some = set(re.findall(r'"(/Game/Look/\w+)\.', kit))
for n in sorted(need): n in some or any(n.startswith(w + '/') for w in whole) or bad('would be missing from the packaged game:', n)
print(len(need), 'things asked for by name')
open(B + '/list.txt', 'w').write(''.join('%s %s\n' % j for j in jobs)); r = subprocess.run([DXC, LIB, B + '/list.txt'], capture_output=True, text=True).stdout; print('\n'.join(l.replace(B + '/', '')[:260] for l in r.split('\n') if not l.startswith('ok ') and l.strip())); print('\n'.join('wrong: ' + w for w in wrong) or 'nothing wrong with the scripts'); print(len(assets), 'assets,', len(spawned), 'things on the island'); sys.exit(bool(wrong) or 'BAD ' in r)
