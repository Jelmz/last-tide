"""Names what dump_layout.gd found and keeps only what Unreal places. python3 Tools/tidy_layout.py DUMP.json Import/island.json"""
import json, sys
d = json.load(open(sys.argv[1])); out = {'models': {}, 'plants': {}, 'lights': d['lights'], 'clumps': d['clumps']}; PLANT = {18: 'grass', 27: 'nettle', 24: 'fern', 4: 'fallen_leaves'}
for k, v in d['models'].items():
    name, res = k.split('|')
    if v.get('shader') == 'leaf.gdshader': out['plants'].setdefault(PLANT[v['tris']], []).extend(v['at']); continue
    if name.startswith('@') or res.startswith('mill.glb'): continue
    glb = res.split('::')[0]; stem = glb[:-4]; part = name[len(stem) + 1:]
    out['models'][f'{stem}/{part}'] = v['at']
json.dump(out, open(sys.argv[2], 'w'), separators=(',', ':'))
print(len(out['models']), 'models', sum(map(len, out['models'].values())), 'placed;', {k: len(v) for k, v in out['plants'].items()}, len(out['lights']), 'lights', len(out['clumps']), 'clumps')
