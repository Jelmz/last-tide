"""The other eleven skill icons, each in its fighter's colour. v/bin/python icon2.py <skill> <file.png>"""
import bpy, sys, math, random; sys.path.insert(0, '.'); from kit import *; import fx; from mathutils import Vector, Matrix, Euler
k = sys.argv[1]; wipe(); sc = bpy.context.scene; rnd = random.Random(4); R = Matrix.Rotation; T_ = Matrix.Translation; tau = math.tau
BACK = dict(mill=('a0502c', '4a1e34', '0c0818'), lamp=('6a48b0', '2c1a58', '0a0620'), sea=('1f9a92', '0c3f52', '03101e'), all=('2a6a9a', '12305e', '060a22'))
who = dict(whirl='mill', vault='mill', slice='mill', lamp='lamp', puddle='lamp', bomb='lamp', tele='all').get(k, 'sea')
SPIN = ('082a78', '1c8ce0', 'eafcff'); SEA = ('053040', '0e7a80', '38d8c4', 'eafff4'); BLUE = ('0a2c6a', '1668c0', '3cc4ec', 'f4ffff')
steel = painted('steel', '1c2438', '6a7c98', 'c8d8ea', 'ffffff', stroke=3); gold = painted('gold', '4a1c18', 'c07a28', 'ffce60', 'fff4c0', stroke=4); wood = painted('wood', '1c0e1a', '5a3226', '9a6240', 'e0a870'); iron = painted('iron', '0a0c1c', '2c3450', '5a6a90', 'b0c4e8'); scale_ = painted('scale', '04202c', '0e6068', '2cb8a4', 'c8fff0', stroke=7); belly = painted('belly', '3a3a44', 'b8a884', 'f2e4bc', 'fffce8')
def sword(M): # the sail-blade: a broad pale sheet on a dark spine
    bm = bmesh.new(); prism(bm, [(0, -.30), (3.3, -.42), (4.3, .10), (3.5, .52), (0, .34)], -.05, .05, 0, .8, rnd=rnd); prism(bm, [(-.05, .30), (3.6, .48), (3.55, .62), (-.05, .46)], -.09, .09, 1, .5, rnd=rnd); tube(bm, [(-1.25, .05, 0), (0, .05, 0)], .10, 10, 2, .4); prism(bm, [(-.10, -.52), (.12, -.52), (.12, .62), (-.10, .62)], -.13, .13, 1, .6, rnd=rnd); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.17, matrix=T_((-1.3, .05, 0)))
    o = mesh_obj('sword', bm, None); [o.data.materials.append(m) for m in (steel, gold, wood)]; o.matrix_world = M; return o
def spray(n=26, at=(0, 0, 0), r=2): fx.drops(at, r, n, glowing('foam', '4ab8ff', 1.4, 'e8f8ff'), rnd, 2, (.02, .06))
def lamp(M):
    bm = bmesh.new(); lathe(bm, [(.62, 0), (.70, .08), (.70, .22), (.46, .34)], sides=8, slot=0); lathe(bm, [(.52, 1.62), (.78, 1.70), (.60, 1.92), (.26, 2.18), (.14, 2.42), (.20, 2.52), (.02, 2.70)], sides=8, slot=0)
    for i in range(4): a = (i + .5) / 4 * tau; tube(bm, [(math.cos(a) * .52, math.sin(a) * .52, .28), (math.cos(a) * .62, math.sin(a) * .62, .95), (math.cos(a) * .54, math.sin(a) * .54, 1.68)], .055, 6, 1, .6)
    tube(bm, [(math.cos(t) * .30, 0, 2.86 + math.sin(t) * .30) for t in [i / 20 * tau for i in range(21)]], .05, 6, 1, .6, False); o = mesh_obj('lamp', bm, None); [o.data.materials.append(m) for m in (iron, gold)]; o.matrix_world = M
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.34, matrix=M @ T_((0, 0, .98)) @ Matrix.Diagonal((1, 1, 1.3, 1))); g = mesh_obj('heart', bm, glowing('heart', '9ad8ff', 5, 'ffffff'), smooth=True); g.visible_shadow = False
spun = lambda s=0: fx.slash('f%d' % s, *SPIN, s) # the sword drags water with it
if k == 'whirl':
    for i in range(4): fx.crescent((0, 0, .25 * i), .7 + .12 * i, 1.5 + .38 * i, i * 1.65, i * 1.65 + 4.6, 0, R(.14 * math.sin(i * 2), 4, 'X'), spun(i * 4))
    sword(R(.5, 4, 'Z') @ T_((.4, 0, .75)) @ R(-.25, 4, 'Y') @ Matrix.Scale(.62, 4)); spray(40, r=2.6); F, z, D = (0, 0, .4), 5.4, (.35, -.72, .60)
