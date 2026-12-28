# Lays out what lies on the island besides its solid ruins: roads, mud and puddles (art/splat.png), and every prop, lamp
# and tuft (art/decor.json). Nothing here blocks movement. python layout.py ../../core/data.json OUT_ART
import sys, json, math, numpy as np
from PIL import Image, ImageFilter
D = json.load(open(sys.argv[1])); OUT = sys.argv[2]; S = D['SOLIDS']; A = D['ARENA']; R = np.random.default_rng(11); N = 1024; W = 130.0
def noise(n, seed, oct=5, base=6):
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1; tot = 0
    for o in range(oct):
        k = base * 2 ** o; g = r.random((k + 1, k + 1)).astype(np.float32); out += amp * np.asarray(Image.fromarray(g).resize((n, n), Image.BICUBIC)); tot += amp; amp *= .55
    return out / tot
ax = (np.arange(N) + .5) / N * 2 * W - W; X, Y = np.meshgrid(ax, ax); rr = np.hypot(X, Y)
def gap(o, x, y):
    dx, dy = x - o['x'], y - o['y']
    if o.get('r'): return np.hypot(dx, dy) - o['r']
    lx = dx * o['cos'] + dy * o['sin']; ly = dy * o['cos'] - dx * o['sin']; qx = abs(lx) - o['hw']; qy = abs(ly) - o['hh']; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0)
near = np.min([gap(o, X, Y) for o in S], 0); G = lambda x, y: min(float(gap(o, x, y)) for o in S)
# Roads join the buildings (not the ships) and both landing places by the shortest web
P = [(0., 0.), (-38., 38.), (38., -38.)] + [(o['x'] + o.get('hh', 2.6) * 1.5 * o.get('sin', 0) , o['y'] - (o.get('hh', 2.6) + 1.5) * o.get('cos', 1)) for o in S if o['kind'] in ('chapel', 'house', 'tower', 'crypt')]
inn, web = {0}, []
while len(inn) < len(P):
    d, i, j = min((math.dist(P[i], P[j]), i, j) for i in inn for j in range(len(P)) if j not in inn); inn.add(j); web.append((i, j))
web += [(1, 0), (2, 0)]
road = np.full((N, N), 99.); lines = []
for i, j in web:
    a, b = np.array(P[i]), np.array(P[j]); L = np.hypot(*(b - a)); n = max(2, int(L)); nrm = np.array([-(b - a)[1], (b - a)[0]]) / max(L, .1); w = R.uniform(-1, 1) * L * .12; k = np.linspace(0, 1, n); Q = a + (b - a) * k[:, None] + nrm * (np.sin(k * math.pi) * w + np.sin(k * 9) * .5)[:, None]; lines.append(Q)
    for p, q in zip(Q[:-1], Q[1:]): v = q - p; t = np.clip(((X - p[0]) * v[0] + (Y - p[1]) * v[1]) / (v @ v), 0, 1); road = np.minimum(road, np.hypot(X - p[0] - v[0] * t, Y - p[1] - v[1] * t))
