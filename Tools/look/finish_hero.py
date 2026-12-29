"""finish_hero.py <who> [size] [samples] -- one fighter, finished: spare triangles gone, everything painted onto one texture, the old skeleton and movements put back.
Writes game/hero_<who>.glb, .jpg (lit colour), _s.jpg (shade colour), _m.png (red metal, green team cloth, blue .5 hair / 1 skin)."""
import sys; sys.path.insert(0, '.'); from wear import *
from scipy.spatial import cKDTree
cls = sys.argv[1]; size = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 3; t0 = time.time(); say = lambda *a: print('HERO', cls, *a, round(time.time() - t0), 's', flush=True)
THIN = dict(black=.34, skin=.40, gold=.50, cream=.45, pearl=.45, plum=.50, fur=.60, violet=.55, violet_in=.5, team=.60, teal=.55, navy=.55, night=.55, foam=.55, deep=.6, iron=.65, leather=.55, amber=.55, lining=.6, coat=.7, cope=.6, bone=.6, coral=.6, sail=.5)
def thin(b):
    out = []
    for p in b.parts:
        k = THIN.get(p['mat'], 1.) * (1. if not p['new'] else 1.3)
        if k >= 1 or len(p['f']) < 200: out.append(p); continue
        q, inv = np.unique(p['v'].round(5), axis=0, return_inverse=True); inv = inv.ravel(); f = inv[p['f']]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; me = bpy.data.meshes.new('t'); me.from_pydata(q.tolist(), [], f.tolist()); o = link(bpy.data.objects.new('t', me)); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = k; d.use_collapse_triangulate = True
        dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); n = len(m2.vertices); v = np.empty(n * 3); m2.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = np.array([x.vertices[:] for x in m2.polygons if len(x.vertices) == 3])
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); nr = np.zeros((n, 3)); [np.add.at(nr, f[:, i], fn) for i in range(3)]; nr = unit(nr); d, i = cKDTree(np.column_stack([p['v'], p['n'] * .01])).query(np.column_stack([v, nr * .01])); out.append(dict(v=v, n=nr, uv=p['uv'][i], tone=p['tone'][i], J=p['J'][i], W=p['W'][i], f=f, mat=p['mat'], new=p['new']))
    b.parts = out
def buried(o, Jw, Ww): # faces with cloth or armour lying right on top of them all round
    me = o.data; src = np.empty(len(me.vertices), int); me.attributes['src'].data.foreach_get('value', src); lead = Jw[src, Ww[src].argmax(1)]; jt = np.array([lead[p.vertices[0]] for p in me.polygons]); bv = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]); rnd = random.Random(1); dirs = [Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() for _ in range(26)]; bad = []
    for p in me.polygons:
        c = p.center + p.normal * .003; far = 0; n = 0
        for d in dirs:
            if d.dot(p.normal) < .2: continue
            n += 1; h = bv.ray_cast(c, d, 3)
            if h[0] is None or h[3] > .07 or jt[h[2]] != jt[p.index]: far += 1
            if far > 1: break
        if n and far <= 1: bad.append(p.index)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in bad], context='FACES'); bm.to_mesh(me); bm.free(); return len(bad)
def unwrap(o, size):
    me = o.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMap'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=0, correct_aspect=True, scale_to_bounds=False, rotate_method='AXIS_ALIGNED'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT'); say('unwrapped')
    names = [m.name for m in me.materials]; K = {'p_face': 2.4, 'p_skin': .8, 'p_black': .75, 'p_leather': .85, 'p_fur': .7}; mi = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', mi); k = np.array([next((v for a, v in K.items() if n.startswith(a)), 1.) for n in names])[mi]; uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * np.repeat(k, 3)[:, None]; me.uv_layers[0].data.foreach_set('uv', uv.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(shape_method='AABB', rotate=True, rotate_method='CARDINAL', margin_method='FRACTION', margin=1.6 / size); bpy.ops.object.mode_set(mode='OBJECT'); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); q = uv.reshape(-1, 3, 2); a = q[:, 1] - q[:, 0]; c = q[:, 2] - q[:, 0]; say('packed, used', round(float(np.abs(a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]).sum() / 2), 2))
def paint_on(o, node, size, spp):
    sc = bpy.context.scene; im = bpy.data.images.new(node, size, size, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    for m in o.data.materials: t = m.node_tree; t.links.new(t.nodes[node].outputs[0], [n for n in t.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0].inputs[0]); n = t.nodes.get('TO') or t.nodes.new('ShaderNodeTexImage'); n.name = 'TO'; n.image = im; t.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = False; c.max_bounces = 0; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4; sc.render.bake.margin = 5; sc.render.bake.margin_type = 'EXTEND'; bpy.ops.object.bake(type='EMIT', use_clear=True); a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); say(node); return a.reshape(size, size, 4)[::-1, :, :3]
if __name__ == '__main__':
    if cls in ('levi', 'trap', 'dummy'): import beasts; dressed = beasts.dressed
    wipe(); b = dressed(cls); say('dressed', b.tris()); cls in ('levi', 'trap', 'dummy') or thin(b); say('thinned', b.tris()); mk = cloth.mats(cls, 'bake'); o = b.mesh(mk, lambda m: m not in cloth.GLOW); Jw, Ww = b.Jw, b.Ww
    say('buried', buried(o, Jw, Ww)); me = o.data; me.normals_split_custom_set_from_vertices([Vector(x.vector) if x.vector.length > .5 else v.normal for x, v in zip(me.attributes['nrm'].data, me.vertices)]); unwrap(o, size)
    from PIL import Image
    bake.save(bake.smooth(paint_on(o, 'PAINT', size, spp)), 'game/hero_%s.jpg' % cls, 94); bake.save(bake.smooth(paint_on(o, 'SHADE', size // 2, spp)), 'game/hero_%s_s.jpg' % cls, 92); Image.fromarray((np.clip(paint_on(o, 'MASK', size // 2, 1), 0, 1) * 255 + .5).astype('u1')).save('game/hero_%s_m.png' % cls)
    parts = [(o, 'hero_' + cls)]
    if any(p['mat'] in cloth.GLOW for p in b.parts): g = b.mesh(mk, lambda m: m in cloth.GLOW); g.data.attributes['src'].data.foreach_set('value', np.arange(len(g.data.vertices)) + len(Jw)); g.data.uv_layers.new(name='UVMap'); b.Jw = np.concatenate([Jw, b.Jw]); b.Ww = np.concatenate([Ww, b.Ww]); parts.append((g, 'hero_glow'))
    else: b.Jw, b.Ww = Jw, Ww
    n = b.write(parts, 'game/hero_%s.glb' % cls); say('written', n, 'tris', os.path.getsize('game/hero_%s.glb' % cls) // 1024, 'KB')