if k == 'slice':
    M = R(math.pi / 2, 4, 'X') # drawn upright, facing you: the blade comes down from over the shoulder
    fx.crescent((0, 0, 0), 1.0, 2.7, 3.0, -.62, 0, M, spun(3), n=90); fx.crescent((0, .1, 0), .5, 1.6, 2.6, -.5, 0, M, spun(8), n=80); sword(T_((0, -.3, 0)) @ M @ R(-.62, 4, 'Z') @ T_((.35, 0, 0)) @ Matrix.Scale(.56, 4)); spray(26, (1.7, -.4, -1.9), 1.0); F, z, D = (0, 0, .25), 5.9, (.10, -.98, .16)
if k == 'vault':
    sword(T_((0, 0, 3.05)) @ R(math.pi / 2, 4, 'Y') @ R(.35, 4, 'X') @ Matrix.Scale(.68, 4)); fx.rune((0, 0, .03), 2.3, '7ae0ff', 3)
    for i in range(3): fx.crescent((0, 0, .06 + .1 * i), .5 + .4 * i, 1.3 + .5 * i, i * 2.1, i * 2.1 + 3.6, 0, R(.05, 4, 'X'), spun(i * 3))
    n = 9
    for i in range(n): a = i / n * tau; bm = bmesh.new(); block(bm, (.28, .22, .5 + .3 * rnd.random()), (0, 0, 0), rnd=rnd); o = mesh_obj('shard', bm, painted('rock%d' % i, '0c0e1c', '2c3046', '5c6078', 'ffc890')); o.matrix_world = T_((math.cos(a) * .95, math.sin(a) * .95, .28)) @ R(a, 4, 'Z') @ R(.65, 4, 'Y')
    spray(50, r=2.0); F, z, D = (0, 0, 1.15), 5.3, (.3, -.88, .36)
if k == 'lamp':
    lamp(T_((0, 0, -.2)) @ R(.10, 4, 'Y')); [fx.bolt((.1, 0, .8), p, '5ad8ff', rnd, .020, 3) for p in ((2.1, .2, 1.9), (-2.0, .1, 1.5), (1.7, -.3, -.6), (-1.7, 0, -.5))]; F, z, D = (0, 0, 1.05), 4.1, (.25, -.95, .16)
if k == 'puddle':
    rows = [[Vector((math.cos(a) * r * 2.3 * (1 + .07 * math.sin(a * 5 + 1)), math.sin(a) * r * 2.3 * (1 + .07 * math.sin(a * 5 + 1)), .02)) for r in (.02, .25, .5, .75, .92, 1)] for a in [q / 70 * tau for q in range(71)]]; g, a_, c_ = fx.base('pud'); st = g.noise(1.6, 4, None, (1, 1, 1)); fx.sheet('pool', rows, fx.out(g, g.ramp(g.math('ADD', g.math('MULTIPLY', c_, .7), g.math('MULTIPLY', st, .45)), [(.0, '0c1a52'), (.50, '14308a'), (.66, '2a78d0'), (.86, '6ae0ff'), (.93, 'f0ffff')]), 1.2, 1))
    for i in range(5): a = i / 5 * tau + .3; fx.bolt((math.cos(a) * .3, math.sin(a) * .3, .15), (math.cos(a + .5) * 2.0, math.sin(a + .5) * 2.0, .12 + .5 * (i % 2)), '8ad0ff', rnd, .020, 2)
    fx.bolt((-.2, .3, 2.6), (0, 0, .1), '8ad0ff', rnd, .038, 3); fx.drops((0, 0, 0), 1.8, 26, glowing('fo', '4ab8ff', 1.4, 'e8f8ff'), rnd, 1.3, (.018, .052)); F, z, D = (0, 0, .55), 5.2, (.2, -.80, .58)
