import bpy, bmesh, math, random, sys, time
from mathutils import Vector, Matrix, Euler, noise
sys.path.insert(0, '.'); from kit import *; import art
A = dict(a.split('=') for a in sys.argv[1:] if '=' in a); W = int(A.get('w', 960)); SPP = int(A.get('spp', 24)); OUT = A.get('out', 'out/a'); FX, FY = [float(v) for v in A.get('at', '-3.5,-3.0').split(',')]; ZOOM = float(A.get('zoom', 1))
t0 = time.time(); wipe(); M = art.mats(); rnd = random.Random(11); sc = bpy.context.scene
def put(o, x, y, z=0, r=0, s=1):
    q = bpy.data.objects.new(o.name + '_i', o.data); q.location = (x, y, z); q.rotation_euler = (0, 0, r) if not isinstance(r, tuple) else r; q.scale = (s, s, s) if not isinstance(s, tuple) else s; return link(q)
def hide(*os):
    for o in os: o.hide_render = True
    return os if len(os) > 1 else os[0]
right = Vector((.7071, .7071, 0)); up = Vector((-.7071, .7071, 0))
# ---- what the ground is, anywhere
def road(p): # how much paving there is here, 0 to 1
    a = max(0, 1 - abs(p.x * .30 + p.y * .95 + 1.0 + 1.5 * math.sin(p.x * .16)) / 2.5) if abs(p.x) > 10 else 0; b = max(0, 1 - abs(p.x * .97 - p.y * .22 + 1.4 * math.sin(p.y * .2)) / 2.4) if abs(p.y) > 10 else 0
    c = max([0] + [1 - max(abs(p.x - x) - 3.2, abs(p.y - y) - 2.9, 0) / 2.2 for x, y in CR]); return max(a, b, c)
CR = [(-13.6, -13.8), (13.6, 13.8), (-5.2, 12.6), (5.2, -12.6), (-20.8, 1.1), (20.8, -1.1)]
def pond(p): return noise.noise(p * .115 + Vector((3.7, 8.1, 0))) + .35 * noise.noise(p * .31 + Vector((9, 1, 0)))
wet = lambda p: pond(p) > .30 and p.length > 16.6 and road(p) < .45
# ---- paving
hide(art.plaza()); plz = bpy.data.objects['plaza']; plz.hide_render = False
from scipy.spatial import Voronoi
pts = []; g = 1.55
for i in range(-26, 27):
    for j in range(-26, 27): pts.append(((i + .5 * (j & 1) + rnd.uniform(-.34, .34)) * g, (j + rnd.uniform(-.34, .34)) * g * .9))
vo = Voronoi(pts); bm = bmesh.new()
for i, p in enumerate(pts):
    P = Vector((p[0], p[1], 0)); reg = vo.regions[vo.point_region[i]]
    if -1 in reg or not reg or P.length < 16.3 or P.length > 34: continue
    k = road(P)
    if k < .22 + rnd.uniform(-.08, .16): continue
    c = Vector((sum(vo.vertices[v][0] for v in reg) / len(reg), sum(vo.vertices[v][1] for v in reg) / len(reg), 0)); poly = [(c.x + (vo.vertices[v][0] - c.x) * .955, c.y + (vo.vertices[v][1] - c.y) * .955) for v in reg]
    ar = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])); poly = poly if ar > 0 else poly[::-1]
    T = Matrix.Translation(c) @ Euler((rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), 0)).to_matrix().to_4x4() @ Matrix.Translation(-c); prism(bm, poly, -.35, rnd.uniform(-.05, .03), 0 if rnd.random() < .7 else 1, rnd.random(), .06, .03, rnd, T)
mesh_obj('flags', bm, [M['pave'], M['pave_d']])
# ---- earth and water
bm = bmesh.new(); n = 220; S = 72; vs = [[None] * (n + 1) for _ in range(n + 1)]
for i in range(n + 1):
    for j in range(n + 1):
        P = Vector(((i / n - .5) * S, (j / n - .5) * S, 0)); d = pond(P); dry = max(road(P), 1 if P.length < 16.2 else 0); z = -.10 + .10 * noise.noise(P * .7) - (.62 * max(0, min(1, (d - .24) / .16)) if dry < .4 else 0); vs[i][j] = bm.verts.new((P.x, P.y, z))
for i in range(n):
    for j in range(n): f = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])); f.smooth = True
