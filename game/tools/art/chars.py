# Dresses the four fighters. python chars.py CACHE OUT [name...]
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skin import *
from motion import Mover
CA, OUT, WANT = sys.argv[1], sys.argv[2], sys.argv[3:]
V3 = lambda *a: np.array(a, float); PI = math.pi
def base(b): k = Skin(f'{CA}/body_{b}.npz'); k.Pv = k.jp('Pelvis'); k.nk = k.jp('Neck'); k.hd = k.jp('Head'); return k
def wield(k, d='R', out=.085, palm=.028): # a joint in the fist: Z up the shaft on the thumb side, X the way the knuckles face
    h, a, b = k.jp(f'{d} Hand'), k.jp(f'{d} Finger2') - k.jp(f'{d} Hand'), k.jp(f'{d} Finger1') - k.jp(f'{d} Finger4'); F = Mover.frame(a, b); th = k.jp(f'{d} Finger02') - h; c = F[:, 2] * (1 if th @ F[:, 2] > 0 else -1); M = np.stack([F[:, 0], np.cross(F[:, 1], F[:, 0]), F[:, 1]], 1); p = h + F[:, 0] * out + c * palm
    k.joint('weapon' if d == 'R' else 'offhand', f'{d} Hand', p, M); return M, p
def skirt(k, mat, z0, z1, rx, ry, flare, cols=10, segs=4, cut=None, folds=9, amp=.016, name='skirt', c=None, arc=(0, 1), parent='Pelvis', rim=None, tint=0, thick=.006, lean=0.0, inner=None, scale=2.4, res=1, back=0.0):
    """Cloth hung round the hips (or, with an arc, a cape from the shoulders). Arc 0..1 runs right round from the back."""
    c = np.array(c if c is not None else [0, k.Pv[1] + .01]); H = z0 - z1; o = R.random() * 9
    def pt(u, v, fold=True):
        a = (arc[0] + (arc[1] - arc[0]) * u) * 2 * PI + PI / 2; e = 1 + 0 * a; w = v ** .8; f = amp * (v * 1.2 + .12) * (np.cos(a * folds + noise(np.stack([u * 5, v * 2, v * 0], -1), 1, o) * 2.5) + .4 * np.cos(a * folds * 2.3 + v * 3 + o)) if fold else 0
        x = np.cos(a) * (rx + flare * w + f); y = np.sin(a) * (ry + flare * w * 1.05 + f) + back * v ** 1.5; return np.stack([c[0] + x, c[1] + y, z0 - H * v + lean * np.sin(a)], -1)
    closed = arc[1] - arc[0] > .99; n = cols if closed else cols - 1; us = np.arange(cols) / n
    ids = []
    for i, u in enumerate(us):
        pr = parent; row = []
        for q in range(segs + 1): nm = f'{name}{i}_{q}'; row.append(k.joint(nm, pr, pt(np.array(u), np.array(q / segs), False))); pr = nm
        ids.append(row); k.chains.append(name)
    ids = np.array(ids); J = len(k.names); k.sheets = getattr(k, 'sheets', []); no = len(k.sheets); k.sheets.append(dict(name=name, kind=name.rstrip('0123456789'), cols=cols, rows=segs + 1, closed=int(closed), parent=parent)) # for core/cloth.gd
    def W(u, v):
        w = np.zeros((len(u), J)); x = u * n; i = np.minimum(np.floor(x).astype(int), n - 1 if not closed else n); fx = x - i; y = v * segs; q = np.minimum(np.floor(y).astype(int), segs); fy = y - q; r = np.arange(len(u))
        for a, wa in ((i % cols, 1 - fx), ((i + 1) % cols, fx)):
            for b, wb in ((np.maximum(q - 1, 0), 1 - fy), (np.minimum(q, segs - 1), fy)): np.add.at(w, (r, ids[a, b]), wa * wb)
        t = np.clip(1 - v * 7, 0, 1)[:, None]; e = np.zeros(J); e[k.j(parent)] = 1; return np.column_stack([w * (1 - t) + e * t, no * 32 + u * n, 1 + v * segs])
    k.grid(mat, pt, int((90 if closed else 60) * res), int(30 * res), W=W, cut=cut, closed=closed, rim=rim, thick=thick, tint=tint, inner=inner, scale=scale, wear=.15); return pt
def ragged(depth=.12, f=9, o=0.0, slit=()): # a torn hem, with optional slits [(u, width, up to v)]
    def c(u, v, p):
        q = (1 - v) - depth * (.5 + .5 * noise(np.stack([u * f, v * 0, v * 0], -1), 1, o)) - depth * .5 * np.abs(noise(np.stack([u * f * 4, v * 3, v * 0], -1), 1, o + 3)); h = noise(np.stack([u * 14, v * 7, v * 0], -1), 1, o + 7); q = np.minimum(q, np.where(v > .55, .72 - h, 1))
        for a, w, to in slit: q = np.where(v > to, np.minimum(q, np.abs(((u - a + .5) % 1) - .5) - w * (v - to) / (1 - to + 1e-6)), q)
        return q
    return c
