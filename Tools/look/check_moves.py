"""check_moves.py WHO [folder] -- every movement of a finished fighter beside the original: does anything tear, do the feet stay on the ground, is any movement missing?"""
import sys; sys.path.insert(0, '.'); from wear import *
cls = sys.argv[1]; folder = sys.argv[2] if len(sys.argv) > 2 else 'game'
def run(path):
    wipe(); [bpy.data.actions.remove(a) for a in list(bpy.data.actions)]; bpy.ops.import_scene.gltf(filepath=path); arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; body = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm][0]; ad = arm.animation_data
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    me = body.data; n = len(me.vertices); e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); rest = np.empty(n * 3); me.vertices.foreach_get('co', rest); rest = rest.reshape(-1, 3); L0 = np.linalg.norm(rest[e[:, 0]] - rest[e[:, 1]], axis=1); names = [g.name for g in body.vertex_groups]; foot = np.array([v.index for v in me.vertices if v.groups and names[max(v.groups, key=lambda g: g.weight).group].split('_', 1)[-1] in ('Foot', 'Toe0')]); out = {}
    for a in bpy.data.actions:
        ad.action = a; ad.action_slot = a.slots[0]; f0, f1 = a.frame_range; worst = 0; low = []
        for f in np.linspace(f0, f1, 6):
            bpy.context.scene.frame_set(int(f), subframe=float(f % 1)); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); p = np.empty(n * 3); ev.data.vertices.foreach_get('co', p); p = p.reshape(-1, 3); R = np.array(ev.matrix_world); p = p @ R[:3, :3].T + R[:3, 3]; L = np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1); worst = max(worst, float((L - L0 * np.linalg.norm(R[:3, 0])).max())); low.append(float(p[foot, 2].min()) if len(foot) else 0)
        out[a.name.split('.')[0]] = (round(f1 - f0, 1), round(worst, 2), round(min(low), 2), round(max(low), 2))
    return out
a = run(('/home/user/last-tide/game/art/models/%s.glb' if cls in ('levi', 'trap') else '/home/user/last-tide-ue/Import/fighters/%s.glb') % cls); b = run(os.path.abspath('%s/hero_%s.glb' % (folder, cls)))
for k in sorted(set(a) | set(b)): x, y = a.get(k), b.get(k); print('MOVE', cls, k, 'old', x, 'new', y, '' if x and y and x[0] == y[0] and y[1] < x[1] + .12 and abs(y[2] - x[2]) < .05 and abs(y[3] - x[3]) < .05 else '<<<')
