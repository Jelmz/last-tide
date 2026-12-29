"""posed.py out.png "who:pose:frame:yaw,..." [zoom height w h down] -- the finished fighters, moving, in the game's own light."""
import sys; sys.path.insert(0, '.'); from wear import *
GL = {'levi': '30e8c0', 'trap': '3cc8ff', 'mill': 'ffffff', 'lamp': '3cc8ff', 'sea': '30e8c0', 'fossil': 'a050ff'}
def stand(cls, pose, frame, at, yaw, crew, line=.012, scale=1.36, folder='game', level=1.):
    old = set(bpy.data.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=os.path.abspath('%s/hero_%s.glb' % (folder, cls))); new = [o for o in bpy.data.objects if o not in old]; arm = [o for o in new if o.type == 'ARMATURE'][0]; body = [o for o in new if o.type == 'MESH' and o.parent == arm][0]; ad = arm.animation_data
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    act = [a for a in bpy.data.actions if a not in acts and a.name.split('.')[0] == pose][0]; ad.action = act; ad.action_slot = act.slots[0]; bpy.context.scene.frame_set(int(frame), subframe=frame % 1); dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = body.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); mw = ev.matrix_world.copy()
    for i, m in enumerate(me.materials):
        if m.name.startswith('hero_glow'): me.materials[i] = glowing('gl_' + cls, GL[cls], 1.5, core={'lamp': 'c8f6ff', 'sea': 'd0fff0', 'levi': 'd0fff0', 'trap': 'c8f6ff', 'fossil': 'ecd8ff'}.get(cls, 'ffffff')); continue
        g = G('hero_%s_%s' % (cls, crew)); uv = g.n('UVMap', uv_map='UVMap').outputs[0]
        def tex(n, raw=False): im = bpy.data.images.load(os.path.abspath('%s/hero_%s%s' % (folder, cls, n)), check_existing=True); im.colorspace_settings.name = 'Non-Color' if raw else 'sRGB'; return g.n('TexImage', {0: uv}, image=im).outputs[0]
        B, S = tex('.jpg'), tex('_s.jpg'); k = g.n('SeparateColor', {0: tex('_m.png', True)}); team = k.outputs[1]; B = g.mix(B, g.mix(B, lin(crew), 1, 'MULTIPLY'), team); D = lin({'2f86ff': '10225e'}.get(crew, '5a0a26')); S = g.mix(S, g.n('MixRGB', {0: 1., 1: S, 2: tuple(v * 4.2 for v in D[:3]) + (1,)}, blend_type='MULTIPLY').outputs[0], team)
        hair = mulstep = g.math('SUBTRACT', g.step(k.outputs[2], .2, .3), g.step(k.outputs[2], .7, .8)); me.materials[i] = cloth.light(g, B, S, 1., (g.step(k.outputs[2], .7, .8), k.outputs[0], hair), level)
    for o in new: bpy.data.objects.remove(o)
    M = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(scale, 4) @ mw; o = link(bpy.data.objects.new(cls, me)); o.matrix_world = M; line and ink(o, line / scale); return o
if __name__ == '__main__':
    A = sys.argv[1:] + [None] * 6; wipe(); L = A[1].split(','); gap = 2.9
    for i, q in enumerate(L): c, p, f, y = q.split(':'); stand(c, p, float(f), ((i - (len(L) - 1) / 2) * gap, 0, 0), float(y), '2f86ff' if i % 2 == 0 else 'ff4632')
    camera((0, 0, float(A[3] or 1.5)), (0, -1, float(A[6] or .25)), float(A[2] or len(L) * gap), int(A[4] or 2000), int(A[5] or 760), os.path.abspath(A[0]), 10)