mesh_obj('earth', bm, painted('earth', '0c1420', '1c2430', '2e3238', '56524c', grown=('0a211f', '1d4434'), grown_k=1.05, stroke=2.6, bump=.7, rough=.8, wet=.35))
g = G('water'); pos = g.n('NewGeometry').outputs['Position']; h = g.noise(1.6, 4, pos, (1, 1, 1)); h2 = g.noise(6, 2, pos); b = g.n('Bump', {'Strength': .22, 'Distance': .12, 'Height': g.math('ADD', h, g.math('MULTIPLY', h2, .25))}).outputs[0]
g.put(g.out.inputs[0], g.n('BsdfPrincipled', {'Base Color': '041420', 'Roughness': .06, 'Normal': b, 'Specular IOR Level': .8, 'Emission Color': '0a3a48', 'Emission Strength': .10})); bpy.ops.mesh.primitive_plane_add(size=72, location=(0, 0, -.30)); bpy.context.object.data.materials.append(g.m)
# ---- buildings
for i, (x, y) in enumerate(CR):
    o = art.crypt(i + 1, 'glow_t', ruined=1 if i in (2, 5) else 0); o.location = (x, y, 0)
# ---- lamps
la = art.lamp(); hide(la); lights = []
for x, y, r in [(2.7, -5.8, 2.3), (6.3, -20.7, 1), (18, -9.8, 2.6), (-4.6, 7.5, -.6), (-6.5, 22.7, 0), (-20.2, 9.7, .4), (-11.9, -10.4, .3)]:
    put(la, x, y, 0, r); hx, hy = x + 1.07 * math.cos(r), y + 1.07 * math.sin(r); lights.append((hx, hy, 2.75))
# ---- growing things
trees = [art.tree(21, 8.2, 5200, (1, -.6)), art.tree(22, 7.2, 4600, (-.4, .8)), art.tree(23, 9.0, 5600, (.6, .4))]
for a, b in trees: hide(a, b)
for x, y, k, r, s in [(-17.2, 7.4, 0, .4, 1.05), (-11.4, 16.6, 1, 2., 1.1), (3.0, 19.0, 2, 1.1, 1.1), (-20.0, -9.2, 2, 3.3, 1.0), (17.5, 5.0, 0, 2.6, .95), (12.0, -19.5, 1, .2, 1.05), (-9.2, -20.8, 0, 5.0, 1.0), (-26, 8, 1, 1, 1.2), (-19.5, 17.5, 2, 4, 1.15)]:
    for o in trees[k]: put(o, x, y, -.05, r, s)
tufts = [art.tuft(k, 20, .62 + .08 * k) for k in range(5)]; lil = [art.lily(k) for k in range(5)]; hide(*tufts); hide(*lil); c = 0
for i in range(9000):
    P = Vector((rnd.uniform(-30, 30), rnd.uniform(-30, 30), 0)); r = P.length; k = road(P); d = pond(P)
    if r < 15.2 or (r < 16 and rnd.random() < .6) or any(abs(P.x - x) < 3.5 and abs(P.y - y) < 3.1 for x, y in CR): continue
    if k > .25 and rnd.random() < .93: continue
    if d > .33: continue
    if noise.noise(P * .22 + Vector((40, 2, 0))) < -.12 and rnd.random() < .8: continue
    put(rnd.choice(tufts), P.x, P.y, -.08, rnd.uniform(0, 6.28), rnd.uniform(.75, 1.45)); c += 1
for i in range(1500):
    P = Vector((rnd.uniform(-28, 28), rnd.uniform(-28, 28), 0))
    if P.length < 15.6 or road(P) > .3 or pond(P) > .32 or noise.noise(P * .17 + Vector((5, 77, 0))) < .16 or any(abs(P.x - x) < 3.5 and abs(P.y - y) < 3.1 for x, y in CR): continue
    put(rnd.choice(lil), P.x, P.y, -.06, rnd.uniform(0, 6.28), rnd.uniform(.9, 1.35))
for i in range(90): # what grows in the joints of the plaza
    a, r = rnd.uniform(0, math.tau), rnd.choice([7.5, 9.4, 11.4, 13.5, 15.6]); put(rnd.choice(tufts), math.cos(a) * r, math.sin(a) * r, -.02, rnd.uniform(0, 6), rnd.uniform(.32, .62))
