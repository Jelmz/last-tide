"""sculpt.py -- hands for shaping new parts: locks of hair grown from the scalp, plates, straps, studs, blades. Everything lands on a Body as a painted part."""
from body import *
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
V = lambda *a: np.array(a, float)
def curve(P, n): # a smooth line through a few points
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); m = len(P) - 1; t = np.linspace(0, m, n); i = np.minimum(t.astype(int), m - 1); u = (t - i)[:, None]; a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]; return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)
def raw(b, v, f, mat, uv, tone, joint=None, like=None, n=None, W=None):
    v = np.asarray(v, float); f = np.asarray(f, int); m = len(v)
    if n is None: fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = np.zeros((m, 3)); [np.add.at(n, f[:, i], fn) for i in range(3)]; n = unit(n)
    if W is not None: J, w = W
    elif joint: J = np.zeros((m, 4), int); J[:, 0] = b.id[joint]; w = np.zeros((m, 4)); w[:, 0] = 1
    else: J, w = b.near(v, like)
    b.parts.append(dict(v=v, n=n, uv=np.asarray(uv, float), tone=np.broadcast_to(np.asarray(tone, float), (m,)).copy(), J=J, W=w, f=f, mat=mat, new=1))
def lock(b, pts, w, mat, th=.42, c=None, n=13, joint='Head', like=None, belly=.32, root=.55, twist=0., tone=.5, grooves=2.5, tip=1.):
    """One lock of hair: broad and ridged on the outside, flat underneath, drawn out to a point."""
    P = curve(pts, n); T = unit(np.gradient(P, axis=0)); t = np.linspace(0, 1, n); o = unit(P - (c if c is not None else P[0] - [0, 0, 1])); sd = unit(np.cross(T, o)); up = unit(np.cross(sd, T)); a = twist * t; sd, up = sd * np.cos(a)[:, None] + up * np.sin(a)[:, None], up * np.cos(a)[:, None] - sd * np.sin(a)[:, None]
    prof = np.where(t < belly, root + (1 - root) * np.sin(t / belly * math.pi / 2), np.clip(1 - ((t - belly) / (1 - belly)) ** (1.55 * tip), 0, 1) ** .85); prof[-1] = .015
    x = np.array([-1, -.72, -.36, 0, .36, .72, 1, .5, 0, -.5]); y = np.where(np.arange(10) < 7, (1 - np.abs(x) ** 2.2) * (1 - .24 * np.abs(np.sin(x * math.pi * grooves / 2))) + .02, -.32 * (1 - np.abs(x) ** 2)); m = len(x)
    v = (P[:, None] + (sd[:, None] * x[None, :, None] * w + up[:, None] * y[None, :, None] * w * th * 2) * prof[:, None, None]).reshape(-1, 3); uv = np.stack([np.broadcast_to((x + 1) / 2 * 1.0 + tone * 3, (n, m)), np.broadcast_to(t[:, None], (n, m))], -1).reshape(-1, 2); f = []
    for i in range(n - 1):
        for k in range(m): q = (k + 1) % m; A, B, C, D = i * m + k, i * m + q, (i + 1) * m + q, (i + 1) * m + k; f += [(A, C, B), (A, D, C)]
    v2 = np.asarray(v); f = np.array(f); fn = np.cross(v2[f[:, 1]] - v2[f[:, 0]], v2[f[:, 2]] - v2[f[:, 0]]); mid = v2[f].mean(1); ax = P[np.minimum(f[:, 0] // m, n - 1)]
    if (np.einsum('ij,ij->i', fn, mid - ax) > 0).mean() < .5: f = f[:, ::-1]
    raw(b, v, f, mat, uv, tone, joint, like)
class Head:
    def __init__(s, b, up=.155):
        s.b = b; s.k = 1.; fp = [p for p in b.parts if p['mat'] == 'face'][0]; s.fp = fp; lo, hi = fp['v'].min(0), fp['v'].max(0); s.H = hi[2] - lo[2]; s.c = V(0, (lo[1] + hi[1]) / 2 + .01, lo[2] + s.H * .58); s.bv = BVHTree.FromPolygons([Vector(x) for x in fp['v']], fp['f'].tolist())
    def at(s, az, el, lift=0.): # az 0 = the face, right round both ways; el 0 = level with the middle of the skull, 1.57 = the crown
        d = V(math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)); h = s.bv.ray_cast(Vector(s.c), Vector(d)); p = np.array(h[0]) if h[0] else s.c + d * s.H * .4; return p + d * lift
    def clear(s, p, lift=.012): # keep hair out of the head
        q, n, i, d = s.bv.find_nearest(Vector(p)); q = np.array(q); o = unit(q - s.c)
        if (p - q) @ o < lift: p = q + o * lift
        return p
    def cap(s, mat, line, lift=.014): # a skin of hair close to the scalp, so no head shows between the locks. line(|az|) = lowest height
        v = s.fp['v']; r = v - s.c; az = np.abs(np.arctan2(r[:, 0], -r[:, 1])); k = r[:, 2] > line(az) * s.H; f = s.fp['f'][k[s.fp['f']].all(1)]; u = np.unique(f); m = np.full(len(v), -1); m[u] = np.arange(len(u)); o = unit(r[u]); e = np.clip((r[u, 2] - line(az[u]) * s.H) / .03, 0, 1); raw(s.b, v[u] + o * (lift * (.25 + .75 * e))[:, None], m[f], mat, np.column_stack([az[u] * 1.5, 1 - (r[u, 2] / s.H + .5)]), .3, 'Head', n=o)
    def fall(s, az0, el0, az1, el1, lift=.02, k=4): # a path lying on the head from one place to another
        return [s.at(az0 + (az1 - az0) * t, el0 + (el1 - el0) * t, lift * (.3 + .7 * min(1, t * 2.5))) for t in np.linspace(0, 1, k)]
def swell(b, k, mats=None, on=None, where=None, about=None, shift=(0, 0, 0)):
    """Make chosen parts bigger where they sit."""
    ids = [b.id[x] for x in on] if on else None; pick = []
    for p in b.parts:
        if mats and p['mat'] not in mats: pick.append(None); continue
        m = np.ones(len(p['v']), bool)
        if ids: m &= (p['W'] * np.isin(p['J'], ids)).sum(1) > .5
        if where: m &= where(p['v'])
        pick.append(m)
    A = np.concatenate([p['v'][m] for p, m in zip(b.parts, pick) if m is not None and m.any()]); c = (A.min(0) + A.max(0)) / 2 if about is None else np.asarray(about, float)
    for p, m in zip(b.parts, pick):
        if m is not None and m.any(): p['v'][m] = c + (p['v'][m] - c) * np.asarray(k) + np.asarray(shift)
    return c
def obj(bm): me = bpy.data.meshes.new('x'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('x', me); return link(o)
# ---- the four heads of hair
def hair_mill(b):
    h = Head(b); r = np.random.default_rng(3); H = h.H; h.cap('hair_mill', lambda a: np.where(a < .9, .30 - .05 * np.cos(a * 3.4), np.where(a < 1.35, .24 - (a - .9) * .9, np.where(a < 1.7, -.16 - .4 * (a - 1.35), -.36))), .02)
    def go(az, el, L, w, U, B, O, bend=(0, .25, -.35), tone=None, th=.42, n=13):
        p = h.at(az, el, -.004); o = unit(p - h.c); d = unit(o * O + V(0, B, U) + r.normal(0, .07, 3)); bd = np.array(bend) + r.normal(0, .06, 3); q = [p]
        for i in range(4): d = unit(d + bd * .22 * (i + .6)); q.append(h.clear(q[-1] + d * L / 4, .018))
        lock(b, q, w, 'hair_mill', th, h.c, n, tone=r.random() if tone is None else tone, twist=r.normal(0, .25), belly=.30)
    for az in np.linspace(-1.05, 1.05, 9): go(az, .66 - .16 * az * az, .30 + r.uniform(-.03, .05), .046, 1.05, .30, .55, (np.sign(az) * .10, .55, -.05)) # the brow, thrown up and back
    for az in np.linspace(-1.5, 1.5, 9): go(az, .95, .36 + r.uniform(-.04, .06), .052, .85, .75, .45, (np.sign(az) * .08, .35, -.22))
    for az in np.linspace(-2.6, 2.6, 9): go(az, 1.25, .38 + r.uniform(-.04, .06), .054, .60, 1.0, .35, (0, .22, -.42))
    for sg in (-1, 1):
        for i, (a, e) in enumerate(((1.35, .42), (1.55, .10), (1.75, .50), (1.95, .15), (2.15, .62), (2.3, .22), (1.8, -.18), (2.2, -.12))): go(sg * a, e, .30 + .02 * i % .09, .052, .12 + .4 * e, .95, .60, (sg * .10, .10, -.42))
        for a, L in ((1.22, .24), (1.36, .27)): p = h.at(sg * a, .20, .0); lock(b, [p, h.at(sg * a, -.10, .022), h.at(sg * (a - .06), -.42, .030), h.at(sg * (a - .16), -.70, .026) + V(0, -.01, -.03)], .026, 'hair_mill', .45, h.c, 11, tone=r.random())
    for az in np.linspace(2.35, 3.93, 6): go(az, .55, .40, .056, .05, 1.0, .55, (0, .05, -.45)); go(az + .1, .12, .38, .056, -.25, .9, .55, (0, .02, -.40)); go(az, -.25, .30, .050, -.55, .75, .5, (0, .02, -.35))
    for az in np.linspace(0, 5.4, 8): go(az, 1.42, .36, .060, .35, 1.0, .25, (0, .10, -.5))
    for az in np.linspace(2.0, 4.28, 8): go(az, .92, .42, .060, .15, 1.0, .5, (0, .06, -.5))
    for x, L, w, s in ((.20, .22, .024, 1), (-.10, .19, .021, -1), (.42, .17, .018, 1)): p = h.at(x, .74, .0); lock(b, [p, p + V(.02 * s, -.055, .035), p + V(.055 * s, -.095, -.02), p + V(.075 * s, -.085, -.10), p + V(.050 * s, -.070, -.10 - L * .35)], w, 'hair_mill', .45, h.c, 14, tone=.9)
def hair_lamp(b):
    h = Head(b); r = np.random.default_rng(5); h.cap('hair_lamp', lambda a: np.where(a < 1.0, .27, np.where(a < 1.4, .27 - (a - 1.0) * 1.6, -.40)), .02)
    def drop(az, L, w, flick, mat='hair_lamp', el=.75, sweep=0., low=-.45, tone=None, lift=.03): p = h.fall(az, el, az + sweep, low, lift, 4); e = p[-1]; o = unit((e - h.c) * [1, 1, 0]); lock(b, p + [e + o * flick * .4 + V(0, 0, -L * .5), e + o * flick + V(0, 0, -L)], w, mat, .40, h.c, 16, tone=r.random() if tone is None else tone, belly=.55, root=.7, twist=r.normal(0, .2))
    for az, low, w, sw in ((-.98, -.46, .040, -.10), (-.70, .02, .036, .10), (-.42, .14, .034, .16), (-.14, .08, .036, .22), (.20, .16, .032, .14), (.50, .10, .034, .12), (.86, -.40, .038, .12)): drop(az, .035, w, .012, low=low, sweep=sw, lift=.034)
    drop(-.80, .10, .024, .02, 'hair_lit', low=-.55, sweep=-.12, lift=.046, tone=.8)
    for sg in (-1, 1):
        for a, L, f in ((1.12, .09, .05), (1.36, .12, .07), (1.62, .11, .08), (1.90, .12, .09)): drop(sg * a, L, .044, f, low=-.62)
    for az in np.linspace(2.1, 4.18, 8): drop(az, .10 + .03 * r.random(), .046, .08 + .03 * r.random(), low=-.66)
    drop(2.6, .15, .024, .12, 'hair_lit', low=-.66, lift=.045, tone=.8); drop(-1.5, .15, .022, .09, 'hair_lit', low=-.62, lift=.05, tone=.7)
def chain(b, stem): # the hanging joints under one name: [row][step] -> place
    R = {}
    for i, n in enumerate(b.name):
        m = re.match(stem + r'(\d+)_(\d+)$', n)
        if m: R.setdefault(int(m[1]), []).append(b.J[i])
    return [np.array(R[k]) for k in sorted(R)]
def hair_sea(b):
    h = Head(b); r = np.random.default_rng(8); like = ['hair_sea', 'hair_foam']; h.cap('hair_sea', lambda a: np.where(a < .95, .30, np.where(a < 1.4, .30 - (a - .95) * 1.6, -.40)), .02); C = chain(b, 'hair')
    def drop(az, low, w, sw, L=.03, mat='hair_sea', lift=.034): p = h.fall(az, 1.0, az + sw, low, lift, 5); e = p[-1]; o = unit((e - h.c) * [1, 1, 0]); lock(b, p + [e + o * .012 + V(0, 0, -L)], w, mat, .36, h.c, 15, tone=r.random(), belly=.55, root=.6)
    for az, low, w, sw in ((-.98, -.40, .038, -.10), (-.70, -.06, .036, -.06), (-.44, .06, .034, .05), (-.16, .02, .036, .10), (.14, .06, .034, -.06), (.42, .02, .034, -.04), (.70, -.08, .036, .06), (.98, -.42, .038, .10)): drop(az, low, w, sw)
    for sg in (-1, 1): # two long tresses in front of the shoulders
        for a, w, y, l in ((1.10, .034, -.030, .52), (1.28, .040, -.010, .62)): p = h.fall(sg * a, .9, sg * (a + .04), -.55, .034, 4); e = p[-1]; lock(b, p + [e + V(sg * (.02 + .016 * math.sin(q * 5.2 + a * 9)), y - .10 * math.sin(q * 1.9), -l * q) for q in (.25, .5, .75, 1.)], w, 'hair_foam' if a < 1.2 and sg > 0 else 'hair_sea', .42, h.c, 24, None, like, tone=r.random(), belly=.5, root=.6, twist=r.normal(0, .5))
    for i in range(30): # the long tide down the back, in waves
        x = (i + .5) / 30 * 2 - 1; ly = i % 3; az = math.pi - x * 1.75; row = C[int(np.clip(round((x + 1) * 2), 0, 4))]; f = (x + 1) * 2 - round((x + 1) * 2); e0 = (1.15, .75, .35)[ly]; p = h.fall(az, e0, az, -.45, .030 + .014 * (2 - ly), 4); ph = r.random() * 6; am = .016 + .018 * r.random(); n0 = len(row) - (1 if ly == 0 else 0)
        for q in range(1, n0): u = q / 6; p.append(row[q] + V(f * .10 * (1 - .2 * u) + am * math.sin(u * 7.5 + ph) * (.4 + u), .024 * (1 - ly) + am * .7 * math.cos(u * 6 + ph), -.05 * u * r.random()))
        lock(b, p, .046 + .012 * r.random(), 'hair_foam' if i % 6 == 4 else 'hair_sea', .38, h.c + V(0, -.25, -.4), 30, None, like, tone=r.random(), belly=.55, root=.55, twist=r.normal(0, .7))
def hair_fossil(b):
    h = Head(b); r = np.random.default_rng(4); like = ['hair_flood']; h.cap('hair_flood', lambda a: np.where(a < 1.0, .32, np.where(a < 1.4, .32 - (a - 1.0) * 1.6, -.40)), .018); S = chain(b, 'hairs'); K = chain(b, 'hair')
    def drop(az, low, w, sw, L=.03): p = h.fall(az, .95, az + sw, low, .030, 5); e = p[-1]; lock(b, p + [e + V(0, -.004, -L)], w, 'hair_flood', .34, h.c, 15, tone=r.random(), belly=.6, root=.6)
    for az, low, w, sw, L in ((-.94, -.66, .040, -.12, .10), (-.66, -.44, .040, -.14, .07), (-.40, -.12, .036, -.16, .05), (.02, .12, .030, .14, .03), (.30, .10, .032, .22, .03), (.62, -.10, .036, .20, .04), (.94, -.60, .040, .10, .10)): drop(az, low, w, sw, L)
    for sg, row in zip((-1, 1), S):
        for j, (a, w) in enumerate(((1.04, .034), (1.24, .042), (1.46, .044), (1.70, .040))): p = h.fall(sg * a, .8, sg * a, -.45, .032, 4); [p.append(row[q] + V(sg * (j - 1.5) * .010, (j - 1.5) * .032, -.03 * j + (0 if q < 5 else -.06 * r.random()))) for q in range(1, 6)]; lock(b, p, w, 'hair_flood', .40, h.c + V(0, 0, -.4), 26, None, like, tone=r.random(), belly=.6, root=.55, twist=r.normal(0, .25))
    for i in range(18): x = (i + .5) / 18 * 2 - 1; ly = i % 2; az = math.pi - x * 1.35; row = K[int(np.clip(round(x + 1), 0, 2))]; p = h.fall(az, (.9, .4)[ly], az, -.45, .030 + .012 * (1 - ly), 4); [p.append(row[q] + V((x - round(x)) * .12, .024 * (1 - ly), -.02 * q * r.random())) for q in range(1, 6)]; lock(b, p, .048, 'hair_flood', .38, h.c + V(0, -.3, -.4), 26, None, like, tone=r.random(), belly=.6, root=.55, twist=r.normal(0, .25))
def new_hair(b): {'mill': hair_mill, 'lamp': hair_lamp, 'sea': hair_sea, 'fossil': hair_fossil}[b.cls](b); b.parts = [p for p in b.parts if p['new'] or not p['mat'].startswith('hair')]

# ---- weapons, armour and hats
def frame(b, j): B = b.bind[b.id[j]]; return B[:3, :3] / np.linalg.norm(B[:3, :3], axis=0), B[:3, 3]
def take(b, o, mat, j): # a Blender object made in a joint's own space
    M, p = frame(b, j); me = o.data; n = len(me.vertices)
    for v in me.vertices: v.co = Vector(M @ np.array(v.co) + p)
    b.add(o, mat, joint=j)
def slab(pts, z0, z1, bevel=.006, seg=2): # an outline in x, z given thickness along y
    bm = bmesh.new(); prism(bm, pts, z0, z1, bevel=bevel, chip=0); [setattr(v, 'co', Vector((v.co.x, v.co.z, v.co.y))) for v in bm.verts]; bmesh.ops.reverse_faces(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces); return obj(bm)
def sail_sword(b):
    """Half a windmill's sail, made into a blade: an iron-bound spar, ribs, weathered canvas between them and one long steel edge."""
    j = 'weapon'; b.drop(on=[j]); W0, W1, Z0, Z1 = .10, .46, .44, 2.02; r = random.Random(4)
    wide = lambda z: W0 + (W1 - W0) * (.86 + .14 * math.sin((z - Z0) / (Z1 - Z0) * 2.6)) * (1 if z < Z1 - .16 else 1 - .22 * ((z - Z1 + .16) / .16) ** 1.4)
    def put(bm, mat): take(b, obj(bm), mat, j)
    bm = bmesh.new(); tube(bm, [(0, 0, -.52), (0, 0, .46)], .024, 12); put(bm, 'wood'); bm = bmesh.new() # the grip, wound with hide
    P = [(math.cos(a) * .029, math.sin(a) * .029, -.36 + a * .0072) for a in np.linspace(0, 96, 260)]; tube(bm, P, .0085, 5); put(bm, 'leather')
    bm = bmesh.new(); lathe(bm, [(.0, -.66), (.022, -.645), (.045, -.60), (.050, -.565), (.030, -.53), (.034, -.505), (.028, -.49)], sides=16); lathe(bm, [(.030, .385), (.052, .40), (.056, .43), (.034, .45)], sides=16); put(bm, 'gold')
    bm = bmesh.new(); n = 12 # the mill's gear for a guard
    for i in range(n): a = i / n * math.tau; block(bm, (.040, .050, .034), (math.cos(a) * .128, 0, .40 + math.sin(a) * .128), Matrix.Rotation(-a, 3, 'Y'), chip=.0, cuts=0)
    pts = [(math.cos(a) * .115, .40 + math.sin(a) * .115) for a in np.linspace(0, math.tau, 33)[:-1]]; put(bm, 'gold'); take(b, slab(pts, -.030, .030, .010), 'gold', j); take(b, slab([(x * .62, .40 + (z - .40) * .62) for x, z in pts], -.040, .040, .008), 'iron', j)
    take(b, slab([(-.045, Z0), (W0 - .01, Z0 - .02), (W0 + .012, Z1 - .02), (.02, Z1 + .10), (-.040, Z1 + .02)], -.034, .034, .012), 'iron', j) # the spar
    take(b, slab([(-.060, Z0 + .02), (-.030, Z0 + .02), (-.030, Z1 - .02), (-.056, Z1 - .06)], -.042, .042, .008), 'gold', j)
    zs = np.linspace(Z0 + .02, Z1 - .02, 7)
    for i, z in enumerate(zs): # ribs with bolts
        w = wide(z); take(b, slab([(-.030, z - .022), (w - .045, z - .016 + .05), (w - .040, z + .016 + .05), (-.030, z + .026)], -.036, .036, .008), 'gold', j); bm = bmesh.new()
        for x in (.0, w * .42, w - .075):
            for sd in (-1, 1): tmp = bmesh.new(); lathe(tmp, [(.0, .050), (.010, .048), (.016, .040), (.018, .030)], sides=8); [setattr(v, 'co', Vector((x + v.co.x, sd * v.co.z, z + .010 + x * .12 + v.co.y))) for v in tmp.verts]; me = bpy.data.meshes.new('t'); tmp.to_mesh(me); tmp.free(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); put(bm, 'iron')
    for a, c in zip(zs, zs[1:]): # canvas, bellied by the wind, torn in places
        nx, nz = 26, 16; wa, wc = wide(a) - .055, wide(c) - .055; hole = r.random() < .55; hx, hz, hr = r.uniform(.40, .75), r.uniform(.35, .65), r.uniform(.05, .10); ta = r.uniform(-.7, .7); la, lb = hr * 2.6, hr * .75
        def rq(u, v): e, f = u - hx, v - hz; p, q = e * math.cos(ta) + f * math.sin(ta), -e * math.sin(ta) + f * math.cos(ta); return p, q, math.hypot(p / la, q / (lb * (1 + .35 * math.sin(p * 40))))
        def rip(u, v): # the cloth's edge follows the tear
            p, q, d = rq(u, v)
            if not .55 < d < 1.45: return u, v
            p, q = p / d, q / d; return hx + p * math.cos(ta) - q * math.sin(ta), hz + p * math.sin(ta) + q * math.cos(ta)
        for sd in (-1, 1):
            bm = bmesh.new(); g = {}
            for i in range(nx + 1):
                for k in range(nz + 1): u, v = i / nx, k / nz; u, v = rip(u, v) if hole and 0 < i < nx and 0 < k < nz else (u, v); x = .03 + (wa + (wc - wa) * v - .03) * u; g[i, k] = bm.verts.new((x, sd * (.010 + .020 * math.sin(u * math.pi) * math.sin(v * math.pi)), a + (c - a) * v + .05 * u))
            for i in range(nx):
                for k in range(nz):
                    u, v = (i + .5) / nx, (k + .5) / nz
                    if hole and rq(*[sum(c) / 4 for c in zip(*[rip(*w) for w in ((i / nx, k / nz), ((i + 1) / nx, k / nz), ((i + 1) / nx, (k + 1) / nz), (i / nx, (k + 1) / nz))])])[2] < .97: continue
                    q = [g[i, k], g[i + 1, k], g[i + 1, k + 1], g[i, k + 1]]; bm.faces.new(q if sd < 0 else q[::-1])
            put(bm, 'sail')
    N = 44; E = [] # the edge: hammered steel, notched, ground bright
    for i in range(N + 1): z = Z0 + .03 + (Z1 + .13 - Z0 - .03) * i / N; w = wide(min(z, Z1)) if z < Z1 else wide(Z1) * (1 - (z - Z1) / .13 * .9); E.append((w, z + .05))
    bm = bmesh.new(); rows = []
    for i, (w, z) in enumerate(E): nk = .020 * max(0, noise.noise(Vector((z * 9, 1, 2)))) * 1.6 + (.030 if i in (13, 29) else 0); rows.append([bm.verts.new(q) for q in ((w - .085, -.030, z), (w - .02, -.020, z), (w + .055 - nk, 0, z + .01), (w - .02, .020, z), (w - .085, .030, z))])
    for a, c in zip(rows, rows[1:]):
        for k in range(4): bm.faces.new((a[k], a[k + 1], c[k + 1], c[k]))
        bm.faces.new((a[4], a[0], c[0], c[4]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); put(bm, 'steel')
def big_shoulder(b): # Riptide's right side: a tower of plates
    ar = b.J[b.id['R_UpperArm']]; b.drop(mats=['iron'], on=['R_UpperArm', 'R_Clavicle', 'Spine2', 'Neck']); b.drop(mats=['gold'], where=lambda v: (np.linalg.norm(v - ar, axis=1) < .27) & (v[:, 0] < -.17)); b.drop(mats=['gold'], on=['R_UpperArm']); b.drop(mats=['fur'], where=lambda v: (np.linalg.norm(v - ar - [-.05, 0, -.02], axis=1) < .235) & (v[:, 0] < -.14)); a = b.J[b.id['R_UpperArm']]; e = unit(b.J[b.id['R_Forearm']] - a); up = unit(np.cross(np.cross(e, V(0, 0, 1)), e)); sd = np.cross(up, e); c0 = a + up * .035 - e * .015
    for i in range(4):
        ra = (.222, .232, .218, .204)[i]; o = c0 + e * (.010 + .072 * i) - up * .012 * i; m, n = 26, 12; v = []; q = []
        for x in range(m + 1):
            th = (x / m - .5) * math.pi * 1.16
            for y in range(n + 1): ph = y / n * (1.30 if i == 0 else .62) + (.05 if i == 0 else .86); fl = 1 + .035 * max(0, y / n - .5) * math.cos(th * 2); v.append(o + (up * math.cos(th) * math.sin(ph) * ra + sd * math.sin(th) * math.sin(ph) * ra * 1.06) * fl - e * math.cos(ph) * ra * (.80 if i == 0 else 1.05)); q.append((x / m, y / n))
        f = [(x * (n + 1) + y, (x + 1) * (n + 1) + y, (x + 1) * (n + 1) + y + 1) for x in range(m) for y in range(n)] + [(x * (n + 1) + y, (x + 1) * (n + 1) + y + 1, x * (n + 1) + y + 1) for x in range(m) for y in range(n)]; v = np.array(v); f = np.array(f); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        if (np.einsum('ij,ij->i', fn, v[f].mean(1) - o) > 0).mean() < .5: f = f[:, ::-1]
        j = 'R_Clavicle' if i == 0 else 'R_UpperArm'; raw(b, v, f, 'iron', q, .5, j); raw(b, v + (o - v) * .04, f[:, ::-1], 'black', q, .5, j)
        bm = bmesh.new(); tube(bm, [v[x * (n + 1) + n] for x in range(m + 1)], .0115, 8); b.add(obj(bm), 'gold', joint=j)
        for x in (3, 13, 23): p = v[x * (n + 1) + n - 3]; o2 = unit(p - o); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=.014); bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(p + o2 * .004)); b.add(obj(bm), 'gold', joint=j)
    for th, L in ((-.62, .15), (.0, .20), (.62, .15)): d = unit(up * math.cos(th) + sd * math.sin(th) - e * .15); p = c0 + d * .200; bm = bmesh.new(); tube(bm, [p, p + d * L * .35, p + d * L * .75 + V(0, 0, L * .06), p + d * L + V(0, 0, L * .18)], [.034, .026, .013, .001], 9); b.add(obj(bm), 'bone', joint='R_Clavicle')
def bend_hat(b, mats, z0, H, lean=(.0, .0), wide=.0, crush=.0): # a hat with some life in it
    ids = b.under('Head')
    for p in b.parts:
        if p['mat'] not in mats: continue
        k = ((p['W'] * np.isin(p['J'], ids)).sum(1) > .5) & (p['v'][:, 2] > z0); t = np.clip((p['v'][k][:, 2] - z0) / H, 0, 1.3); c = p['v'][k]; g = 1 + wide * t ** 1.6 - crush * np.exp(-((t - .45) / .16) ** 2); c[:, 0] = c[:, 0] * g + lean[0] * t ** 2 + .018 * np.sin(t * 9); c[:, 1] = c[:, 1] * g + lean[1] * t ** 2; c[:, 2] -= .05 * t * np.sin(np.arctan2(c[:, 1], c[:, 0]) + .6); p['v'][k] = c

def lantern(b): # Hydrokineticist's lamp: a little iron chapel with a storm inside
    j = 'weapon'; M, p = frame(b, j); inside = lambda v: (((v - p) @ M)[:, 2] > .66) & (((v - p) @ M)[:, 1] < -.115); b.drop(mats=['glow'], on=[j]); b.drop(mats=['gold'], on=[j], where=lambda v: inside(v) & (((v - p) @ M)[:, 2] < 1.075)); x0, y0, z1 = .045, -.215, 1.085
    def put(bm, mat): bmesh.ops.translate(bm, verts=bm.verts, vec=(x0, y0, 0)); take(b, obj(bm), mat, j)
    bm = bmesh.new(); lathe(bm, [(.0, z1 + .020), (.012, z1 + .018), (.018, z1), (.012, z1 - .012), (.022, z1 - .022), (.040, z1 - .050), (.070, z1 - .080), (.108, z1 - .100), (.112, z1 - .112), (.080, z1 - .116)], sides=8); lathe(bm, [(.078, z1 - .330), (.100, z1 - .335), (.104, z1 - .352), (.070, z1 - .366), (.040, z1 - .385), (.018, z1 - .398), (.010, z1 - .425), (.0, z1 - .432)], sides=8); put(bm, 'gold')
    bm = bmesh.new()
    for i in range(8): a = (i + .5) / 8 * math.tau; tube(bm, [(math.cos(a) * .082, math.sin(a) * .082, z1 - .112), (math.cos(a) * .094, math.sin(a) * .094, z1 - .22), (math.cos(a) * .084, math.sin(a) * .084, z1 - .338)], .0075, 6)
    for z, q in ((z1 - .165, .0905), (z1 - .285, .0905)): tube(bm, [(math.cos(a) * q, math.sin(a) * q, z) for a in np.linspace(0, math.tau, 25)], .0055, 6)
    put(bm, 'iron'); bm = bmesh.new(); lathe(bm, [(.0, z1 - .125), (.030, z1 - .135), (.054, z1 - .170), (.064, z1 - .225), (.056, z1 - .285), (.034, z1 - .322), (.0, z1 - .330)], sides=14); put(bm, 'glow')
    for i in range(4): a = i / 4 * math.tau + .4; bm = bmesh.new(); tube(bm, [(math.cos(a) * .100, math.sin(a) * .100, z1 - .106), (math.cos(a) * .122, math.sin(a) * .122, z1 - .100), (math.cos(a) * .134, math.sin(a) * .134, z1 - .078)], [.010, .007, .001], 6); put(bm, 'gold')
# ---- small things worn: straps, pouches, beads, knee armour
def ring(b, a, c, t, mats, n=28, reach=.22): # points round a limb, just on its surface
    A, C = b.J[b.id[a]], b.J[b.id[c]]; d = unit(C - A); o = A + (C - A) * t; s = unit(np.cross(d, V(0, 1, .1))); u = np.cross(d, s); bv = b.solid(mats); P = []
    for i in range(n):
        q = s * math.cos(i / n * math.tau) + u * math.sin(i / n * math.tau); h = bv.ray_cast(Vector(o + q * reach), Vector(-q), reach); P.append(np.array(h[0]) if h[0] else o + q * .07)
    P = np.array(P); r = np.linalg.norm(P - o, axis=1); r = np.minimum(r, np.median(r) * 1.25); r = (r + np.roll(r, 1) + np.roll(r, -1)) / 3; return o, d, s, u, np.array([s * math.cos(i / n * math.tau) + u * math.sin(i / n * math.tau) for i in range(n)]), r
def strap(b, a, c, t, w, mats, mat='leather', off=.006, thick=.010, buckle=None, face=None):
    o, d, s, u, q, r = ring(b, a, c, t, mats); n = len(q); v = []; prof = ((-w, off), (-w * .8, off + thick), (w * .8, off + thick), (w, off))
    for i in range(n): v += [o + q[i] * (r[i] + k) + d * h for h, k in prof]
    f = []
    for i in range(n):
        for k in range(3): A, B = i * 4 + k, ((i + 1) % n) * 4 + k; f += [(A, B, B + 1), (A, B + 1, A + 1)]
    v = np.array(v); f = np.array(f); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (np.einsum('ij,ij->i', fn, v[f].mean(1) - o) > 0).mean() < .5: f = f[:, ::-1]
    raw(b, v, f, mat, np.column_stack([np.repeat(np.arange(n), 4) / n * 3, np.tile([0, .1, .9, 1], n)]), .5, a)
    if buckle:
        fc = unit(np.asarray(face if face is not None else (0, -1, 0), float)); i = int(np.argmax(q @ fc)); p = o + q[i] * (r[i] + off + thick); y = q[i]; x = unit(np.cross(d, y)); bm = bmesh.new(); L = [p + (x * sx * w * 1.15 + d * sz * w * 1.35) + y * .004 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]; tube(bm, L, .0075, 6); tube(bm, [p - x * w * 1.1 + y * .006, p + x * w * .9 + y * .010], .005, 5); b.add(obj(bm), buckle, joint=a)
def dome(b, p, nrm, r, h, mat, joint, rim='gold', up=(0, 0, 1), squash=1., spike=0.): # a boss or cap facing one way
    nrm = unit(nrm); x = unit(np.cross(up, nrm)); y = np.cross(nrm, x); M = Matrix([[x[i], y[i], nrm[i], p[i]] for i in range(3)] + [[0, 0, 0, 1]]); bm = bmesh.new(); lathe(bm, [(r * math.cos(a), h * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)][::1], sides=18); [setattr(v, 'co', M @ Vector((v.co.x, v.co.y * squash, v.co.z))) for v in bm.verts]; b.add(obj(bm), mat, joint=joint)
    if rim: bm = bmesh.new(); tube(bm, [M @ Vector((math.cos(a) * r, math.sin(a) * r * squash, .002)) for a in np.linspace(0, math.tau, 25)], r * .10, 7); b.add(obj(bm), rim, joint=joint)
    if spike: bm = bmesh.new(); tube(bm, [M @ Vector((0, 0, h * .8)), M @ Vector((0, 0, h + spike * .5)), M @ Vector((0, spike * .12, h + spike))], [r * .30, r * .20, .001], 8); b.add(obj(bm), rim or mat, joint=joint)
def ball(b, p, r, mat, joint=None, like=None): bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=r); bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(p)); b.add(obj(bm), mat, joint=joint, like=like)
def pouch(b, p, out, w, h, mat='leather', joint='Pelvis', clasp='gold'):
    out = unit(np.asarray(out, float) * [1, 1, 0]); x = unit(np.cross(V(0, 0, 1), out)); R = Matrix([[x[i], out[i], (0, 0, 1)[i]] for i in range(3)]); bm = bmesh.new(); block(bm, (w, w * .55, h), p, R, chip=.0); block(bm, (w * 1.10, w * .66, h * .42), np.asarray(p) + V(0, 0, h * .34) + out * .004, R, chip=.0); b.add(obj(bm), mat, joint=joint); ball(b, np.asarray(p) + out * (w * .36) + V(0, 0, h * .12), w * .11, clasp, joint)
