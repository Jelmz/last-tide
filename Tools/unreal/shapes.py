"""Draws the simple shapes the island needs (ground, sea, sky, grass, leaves) into Import/shapes, and where every blade of the lawn stands.
Plain Python: run with the one that comes with Unreal. Heights are up the y axis, as in every glb we use; the importer turns them."""
import json, math, os, random, struct, zlib, array
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..', 'Import', 'shapes'); os.makedirs(OUT, exist_ok=True)
SPLAT = 'C:/Lasttideunreal/Reference/last-tide/game/art/splat.png'; rnd = random.Random(7)

def glb(name, meshes):
    """meshes: name -> (positions, normals, uvs, colours or None, indices, slot)"""
    data = bytearray(); views = []; acc = []; ms = []; mats = []
    def put(arr, kind, comp, n, target, lo=None):
        while len(data) % 4: data.append(0)
        b = arr.tobytes(); views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(b), target=target)); data.extend(b)
        a = dict(bufferView=len(views) - 1, componentType=comp, count=len(arr) // n, type=kind)
        if lo: a['min'] = [min(arr[i::3]) for i in range(3)]; a['max'] = [max(arr[i::3]) for i in range(3)]
        acc.append(a); return len(acc) - 1
    for k, (P, N, U, C, I, slot) in meshes.items():
        if slot not in mats: mats.append(slot)
        at = dict(POSITION=put(array.array('f', P), 'VEC3', 5126, 3, 34962, True), NORMAL=put(array.array('f', N), 'VEC3', 5126, 3, 34962), TEXCOORD_0=put(array.array('f', U), 'VEC2', 5126, 2, 34962))
        if C: at['COLOR_0'] = put(array.array('f', C), 'VEC4', 5126, 4, 34962)
        ms.append(dict(name=k, primitives=[dict(attributes=at, indices=put(array.array('I', I), 'SCALAR', 5125, 1, 34963), material=mats.index(slot))]))
    j = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(ms))))], nodes=[dict(mesh=i, name=m['name']) for i, m in enumerate(ms)], meshes=ms, materials=[dict(name=m) for m in mats], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(data))])
    while len(data) % 4: data.append(0)
    t = json.dumps(j).encode(); t += b' ' * (-len(t) % 4)
    with open(os.path.join(OUT, name + '.glb'), 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(data)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(name, {k: len(m[4]) // 3 for k, m in meshes.items()})
norm = lambda v: (lambda l: [x / l for x in v])(math.sqrt(sum(x * x for x in v)) or 1)

def disc(rings, spokes, drop):
    P = [0, 0, 0]; I = []
    for r in rings:
        for s in range(spokes): a = s / spokes * math.tau; k = min(1, max(0, (r - 108) / 20)); P += [math.cos(a) * r, -drop * k * k * (3 - 2 * k), math.sin(a) * r]
    for s in range(spokes): I += [0, 1 + (s + 1) % spokes, 1 + s]
    for r in range(len(rings) - 1):
        for s in range(spokes): a, b = 1 + r * spokes + s, 1 + r * spokes + (s + 1) % spokes; I += [a, b, a + spokes, b, b + spokes, a + spokes]
    n = len(P) // 3; return P, [0, 1, 0] * n, [c * .01 for i in range(n) for c in (P[i * 3], P[i * 3 + 2])], None, I
glb('ground', dict(ground=disc([i * 1.6 for i in range(1, 82)], 360, 3.2) + ('ground',)))
glb('sea', dict(sea=disc([20, 40, 50, 60, 70, 80] + [84 + i * .6 for i in range(70)] + [126 * 1.045 ** i for i in range(72)], 720, 0) + ('sea',)))
P, I = [], []; W, H = 64, 32
for y in range(H + 1):
    for x in range(W + 1): a, b = x / W * math.tau, y / H * math.pi; P += [math.sin(b) * math.cos(a), math.cos(b), math.sin(b) * math.sin(a)]
for y in range(H):
    for x in range(W): a = y * (W + 1) + x; I += [a, a + 1, a + W + 1, a + 1, a + W + 2, a + W + 1]
# What skills are made of. u runs round, v from bottom to top or from tail to nose.
def funnel(r0, r1, h, bulge, nu=40, nv=24):
    P, N, U, I = [], [], [], []
    for v in range(nv + 1):
        for u in range(nu + 1): k = v / nv; a = u / nu * math.tau; r = r0 + (r1 - r0) * k ** 1.6 + bulge * math.sin(k * math.pi); P += [math.cos(a) * r, k * h, math.sin(a) * r]; N += norm([math.cos(a), .3, math.sin(a)]); U += [u / nu, k]
    for v in range(nv):
        for u in range(nu): i = v * (nu + 1) + u; I += [i, i + nu + 1, i + 1, i + 1, i + nu + 1, i + nu + 2]
    return P, N, U, None, I, 'water'
def body(ball, nu=28, nv=28):
    P, N, U, I = [], [], [], []
    for v in range(nv + 1):
        for u in range(nu + 1):
            f = v / nv; a = u / nu * math.tau; z = -2.3 + 3.05 * f; r = .38 * f ** .6 * math.sqrt(max(0, 1 - f ** 7))
            if ball: z = -math.cos(f * math.pi) * ball; r = math.sin(f * math.pi) * ball
            P += [math.cos(a) * r, math.sin(a) * r, z]; N += norm([math.cos(a) * r, math.sin(a) * r, z]) if ball else [math.cos(a), math.sin(a), 0]; U += [u / nu, f]
    for v in range(nv):
        for u in range(nu): i = v * (nu + 1) + u; I += [i, i + 1, i + nu + 1, i + 1, i + nu + 2, i + nu + 1]
    return P, N, U, None, I, 'water'
def grid(nx, ny):
    P, U, I = [], [], []
    for y in range(ny + 1):
        for x in range(nx + 1): P += [x / nx - .5, 0, y / ny - .5]; U += [x / nx, y / ny]
    for y in range(ny):
        for x in range(nx): i = y * (nx + 1) + x; I += [i, i + nx + 1, i + 1, i + 1, i + nx + 1, i + nx + 2]
    return P, [0, 1, 0] * (len(P) // 3), U, None, I, 'water'
glb('fx', {'w_in': funnel(.3, 1.0, 4.2, -.15), 'w_out': funnel(.65, 1.7, 4.8, -.2), 'w_storm': funnel(4.1, 4.7, 1.9, .3, 72), 'w_storm2': funnel(3.2, 3.6, 1.2, .2, 72), 'w_mill': funnel(2.8, 3.4, .95, .15, 64), 'w_mill2': funnel(2.2, 2.5, .5, .08, 64), 'w_swirl': funnel(.18, .75, .85, 0),
    'w_geyser': funnel(1.1, 1.9, 6.0, -.5), 'w_figure': funnel(.44, .17, 2.75, .1), 'b_jet': body(0), 'b_ball': body(.58), 'b_orb': body(.8), 'b_bomb': body(.55), 'b_bead': body(.07), 'g_crest': grid(110, 16), 'g_flat': grid(1, 1)})
glb('dome', dict(dome=(P, [-c for c in P], [0, 0] * (len(P) // 3), None, I, 'sky')))

def tuft(blades, tall, wide, out, segs, soft, seed, broad=0.0):
    """Curved blades from one root. Normals lean to the sky so a clump is lit as one soft mass."""
    r = random.Random(seed); P, N, U, C, I = [], [], [], [], []
    for b in range(blades):
        q = b * 2.39996 + r.uniform(-.4, .4); lean = out * r.uniform(.35, 1.15); h = tall * r.uniform(.62, 1.08); w = wide * r.uniform(.75, 1.2); root = r.uniform(0, .075) ; d = (math.cos(q), math.sin(q)); tw = r.uniform(-.7, .7); s = (-math.sin(q + tw), math.cos(q + tw)); k = len(P) // 3; id_ = r.random()
        for i in range(segs + 1):
            t = i / segs; o = root + lean * t ** 1.9; y = h * (t - .22 * lean / tall * t ** 3); half = w * ((1 - t) ** .75 if not broad else math.sin(math.pi * min(1, .12 + t * .88)) ** .8 * broad + (1 - broad) * (1 - t))
            n = norm([d[0] * .25 - d[0] * .35 * t, 1, d[1] * .25 - d[1] * .35 * t]); n = norm([n[0] * (1 - soft) - d[0] * .8 * soft * 0 + s[0] * .0, n[1], n[2]])
            for e in ((-1, 1) if i < segs else (0,)): P += [d[0] * o + s[0] * half * e, y - .02, d[1] * o + s[1] * half * e]; N += norm([n[0] + s[0] * e * .35, n[1], n[2] + s[1] * e * .35]); U += [e * .5 + .5, t]; C += [t, id_, 0, 1]
        for i in range(segs - 1): a = k + i * 2; I += [a, a + 1, a + 2, a + 1, a + 3, a + 2]
        a = k + (segs - 1) * 2; I += [a, a + 1, a + 2]
    return P, N, U, C, I
glb('growth', dict(grass_a=tuft(16, .46, .013, .26, 4, 1, 1) + ('grass',), grass_b=tuft(13, .40, .015, .34, 4, 1, 2) + ('grass',), lawn_a=tuft(11, .30, .012, .16, 3, 1, 3) + ('grass',), lawn_b=tuft(9, .22, .014, .20, 3, 1, 4) + ('grass',),
    nettle=tuft(20, .42, .024, .34, 5, 1, 5, .6) + ('nettle',), fern=tuft(12, .30, .050, .42, 5, 1, 6, .9) + ('fern',)))

def leaf_ball(n, seed):
    """A clump of leaves round a ball of radius 1. Each leaf is folded down its middle and takes the ball's normal, so the clump shades as one brushstroke."""
    r = random.Random(seed); P, N, U, C, I = [], [], [], [], []
    for i in range(n):
        d = norm([r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)])
        if d[1] < -.35: d[1] *= -.6; d = norm(d)
        o = [d[j] * (1.15, .80, 1.15)[j] * r.uniform(.70, 1.08) for j in range(3)]; f = norm([d[j] * .8 + r.gauss(0, .45) for j in range(3)]); a = norm([r.gauss(0, 1), r.gauss(0, 1) - .7, r.gauss(0, 1)]); dt = sum(a[j] * f[j] for j in range(3)); a = norm([a[j] - f[j] * dt for j in range(3)]); b = [f[1] * a[2] - f[2] * a[1], f[2] * a[0] - f[0] * a[2], f[0] * a[1] - f[1] * a[0]]
        L = r.uniform(.11, .20); w = L * .36; k = len(P) // 3; id_ = r.random(); nn = norm([d[j] * 1.0 + f[j] * .35 for j in range(3)])
        for (u, v, z) in ((-1, 0, 0), (-.25, 1, .22), (-.25, 0, 0), (-.25, -1, .22), (.35, .72, .16), (.35, 0, .02), (.35, -.72, .16), (1, 0, -.12)):
            P += [o[j] + a[j] * u * L + b[j] * v * w + f[j] * z * w for j in range(3)]; N += nn; U += [u * .5 + .5, v * .5 + .5]; C += [d[1] * .5 + .5, id_, 0, 1]
        for t in ((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 5), (2, 5, 3), (3, 5, 6), (4, 7, 5), (5, 7, 6)): I += [k + t[0], k + t[1], k + t[2]]
    return P, N, U, C, I
glb('leaves', dict(ball_a=leaf_ball(900, 1) + ('leaf',), ball_b=leaf_ball(900, 2) + ('leaf',), fallen=(lambda: (lambda P, N, U, C, I: (P, [0, 1, 0] * (len(P) // 3), U, C, I))(*(lambda L: ([c for (u, v, z) in ((-1, 0, 0), (-.25, 1, .22), (-.25, 0, 0), (-.25, -1, .22), (.35, .72, .16), (.35, 0, .02), (.35, -.72, .16), (1, 0, -.12)) for c in (u, z * .4 + .02, v * .36)], [], [0, 0] * 8, [.7, .5, 0, 1] * 8, [0, 1, 2, 0, 2, 3, 1, 4, 2, 2, 4, 5, 2, 5, 3, 3, 5, 6, 4, 7, 5, 5, 7, 6]))(1)))() + ('leaf',)))

# ---- The lawn: close short grass wherever the island's map leaves room for it.
def png(path):
    b = open(path, 'rb').read(); i = 8; z = b''
    while i < len(b):
        n, k = struct.unpack('>I4s', b[i:i + 8])
        if k == b'IHDR': w, h, depth, kind = struct.unpack('>IIBB', b[i + 8:i + 18])
        if k == b'IDAT': z += b[i + 8:i + 8 + n]
        i += 12 + n
    assert depth == 8 and kind == 6; raw = zlib.decompress(z); st = w * 4; prev = bytearray(st); rows = []
    for y in range(h):
        f = raw[y * (st + 1)]; line = bytearray(raw[y * (st + 1) + 1:(y + 1) * (st + 1)])
        for x in range(st):
            a = line[x - 4] if x > 3 else 0; u = prev[x]; c = prev[x - 4] if x > 3 else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + u) & 255
            elif f == 3: line[x] = (line[x] + (a + u) // 2) & 255
            elif f == 4: p = a + u - c; pa, pb, pc = abs(p - a), abs(p - u), abs(p - c); line[x] = (line[x] + (a if pa <= pb and pa <= pc else u if pb <= pc else c)) & 255
        rows.append(line); prev = line
    return w, h, rows
w, h, rows = png(SPLAT); lawn = []; STEP = .21
n = int(212 / STEP)
for iy in range(n):
    for ix in range(n):
        x = (ix + rnd.random()) * STEP - 106; y = (iy + rnd.random()) * STEP - 106
        if x * x + y * y > 104 * 104: continue
        r, g, b, a = rows[int((y / 260 + .5) * h)][int((x / 260 + .5) * w) * 4:int((x / 260 + .5) * w) * 4 + 4]
        room = 1 - max(r, g * (1 - r / 255 * .4), b * 1.25, max(0, a - 120) * 1.5) / 118
        if rnd.random() < room * 1.6: lawn += [round(x, 2), round(y, 2), round(rnd.random() * 360), round(rnd.uniform(.85, 1.5) * (.55 + .45 * min(1, room * 1.5)), 2)]
json.dump(lawn, open(os.path.join(OUT, 'lawn.json'), 'w')); print('lawn', len(lawn) // 4)
