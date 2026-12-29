"""wear.py <who> view out.png [yaw zoom height width]  -- how each fighter is reshaped and dressed; 'view' draws it standing, unposed."""
import sys; sys.path.insert(0, '.'); from body import *; from sculpt import *; import cloth, heroes
def mill(b):
    b.grow(head=1.14, hand=1.42, fore=1.55, upper=1.46, foot=1.34, calf=1.30, thigh=1.18, chest=(1.20, 1.12)); sail_sword(b); big_shoulder(b); swell(b, (1.10, 1.06, 1.10), mats=['fur']); swell(b, 1.35, mats=['gold'], where=lambda v: (abs(v[:, 0]) < .12) & (v[:, 1] < -.12) & (v[:, 2] > 1.25) & (v[:, 2] < 1.55))
def lamp(b):
    b.grow(head=1.16, hand=1.30, fore=1.25, upper=1.12, foot=1.28, calf=1.15, thigh=1.06, chest=(1.04, 1.02)); bend_hat(b, ('night_s', 'team', 'gold', 'glow', 'hair_lit', 'night'), 2.03, .40, (.05, .10), .16, .10)
    lantern(b)
def sea(b):
    b.grow(head=1.16, hand=1.22, fore=1.12, upper=1.08, foot=1.14, calf=1.06); M, p = frame(b, 'weapon'); swell(b, (1.35, 1.35, 1.35), on=['weapon'], mats=['pearl', 'coral', 'glow_sea'], where=lambda v: ((v - p) @ M)[:, 2] > .76, about=p + M @ V(0, 0, .80)); swell(b, 1.12, mats=['coral'], on=['Head'], about=b.J[b.id['Head']] + V(0, .05, .28))
    for d, sg in (('L', 1), ('R', -1)): swell(b, 1.38, mats=['pearl', 'coral', 'gold'], where=lambda v, sg=sg: (v[:, 0] * sg > .13) & (v[:, 0] * sg < .36) & (v[:, 2] > 1.38) & (v[:, 2] < 1.70) & (abs(v[:, 1] - .05) < .16), shift=(sg * .015, 0, .01))
def fossil(b):
    b.grow(head=1.15, hand=1.32, fore=1.18, upper=1.14, foot=1.14); b.drop(mats=['black', 'skin', 'gold', 'leather', 'iron'], on=[d + k for d in 'LR' for k in ('_Thigh', '_Calf', '_Foot', '_Toe0')] + ['Pelvis'], where=lambda v: v[:, 2] < .86); M, p = frame(b, 'weapon'); swell(b, 1.25, on=['weapon'], where=lambda v: ((v - p) @ M)[:, 2] > .70, about=p + M @ V(0, 0, .72))
MAKE = dict(mill=mill, lamp=lamp, sea=sea, fossil=fossil)
def dressed(cls): b = Body(cls); MAKE[cls](b); details(b); new_hair(b); return b
def ink(o, k):
    if 'ink' not in heroes.SEEN: heroes.SEEN['ink'] = heroes.ink_mat()
    m = o.data.copy(); h = link(bpy.data.objects.new('ink', m)); h.matrix_world = o.matrix_world.copy(); [m.materials.__setitem__(i, heroes.SEEN['ink']) for i in range(len(m.materials))]; d = h.modifiers.new('d', 'DISPLACE'); d.strength = k; d.mid_level = 0; h.visible_shadow = h.visible_diffuse = h.visible_glossy = False; return h
def camera(F, D, scale, w, h, file, spp=10):
    sc = bpy.context.scene; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = scale; co = link(bpy.data.objects.new('c', cam)); D = Vector(D).normalized(); co.location = Vector(F) + D * 20; co.rotation_euler = D.to_track_quat('Z', 'Y').to_euler(); sc.camera = co; wd = bpy.data.worlds.get('w') or bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = lin('1c2c44')
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 12; sc.render.threads_mode = 'FIXED'; sc.render.threads = 4; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = file; bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    A = sys.argv[1:]; A = [A[0]] + A[2:]; A = A[:1] + [None] + A[1:] + [None] * 8; wipe(); b = dressed(A[0]); o = b.mesh(cloth.mats(A[0], 'view', '2f86ff' if A[0] in ('mill', 'sea') else 'ff4632')); yaw = float(A[3] or .0); o.rotation_euler = (0, 0, yaw); bpy.context.view_layer.update(); me = o.data; me.normals_split_custom_set_from_vertices([Vector(x.vector) if x.vector.length > .5 else v.normal for x, v in zip(me.attributes['nrm'].data, me.vertices)]); ink(o, .0045); z = float(A[4] or 2.7); print('tris', b.tris()); camera((0, 0, float(A[5] or 1.12)), (0, -1, .16), z, int(A[6] or 900), int(A[7] or 900), os.path.abspath(A[2]))
