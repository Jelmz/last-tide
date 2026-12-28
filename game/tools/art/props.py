# Turns Poly Haven scans (CC0) into game-ready props: fewer triangles, one material name per texture set.
# Run with Blender's Python: python props.py SRC_DIR OUT_DIR name...
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import Mesh, write
SRC, OUT, WANT = sys.argv[1], sys.argv[2], sys.argv[3:]
def load(n):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{SRC}/{n}/{n}.gltf')
    for o in bpy.data.objects:
        if o.type == 'MESH': o.data.transform(o.matrix_world); o.matrix_world = Matrix()
    return [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]
def thin(o, tris):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > tris: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tris / n; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
def take(objs, name, M=None):
    out = Mesh(); M = Matrix() if M is None else M; R = np.array(M.to_3x3()); T = np.array(M.translation); flip = np.linalg.det(R) < 0; Rn = np.linalg.inv(R).T
    for o in objs:
        me = o.data; me.calc_loop_triangles(); nl = len(me.loops)
        if not nl: continue
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
        nn = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', nn); nn = nn.reshape(-1, 3)
        uv = np.zeros(nl * 2, np.float32); 
        if me.uv_layers: me.uv_layers[0].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2) * [1, -1] + [0, 1]
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', t); t = t.reshape(-1, 3); mi = np.empty(len(t), np.int32); me.loop_triangles.foreach_get('material_index', mi)
        for k in np.unique(mi):
            mat = me.materials[k].name.split('.')[0] if len(me.materials) else name; tt = t[mi == k].ravel()
            key = np.concatenate([vi[tt][:, None], np.round(nn[tt] * 200).astype(np.int32), np.round(uv[tt] * 8192).astype(np.int32)], 1)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); L = tt[first]; I = inv.reshape(-1, 3)
            if flip: I = I[:, ::-1]
            out.add(mat, v[vi[L]] @ R.T + T, nn[L] @ Rn.T, uv[L], I)
    return out
def save(name, meshes): write(f'{OUT}/{name}.glb', meshes); print(name, {k: m.tris() for k, m in meshes.items()}, sorted({p for m in meshes.values() for p in m.parts}), flush=True)
def base(objs, ground=True):
    P = np.array([v.co for o in objs for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); return Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] if ground else 0)), hi - lo
def keep(o, f): # drop faces whose centre fails f
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[q for q in b.faces if not f(q.calc_center_median())], context='FACES'); b.to_mesh(o.data); b.free()
S = Matrix.Scale
def single(n, tris, scale=1.0, split=False, pick=None, rot=0.0):
    ob = load(n)
    if pick: ob = [o for o in ob if any(p in o.name for p in pick)]
    for o in ob: thin(o, tris if split else max(60, int(tris * len(o.data.polygons) / sum(len(q.data.polygons) for q in ob))))
    if split: r = {f'{n}_{i}': take([o], n, S(scale, 4) @ Matrix.Translation(base([o])[0])) for i, o in enumerate(sorted(ob, key=lambda o: o.name))}
    else: r = {n: take(ob, n, Matrix.Rotation(rot, 4, 'Z') @ S(scale, 4) @ Matrix.Translation(base(ob)[0]))}
    save(n.lower(), r)
def ship(v):
    ob = load('dutch_ship_medium'); d, dim = base(ob); s = .6
    # the wreck: masts snapped, rigging mostly gone, a hole stove in one side
    for o in ob:
        k = 7.0 + (v * 2.5); seed = Vector((v * 9.1, 3.3, 1.7)); n = o.name
        if 'sails' in n: keep(o, lambda c: noise.noise(c * .35 + seed) > .02 and c.z < 13)
        elif 'rigging' in n: keep(o, lambda c: c.z < k + 5 * noise.noise(Vector((c.x * .25, 0, 0)) + seed) + .3 * noise.noise(c * 4))
        else: keep(o, lambda c: not ((c.x - (3.0 if v else -4.5)) ** 2 / 5.5 + (c.z - 1.7) ** 2 / 2.2 + (0 if c.y * (1 if v else -1) > .4 else 9) < 1 + 1.3 * noise.noise(c * 1.4 + seed)))
    hull = [o for o in ob if 'hull' in o.name][0]; P = np.array([q.co for q in hull.data.vertices]); lo, hi = P.min(0), P.max(0); print('hull', lo, hi)
    M = Matrix.Translation((0, 0, -.35)) @ Matrix.Rotation(math.radians(13 if v else -16), 4, 'X') @ Matrix.Rotation(math.radians(-5), 4, 'Y') @ S(s, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] - .6))
    save(f'ship_{v}', {'ship': take(ob, 'ship', M)})
JOBS = {
    'ship_0': lambda: ship(0), 'ship_1': lambda: ship(1),
    'gothic_statue': lambda: single('gothic_statue', 16000, 1.25), 'cannon_01': lambda: single('cannon_01', 12000, .8), 'street_lamp_01': lambda: single('street_lamp_01', 9000, 1.15),
    'lantern_01': lambda: single('Lantern_01', 9000, 1.0), 'large_castle_door': lambda: single('large_castle_door', 6000), 'large_iron_gate': lambda: single('large_iron_gate', 9000),
    'wooden_barrels_01': lambda: single('wooden_barrels_01', 3000, 1.2, True), 'wooden_crate_02': lambda: single('wooden_crate_02', 3000, 1.2), 'treasure_chest': lambda: single('treasure_chest', 6000, 1.2),
    'rock_moss_set_02': lambda: single('rock_moss_set_02', 2500, 1.0, True), 'namaqualand_boulder_03': lambda: single('namaqualand_boulder_03', 6000), 'coast_land_rocks_03': lambda: single('coast_land_rocks_03', 14000), 'coastal_cliff_02': lambda: single('coastal_cliff_02', 26000),
    'dead_tree_trunk_02': lambda: single('dead_tree_trunk_02', 8000), 'fern_02': lambda: single('fern_02', 1500, 1.2, True), 'grass_medium_01': lambda: single('grass_medium_01', 900, 1.5, True, ['large', 'mid', 'tall']), 'grass_medium_02': lambda: single('grass_medium_02', 1200, 1.4, True),
    'nettle_plant': lambda: single('nettle_plant', 1500, 1.6, True), 'dry_branches_medium_01': lambda: single('dry_branches_medium_01', 1500, 1.2, True), 'brass_candleholders': lambda: single('brass_candleholders', 6000, 1.0, True), 'root_cluster_02': lambda: single('root_cluster_02', 3000, 1.2, True),
}
os.makedirs(OUT, exist_ok=True)
for w in WANT or JOBS: JOBS[w]()
