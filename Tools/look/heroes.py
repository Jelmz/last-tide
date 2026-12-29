"""The four fighters as they stand today, wearing a painter's light: ink-dark shade shapes, a warm key, a hot rim from the low sun."""
import bpy, math
from mathutils import Vector, Matrix
from kit import *
WEAR = {'skin_mill': ('f0b48c', 'a04a46'), 'skin_lamp': ('a8684a', '56283a'), 'skin_sea': ('cf9068', '7c3a44'), 'skin_fossil': ('f0e0e4', '9a78b0'),
 'black': ('343044', '0f0c1a'), 'navy': ('3d4a78', '161a38'), 'night': ('34327a', '120f30'), 'night_s': ('34327a', '120f30'), 'leather': ('8a5030', '3a1a28'), 'coat': ('54405e', '1c152c'), 'lining': ('e0b070', '86503e'), 'cream': ('f4e4c4', '94748c'), 'fur': ('f8ecd6', '94809e'),
 'violet': ('6050a0', '251a4a'), 'violet_in': ('7a50a4', '34184e'), 'amber': ('ffae3c', 'a04a28'), 'wood': ('74483a', '2c1824'), 'deep': ('16506e', '081a36'), 'teal': ('1fa8a4', '0a4a62'), 'pearl': ('eef6ee', '7c94ba'), 'foam': ('c4f4e8', '4c90ac'), 'coral': ('ff8672', '9a3056'), 'plum': ('6c2450', '260a2c'), 'cope': ('7a2038', '2c0a22'), 'bone': ('f4e6c6', '907480'), 'sail': ('f6e6c4', 'a07a7c'),
 'hair_mill': ('fbf6f0', '8c86b8'), 'hair_lamp': ('2c4ca0', '12123e'), 'hair_lit': ('52e4f2', '1c78a8'), 'hair_sea': ('1c8c90', '08304e'), 'hair_foam': ('8af4da', '2488a0'), 'hair_flood': ('e6e4f8', '7c74b0'),
 'gold': ('f0b448', '6c3020'), 'iron': ('7484a0', '1e2238'), 'steel': ('dfeaf6', '55648c')}
GLOW = {'glow': ('8ff6ff', 5), 'glow_sea': ('7dffe0', 4), 'glow_flood': ('c78bff', 5)}
METAL = {'gold', 'iron', 'steel'}
SUN = Vector((-.55, .72, .42)).normalized(); KEY = Vector((-.30, -.55, .78)).normalized()
def toon(name, base, shade, cls=None, metal=False, face=False, hair=False, level=1.):
    g = G('w_' + name); geo = g.n('NewGeometry'); N = geo.outputs['Normal']; pos = geo.outputs['Position']; ao = g.n('SeparateColor', {0: g.n('Attribute', attribute_name='Color').outputs['Color']}).outputs[0]
    dot = lambda v: g.n('VectorMath', {0: N, 1: tuple(v)}, operation='DOT_PRODUCT').outputs['Value']
    br = g.noise(7, 3, pos, (1, 1, .5)); d = g.math('ADD', g.math('MULTIPLY', dot(KEY), .5), .5); d = g.math('ADD', d, g.math('MULTIPLY', g.math('SUBTRACT', ao, 1), .28 if not face else .05)); d = g.math('ADD', d, g.math('MULTIPLY', g.math('SUBTRACT', br, .5), .16 if not face else .03))
    b, s = lin(base), lin(shade); ink = tuple(.30 * v + .70 * k for v, k in zip(s, lin('07060f'))); light = tuple(min(1.4, v * 1.22 + .02) for v in b[:3]) + (1,)
    if face:
        im = bpy.data.images.load('/home/user/last-tide/game/art/faces/%s.png' % cls, check_existing=True); t = g.n('TexImage', {0: g.n('UVMap', uv_map='UVMap').outputs[0]}, image=im); B = g.mix(b, t.outputs[0], t.outputs[1]); S = g.mix(s, g.mix(t.outputs[0], lin('8a6aa0'), 1, 'MULTIPLY'), t.outputs[1]); Lg = B; I = S
    else: B, S, I, Lg = b, s, ink, light
    c = g.mix(S, B, g.step(d, .50 if not face else .36, .57 if not face else .42)); c = g.mix(I, c, g.step(d, .24, .32)); c = g.mix(c, Lg, g.step(d, .80, .90)); wash = g.noise(1.7, 2, pos); c = g.mix(c, S, g.math('MULTIPLY', g.step(wash, .50, .70), .0 if face else .30))
    if metal or hair:
        cam = g.n('NewGeometry').outputs['Incoming']; h = g.n('VectorMath', {0: g.n('VectorMath', {0: cam, 1: tuple(KEY)}, operation='ADD').outputs[0]}, operation='NORMALIZE').outputs[0]; sp = g.n('VectorMath', {0: N, 1: h}, operation='DOT_PRODUCT').outputs['Value']; c = g.mix(c, lin('fff2d0') if metal else light, g.math('MULTIPLY', g.step(sp, .955 if metal else .90, .975 if metal else .93), .9 if metal else .6))
    f = g.n('LayerWeight', {0: .5}).outputs['Facing']; rim = g.math('MULTIPLY', g.step(f, .52, .64), g.step(dot(SUN), .10, .34)); rim = g.math('MULTIPLY', rim, g.step(ao, .3, .7)); cold = g.math('MULTIPLY', g.step(f, .60, .74), g.step(dot(Vector((.8, -.1, .2)).normalized()), .25, .5))
    e = g.n('Emission', {0: c, 1: level}); r = g.n('Emission', {0: g.mix(lin('ff9a4c'), B, .25), 1: g.math('MULTIPLY', rim, 1.5 if not face else .5)}); q = g.n('Emission', {0: lin('2ec8d8'), 1: g.math('MULTIPLY', cold, .34 if not face else .1)}); lit = g.n('BsdfDiffuse', {0: g.mix(B, (0, 0, 0, 1), .62)})
    g.put(g.out.inputs[0], g.n('AddShader', {0: g.n('AddShader', {0: e, 1: r}), 1: g.n('AddShader', {0: q, 1: lit})})); return g.m
