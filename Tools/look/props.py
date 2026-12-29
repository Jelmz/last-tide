"""props.py [files] -- the scanned props repainted by the same hand as the buildings. The scan only says where the grain runs.
Writes game/<file>.glb, and game/<file>__<material>.jpg for each surface."""
import bpy, bmesh, sys, os, math, time
import numpy as np
sys.path.insert(0, '.'); from kit import *; import bake
from mathutils import Vector
SRC = '/home/user/last-tide/game/art/'; t0 = time.time()
STONE = ('121c30', '34445a', '808e98', 'f0e0c0', ('10302f', '2f5a45')); PALE = ('26344a', '62707e', 'b8b8b0', 'ffeccb', ('10302f', '2f5a45')); WOOD = ('160c1a', '43283a', '7a5248', 'd8a878', None); IRON = ('07080f', '161a2a', '39425a', '9aa6c4', None); GOLD = ('4a200c', 'a8621c', 'e8b048', 'fff0b8', None); BARK = ('0e0d1c', '2a2238', '56444e', 'b89890', ('10302f', '2f5a45'))
P = {'cannon_01': (IRON, 0, 1), 'gothic_statue': (PALE, .35, 1), 'barrel': (WOOD, 0, 1), 'wooden_crate': (WOOD, 0, 1), 'treasure': (WOOD, 0, 1), 'candleholders_candles': (('8a5a4a', 'd8b890', 'fff0d0', 'fffaf0', None), 0, 0), 'candleholders': (GOLD, 0, 1), 'rock_moss': (STONE, .55, 0), 'boulder': (STONE, .35, 1), 'coast_land': (STONE, .30, 1), 'coastal_cliff': (('0c1426', '26344c', '66747e', 'e0c8a8', ('10302f', '2f5a45')), .30, 1), 'dead_tree': (BARK, .30, 1), 'root_cluster': (BARK, .25, 0), 'dry_branches': (BARK, 0, 0),
    'medium_hull': (('1a0c18', '4a2430', '84503e', 'e0a878', ('0c2a2a', '2a5248')), .0, 1), 'rigging': (('140c18', '3a2430', '6a483e', 'b88860', None), 0, 0), 'sails': (('22061a', '5e1028', 'a02630', 'f08058', None), 0, 0), 'bone': (('4a3a4a', 'a89088', 'efe0c0', 'fffaea', None), 0, 0), 'gore': (('30040e', '7a0a1c', 'c81a2c', 'ff8060', None), 0, 0), 'trim': (PALE, .1, 1), 'stone': (STONE, .3, 1), 'brass': (GOLD, 0, 1)}
def look(name): return next((v for k, v in P.items() if k in name), (STONE, 0, 1))
def repaint(name, pal, moss, pic):
    dark, mid, light, edge, grown = pal; g = G('r_' + name); geo = g.n('NewGeometry'); pos = geo.outputs['Position']; nz = g.n('SeparateXYZ', {0: geo.outputs['Normal']}).outputs[2]; br = g.noise(5, 4, pos, (1, 1, .5)); br2 = g.noise(1.2, 2, pos)
    if pic:
        im = bpy.data.images.load(pic, check_existing=True); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[::7]; l = a[:, :3] @ np.array([.3, .59, .11]); l = l[l > .004]; m, s = float(np.median(l)), float(l.std()) + .02
        t = g.n('TexImage', {0: g.n('UVMap', uv_map='UVMap').outputs[0]}, image=im); lum = g.n('RGBToBW', {0: t.outputs[0]}).outputs[0]; sc = g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', lum, m), .16 / s), .5, clamp=True)
    else: sc = .5
    v = g.math('ADD', g.math('MULTIPLY', sc, .62), g.math('ADD', g.math('MULTIPLY', br, .26), g.math('MULTIPLY', br2, .16))); c = g.ramp(v, [(.24, dark), (.42, mid), (.56, mid), (.76, light)], 'EASE'); c = g.mix(c, light, g.math('MULTIPLY', g.step(nz, .2, .9), .25))
    ao = g.n('AmbientOcclusion', {'Distance': .5}, samples=8).outputs['AO']; aos = g.n('AmbientOcclusion', {'Distance': .08}, samples=6).outputs['AO']; hole = g.math('MULTIPLY', g.step(ao, .10, .80), g.step(aos, .15, .75)); c = g.mix('0a0c18', c, g.math('ADD', g.math('MULTIPLY', hole, .92), .08))
    pt = geo.outputs['Pointiness']; worn = g.math('MULTIPLY', g.step(pt, .525, .60), g.step(g.noise(3, 3, pos), .34, .52)); c = g.mix(c, edge, g.math('MULTIPLY', worn, .85))
    if grown and moss: c = g.mix(c, g.mix(grown[0], grown[1], g.step(br, .45, .6)), g.math('MULTIPLY', g.step(nz, .25, .8), g.step(g.noise(1.6, 4, pos), .62 - moss * .3, .68 - moss * .3)))
    e = g.n('Emission', {0: c, 1: 1.}); e.name = 'PAINT'; g.put(g.out.inputs[0], e); return g.m