if k == 'bomb':
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1.05); uv = bm.loops.layers.uv.new('fx'); [setattr(l[uv], 'uv', (math.atan2(l.vert.co.y, l.vert.co.x) / tau + .5, l.vert.co.z / 2.1 * .85 + .5)) for f in bm.faces for l in f.loops]
    mesh_obj('ball', bm, fx.water('ball', *BLUE), smooth=True); g, a_, c_ = fx.base('tail'); W = fx.funnel('t', *BLUE, .9)
    for i in range(9): # torn wisps of water streaming back from it
        a = i / 9 * tau; q = 40; fx.sheet('wisp%d' % i, [[Vector((.1, 0, -.05)) + (Vector((.52, 0, .85)) * math.cos(a + f * 1.6 + o * .55) + Vector((0, 1, 0)) * math.sin(a + f * 1.6 + o * .55)) * (1.12 + .25 * f) * (1 - .75 * f) + Vector((-f * (2.2 + .9 * math.sin(i * 2.3)), 0, f * (1.4 + .6 * math.sin(i * 2.3)))) for o in [p / 7 for p in range(8)]] for f in [1 - m / (q - 1) for m in range(q)]], fx.slash('w%d' % i, '0a2c6a', '1f86e0', 'eaffff', i * 3))
    fx.drops((-.6, 0, -.9), 1.8, 46, glowing('fo', '4ab8ff', 1.4, 'e8f8ff'), rnd, 2.6, (.018, .052)); F, z, D = (-.42, 0, .30), 4.5, (.15, -.97, .16)
if k == 'spout': fx.spout((0, 0, 0), 4.2, (fx.funnel('f', *SEA, .85), fx.funnel('f2', *SEA, .7)), rnd, (.35, .1)); fx.rune((0, 0, .02), 1.6, '5affe0', 3); fx.drops((0, 0, 0), 1.7, 60, glowing('fo', '4ae0cc', 1.3, 'e8fff8'), rnd, 3.8, (.018, .052)); F, z, D = (.1, 0, 2.05), 5.0, (.3, -.90, .30)
if k == 'storm':
    for i in range(5): fx.crescent((0, 0, .1 + .22 * i), 1.0 + .10 * i, 1.75 + .17 * i, i * 1.35, i * 1.35 + 3.9, 0, R(.10 * math.sin(i * 1.7), 4, 'X'), fx.slash('r%d' % i, SEA[0], SEA[1], SEA[3], i * 3))
    bm = bmesh.new(); lathe(bm, [(.02, 0), (.44, .1), (.36, .9), (.20, 1.35), (.25, 1.5), (.27, 1.75), (.16, 1.98), (.02, 2.05)], sides=20); mesh_obj('one', bm, painted('one', '020a14', '06202e', '0e4452', '6affe0'), smooth=True); fx.drops((0, 0, 0), 2.3, 60, glowing('fo', '4ae0cc', 1.3, 'e8fff8'), rnd, 1.8, (.018, .052)); F, z, D = (0, 0, .75), 5.3, (.25, -.80, .52)