def ink_mat():
    g = G('ink'); b = g.n('NewGeometry').outputs['Backfacing']; g.put(g.out.inputs[0], g.n('MixShader', {0: b, 1: g.n('BsdfTransparent'), 2: g.n('Emission', {0: lin('06050e'), 1: 1.})})); return g.m
SEEN = {}
def fighter(cls, pose, frame, at, yaw, crew, line=.017, scale=1.36, level=1.):
    before = set(bpy.data.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath='/home/user/last-tide/game/art/models/%s.glb' % cls); new = [o for o in bpy.data.objects if o not in before]; arm = [o for o in new if o.type == 'ARMATURE'][0]; body = [o for o in new if o.type == 'MESH' and o.parent == arm][0]
    ad = arm.animation_data
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    act = [a for a in bpy.data.actions if a not in acts and a.name.split('.')[0] == pose][0]; ad.action = act; ad.action_slot = act.slots[0]; bpy.context.scene.frame_set(int(frame), subframe=frame % 1); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = body.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); mw = ev.matrix_world.copy()
    names = [m.name.split('.')[0] for m in me.materials]
    for i, n in enumerate(names):
        k = n + ('_' + cls if n in ('skin', 'face') else '') + (crew if n == 'team' else '')
        if k not in SEEN:
            if n in GLOW: SEEN[k] = glowing(k, *GLOW[n], core='ffffff')
            elif n == 'team': SEEN[k] = toon(k, crew, {'2f86ff': '10225e'}.get(crew, '5a0a26'), level=level)
            else: b, s = WEAR['skin_' + cls] if n in ('skin', 'face') else WEAR.get(n, WEAR['leather']); SEEN[k] = toon(k, b, s, cls, n in METAL, n == 'face', n.startswith('hair'), level)
        me.materials[i] = SEEN[k]
    for o in new: bpy.data.objects.remove(o)
    M = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(scale, 4) @ mw; o = link(bpy.data.objects.new(cls, me)); o.matrix_world = M
    if 'ink' not in SEEN: SEEN['ink'] = ink_mat()
    if line:
        m2 = me.copy()
        for i in range(len(m2.materials)): m2.materials[i] = SEEN['ink']
        h = link(bpy.data.objects.new(cls + '_ink', m2)); h.matrix_world = M; d = h.modifiers.new('d', 'DISPLACE'); d.strength = line / scale; d.mid_level = 0; h.visible_shadow = False; h.visible_diffuse = False; h.visible_glossy = False
    return o
