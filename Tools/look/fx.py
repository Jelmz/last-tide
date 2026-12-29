"""Skill effects as painted shapes: a bright core, a coloured body, ink-dark tails, torn edges."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
from kit import *
def sheet(name, rows, mat, glow=True):
    """A ribbon or surface from rows of points. Each corner knows how far along (x) and across (y) it is."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('fx'); n = len(rows); m = len(rows[0]); v = [[bm.verts.new(p) for p in r] for r in rows]
    for i in range(n - 1):
        for j in range(m - 1):
            f = bm.faces.new((v[i][j], v[i][j + 1], v[i + 1][j + 1], v[i + 1][j])); f.smooth = True
            for l, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))): l[uv].uv = (a / (n - 1), b / (m - 1))
    o = mesh_obj(name, bm, mat); o.visible_shadow = False; return o
def base(name): g = G(name); s = g.n('SeparateXYZ', {0: g.n('UVMap', uv_map='fx').outputs[0]}); return g, s.outputs[0], s.outputs[1]
def out(g, col, k, alpha): g.put(g.out.inputs[0], g.n('MixShader', {0: alpha, 1: g.n('BsdfTransparent'), 2: g.n('Emission', {0: col, 1: k})})); g.m.blend_method = 'BLEND' if hasattr(g.m, 'blend_method') else None; return g.m
def slash(name, deep, body, hot, seed=0):
    """A sword's path as a loaded brush would leave it: solid at the leading edge, breaking into dry streaks behind."""
    g, a, c = base(name); st = g.noise(1., 5, g.n('CombineXYZ', {0: g.math('MULTIPLY', a, 1.6), 1: g.math('MULTIPLY', c, 15), 2: seed}).outputs[0], None, .65); big = g.noise(1., 2, g.n('CombineXYZ', {0: g.math('MULTIPLY', a, 5), 1: g.math('MULTIPLY', c, 3), 2: seed + 9}).outputs[0])
    edge = g.step(g.math('ADD', c, g.math('MULTIPLY', g.math('SUBTRACT', big, .5), .10)), .885, .95); v = g.math('ADD', g.math('MULTIPLY', c, .75), g.math('MULTIPLY', st, .7)); col = g.ramp(v, [(.30, deep), (.52, deep), (.60, body), (.86, body), (.95, hot)]); col = g.mix(col, hot, g.math('MULTIPLY', edge, g.step(a, .25, .75)))
    alive = g.math('ADD', g.math('ADD', g.math('MULTIPLY', a, .62), g.math('MULTIPLY', c, .60)), g.math('MULTIPLY', st, 1.05)); torn = g.step(alive, 1.02, 1.10); tip = g.step(g.math('ADD', c, g.math('MULTIPLY', big, .05)), 1.03, 1.0)
    return out(g, col, g.math('ADD', 1.1, g.math('MULTIPLY', edge, g.math('MULTIPLY', a, 6))), g.math('MULTIPLY', torn, tip))
def crescent(at, r0, r1, a0, a1, z, tilt, mat, n=72, m=10):
    M = Matrix.Translation(Vector(at)) @ tilt; rows = []
    for i in range(n): f = i / (n - 1); a = a0 + (a1 - a0) * f; w = (r1 - r0) * (.25 + .75 * f ** .7) * (1 if f < .96 else (1 - f) / .04 * .6 + .4); rows.append([M @ Vector((math.cos(a) * (r1 - w * (1 - j / (m - 1))), math.sin(a) * (r1 - w * (1 - j / (m - 1))), z + .25 * (1 - j / (m - 1)) ** 2)) for j in range(m)])
    return sheet('crescent', rows, mat)