def belt(k, z, h=.06, off=.03, mat='leather', buckle='brass', tilt=0.0, W='Pelvis'):
    f = np.minimum(h / 2 - np.abs(k.z - z - tilt * k.P[:, 0]), .5 - k.isarm); k.shell(mat, f, off, relax=10, thick=.014, rim=(mat, .005), scale=3, wear=.4)
    y = k.P[(np.abs(k.z - z) < .03) & (np.abs(k.P[:, 0]) < .05)][:, 1].min() - off - .014; j = 'Pelvis' if z < k.jp('Spine')[2] + .05 else 'Spine'
    if buckle: a = np.linspace(0, 2 * PI, 25)[:-1]; k.tube(np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6 * h * .62, np.full(24, y), z + np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6 * h * .62], 1), .009, buckle, joint=j, closed=True, sides=8, wear=.7); k.tube([[0, y - .006, z - h * .55], [0, y - .01, z], [0, y - .006, z + h * .55]], .006, buckle, joint=j)
    return y
def boots(k, mat='leather', top=.55, off=.014, sole='hide', cuff=True, straps=2, plate=None):
    foot = np.where(k.tl > 0, np.minimum((k.tl - (1 + top)) * .4, k.z - .075), -1); k.shell(mat, foot, off + .006 * sm(1.6, 2.1, k.tl), relax=5, thick=.01, fold=.005, ff=16, stretch=(1, 1, 2.2), rim=(mat, .006), scale=2.2)
    for d, sg in (('L', 1), ('R', -1)): # a real boot: heel, waist, ball and a blunt toe
        f, t = k.jp(f'{d} Foot'), k.jp(f'{d} Toe0'); o = f * [1, 1, 0]; dy = unit((t - f) * [1, 1, 0]); dx = np.array([-dy[1], dy[0], 0]); L = np.linalg.norm((t - f)[:2])
        X = [0, .07, .25, .5, .72, .9, 1]; wd = [.028, .04, .043, .046, .054, .047, .02]; ht = [.09, .125, .13, .095, .066, .05, .026]
        def g(u, v, grow=0.0, cap=1.0): a = u * 2 * PI; w = np.interp(v, X, wd) + grow; h = (np.interp(v, X, ht) + grow) * cap; c, q = np.cos(a), np.sin(a); y = -.075 + v * (L + .165); z = np.where(q > 0, np.abs(q) ** .85 * h * .9 + .02, .02 + q * (.02 + grow * .5)); return o + dx * (np.sign(c) * np.abs(c) ** .75 * w)[:, None] + dy * y[:, None] + V3(0, 0, 1) * z[:, None]
        def W(u, v, L=L): e = sm(L - .02, L + .03, -.075 + v * (L + .165)); w = np.zeros((len(u), len(k.names))); w[:, k.j(f'{d} Foot')] = 1 - e; w[:, k.j(f'{d} Toe0')] = e; return w
        k.grid(mat, lambda u, v: g(1 - u, v), 34, 26, W=W, thick=0, closed=True, scale=2.2, wear=.25); k.grid(sole, lambda u, v: np.minimum(g(1 - u, v, .008, 1), [9, 9, .024]) , 34, 26, W=W, thick=0, closed=True, scale=2)
        for i, v in enumerate((.42, .55)): a = np.linspace(0, 1, 25)[:-1]; q = g(a, np.full(24, v), .004); k.tube(q, .0055, sole, W=W(a, np.full(24, v)), closed=True, sides=5, flat=1.6)
    if cuff: k.shell('hide', np.where(k.tl > 0, .035 - np.abs((k.tl - (1.08 + top)) * .4), -1), off + .016, relax=4, thick=.012, rim=('hide', .004))
    for i in range(straps): t = 1.0 + top + .2 + i * .17; k.shell('hide', np.where(k.tl > 0, .013 - np.abs((k.tl - t) * .4 + k.P[:, 1] * .1), -1), off + .013, relax=3, thick=.006, wear=.5)
    if plate:
        fr = lambda d: -(k.N[:, 1]) # shin guards
        for i, (a, b) in enumerate(((1.12, 1.42), (1.36, 1.64), (1.58, 1.84))): k.shell(plate, np.where(k.tl > 0, np.minimum(np.minimum(k.tl - a, b - k.tl) * .4, (-k.N[:, 1] + .15) * .08), -1), .032 - i * .004, relax=4, thick=.008, rim=(plate, .0045), wear=.3)
        for d in 'LR': p = k.jp(f'{d} Calf'); k.lathe([(.0, .062), (.03, .055), (.055, .035), (.068, .008), (.07, 0)], plate, f'{d} Calf', at=p + V3(0, -.052, .01), rot=rotv([1, 0, 0], PI / 2), sides=16, squash=(1, 1.15), wear=.5); k.lathe([(0, .1), (.012, .075), (.02, .055)], plate, f'{d} Calf', at=p + V3(0, -.052, .01), rot=rotv([1, 0, 0], PI / 2), sides=8)
