"""pose.py cls clip frame ... -- a fighter caught in one frame, as plain triangles for the viewer. Run with Blender's Python."""
import bpy, sys, numpy as np
sys.path.insert(0, '../blender'); from kit import wipe
from mathutils import Matrix
for a in sys.argv[1:]:
    cls, pose, frame, src = (a.split(':') + ['/home/user/last-tide/game/art/models/%s.glb' % a.split(':')[0]])[:4]; wipe(); bpy.ops.import_scene.gltf(filepath=src); arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; body = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm][0]; ad = arm.animation_data
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    act = [x for x in bpy.data.actions if x.name.split('.')[0] == pose][0]; ad.action = act; ad.action_slot = act.slots[0]; f = float(frame); bpy.context.scene.frame_set(int(f), subframe=f % 1); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); me.transform(ev.matrix_world); me.calc_loop_triangles(); n = len(me.loops)
    vi = np.empty(n, 'i4'); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]; no = np.empty(n * 3, 'f4'); me.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3); uv = np.empty(n * 2, 'f4'); me.uv_layers[0].uv.foreach_get('vector', uv); c = np.ones((n, 4), 'f4')
    if me.color_attributes: ca = me.color_attributes[0]; c = np.ones(len(ca.data) * 4, 'f4'); ca.data.foreach_get('color', c); c = c.reshape(-1, 4); c = c if len(c) == n else c[vi]
    tri = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', tri); mt = np.empty(len(me.loop_triangles), 'i4'); me.loop_triangles.foreach_get('material_index', mt); sw = lambda q: np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1); uv = uv.reshape(-1, 2).copy(); uv[:, 1] = 1 - uv[:, 1]; vn = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3)[vi]
    np.savez('pose_%s_%s_%s.npz' % (cls, pose, frame), P=sw(co), N=sw(no), H=sw(vn), U=uv, C=c, I=tri.reshape(-1, 3), M=mt, names=[m.name.split('.')[0] for m in me.materials]); print('POSE', cls, pose, len(mt))
