import sys; sys.path.insert(0, '.'); from wear import *
A = sys.argv[1:]; wipe(); from heroes import WEAR
for i, q in enumerate(A[1].split(',')):
    c, p, f, y = q.split(':'); old = set(bpy.data.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=(A[2] if len(A) > 2 else '/home/user/last-tide-ue/Import/fighters/%s.glb') % c); new = [o for o in bpy.data.objects if o not in old]; arm = [o for o in new if o.type == 'ARMATURE'][0]; body = [o for o in new if o.type == 'MESH' and o.parent == arm][0]; ad = arm.animation_data
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    act = [a for a in bpy.data.actions if a not in acts and a.name.split('.')[0] == p][0]; ad.action = act; ad.action_slot = act.slots[0]; bpy.context.scene.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, depsgraph=dg); mw = ev.matrix_world.copy(); names = [m.name.split('.')[0] for m in me.materials]
    for k, n in enumerate(names): g = G('o_%d_%s' % (i, n)); w = WEAR.get(n, ('8a8a9a', '303040', 0)); print('MAT', c, n) if n not in ('team',) else ('2f86ff', '10225e', 0); me.materials[k] = cloth.light(g, lin(w[0]), lin(w[1]), 1., 'cloth')
    [bpy.data.objects.remove(o) for o in new]; o = link(bpy.data.objects.new('x', me)); o.matrix_world = Matrix.Translation(((i - 1) * 2.6, 0, 0)) @ Matrix.Rotation(float(y), 4, 'Z') @ Matrix.Scale(1.36, 4) @ mw
camera((0, 0, 1.5), (0, -1, .25), 7.8, 1200, 600, os.path.abspath(A[0]), 6)
