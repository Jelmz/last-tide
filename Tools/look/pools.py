"""Writes Source/LastTide/Game/LtPools.h: where the pools are, so the mirror camera can rest while no water is in sight.
python3 Tools/look/pools.py land.glb [picture.png]"""
import json, os, struct, sys
import numpy as np
b = open(sys.argv[1], 'rb').read(); nj = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + nj]); d = b[28 + nj:]
part = lambda name: [j['meshes'][n['mesh']]['primitives'][0] for n in j['nodes'] if n.get('name') == name][0]
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = dict(SCALAR=1, VEC3=3)[a['type']]; return np.frombuffer(d, {5126: 'f4', 5125: 'u4', 5123: 'u2'}[a['componentType']], a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
def cells(p): q = np.clip(((p[:, [0, 2]] + 130) / 2).astype(int), 0, 129); m = np.zeros((130, 130), bool); m[q[:, 1], q[:, 0]] = True; return m
p = part('pools'); P = acc(p['attributes']['POSITION']); I = acc(p['indices']).reshape(-1, 3); level = P[:, 1].max(); E = acc(part('earth')['attributes']['POSITION'])
m = cells(np.concatenate([P[I].reshape(-1, 3), P[I].mean(1)])) & cells(E[E[:, 1] < level]) # the sheet is wider than the water that shows: the ground must lie below it
rows = []
for r in m: bits = ''.join('1' if v else '0' for v in r) + '00'; rows.append(''.join('%x' % int(bits[k:k + 4], 2) for k in range(0, 132, 4)))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Source/LastTide/Game/LtPools.h'), 'w').write('''// Where the pools are, in cells two tiles wide: one letter for four cells. Written by Tools/look/pools.py from the ground's own model.
#pragma once
namespace LtPools
{
	inline const char* const Rows[130] = {
%s
	};
	inline bool At(double X, double Y) // in tiles
	{
		if (X < -130 || Y < -130 || X >= 130 || Y >= 130) return false;
		const int I = int((X + 130) / 2), J = int((Y + 130) / 2); const char C = Rows[J][I / 4]; return ((C >= 'a' ? C - 'a' + 10 : C - '0') >> (3 - I %% 4)) & 1;
	}
}
''' % '\n'.join('\t\t"%s",' % r for r in rows))
print('wet', m.sum(), 'of', m.size, 'cells, water at', level)
if len(sys.argv) > 2: from PIL import Image; Image.fromarray((m * 255).astype('u1')).resize((520, 520), 0).save(sys.argv[2])
