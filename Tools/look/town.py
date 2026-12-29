"""The bigger buildings: a broken chapel, a roofless cottage, a beacon tower. Same footprints as the rules (LtData.h)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, noise
from kit import *; from art import *
R = Matrix.Rotation; T_ = Matrix.Translation
S, T, SL, GL, IR, DK, GO, WO, PV = range(9); SLOTS = ('stone', 'trim', 'slate', 'glow_a', 'iron', 'dark', 'gold', 'wood', 'pave_d')
def slots(glow='glow_a'): return [MATS[k if k != 'glow_a' else glow] for k in SLOTS]
def window(bm, M, w, h, sp, rnd, lit=True, deep=.12, sill=True):
    """A pointed window: carved frame, glass with a glow behind, iron bars. M carries its flat plane onto the wall."""
    o, i = arch_pts(w + .46, h + .33, sp + .06), arch_pts(w, h, sp - .04)
    for k in range(len(o) - 1): prism(bm, [i[k], i[k + 1], o[k + 1], o[k]], -deep, .13, T, rnd.random(), .03, .015, rnd, M)
    if lit: prism(bm, i, -.10, -.06, GL, .5, 0, 0, rnd, M)
    else: prism(bm, i, -.20, -.16, DK, .5, 0, 0, rnd, M)
    tube(bm, [M @ Vector((0, 0, .0)), M @ Vector((0, h - .04, .0))], .034, 6, IR); n = max(1, round(h / .75))
    for q in range(1, n + 1): y = q * h * .82 / (n + .6); tube(bm, [M @ Vector((-w / 2, y, .0)), M @ Vector((w / 2, y, .0))], .028, 6, IR)
    if sill: block(bm, (w + .62, .16, .40), M @ Vector((0, -.07, .06)), M.to_3x3(), .03, rnd, T)
def side(x, y, z, out): # the plane of a wall whose outside faces `out` (0 +x, 1 +y, 2 -x, 3 -y)
    return T_((x, y, z)) @ R(out * math.pi / 2 + math.pi / 2, 4, 'Z') @ R(math.pi / 2, 4, 'X')
def roof(bm, x0, x1, hy, ez, ridge, rnd, rows=9, holes=lambda x, f, s: False, rag=.6, wide=(.34, .52), cap=True):
    """Two slopes of slate on rafters, from x0 to x1, with a torn edge at x1 and whatever `holes` says is gone."""
    a = math.atan2(ridge - ez, hy); L_ = math.hypot(ridge - ez, hy) + .12
    for sy in (-1, 1):
        n = max(2, round((x1 - x0) / .75))
        for k in range(n + 2): 
            x = x0 + .15 + k * (x1 - x0) / n; l = L_ * (1 if x < x1 else rnd.uniform(.35, .9)); c = (1 - .5 * l / L_); block(bm, (.14, l, .16), (x, sy * hy * c, ez + (ridge - ez) * (1 - c) - .02), R(-sy * a, 3, 'X'), .02, rnd, WO)
        for r in range(rows):
            f = (r + .5) / rows; x = x0 - (.22 if r % 2 else 0); end = x1 + rag * (noise.noise(Vector((r * .9, sy * 3, x1))) * 1.6)
            while x < end:
                w = rnd.uniform(*wide); 
                if not holes(x + w / 2, f, sy) and rnd.random() > .035: block(bm, (w - .02, L_ / rows * 1.45, .06), (max(x0 + .1, x + w / 2), sy * hy * (1 - f), ez + (ridge - ez) * f + .16 + rnd.uniform(0, .03)), Euler((-sy * (a - .09) + rnd.uniform(-.05, .05), rnd.uniform(-.03, .03), rnd.uniform(-.06, .06))).to_matrix(), .015, rnd, SL)
                x += w
    if cap:
        n = max(2, round((x1 - x0) / .5))
        for k in range(n): block(bm, (.46, .30, .20), (x0 + .25 + k * (x1 - x0 - .2) / n, 0, ridge + .20), None, .03, rnd, T)
def gable(bm, x, hy, ez, ridge, rnd, skip=lambda y, z: False, thick=.46, coping=True):
    z = ez
    while z < ridge - .15:
        half = hy * (1 - (z + .2 - ez) / (ridge - ez)); n = max(1, round(half * 2 / .85))
        for k in range(n):
            y = -half + (k + .5) * 2 * half / n
            if not skip(y, z + .2): block(bm, (thick, 2 * half / n - .03, .41), (x, y, z + .2), None, .035, rnd, S)
        z += .43
    if coping:
        n = round(math.hypot(ridge - ez, hy) / .5); a = math.atan2(ridge - ez, hy)
        for sy in (-1, 1):
            for k in range(n): f = (k + .5) / n; block(bm, (.70, math.hypot(ridge - ez, hy) / n - .02, .20), (x, sy * hy * (1 - f), ez + .22 + (ridge - ez) * f), R(-sy * a, 3, 'X'), .03, rnd, T)
def foot(bm, X, Y, rnd, e=.30, h=.30, gap=None):
    for s in (-1, 1):
        n = round(2 * X / 1.1)
        for k in range(n): block(bm, ((2 * X + 2 * e) / n - .04, .60, h), (-X - e + (k + .5) * (2 * X + 2 * e) / n, s * (Y + e - .28), h / 2 - .06), None, .06, rnd, S)
        n = round(2 * Y / 1.1)
        for k in range(n): block(bm, (.60, (2 * Y + 2 * e - .8) / n - .04, h), (s * (X + e - .28), -Y - e + .4 + (k + .5) * (2 * Y + 2 * e - .8) / n, h / 2 - .06), None, .06, rnd, S)
def floor_(bm, x0, x1, y0, y1, rnd, z=.02):
    x = x0
    while x < x1 - .1:
        w = min(rnd.uniform(.8, 1.1), x1 - x); y = y0
        while y < y1 - .1:
            l = min(rnd.uniform(.8, 1.4), y1 - y)
            if rnd.random() > .10: block(bm, (w - .04, l - .04, .14), (x + w / 2, y + l / 2, z + rnd.uniform(-.03, .03)), Euler((rnd.uniform(-.02, .02), rnd.uniform(-.02, .02), 0)).to_matrix(), .025, rnd, PV)
            y += l
        x += w
def rubble(bm, at, n, r, rnd, h=.6):
    for i in range(n): a, q = rnd.uniform(0, 6.28), r * rnd.random() ** .6; s = rnd.uniform(.22, .55); block(bm, (s * 1.3, s, s * .8), (at[0] + math.cos(a) * q, at[1] + math.sin(a) * q, .12 + h * (1 - q / r) * rnd.random()), Euler((rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), rnd.uniform(0, 3))).to_matrix(), .05, rnd, S)
def beam(bm, a, b, w, rnd): a, b = Vector(a), Vector(b); d = b - a; block(bm, (d.length, w, w * 1.15), (a + b) / 2, d.to_track_quat('X', 'Z').to_matrix(), .03, rnd, WO)
def torn(X, lo, hi, x0, seed): # how high a wall still stands, x along it
    return lambda x: hi if x < x0 else max(lo, hi - (hi - lo) * ((x - x0) / (X - x0)) ** .55 * 1.05 + .7 * noise.noise(Vector((x * .8, seed, 0))))
def chapel(seed=1):
    rnd = random.Random(seed * 13); bm = bmesh.new(); X, Y = 5.32, 3.32; ez = 4.6; ridge = 8.1; cut = .6; foot(bm, X, Y, rnd); floor_(bm, -X + .3, X - .3, -Y + .3, Y - .3, rnd)
    wins = [-3.9, -2.0, -.1, 1.9, 3.7]; up = torn(X, 1.2, ez, cut + .5, seed)
    for s in (-1, 1):
        sk = lambda u, z: any(abs((u - X) - w) < .62 and 1.25 < z < 3.75 for w in wins) or z > up(u - X)
        wall(bm, (-X, s * Y), (X, s * Y), .2, ez, .54, rnd, skip=sk)
        for i, w in enumerate(wins):
            if up(w) > 3.9: window(bm, side(w, s * (Y + .26), 1.45, 1 if s > 0 else 3), .74, 2.15, 1.45, rnd, w < 1)
        for x in (-4.9, -2.95, -1.05, .9, 2.8, 4.9):
            h = up(x) - .7
            for k, (w, l) in enumerate(((.74, .96), (.68, .82), (.62, .66))):
                zz = .2 + k * 1.15
                if zz + .6 < h: block(bm, (w, l, 1.1), (x, s * (Y + l * .42), zz + .55), None, .05, rnd, S); block(bm, (w + .1, l + .08, .16), (x, s * (Y + l * .42), zz + 1.12), R(-s * .30, 3, 'X'), .03, rnd, T)
    # ends: a door and round window under the steeple, a broken stump at the far side
    dr = lambda u, z: abs(u - Y) < .95 and z < 2.9
    wall(bm, (-X, -Y), (-X, Y), .2, ez, .56, rnd, skip=dr); gable(bm, -X, Y + .24, ez, ridge, rnd, lambda y, z: abs(y) < .62 and 4.7 < z < 6.0)
    e2 = torn(Y * 2, .9, 2.7, 1.2, seed + 5); wall(bm, (X, -Y), (X, Y), .2, 3.2, .56, rnd, skip=lambda u, z: z > e2(u))
    F = side(-X - .28, 0, .15, 2); o, i_ = arch_pts(2.25, 3.35, 1.75), arch_pts(1.45, 2.75, 1.6)
    for k in range(len(o) - 1): prism(bm, [i_[k], i_[k + 1], o[k + 1], o[k]], -.15, .36, T, rnd.random(), .035, .02, rnd, F)
    prism(bm, i_, -.42, -.30, WO, .3, .02, .01, rnd, F); [tube(bm, [F @ Vector((x, .1, -.26)), F @ Vector((x, 2.0 + (.5 if abs(x) < .3 else 0), -.26))], .03, 6, IR) for x in (-.45, -.15, .15, .45)]
    for i in range(3): block(bm, (.45, 2.7 - i * .0, .16), (-X - .75 - i * .40, 0, .34 - i * .14), None, .04, rnd, S)
    c = Vector((-X - .26, 0, 5.35)); ring = [c + Vector((0, math.cos(a) * .52, math.sin(a) * .52)) for a in [k / 16 * math.tau for k in range(17)]]; tube(bm, ring, .10, 7, T, .8, False); Wm = side(-X - .20, 0, 5.35, 2); prism(bm, [(math.cos(k / 16 * math.tau) * .5, math.sin(k / 16 * math.tau) * .5) for k in range(16)], -.03, .0, GL, .5, 0, 0, rnd, Wm)
    for k in range(4): a = k / 4 * math.pi; tube(bm, [Wm @ Vector((math.cos(a) * .5, math.sin(a) * .5, .05)), Wm @ Vector((-math.cos(a) * .5, -math.sin(a) * .5, .05))], .032, 5, IR)
    roof(bm, -X + .25, cut, Y + .36, ez, ridge, rnd, 13, lambda x, f, s: noise.noise(Vector((x * .55, f * 2.6 + s * 7, seed))) > .30, .9, (.38, .60))
    # steeple astride the ridge
    tx = -3.6; b = .98
    for z, h in ((7.0, .5), (7.5, .5), (8.0, .5), (8.5, .4)):
        for sx in (-1, 1):
            for sy in (-1, 1): block(bm, (b - .03, b - .03, h - .03), (tx + sx * b / 2, sy * b / 2, z + h / 2), None, .04, rnd, S)
    block(bm, (2.34, 2.34, .20), (tx, 0, 8.98), None, .03, rnd, T)
    for sx in (-1, 1):
        for sy in (-1, 1): block(bm, (.40, .40, 1.25), (tx + sx * .84, sy * .84, 9.68), None, .03, rnd, T); block(bm, (.34, .34, .8), (tx + sx * .98, sy * .98, 11.0), None, .02, rnd, T, taper=.86)
    lathe(bm, [(.40, 0), (.42, .10), (.30, .30), (.24, .62), (.10, .74)], (tx, 0, 9.28), 12, GO, .4); tube(bm, [(tx, -.9, 10.1), (tx, .9, 10.1)], .06, 6, WO); lathe(bm, [(.1, 0), (.1, .16)], (tx, 0, 9.12), 8, GL)
    block(bm, (2.44, 2.44, .20), (tx, 0, 10.40), None, .03, rnd, T); rows = 9; sh = 2.9
    for k in range(4):
        for r in range(rows):
            f = r / rows; w = 1.16 * (1 - f) + .05; a = math.atan2(sh, 1.16); n = max(1, round(w * 2 / .40))
            for j in range(n):
                if rnd.random() < .05: continue
                p = R(k * math.pi / 2, 4, 'Z') @ Vector(((j + .5) * 2 * w / n - w, -w, 10.52 + sh * f + .16)); block(bm, (2 * w / n - .015, sh / rows * 1.5, .055), Vector((tx, 0, 0)) + p, (R(k * math.pi / 2, 4, 'Z') @ R(a - .08, 4, 'X')).to_3x3(), .012, rnd, SL)
    lathe(bm, [(.05, 0), (.16, .10), (.05, .24), (.03, .9)], (tx, 0, 13.35), 8, GO); 
    for q in (-1, 1): tube(bm, [(tx, 0, 14.0), (tx, q * .26, 14.1), (tx, q * .32, 14.45)], [.05, .045, .015], 6, GO)
    # what the roof left behind
    for i in range(5): x = 1.2 + i * .9; beam(bm, (x, -Y + .4, rnd.uniform(.2, 3.2)), (x + rnd.uniform(-1.2, 1.4), rnd.uniform(-.5, 2.6), rnd.uniform(.15, .6)), .17, rnd)
    for i in range(4): block(bm, (.42, 2.0, .10), (1.6 + i * .95, -.9 if i % 2 else 1.0, .52), R(rnd.uniform(-.2, .2), 3, 'Z'), .02, rnd, WO); block(bm, (.10, 2.0, .50), (1.8 + i * .95, -.9 if i % 2 else 1.0, .70), R(rnd.uniform(-.2, .2), 3, 'Z'), .02, rnd, WO)
    rubble(bm, (4.3, 2.0), 16, 1.3, rnd); rubble(bm, (4.6, -2.2), 13, 1.0, rnd); return mesh_obj('chapel_%d' % (seed - 1), bm, slots())
def house(seed=1):
    rnd = random.Random(seed * 29); bm = bmesh.new(); X, Y = 3.22, 2.52; ez = 2.85; ridge = 5.0; cut = -.1; foot(bm, X, Y, rnd, .28, .26); floor_(bm, -X + .3, X - .3, -Y + .3, Y - .3, rnd); up = torn(X, 1.0, ez, cut + .3, seed * 3)
    for s in (-1, 1):
        door = s < 0; dx = 1.0 if seed == 1 else -1.3; sk = lambda u, z: (abs(u - X + 1.9) < .44 and 1.0 < z < 2.35 and not (door and dx < 0)) or (door and abs(u - X - dx) < .62 and z < 2.15) or z > up(u - X)
        wall(bm, (-X, s * Y), (X, s * Y), .15, ez, .48, rnd, skip=sk)
        if not (door and dx < 0): window(bm, side(-1.9, s * (Y + .24), 1.15, 1 if s > 0 else 3), .56, 1.12, .72, rnd)
    F = side(dx, -Y - .26, .1, 3); o, i_ = arch_pts(1.55, 2.45, 1.35), arch_pts(.98, 2.02, 1.25)
    for k in range(len(o) - 1): prism(bm, [i_[k], i_[k + 1], o[k + 1], o[k]], -.15, .24, T, rnd.random(), .035, .02, rnd, F)
    if dx < 0: prism(bm, i_, -.30, -.18, WO, .3, .02, .01, rnd, F)
    block(bm, (1.6, .5, .18), (dx, -Y - .62, .10), None, .04, rnd, S); block(bm, (1.35, .5, .16), (dx, -Y - .40, .24), None, .04, rnd, S)
    wall(bm, (-X, -Y), (-X, Y), .15, ez, .50, rnd, skip=lambda u, z: abs(u - Y) < .46 and 1.0 < z < 2.35); window(bm, side(-X - .25, 0, 1.12, 2), .60, 1.15, .75, rnd); gable(bm, -X, Y + .22, ez, ridge, rnd)
    e2 = torn(Y * 2, .8, 2.3, .8, seed + 9); wall(bm, (X, -Y), (X, Y), .15, 2.6, .50, rnd, skip=lambda u, z: z > e2(u))
    roof(bm, -X + .22, cut, Y + .34, ez, ridge, rnd, 9, lambda x, f, s: noise.noise(Vector((x * .6, f * 2.2 + s * 5, seed * 4))) > .34, .7)
    for z, w in ((0, 1.02), (.5, .98), (1., .94), (1.5, .92), (2., .92)): block(bm, (w, w * .86, .48), (-2.2, .55, 3.75 + z * .92), R(.03 * z, 3, 'Z'), .05, rnd, S)
    block(bm, (1.16, 1.0, .18), (-2.2, .55, 5.98), None, .04, rnd, T); [lathe(bm, [(.17, 0), (.20, .08), (.14, .16), (.16, .46)], (-2.2 + q * .24, .55, 6.04), 8, T) for q in (-1, 1)]
    for i in range(4): x = .4 + i * .7; beam(bm, (x, Y - .4, rnd.uniform(.3, 2.4)), (x + rnd.uniform(-.9, 1.1), rnd.uniform(-2, .3), rnd.uniform(.12, .5)), .15, rnd)
    rubble(bm, (2.4, 1.5), 12, .9, rnd); rubble(bm, (2.6, -1.4), 10, .8, rnd); return mesh_obj('house_%d' % (seed - 1), bm, slots())
def tower(kind=0):
    rnd = random.Random(kind * 7 + 3); bm = bmesh.new(); H = 8.2 if kind == 0 else 6.6; r0 = 2.62; z = -.05; i = 0; dw = -math.pi / 4
    while z < H:
        h = rnd.uniform(.40, .54); flare = .34 * max(0, 1 - z / .9) ** 1.5; r = r0 - .20 - .13 * z / 8 + flare; n = round(math.tau * r / .82); off = i % 2 * .5; band = kind == 0 and 3.7 < z < 4.15
        for k in range(n):
            a = (k + off + rnd.uniform(-.05, .05)) / n * math.tau; dd = abs((a - dw + math.pi) % math.tau - math.pi); hh = H if kind == 0 else 3.6 + 2.9 * (.5 + .5 * math.sin(a * 1.0 + 2.2)) + .8 * noise.noise(Vector((a * 1.4, 0, 3)))
            if (dd < .34 and z < 2.1) or z > hh or any(abs((a - w + math.pi) % math.tau - math.pi) < .17 and wz < z + h / 2 < wz + 1.15 for w, wz in ((dw + 1.35, 4.5), (dw - 1.3, 2.7), (dw, 5.4))): continue
            block(bm, (.56, math.tau * r / n - .04, h - .035), (math.cos(a) * r, math.sin(a) * r, z + h / 2), R(a, 3, 'Z'), .045, rnd, T if band else S)
        z += h; i += 1
    lathe(bm, [(r0 - .52, 0), (r0 - .60, H - (.2 if kind == 0 else 3.2))], (0, 0, 0), 28, DK)
    F = T_((math.cos(dw) * (r0 + .02), math.sin(dw) * (r0 + .02), .05)) @ R(dw + math.pi / 2, 4, 'Z') @ R(math.pi / 2, 4, 'X'); o, i_ = arch_pts(1.75, 2.75, 1.45), arch_pts(1.10, 2.2, 1.3)
    for k in range(len(o) - 1): prism(bm, [i_[k], i_[k + 1], o[k + 1], o[k]], -.3, .26, T, rnd.random(), .035, .02, rnd, F)
    prism(bm, i_, -.34, -.24, WO, .3, .02, .01, rnd, F); [tube(bm, [F @ Vector((x, .1, -.20)), F @ Vector((x, 1.7, -.20))], .03, 6, IR) for x in (-.33, 0, .33)]; block(bm, (1.7, .5, .16), F @ Vector((0, 0, .5)), R(dw + math.pi / 2, 3, 'Z'), .04, rnd, S)
    for w, wz in ((dw + 1.35, 4.5), (dw - 1.3, 2.7), (dw, 5.4)):
        if kind == 0 or wz < 4: window(bm, T_((math.cos(w) * (r0 - .10), math.sin(w) * (r0 - .10), wz + .1)) @ R(w + math.pi / 2, 4, 'Z') @ R(math.pi / 2, 4, 'X'), .44, 1.0, .62, rnd, True, .16)
    if kind == 0:
        n = 14
        for k in range(n): a = (k + .5) / n * math.tau; block(bm, (.55, .42, .55), (math.cos(a) * (r0 + .02), math.sin(a) * (r0 + .02), H - .25), R(a, 3, 'Z'), .04, rnd, T, taper=-.35)
        n = 16
        for k in range(n):
            a = k / n * math.tau; block(bm, (.80, math.tau * (r0 + .15) / n - .03, .30), (math.cos(a) * (r0 + .06), math.sin(a) * (r0 + .06), H + .18), R(a, 3, 'Z'), .03, rnd, T)
            if k % 2: block(bm, (.46, math.tau * (r0 + .15) / n * 1.05, .80), (math.cos(a) * (r0 + .20), math.sin(a) * (r0 + .20), H + .72), R(a, 3, 'Z'), .05, rnd, S); block(bm, (.56, math.tau * (r0 + .15) / n * 1.12, .14), (math.cos(a) * (r0 + .20), math.sin(a) * (r0 + .20), H + 1.17), R(a, 3, 'Z'), .03, rnd, T)
        lathe(bm, [(0, .0), (r0 - .1, .0), (r0 - .1, .18), (0, .18)], (0, 0, H - .05), 28, PV, .4); lathe(bm, [(.30, 0), (.34, .1), (.14, .26), (.12, .66), (.62, .98), (.95, 1.40), (.98, 1.48), (.86, 1.46)], (0, 0, H + .1), 14, IR, .5)
        for k in range(8): a = k / 8 * math.tau; tube(bm, [(math.cos(a) * .9, math.sin(a) * .9, H + 1.5), (math.cos(a) * 1.08, math.sin(a) * 1.08, H + 1.78), (math.cos(a) * 1.0, math.sin(a) * 1.0, H + 2.0)], [.05, .045, .012], 6, IR)
        for k in range(26): a, q = rnd.uniform(0, 6.28), .8 * rnd.random() ** .5; block(bm, (rnd.uniform(.2, .34),) * 3, (math.cos(a) * q, math.sin(a) * q, H + 1.45 + .28 * (1 - q)), Euler((rnd.uniform(0, 3), rnd.uniform(0, 3), 0)).to_matrix(), .05, rnd, GL if rnd.random() < .6 else DK)
    else:
        for k in range(5): a = .4 + k * .5; beam(bm, (-2.0 * math.cos(a), -2.0 * math.sin(a), 3.4 + k * .35), (1.9 * math.cos(a + .5), 1.9 * math.sin(a + .5), 3.2 + k * .2), .17, rnd)
        rubble(bm, (math.cos(1.0) * 3.0, math.sin(1.0) * 3.0), 13, .9, rnd)
    return mesh_obj('tower_%d' % kind, bm, slots())