if k == 'levi':
    P = [Vector((math.sin(t * 5.2) * (1.0 - .25 * t) - .3, math.cos(t * 5.2) * .7, -2.4 + 4.0 * t)) for t in [i / 46 for i in range(47)]]; end = P[-1]; P += [end + Vector((.12, -.16, .10)), end + Vector((.32, -.42, .08))]; rad = [.62 - .22 * (i / len(P)) for i in range(len(P))]; bm = bmesh.new(); tube(bm, P, rad, 18, 0, .5); body = mesh_obj('body', bm, scale_)
    H = end + Vector((.42, -.55, .04)); M = T_(H) @ R(-.80, 4, 'Z') @ R(.22, 4, 'Y'); bm = bmesh.new() # the head looks out to the lower right
    lathe(bm, [(.34, -.35), (.52, 0), (.46, .45), (.34, .95), (.24, 1.25), (.02, 1.38)], sides=14, slot=0); bmesh.ops.transform(bm, matrix=R(math.pi / 2, 4, 'Y') @ Matrix.Diagonal((.62, 1, 1, 1)), verts=bm.verts)
    up = mesh_obj('upper', bm, scale_); up.matrix_world = M @ T_((0, 0, .16)) @ R(-.20, 4, 'Y'); bm = bmesh.new(); lathe(bm, [(.30, -.2), (.42, .1), (.32, .6), (.20, 1.0), (.02, 1.12)], sides=14); bmesh.ops.transform(bm, matrix=R(math.pi / 2, 4, 'Y') @ Matrix.Diagonal((.36, 1, 1, 1)), verts=bm.verts); lo = mesh_obj('lower', bm, belly); lo.matrix_world = M @ T_((0, 0, -.18)) @ R(.42, 4, 'Y')
    bm = bmesh.new()
    for s in (-1, 1):
        for i in range(6): x = .35 + i * .16; q = (.36 - .035 * i) * s; tube(bm, [M @ Vector((x, q * .82, .02 - .04 * i * -.6)), M @ Vector((x + .03, q * .78, -.20 + .02 * i))], [.05, .004], 6, 0, .9)
        tube(bm, [M @ Vector((-.1, .30 * s, .34)), M @ Vector((-.7, .52 * s, .72)), M @ Vector((-1.1, .50 * s, 1.15))], [.10, .07, .01], 8, 0, .8)
    mesh_obj('teeth', bm, belly); bm = bmesh.new(); [bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.10, matrix=M @ T_((.42, .37 * s, .30))) for s in (-1, 1)]; e = mesh_obj('eyes', bm, glowing('eye', 'ffb03c', 9, 'fff8d0')); e.visible_shadow = False
    fin = [[p, p + Vector((-.55 * math.sin(i * .9) ** 2 - .35, .25, .30)) * (.8 + .4 * math.sin(i * 2.4))] for i, p in list(enumerate(P))[8:44]]; fx.sheet('fin', fin, fx.water('finw', *SEA)); fx.crescent((-.2, 0, -1.7), .9, 1.9, 0, 5.8, 0, R(.1, 4, 'X'), fx.slash('s', SEA[0], SEA[1], SEA[3])); fx.drops((0, 0, -2.0), 1.9, 50, glowing('fo', '4ae0cc', 1.3, 'e8fff8'), rnd, 2.6, (.018, .052)); F, z, D = (.10, 0, .42), 6.0, (.30, -.94, .12)
if k == 'geyser':
    W = fx.funnel('g', *SEA, 1.5); rows = lambda s: [[Vector((math.cos(a) * r, math.sin(a) * r, h)) for a in [q / 59 * tau for q in range(60)]] for h, r in [(4.3 * f, s * (.62 + .30 * (1 - f) ** 6 * 2 + 1.25 * max(0, f - .62) ** 1.3 * 2.4)) for f in [j / 30 for j in range(31)]]]; fx.sheet('up', rows(1), W); fx.sheet('up2', rows(.6), fx.funnel('g2', SEA[1], SEA[2], SEA[3], 'ffffff', 1.8))
    for i in range(3): fx.crescent((0, 0, .08 + .12 * i), .7 + .4 * i, 1.4 + .45 * i, i * 2, i * 2 + 4.2, 0, R(.05, 4, 'X'), fx.slash('b%d' % i, SEA[0], SEA[1], SEA[3], i * 3))
    fx.drops((0, 0, .5), 2.1, 110, glowing('fo', '4ae0cc', 1.3, 'e8fff8'), rnd, 4.2, (.018, .052)); F, z, D = (0, 0, 2.0), 5.3, (.25, -.92, .28)