def bolt(a, b, col, rnd, core=.045, forks=5):
    a, b = Vector(a), Vector(b); bm = bmesh.new(); hal = bmesh.new()
    def run(p, q, r, dep):
        L = (q - p).length; n = max(4, int(L / .45)); d = (q - p).normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); u = s.cross(d); path = [p]
        for i in range(1, n): f = i / n; path.append(p.lerp(q, f) + s * rnd.uniform(-.34, .34) * (1 if dep == 0 else .7) + u * (rnd.uniform(-.26, .26) + (.5 * math.sin(f * math.pi) if dep == 0 else 0)))
        path.append(q); rad = [r * (1 - .55 * abs(i / n - .3)) * rnd.uniform(.6, 1.35) for i in range(n + 1)]; tube(bm, path, rad, 5, 0); tube(hal, path, [x * 2.6 for x in rad], 6, 0)
        if dep < 2:
            for _ in range(forks if dep == 0 else 1): i = rnd.randrange(1, n); w = path[i]; run(w, w + (d * rnd.uniform(.3, 1) + s * rnd.uniform(-1, 1) + u * rnd.uniform(-.8, .5)).normalized() * rnd.uniform(.7, 1.9), r * .45, dep + 1)
    run(a, b, core, 0); o = mesh_obj('bolt', bm, glowing('bolt_core', 'e8ffff', 14, 'ffffff')); o.visible_shadow = False
    g = G('bolt_halo'); f = g.n('LayerWeight', {0: .5}).outputs['Facing']; h = mesh_obj('halo', hal, out(g, col, 3.2, g.math('MULTIPLY', g.step(f, 1., .1), .55))); h.visible_shadow = False
def water(name, dark, mid, light, foam, k=1.):
    g, a, c = base(name); pos = g.n('NewGeometry').outputs['Position']; co = g.n('CombineXYZ', {0: g.math('MULTIPLY', a, 7), 1: g.math('MULTIPLY', c, 2.2)}).outputs[0]; st = g.noise(1.4, 4, co, None, .6); st2 = g.noise(3.4, 3, co, None, .6); v = g.math('ADD', c, g.math('MULTIPLY', g.math('SUBTRACT', st, .5), .95))
    col = g.ramp(v, [(.0, dark), (.26, dark), (.31, mid), (.55, mid), (.60, light), (.80, light), (.84, foam)]); lines = g.math('MULTIPLY', g.step(g.math('ABSOLUTE', g.math('SUBTRACT', st2, .5)), .030, .012), g.step(c, .10, .4)); col = g.mix(col, foam, g.math('MULTIPLY', lines, .75))
    f = g.n('LayerWeight', {0: .5}).outputs['Facing']; col = g.mix(col, light, g.math('MULTIPLY', g.step(f, .55, .8), .5)); torn = g.step(g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', 1, c), 1.), g.math('MULTIPLY', st2, .55)), .16, .24); ends = g.step(g.math('ADD', g.math('MULTIPLY', g.math('ABSOLUTE', g.math('SUBTRACT', a, .5)), 2), g.math('MULTIPLY', st, .30)), 1.10, 1.0)
    return out(g, col, k, g.math('MULTIPLY', torn, ends))
def wave(at, yaw, width, high, mat, rnd):
    M = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, 'Z'); prof = [(-1.25, .02), (-.95, .28), (-.62, .74), (-.30, 1.30), (.02, 1.78), (.36, 2.06), (.70, 2.10), (.98, 1.92), (1.12, 1.62), (1.10, 1.36)]; rows = []; n = 60
    for i in range(n):
        f = i / (n - 1); u = f * 2 - 1; h = high / 2.1 * (1 - .62 * abs(u) ** 2.2) * (1 + .13 * math.sin(f * 17) + .08 * math.sin(f * 31 + 1)); bow = -.9 * u * u; rows.append([M @ Vector((x * (.55 + .45 * h) + bow + .12 * math.sin(f * 23 + z), u * width / 2, z * h)) for x, z in prof])
    a = sheet('wave', rows, mat); front = [[M @ Vector((x * .72 * (.55 + .45 * h_) + b - .02, y, z)) for x, z in ((.62, .02), (.40, .35), (.30, .75), (.40, 1.15), (.72, 1.42))] for x_, y, h_, b in [(0, u * width / 2 * .98, high / 2.1 * (1 - .62 * abs(u) ** 2.2), -.9 * u * u) for u in [i / 39 * 2 - 1 for i in range(40)]]]
    sheet('hollow', [[Vector(p) for p in r] for r in front], water('hollow_w', '061a3a', '0c3a6e', '1a78a8', '9ff4ff', .9)); return a
