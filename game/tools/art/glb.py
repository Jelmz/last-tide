# A tiny GLB writer for static meshes: positions, normals, UVs, vertex colours, one surface per material name.
import json, struct, numpy as np
class Mesh:
    def __init__(s): s.parts = {}
    def add(s, mat, v, n, uv, idx, col=None):
        v = np.asarray(v, np.float32); p = s.parts.setdefault(mat, dict(v=[], n=[], u=[], c=[], i=[], k=0))
        col = np.ones((len(v), 4), np.float32) if col is None else np.broadcast_to(np.asarray(col, np.float32), (len(v), 4))
        p['v'].append(v); p['n'].append(np.asarray(n, np.float32)); p['u'].append(np.asarray(uv, np.float32)); p['c'].append(col); p['i'].append(np.asarray(idx, np.uint32).ravel() + p['k']); p['k'] += len(v)
    def tris(s): return sum(sum(len(i) for i in p['i']) for p in s.parts.values()) // 3
def write(path, meshes): # {name: Mesh}. Input is Z up, facing -Y; output is glTF's Y up.
    buf = bytearray(); views, acc, mats, ms, nodes = [], [], [], [], []
    def put(a, typ, ct, target, mm=False):
        while len(buf) % 4: buf.append(0)
        views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=target)); buf.extend(a.tobytes())
        d = dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=typ)
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    swap = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype(np.float32)
    for name, m in meshes.items():
        pr = []
        for mat, p in m.parts.items():
            v, n, u, c, i = (np.concatenate(p[k]) for k in 'vnuci')
            n = n / np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
            if mat not in mats: mats.append(mat)
            pr.append(dict(attributes=dict(POSITION=put(swap(v), 'VEC3', 5126, 34962, True), NORMAL=put(swap(n), 'VEC3', 5126, 34962), TEXCOORD_0=put(u, 'VEC2', 5126, 34962), COLOR_0=put((np.clip(c, 0, 1) * 255).astype(np.uint8), 'VEC4', 5121, 34962)), indices=put(i.astype(np.uint32)[:, None], 'SCALAR', 5125, 34963), material=mats.index(mat)))
            acc[pr[-1]['attributes']['COLOR_0']]['normalized'] = True
        ms.append(dict(name=name, primitives=pr)); nodes.append(dict(name=name, mesh=len(ms) - 1))
    while len(buf) % 4: buf.append(0)
    j = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, materials=[dict(name=m, doubleSided=m.startswith(('sail', 'leaf'))) for m in mats], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])).encode()
    j += b' ' * (-len(j) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(buf)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(buf), 0x004E4942) + buf)
