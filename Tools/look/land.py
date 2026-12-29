"""land.py -- the island's floor, from the game's own map: every paving stone, the earth and its pools, where plants stand, and the brush textures.
Writes game/land.glb, game/growth.glb, game/growth.json, game/brush.png, game/strokes.png"""
import sys, os, math, random, json, re, struct, time
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
from scipy.spatial import Voronoi
t0 = time.time(); GAME = '/home/user/last-tide/game/'; UE = '/home/user/last-tide-ue/'; rng = np.random.default_rng(7); rnd = random.Random(7)
# ---- brush textures: they repeat without a seam
def tile_noise(n, fx, fy, seed, octaves=5, gain=.55): # periodic value noise with fx by fy cells, cubic
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1; tot = 0
    for o in range(octaves):
        a, b = min(n, fy << o), min(n, fx << o); g = r.random((a, b)); yy = np.arange(n) * a / n; xx = np.arange(n) * b / n; Y, X = np.meshgrid(yy, xx, indexing='ij'); out += amp * map_coordinates(g, [Y, X], order=3, mode='grid-wrap'); tot += amp; amp *= gain
    return out / tot
def warp(a, dx, dy): n = a.shape[0]; Y, X = np.mgrid[0:n, 0:n].astype(float); return map_coordinates(a, [Y + dy, X + dx], order=1, mode='grid-wrap')
def even(a): # spread the values evenly over 0 to 1, so a threshold always cuts the same share
    s = np.sort(a.ravel())[::37]; return np.interp(a, s, np.linspace(0, 1, len(s)))
n = 1024; w1, w2 = tile_noise(n, 5, 5, 1) - .5, tile_noise(n, 5, 5, 2) - .5
stroke = warp(tile_noise(n, 5, 26, 3, 4, .6), w1 * 60, w2 * 90); blot = warp(tile_noise(n, 5, 5, 4, 4, .5), w2 * 120, w1 * 120); grain = warp(tile_noise(n, 34, 9, 5, 3, .6), w2 * 50, w1 * 50)
# short dabs, as a flat brush leaves them: each keeps one tone
yy, xx = np.mgrid[0:n, 0:n]; dab = np.zeros((n, n)); best = np.full((n, n), -1.)
for i in range(1500):
    cx, cy, a, L, W, v, z = rng.random() * n, rng.random() * n, rng.normal(0, .38), rng.uniform(34, 80), rng.uniform(10, 20), rng.random(), rng.random(); R = int(L + 4); X = np.arange(int(cx) - R, int(cx) + R) ; Y = np.arange(int(cy) - R, int(cy) + R); gx, gy = np.meshgrid(X, Y); u = (gx - cx) * math.cos(a) + (gy - cy) * math.sin(a); q = -(gx - cx) * math.sin(a) + (gy - cy) * math.cos(a); ed = np.minimum(1 - abs(u) / L, 1 - abs(q) / W + .10 * np.sin(u * .11 + v * 40) + .05 * np.sin(u * .31 + v * 90)); m = ed > 0; iy, ix = gy % n, gx % n; up = m & (z > best[iy, ix]); best[iy[up], ix[up]] = z; dab[iy[up], ix[up]] = v * .8 + .2 * np.clip(ed[up] * 3, 0, 1)
im = np.stack([even(stroke), even(blot), even(grain), dab], -1); Image.fromarray((im * 255).astype('uint8'), 'RGBA').save('game/brush.png'); print('brushes', round(time.time() - t0), 's', flush=True)
# ---- the map
sp = np.asarray(Image.open(GAME + 'art/splat.png')).astype(float) / 255; size = sp.shape[0]
def at(ch, x, y): return map_coordinates(sp[..., ch], [(np.asarray(y) / 260 + .5) * size - .5, (np.asarray(x) / 260 + .5) * size - .5], order=1, mode='nearest')
base = tile_noise(1024, 40, 40, 9, 4); lump = lambda x, y, k=1.0, s=0: map_coordinates(base, [np.asarray(y) * k * 4 + s * 97 + 4096, np.asarray(x) * k * 4 + s * 31 + 4096], order=1, mode='grid-wrap') * 2 - 1 # about .2 cells to the unit
solids = [(k, *map(float, v.split(','))) for k, v in re.findall(r'\{ SolidKind::(\w+), ([^}]*?) \}', open(UE + 'Source/LastTide/Rules/LtData.h').read())]
def inside(x, y, grow=0.):
    m = np.zeros(np.shape(x), bool)
    for s in solids:
        k, sx, sy, a, hw, hh, H, r, _, c, sn = s; dx, dy = x - sx, y - sy; u = dx * c + dy * sn; v = -dx * sn + dy * c
        m |= (abs(u) < hw + grow) & (abs(v) < hh + grow) if hw else (np.hypot(dx, dy) < r + grow)
    return m
