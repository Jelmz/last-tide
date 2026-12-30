"""Writes the fighters' movements as plain numbers for moves.cpp. python3 Tools/moves.py OUT.bin"""
import json, re, struct, sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); out = open(sys.argv[1], 'wb'); HZ = 60
for who in ('mill', 'lamp', 'sea', 'fossil'):
    b = open('%s/../Import/night/heroes/%s.glb' % (HERE, who), 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); d = b[28 + n:]; N = j['nodes']
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = dict(SCALAR=1, VEC3=3, VEC4=4)[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(d, 'f4', a['count'] * w, o).reshape(-1, w).astype('f8')
    A = {a['name']: a for a in j['animations']}; joints = j['skins'][0]['joints']; up = {c: i for i, x in enumerate(N) for c in x.get('children', [])}
    flesh = [i for i in joints if not re.match(r'(skirt|over|sash|cape|hairs|hair|rag|hang)\w*_\d+$', N[i]["name"])]; flesh = sorted(flesh, key=lambda i: (lambda f, k: f(f, k))(lambda f, k: 0 if k not in up else 1 + f(f, up[k]), i)); at = {i: k for k, i in enumerate(flesh)}
    clips = ['idle', 'run', 'cast', 'cast2', 'slice', 'vault', 'hit', 'stun', 'whirl']; clips = [c for c in clips if c in A]
    out.write(struct.pack('<8sii', who.encode(), len(flesh), len(clips)))
    for i in flesh: p = up.get(i); out.write(struct.pack('<16si', N[i]['name'].encode()[:15], at.get(p, -1)))
    for c in clips:
        ch = {(q['target']['node'], q['target']['path']): A[c]['samplers'][q['sampler']] for q in A[c]['channels']}; long = max(j['accessors'][s['input']]['max'][0] for s in A[c]['samplers']); F = int(round(long * HZ)) + 1
        out.write(struct.pack('<8sfi', c.encode(), long, F)); T = np.minimum(np.arange(F) / HZ, long); R = np.zeros((F, len(flesh), 7), 'f4')
        for i in flesh:
            q0 = np.array(N[i].get('rotation', (0, 0, 0, 1)), 'f8'); p0 = np.array(N[i].get('translation', (0, 0, 0)), 'f8'); Q = np.tile(q0, (F, 1)); P = np.tile(p0, (F, 1))
            for path in ('rotation', 'translation'):
                s = ch.get((i, path))
                if s is None: continue
                t = acc(s['input'])[:, 0]; v = acc(s['output']).copy()
                if path == 'rotation':
                    for k in range(1, len(v)): v[k] *= np.sign(np.dot(v[k], v[k - 1])) or 1
                r = np.stack([np.interp(T, t, v[:, k]) for k in range(v.shape[1])], 1)
                if path == 'rotation': Q = r / np.linalg.norm(r, axis=1, keepdims=True)
                else: P = r
            R[:, at[i], :4] = Q; R[:, at[i], 4:] = P
        out.write(R.tobytes())
print('wrote', out.tell())
