# Builds the island's ruins stone by stone, plus its dead trees. Run: python build.py OUTDIR
import sys, math, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import Mesh, write
R = np.random.default_rng(7)
# A box with chamfered edges: 24 corners, each keeping its own face's normal, so light rolls round the edges of every stone.
FN = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
CORN = []; 
for f in range(6):
    a = f // 2; b, c = [(1, 2), (2, 0), (0, 1)][a]; s = 1 if f % 2 == 0 else -1
    for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        v = [0, 0, 0]; v[a] = s; v[b] = p * s; v[c] = q; CORN.append((f, a, b, c, v))
SG = np.array([c[4] for c in CORN], float); AX = np.array([c[1] for c in CORN])
def _quads():
    q = [[f * 4 + k for k in range(4)] for f in range(6)]; key = {}
    for i, c in enumerate(CORN): key.setdefault(tuple(c[4]), {})[c[1]] = i
    ks = list(key)
    tri = []
    for i in range(8):
        for j in range(i + 1, 8):
            d = [a for a in range(3) if ks[i][a] != ks[j][a]]
            if len(d) == 1:
                o = [a for a in range(3) if a != d[0]]; q.append([key[ks[i]][o[0]], key[ks[j]][o[0]], key[ks[j]][o[1]], key[ks[i]][o[1]]])
    for k in ks: tri.append([key[k][0], key[k][1], key[k][2]])
    return q, tri
Q, T = _quads()
def _wind(ids): # make every face look outward
    P = SG * 1.0; P = P - 0.2 * SG * (1 - np.eye(3)[AX]) ; p = P[ids]; n = np.cross(p[1] - p[0], p[2] - p[0]); return ids if n @ p.mean(0) > 0 else ids[::-1]
