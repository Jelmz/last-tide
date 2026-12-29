import bpy, sys, math, random; sys.path.insert(0, '.'); from kit import *; import fx, heroes; from mathutils import Vector, Matrix, Euler
k = sys.argv[1]; wipe(); sc = bpy.context.scene; rnd = random.Random(4); R = Matrix.Rotation; foam = glowing('foam', 'bff4ff', 1.1, 'ffffff'); W = fx.water('w', '0a2c6a', '1668c0', '3cc4ec', 'e8fffa')
if k == 'wave': fx.wave((0, 0, 0), 0, 4.6, 2.9, W, rnd); fx.drops((1.3, 0, .4), 1.6, 40, foam, rnd, 3, (.03, .11)); F, z, D = (.15, 0, 1.2), 4.9, (.62, -.80, .30)
if k == 'tusk':
    rows = []
    for j in range(40): f = j / 39; r = .62 * (1 - f) ** .8 * min(1, .25 + f * 5) + .01; rows.append([Vector((f * 4.6 - 2.2, math.cos(a) * r, math.sin(a) * r)) for a in [q / 47 * math.tau for q in range(48)]])
    fx.sheet('lance', [[rows[j][i] for j in range(40)] for i in range(48)], fx.funnel('l', '0a2c6a', '1668c0', '3cc4ec', 'f4ffff', 2.4)); s = fx.slash('s', '0a1c5a', '2a8cf0', 'eaffff', 3)
    for i, (r, z_) in enumerate(((.7, 0), (.95, .1), (.8, -.1))):
        n = 60; fx.sheet('tr%d' % i, [[Vector((-3.4 + 5.0 * q / (n - 1), math.cos(q * .16 + i * 2.1 + o * .5) * r * (1 - q / n) ** .5, math.sin(q * .16 + i * 2.1 + o * .5) * r * (1 - q / n) ** .5)) for o in [p / 7 for p in range(8)]] for q in range(n)], s)
    fx.drops((-1.6, 0, -.6), 1.2, 30, foam, rnd, 1.5, (.03, .08)); F, z, D = (-.4, 0, 0), 5.6, (.25, -.95, .28)
if k == 'ammo':
    for i in range(4): fx.crescent((0, 0, 0), .35 + .2 * i, 1.0 + .42 * i, i * 1.7, i * 1.7 + 4.2, .1 * i, R(.12 * i, 4, 'X'), fx.slash('s%d' % i, '081650', '1c74dc', 'd8fbff', i * 5))
    fx.sheet('eye', [[Vector((math.cos(a) * r, math.sin(a) * r, .05 - .3 * (1 - r))) for r in (.02, .2, .45, .7)] for a in [q / 40 * math.tau for q in range(41)]], glowing('e', '3ad0ff', 3, 'ffffff')); fx.drops((0, 0, 0), 2.1, 50, foam, rnd, .8, (.03, .09)); F, z, D = (0, 0, .1), 4.3, (.3, -.62, .72)
if k == 'tele':
    heroes.fighter('fossil', 'hero', 5, (0, 0, .3), .5, '2f86ff', line=.02); fx.spout((0, 0, -.25), 3.9, (fx.funnel('f', '0a2c6a', '1668c0', '3cc4ec', 'f4ffff', .62), fx.funnel('f2', '0a2c6a', '1668c0', '3cc4ec', 'f4ffff', .5)), rnd, (0, 0)); fx.drops((0, 0, 0), 1.7, 60, foam, rnd, 3.8, (.03, .09)); F, z, D = (0, 0, 1.75), 4.5, (.45, -.85, .22)
g = G('bg'); c = g.n('TexCoord').outputs['Window']; d = g.n('VectorMath', {0: c, 1: (.5, .5, 0)}, operation='DISTANCE').outputs['Value']; n = g.noise(5, 4, c, (1, 1, 1)); g.put(g.out.inputs[0], g.n('Emission', {0: g.ramp(g.math('ADD', d, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .35)), [(.05, '2a6a9a'), (.30, '12305e'), (.62, '060a22')]), 1: 1}))
D = Vector(D).normalized(); cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = z; co = link(bpy.data.objects.new('c', cam)); F = Vector(F); co.location = F + D * 20; co.rotation_euler = D.to_track_quat('Z', 'Y').to_euler(); sc.camera = co
bpy.ops.mesh.primitive_plane_add(size=60, location=tuple(F - D * 12)); p = bpy.context.object; p.rotation_euler = co.rotation_euler; p.data.materials.append(g.m)
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = 24; c.use_denoising = True; c.max_bounces = 2; c.transparent_max_bounces = 16; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.render.resolution_x = sc.render.resolution_y = 256; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = '%s/out/i_%s.exr' % (sys.path[0] if 0 else '.', k); sc.render.filepath = sys.argv[2]; bpy.ops.render.render(write_still=True)
