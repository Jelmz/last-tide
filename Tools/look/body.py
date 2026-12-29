"""body.py -- a fighter as plain arrays: read from its GLB, reshaped, given new parts, painted onto one texture, and written back round the same skeleton and movements."""
import bpy, bmesh, json, struct, math, sys, os, time, random, re
import numpy as np
sys.path.insert(0, '.'); from kit import *; import bake
from mathutils import Vector, Matrix; from mathutils.kdtree import KDTree; from mathutils.bvhtree import BVHTree
SRC = '/home/user/last-tide-ue/Import/fighters/'
CT = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}; WD = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def zup(a): return np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)
def yup(a): return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
Z = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float) # glTF to here
class Body:
    def __init__(s, cls):
        s.cls = cls; b = open(SRC + cls + '.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; s.g = json.loads(b[20:20 + n]); s.bin = b[28 + n:]; s.parts = []
        g = s.g; s.joints = g['skins'][0]['joints']; s.name = [g['nodes'][i]['name'] for i in s.joints]; s.id = {k: i for i, k in enumerate(s.name)}
        M = s.read(g['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); s.bind = np.array([Z @ np.linalg.inv(m) for m in M]); s.J = s.bind[:, :3, 3].copy() # where each joint sits
        par = {c: i for i, x in enumerate(g['nodes']) for c in x.get('children', [])}; s.par = [s.joints.index(par[i]) if par.get(i) in s.joints else -1 for i in s.joints]
        for p in g['meshes'][0]['primitives']:
            a = p['attributes']; q = lambda k: s.read(a[k]); w = q('WEIGHTS_0').astype(float); w = w / w.sum(1, keepdims=True); c = q('COLOR_0').astype(float) / 255
            s.parts.append(dict(v=zup(q('POSITION')).astype(float), n=zup(q('NORMAL')).astype(float), uv=q('TEXCOORD_0').astype(float), tone=np.full(len(w), .5), J=q('JOINTS_0').astype(int), W=w, f=s.read(p['indices']).reshape(-1, 3).astype(int), mat=g['materials'][p['material']]['name'], new=0))
    def read(s, i):
        a = s.g['accessors'][i]; v = s.g['bufferViews'][a['bufferView']]; m = WD[a['type']]; return np.frombuffer(s.bin, CT[a['componentType']], a['count'] * m, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, m).copy()
    # ---- choosing and dropping
    def tris(s): return sum(len(p['f']) for p in s.parts)
    def keep(s, p, vmask): # keep only faces whose corners all pass
        f = p['f'][vmask[p['f']].all(1)]; u = np.unique(f); m = np.full(len(p['v']), -1); m[u] = np.arange(len(u)); q = {k: (x[u] if k in ('v', 'n', 'uv', 'tone', 'J', 'W') else x) for k, x in p.items()}; q['f'] = m[f]; return q
    def drop(s, mats=None, on=None, where=None):
        """Remove faces by material, by the joint they mostly follow, or by a test on position."""
        out = []
        for p in s.parts:
            if mats and p['mat'] not in mats: out.append(p); continue
            k = np.ones(len(p['v']), bool)
            if on: ids = [s.id[x] for x in on]; k &= (p['W'] * np.isin(p['J'], ids)).sum(1) > .5
            if where: k &= where(p['v'])
            bad = k[p['f']].all(1); f = p['f'][~bad]
            if not len(f): continue
            u = np.unique(f); m = np.full(len(p['v']), -1); m[u] = np.arange(len(u)); q = {a: (x[u] if a in ('v', 'n', 'uv', 'tone', 'J', 'W') else x) for a, x in p.items()}; q['f'] = m[f]; out.append(q)
        s.parts = out
    def under(s, joint, stop=()): # a joint and all below it
        r = [s.id[joint]]
        for i, p in enumerate(s.par):
            if p in r and s.name[i] not in stop: r.append(i)
        return r
    # ---- proportions
    def reshape(s, groups):
        """groups: (joints, map, moves) -- every point follows the blend of its joints' maps; joints move too, so nothing slides when it moves."""
        n = len(s.name); fn = [None] * n; mv = s.J.copy()
        for ids, f, jf in groups:
            for i in ids: fn[i] = f; mv[i] = (jf or f)(s.J[i:i + 1])[0] if jf is not False else s.J[i]
        for p in s.parts:
            v = np.zeros_like(p['v'])
            for i in np.unique(p['J'][p['W'] > 0]):
                w = (p['W'] * (p['J'] == i)).sum(1); k = w > 0; q = p['v'][k]; v[k] += w[k, None] * (fn[i](q) if fn[i] else q + (mv[i] - s.J[i]))
            p['v'] = v
        s.moved(mv)
    def moved(s, mv):
        d = mv - s.J
        for i in range(len(s.J)): s.bind[i][:3, 3] += d[i]
        s.J = mv
    def grow(s, head=1., hand=1., fore=1., upper=1., foot=1., calf=1., thigh=1., chest=(1, 1)):
        g = []; J = lambda k: s.J[s.id[k]].copy()
        def about(c, k): c = np.asarray(c); k = np.asarray(k); return lambda p: c + (p - c) * k
        def round_(a, b, k): # fatter about a bone, no longer
            a = np.asarray(a); d = np.asarray(b) - a; d = d / np.linalg.norm(d)
            def f(p): r = p - a; t = (r @ d)[:, None] * d; return a + t + (r - t) * k
            return f
        hd = J('Head') - [0, 0, .02]; g.append((s.under('Head'), about(hd, head), None))
        for d in 'LR':
            h = J(d + '_Hand'); ids = [i for i in s.under(d + '_Hand') if s.name[i] != 'weapon' and not s.name[i].startswith('rag')]; f = about(h, hand); g.append((ids, f, None))
            if d == 'R': w = [i for i in s.under('weapon')]; o = f(J('weapon')[None])[0] - J('weapon'); g.append((w, (lambda o: lambda p: p + o)(o), None))
            g.append(([s.id[d + '_Forearm']], round_(J(d + '_Forearm'), h, fore), False)); g.append(([s.id[d + '_UpperArm']], round_(J(d + '_UpperArm'), J(d + '_Forearm'), upper), False))
            c = J(d + '_Foot') * [1, 1, 0]; g.append(([s.id[d + '_Foot']], about(c, foot), False)); g.append(([s.id[d + '_Toe0']], about(c, foot), None)); g.append(([s.id[d + '_Calf']], round_(J(d + '_Calf'), J(d + '_Foot'), calf), False)); g.append(([s.id[d + '_Thigh']], round_(J(d + '_Thigh'), J(d + '_Calf'), thigh), False))
        c = J('Spine2') * [0, 1, 0]
        if chest != (1, 1): f = about(c, (chest[0], chest[1], 1)); g.append(([s.id['Spine2'], s.id['Spine1']], f, False))
        s.reshape(g)
    # ---- adding
    def near(s, pts, mats=None, k=4, skip=()):
        """Weights for new points, taken from the closest points of what is already worn."""
        ps = [p for p in s.parts if (mats is None or p['mat'] in mats) and p['mat'] not in skip and not p['new']]; V = np.concatenate([p['v'] for p in ps]); JJ = np.concatenate([p['J'] for p in ps]); WW = np.concatenate([p['W'] for p in ps]); from scipy.spatial import cKDTree
        d, i = cKDTree(V).query(pts, k=k); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); oj = np.zeros((len(pts), 4), int); ow = np.zeros((len(pts), 4))
        for a in range(len(pts)):
            t = {}
            for b in range(k):
                for j, x in zip(JJ[i[a, b]], WW[i[a, b]]):
                    if x > 0: t[j] = t.get(j, 0) + x * w[a, b]
            r = sorted(t.items(), key=lambda q: -q[1])[:4]; z = sum(x for _, x in r)
            for c, (j, x) in enumerate(r): oj[a, c] = j; ow[a, c] = x / z
        return oj, ow
    def add(s, o, mat, joint=None, like=None, skip=(), smooth=True, W=None, uv=None):
        """Take a Blender object in as a part: fixed to one joint, or following whatever it lies on."""
        me = o.data if hasattr(o, 'data') else o; me.calc_loop_triangles(); n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        if hasattr(o, 'matrix_world'): m = np.array(o.matrix_basis); v = v @ m[:3, :3].T + m[:3, 3]
        f = np.array([t.vertices[:] for t in me.loop_triangles]); tone = np.full(n, .5); at = np.zeros((n, 2)); ca = me.color_attributes.get('tone')
        if ca:
            for l in me.loops: tone[l.vertex_index] = ca.data[l.index].color[0]
        if uv is not None: at = np.asarray(uv, float)
        elif me.uv_layers:
            for l in me.loops: at[l.vertex_index] = me.uv_layers[0].data[l.index].uv
        if W is not None: J, w = W
        elif joint: J = np.zeros((n, 4), int); J[:, 0] = s.id[joint]; w = np.zeros((n, 4)); w[:, 0] = 1
        else: J, w = s.near(v, like, skip=skip)
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr = np.zeros((n, 3)); [np.add.at(nr, f[:, i], fn) for i in range(3)]; nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-12
        s.parts.append(dict(v=v, n=nr if smooth else None, uv=at, tone=tone, J=J, W=w, f=f, mat=mat, new=1))
        if hasattr(o, 'data'): bpy.data.objects.remove(o)
    def solid(s, mats=None): # the surface to lay things on
        ps = [p for p in s.parts if mats is None or p['mat'] in mats]; o = 0; V = []; F = []
        for p in ps: V.append(p['v']); F.append(p['f'] + o); o += len(p['v'])
        return BVHTree.FromPolygons([Vector(x) for x in np.concatenate(V)], np.concatenate(F).tolist())
    # ---- one mesh, for painting
    def mesh(s, mats, only=None):
        ps = [p for p in s.parts if only is None or only(p['mat'])]; o = 0; V = []; F = []; mi = []; N = []; no = 0; names = []
        for p in ps:
            if p['mat'] not in names: names.append(p['mat'])
            V.append(p['v']); F.append(p['f'] + o); mi += [names.index(p['mat'])] * len(p['f']); o += len(p['v'])
        V = np.concatenate(V); F = np.concatenate(F); me = bpy.data.meshes.new(s.cls); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F)) * 3); me.polygons.foreach_set('material_index', mi); me.update(calc_edges=True); me.validate()
        for n in names: me.materials.append(mats(n))
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        def attr(name, kind, x): a = me.attributes.new(name, kind, 'POINT'); a.data.foreach_set('value' if kind in ('FLOAT', 'INT') else 'vector', np.asarray(x).ravel())
        attr('src', 'INT', np.arange(len(V))); attr('tone', 'FLOAT', np.concatenate([p['tone'] for p in ps])); attr('nrm', 'FLOAT_VECTOR', np.concatenate([p['n'] if p['n'] is not None else np.zeros_like(p['v']) for p in ps])); attr('uv0', 'FLOAT_VECTOR', np.column_stack([np.concatenate([p['uv'] for p in ps]), np.zeros(len(V))]))
        gold = np.concatenate([p['v'] for p in ps if p['mat'] == 'gold'] or [np.full((1, 3), 99.)]); from scipy.spatial import cKDTree; el = np.zeros(len(V)); [np.maximum.at(el, F[:, i], np.linalg.norm(V[F[:, i]] - V[F[:, (i + 1) % 3]], axis=1)) for i in range(3)]; attr('trim', 'FLOAT', np.where(el < .034, np.minimum(cKDTree(gold).query(V)[0], 1), 1)) # how far each point lies from a gold edge, for piping and patterns that follow the cut
        s.Jw = np.concatenate([p['J'] for p in ps]); s.Ww = np.concatenate([p['W'] for p in ps]); return link(bpy.data.objects.new(s.cls, me))
    # ---- writing back
    def write(s, objs, file, extra=()):
        """objs: (object, material name). The skeleton and every movement stay as they were; only the resting places of moved joints change."""
        g = json.loads(json.dumps(s.g)); keep = set(); 
        for a in g['animations']:
            for q in a['samplers']: keep |= {q['input'], q['output']}
        blob = bytearray(); acc = []; bvs = []; mp = {}
        def put(arr, kind, ct, target=None, mm=False):
            while len(blob) % 4: blob.append(0)
            v = dict(buffer=0, byteOffset=len(blob), byteLength=arr.nbytes)
            if target: v['target'] = target
            blob.extend(arr.tobytes()); bvs.append(v); a = dict(bufferView=len(bvs) - 1, componentType=ct, count=len(arr), type=kind)
            if mm: a['min'] = np.atleast_1d(arr.min(0)).astype(float).tolist(); a['max'] = np.atleast_1d(arr.max(0)).astype(float).tolist()
            acc.append(a); return len(acc) - 1
        for i in sorted(keep): a = s.g['accessors'][i]; x = s.read(i); mp[i] = put(x if WD[a['type']] > 1 else x.ravel(), a['type'], a['componentType'], mm='min' in a)
        for a in g['animations']:
            for q in a['samplers']: q['input'] = mp[q['input']]; q['output'] = mp[q['output']]
        IB = np.array([np.linalg.inv(np.linalg.inv(Z) @ b) for b in s.bind]); g['skins'][0]['inverseBindMatrices'] = put(IB.transpose(0, 2, 1).reshape(-1, 16).astype('<f4'), 'MAT4', 5126)
        R = [b[:3, :3] / np.linalg.norm(b[:3, :3], axis=0) for b in s.bind]
        for i, nd in enumerate(s.joints): # where a joint rests, seen from the one above
            p = s.par[i]
            if p >= 0: g['nodes'][nd]['translation'] = (np.linalg.inv(R[p]) @ (s.J[i] - s.J[p])).tolist()
        prims = []; g['materials'] = []; tot = 0
        for o, mat in objs:
            me = o.data; me.calc_loop_triangles(); L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); src = np.empty(len(me.vertices), int); me.attributes['src'].data.foreach_get('value', src); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', T)
            cn = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); uv = np.empty(len(me.loops) * 2); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
            key = np.column_stack([L, np.round(uv * 16384), np.round(cn * 60)]).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); v = L[first]; w = s.Ww[src[v]].astype('<f4'); w /= w.sum(1, keepdims=True); uu = uv[first].astype('<f4'); uu[:, 1] = 1 - uu[:, 1]
            j = s.Jw[src[v]].copy(); j[w == 0] = 0; g['materials'].append(dict(name=mat)); f = inv[T].astype('<u4'); tot += len(f) // 3
            prims.append(dict(material=len(g['materials']) - 1, indices=put(f, 'SCALAR', 5125, 34963), attributes=dict(POSITION=put(yup(P[v]).astype('<f4'), 'VEC3', 5126, 34962, True), NORMAL=put(yup(cn[first]).astype('<f4'), 'VEC3', 5126, 34962), TEXCOORD_0=put(uu, 'VEC2', 5126, 34962), JOINTS_0=put(j.astype('<u2'), 'VEC4', 5123, 34962), WEIGHTS_0=put(w, 'VEC4', 5126, 34962))))
        g['meshes'][0]['primitives'] = prims; g['accessors'] = acc; g['bufferViews'] = bvs
        while len(blob) % 4: blob.append(0)
        g['buffers'] = [dict(byteLength=len(blob))]; js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); open(file, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)); return tot