# ---- graves, an anchor, fallen leaves
gr = [art.grave(k % 3, k) for k in range(6)]; hide(*gr)
for x, y, k in [(12, 9.8, 0), (11, 8.1, 1), (-12.5, -9.7, 0), (-8, -13.1, 2), (14.2, 9.9, 1), (-9.5, 10.5, 1), (-9.3, 13.4, 2), (12.2, 10.2, 5), (-7.5, -13.8, 3), (.8, -10, 3), (9.8, -9.9, 4), (1.4, -14.7, 1), (16.2, -.6, 2), (14.7, -2.4, 0), (-15.8, 4.2, 4), (-17, 3.4, 0), (-16.3, -5.8, 3), (-10.6, 12.2, 0), (-1.2, 16.4, 2)]: put(gr[k], x, y, -.02, (rnd.uniform(-.10, .10), rnd.uniform(-.08, .08), rnd.uniform(-.5, .5)), rnd.uniform(.9, 1.15))
an = art.anchor(); an.location = (-13.2, 5.0, -.35); an.rotation_euler = (.22, .30, .5); an.scale = (1.15,) * 3
bm = bmesh.new(); lay = art.tone(bm)
for i in range(1500):
    a, r = rnd.uniform(0, 6.28), rnd.uniform(0, 26); P = Vector((math.cos(a) * r, math.sin(a) * r, 0))
    if noise.noise(P * .25 + Vector((1, 1, 60))) < .02 and rnd.random() < .85: continue
    q = Euler((rnd.uniform(-.35, .35), rnd.uniform(-.35, .35), rnd.uniform(0, 6.28))).to_matrix(); s = rnd.uniform(.07, .14); P.z = .10; f = bm.faces.new([bm.verts.new(P + q @ Vector(w) * s) for w in [(-1.2, 0, 0), (-.3, -.5, .1), (.5, -.4, .1), (1.3, 0, 0), (.5, .4, .1), (-.3, .5, .1)]]); k = rnd.uniform(.35, .85)
    for l in f.loops: l[lay] = (k, k, 0, 1)
mesh_obj('fallen', bm, M['leaf'])
# ---- a fight
FO = Vector((FX, FY, 0)); at = lambda sx, sy, z=0: FO + right * sx + up * (sy / .766) + Vector((0, 0, z)); fx_lights = []
if A.get('hero', '1') == '1':
    import heroes, fx; B, C = '2f86ff', 'ff4632'; turn = lambda a, b: math.atan2((b - a).y, (b - a).x) + math.pi / 2; LV = float(A.get('level', 1.0))
    P = dict(whirl=at(.2, -3.0), flood=at(-9.4, -1.4), sea=at(-3.4, 4.3), lamp=at(10.2, -2.2), hit=at(4.1, 1.6), spout=at(8.6, 3.7), wave=at(-5.0, -2.2)); T = Vector((0, 0, .05))
    heroes.fighter('mill', 'whirl', 4, P['whirl'] + T, turn(P['whirl'], P['flood']), C, level=LV); heroes.fighter('fossil', 'cast', 7, P['flood'] + T, turn(P['flood'], P['whirl']) + .3, B, level=LV); heroes.fighter('sea', 'cast', 7, P['sea'] + T, turn(P['sea'], P['spout']) - .4, B, level=LV); heroes.fighter('lamp', 'cast2', 7, P['lamp'] + T, turn(P['lamp'], P['hit']) + .5, C, level=LV); heroes.fighter('mill', 'hit', 3, P['hit'] + T, turn(P['hit'], P['lamp']), B, level=LV)
    sl = [fx.slash('slash%d' % k, '4a0616', 'ff3a1c', 'fff0b0', k * 7) for k in range(3)]; R = Matrix.Rotation
    for r0, r1, a0, a1, z, tx, ty, k in ((.9, 3.45, -.9, 3.3, 1.35, .14, .10, 0), (1.3, 3.0, 2.2, 6.0, .85, -.10, .06, 1), (2.9, 3.75, .8, 3.0, 1.7, .16, .08, 2), (3.0, 3.35, 3.6, 5.6, 1.1, -.06, .04, 2)): fx.crescent(P['whirl'], r0, r1, a0, a1, z, R(tx, 4, 'X') @ R(ty, 4, 'Y'), sl[k])
    fx.drops(P['whirl'], 3.3, 60, glowing('spark', 'ff9a30', 12, 'fff0c0'), rnd, 2.2, (.015, .04)); fx_lights += [(P['whirl'] + Vector((0, 0, 1.6)), 'ff5a28', 260)]
    w1 = fx.water('sea_w', '0a2c6a', '1668c0', '3cc4ec', 'e8fffa'); d = P['whirl'] - P['wave']; fx.wave(P['wave'], math.atan2(d.y, d.x), 6.4, 2.7, w1, rnd); foam = glowing('foam', 'bff4ff', 1.1, 'ffffff'); fx.drops(P['wave'] + d.normalized() * .9, 1.6, 70, foam, rnd, 3.2, (.03, .11)); fx_lights += [(P['wave'] + d.normalized() * 1.6 + Vector((0, 0, 1.0)), '3aa8ff', 160)]
    fx.spout(P['spout'], 4.6, (fx.funnel('fun', '0a3a5c', '128a98', '44e0cc', 'f0fffa'), fx.funnel('fun2', '06283e', '0c5a78', '1fa8b0', 'aef8ea', 1.3)), rnd); fx.drops(P['spout'], 1.9, 110, foam, rnd, 1.3, (.03, .10)); fx.rune(P['spout'] + Vector((0, 0, .10)), 2.15, '40f0d8', 3.0); fx_lights += [(P['spout'] + Vector((0, 0, 1.2)), '2ee8d0', 220)]
    lan = P['lamp'] + (P['hit'] - P['lamp']).normalized() * 1.0 + Vector((0, 0, 2.3)); fx.bolt(lan, P['hit'] + Vector((0, 0, 1.5)), '3ad0ff', rnd, .05); fx.bolt(lan, P['hit'] + Vector((.8, -.6, .1)), '3ad0ff', rnd, .028, 3); fx.rune(P['lamp'] + Vector((0, 0, .10)), 1.35, 'ff5a40', 2.4, .3, 'rune2'); fx_lights += [(P['hit'] + Vector((0, 0, 1.6)), '5ad8ff', 260), (lan, '5ad8ff', 160)]