IDX = []
for q in Q: q = _wind(q); IDX += [q[0], q[1], q[2], q[0], q[2], q[3]]
for t in T: IDX += _wind(t)
IDX = np.array(IDX)
def boxes(m, mat, C, S, rot=None, bevel=0.03, jit=0.0, uv=0.5, col=None, tilt=0.0):
    """Many bevelled boxes at once. C centres, S half sizes, rot (n,3,3) or angle about Z."""
    C = np.atleast_2d(np.asarray(C, float)); n = len(C); S = np.broadcast_to(np.asarray(S, float), (n, 3)).copy()
    if rot is None: rot = np.zeros(n)
    rot = np.asarray(rot, float)
    if rot.ndim < 2:
        a = np.broadcast_to(rot, (n,)); M = np.zeros((n, 3, 3)); M[:, 0, 0] = np.cos(a); M[:, 0, 1] = -np.sin(a); M[:, 1, 0] = np.sin(a); M[:, 1, 1] = np.cos(a); M[:, 2, 2] = 1
    else: M = np.broadcast_to(rot, (n, 3, 3))
    if tilt:
        t = R.normal(0, tilt, (n, 3)); K = np.zeros((n, 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -t[:, 2], t[:, 1], -t[:, 0]; K = K - K.transpose(0, 2, 1); M = M @ (np.eye(3) + K)
    b = np.minimum(bevel, S.min(1) * 0.45)[:, None, None]
    off = 1 - np.eye(3)[AX]
    L = SG[None] * S[:, None] - SG[None] * off[None] * b # corners pulled in along their own face
    if jit:
        J = R.normal(0, jit, (n, 2, 2, 2, 3)); k = ((SG + 1) // 2).astype(int); L = L + J[:, k[:, 0], k[:, 1], k[:, 2]]
    V = np.einsum('nij,nkj->nki', M, L) + C[:, None]; N = np.einsum('nij,kj->nki', M, np.eye(3)[AX] * SG)
    u = np.where(AX == 0, 1, 0); w = np.where(AX == 2, 1, 2)
    UV = np.stack([np.take_along_axis(L, np.broadcast_to(u, (n, 24))[..., None], 2)[..., 0], -np.take_along_axis(L, np.broadcast_to(w, (n, 24))[..., None], 2)[..., 0]], -1) * uv + R.random((n, 1, 2)) * 7
    if col is None: g = np.clip(R.normal(0.82, 0.1, n), 0.5, 1); col = np.stack([g, g * R.uniform(.97, 1.0, n), g * R.uniform(.93, 1.0, n), np.ones(n)], 1)
    col = np.repeat(np.broadcast_to(col, (n, 4))[:, None], 24, 1).reshape(-1, 4)
    I = (IDX[None] + np.arange(n)[:, None] * 24).ravel()
    m.add(mat, V.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), I, col)
def arch(x, z, w, h): # inside a pointed gothic opening, centred on 0, floor at 0?
    if z < 0 or z > h or abs(x) > w: return False
    s = h - w * 1.6 # where the straight sides end
    return True if z < s else (abs(x) + w) ** 2 + (z - s) ** 2 * 0.98 < (2 * w) ** 2
def wall(m, p0, p1, H, thick=0.34, row=0.3, holes=(), top=None, mat='stone', course=0.62):
    """A straight wall of coursed stones from p0 to p1. holes: (centre along, sill, half width, height). top(x): broken height."""
    p0, p1 = np.array(p0, float), np.array(p1, float); D = p1 - p0; Ln = np.hypot(*D); d = D / Ln; nrm = np.array([d[1], -d[0]]); a = math.atan2(d[1], d[0])
    C, S = [], []; z = 0; k = 0
    while z < H:
        h = row * R.uniform(.85, 1.15); x = -R.uniform(0, .4) if k % 2 else 0
        while x < Ln:
            w = course * R.uniform(.6, 1.35); x1 = min(Ln, x + w); xa = max(0, x); c = (xa + x1) / 2; x = x + w
            if x1 - xa < .1: continue
            zc = z + h / 2; lim = H if top is None else top(c)
            if zc > lim or any(arch(c - q[0], zc - q[1], q[2], q[3]) for q in holes): continue
            C.append([*(p0 + d * c + nrm * R.normal(0, .018)), zc]); S.append([(x1 - xa) / 2 - .012, thick * R.uniform(.92, 1.08), h / 2 - .01])
        z += h; k += 1
    boxes(m, mat, C, S, a, .035, .012, .45, tilt=.008)
    # rubble core so no daylight shows between courses, kept under the broken top
    n = max(2, int(Ln / .5)); xs = (np.arange(n) + .5) * Ln / n; hs = np.array([(H if top is None else top(x)) for x in xs]) - .25
    for q in holes: # dressed stones round each opening
        s = q[3] - q[2] * 1.6; pts = [(sg * q[2], zz) for sg in (-1, 1) for zz in np.arange(.15, s, .34)]
        A, Z, E, B = [], [], [], []
        for x, zz in pts: A.append([*(p0 + d * (q[0] + x * 1.12)), q[1] + zz]); E.append([.13, thick * 1.25, .16]); B.append(0)
        for sg in (-1, 1):
            t0 = 0
            for t in np.linspace(.06, 1.02, max(4, int(q[2] * 5))):
                cx, r = -sg * q[2], 2 * q[2] * 1.05; x, zz = cx + sg * r * math.cos(t), s + r * math.sin(t)
                if x * sg < -.02: break
                A.append([*(p0 + d * (q[0] + x)), q[1] + zz]); E.append([.14, thick * 1.25, r * .085]); B.append(sg * t)
        M = []
        for b in B: c_, s_ = math.cos(b), math.sin(b); Ry = np.array([[c_, 0, -s_], [0, 1, 0], [s_, 0, c_]]); Rz = np.array([[d[0], -d[1], 0], [d[1], d[0], 0], [0, 0, 1]]); M.append(Rz @ Ry)
        if A and (top is None or top(q[0]) > q[1] + q[3] * .8): boxes(m, 'trim', A, E, np.array(M), .03, .006, .5)
    return a
def ragged(H, seed, drop=.45, freq=.7):
    q = np.random.default_rng(seed); ph = q.random(4) * 6.28; k = q.uniform(.6, 1.4, 4) * freq
    return lambda x: H * (1 - drop * max(0, .5 + .5 * math.sin(x * k[0] + ph[0]) * .8 + .35 * math.sin(x * k[1] * 2.3 + ph[1]) + .2 * math.sin(x * 5 * k[2] + ph[2]) - .1))
def rubble(m, n, box, big=.3, mat='stone', pile=.5):
    x = R.uniform(box[0], box[1], n); y = R.uniform(box[2], box[3], n); s = big * R.uniform(.25, 1, n) ** 1.5
    Mq = [np.linalg.qr(R.normal(size=(3, 3)))[0] for _ in range(n)]; Mq = [q * np.sign(np.linalg.det(q)) for q in Mq]
    boxes(m, mat, np.stack([x, y, s * pile], 1), np.stack([s * R.uniform(.7, 1.4, n), s, s * R.uniform(.5, .9, n)], 1), np.array(Mq), .05, .03, .45)
def rotx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rotz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def roty(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def roof(m, hx, hy, z0, rise, hole, over=.35, slate=.36):
    """A pitched roof along X: rafters, then overlapping slates, missing wherever hole(x, t, side) says."""
    a = math.atan2(rise, hy); L = math.hypot(hy, rise) + over
    for sd in (-1, 1):
        Rm = rotx(-sd * a) if sd > 0 else rotx(a)
        def P(x, t, lift): return [x, sd * (hy + over * math.cos(a) - t * math.cos(a)) + sd * lift * math.sin(a), z0 - over * math.sin(a) + t * math.sin(a) + lift * math.cos(a)]
        X = np.arange(-hx, hx + .01, .62); boxes(m, 'wood', [P(x, L / 2 * f, 0) for x in X for f in [1 if not hole(x, L * .8, sd) else R.uniform(.35, .8)]], [[.06, L / 2 * (1 if not hole(x, L * .8, sd) else .6), .08] for x in X], Rm, .015, .004, .8, tilt=.01)
        C, S = [], []; t = .1; k = 0
        while t < L:
            for x in np.arange(-hx - .2 + (k % 2) * slate * .5, hx + .2, slate):
                if hole(x, t, sd) or R.random() < .025: continue
                C.append(P(x + R.normal(0, .01), t, .12 + R.uniform(0, .012))); S.append([slate / 2 - .008, .26, .013])
            t += .3; k += 1
        g = np.clip(R.normal(.78, .13, len(C)), .4, 1); boxes(m, 'slate', C, S, Rm @ rotx(.05 * sd), .006, .004, .6, np.stack([g, g, g, np.ones(len(C))], 1), tilt=.03)
    boxes(m, 'wood', [[0, 0, z0 + rise + .02]], [[hx + .2, .09, .09]], None, .02, 0, .8)
def window(m, p, a, w, h, on=True): # leaded glass with light behind it, and stone tracery
    M = rotz(a); s = h - w * 1.6; pts = [(-w, 0), (w, 0), (w, s)] + [(-w + 2 * w * math.cos(t), s + 2 * w * math.sin(t)) for t in np.linspace(0, 1.03, 6)[1:]] + [(w - 2 * w * math.cos(t), s + 2 * w * math.sin(t)) for t in np.linspace(1.03, 0, 6)[:-1]] + [(-w, s)]
    pts = np.array(pts); c = pts.mean(0); V = [np.r_[c[0], 0, c[1]]] + [np.r_[q[0], 0, q[1]] for q in pts]; n = len(pts); I = []
    for i in range(n): I += [0, i + 1, (i + 1) % n + 1]
    V = np.array(V); UV = np.stack([V[:, 0] / w * .5 + .5, 1 - V[:, 2] / h], 1)
    for side in (-1, 1): m.add('glass', (V + [0, side * .02, 0]) @ M.T + p, np.tile(M @ [0, side, 0], (n + 1, 1)), UV, I if side < 0 else I[::-1])
    boxes(m, 'trim', [np.array(p) + M @ [0, 0, s / 2 + w * .5]], [[.045, .09, s / 2 + w * .5]], M, .02); boxes(m, 'trim', [np.array(p) + M @ [0, 0, s]], [[w, .08, .045]], M, .02)
def plinth(m, hx, hy, h=.35, step=.0):
    for i, (e, z) in enumerate(((.18 + step, 0), (.02, h * .5))):
        n = lambda L: max(2, int(L / .8))
        for (ax, L, o) in ((0, hx + e, hy + e), (1, hy + e, hx + e)):
            for sd in (-1, 1):
                k = n(2 * L); xs = (np.arange(k) + .5) / k * 2 * L - L; C = np.stack([xs, np.full(k, sd * (o - .2)), np.full(k, z + h / 4)], 1); boxes(m, 'stone', C if ax == 0 else C[:, [1, 0, 2]], [[L / k - .01, .22, h / 4]] if ax == 0 else [[.22, L / k - .01, h / 4]], None, .04, .012, .45)
def floor(m, hx, hy, z=.12, s=.7):
    X, Y = np.meshgrid(np.arange(-hx + s / 2, hx, s), np.arange(-hy + s / 2, hy, s)); n = X.size; boxes(m, 'stone', np.stack([X.ravel(), Y.ravel(), z - .05 + R.normal(0, .012, n)], 1), [[s / 2 - .015, s / 2 - .015, .08]], None, .03, .008, .4, tilt=.012)
def tomb(m, x, y, a, h=.9):
    M = rotz(a) @ rotx(R.normal(0, .12)); w = .3 * R.uniform(.85, 1.2); k = R.integers(3)
    boxes(m, 'trim', [np.r_[x, y, 0] + M @ [0, 0, h * .42]], [[w, .075, h * .42]], M, .03, .006, .7)
    if k == 0: boxes(m, 'trim', [np.r_[x, y, 0] + M @ [0, 0, h * 1.05], np.r_[x, y, 0] + M @ [0, 0, h * 1.12]], [[.06, .06, .3], [.2, .06, .06]], M, .02)
    else: boxes(m, 'trim', [np.r_[x, y, 0] + M @ [0, 0, h * (.84 + i * .045)] for i in range(4)], [[w * c, .07, h * .03] for c in (.96, .84, .62, .34)], M, .02)
    boxes(m, 'stone', [[x, y, .06]], [[w * 1.25, .2, .09]], rotz(a), .03, .01)

def chapel(seed):
    m = Mesh(); hx, hy, H = 5.1, 3.1, 4.4; zf = .3; plinth(m, hx + .35, hy + .35); floor(m, hx, hy, .3)
    broke = lambda x: 1.0 if x < 1.2 else max(.35, 1 - (x - 1.2) * .16 + .1 * math.sin(x * 4 + seed) + .06 * math.sin(x * 11))
    win = [(1.6 + i * 1.9, 1.15, .42, 2.5) for i in range(4)]
    wall(m, (-hx, -hy), (hx, -hy), H, holes=win, top=lambda x: H * broke(x - hx + (.8 if seed else 0)))
    wall(m, (hx, hy), (-hx, hy), H, holes=win, top=lambda x: H * broke(hx - x - .9))
    gab = lambda x: H + 2.6 * (1 - abs(x - hy) / hy)
    wall(m, (-hx, hy), (-hx, -hy), H + 2.6, holes=[(hy, .3, .85, 3.0), (hy, 3.9, .5, 1.9)], top=gab)
    wall(m, (hx, -hy), (hx, hy), H, holes=[(hy, 1.4, .9, 3.4)], top=ragged(H * .85, seed + 3, .6))
    for i in range(4):
        x = -hx + 1.6 + i * 1.9
        if x < 1.5:
            for sd in (-1, 1): window(m, [x, sd * hy, 1.15 + 0], 0, .42, 2.5)
    window(m, [-hx, 0, 3.9], math.pi / 2, .5, 1.9)
    for x in (-hx + .65, -hx + 2.55, -hx + 4.45, -hx + 6.35, -hx + 8.25): # buttresses, stepped
        for sd in (-1, 1):
            t = broke(x)
            for z, d, h in ((0, .46, .9), (.9, .36, .9), (1.8, .26, .9), (2.7, .16, .8)):
                if z < H * t - .6: n = 3; boxes(m, 'stone', [[x, sd * (hy + .3 + d / 2), z + h * (j + .5) / n] for j in range(n)], [[.24, d / 2 + .1, h / n / 2 - .008]], None, .04, .012)
    r = Mesh(); roof(r, 3.3, hy + .1, H, 2.6, lambda x, t, s: x > 1.3 + .8 * math.sin(t * 2.2 + s + seed) or (x + 1.0 - s * .8) ** 2 + (t - 2.6) ** 2 < .45)
    shift(r, [-hx + 3.4, 0, 0]); merge(m, r)
    # belfry over the door
    bx = -hx + .2
    for (p0, p1) in (((-.8, -.8), (.8, -.8)), ((.8, -.8), (.8, .8)), ((.8, .8), (-.8, .8)), ((-.8, .8), (-.8, -.8))):
        q = Mesh(); wall(q, p0, p1, 2.4, .16, .26, [(.8, .5, .38, 1.6)], course=.45); shift(q, [bx, 0, H + 2.0]); merge(m, q)
    for i in range(9): z = H + 4.4 + i * .3; s = .95 * (1 - i / 9) + .04; boxes(m, 'slate', [[bx, 0, z + .14]], [[s, s, .17]], None, .03, .01, .6)
    boxes(m, 'iron', [[bx, 0, H + 7.5], [bx, 0, H + 7.65]], [[.035, .035, .55], [.035, .24, .035]], None, .01)
    boxes(m, 'brass', [[bx, 0, H + 3.2 + i * .09] for i in range(5)], [[.3 - i * .035, .3 - i * .035, .05] for i in range(5)], None, .04)
    for i in range(3): # pews
        for sd in (-1, 1): boxes(m, 'wood', [[-1.5 + i * 1.3, sd * 1.4, .62], [-1.3 + i * 1.3, sd * 1.4, .95]], [[.22, .8, .04], [.04, .8, .3]], None, .015, tilt=.05)
    rubble(m, 70, (1.5, hx + .4, -hy - .3, hy + .3), .34); boxes(m, 'wood', [[2.6, .4, .7], [3.4, -1, .5]], [[2.0, .09, .1], [1.6, .08, .09]], np.array([rotz(.5) @ roty(.22), rotz(-.7) @ roty(-.16)]), .02)
    for i in range(3): tomb(m, hx - .4 + R.uniform(-.2, .3), -2.2 + i * 2, math.pi / 2 + R.normal(0, .2))
    return m
def shift(m, d, M=None):
    for p in m.parts.values():
        p['v'] = [((v @ M.T) if M is not None else v) + np.asarray(d, np.float32) for v in p['v']]
        if M is not None: p['n'] = [n @ M.T for n in p['n']]
def merge(a, b):
    for mat, p in b.parts.items():
        v, n, u, c, i = (np.concatenate(p[k]) for k in 'vnuci'); a.add(mat, v, n, u, i, c)
def house(seed):
    m = Mesh(); hx, hy, H = 3.15, 2.45, 2.9; plinth(m, hx + .3, hy + .3, .24); floor(m, hx, hy, .2)
    side = lambda k: ragged(H * 1.12, seed * 7 + k, .5, .9) if k in ((2, 3) if seed else (1, 3)) else (lambda x: H)
    door = (hx, .1, .5, 2.2); w = (1.2, .95, .34, 1.35); w2 = (2 * hx - 1.2, .95, .34, 1.35)
    wall(m, (-hx, -hy), (hx, -hy), H * 1.1, holes=[door, w, w2], top=side(0)); wall(m, (hx, hy), (-hx, hy), H * 1.1, holes=[w, w2], top=side(2))
    g = lambda k: (lambda x: (H + 2.0 * (1 - abs(x - hy) / hy)) * (1 if k == 0 else max(.3, .75 + .2 * math.sin(x * 3 + seed))))
    wall(m, (-hx, hy), (-hx, -hy), H + 2, holes=[(hy, 3.2, .3, 1.0)], top=g(0)); wall(m, (hx, -hy), (hx, hy), H + 2, holes=[(hy, .95, .34, 1.35)], top=g(1))
    for x in (-hx + 1.2, hx - 1.2): window(m, [x, -hy, .95], 0, .34, 1.35)
    r = Mesh(); roof(r, 2.0, hy + .1, H, 2.0, lambda x, t, s: x > 1.0 + .7 * math.sin(t * 2.4 + seed + s) or (x + .9) ** 2 + (t - 1.9 * (1 if s > 0 else .6)) ** 2 < .3); shift(r, [-hx + 1.9, 0, 0]); merge(m, r)
    wall(m, (-hx + .2, .5), (-hx + .2, -.5), 6.0, .3, .28, course=.5) # chimney
    boxes(m, 'wood', [[0, -hy - .02, 1.2]], [[.46, .05, 1.0]], rotz(.0) @ rotx(.05), .02, .004, .8); boxes(m, 'iron', [[0, -hy - .08, .7], [0, -hy - .08, 1.7]], [[.45, .012, .05]], None, .006)
    boxes(m, 'wood', [[1.5, .4, .9], [2.0, -.7, .6], [.7, .9, .5]], [[1.9, .09, .1], [1.5, .08, .09], [1.2, .07, .08]], np.array([rotz(.4) @ roty(.33), rotz(-.6) @ roty(-.2), rotz(1.3) @ roty(.15)]), .02)
    rubble(m, 60, (.6, hx + .3, -hy, hy + .3), .3); rubble(m, 14, (-hx, hx, -hy - .35, -hy - .1), .16)
    return m
def crypt(seed):
    m = Mesh(); hx, hy, H = 2.2, 1.85, 2.3; plinth(m, hx + .3, hy + .25, .44, .12); floor(m, hx, hy, .4)
    wall(m, (-hx, -hy), (hx, -hy), H, .3, .34, [(hx, .3, .62, 1.95)], course=.7); wall(m, (hx, hy), (-hx, hy), H, .3, .34, course=.7)
    for sx in (-1, 1): wall(m, (sx * hx, sx * -hy), (sx * hx, sx * hy), H, .3, .34, [(hy, 1.0, .25, .95)], course=.7); window(m, [sx * hx, 0, 1.0], math.pi / 2, .25, .95)
    for z, e in ((H + .08, .28), (H + .24, .16)): boxes(m, 'trim', [[0, 0, z]], [[hx + e, hy + e, .09]], None, .04, .01, .5)
    for i in range(6): k = 1 - i / 6.5; boxes(m, 'stone', [[0, 0, H + .42 + i * .17]], [[(hx + .1) * (.25 + .75 * k), (hy + .1) * k, .09]], None, .04, .012, .5)
    for sx in (-1, 1): # columns by the door
        boxes(m, 'trim', [[sx * 1.15, -hy - .32, .5]], [[.22, .22, .14]], None, .03); boxes(m, 'trim', [[sx * 1.15, -hy - .32, H - .1]], [[.24, .24, .1]], None, .03)
        for i in range(8): boxes(m, 'trim', [[sx * 1.15, -hy - .32, 1.38]], [[.15, .062, .8]], rotz(i * math.pi / 8), .02)
        for sy in (-1, 1): boxes(m, 'trim', [[sx * (hx + .12), sy * (hy + .1), H + .5 + j * .16] for j in range(4)], [[.17 - j * .04, .17 - j * .04, .09] for j in range(4)], None, .03)
    boxes(m, 'trim', [[0, 0, H + 1.65], [0, 0, H + 1.8]], [[.08, .08, .5], [.3, .08, .08]], None, .025)
    boxes(m, 'trim', [[0, 0, .75], [0, 0, 1.02]], [[1.2, .5, .28], [1.3, .58, .07]], None, .04)
    for i, (x, y) in enumerate(((-2.5, -2.0), (2.55, -1.9), (2.6, 1.7), (-2.55, 1.9))): tomb(m, x, y, R.normal(0, .25))
    rubble(m, 12, (-hx - .3, hx + .3, -hy - .4, -hy - .2), .14)
    return m
def tower(seed):
    m = Mesh(); r0, H = 2.3, 8.2; z = 0; k = 0; C, S, A = [], [], []
    top = lambda a: H + .0 if seed == 0 else H * (.82 + .13 * math.sin(a * 2 + 1) + .05 * math.sin(a * 7))
    while z < H:
        h = .33 * R.uniform(.88, 1.12); r = r0 * (1 - .1 * z / H) + (.22 if z < .5 else 0); n = int(2 * math.pi * r / .62)
        for i in range(n):
            a = (i + .5 * (k % 2)) / n * 2 * math.pi + R.normal(0, .008); da = (a + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi
            if z + h > top(a) or arch(da * r, z - .1, .6, 2.3) or any(arch(((a - q + math.pi) % (2 * math.pi) - math.pi) * r, z - zz, .2, 1.1) for q, zz in ((0.3, 2.6), (2.4, 4.4), (4.4, 5.6), (-.9, 4.6))): continue
            C.append([r * math.cos(a), r * math.sin(a), z + h / 2]); S.append([.3, math.pi * r / n - .012, h / 2 - .01]); A.append(a)
        z += h; k += 1
    boxes(m, 'stone', C, S, np.array(A), .04, .014, .45, tilt=.008)
    for z, e in ((H * .55, .1), (H - .25, .16)):
        n = 26; a = np.arange(n) / n * 2 * math.pi; r = r0 * (1 - .1 * z / H) + e
        if seed == 0 or z < 6: boxes(m, 'trim', np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], 1), [[.32, math.pi * r / n - .006, .1]], a, .03, .006)
    if seed == 0:
        n = 10; a = np.arange(n) / n * 2 * math.pi; r = r0 * .9 + .12
        for j in range(3): boxes(m, 'stone', np.stack([r * np.cos(a), r * np.sin(a), np.full(n, H + .15 + j * .28)], 1), [[.26, .36, .135]], a, .04, .012)
        X, Y = np.meshgrid(np.arange(-2, 2.1, .5), np.arange(-2, 2.1, .5)); q = np.hypot(X, Y) < 2.0; boxes(m, 'stone', np.stack([X[q], Y[q], np.full(q.sum(), H - .1)], 1), [[.24, .24, .08]], None, .03, .01)
        for i in range(8): b = i / 8 * 2 * math.pi; boxes(m, 'iron', [[.62 * math.cos(b), .62 * math.sin(b), H + .85]], [[.03, .05, .42]], rotz(b) @ roty(.25), .01)
        boxes(m, 'iron', [[0, 0, H + .3]], [[.1, .1, .4]], None, .02); boxes(m, 'coal', np.stack([R.uniform(-.4, .4, 30), R.uniform(-.4, .4, 30), H + .95 + R.uniform(0, .25, 30)], 1), [[.13, .13, .11]], R.random(30) * 6, .04, .03)
    else:
        for i in range(5): boxes(m, 'wood', [[0, -.8 + i * .4, 5.4]], [[2.0, .09, .1]], roty(R.normal(0, .06)), .02)
    for i in range(16): # rubble at the foot
        a = R.random() * 6.28; rubble(m, 2, (2.5 * math.cos(a) - .2, 2.5 * math.cos(a) + .2, 2.5 * math.sin(a) - .2, 2.5 * math.sin(a) + .2), .22)
    return m

# ---- Dead trees: branches grown as tapering, gnarled tubes that share bark mapping ----
def tube(m, P, rad, mat='bark', sides=12, uoff=0.0, knots=0.0):
    P = np.asarray(P, float); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); up = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0]); U = np.cross(T[0], up); U /= np.linalg.norm(U)
    V, N, UV = [], [], []; ln = 0; ph = R.random(3) * 6
    for i in range(n):
        U = U - T[i] * (U @ T[i]); U /= np.linalg.norm(U); W = np.cross(T[i], U); ln += np.linalg.norm(P[i] - P[i - 1]) if i else 0
        for s in range(sides + 1):
            a = s / sides * 2 * math.pi; r = rad[i] * (1 + knots * (.5 * math.sin(a * 3 + ph[0] + ln * .9) + .35 * math.sin(a * 5 + ph[1] - ln * 1.7) + .25 * math.sin(a * 2 + ln * 3 + ph[2]))); d = U * math.cos(a) + W * math.sin(a); V.append(P[i] + d * r); N.append(d); UV.append([s / sides * max(.25, round(rad[0] * 4) * .5) + uoff, ln * .5])
    I = []
    for i in range(n - 1):
        for s in range(sides): a = i * (sides + 1) + s; b = a + sides + 1; I += [a, a + 1, b, a + 1, b + 1, b]
    m.add(mat, V, N, UV, I)