def front(b, z, az, mats, reach=.5): # where a level line from outside meets the body
    d = V(math.sin(az), -math.cos(az), 0); h = b.solid(mats).ray_cast(Vector(V(0, 0, z) + d * reach), Vector(-d), reach); return (np.array(h[0]) if h[0] else V(0, 0, z) + d * .16), d
def dress_mill(b):
    legs = ['navy', 'black']
    for d, sg in (('L', 1), ('R', -1)):
        strap(b, d + '_Thigh', d + '_Calf', .42, .020, legs, buckle='gold', face=(sg * .5, -1, 0)); strap(b, d + '_Thigh', d + '_Calf', .56, .016, legs, buckle='iron', face=(sg * .5, -1, 0)); k = b.J[b.id[d + '_Calf']]; h = b.solid(legs).ray_cast(Vector(k + V(0, -.4, .02)), Vector((0, 1, 0)), .5); q = np.array(h[0]) if h[0] else k + V(0, -.08, 0); dome(b, q + V(0, .030, .01), (0, -1, .15), .088, .070, 'iron', d + '_Calf', squash=1.18, spike=.05); strap(b, d + '_Calf', d + '_Foot', .08, .018, legs)
        for t in (.46, .66, .84): strap(b, d + '_Calf', d + '_Foot', t, .016, ['black'], buckle='gold', face=(sg, -.5, 0))
        f = b.J[b.id[d + '_Toe0']]; vv = np.concatenate([p['v'] for p in b.parts if p['mat'] == 'black']); m = (np.linalg.norm(vv[:, :2] - f[:2], axis=1) < .13) & (vv[:, 2] < .2); tip = vv[m][np.argmin(vv[m][:, 1])]; dome(b, V(tip[0], tip[1] + .050, .045), (0, -1, .35), .062, .062, 'iron', d + '_Toe0', squash=.80)
    for a, w, h in ((.75, .075, .10), (1.15, .095, .12), (-.85, .085, .11)): p, d = front(b, b.J[b.id['Pelvis']][2] + .055, a, ['leather', 'navy']); pouch(b, p + d * .035 + V(0, 0, -.045), d, w, h)
