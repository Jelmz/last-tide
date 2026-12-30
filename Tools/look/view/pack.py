"""pack.py out.png [at=x,z] [zoom=1] [w=1920] [heroes=1] ... -- gathers what one camera sees and draws it with the game's own shaders."""
import sys, os, json, struct, math, subprocess, time
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
A = dict(a.split('=', 1) for a in sys.argv[2:]); OUT = sys.argv[1]; FX, FZ = map(float, A.get('at', '-3.5,3.0').split(',')); ZOOM = float(A.get('zoom', 1)); W = int(A.get('w', 1920)); H = int(A.get('h', W * 9 // 16)); T = float(A.get('t', 3.0)); G = '../blender/game/'; UE = '/home/user/last-tide-ue/'; t0 = time.time()
def glb(file):
    b = open(file, 'rb').read(); nj = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + nj]); d = b[28 + nj:]; out = {}
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; ty = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}[a['componentType']]; n = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0)
        q = np.frombuffer(d, ty, a['count'] * n, o).reshape(-1, n) if not st or st == n * np.dtype(ty).itemsize else np.stack([np.frombuffer(d, ty, n, o + k * st) for k in range(a['count'])]); return q.astype('f4') / {'u1': 255., 'u2': 65535.}.get(ty, 1) if a.get('normalized') else q
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        tr = np.array(nd.get('translation', [0, 0, 0]), 'f4'); m = j['meshes'][nd['mesh']]; ps = []
        for p in m['primitives']:
            at = p['attributes']; P = acc(at['POSITION']) + tr; n = len(P); ps.append(dict(P=P, N=acc(at['NORMAL']), U=acc(at['TEXCOORD_0']) if 'TEXCOORD_0' in at else np.zeros((n, 2), 'f4'), C=acc(at['COLOR_0']) if 'COLOR_0' in at else np.ones((n, 4), 'f4'), I=acc(p['indices']).astype('u4').ravel(), mat=j['materials'][p['material']]['name'].split('.0')[0] if 'material' in p else ''))
        out[nd['name']] = ps
    return out
CACHE = {}
def model(f):
    if f not in CACHE: CACHE[f] = glb(G + f + '.glb') if os.path.exists(G + f + '.glb') else None
    return CACHE[f]