def wraps(k, mat, t0, t1, off=.006, n=7, sd='LR', w=.3): # bandage wound round the forearm
    m = sum(k.arm[d] for d in sd) > .3
    for i in range(n): t = t0 + (t1 - t0) * i / (n - 1); a = np.arctan2(k.P[:, 1], np.abs(k.P[:, 0]) - .4); k.shell(mat, np.where(m, w * (t1 - t0) / n * 1.25 - np.abs((k.ta - t) * w + .012 * np.sin(k.P[:, 1] * 18 + i * 2.4)), -1), off + .0035 * (i % 3), thick=.004, fold=.003, ff=20, scale=3, seed=i)
def pauldron(k, d, mat, rim, r=.13, lames=4, spikes=0, cover=1.0, at=None, tint=0.0, y=1.0, drop=.052, fluted=0.0):
    """Overlapping plates over a shoulder, each a slice of a dome, riveted, with a rolled edge."""
    p = k.jp(f'{d} UpperArm') + V3(0, 0, .02) if at is None else at; e = unit(k.jp(f'{d} Forearm') - k.jp(f'{d} UpperArm')); sg = 1 if d == 'L' else -1; up = unit(V3(sg * .55, 0, 1)); 
    for i in range(lames):
        M = rotv([0, 1, 0], sg * (.18 + i * .25)); rr = r * (1.02 - .055 * i) ; q = p + V3(sg * .012 * i, 0, -.0) + e * drop * i - V3(0, 0, .0)
        def f(u, v, i=i, rr=rr, q=q, M=M): # u across front to back, v from neck side out and down
            a = (u - .5) * PI * .98 * cover; b = (v * (.62 if i else 1.12) + (.62 if i else 0.12)); fl = 1 + fluted * np.cos(a * 9) * v; x = np.sin(b) * rr * 1.08 * sg * np.cos(a * .92) * fl; yy = np.sin(a) * rr * (1.05 * np.sin(b) ** .35) * y * fl; z = np.cos(b) * rr * np.cos(a * .55) * .98; return np.stack([x, yy, z], -1) @ M.T + q
        j = f'{d} Clavicle' if i == 0 else f'{d} UpperArm'; k.grid(mat, f, 26, 12, joint=j if i != 0 else None, W=None if i else (lambda u, v: _mix(k, f'{d} Clavicle', f'{d} UpperArm', .45, len(u))), thick=.009, rim=(rim, .006), wear=.3, tint=tint)
        for a in (-1, 1): c = f(np.array([.5 + a * .4]), np.array([.72]))[0]; k.lathe([(0, .008), (.006, .006), (.008, 0)], rim, f'{d} UpperArm', at=c, rot=rotv([0, 1, 0], sg * 1.0), sides=8, wear=.8)
    for i in range(spikes):
        a = (i - (spikes - 1) / 2) * .6; b = rotv([0, 1, 0], sg * .5) @ rotv([1, 0, 0], a); k.lathe([(.026, -.01), (.024, .015), (.013, .06), (.0, .13)], rim, f'{d} UpperArm', at=p + b @ V3(0, 0, r * 1.0), rot=b, sides=10, wear=.6, flute=.1, nf=4)
def _mix(k, a, b, t, n): w = np.zeros((n, len(k.names))); w[:, k.j(a)] = 1 - t; w[:, k.j(b)] = t; return w
def hood(k, mat, off=.03, tint=0, tip=.07, depth=.05, face=.0, relax=16):
    h = np.maximum(k.ishead, k.isneck); c = k.hd + V3(0, -.02, .1); q = k.P - c; open_ = np.where(q[:, 1] < 0, (np.abs(q[:, 0]) / (.074 + face)) ** 2 + ((q[:, 2] + .012) / (.125 + face)) ** 2 - 1, 1); f = np.minimum(open_ * .05, (k.z - (k.nk[2] - .1)))
    f = np.where((np.maximum(h, 0) > .02) | (k.z > k.nk[2] - .1), f, -1); f = np.where(k.isarm > .6, -1, f)
    def warp(P):
        q = P - c; b = sm(.02, .16, q[:, 1]) * sm(-.08, .12, q[:, 2]); fr = sm(.0, -.12, q[:, 1]) * sm(-.16, .0, q[:, 2]); P = P + b[:, None] * V3(0, tip, tip * .15) + fr[:, None] * V3(0, -depth, .012); P[:, 0] += np.sign(P[:, 0]) * .016 * sm(-.05, -.2, q[:, 2]); return P
    k.shell(mat, f, off + .02 * sm(-.02, .1, k.P[:, 1] - c[1]), relax=relax, thick=.009, rim=(mat, .007), fold=.007, ff=13, stretch=(1, 1, .5), warp=warp, tint=tint)