def dress_lamp(b):
    legs = ['night', 'black']
    for d, sg in (('L', 1), ('R', -1)):
        for t in (.18, .40, .62, .82): strap(b, d + '_Calf', d + '_Foot', t, .015, ['black'], buckle='gold', face=(sg, -.6, 0))
        strap(b, d + '_Thigh', d + '_Calf', .48, .018, legs, 'black', buckle='gold', face=(sg * .4, -1, 0))
    for i, a in enumerate(np.linspace(-.62, .62, 6)): # vials of storm-water along the belt
        if abs(a) < .2: continue
        p, d = front(b, b.J[b.id['Pelvis']][2] + .03, a, ['black', 'night', 'violet']); q = p + d * .022; bm = bmesh.new(); lathe(bm, [(.0, -.040), (.015, -.036), (.017, -.010), (.015, .020), (.008, .028)], at=tuple(q), sides=8); b.add(obj(bm), 'glow', joint='Pelvis'); bm = bmesh.new(); lathe(bm, [(.017, .018), (.019, .024), (.010, .032), (.011, .046), (.0, .048)], at=tuple(q), sides=8); b.add(obj(bm), 'gold', joint='Pelvis')
def dress_sea(b):
    z = b.J[b.id['Pelvis']][2]; m = ['teal', 'pearl', 'gold', 'deep', 'team']
    for r, (dp, zz, n) in enumerate(((.075, .055, 23), (.130, .050, 21))): # two strings of pearls round the hips
        for i in range(n): a = (i / (n - 1) * 2 - 1) * 1.35; p, d = front(b, z + zz - dp * (1 - (a / 1.35) ** 2) ** .8 * .95, a, m, .34); ball(b, p + d * .010, .0125 if i % 4 else .018, 'pearl' if i % 4 else 'gold', None, ['team', 'pearl', 'deep']) # .34: from inside the sleeves, or the last ones hang on a cuff
    p, d = front(b, z + .06, 0, m); bm = bmesh.new(); L = [] # a shell clasp
    for i in range(9): a = (i / 8 - .5) * 2.1; tube(bm, [p + d * .014 + V(0, 0, -.035), p + d * .034 + V(math.sin(a) * .045, 0, -.035 + math.cos(a) * .050), p + d * .020 + V(math.sin(a) * .078, 0, -.035 + math.cos(a) * .088)], [.004, .010, .007], 6)
    b.add(obj(bm), 'gold', joint='Pelvis'); ball(b, p + d * .040 + V(0, 0, -.028), .018, 'glow_sea', 'Pelvis')