def tree(seed):
    global R
    R = np.random.default_rng(100 + seed); m = Mesh()
    def grow(p, d, r, L, lvl):
        n = 7 if lvl == 0 else 6 if lvl < 3 else 4; P = [p]; q = np.array(p, float); D = np.array(d, float); bend = R.normal(0, .16 + .08 * lvl, 3)
        for i in range(n):
            D = D + bend * .5 + R.normal(0, .13 + .05 * lvl, 3) + np.array([0, 0, .05 if lvl < 3 else -.05]); D /= np.linalg.norm(D); q = q + D * L / n; P.append(q)
        end = r * (.62 if lvl < 2 else .4 if lvl < 4 else .15); rad = np.linspace(r, end, n + 1)
        if lvl == 0: rad[0] *= 1.9; rad[1] *= 1.12
        # a smooth curve through the joints
        t = np.linspace(0, n, n * 3 + 1); PP = np.stack([np.interp(t, range(n + 1), np.array(P)[:, k]) for k in range(3)], 1); k = np.array([.25, .5, .25]); PP[1:-1] = PP[:-2] * .25 + PP[1:-1] * .5 + PP[2:] * .25
        tube(m, PP, np.interp(t, range(n + 1), rad), sides=[18, 13, 9, 6, 4, 3][lvl], uoff=R.random(), knots=[.13, .1, .07, .04, 0, 0][lvl])
        if lvl >= 5: return
        kids = [3, 3, 3, 3, 2][lvl] + (R.random() < .4)
        for c in range(kids):
            f = 1.0 if c < 2 else R.uniform(.35, .85); j = min(n, max(1, int(f * n))); a = R.random() * 6.28 if c else R.random() * 6.28; side = np.array([math.cos(a), math.sin(a), R.uniform(-.1, .5)]); dd = P[j] - P[j - 1]; dd = dd / np.linalg.norm(dd); nd = dd * R.uniform(.5, .9) + side * R.uniform(.5, .95); nd /= np.linalg.norm(nd)
            grow(P[j], nd, rad[j] * R.uniform(.5, .78), L * R.uniform(.55, .8), lvl + 1)
    grow(np.array([0, 0, -.1]), np.array([R.normal(0, .12), R.normal(0, .12), 1]), .52, 3.4, 0)
    for i in range(7): # roots
        a = i / 7 * 6.28 + R.normal(0, .2); L = R.uniform(1.1, 1.9); P = [[.25 * math.cos(a), .25 * math.sin(a), .55], [.6 * math.cos(a), .6 * math.sin(a), .22], [(L * .7) * math.cos(a + .15), (L * .7) * math.sin(a + .15), .06], [L * math.cos(a + .3), L * math.sin(a + .3), -.1]]
        t = np.linspace(0, 3, 10); P = np.array(P); tube(m, np.stack([np.interp(t, range(4), P[:, k]) for k in range(3)], 1), np.linspace(.26, .05, 10), sides=8, knots=.12)
    return m