# ---- meshes, written as plain numbers. Island x, y become glb x, z; height is glb y
meshes = []
def add(name, P, N, C, I, mat, U=None): meshes.append((name, np.asarray(P, 'f4').reshape(-1, 3), np.asarray(N, 'f4').reshape(-1, 3), np.asarray(C, 'f4').reshape(-1, 4), np.asarray(I, 'u4').ravel(), mat, np.zeros((len(P), 2), 'f4') if U is None else np.asarray(U, 'f4')))
def write(file):
    data = bytearray(); views, acc, ms, mats = [], [], [], []
    def put(a, kind, comp, target, lim=False):
        while len(data) % 4: data.append(0)
        b = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(b), target=target)); data.extend(b); d = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=kind)
        if lim: d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
        if comp == 5121: d['normalized'] = True
        acc.append(d); return len(acc) - 1
    for name, P, N, C, I, mat, U in meshes:
        if mat not in mats: mats.append(mat)
        ms.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=put(P, 'VEC3', 5126, 34962, True), NORMAL=put(N, 'VEC3', 5126, 34962), TEXCOORD_0=put(np.ascontiguousarray(C[:, :2]), 'VEC2', 5126, 34962), TEXCOORD_1=put(np.ascontiguousarray(C[:, 2:]), 'VEC2', 5126, 34962), COLOR_0=put((C.clip(0, 1) * 255 + .5).astype('u1'), 'VEC4', 5121, 34962)), indices=put(I, 'SCALAR', 5125, 34963), material=mats.index(mat))]))
    j = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(ms))))], nodes=[dict(mesh=i, name=m['name']) for i, m in enumerate(ms)], meshes=ms, materials=[dict(name=m) for m in mats], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(data) + (-len(data) % 4))])
    while len(data) % 4: data.append(0)
    t = json.dumps(j).encode(); t += b' ' * (-len(t) % 4); open(file, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(data)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(data), b'BIN\0') + data); print(file, {m[0]: len(m[4]) // 3 for m in meshes}, len(data) >> 20, 'MB', flush=True)
# Paving: loose cells, each cut to its own shape with worn corners. Red is the stone's own tone, green the worn edge, blue how open it lies, alpha its number.
g = 1.55; pts = [((i + .5 * (j & 1) + rnd.uniform(-.34, .34)) * g, (j + rnd.uniform(-.34, .34)) * g * .9) for i in range(-74, 75) for j in range(-82, 83)]; vo = Voronoi(pts); A = np.array(pts); keep = at(0, A[:, 0], A[:, 1]); wetness = at(3, A[:, 0], A[:, 1]); r = np.hypot(A[:, 0], A[:, 1]); shut = inside(A[:, 0], A[:, 1], -.5); P, N, C, I = [], [], [], []; stones = 0
for i, p in enumerate(pts):
    reg = vo.regions[vo.point_region[i]]
    if keep[i] < .36 + rnd.uniform(-.10, .22) or r[i] < 16.25 or r[i] > 108 or shut[i] or -1 in reg or not reg: continue
    q = np.array([vo.vertices[v] for v in reg]); c = q.mean(0)
    if (np.roll(q[:, 0], 1) * q[:, 1] - q[:, 0] * np.roll(q[:, 1], 1)).sum() < 0: q = q[::-1]
    e = np.roll(q, -1, 0) - q; q = np.concatenate([[a + d * .14, a + d * .5 + np.array([d[1], -d[0]]) * rnd.uniform(-.045, .012), a + d * .86] for a, d in zip(q, e)]) # corners knocked off, sides not quite straight
    out = c + (q - c) * .965; inn = c + (q - c) * (1 - .085 / max(.3, np.linalg.norm(q - c, axis=1).mean())) ; top = rnd.uniform(-.035, .035) - .06 * float(wetness[i] > .4); tx, ty = rnd.uniform(-.028, .028), rnd.uniform(-.028, .028); hgt = lambda v: top + (v[:, 0] - c[0]) * tx + (v[:, 1] - c[1]) * ty; m = len(q); tone, idn = rnd.random(), rnd.random()
    up = np.array([-tx, 1, -ty]); up /= np.linalg.norm(up); b = len(P) and sum(map(len, P)); X = lambda v, h: np.stack([v[:, 0], np.broadcast_to(h, m), v[:, 1]], 1); T_, B_, S_ = X(inn, hgt(inn)), X(out, hgt(out) - .055), X(out, -.32); d = out - c; d /= np.linalg.norm(d, axis=1)[:, None]; side = np.stack([d[:, 0], np.zeros(m), d[:, 1]], 1)
    P += [np.array([[c[0], top, c[1]]]), T_, T_, B_, B_, S_]; bev = side * .72 + up * .70; bev /= np.linalg.norm(bev, axis=1)[:, None]; N += [up[None], np.repeat(up[None], m, 0), bev, bev, side, side]; col = lambda k, e_, o: np.tile([tone, e_, o, idn], (k, 1)); C += [col(1, 0, 1), col(m, .12, 1), col(m, 1, 1), col(m, .8, .62), col(m, 0, .45), col(m, 0, 0)]
    k = np.arange(m); k1 = (k + 1) % m; f = [np.stack([np.zeros(m, int), 1 + k1, 1 + k], 1)]
    for s0 in (1 + m, 1 + 3 * m): f += [np.stack([s0 + k, s0 + k1, s0 + m + k], 1), np.stack([s0 + k1, s0 + m + k1, s0 + m + k], 1)]
    I.append(np.concatenate(f) + b); stones += 1
add('flags', np.concatenate(P), np.concatenate(N), np.concatenate(C), np.concatenate(I), 'flags'); print('stones', stones, round(time.time() - t0), 's', flush=True)
# Earth: a soft uneven floor that sinks under water. Out past the shore it slopes away under the sea.
s = .5; m = int(262 / s); X, Y = np.meshgrid((np.arange(m + 1) / m - .5) * 262, (np.arange(m + 1) / m - .5) * 262); R = np.hypot(X, Y); pool = np.clip((at(3, X, Y) - .28) / .40, 0, 1); pool *= (R > 16.6) & (R < 107); pool = gaussian_filter(pool, .8); road = np.clip(at(0, X, Y) / .5, 0, 1); k = np.clip((R - 108) / 20, 0, 1)
Z = -.075 + .10 * lump(X, Y, 3.2) * (1 - road) + .05 * lump(X, Y, 9, 2) - .05 * road - .46 * pool * (.75 + .5 * lump(X, Y, 5, 3)) * (1 - .75 * road) - 3.2 * k * k * (3 - 2 * k); Z = np.where(inside(X, Y, -.3), -.12, Z); Z = np.where(R < 15.4, -.2, Z); gy, gx = np.gradient(Z, s); Nn = np.stack([-gx, np.ones_like(Z), -gy], -1); Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)
q = np.arange((m + 1) ** 2).reshape(m + 1, m + 1); a, b, c, d = q[:-1, :-1], q[:-1, 1:], q[1:, :-1], q[1:, 1:]; mid = R[:-1, :-1] < 130; f = np.stack([np.stack([a, c, b], -1), np.stack([b, c, d], -1)], 2)[mid].reshape(-1, 3); used = np.unique(f); new = np.full(q.size, 0); new[used] = np.arange(len(used))
add('earth', np.stack([X, Z, Y], -1).reshape(-1, 3)[used], Nn.reshape(-1, 3)[used], np.stack([pool, road, np.clip((Z + .5) / .6, 0, 1), np.ones_like(Z)], -1).reshape(-1, 4)[used], new[f], 'earth')
wet = (pool[:-1, :-1] > .12) | (pool[1:, 1:] > .12) | (pool[1:, :-1] > .12) | (pool[:-1, 1:] > .12); from scipy.ndimage import binary_dilation; wet = binary_dilation(wet, iterations=1) & (R[:-1, :-1] < 108); f = np.stack([np.stack([a, c, b], -1), np.stack([b, c, d], -1)], 2)[wet].reshape(-1, 3); used = np.unique(f); new[used] = np.arange(len(used)); flat = np.full_like(Z, -.165)
add('pools', np.stack([X, flat, Y], -1).reshape(-1, 3)[used], np.tile([0, 1, 0], (len(used), 1)), np.stack([pool, np.clip((flat - Z) / .4, 0, 1), np.zeros_like(Z), np.ones_like(Z)], -1).reshape(-1, 4)[used], new[f], 'pools'); write('game/land.glb')
# ---- where things grow: thick in the meadows, thin in the mud, none on stone or in water, a little in the joints
def scatter(count, chance, near=0): x, y = rng.uniform(-106, 106, count), rng.uniform(-106, 106, count); ok = (np.hypot(x, y) < 103) & (rng.random(count) < chance(x, y)) & ~inside(x, y, .12); return x[ok], y[ok]
def meadow(x, y):
    r = np.hypot(x, y); road, mud, sand, pool = [at(i, x, y) for i in range(4)]; c = np.clip(1.15 - road * 2.6, 0, 1) * np.clip(1 - sand * 1.5, 0, 1) * np.clip(1.4 - pool * 3.2, 0, 1) * (1 - .55 * np.clip(mud * (1 - road), 0, 1)); clump = lump(x, y, 1.6, 5); c *= np.clip(.55 + clump * 2.2, .06, 1); return np.where(r < 15.9, np.where(r > 15.2, .5, 0), np.where((road > .3), np.maximum(c, .035), c))
x, y = scatter(260000, meadow); tufts = [[round(float(a), 2), round(float(b), 2), int(rng.integers(360)), round(float(rng.uniform(.72, 1.35)), 2)] for a, b in zip(x, y)]
x, y = scatter(26000, lambda x, y: meadow(x, y) * np.clip((lump(x, y, 1.1, 8) - .10) * 5, 0, .75) * (at(0, x, y) < .2)); lil = [[round(float(a), 2), round(float(b), 2), int(rng.integers(360)), round(float(rng.uniform(.85, 1.35)), 2)] for a, b in zip(x, y)]
for i in range(110): a, q = rnd.uniform(0, math.tau), rnd.choice([7.5, 9.4, 11.4, 13.5, 15.6]); tufts.append([round(math.cos(a) * q, 2), round(math.sin(a) * q, 2), rnd.randrange(360), round(rnd.uniform(.32, .60), 2)])
json.dump(dict(tufts=tufts, lilies=lil), open('game/growth.json', 'w'), separators=(',', ':')); print('tufts', len(tufts), 'lilies', len(lil), round(time.time() - t0), 's', flush=True)
# ---- the plants themselves
import bpy; sys.path.insert(0, '.'); from kit import *; import art, bake
wipe(); art.mats(); os_ = [art.tuft(k, (18, 15, 20)[k], (.62, .72, .52)[k]) for k in range(3)] + [art.lily(k) for k in range(3)]
for i, o in enumerate(os_): o.name = ('tuft_%d' % i) if i < 3 else 'lily_%d' % (i - 3); o.data.name = o.name; me = o.data; ca = me.color_attributes[0]; uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); me.uv_layers.active = uv; [setattr(uv.data[l.index], 'uv', (ca.data[l.index if ca.domain == 'CORNER' else l.vertex_index].color[0], 1.)) for l in me.loops]; print(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), end=' ')
bm = bmesh.new(); lay = art.tone(bm); f = bm.faces.new([bm.verts.new(w) for w in [(-1.2, 0, 0), (-.3, -.5, .1), (.5, -.4, .1), (1.3, 0, 0), (.5, .4, .1), (-.3, .5, .1)]])
for l in f.loops: l[lay] = (.6, .6, 0, 1)
bake.out(os_ + [mesh_obj('fallen', bm, art.MATS['leaf'])], 'game/growth.glb'); print('\ndone', round(time.time() - t0), 's')