def dress_fossil(b):
    r = np.random.default_rng(2)
    for sg in (-1, 1): # a rack of bone spines standing off the mantle
        for i in range(5): a = b.J[b.id['L_UpperArm' if sg > 0 else 'R_UpperArm']]; n = b.J[b.id['Neck']]; t = i / 4; o = n * (1 - t) + a * t + V(0, .07 - .05 * t, .02 + .035 * math.sin(t * 3)); bv = b.solid(['cope', 'plum']); h = bv.ray_cast(Vector(o + V(0, 0, .4)), Vector((0, 0, -1)), .6); p = np.array(h[0]) if h[0] else o; L = .13 + .11 * math.sin(.5 + t * 2.4); d = unit(V(sg * (.35 + t * .75), .30, 1 - t * .35)); bm = bmesh.new(); tube(bm, [p - d * .02, p + d * L * .4, p + d * L * .8 + V(-sg * .008, -.01, .012), p + d * L + V(-sg * .024, -.02, .03)], [.020, .017, .009, .001], 8); b.add(obj(bm), 'bone', joint=('L' if sg > 0 else 'R') + '_Clavicle'); bm = bmesh.new(); lathe(bm, [(.030, -.004), (.030, .010), (.021, .018)], at=tuple(p), sides=10); b.add(obj(bm), 'gold', joint=('L' if sg > 0 else 'R') + '_Clavicle')
    z = b.J[b.id['Pelvis']][2]
    for i in range(25): a = (i / 24 * 2 - 1) * 1.1; p, d = front(b, z + .03 - .19 * (1 - (a / 1.1) ** 2) ** .8, a, ['plum', 'cream', 'black', 'gold']); ball(b, p + d * .010, .012 if i % 6 else .020, 'bone' if i % 6 else 'gold', None, ['plum', 'cream'])
def details(b): {'mill': dress_mill, 'lamp': dress_lamp, 'sea': dress_sea, 'fossil': dress_fossil}[b.cls](b)
