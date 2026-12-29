import bpy, sys, math; sys.path.insert(0, '.'); from kit import *; import heroes, art; from mathutils import Vector
wipe(); art.mats(); art.plaza(); sc = bpy.context.scene; right = Vector((.7071, .7071, 0)); face = math.radians(45)
for i, (c, p, f) in enumerate((('mill', 'fight', 6), ('lamp', 'cast', 7), ('fossil', 'cast', 7), ('sea', 'cast', 7))): q = right * ((i - 1.5) * 2.15); heroes.fighter(c, p, f, (q.x, q.y, .06), face, '2f86ff' if i % 2 == 0 else 'ff4632', line=.013)
d = bpy.data.lights.new('s', 'SUN'); d.energy = 2.6; d.color = lin('ff9a5c')[:3]; o = link(bpy.data.objects.new('s', d)); o.rotation_euler = heroes.SUN.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('0c1c3c'); w.node_tree.nodes['Background'].inputs[1].default_value = 1.6
cam = bpy.data.cameras.new('c'); cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(30); co = link(bpy.data.objects.new('c', cam)); F = Vector((0, 0, 1.45)); D = Vector((.4545, -.4545, .42)).normalized(); co.location = F + D * 9.6; co.rotation_euler = D.to_track_quat('Z', 'Y').to_euler(); sc.camera = co

import random; rnd = random.Random(3)
for i, (a, b, k) in enumerate(((-7.6, 3.2, 1), (-1.8, 6.6, 3), (3.6, 6.2, 2), (-4.6, 4.6, 5))):
    o = art.grave(k % 3, k); p = right * a + Vector((-.7071, .7071, 0)) * b; o.location = p; o.rotation_euler = (0, 0, .8)
for a, b, s_ in ((-5.6, 9.5, 5), (5.4, 9.8, 6)):
    o = art.crypt(s_); p = right * a + Vector((-.7071, .7071, 0)) * b; o.location = p; q = bpy.data.lights.new('p', 'POINT'); q.color = lin('22e8cc')[:3]; q.energy = 260; q.shadow_soft_size = .4; l_ = link(bpy.data.objects.new('p', q)); l_.location = p + Vector((3.7, -3.4, 1.6))
for a in (-4.9, 4.9):
    o = art.lamp(); p = right * a + Vector((-.7071, .7071, 0)) * 2.6; o.location = p; q = bpy.data.lights.new('p', 'POINT'); q.color = lin('ff8c38')[:3]; q.energy = 330; q.shadow_soft_size = .15; l_ = link(bpy.data.objects.new('p', q)); l_.location = p + Vector((1.07, 0, 2.05))
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 14; c.use_denoising = True; c.max_bounces = 2; sc.render.resolution_x = 1600; sc.render.resolution_y = 900; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