for p, col, e in fx_lights: d = bpy.data.lights.new('fx', 'POINT'); d.color = lin(col)[:3]; d.energy = e; d.shadow_soft_size = .4; o = bpy.data.objects.new('fx', d); o.location = p; link(o)
if A.get('ink', '1') == '1':
    im = heroes.ink_mat() if 'heroes' in globals() else None
    for o in list(bpy.data.objects):
        if im and o.type == 'MESH' and not o.hide_render and o.name.split('_i')[0].rstrip('.0123456789') in ('crypt', 'lamp', 'anchor', 'grave', 'tree'):
            h = link(bpy.data.objects.new('hull', o.data.copy())); h.matrix_world = o.matrix_world; h.data.materials.clear(); h.data.materials.append(im); d = h.modifiers.new('d', 'DISPLACE'); d.strength = .022; d.mid_level = 0; h.visible_shadow = h.visible_diffuse = h.visible_glossy = False
# ---- light: the last of the sun from behind, night everywhere else, fire where people are
def light(kind, loc, col, e, **p):
    d = bpy.data.lights.new(kind, kind); d.color = lin(col)[:3]; d.energy = e
    for k, v in p.items(): setattr(d, k, v)
    o = bpy.data.objects.new(kind, d); o.location = loc; return link(o)
sun = light('SUN', (0, 0, 30), 'ff9a5c', float(A.get('sun', 7.5)), angle=.02); dr = Vector((-.55, .72, .42)); sun.rotation_euler = dr.to_track_quat('Z', 'Y').to_euler()
moon = light('SUN', (0, 0, 30), '6fa8ff', float(A.get('moon', 1.1)), angle=.4); moon.rotation_euler = Vector((.75, .15, .75)).to_track_quat('Z', 'Y').to_euler()
g = G('gobo'); n_ = g.noise(.085, 2, None); tr = g.n('BsdfTransparent'); g.put(g.out.inputs[0], g.n('MixShader', {0: g.step(n_, float(A.get('g0', .41)), float(A.get('g1', .45))), 1: g.n('BsdfTransparent', {0: (0.02, .02, .04, 1)}), 2: tr})); bpy.ops.mesh.primitive_plane_add(size=170, location=tuple(dr.normalized() * 60)); go = bpy.context.object; go.data.materials.append(g.m); go.visible_camera = False; go.visible_diffuse = False; go.visible_glossy = False
for x, y, z in lights: light('POINT', (x, y, z), 'ff8c38', float(A.get('lamp', 900)), shadow_soft_size=.12); light('POINT', (x, y, 2.05), 'ff8c38', float(A.get('lamp', 900)) * .9, shadow_soft_size=.10)
for x, y in CR: light('POINT', (x, y - 3.4, 1.3), '22e8cc', 190, shadow_soft_size=.3); light('POINT', (x + 3.7, y, 2.2), '22e8cc', 60, shadow_soft_size=.3)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = lin('24508a'); bg.inputs[1].default_value = float(A.get('sky', 1.25))
cam = bpy.data.cameras.new('c'); cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(30); co = link(bpy.data.objects.new('c', cam)); F = Vector((FX, FY, .9)); D = Vector((.4545, -.4545, .766)).normalized(); co.location = F + D * 37.8 * ZOOM; co.rotation_euler = D.to_track_quat('Z', 'Y').to_euler(); sc.camera = co; cam.clip_end = 300
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_denoising = True; cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 2; cy.transparent_max_bounces = 10; cy.sample_clamp_indirect = 4; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04
sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER' if 0 else 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; vl = sc.view_layers[0]
print({n: tuple(round(v, 4) for v in __import__('bpy_extras.object_utils', fromlist=['x']).world_to_camera_view(sc, co, p + Vector((0, 0, 3.55)))[:2]) for n, p in P.items()} if A.get('hero', '1') == '1' else '', flush=True) if 0 else None; print('built', round(time.time() - t0), 's', len(bpy.data.objects), 'objects', c, 'tufts', flush=True); sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('drawn', round(time.time() - t0), 's', flush=True)
if A.get('save'): bpy.ops.wm.save_as_mainfile(filepath=A['save'])