if k == 'tele': # gone from one place, back in another
    for x, h, d, q in ((-1.35, 1.7, .5, .75), (1.05, 3.3, .95, 1.15)): fx.rune((x, 0, .02), q, '7ae0ff', 3 if x > 0 else 1.6, name='ru%d' % (x > 0)); fx.sheet('sp%d' % (x > 0), [[Vector((x + math.cos(a) * r, math.sin(a) * r, h * f)) for a in [i / 59 * tau for i in range(60)]] for f, r in [(j / 26, q * (.62 - .34 * math.sin(j / 26 * math.pi) + .10 * math.sin(j * .9)) * (1.15 - .75 * (j / 26) ** 3)) for j in range(27)]], fx.funnel('fn%d' % (x > 0), *BLUE, d * 1.5)); fx.drops((x, 0, 0), q, 40, glowing('fo%d' % (x > 0), '4ab8ff', 1.4, 'e8f8ff'), rnd, h * 1.15, (.018, .052))
    n = 40; fx.sheet('leap', [[Vector((-1.35 + 2.4 * f, -.25 + (o - .5) * .5, 1.5 + 1.25 * math.sin(f * math.pi) + .3 * f + (o - .5) * .16)) for o in [p / 7 for p in range(8)]] for f in [i / (n - 1) for i in range(n)]], fx.slash('arc', '0a1c5a', '2a8cf0', 'eaffff', 3)); F, z, D = (-.05, 0, 1.55), 4.9, (.12, -.93, .32)
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 5; sun.color = lin({'mill': 'ffb070', 'lamp': 'a8c8ff', 'sea': 'a8ffe8', 'all': 'c0e0ff'}[who])[:3]; so = link(bpy.data.objects.new('s', sun)); so.rotation_euler = Euler((.9, .2, -.7)); rim = bpy.data.lights.new('r', 'SUN'); rim.energy = 6; rim.color = lin({'sea': '4affe0', 'mill': '6ac8ff'}.get(who, 'ff8a4c'))[:3]; ro = link(bpy.data.objects.new('r', rim)); ro.rotation_euler = Euler((-1.2, 0, .6)); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin(BACK[who][1]); w.node_tree.nodes['Background'].inputs[1].default_value = .8
g = G('bg'); c = g.n('TexCoord').outputs['Window']; d = g.n('VectorMath', {0: c, 1: (.5, .5, 0)}, operation='DISTANCE').outputs['Value']; n = g.noise(5, 4, c, (1, 1, 1)); g.put(g.out.inputs[0], g.n('Emission', {0: g.ramp(g.math('ADD', d, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .35)), [(.05, BACK[who][0]), (.30, BACK[who][1]), (.62, BACK[who][2])]), 1: 1}))
D = Vector(D).normalized(); cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = z; co = link(bpy.data.objects.new('c', cam)); F = Vector(F); co.location = F + D * 20; co.rotation_euler = D.to_track_quat('Z', 'Y').to_euler(); sc.camera = co
bpy.ops.mesh.primitive_plane_add(size=60, location=tuple(F - D * 12)); p = bpy.context.object; p.rotation_euler = co.rotation_euler; p.data.materials.append(g.m); p.visible_shadow = p.visible_diffuse = p.visible_glossy = False
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = int(sys.argv[3]) if len(sys.argv) > 3 else 24; c.use_denoising = True; c.max_bounces = 2; c.transparent_max_bounces = 16; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.render.resolution_x = sc.render.resolution_y = 256; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = sys.argv[2][:-4] + '.exr'; bpy.ops.render.render(write_still=True)
