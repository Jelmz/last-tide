# Reads Microsoft Rocketbox bodies and motion capture (MIT) with Blender's Python and keeps what we need as plain arrays.
# python extract.py ROCKETBOX_DIR CACHE_DIR
import bpy, sys, glob, numpy as np
RB, OUT = sys.argv[1], sys.argv[2]
def fresh(f): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); return [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
def ortho(M): M = np.array(M); R = M[:3, :3]; return R / np.linalg.norm(R, axis=0), M[:3, 3]
KEEP = ['Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2', 'Bip01 Neck', 'Bip01 Head'] + [f'Bip01 {s} {b}' for s in 'LR' for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', 'Finger0', 'Finger01', 'Finger02', 'Finger1', 'Finger11', 'Finger12', 'Finger2', 'Finger21', 'Finger22', 'Finger3', 'Finger31', 'Finger32', 'Finger4', 'Finger41', 'Finger42', 'Thigh', 'Calf', 'Foot', 'Toe0')]
for g, n in (('m', 'Sports_Male_01'), ('f', 'Sports_Female_01')):
    arm = fresh(glob.glob(f'{RB}/Assets/Avatars/*/{n}/Export/{n}.fbx')[0]); me = [o for o in bpy.data.objects if o.type == 'MESH'][0]; mw = np.array(me.matrix_world); d = me.data; d.calc_loop_triangles()
    names = [b for b in KEEP if b in arm.data.bones]; par = []; R = []; P = []
    for b in names:
        q = arm.data.bones[b].parent
        while q and q.name not in names: q = q.parent
        par.append(names.index(q.name) if q else -1); r, p = ortho(arm.matrix_world @ arm.data.bones[b].matrix_local); R.append(r); P.append(p)
    v = np.array([x.co for x in d.vertices]) @ mw[:3, :3].T + mw[:3, 3]; W = np.zeros((len(v), len(names)))
    gi = {}
    for vg in me.vertex_groups:
        q = arm.data.bones.get(vg.name)
        while q and q.name not in names: q = q.parent
        gi[vg.index] = names.index(q.name) if q else 0
    for i, x in enumerate(d.vertices):
        for e in x.groups: W[i, gi[e.group]] += e.weight
    W /= W.sum(1, keepdims=True); uv = np.array([l.uv for l in d.uv_layers[0].data]); T = np.array([t.loops[:] for t in d.loop_triangles]); vi = np.array([l.vertex_index for l in d.loops]); mi = np.array([t.material_index for t in d.loop_triangles])
    head = [i for i, m in enumerate(d.materials) if 'head' in m.name]
    np.savez(f'{OUT}/body_{g}.npz', names=names, par=par, R=R, P=P, V=v, W=W, F=vi[T], UV=uv[T] * [1, -1] + [0, 1], head=np.isin(mi, head)); print(g, len(v), len(T), len(names))
    for a in ('idle_breathe_01', 'idle_neutral_01', 'idle_angry_01', 'run_fast_01', 'run_neutral_01'):
        arm = fresh(glob.glob(f'{RB}/Assets/Animations/*/{g}_{a}.max.fbx')[0]); ac = arm.animation_data.action; f0, f1 = map(int, ac.frame_range); st = 3 if 'idle' in a else 1; fr = list(range(f0, min(f1, f0 + 240) + 1, st)); Q = []; X = []
        for f in fr:
            bpy.context.scene.frame_set(f); q = [ortho(arm.matrix_world @ arm.pose.bones[b].matrix) for b in names]; Q.append([x[0] for x in q]); X.append(q[0][1])
        np.savez(f'{OUT}/{g}_{a}.npz', R=Q, X=X, fps=30 / st); print(a, f0, f1, len(fr))