def bone(k):
    m = Mesh(); L = [.42, .3, .5, .26, .34, .2][k]; bend = R.normal(0, .06, 3); n = 14; t = np.linspace(0, 1, n)
    if k == 5: # a few ribs still in the mud
        for i in range(5):
            a = np.linspace(.1, 2.5, 12); r = .17 - .01 * i; tube(m, np.stack([np.full(12, i * .07) + a * .01, r * np.cos(a), r * np.sin(a) * 1.1 - .03], 1), np.interp(a, [0, 1.2, 2.6], [.014, .013, .005]), 'bone', 6)
        return m
    P = np.stack([(t - .5) * L, np.sin(t * 3.14) * bend[1], .03 + np.sin(t * 3.14) * abs(bend[2])], 1); rad = .017 * (1 + 1.5 * np.exp(-(t / .07) ** 2) + 1.3 * np.exp(-((1 - t) / .07) ** 2)); rad[0] = rad[-1] = .004; tube(m, P, rad, 'bone', 9, knots=.12)
    if k % 2: q = Mesh(); tube(q, P * [.8, 1, 1], rad * .75, 'bone', 8, knots=.1); shift(q, [.05, .07, 0], rotz(.7)); merge(m, q)
    return m
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    G = {}
    for i in range(4): R = np.random.default_rng(300 + i); m = Mesh(); tomb(m, 0, 0, 0); G[f'grave_{i}'] = m
    for i in range(6): R = np.random.default_rng(400 + i); G[f'bone_{i}'] = bone(i)
    write(f'{out}/small.glb', G)
    for name, f in (('chapel', chapel), ('house', house), ('crypt', crypt), ('tower', tower), ('tree', tree)):
        for v in range(3 if name == 'tree' else 2):
            R = np.random.default_rng(50 + v * 9 + len(name)); m = f(v); print(name, v, m.tris(), list(m.parts)); write(f'{out}/{name}_{v}.glb', {name: m})