def mantle(k, mat, z1=.16, off=.035, tint=0.0, rim=None, rag=.03, fold=.012, seed=0, drop=.45): # a short cape over both shoulders
    r = np.hypot(k.P[:, 0] * .72, k.P[:, 1] - k.nk[1]); f = np.minimum(k.z - (k.nk[2] - z1 - .1) - rag * noise(k.P * [1, 1, 0], 26, seed) - .55 * np.maximum(0, np.abs(k.P[:, 0]) - .16) * -1 * 0, (drop - np.maximum(k.ta, -1)) * .27 + rag * .6 * noise(k.P, 22, seed)); f = np.minimum(f, k.nk[2] + .035 + .4 * (k.P[:, 1] - k.nk[1]) - k.z); f = np.where(k.isleg > .2, -1, f)
    k.shell(mat, f, off, relax=22, thick=.008, rim=rim, fold=fold, ff=9, stretch=(1, 1, .25), tint=tint, seed=seed, drape=.9)
def shirt(k, mat, sleeve=2.0, hem=None, off=.008, relax=3, fold=.007, collar=.02, tint=0, rim=None, ff=11, slack=.0, thick=.005, scale=2.4, drape=0.0):
    f = np.minimum(np.where(k.isarm > .05, (sleeve - k.ta) * .27, 1), k.z - (hem if hem is not None else k.Pv[2] - .06)); f = np.minimum(f, k.nk[2] + collar + .45 * (k.P[:, 1] - k.nk[1]) - k.z); f = np.where(k.isleg > .75, -1, f)
    k.shell(mat, f, off + slack * sm(1.1, 1.9, k.ta), relax=relax, thick=thick, fold=fold, ff=ff, rim=rim, tint=tint, scale=scale, drape=drape)
def trousers(k, mat, off=.012, to=1.75, fold=.009): f = np.minimum(k.Pv[2] + .1 - k.z, np.where(k.tl > .02, (to - k.tl) * .4, 1)); f = np.where((k.isarm > .1) | (k.z > k.Pv[2] + .1), -1, f); k.shell(mat, f, off, relax=5, thick=.004, fold=fold, ff=11, stretch=(1, 1, 1.4))
def gloves(k, mat, t0=1.6, sd='LR', off=.004, cuff=True): 
    m = sum(k.arm[d] for d in sd) > .3; k.shell(mat, np.where(m, (k.ta - t0) * .27, -1), off, relax=1, thick=.003, fold=.0015, ff=30, scale=3, wear=.3)
    if cuff: k.shell(mat, np.where(m, .03 - np.abs(k.ta - t0) * .27, -1), off + .012, relax=3, thick=.007, rim=(mat, .004), scale=3)
def bracer(k, mat, rim, sd='LR', t0=1.12, t1=1.86, off=.014):
    m = sum(k.arm[d] for d in sd) > .3
    for i, (a, b) in enumerate(((t0, t0 + (t1 - t0) * .42), (t0 + (t1 - t0) * .34, t0 + (t1 - t0) * .74), (t0 + (t1 - t0) * .67, t1))): k.shell(mat, np.where(m, np.minimum(k.ta - a, b - k.ta) * .27, -1), off + .012 - .004 * i, relax=5, thick=.007, rim=(rim, .004), wear=.35)
def fur(k, mat, P, W=None, n=500, L=.06, down=(0, 0, -.5), r=.008, joint=None): # tufts, combed downwards, over a set of points and normals
    pts, nor = P; pick = R.integers(0, len(pts), n)
    for i in pick:
        d = unit(nor[i] + np.array(down) + R.normal(0, .28, 3)); l = L * R.uniform(.6, 1.3); p = pts[i]; b = unit(d + np.array([0, 0, -.8])); s = np.array([p - nor[i] * .008, p + d * l * .5, p + d * l * .75 + b * l * .35]); g = R.uniform(.45, 1)
        k.tube(s, [r, r * .75, .0005], mat, joint=joint, W=None if joint else np.repeat(k.near(p[None]), 3, 0), sides=3, wear=0, flat=.35, col=np.array([[g * .5, 0, 0, 1], [g * .85, 0, 0, 1], [g, 0, 0, 1]]))