n1, n2, n3 = noise(N, 1, 6, 10), noise(N, 2, 5, 30), noise(N, 3, 6, 5); sm = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
cob = np.maximum(sm(2.3, 1.2, road + (n1 - .5) * 3), sm(2.4, .8, near + (n2 - .5) * 3.4) * .95); cob = np.maximum(cob, sm(13, 10, rr + (n1 - .5) * 9)); cob *= 1 - .8 * sm(.6, .72, n2) * sm(9, 12, rr)
mud = np.clip(sm(3.8, 2.2, road + (n1 - .5) * 3) * .9 + sm(.5, .62, n3) , 0, 1); shore = sm(88, 97, rr + (n1 - .5) * 16); pud = sm(.555, .63, noise(N, 5, 5, 26)) * np.clip(cob * .55 + mud, 0, 1) * (1 - sm(.4, 0, near))
Image.fromarray((np.stack([cob * (1 - shore), mud * (1 - shore), shore, pud], -1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.6)).save(f'{OUT}/splat.png')
at = lambda M, x, y: float(M[min(N - 1, max(0, int((y + W) / 2 / W * N))), min(N - 1, max(0, int((x + W) / 2 / W * N)))])
out = {}
def put(k, x, y, a=None, s=1.0, z=0.0, tilt=0.0): out.setdefault(k, []).append([round(float(x), 2), round(float(z), 2), round(float(y), 2), round(float(R.random() * 6.283 if a is None else a), 2), round(float(s), 2), round(float(tilt), 2)])
# Lamps beside the roads
lamps = []
for Q in lines:
    side = 1
    for i in range(5, len(Q) - 3, 1):
        d = Q[i + 1] - Q[i]; d /= max(1e-6, np.hypot(*d)); p = Q[i] + np.array([-d[1], d[0]]) * side * 2.5
        if G(*p) > .7 and np.hypot(*p) < A - 8 and all(math.dist(p, q) > 15 for q in lamps): lamps.append(tuple(p)); side = -side; put('street_lamp_01', p[0], p[1], R.random() * 6.28, 1, 0, R.normal(0, .05))
def spot(o, lx, ly): return o['x'] + lx * o.get('cos', 1) - ly * o.get('sin', 0), o['y'] + lx * o.get('sin', 0) + ly * o.get('cos', 1)
for o in S:
    k = o['kind']; hw, hh = o.get('hw', o['r'] if 'r' in o else 0), o.get('hh', o['r'] if 'r' in o else 0)
    edge = lambda g=.35: (lambda sx, t: spot(o, *((sx * (hw + g), t * hh) if R.random() < .4 else (t * hw, sx * (hh + g)))))(R.choice([-1, 1]), R.uniform(-1, 1))
    if k == 'ship':
        for i in range(9): x, y = edge(R.uniform(.1, 2.5)); put('wooden_barrels_01_%d' % R.integers(5, 19), x, y, s=1.3)
        for i in range(3): x, y = edge(.5); put('wooden_barrels_01_%d' % R.integers(0, 5), x, y)
        x, y = edge(.6); put('wooden_crate_02', x, y); x, y = edge(.8); put('cannon_01', x, y); x, y = edge(.5); put('treasure_chest', x, y) if R.random() < .4 else None
    if k in ('house', 'tower'):
        for i in range(3): x, y = edge(.45); put('wooden_barrels_01_%d' % R.integers(0, 4), x, y)
        x, y = edge(.5); put('wooden_crate_02', x, y)
    if k in ('chapel', 'crypt'):
        for i in range(5): x, y = edge(.3); put('brass_candleholders_%d' % R.integers(0, 3), x, y, s=1.0)
        for i in range(5): x, y = edge(R.uniform(1.2, 3.5)); put('grave_%d' % R.integers(0, 4), x, y, o.get('a', 0) + R.normal(0, .2), R.uniform(.7, .95))
    if k == 'chapel': 
        for s in (-1, 1): x, y = spot(o, -hw - .9, s * 2.1); put('gothic_statue', x, y, math.pi / 2 - o['a'] + math.pi, 1)
    if k == 'tree':
        for i in range(5): x, y = edge(R.uniform(.3, 1.6)); put('root_cluster_02_%d' % R.integers(1, 8), x, y, s=.8, z=-.02)
        for i in range(8): x, y = edge(R.uniform(.5, 3.5)); put('dry_branches_medium_01_%d' % R.integers(0, 3), x, y)
def scatter(n, f):
    a = R.random(n) * 6.283; r = A * 1.02 * np.sqrt(R.random(n))
    for x, y in zip(r * np.cos(a), r * np.sin(a)):
        if G(x, y) > .15: f(x, y, at(cob, x, y), at(mud, x, y), at(shore, x, y))
clump = noise(N, 9, 5, 16)
def tuft(x, y, c, m, s):
    g = (1 - c) * (1 - s) * (1 - .55 * m) * (at(clump, x, y) > .45)
    if R.random() < g * 1.1: put(R.choice(['grass_medium_01_%d' % R.integers(0, 6), 'grass_medium_01_%d' % R.integers(0, 6), 'grass_medium_02_%d' % R.integers(0, 5)]), x, y, s=R.uniform(1.4, 2.6))
    elif R.random() < .03: put('nettle_plant_%d' % R.integers(0, 6), x, y, s=R.uniform(1.1, 1.8))
scatter(80000, tuft)
scatter(2600, lambda x, y, c, m, s: put('fern_02_%d' % R.integers(0, 4), x, y, s=R.uniform(.5, .9)) if (1 - c) * (1 - s) > .6 and at(clump, x, y) > .52 else None)
scatter(3800, lambda x, y, c, m, s: put('rock_moss_set_02_%d' % R.integers(0, 7), x, y, s=R.uniform(.06, .22) * (1.5 if s > .5 else 1), z=-.03) if c < .5 or R.random() < .15 else None)
scatter(420, lambda x, y, c, m, s: put('dry_branches_medium_01_%d' % R.integers(0, 3), x, y, s=R.uniform(.7, 1.2)) if c < .6 else None)
scatter(900, lambda x, y, c, m, s: put('bone_%d' % R.integers(0, 6), x, y, s=R.uniform(.9, 1.2)))
scatter(46, lambda x, y, c, m, s: put('dead_tree_trunk_02', x, y, s=R.uniform(.45, .6), z=-.12) if c < .3 else None)
# The coast outside the playable circle: cliffs and boulders, the sea beyond
for i in range(46): a = i / 46 * 6.283 + R.normal(0, .03); r = A + 5 + R.uniform(0, 5); put('coastal_cliff_02' if i % 3 == 0 else 'coast_land_rocks_03', r * math.cos(a), r * math.sin(a), -a + (math.pi / 2 if i % 3 else -math.pi / 2), (.42 if i % 3 == 0 else R.uniform(.8, 1.3)), -2.6 if i % 3 == 0 else -.5)
for i in range(150): a = R.random() * 6.283; r = A + R.uniform(1.6, 9); put('rock_moss_set_02_%d' % R.integers(0, 7) if i % 3 else 'namaqualand_boulder_03', r * math.cos(a), r * math.sin(a), s=R.uniform(.5, 1.3), z=-.3)
json.dump(out, open(f'{OUT}/decor.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in out.items() if len(v) < 60}, sum(map(len, out.values())), 'props', len(lamps), 'lamps')
