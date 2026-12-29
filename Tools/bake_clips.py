"""Puts every fighter's movements, as the Godot game really plays them, into copies of its models for Unreal.
python3 Tools/bake_clips.py CLIPS.json GODOT/game/art/models Import/fighters"""
import json, math, os, struct, sys
clips = json.load(open(sys.argv[1])); src, dst = sys.argv[2], sys.argv[3]; os.makedirs(dst, exist_ok=True)
def read(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; m = struct.unpack('<I', b[20 + n:24 + n])[0]
    return json.loads(b[20:20 + n]), bytearray(b[28 + n:28 + n + m])
def write(path, j, blob):
    while len(blob) % 4: blob.append(0)
    j['buffers'] = [{'byteLength': len(blob)}]; t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(blob)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
for who, set_ in clips.items():
    j, blob = read(f'{src}/{who}.glb'); used = set()
    for part in ('meshes', 'skins'): # drop the old movement data, keep everything else byte for byte
        for x in j[part]:
            if part == 'skins': used.add(x['inverseBindMatrices'])
            else:
                for p in x['primitives']: used |= set(p['attributes'].values()) | ({p['indices']} if 'indices' in p else set())
    acc, views, out, new = [], [], bytearray(), {}
    for i in sorted(used):
        a = dict(j['accessors'][i]); v = dict(j['bufferViews'][a['bufferView']]); at = v.get('byteOffset', 0)
        while len(out) % 4: out.append(0)
        v['byteOffset'] = len(out); out += blob[at:at + v['byteLength']]; views.append(v); a['bufferView'] = len(views) - 1; new[i] = len(acc); acc.append(a)
    for x in j['meshes']:
        for p in x['primitives']:
            p['attributes'] = {k: new[v] for k, v in p['attributes'].items()}
            if 'indices' in p: p['indices'] = new[p['indices']]
    for s in j['skins']: s['inverseBindMatrices'] = new[s['inverseBindMatrices']]
    j['accessors'], j['bufferViews'] = acc, views
    def add(vals, kind, width, bounds=False):
        while len(out) % 4: out.append(0)
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(vals) * 4}); out.extend(struct.pack(f'<{len(vals)}f', *vals))
        a = {'bufferView': len(views) - 1, 'componentType': 5126, 'count': len(vals) // width, 'type': kind}
        if bounds: a['min'], a['max'] = [vals[0]], [vals[-1]]
        acc.append(a); return len(acc) - 1
    node = {n.get('name'): i for i, n in enumerate(j['nodes'])}; j['animations'] = []
    for name, c in set_.items():
        t = [min(k / 60, c['len']) for k in range(c['n'])]
        if len(t) > 1 and t[-1] - t[-2] < 1e-6: t.pop()
        when = add(t, 'SCALAR', 1, True); an = {'name': name, 'samplers': [], 'channels': []}
        for bone, path, v in c['tracks']:
            w = 4 if path == 'rotation' else 3; v = v[:len(t) * w]
            if w == 4:
                for k in range(0, len(v), 4):
                    q = v[k:k + 4]; m = math.sqrt(sum(x * x for x in q)) * (-1 if k and sum(a * b for a, b in zip(q, v[k - 4:k])) < 0 else 1); v[k:k + 4] = [x / m for x in q]
            an['channels'].append({'sampler': len(an['samplers']), 'target': {'node': node[bone], 'path': path}}); an['samplers'].append({'input': when, 'output': add(v, 'VEC4' if w == 4 else 'VEC3', w), 'interpolation': 'LINEAR'})
        j['animations'].append(an)
    write(f'{dst}/{who}.glb', j, out); print(who, len(j['animations']), 'clips', round(os.path.getsize(f'{dst}/{who}.glb') / 1e6, 1), 'MB')