blob = bytearray(); draws = []; texs = {}; meshes = {}
def lin(h): f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; return [f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
def push(a):
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(np.ascontiguousarray(a).tobytes()); return o
def upload(key, p):
    if key not in meshes:
        n = len(p['P']); C = p['C'] if p['C'].shape[1] == 4 else np.concatenate([p['C'], np.ones((n, 1), 'f4')], 1); V = np.concatenate([p['P'], p['N'], p['U'], C], 1).astype('f4'); meshes[key] = dict(v=push(V), n=n, i=push(p['I'].astype('u4')), c=len(p['I']))
    return meshes[key]
def draw(key, p, inst, kind, paint=None, pars=(), two=False, shadow=True):
    if not len(inst): return
    if kind in (4, 5, 6): p = dict(p, C=np.repeat(p['U'][:, :1], 4, 1)) # how far up the blade, or how bright the leaf
    inst = np.asarray(inst, 'f4').reshape(-1, 16); draws.append(dict(mesh=upload(key, p), inst=push(inst), k=len(inst), kind=kind, paint=paint, pars=[list(map(float, q)) for q in pars], two=two, shadow=shadow))
STAGE = 'eye' in A # a camera anywhere, looking anywhere: eye=x,up,z to=x,up,z in the island's own places
if STAGE:
    EYE = np.array(list(map(float, A['eye'].split(',')))); TO = np.array(list(map(float, A['to'].split(',')))); AH = (TO - EYE)[[0, 2]]; AH = AH / np.hypot(*AH); FAR = float(A.get('far', 95)); CONE = math.cos(math.radians(float(A.get('cone', 40))))
    def near(x, z, r=34):
        d = np.array([x - EYE[0], z - EYE[2]]); q = math.hypot(*d); return q < 9 or (q < FAR * r / 34 and d @ AH > q * CONE)
else: near = lambda x, z, r=34: math.hypot(x - FX, z - FZ) < r * max(1, ZOOM)
def mat16(t, s=1.0, rnd=.5): return [t[0] * s, t[1] * s, t[2] * s, 0, t[3] * s, t[4] * s, t[5] * s, 0, t[6] * s, t[7] * s, t[8] * s, 0, t[9], t[10], t[11], rnd]
def yaw16(x, y, z, a, s=1.0, rnd=.5): c, q = math.cos(a) * s, math.sin(a) * s; return [c, 0, -q, 0, 0, s, 0, 0, q, 0, c, 0, x, y, z, rnd]
R = np.random.default_rng(3); data = json.load(open(UE + 'Import/island.json')); lights = []; missing = set(); GLOW = {'glow_t': ('18d8c0', 9, 'd8fff0'), 'glow_a': ('ff7a1c', 15, 'ffe2a0')}
def dress(f, part, ps, inst, tex): # one mesh with whatever surfaces it wears
    for i, p in enumerate(ps):
        k = '%s/%s/%d' % (f, part, i); m = p['mat']
        if part.endswith('_ink'): draw(k, p, inst, 8, shadow=False)
        elif m in GLOW: c = GLOW[m]; draw(k, p, inst, 7, pars=[(0, 0, 0, 0), lin(c[0]) + [c[1]], lin(c[2]) + [0]], shadow=False)
        elif m == 'leaf': draw(k, p, inst, 5, two=True)
        else: draw(k, p, inst, 0, tex if os.path.exists(G + tex) else '%s__%s.jpg' % (f, m), pars=[(0, .75, 0, 0)])
WHOLE = ('crypt', 'chapel', 'house', 'tower'); 
for key, ts in data['models'].items():
    f, part = key.split('/'); inst = [mat16(t, rnd=R.random()) for t in ts if near(t[9], t[11], 30 if f in ('rock_moss_set_02', 'small', 'dry_branches_medium_01') else 40)]; kind = f.split('_')[0]
    if not inst: continue
    if kind in WHOLE or kind == 'tree':
        if kind == 'tree': inst = [[v * .80 if i < 12 else v for i, v in enumerate(q)] for q in inst]
        mo = model(f)
        if mo is None: missing.add(f); continue
        for n, ps in mo.items(): dress(f, n, ps, inst, f + '.jpg')
    elif kind == 'street':
        for n, ps in (model('street_lamp') or {}).items(): dress('street_lamp', n, ps, inst, 'street_lamp.jpg')
        for q in inst: x, z = q[12] + q[0] * 1.07, q[14] + q[2] * 1.07; lights += [[x, z, 2.35, 130, 'ff8c38', 12]]
    else:
        g = 'graves' if part.startswith('grave') else f; mo = model(g)
        if mo is None: missing.add(g); continue
        for n, ps in mo.items():
            if n.lower() in (part.lower(), part.lower() + '_ink') or len([x for x in mo if not x.endswith('_ink')]) == 1: dress(g, n, ps, inst, g + '.jpg')
land = model('land'); one = [yaw16(0, 0, 0, 0)]; draw('flags', land['flags'][0], one, 1); draw('earth', land['earth'][0], one, 2); draw('pools', land['pools'][0], one, 3, shadow=False)
if STAGE or near(0, 0, 0) or math.hypot(FX, FZ) + 34 * max(1, ZOOM) > float(A.get('tide', 106)): draw('sea', glb('shapes/sea.glb')['sea'][0], one, 10, pars=[(float(A.get('tide', 106)), 0, 0, 0)], shadow=False)
for n, ps in (model('plaza') or {}).items(): dress('plaza', n, ps, one, 'plaza.jpg')
gr = json.load(open(G + 'growth.json')); gm = model('growth')
for what, kind, name in (('tufts', 4, 'tuft'), ('lilies', 6, 'lily')):
    L = [q for q in gr[what] if near(q[0], q[1], 27)]
    for k in range(3): draw('%s%d' % (name, k), gm['%s_%d' % (name, k)][0], [yaw16(x, -.07, z, math.radians(a), s, R.random()) for i, (x, z, a, s) in enumerate(L) if i % 3 == k], kind, two=True, shadow=kind == 6)
for t in data['plants']['fallen_leaves']:
    pass
fl = [t for t in data['plants']['fallen_leaves'] if near(t[9], t[11], 27)]
if fl: draw('fallen', gm['fallen'][0], [yaw16(t[9], .045, t[11], R.random() * 6.28, R.uniform(.08, .14)) for t in fl], 5, two=True, shadow=False)
for l in data['lights']:
    if l['street'] or l['at'] == [0, 0, 0] or not near(l['at'][0], l['at'][2], 32): continue
    cold = l['color'] == '8ce6bf'; lights.append([l['at'][0], l['at'][2], l['at'][1], l['energy'] * (9 if cold else 7), '22e8cc' if cold else 'ff8c38', l['range'] * 1.1])
if 'clip' in A: exec(open('clip.py').read())
elif STAGE: exec(open('stage.py').read())
elif 'crowd' in A: exec(open('crowd.py').read())
elif A.get('heroes', '1') != '0' and os.path.exists('fight.py'): exec(open('fight.py').read())
# ---- soft shade at the foot of whatever stands on the ground
if not os.path.exists(G + 'shade.png'):
    import re; n = 1024; y, x = np.mgrid[0:n, 0:n]; x = (x + .5) / n * 260 - 130; y = (y + .5) / n * 260 - 130; m = np.zeros((n, n))
    for k, v in re.findall(r'\{ SolidKind::(\w+), ([^}]*?) \}', open(UE + 'Source/LastTide/Rules/LtData.h').read()):
        sx, sy, a, hw, hh, _, r, _, c, sn = map(float, v.split(',')); dx, dy = x - sx, y - sy; u = dx * c + dy * sn; q = -dx * sn + dy * c; m = np.maximum(m, ((abs(u) < hw) & (abs(q) < hh) if hw else np.hypot(dx, dy) < r).astype(float))
    Image.fromarray(((1 - .62 * np.clip(gaussian_filter(m, 4.2) * 1.6, 0, 1)) * 255).astype('u1')).save(G + 'shade.png')
lights = sorted((l for l in lights if near(l[0], l[1], 30)), key=lambda l: math.hypot(l[0] - FX, l[1] - FZ))[:120]
# ---- the camera and the sun, in the island's own axes with z up
D = np.array([.4545, .766, .4545]); D /= np.linalg.norm(D); F = np.array([FX, .9 + float(A.get('up', 0)), FZ]); eye = F + D * 37.8 * ZOOM
if STAGE: eye, F = EYE, TO
def look(e, f, up): z = e - f; z /= np.linalg.norm(z); x = np.cross(up, z); x /= np.linalg.norm(x); y = np.cross(z, x); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = x, y, z; m[:3, 3] = -m[:3, :3] @ e; return m
fn = 1 / math.tan(math.radians(float(A.get('fov', 30))) / 2); n_, f_ = (.3, 1500.) if STAGE else (2., 160.); pr = np.array([[fn * H / W, 0, 0, 0], [0, fn, 0, 0], [0, 0, -(f_ + n_) / (f_ - n_), -2 * f_ * n_ / (f_ - n_)], [0, 0, -1, 0]]); SW = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); VP = pr @ look(eye, F, np.array([0, 1., 0])) @ SW
sun = np.array([-.55, .42, -.72]); sun /= np.linalg.norm(sun); S_ = float(A.get('shade', 30)) * max(1, ZOOM); sv = look(F + sun * 80, F, np.array([0, 1., 0])); so = np.diag([1 / S_, 1 / S_, -1 / 80., 1.]); so[2, 3] = -1.; SVP = so @ sv @ SW; sw = lambda v: [float(v[0]), float(v[2]), float(v[1])]
WL = -.13; MR = np.eye(4); MR[2, 2] = -1; MR[2, 3] = 2 * WL; MVP = VP @ MR; meye = sw(eye); meye[2] = 2 * WL - meye[2] # the island turned over at the water's face
json.dump(dict(peek=int('peek' in A), mirror=float(A.get('mirror', 1)), mvp=MVP.T.ravel().tolist(), mivp=np.linalg.inv(MVP).ravel().tolist(), meye=meye, w=W, h=H, draws=draws, vp=VP.T.ravel().tolist(), svp=SVP.T.ravel().tolist(), ivp=np.linalg.inv(VP).ravel().tolist(), svpr=SVP.ravel().tolist(), eye=sw(eye), sun=sw(sun), t=T, sunk=float(A.get('sun', 7.5)), moon=float(A.get('moon', 1.1)), sky=float(A.get('sky', 1.25)), mist=float(A.get('mist', 0.0012)), low=float(A.get('low', .1)), open=int(STAGE), lights=[[l[0], l[1], l[2], l[3] * float(A.get('lamp', 1))] + lin(l[4]) + [l[5]] for l in lights], fx=globals().get('fxs', []), size=len(blob)), open('out/scene.json', 'w')); open('out/scene.bin', 'wb').write(blob)
print('packed', len(draws), 'draws', sum(d['mesh']['c'] // 3 * d['k'] for d in draws) // 1000, 'k tris', len(blob) >> 20, 'MB', 'lights', len(lights), 'missing', sorted(missing), round(time.time() - t0, 1), 's', flush=True)
r = subprocess.run(['node', 'view.js', G], capture_output=True, text=True); print(r.stdout[-1500:], r.stderr[-1500:]); a = np.fromfile('out/hdr.bin', 'f4').reshape(H, W, 4)[::-1, :, :3]; ss = int(A.get('ss', 1)); a = a if ss == 1 else np.clip(a, 0, 12).reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3)); np.save('out/hdr.npy', a.astype('f2'))
import grade; Image.fromarray(grade.grade(a)).save(OUT); print('done', round(time.time() - t0, 1), 's')
