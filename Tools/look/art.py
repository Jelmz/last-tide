"""The new pieces: crypt, lamp, trees, lilies, grass, graves, anchor, plaza."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, noise
from kit import *
MATS = {}
def mats():
    M = MATS
    M['stone'] = painted('stone', '18243a', '3e4e64', '88949c', 'f0e0c0', grown=('10302f', '2f5a45'), grown_k=.35, base='0f1a2a', base_h=1.5)
    M['trim'] = painted('trim', '26344a', '62707e', 'b8b8b0', 'ffeccb', grown=('10302f', '2f5a45'), grown_k=.10, base='131f30', base_h=.9)
    M['slate'] = painted('slate', '121a38', '24345c', '47628a', '9fc0d0', grown=('10302f', '3c6b4a'), grown_k=.45, stroke=7)
    M['pave'] = painted('pave', '1f2a38', '46525c', '868a88', 'e6d6b4', grown=('12302c', '33583c'), grown_k=.12, wet=.62, rough=.78, stroke=3.2, bump=.16)
    M['pave_d'] = painted('pave_d', '121a28', '26303e', '4a5460', 'b0a288', grown=('12302c', '33583c'), grown_k=.1, wet=.62, rough=.72, stroke=3.2, bump=.16)
    M['iron'] = painted('iron', '07080f', '141826', '2c3348', '7f8aa6', stroke=9, rough=.45, metal=.3)
    M['gold'] = painted('gold', '5a2c10', 'a8621c', 'e8b048', 'fff0b8', ink='1c0c0c', stroke=6, rough=.32, metal=.55)
    M['bark'] = painted('bark', '0e0d1c', '262036', '4c3c50', 'b0908a', stroke=9, base='0b1220', base_h=1.2)
    M['wood'] = painted('wood', '1c1220', '43283a', '6e4a4a', 'c79a78', stroke=8)
    M['glow_t'] = glowing('glow_t', '18d8c0', 9, 'd8fff0'); M['glow_a'] = glowing('glow_a', 'ff7a1c', 15, 'ffe2a0'); M['dark'] = painted('dark', '04050c', '080a14', '0c1020', '101828')
    g = G('leaf'); t = g.n('Attribute', attribute_name='tone').outputs['Fac']; nz = g.n('SeparateXYZ', {0: g.n('NewGeometry').outputs['Normal']}).outputs[2]; r = g.n('ObjectInfo').outputs['Random']
    c = g.ramp(t, [(.02, '2a0820'), (.26, '7a0e28'), (.50, 'c81e2c'), (.74, 'ff5230'), (.95, 'ffc070')], 'EASE'); d = g.n('BsdfDiffuse', {0: c}); tr = g.n('BsdfTranslucent', {0: c}); g.put(g.out.inputs[0], g.n('MixShader', {0: .35, 1: d, 2: tr})); M['leaf'] = g.m
    g = G('grass'); t = g.n('Attribute', attribute_name='tone').outputs['Fac']; b = g.n('ObjectInfo').outputs['Random']; c = g.ramp(t, [(.0, '08201e'), (.40, '1a4c40'), (.75, '4a8a58'), (1., 'd0cc70')], 'EASE'); c = g.mix(c, g.mix('0b2438', c, .45), g.step(b, .55, .9)); d = g.n('BsdfDiffuse', {0: c}); tr = g.n('BsdfTranslucent', {0: c}); g.put(g.out.inputs[0], g.n('MixShader', {0: .3, 1: d, 2: tr})); M['grass'] = g.m
    g = G('lily'); t = g.n('Attribute', attribute_name='tone').outputs['Fac']; c = g.ramp(t, [(.0, '0c2420'), (.30, '1f4a34'), (.34, '7a0a1c'), (.7, 'e8202c'), (1., 'ff8a60')]); d = g.n('BsdfDiffuse', {0: c}); e = g.n('Emission', {0: c, 1: g.step(t, .4, 1, 0, .55)}); g.put(g.out.inputs[0], g.n('AddShader', {0: d, 1: e})); M['lily'] = g.m
    return M
def tone(bm): return bm.loops.layers.color.get('tone') or bm.loops.layers.color.new('tone')

def wall(bm, a, b, z0, z1, thick, rnd, course=.46, skip=None, slot=0):
    a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a).normalized(); rot = Matrix.Rotation(math.atan2(d.y, d.x), 3, 'Z'); z = z0; odd = 0
    while z < z1 - .05:
        h = min(course * rnd.uniform(.85, 1.15), z1 - z); x = -.35 * odd
        while x < L:
            w = rnd.uniform(.62, 1.15); x0, x1 = max(0, x), min(L, x + w)
            if x1 - x0 > .12 and not (skip and skip((x0 + x1) / 2, z + h / 2)):
                p = a + d * (x0 + x1) / 2; block(bm, (x1 - x0 - .035, thick + rnd.uniform(-.05, .07), h - .035), (p.x, p.y, z + h / 2), rot, .035, rnd, slot)
            x += w
        z += h; odd ^= 1
def arch_pts(w, h, spring, n=7):
    """A pointed arch: going up the left side, over the point and down the right."""
    pts = [(-w / 2, 0), (-w / 2, spring)]
    for i in range(1, n): a = i / n; pts.append((-w / 2 + (w / 2) * (1 - math.cos(a * math.pi / 2)) ** .85, spring + (h - spring) * math.sin(a * math.pi / 2)))
    pts.append((0, h)); return pts + [(-x, y) for x, y in pts[-2::-1]]
def crypt(seed=1, glow='glow_t', ruined=0):
    rnd = random.Random(seed); bm = bmesh.new(); X, Y = 2.75, 2.2; H = 3.0; S, T, SL, GL, IR, DK, GO = range(7)
    # a stepped foot
    for i, (e, z, h) in enumerate(((.42, .0, .26), (.18, .26, .24))):
        for s in (-1, 1):
            n = 6; 
            for k in range(n): block(bm, ((2 * X + 2 * e) / n - .04, .62, h), (-X - e + (k + .5) * (2 * X + 2 * e) / n, s * (Y + e - .25), z + h / 2), None, .05, rnd, S)
            n = 4
            for k in range(n): block(bm, (.62, (2 * Y + 2 * e - .8) / n - .04, h), (s * (X + e - .25), -Y - e + .4 + (k + .5) * (2 * Y + 2 * e - .8) / n, z + h / 2), None, .05, rnd, S)
    z0 = .5; door = lambda u, z: abs(u - X) < .78 and z < 2.55; win = lambda u, z: abs(u - Y) < .52 and 1.15 < z < 2.75
    wall(bm, (-X, -Y), (X, -Y), z0, z0 + H, .5, rnd, skip=door); wall(bm, (-X, Y), (X, Y), z0, z0 + H, .5, rnd)
    wall(bm, (X, -Y), (X, Y), z0, z0 + H, .5, rnd, skip=win); wall(bm, (-X, -Y), (-X, Y), z0, z0 + H, .5, rnd, skip=win)
    # buttresses: they lean in as they climb, and carry pinnacles
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (X + .10), sy * (Y + .10)
            for z, w, h in ((.5, .86, .5), (1.0, .78, .62), (1.62, .72, .60), (2.22, .66, .62), (2.84, .62, .62)): block(bm, (w, w, h - .03), (x, y, z + h / 2), None, .05, rnd, S)
            block(bm, (.90, .90, .20), (x, y, 3.56), None, .03, rnd, T); block(bm, (.52, .52, .50), (x, y, 3.90), None, .03, rnd, T); block(bm, (.66, .66, .12), (x, y, 4.20), None, .02, rnd, T)
            block(bm, (.50, .50, 1.15), (x, y, 4.82), None, .02, rnd, T, taper=.82); lathe(bm, [(.03, 0), (.12, .07), (.03, .16), (.015, .30)], (x, y, 5.36), 8, GO)
    # cornice
    for s in (-1, 1):
        for k in range(5): block(bm, (2 * X / 5 - .03, .70, .24), (-X + (k + .5) * 2 * X / 5, s * (Y + .06), 3.62), None, .03, rnd, T)
    # gables, stepped behind a coping
    ridge = 5.55; ez = 3.5; hy = Y + .30
    for sx in (-1, 1):
        z = ez
        while z < ridge - .15:
            half = hy * (1 - (z + .2 - ez) / (ridge - ez)); n = max(1, round(half * 2 / .8))
            for k in range(n):
                y = -half + (k + .5) * 2 * half / n
                if not (abs(y) < .34 and 3.8 < z < 4.5): block(bm, (.46, 2 * half / n - .03, .40), (sx * X, y, z + .2), None, .03, rnd, S)
            z += .42
        for sy in (-1, 1):
            n = 6; a = math.atan2(ridge - ez, hy)
            for k in range(n): f = (k + .5) / n; block(bm, (.72, math.hypot(ridge - ez, hy) / n - .02, .20), (sx * X, sy * hy * (1 - f), ez + .22 + (ridge - ez) * f), Matrix.Rotation(-sy * a, 3, 'X'), .03, rnd, T)
        block(bm, (.60, .46, .42), (sx * X, 0, ridge + .22), None, .03, rnd, T); prism(bm, [(-.07, 0), (.07, 0), (.05, .9), (-.05, .9)], -.05, .05, GO, .6, .015, 0, rnd, Matrix.Translation((sx * X, 0, ridge + .4)) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Rotation(0, 4, 'Z'))
        for q in (-1, 1): tube(bm, [(sx * X, 0, ridge + .85), (sx * X, q * .20, ridge + .92), (sx * X, q * .25, ridge + 1.22)], [.05, .045, .015], 6, GO, .7)
        # rose window
        lathe_pts = [(math.cos(a) * .36, 4.2 + math.sin(a) * .36) for a in [k / 14 * math.tau for k in range(14)]]
        tube(bm, [(sx * (X + .22), y, z) for y, z in lathe_pts + lathe_pts[:1]], .075, 6, T, .8, False)
        prism(bm, [(y, z) for y, z in lathe_pts], -.02, .02, GL, .5, 0, 0, rnd, Matrix.Translation((sx * (X + .14), 0, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        for k in range(4): a = k / 4 * math.pi; tube(bm, [(sx * (X + .22), math.cos(a) * .34, 4.2 + math.sin(a) * .34), (sx * (X + .22), -math.cos(a) * .34, 4.2 - math.sin(a) * .34)], .03, 5, IR, .3)
    # slates, row upon row, some slipped and some gone
    for sy in (-1, 1):
        a = math.atan2(ridge - ez, hy); L_ = math.hypot(ridge - ez, hy) + .10; rows = 9
        block(bm, (2 * X - .5, L_, .10), (0, sy * hy * .5, (ez + ridge) / 2 + .04), Matrix.Rotation(-sy * a, 3, 'X'), 0, rnd, DK)
        for r in range(rows):
            f = (r + .5) / rows; x = -X + .32 - (.22 if r % 2 else 0)
            while x < X - .34:
                w = rnd.uniform(.34, .52)
                if rnd.random() > .05 + ruined * .25: block(bm, (w - .02, L_ / rows * 1.45, .055), (max(-X + .40, min(X - .40, x + w / 2)), sy * hy * (1 - f) , ez + (ridge - ez) * f + .20 + rnd.uniform(0, .03)), Euler((-sy * (a - .10) + rnd.uniform(-.05, .05), rnd.uniform(-.03, .03), rnd.uniform(-.05, .05))).to_matrix(), .015, rnd, SL)
                x += w
    n = 11
    for k in range(n): x = -X + .5 + k * (2 * X - 1) / (n - 1); block(bm, (.44, .30, .20), (x, 0, ridge + .22), None, .03, rnd, T); (k % 2 == 1) and block(bm, (.14, .10, .34), (x, 0, ridge + .44), None, .01, rnd, T, taper=.8)
    # the doorway: two carved posts, a pointed arch of cut stones, cold light inside
    F = Matrix.Translation((0, -Y - .30, .5)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    outer = arch_pts(1.95, 2.95, 1.55); inner = arch_pts(1.25, 2.45, 1.45)
    for i in range(1, len(outer) - 1):
        a, b, c, d = outer[i], outer[i + 1] if i + 1 < len(outer) else outer[i], inner[i + 1] if i + 1 < len(inner) else inner[i], inner[i]
        if i < len(outer) - 2 or True: prism(bm, [d, c, b, a], -.10, .34, T, rnd.random(), .035, .02, rnd, F)
    for s in (-1, 1):
        lathe(bm, [(.24, 0), (.24, .16), (.15, .24), (.13, 1.30), (.21, 1.40), (.21, 1.54)], (s * .82, -Y - .52, .5), 12, T, .7)
        lathe(bm, [(.07, 0), (.10, .05), (.05, .14), (.16, .26), (.17, .34), (.0, .36)], (s * 1.30, -Y - .80, .26), 10, IR, .4); lathe(bm, [(.10, 0), (.14, .10), (.09, .26), (.02, .44)], (s * 1.30, -Y - .80, .60), 8, GL, .6)
    prism(bm, inner, -.62, -.58, GL, .5, 0, 0, rnd, F); prism(bm, [(x * 1.02, y) for x, y in inner], -.60, .08, DK, .2, 0, 0, rnd, F) if 0 else None
    for x in (-.32, 0, .32): tube(bm, [F @ Vector((x, 0, -.30)), F @ Vector((x, 1.75 if x else 2.35, -.30))], .035, 6, IR, .4)
    for y in (.7, 1.45): tube(bm, [F @ Vector((-.62, y, -.30)), F @ Vector((.62, y, -.30))], .03, 6, IR, .4)
    block(bm, (.50, .40, .62), (0, -Y - .66, 3.42), None, .04, rnd, T, tone=.9); lathe(bm, [(.02, 0), (.17, .06), (.20, .20), (.14, .34), (.02, .38)], (0, -Y - .84, 3.24), 10, GO, .7)
    for i in range(3): block(bm, (2.1 - i * .0, .42, .17), (0, -Y - .62 - i * .36, .42 - i * .15), None, .04, rnd, S)
    # tall window on the side
    Wm = Matrix.Translation((X + .24, 0, 1.55)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
    o, i_ = arch_pts(1.18, 1.75, 1.0), arch_pts(.72, 1.42, .9)
    for k in range(len(o) - 1): prism(bm, [i_[k], i_[k + 1], o[k + 1], o[k]], -.12, .12, T, rnd.random(), .03, .015, rnd, Wm)
    prism(bm, i_, -.10, -.06, GL, .5, 0, 0, rnd, Wm); tube(bm, [Wm @ Vector((0, 0, .02)), Wm @ Vector((0, 1.4, .02))], .035, 6, IR); tube(bm, [Wm @ Vector((-.36, .75, .02)), Wm @ Vector((.36, .75, .02))], .03, 6, IR)
    block(bm, (.44, 1.4, .16), (X + .26, 0, 1.48), None, .03, rnd, T)
    o = mesh_obj('crypt%d' % seed, bm, [MATS[k] for k in ('stone', 'trim', 'slate', glow, 'iron', 'dark', 'gold')]); return o
def lamp():
    bm = bmesh.new(); I, GL, GO, ST = 0, 1, 2, 3; rnd = random.Random(3)
    block(bm, (.62, .62, .34), (0, 0, .17), None, .04, rnd, ST); lathe(bm, [(.24, 0), (.26, .10), (.15, .20), (.10, .55), (.13, .62), (.075, .72), (.065, 2.7), (.11, 2.78), (.06, 2.9)], (0, 0, .32), 10, I)
    path = [(0, 0, 3.1)] + [(.55 - .55 * math.cos(a), 0, 3.55 + .55 * math.sin(a)) for a in [k / 9 * math.pi * .92 for k in range(10)]]; tube(bm, path, [.06 - .003 * k for k in range(len(path))], 8, I)
    tube(bm, [(.0, 0, 2.6), (.28, 0, 2.95), (.30, 0, 3.4), (.05, 0, 3.7)], [.03, .035, .03, .02], 6, I)
    x, z = 1.07, 2.42; tube(bm, [(x, 0, 3.62), (x, 0, 3.36)], .02, 5, I); lathe(bm, [(.03, .96), (.10, .90), (.32, .70), (.36, .64), (.30, .62)][::-1], (x, 0, z), 6, I); lathe(bm, [(.12, -.12), (.24, .0), (.26, .06), (.10, .06)], (x, 0, z), 6, I); lathe(bm, [(.17, .06), (.25, .60)], (x, 0, z), 6, GL)
    for k in range(6): a = k / 6 * math.tau; tube(bm, [(x + math.cos(a) * .20, math.sin(a) * .20, z + .05), (x + math.cos(a) * .285, math.sin(a) * .285, z + .63)], .022, 5, I)
    lathe(bm, [(.02, 0), (.06, .05), (.01, .16)], (x, 0, z + .95), 8, GO); lathe(bm, [(.01, -.16), (.05, -.06), (.02, 0)], (x, 0, z - .10), 8, GO)
    return mesh_obj('lamp', bm, [MATS['iron'], MATS['glow_a'], MATS['gold'], MATS['stone']])
def tree(seed, tall=7.5, leaves=2600, lean=(0, 0)):
    rnd = random.Random(seed); bm = bmesh.new(); tips = []
    def grow(p, d, r, n, depth):
        path, rad = [p.copy()], [r]
        for i in range(n):
            d = (d + Vector((rnd.uniform(-.42, .42), rnd.uniform(-.42, .42), rnd.uniform(-.12, .30) if depth else rnd.uniform(-.1, .2))) + Vector((lean[0], lean[1], 0)) * .05).normalized(); p = p + d * (tall * (.105 if not depth else .085)) * rnd.uniform(.8, 1.2); path.append(p.copy()); rad.append(r * (1 - .72 * (i + 1) / n))
            if depth < 3 and (i >= n // 3 if not depth else True) and rnd.random() < (.95 if not depth else .60):
                s = d.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized(); grow(p.copy(), (d * .45 + s * .95 + Vector((0, 0, .22))).normalized(), rad[-1] * .72, max(3, n - 2), depth + 1)
        tube(bm, path, rad, 9 if depth < 1 else 6, 0, .5 - depth * .1)
        if depth >= 1: tips.extend(path[-3:])
    for k in range(6): a = k / 6 * math.tau + rnd.uniform(-.4, .4); tube(bm, [(0, 0, .75), (math.cos(a) * .35, math.sin(a) * .35, .28), (math.cos(a) * .95, math.sin(a) * .95, .02), (math.cos(a + .3) * 1.5, math.sin(a + .3) * 1.5, -.12)], [.26, .20, .12, .04], 7, 0, .4)
    grow(Vector((0, 0, 0)), Vector((lean[0] * .3, lean[1] * .3, 1)), tall * .052, 8, 0)
    trunk = mesh_obj('tree%d' % seed, bm, MATS['bark']); bm = bmesh.new(); lay = tone(bm); top = max(t.z for t in tips); low = min(t.z for t in tips); puffs = [(t, rnd.uniform(.55, 1.15) * tall / 7.5) for t in tips if t.z > tall * .30]
    cen = sum((p for p, _ in puffs), Vector()) / max(1, len(puffs)); norms = []
    for i in range(leaves):
        c, R = rnd.choice(puffs); v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) * .62)).normalized(); p = c + Vector((v.x, v.y, v.z * .7)) * R * rnd.uniform(.62, 1.02); s = rnd.uniform(.10, .20) * tall / 7.5
        up = (v + (p - cen).normalized() * .7 + Vector((0, 0, .5))).normalized(); q = up.to_track_quat('Z', 'Y').to_matrix() @ Euler((rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), rnd.uniform(0, 6.3))).to_matrix()
        sh = [(-1.25, 0, 0), (-.35, -.52, .10), (.55, -.40, .10), (1.35, 0, -.1), (.55, .40, .10), (-.35, .52, .10)]; f = bm.faces.new([bm.verts.new(p + q @ Vector(w) * s) for w in sh])
        k = max(0, min(1, .10 + .40 * (v.z * .5 + .5) + .34 * (p.z - low) / max(.1, top - low) + rnd.uniform(-.13, .16) + (.12 if (p - cen).length > 1.6 else -.05)))
        for l in f.loops: l[lay] = (k, k, 0, 1)
        f.smooth = True; norms += [up] * 6
    crown = mesh_obj('crown%d' % seed, bm, MATS['leaf']); crown.data.normals_split_custom_set([tuple(n) for n in norms]) ; return trunk, crown
def tuft(seed, n=16, h=.62, spread=.34):
    rnd = random.Random(seed); bm = bmesh.new(); lay = tone(bm)
    for i in range(n):
        a = rnd.uniform(0, math.tau); r = rnd.uniform(0, spread) ; b = Vector((math.cos(a) * r, math.sin(a) * r, 0)); out = Vector((math.cos(a + rnd.uniform(-.5, .5)), math.sin(a + rnd.uniform(-.5, .5)), 0)); H = h * rnd.uniform(.55, 1.15); w = rnd.uniform(.020, .038); side = out.cross(Vector((0, 0, 1))); bend = rnd.uniform(.25, .75); rows = []
        for k in range(5): f = k / 4; c = b + out * bend * H * f * f + Vector((0, 0, H * (f - .22 * f * f * bend * 1.4))); rows.append((bm.verts.new(c - side * w * (1 - f) ** .7), bm.verts.new(c + side * w * (1 - f) ** .7 + side * .001), f))
        for (a0, a1, f0), (b0, b1, f1) in zip(rows, rows[1:]):
            f = bm.faces.new((a0, a1, b1, b0)); f.smooth = True
            for l, k in zip(f.loops, (f0, f0, f1, f1)): l[lay] = (k, k, 0, 1)
    return mesh_obj('tuft%d' % seed, bm, MATS['grass'])
def lily(seed):
    rnd = random.Random(seed); bm = bmesh.new(); lay = tone(bm)
    for s in range(rnd.randint(3, 5)):
        x, y = rnd.uniform(-.28, .28), rnd.uniform(-.28, .28); H = rnd.uniform(.55, .85); c = Vector((x * 1.35, y * 1.35, H)); tube(bm, [(x, y, 0), (x * 1.1, y * 1.1, H * .5), c], [.016, .013, .012], 5, 0, .22)
        for k in range(7):
            a = k / 7 * math.tau + rnd.uniform(-.2, .2); o = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-o.y, o.x, 0)); rows = []
            for i in range(6): f = i / 5; p = c + o * (.02 + .20 * math.sin(f * 2.2)) + Vector((0, 0, .16 * f - .02 + (.10 if f > .7 else 0) * (f - .7) * 3)); w = .026 * math.sin(math.pi * (.12 + .85 * f)); rows.append((bm.verts.new(p - sd * w), bm.verts.new(p + sd * w), f))
            for (a0, a1, f0), (b0, b1, f1) in zip(rows, rows[1:]):
                f = bm.faces.new((a0, a1, b1, b0))
                for l, q in zip(f.loops, (f0, f0, f1, f1)): l[lay] = (.45 + .55 * q,) * 2 + (0, 1)
            tube(bm, [c, c + o * .16 + Vector((0, 0, .14)), c + o * .30 + Vector((0, 0, .30))], [.005, .004, .003], 4, 0, .95)
    return mesh_obj('lily%d' % seed, bm, MATS['lily'])
def grave(kind, seed):
    rnd = random.Random(seed); bm = bmesh.new(); block(bm, (.95, .46, .22), (0, 0, .10), None, .05, rnd, 0); R = Matrix.Translation((0, .10, .18)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    if kind == 0: prism(bm, arch_pts(.72, 1.15, .62), 0, .20, 1, rnd.random(), .035, .03, rnd, R); prism(bm, [(x, y + .16) for x, y in arch_pts(.44, .74, .40)], .17, .225, 0, .1, .02, .01, rnd, R)
    elif kind == 1:
        block(bm, (.24, .22, 1.25), (0, 0, .80), None, .04, rnd, 1); block(bm, (.86, .20, .22), (0, 0, 1.02), None, .04, rnd, 1); tube(bm, [(math.cos(a) * .27, 0, 1.02 + math.sin(a) * .27) for a in [k / 14 * math.tau for k in range(15)]], .05, 6, 1, .6, False)
    else: block(bm, (.60, .60, .40), (0, 0, .40), None, .04, rnd, 0); block(bm, (.44, .44, 1.45), (0, 0, 1.30), None, .03, rnd, 1, taper=.35); block(bm, (.30, .30, .26), (0, 0, 2.12), None, .02, rnd, 1, taper=.95)
    return mesh_obj('grave%d%d' % (kind, seed), bm, [MATS['stone'], MATS['trim']])
def anchor(seed=5):
    rnd = random.Random(seed); bm = bmesh.new(); tube(bm, [(0, 0, .2), (0, 0, 3.6)], [.20, .15], 8, 0, .5); block(bm, (2.1, .24, .24), (0, 0, 3.0), None, .03, rnd, 0)
    arc = [(math.sin(a) * 1.55, 0, 1.55 - math.cos(a) * 1.45) for a in [(-1 + k / 10) * 1.12 + 0 for k in range(21)]]; tube(bm, arc, [.10 + .13 * (1 - abs(k / 10 - 1)) for k in range(21)], 8, 0, .4)
    for s in (-1, 1): M = Matrix.Translation((s * 1.40, 0, .92)) @ Matrix.Rotation(-s * .55, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X'); prism(bm, [(-.34, -.1), (.34, -.1), (.0, .62)], -.09, .09, 0, .6, .03, .02, rnd, M)
    tube(bm, [(math.cos(a) * .30, 0, 3.92 + math.sin(a) * .30) for a in [k / 12 * math.tau for k in range(13)]], .07, 6, 0, .7, False)
    p = Vector((.3, 0, 3.9)); chain = [(.45, -.1, 3.4), (.6, -.3, 2.4), (.8, -.5, 1.2), (1.1, -.8, .35), (1.7, -1.2, .10), (2.5, -1.3, .08), (3.2, -1.0, .08), (3.8, -1.2, .08)]
    q = [Vector(c) for c in chain]; pts = []
    for a, b in zip(q, q[1:]):
        n = max(1, int((b - a).length / .26)); pts += [(a.lerp(b, k / n), (b - a).normalized()) for k in range(n)]
    for i, (c, d) in enumerate(pts):
        s = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); u = s.cross(d); s = s if i % 2 else u
        tube(bm, [c + d * math.cos(a) * .20 + s * math.sin(a) * .105 for a in [k / 10 * math.tau for k in range(11)]], .038, 5, 0, .45, False)
    return mesh_obj('anchor', bm, painted('rust', '160c16', '3c2430', '7a4436', 'e0a070', stroke=6, rough=.6, metal=.2, grown=('10302f', '2f5a45'), grown_k=.2))
def plaza(seed=2):
    rnd = random.Random(seed); bm = bmesh.new(); rings = [0, .95, 2.2, 3.6, 5.05, 5.75, 7.5, 9.4, 11.4, 13.5, 15.6]
    for i, (r0, r1) in enumerate(zip(rings, rings[1:])):
        n = 8 if i == 0 else max(8, round((r0 + r1) * math.pi / (1.9 if i != 4 else 2.4))); a = rnd.uniform(0, 1); step = math.tau / n
        for k in range(n):
            da = step * rnd.uniform(.86, 1.14); g0, g1 = .035 / max(.3, r0), .035 / r1; 
            if i >= 8 and rnd.random() < .10 + .08 * (i - 8): a += step; continue
            m = max(2, int(da * r1 / .5)); arc = [a + (step) * q / m for q in range(m + 1)]
            pts = [(math.cos(t) * (r1 - .035), math.sin(t) * (r1 - .035)) for t in [arc[0] + g1] + arc[1:-1] + [arc[-1] - g1]] + ([(math.cos(t) * (r0 + .035), math.sin(t) * (r0 + .035)) for t in ([arc[0] + g0] + arc[1:-1] + [arc[-1] - g0])[::-1]] if i else [(0, 0)])
            c = Vector((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts), 0)); top = rnd.uniform(-.02, .035) + (.05 if i == 4 else 0) - (.03 * max(0, i - 7) * rnd.random())
            M = Matrix.Translation(c) @ Euler((rnd.uniform(-.012, .012) * (1 + i * .15), rnd.uniform(-.012, .012) * (1 + i * .15), 0)).to_matrix().to_4x4() @ Matrix.Translation(-c); dark = i in (3, 4, 7); prism(bm, pts, -.40, top, 1 if dark else 0, rnd.random(), .05, .022, rnd, M); a += step
    # brass let into the stone: a ring of marks, and the eight winds
    z = .075
    for r, w in ((5.18, .07), (5.62, .07), (2.28, .05)): lathe_ring(bm, r, w, z, 2)
    for k in range(32): a = k / 32 * math.tau; bar(bm, a, 5.26, 5.54 if k % 4 else 5.60, .035 if k % 4 else .075, z, 2)
    for k in range(8):
        a = k / 8 * math.tau; L_ = 5.0 if k % 2 == 0 else 3.5; w = .50 if k % 2 == 0 else .34; b = 1.05 if k % 2 == 0 else .95
        for s in (-1, 1): R = Matrix.Rotation(a, 4, 'Z'); pts = [(.0, 0), (b, s * w), (L_, 0)]; prism(bm, pts if s < 0 else pts[::-1], .03, z + (.012 if s > 0 else 0), 2 if s > 0 else 3, .8 if s > 0 else .2, .012, 0, rnd, R)
    lathe(bm, [(.62, .02), (.62, z + .03), (.50, z + .05), (.44, z + .03), (.0, z + .03)], (0, 0, 0), 32, 2, .9)
    return mesh_obj('plaza', bm, [MATS['pave'], MATS['pave_d'], MATS['gold'], painted('bronze', '241026', '4a2030', '7c3c30', 'd89060', stroke=6, rough=.4, metal=.4)])
def lathe_ring(bm, r, w, z, slot, n=96):
    lay = tone(bm); v = [[bm.verts.new((math.cos(k / n * math.tau) * q, math.sin(k / n * math.tau) * q, zz)) for k in range(n)] for q, zz in ((r - w, z - .03), (r - w * .6, z), (r + w * .6, z), (r + w, z - .03))]
    for a, b in zip(v, v[1:]):
        for k in range(n):
            f = bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n])); f.material_index = slot; f.smooth = True
            for l in f.loops: l[lay] = (.7, .7, 0, 1)
def bar(bm, a, r0, r1, w, z, slot): prism(bm, [(r0, -w), (r1, -w * .6), (r1, w * .6), (r0, w)], z - .05, z, slot, .7, .012, 0, random, Matrix.Rotation(a, 4, 'Z'))