def chain(k, pts, mat='iron', link=.022, r=.0035, joint=None): # real links, alternately turned
    P = np.asarray(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(L[-1] / (link * .78)); t = np.linspace(0, L[-1], n); Q = np.stack([np.interp(t, L, P[:, i]) for i in range(3)], 1); a = np.linspace(0, 2 * PI, 11)[:-1]
    for i in range(n - 1): d = unit(Q[i + 1] - Q[i]); s = unit(np.cross(d, [0, 1, .1])); u = np.cross(d, s); s, u = (s, u) if i % 2 else (u, s); k.tube(Q[i] + (np.cos(a) * link * .55)[:, None] * d + (np.sin(a) * link * .32)[:, None] * s, r, mat, joint=joint, W=None if joint else np.repeat(k.near(Q[i:i + 1]), 10, 0), sides=5, closed=True, wear=.6)
def prop(name): return {q: (np.load(f'{CA}/prop_{name}.npz')[q]) for q in 'vnuf'}

# ==== the Millwright: a drowned miller in rusted iron and fur, with a windmill's sail for a sword ====
def mill():
    k = base('m'); big = .034 * sm(-.3, .25, k.ta) * sm(1.05, .7, k.ta) + .02 * sm(.9, 1.2, k.ta) * sm(1.75, 1.45, k.ta) + .03 * k.torso * sm(k.Pv[2] + .1, k.nk[2] - .12, k.z) * sm(k.nk[2] + .02, k.nk[2] - .05, k.z) + .02 * k.isleg * sm(1.9, 1.5, k.tl) + .012 * k.isneck; k.inflate(np.where(k.ishead > .3, 0, big)); k.params()
    M, p = wield(k, 'R', palm=.03)
    trousers(k, 'linen_dark', .012); boots(k, 'leather', .28, plate='iron'); 
    # bare arms and shoulders, a scarred chest under straps and a mail shirt
    k.skin(show=np.where(k.ishead > .1, 1, np.where((k.isarm > .3) | (k.z > k.nk[2] - .14), 1, -1)))
    f = np.minimum(np.minimum(k.z - k.Pv[2] + .05, k.nk[2] - .02 + .35 * (k.P[:, 1] - k.nk[1]) + .25 * np.abs(k.P[:, 0]) - k.z), np.where(k.isarm > .05, (.02 - k.ta) * .27, 1)); k.shell('mail', np.where(k.isleg > .75, -1, f), .012, relax=5, thick=.007, scale=4.5, rim=('leather', .007), wear=.2)
    # breastplate of riveted iron, split down the middle over the mail
    for sg in (-1, 1): k.shell('iron', np.minimum(np.minimum(k.P[:, 0] * sg - .012, .165 - k.P[:, 0] * sg - .5 * np.maximum(0, k.z - k.nk[2] + .16)), np.minimum((-k.N[:, 1] - .05) * .1, np.minimum(k.z - k.Pv[2] - .26, k.nk[2] - .105 - k.z))) - .4 * k.isarm, .03, relax=14, thick=.01, rim=('rust', .006), wear=.35)
    for i in range(3): z = k.Pv[2] + .09 + i * .062; k.shell('iron', np.minimum(.037 - np.abs(k.z - z - .25 * np.abs(k.P[:, 0])), (-k.N[:, 1] - .1) * .1), .034 - .002 * i, relax=12, thick=.008, rim=('rust', .0045), wear=.35)
    g = V3(0, k.P[(np.abs(k.z - k.nk[2] + .22) < .02) & (np.abs(k.P[:, 0]) < .03)][:, 1].min() - .05, k.nk[2] - .22) # a mill gear at the breastbone
    A = rotv([1, 0, 0], PI / 2); k.lathe([(.0, .014), (.02, .014), (.024, .006), (.05, .006), (.056, .013), (.066, .012), (.068, -.006)], 'brass', 'Spine2', at=g, rot=A, sides=28, wear=.6)
    for i in range(10): a = i / 10 * 2 * PI; q = g + V3(math.cos(a) * .072, 0, math.sin(a) * .072); k.lathe([(.0, .009), (.011, .009), (.013, -.008)], 'brass', 'Spine2', at=q, rot=A, sides=6, wear=.7)
    for sg in (-1, 1): # crossed straps
        n = unit(V3(sg * .62, 0, 1)); f = np.minimum(.024 - np.abs((k.P - g) @ n), .42 - k.isarm - k.isneck); f = np.where((k.z < k.Pv[2] + .1) | (k.isleg > .1), -1, f); k.shell('leather', f, .046, relax=12, thick=.009, rim=('leather', .004), wear=.4, scale=3)
    y = belt(k, k.Pv[2] + .07, .085, .036); belt(k, k.Pv[2] + .0, .045, .042, 'hide', 'iron', .22)
    skirt(k, 'hessian', k.Pv[2] + .06, .42, .2, .165, .07, cut=ragged(.16, 11, 1, [(.5, .02, .1)]), amp=.013, folds=11, segs=3); skirt(k, 'leather', k.Pv[2] + .07, .56, .212, .175, .06, name='tasset', cols=8, segs=2, cut=lambda u, v, p: np.minimum(.04 - np.abs((u * 8 + .5) % 1 - .5) * .09 + .0 * v, (1 - v) * .5 - .06 * np.abs((u * 8 + .5) % 1 - .5)) , amp=.003, rim=('rust', .004), thick=.009, scale=3)
    skirt(k, 'team_cloth', k.Pv[2] + .065, .36, .222, .185, .05, name='sash', cols=3, segs=4, arc=(.44, .56), cut=ragged(.14, 5, 3), amp=.01, folds=14, tint=1)
    # fur across the shoulders, iron on the right, and a chain to hold it
    mantle(k, 'hide', .02, .03, drop=.22, rag=.02); f = np.minimum(k.z - k.nk[2] + .17 + .07 * noise(k.P, 9, 2), (.42 - k.ta) * .3); s = (f > 0) & (k.isneck < .6) & (k.ishead < .1) & (k.z < k.nk[2] + .03) & (k.N[:, 2] > -.35) & ~((k.P[:, 1] < k.nk[1] - .06) & (np.abs(k.P[:, 0]) < .1)); fur(k, 'fur', (k.P[s] + k.N[s] * .035, k.N[s]), n=1500, L=.085, r=.011)
    pauldron(k, 'R', 'iron', 'rust', .148, 5, 3); pauldron(k, 'L', 'iron', 'rust', .122, 3)
    a = np.linspace(-1, 1, 24); chain(k, np.stack([a * .16, np.full(24, k.nk[1] - .165) + .03 * a * a, k.nk[2] - .1 - .09 * (1 - a * a)], 1), 'iron', .03, .005, 'Spine2')
    bracer(k, 'iron', 'rust'); gloves(k, 'hide', 1.8, cuff=False); wraps(k, 'hessian', .62, .98, .006, 5)
    # helmet: a riveted iron half-helm with a nose guard, cheek plates and broken sail ribs for a crest
    c = k.hd + V3(0, -.012, .115); q = k.P - c; hf = np.where(k.ishead > .4, np.minimum(k.z - (c[2] + .028) + .5 * np.maximum(0, .02 + q[:, 1]) * 0 + np.where(np.abs(q[:, 0]) > .05, .1 * sm(.05, .075, np.abs(q[:, 0])) * (q[:, 1] > -.05), 0), 1), -1); k.shell('iron', hf, .022, relax=20, thick=.008, rim=('rust', .008), wear=.35)
    k.shell('rust', np.where(k.ishead > .4, np.minimum(.016 - np.abs(q[:, 0]), q[:, 2] + .015), -1), .03, relax=20, thick=.008, rim=('rust', .004), wear=.5); k.shell('rust', np.where(k.ishead > .4, .013 - np.abs(q[:, 2] - .042), -1), .03, relax=20, thick=.008, wear=.5)
    for sg in (-1, 1):
        for i in range(2): b = rotv([0, 1, 0], sg * (.95 + .45 * i)) @ rotv([1, 0, 0], .35); r = np.linspace(0, 1, 9); o = c + V3(sg * .088, .02, .06 - i * .035); k.tube(o + (b @ np.stack([sg * -.03 * np.sin(r * 2.2), r * 0, r * (.2 - .06 * i)], 0)).T, .017 * (1 - r) ** .7 + .001, 'bone_dark', joint='Head', sides=10, wear=.3, twist=9, ridge=.06)
    # beard, plaited with iron rings
    ch = c + V3(0, -.085, -.105); sel = (k.ishead > .4) & (q[:, 1] < .0) & (q[:, 2] < -.062) & (q[:, 2] > -.17) & (k.N[:, 1] < .5); fur(k, 'hair_dark', (k.P[sel], k.N[sel]), n=520, L=.075, r=.006, down=(0, -.1, -1.2), joint='Head')
    ids = k.rope([(ch + V3(x, 0, 0), V3(x * .4, -.12, -1)) for x in (-.03, 0, .03)], 'beard', 'Head', .055, 3)
    for row, x in zip(ids, (-1, 0, 1)): 
        P = np.array([k.JP[i] for i in row]); t = np.linspace(0, 3, 16); Q = np.stack([np.interp(t, range(4), P[:, i]) for i in range(3)], 1); W = np.zeros((16, len(k.names))); 
        for i in range(16): a = min(2, int(t[i])); W[i, row[a]] = 1
        k.tube(Q, .017 * (1 + .25 * np.cos(t * 9)) * (1 - .2 * t / 3) * np.where(t > 2.85, .3, 1), 'hair_dark', W=W, sides=8, wear=0, ridge=.1, twist=30); k.tube(Q[10:12], .0185, 'iron', W=W[10:12], sides=10, wear=.6)
    # the blade: half a windmill sail, its lattice clad in hammered iron, with one long edge
    X = lambda x, y, z: p + M @ V3(x, y, z); T = lambda P: p + np.asarray(P, float) @ M.T
    z = np.linspace(-.42, 1.62, 40); k.tube(T(np.stack([z * 0, z * 0, z], 1)), np.interp(z, [-.42, -.3, .3, 1.6], [.021, .017, .021, .015]), 'wood', joint='weapon', sides=10, ridge=.05); zz = np.linspace(-.5, -.38, 10); k.tube(T(np.stack([zz * 0, zz * 0, zz], 1)), np.interp(zz, [-.5, -.47, -.43, -.38], [.004, .03, .034, .024]), 'iron', joint='weapon', sides=12, wear=.6)
    for a in range(7): k.tube(T([[.021 * math.cos(b), .021 * math.sin(b), -.14 + a * .035 + b * .0045] for b in np.linspace(0, 6.3, 14)]), .008, 'hide', joint='weapon', sides=5)
    def blade(u, v): # v along, u from spine to edge: broad belly, notched and worn
        w = np.interp(v, [0, .08, .3, .7, .93, 1], [.1, .24, .33, .37, .27, .06]); e = .02 * np.maximum(0, noise(np.stack([v * 13, v * 0, v * 0], -1), 1, 4)) * (u > .9); th = .017 * (1 - u ** 1.6) + .0012; return T(np.stack([.0 + u * (w - e), th, .34 + v * 1.36 + .12 * u * (v - .2)], -1))
    for sg in (1, -1): k.grid('iron_bright' , (lambda u, v, sg=sg: T(((blade(u, v) - p) @ M) * [1, sg, 1])) if sg > 0 else (lambda u, v: T(((blade(1 - u, v) - p) @ M) * [1, -1, 1])), 14, 46, joint='weapon', thick=0, wear=.35, scale=1.6)
    v = np.linspace(0, 1, 40); k.tube(blade(np.full(40, .97), v), .003, 'edge', joint='weapon', sides=5, wear=1)
    for i in range(6): # the sail's old lattice, bolted across
        vv = .06 + i * .165; q = blade(np.linspace(0, .84, 6), np.full(6, vv)); k.tube(((q - p) @ M * [1, 0, 1]) @ M.T + p, .0215, 'wood', joint='weapon', sides=6, flat=1.0, wear=.5)
        for u in (.1, .78): c0 = blade(np.array([u]), np.array([vv]))[0]; k.lathe([(0, .031), (.01, .029), (.013, .02), (.013, -.02), (.01, -.029), (0, -.031)], 'rust', 'weapon', at=((c0 - p) @ M * [1, 0, 1]) @ M.T + p, rot=M @ rotv([1, 0, 0], PI / 2), sides=8, wear=.8)
    for u in (.36, .66): q = blade(np.full(20, u), np.linspace(.04, .96, 20)); k.tube(((q - p) @ M * [1, 0, 1]) @ M.T + p, .019, 'wood', joint='weapon', sides=6, wear=.5)
    m = Mover(k); G = dict(cR=1., cL=.95)
    along = lambda a, b=.0: (a, b)
    run = lambda ph: dict(hR=(-.27, .02 + .03 * math.sin(ph * 2 * PI), -.42), gR=(-.12, -.62, .55), cR=1., cL=.7)
    m.mocap('idle', f'{CA}/m_idle_breathe_01.npz', lambda ph: dict(hR=(-.3, -.16, -.44 + .006 * math.sin(ph * 2 * PI)), gR=(-.18, -.35, .9), cR=1., hL=(.33, -.05, -.45 + .006 * math.sin(ph * 2 * PI)), gL=(0, -1, .1), cL=.75), lean=.12, drop=.03)
    m.mocap('run', f'{CA}/m_run_fast_01.npz', run, lean=.16)
    st = dict(fR=(-.16, .2, 0, -.5), fL=(.12, -.2, 0, .2), hip=(0, 0, -.13)); two = lambda g, a, b: dict(hR=a, gR=g, hL=b, gL=g, **G)
    m.anim('whirl', [(0, dict(st, hip=(0, 0, -.19), lean=.22, twist=-.55, fR=(-.2, .14, 0, -.6), fL=(.2, -.14, 0, .4), **two((-.93, -.32, .02), (-.34, -.33, -.28), (-.02, -.43, -.26)), look=-.3)), (.25, dict(hip=(0, 0, -.16), fR=(-.17, .2, .05, -.6), fL=(.22, -.08, 0, .4))), (.5, dict(hip=(0, 0, -.19), fR=(-.2, .14, 0, -.6), fL=(.2, -.14, 0, .4)))])
    m.anim('slice', [(0, dict(st, **two((-.2, -.4, .9), (-.3, -.2, -.3), (-.18, -.3, -.42)))), (.2, dict(yaw=-.45, twist=-.75, lean=-.12, look=.35, hip=(-.05, .06, -.17), **two((-.45, .72, .5), (-.3, .02, .16), (-.14, -.2, .16)), ease='out')), (.3, dict(yaw=-.5, twist=-.85, hip=(-.05, .07, -.2))), (.4, dict(yaw=.35, twist=.55, lean=.5, look=-.25, hip=(.04, -.16, -.26), **two((.35, -.93, -.2), (-.02, -.5, -.24), (.14, -.38, -.3)), ease='in')), (.5, dict(yaw=.5, twist=.85, lean=.55, hip=(.05, -.18, -.29), **two((.93, -.2, -.35), (.16, -.4, -.36), (.26, -.24, -.38)), ease='out')), (.76, dict(st, yaw=0., twist=0., lean=.1, look=0., **two((-.2, -.4, .9), (-.3, -.2, -.3), (-.18, -.3, -.42))))])
    m.anim('vault', [(0, dict(st, hip=(0, 0, -.32), lean=.5, **two((-.3, .75, .5), (-.3, .1, -.1), (-.12, -.12, -.12)))), (.15, dict(hip=(0, 0, .1), lean=-.25, nod=.2, fR=(-.05, .35, .5, 0, .6), fL=(.05, -.25, .55, 0, -.2), **two((-.1, .9, .35), (-.2, -.05, .36), (.02, -.1, .36)), ease='out')), (.35, dict(lean=-.3)), (.5, dict(st, hip=(0, -.05, -.42), lean=.75, nod=-.1, fR=(-.22, .3, 0, -.5), fL=(.18, -.28, 0, .3), **two((.05, -.92, -.35), (-.1, -.42, -.36), (.08, -.32, -.42)), ease='in'))])
    common(m, st, two((-.2, -.4, .9), (-.3, -.2, -.3), (-.18, -.3, -.42)), 'm'); return k
def rag(k, row, mat, w, tint, n=14): # a strip of cloth along a chain of joints
    P = np.array([k.JP[i] for i in row]); m = len(row) - 1; side = unit(np.cross(P[-1] - P[0], [.3, 1, .2]))
    def f(u, v): t = v * m; Q = np.stack([np.interp(t, range(m + 1), P[:, i]) for i in range(3)], 1); return Q + side * ((u - .5) * w * (1 - .3 * v))[:, None] + np.stack([u * 0, .012 * np.sin(v * 9 + u * 3), .008 * np.sin(u * 12)], -1)
    def W(u, v): o = np.zeros((len(u), len(k.names))); t = np.minimum((v * m), m - 1e-6); i = t.astype(int); r = np.arange(len(u)); np.add.at(o, (r, np.array(row)[i]), 1.); return o
    k.grid(mat, f, 8, n * 2, W=W, thick=.004, cut=ragged(.2, 3, 5), tint=tint)
def common(m, st, rest, g, tele=None): # teleport, being hit, stunned, dying
    r = dict(st, **rest); H = lambda a, b, **q: dict(hR=a, hL=b, **q)
    swim = dict(H((-.10, -.10, .60), (.13, -.08, .58), gR=(0, -.1, 1), aL=(0, 0, 1), aR=(0, 0, 1)), cL=.15, hip=(0, 0, -.02), lean=-.10, nod=-.45, twist=0.)
    m.anim('tele', [(0, dict(dict(r, **swim), fR=(.05, -.12, .06, 0, 1.0), fL=(-.05, .20, .10, 0, 1.0))), (.06, dict(fR=(.05, .20, .10, 0, 1.0), fL=(-.05, -.12, .06, 0, 1.0), twist=.18, ease='l')), (.12, dict(fR=(.05, -.10, .06, 0, 1.0), fL=(-.05, .18, .08, 0, 1.0), twist=-.12, ease='l')), (.20, dict(fR=(.05, .20, .10, 0, 1.0), fL=(-.05, -.12, .06, 0, 1.0), twist=.16)), (.29, dict(fR=(.05, -.08, .06, 0, 1.0), fL=(-.05, .16, .08, 0, 1.0), twist=-.08)),
        (.44, dict(r, hR=(-.50, -.16, .02), hL=(.52, -.16, -.02), hip=(0, .02, -.26), lean=.42, nod=-.05, twist=0., aL=(.6, 0, -.4), aR=(0, 0, 0), cL=.1, ease='out')), (.66, dict(r, lean=.05, nod=0., twist=0., aL=r.get('aL', (0, 0, 0)), aR=(0, 0, 0)))])
    m.anim('hit', [(0, dict(r)), (.06, dict(lean=-.3, twist=.35, nod=-.35, hip=(0, .08, -.16), ease='out')), (.3, dict(r, lean=.05, twist=0., nod=0.))])
    m.anim('stun', [(0, dict(r, lean=.42, nod=.35, side=.1, hip=(0, 0, -.2))), (.4, dict(side=-.12, nod=.45, twist=.12)), (.8, dict(side=.1, nod=.35, twist=0.))])
    low = m.s.P0 if hasattr(m.s, 'P0_') else None; Z = -m.P0['Pelvis'][2]
    m.anim('die', [(0, dict(r)), (.12, dict(lean=-.45, nod=-.6, hip=(0, .1, -.12), ease='out')), (.45, dict(hip=(0, .12, Z + .46), lean=.35, nod=.6, fR=(-.1, .3, .02, 0, .5), fL=(.1, -.05, 0, .2), cR=.4, cL=.3, ease='in')), (.8, dict(hip=(.05, .0, Z + .16), lean=1.35, side=.5, nod=.3, fR=(-.15, .75, .03, 0, 1.2), fL=(.15, .55, .03, .3, 1.2), hR=(-.35, -.25, .2), hL=(.38, -.3, .1), gR=(-.3, -.9, .0), ease='in')), (1.1, dict(hip=(.05, 0, Z + .13)))])
BUILD = dict(mill=mill)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    try: import more; more.register(BUILD, globals())
    except ImportError: pass
    for n in WANT or BUILD:
        R.bit_generator.state = np.random.default_rng(5).bit_generator.state; import time; t0 = time.time(); k = BUILD[n](); k.bake(); k.write(f'{OUT}/{n}.glb'); q = k.tris(); print(n, sum(q.values()), q, 'joints', len(k.names), list(k.anims), round(time.time() - t0, 1), 's', flush=True)