def do(file, size):
    wipe(); bpy.ops.import_scene.gltf(filepath=SRC + 'models/%s.glb' % file); objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Icosphere' and o.data.materials]; bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o not in objs: bpy.data.objects.remove(o)
    if file == 'small':
        for o in [o for o in objs if o.name.startswith('grave')]: objs.remove(o); bpy.data.objects.remove(o)
    home = {}; x = 0
    for o in objs: o.name = o.name.split('.')[0]; home[o] = o.location.copy(); w = o.dimensions.x; o.location.x += x + w / 2; x += w + 2.5
    names = sorted({m.name.split('.')[0] for o in objs for m in o.data.materials if m}); new = {}; ims = {}; col = {}
    for n in names:
        if 'flame' in n: new[n] = glowing('glow_a', 'ff7a1c', 15, 'ffe2a0'); continue
        pic = next((SRC + 'tex/' + n + '_d' + e for e in ('.jpg', '.webp') if os.path.exists(SRC + 'tex/' + n + '_d' + e)), None); pal, moss, inky = look(n); m = repaint(n, pal, moss, pic); im = bpy.data.images.new(n, size, size, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; q = m.node_tree.nodes.new('ShaderNodeTexImage'); q.image = im; m.node_tree.nodes.active = q; new[n] = m; ims[n] = im
    for o in objs:
        for i, m in enumerate(o.data.materials): o.data.materials[i] = new[m.name.split('.')[0]]
    sc = bpy.context.scene; bpy.ops.object.select_all(action='DESELECT'); black = bpy.data.images.new('none', 8, 8); 
    for n, m in new.items():
        if n not in ims: q = m.node_tree.nodes.new('ShaderNodeTexImage'); q.image = black; m.node_tree.nodes.active = q
    uvs = [o.data.uv_layers[0].uv for o in objs]; lo = min(min(u.vector) for q in uvs for u in list(q)[::9]); hi = max(max(u.vector) for q in uvs for u in list(q)[::9])
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -.03)); fl = bpy.context.object; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 10; c.use_adaptive_sampling = False; c.max_bounces = 0; sc.render.bake.margin = 8; bpy.ops.object.bake(type='EMIT', use_clear=True)
    for n, im in ims.items(): a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); bake.save(bake.smooth(a.reshape(size, size, 4)[::-1, :, :3]), 'game/%s__%s.jpg' % (file, n), 92)
    bpy.data.objects.remove(fl); ink = []
    for o in objs:
        o.location = home[o]; o.data.name = o.name
        if all(look(m.name)[2] for m in new.values() if m.name.startswith('r_')) or file.startswith('ship'):
            q = bake.shell(o, .014 if o.dimensions.length < 4 else .022); ink.append(q)
    bpy.context.view_layer.update()
    for m in [m for m in bpy.data.materials if m not in new.values() and m.name != 'ink']: bpy.data.materials.remove(m) # so ours can take the names
    for n, m in new.items(): m.name = n if n in ims else 'glow_a'
    bake.out(objs + ink, 'game/%s.glb' % file); print('PROP', file, len(objs), 'uv', round(lo, 2), round(hi, 2), sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons), 'tris', round(time.time() - t0), 's', flush=True)
for a in sys.argv[1:]: f, _, s = a.partition(':'); do(f, int(s or 1024))