def drops(at, r, n, mat, rnd, hi=1.6, size=(.03, .10), flat=1.):
    bm = bmesh.new()
    for i in range(n):
        a = rnd.uniform(0, math.tau); q = r * math.sqrt(rnd.random()); s = rnd.uniform(*size); z = rnd.uniform(.05, hi) * rnd.random() ** .4; bmesh.ops.create_icosphere(bm, subdivisions=2, radius=s, matrix=Matrix.Translation(Vector(at) + Vector((math.cos(a) * q, math.sin(a) * q, z))) @ Matrix.Diagonal((1, 1, rnd.uniform(1, 2.4) * flat, 1)))
    o = mesh_obj('drops', bm, mat, smooth=True); o.visible_shadow = False; return o
def spout(at, h, mat, rnd, lean=(.5, .2)):
    rows = []; n = 90; m = 34
    for s, tw in ((1., 1.), (.62, -1)):
        rows = []
        for j in range(m + 1): 
            f = j / m; r = (.34 + 1.35 * f ** 1.9 + .42 * max(0, 1 - f * 6) + .10 * math.sin(f * 19)) * s; cx, cy = lean[0] * math.sin(f * 3) * f + .16 * math.sin(f * 9), lean[1] * f + .16 * math.cos(f * 8); rows.append([Vector(at) + Vector((cx + math.cos(k / (n - 1) * math.tau) * r, cy + math.sin(k / (n - 1) * math.tau) * r, f * h)) for k in range(n)])
        sheet('spout', rows, mat[0 if s == 1 else 1])
def funnel(name, dark, mid, light, foam, dens=1.):
    g, a, c = base(name); pos = g.n('NewGeometry').outputs['Position']; tw = g.math('ADD', g.math('MULTIPLY', c, 3), g.math('MULTIPLY', a, 7.5)); ang = g.math('MULTIPLY', c, math.tau); co = g.n('CombineXYZ', {0: g.math('MULTIPLY', g.math('COSINE', g.math('ADD', ang, g.math('MULTIPLY', a, 11))), 1.3), 1: g.math('MULTIPLY', g.math('SINE', g.math('ADD', ang, g.math('MULTIPLY', a, 11))), 1.3), 2: g.math('MULTIPLY', a, 5.5)}).outputs[0]; st = g.noise(1.25, 4, co, None, .58)
    col = g.ramp(g.math('ADD', st, g.math('MULTIPLY', g.math('SUBTRACT', a, .5), .16)), [(.0, dark), (.40, dark), (.43, mid), (.52, mid), (.55, light), (.62, light), (.64, foam)]); f = g.n('LayerWeight', {0: .5}).outputs['Facing']; col = g.mix(col, light, g.math('MULTIPLY', g.step(f, .6, .85), .6)); al = g.math('MULTIPLY', g.step(g.math('ADD', g.math('SUBTRACT', 1, a), g.math('MULTIPLY', st, .5)), .22, .30), g.step(st, .36 / dens, .40 / dens)); return out(g, col, 1.15, al)
def rune(at, r, col, k, yaw=0, name='rune'):
    bm = bmesh.new(); M = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, 'Z')
    def ring(q, w, n=72, gap=None):
        for i in range(n):
            if gap and gap(i / n): continue
            a, b = i / n * math.tau, (i + 1) / n * math.tau; bm.faces.new([bm.verts.new(M @ Vector((math.cos(t) * s, math.sin(t) * s, 0))) for t, s in ((a, q - w), (a, q + w), (b, q + w), (b, q - w))])
    ring(r, .045); ring(r * .86, .018); ring(r * .52, .028, gap=lambda f: (f * 6) % 1 < .12)
    for i in range(6):
        a = i / 6 * math.tau; b = a + math.tau / 3
        for t0, t1 in ((a, b),): p, q = Vector((math.cos(t0), math.sin(t0), 0)) * r * .84, Vector((math.cos(t1), math.sin(t1), 0)) * r * .84; s = (q - p).normalized().cross(Vector((0, 0, 1))) * .018; bm.faces.new([bm.verts.new(M @ v) for v in (p - s, p + s, q + s, q - s)])
    for i in range(24): a = i / 24 * math.tau; L_ = .06 if i % 2 else .11; d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)) * .014; bm.faces.new([bm.verts.new(M @ v) for v in (d * r * (.93 - L_ * .5) - s, d * r * (.93 - L_ * .5) + s, d * r * (.93 + L_ * .3) + s, d * r * (.93 + L_ * .3) - s)])
    o = mesh_obj(name, bm, glowing(name, col, k)); o.visible_shadow = False; return o
