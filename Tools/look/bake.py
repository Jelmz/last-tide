"""bake.py name size [samples] -- turns a painted model into a game model: hidden faces gone, one texture, an ink shell, glowing parts apart.
Writes game/<name>.glb and game/<name>.jpg"""
import bpy, bmesh, sys, math, time, random, os
import numpy as np
sys.path.insert(0, '.'); from kit import *; import art, town
from mathutils import Vector; from mathutils.bvhtree import BVHTree
t0 = time.time(); say = lambda *a: print('BAKE', name, *a, round(time.time() - t0), 's', flush=True)
MAKE = {'crypt_0': lambda: art.crypt(1, 'glow_t'), 'crypt_1': lambda: art.crypt(5, 'glow_t', 1), 'chapel_0': lambda: town.chapel(1), 'chapel_1': lambda: town.chapel(2), 'house_0': lambda: town.house(1), 'house_1': lambda: town.house(2), 'tower_0': lambda: town.tower(0), 'tower_1': lambda: town.tower(1),
    'street_lamp': art.lamp, 'anchor': art.anchor, 'tree_0': lambda: art.tree(21, 8.2, 5200, (1, -.6)), 'tree_1': lambda: art.tree(22, 7.6, 4900, (-.4, .8)), 'tree_2': lambda: art.tree(23, 9.0, 5600, (.6, .4)), 'graves': lambda: [art.grave(k % 3, k) for k in range(4)], 'plaza': art.plaza}
INKED = {'plaza': 0}
def unseen(o, ground=True):
    """Drop faces no eye can reach: the insides of walls, the undersides of stones."""
    me = o.data; bv = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]); rnd = random.Random(1); dirs = [Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) + .35)).normalized() for _ in range(40)]; bad = []
    for p in me.polygons:
        ok = False # a bent face can stand proud of its own middle, so several points on it are tried, each held well clear
        if not (ground and p.center.z < -.03 and p.normal.z < .3):
            far = max((me.vertices[v].co - p.center).length for v in p.vertices); off = min(.035, .012 + far * .05)
            for q in [p.center] + [p.center.lerp(me.vertices[v].co, .7) for v in p.vertices]:
                c = q + p.normal * off
                for d in dirs:
                    if d.dot(p.normal) < .12 or d.z < -.25: continue
                    if bv.ray_cast(c, d, 30)[0] is None: ok = True; break
                if ok: break
        if not ok: bad.append(p.index)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in bad], context='FACES'); bm.to_mesh(me); bm.free(); return len(bad)
def take(o, names): # split off the faces that wear these materials
    idx = {i for i, m in enumerate(o.data.materials) if m.name.split('.')[0] in names}
    if not idx: return None
    q = o.copy(); q.data = o.data.copy(); link(q); q.name = o.name + '_glow'
    for ob, inside in ((o, False), (q, True)):
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index in idx) != inside], context='FACES'); bm.to_mesh(ob.data); bm.free()
    if not q.data.polygons: bpy.data.objects.remove(q); return None
    return q
def bake(objs, size, spp, ground=True, uv=True, margin=2.0):
    sc = bpy.context.scene; bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if uv:
        for o in objs:
            while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
            o.data.uv_layers.new(name='UVMap')
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=0, correct_aspect=True, scale_to_bounds=False, rotate_method='AXIS_ALIGNED'); say('unwrapped')
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(shape_method='AABB', rotate=True, rotate_method='CARDINAL', margin_method='FRACTION', margin=margin / size); bpy.ops.object.mode_set(mode='OBJECT'); say('packed')
    im = bpy.data.images.new('paint', size, size, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; seen = set()
    for o in objs:
        for m in o.data.materials:
            if m.name in seen or 'PAINT' not in m.node_tree.nodes: continue
            seen.add(m.name); t = m.node_tree; t.links.new(t.nodes['PAINT'].outputs[0], [n for n in t.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0].inputs[0]); n = t.nodes.new('ShaderNodeTexImage'); n.image = im; t.nodes.active = n
    if ground: bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -.02)); g = bpy.context.object; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = False; c.max_bounces = 0; sc.render.bake.margin = 6; sc.render.bake.margin_type = 'EXTEND'; bpy.ops.object.bake(type='EMIT', use_clear=True); say('baked')
    a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(size, size, 4)[::-1, :, :3]
    if ground: bpy.data.objects.remove(g)
    return a
def smooth(a, k=1): # quiet the last of the sampling grain without losing brush marks
    from scipy.ndimage import median_filter
    return np.stack([median_filter(a[..., i], 3) for i in range(3)], -1) * .7 + a * .3
def save(a, file, q=93):
    from PIL import Image; s = np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055); Image.fromarray((np.clip(s, 0, 1) * 255 + .5).astype(np.uint8)).save(file, quality=q, subsampling=0)
def shell(o, k=.022):
    q = o.copy(); q.data = o.data.copy(); link(q); q.name = o.name + '_ink'; bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bm.normal_update()
    for v, n in [(v, v.normal.copy()) for v in bm.verts]: v.co += n * k
    bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(q.data); bm.free(); q.data.materials.clear(); m = bpy.data.materials.get('ink') or bpy.data.materials.new('ink'); q.data.materials.append(m)
    for a in list(q.data.color_attributes): q.data.color_attributes.remove(a)
    for p in q.data.polygons: p.material_index = 0
    return q
def out(objs, file):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=file, use_selection=True, export_format='GLB', export_yup=True, export_apply=False, export_normals=True, export_tangents=False, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False)
if __name__ == '__main__':
    name, size = sys.argv[1], int(sys.argv[2]); spp = int(sys.argv[3]) if len(sys.argv) > 3 else 6; wipe(); art.mats(); r = MAKE[name](); r = list(r) if isinstance(r, (tuple, list)) else [r]
    sc = bpy.context.scene; crown = [o for o in r if o.name.startswith('crown')]; r = [o for o in r if o not in crown]; glows = []; r0 = sum(len(o.data.polygons) for o in r)
    for i, o in enumerate(r):
        o.name = name if len(r) == 1 else 'grave_%d' % i; o.data.name = o.name; q = take(o, ('glow_t', 'glow_a')); q and glows.append(q)
    gone = sum(unseen(o, name != 'plaza') for o in r); say('faces', r0, 'hidden', gone)
    if name == 'graves':
        for i, o in enumerate(r): o.location.x = i * 3 # apart, so none shades another
        bpy.context.view_layer.update()
    a = bake(r, size, spp); save(smooth(a), 'game/%s.jpg' % name)
    for o in r: o.location = (0, 0, 0)
    ink = [shell(o) for o in r] if INKED.get(name, 1) else []; paint = bpy.data.materials.new('paint_' + name)
    for o in r: o.data.materials.clear(); o.data.materials.append(paint); [setattr(p, 'material_index', 0) for p in o.data.polygons]
    for o in crown: # each leaf's tone goes where the engine will not touch it: into a texture coordinate
        o.name = name + '_crown'; o.data.name = o.name; me = o.data; ca = me.color_attributes[0]; uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); me.uv_layers.active = uv
        for l in me.loops: uv.data[l.index].uv = (ca.data[l.index if ca.domain == 'CORNER' else l.vertex_index].color[0], 1.)
    out(r + ink + glows + crown, 'game/%s.glb' % name); say('tris', sum(len(p.vertices) - 2 for o in r for p in o.data.polygons), 'files', os.path.getsize('game/%s.glb' % name) // 1024, 'KB', os.path.getsize('game/%s.jpg' % name) // 1024, 'KB')
