"""see.py out.exr width name:x name:x ... -- a row of models under the island's light, to judge them."""
import bpy, sys, math; sys.path.insert(0, '.'); from kit import *; import art, town; from mathutils import Vector
wipe(); art.mats(); sc = bpy.context.scene; right = Vector((.7071, .7071, 0)); D = Vector((.4545, -.4545, .55)).normalized(); span = float(sys.argv[2])
for a in sys.argv[3:]:
    n, x, yaw = (a.split(':') + ['0'])[:3]; o = eval(n); o = o if isinstance(o, tuple) else (o,)
    for q in o: q.location = right * float(x); q.rotation_euler = (0, 0, math.radians(float(yaw))); print(q.name, sum(len(p.vertices) - 2 for p in q.data.polygons), [round(v, 2) for v in q.dimensions])
bpy.ops.mesh.primitive_plane_add(size=300); bpy.context.object.data.materials.append(art.MATS['pave_d'])
for v, c, e in (((-.55, .72, .42), 'ff9a5c', 7.5), ((.75, .15, .75), '6fa8ff', 1.1)): d = bpy.data.lights.new('s', 'SUN'); d.energy = e; d.color = lin(c)[:3]; o = link(bpy.data.objects.new('s', d)); o.rotation_euler = Vector(v).to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('24508a'); w.node_tree.nodes['Background'].inputs[1].default_value = 1.5
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = span; co = link(bpy.data.objects.new('c', cam)); co.location = Vector((0, 0, span * .13)) + D * 90; co.rotation_euler = D.to_track_quat('Z', 'Y').to_euler(); sc.camera = co; cam.clip_end = 300
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 8; c.use_denoising = True; c.max_bounces = 2; c.use_adaptive_sampling = True; sc.render.resolution_x = 1600; sc.render.resolution_y = 700; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
