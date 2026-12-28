# The tailor's workshop: a real body with a skeleton, and tools to cut clothes and plate to fit it.
# Space: metres, Z up, facing -Y, the fighter's right hand at -X. Written out as glTF (Y up, facing +Z) with animations.
import json, os, struct, math, numpy as np
C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
R = np.random.default_rng(3)
def unit(a): return a / np.maximum(1e-9, np.linalg.norm(a, axis=-1, keepdims=True))
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rotv(ax, a): # rotation about an axis
    x, y, z = unit(np.asarray(ax, float)); c, s = math.cos(a), math.sin(a); t = 1 - c
    return np.array([[t * x * x + c, t * x * y - s * z, t * x * z + s * y], [t * x * y + s * z, t * y * y + c, t * y * z - s * x], [t * x * z - s * y, t * y * z + s * x, t * z * z + c]])
_g = np.random.default_rng(9).random((32, 32, 32))
def noise(p, f=1.0, o=0.0): # smooth value noise in -1..1
    p = np.asarray(p, float) * f + o; i = np.floor(p).astype(int); t = p - i; t = t * t * (3 - 2 * t); v = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): v = v + _g[(i[..., 0] + a) % 32, (i[..., 1] + b) % 32, (i[..., 2] + c) % 32] * (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
    return v * 2 - 1
def fnoise(p, f=1.0, o=0.0): return noise(p, f, o) * .6 + noise(p, f * 2.1, o + 5) * .3 + noise(p, f * 4.3, o + 9) * .15
def vnormals(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, F[:, k], n)
    return unit(N)
def smooth(P, F, it, keep=None, lam=.55):
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); d = np.bincount(E.ravel(), minlength=len(P))[:, None]; P = P.copy()
    for _ in range(it):
        S = np.zeros_like(P); np.add.at(S, E[:, 0], P[E[:, 1]]); np.add.at(S, E[:, 1], P[E[:, 0]]); Q = P + (S / np.maximum(1, d) - P) * lam; P = Q if keep is None else np.where(keep[:, None], P, Q)
    return P
class Skin:
    def __init__(s, body):
        z = np.load(body); s.names = [n.replace('Bip01 ', '') for n in z['names']]; s.par = list(z['par']); s.JR = [r for r in z['R']]; s.JP = [p for p in z['P']]
        s.clean = 0; V, W, F, UV, H = z['V'], np.nan_to_num(z['W']), z['F'], z['UV'], z['head']
        k = np.round(V * 5000).astype(int); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); V, W, F = V[first], W[first], inv[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, UV, H = F[ok], UV[ok], H[ok]
        s.fix_orphans(V, W); s.P0, s.F0, s.UV0, s.H0, s.W0 = V, F, UV, H, W
        s.P, s.F, s.UV, s.H, s.W = V, F, UV, H, W; s.subdivide(); s.params(); s.parts = {}; s.anims = {}; s.chains = []
    def fix_orphans(s, V, W):
        bad = W.sum(1) < .5
        if bad.any():
            g = np.where(~bad)[0]
            for i in np.where(bad)[0]: W[i] = W[g[np.argmin(((V[g] - V[i]) ** 2).sum(1))]]
    def j(s, n): return s.names.index(n)
    def jp(s, n): return s.JP[s.j(n)]
    def joint(s, name, parent, pos, rot=None): s.names.append(name); s.par.append(s.j(parent)); s.JP.append(np.array(pos, float)); s.JR.append(np.eye(3) if rot is None else np.array(rot)); return len(s.names) - 1
    def subdivide(s): # one round of Phong tessellation: smooth outlines from a game-resolution body
        P, F, W = s.P, s.F, s.W; N = vnormals(P, F); E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.ravel(); a, b = u[:, 0], u[:, 1]; m = (P[a] + P[b]) / 2
        pa = m - N[a] * ((m - P[a]) * N[a]).sum(1, keepdims=True); pb = m - N[b] * ((m - P[b]) * N[b]).sum(1, keepdims=True); m = m * .3 + (pa + pb) * .35
        n, k = len(P), len(F); ab, bc, ca = inv[:k] + n, inv[k:2 * k] + n, inv[2 * k:] + n; s.P = np.concatenate([P, m]); s.W = np.concatenate([W, (W[a] + W[b]) / 2])
        A, B, D = F.T; U = s.UV; uab, ubc, uca = (U[:, 0] + U[:, 1]) / 2, (U[:, 1] + U[:, 2]) / 2, (U[:, 2] + U[:, 0]) / 2
        s.F = np.concatenate([np.stack(q, 1) for q in ((A, ab, ca), (ab, B, bc), (ca, bc, D), (ab, bc, ca))]); s.UV = np.concatenate([np.stack(q, 1) for q in ((U[:, 0], uab, uca), (uab, U[:, 1], ubc), (uca, ubc, U[:, 2]), (uab, ubc, uca))]); s.H = np.tile(s.H, 4)
    def params(s): # where on the body each point is: how far along an arm or leg, and which part it belongs to
        P = s.P; W = s.W; n = s.names; s.N = vnormals(P, s.F); g = lambda f: W[:, [i for i, x in enumerate(n) if f(x)]].sum(1)
        s.arm = {}; s.leg = {}; s.la, s.ll = np.zeros(len(P)), np.zeros(len(P)); s.ta, s.tl = np.full(len(P), -1.), np.full(len(P), -1.)
        for sd in 'LR':
            a = g(lambda x: x.startswith(sd + ' ') and any(k in x for k in ('Arm', 'arm', 'Hand', 'Finger'))); l = g(lambda x: x.startswith(sd + ' ') and any(k in x for k in ('Thigh', 'Calf', 'Foot', 'Toe')))
            def along(q):
                pts = [s.jp(f'{sd} {x}') for x in q]; best = np.full(len(P), 1e9); t = np.zeros(len(P))
                for i in range(len(pts) - 1):
                    d = pts[i + 1] - pts[i]; L = d @ d; k = (P - pts[i]) @ d / L; kc = np.clip(k, 0 if i else -9, 1 if i < len(pts) - 2 else 9); D = np.linalg.norm(P - pts[i] - d * kc[:, None], axis=1); m = D < best; best = np.where(m, D, best); t = np.where(m, i + kc, t)
                return t
            ta, tl = along(('UpperArm', 'Forearm', 'Hand', 'Finger2')), along(('Thigh', 'Calf', 'Foot')); s.arm[sd], s.leg[sd] = a, l; m = a > .05; s.ta[m] = ta[m]; m = l > .05; s.tl[m] = tl[m]
        s.isarm = s.arm['L'] + s.arm['R']; s.isleg = s.leg['L'] + s.leg['R']; s.ishead = g(lambda x: x in ('Head',)); s.isneck = g(lambda x: x == 'Neck'); s.z = P[:, 2]
        s.torso = 1 - np.clip(s.isarm + s.isleg + s.ishead, 0, 1)
    def inflate(s, d): s.P = s.P + s.N * d[:, None]; s.N = vnormals(s.P, s.F) # d per vertex, metres
    def add(s, mat, V, N, UV, F, J=None, W=None, col=None, joint=None):
        V = np.asarray(V, float); q = np.zeros((len(V), 2))
        if W is not None and W.shape[1] == len(s.names) + 2: W, q = W[:, :-2], W[:, -2:] # the last two say where on which sheet of cloth
        if joint is not None: J = np.zeros((len(V), 4), int); J[:, 0] = s.j(joint) if isinstance(joint, str) else joint; W = np.tile([1., 0, 0, 0], (len(V), 1))
        elif J is None: o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); J, W = o, w / np.maximum(1e-9, w.sum(1, keepdims=True))
        assert len(W) == len(V) == len(J), (mat, len(V), len(W)) # one short list shifts the weights of everything after it
        p = s.parts.setdefault(mat, dict(v=[], n=[], u=[], f=[], j=[], w=[], c=[], q=[], k=0)); col = np.tile([1., 0, 0, 1], (len(V), 1)) if col is None else col
        for a, b in zip('vnufjwcq', (V, unit(np.asarray(N, float)), np.asarray(UV, float), np.asarray(F).reshape(-1, 3) + p['k'], J, W, col, q)): p[a].append(b)
        p['k'] += len(V)
    # ---- cutting ----
    def cut(s, P, F, f, attrs): # keep the part of a mesh where f > 0, with clean edges. attrs: per vertex arrays. returns edge segments too
        k = f[F] > 0; n = k.sum(1); full = F[n == 3]; idx = [np.nonzero(n == 3)[0]]; new = {}; base = len(P); ea, eb, et = [], [], []; tris, src, seg = [], [], []
        def mid(a, b):
            q = (min(a, b), max(a, b))
            if q not in new: new[q] = base + len(ea); t = np.clip(f[a] / (f[a] - f[b]), .02, .98); ea.append(a); eb.append(b); et.append(t)
            return new[q]
        for t in np.nonzero((n == 1) | (n == 2))[0]:
            v = list(F[t]); kk = list(k[t])
            while not (kk[0] and not kk[2]) if n[t] == 2 else not kk[0]: v = v[1:] + v[:1]; kk = kk[1:] + kk[:1]
            a, b, c = v
            if n[t] == 1: x, y = mid(a, b), mid(a, c); tris.append((a, x, y)); src.append(t); seg.append((x, y))
            else: x, y = mid(b, c), mid(a, c); tris += [(a, b, x), (a, x, y)]; src += [t, t]; seg.append((x, y))
        ea, eb, et = np.array(ea, int), np.array(eb, int), np.array(et)[:, None] if len(et) else np.zeros((0, 1)); out = [np.concatenate([A, A[ea] * (1 - et) + A[eb] * et]) for A in [P] + attrs]
        return out, np.concatenate([full, np.array(tris, int).reshape(-1, 3)]), np.array(seg, int).reshape(-1, 2)
    def chains_of(s, seg):
        nx = {a: b for a, b in seg}; st = set(nx) - set(nx.values()); out = []; seen = set()
        for a in list(st) + list(nx):
            if a in seen: continue
            c = [a]; seen.add(a)
            while c[-1] in nx and nx[c[-1]] not in seen: c.append(nx[c[-1]]); seen.add(c[-1])
            loop = nx.get(c[-1]) == a; out.append((c, loop))
        return [q for q in out if len(q[0]) > 2]
    def emit(s, mat, P, F, W, uv, thick=.006, rim=None, seg=None, wear=0.0, N=None, inner=None, tint=0.0):
        """Write a sheet: outside, inside, the edge between, and a rim (material, radius) along the cut."""
        u = np.unique(F); m = np.full(len(P), -1); m[u] = np.arange(len(u)); F2 = m[F]; P2, W2, U2 = P[u], W[u], uv[u]; N2 = vnormals(P2, F2) if N is None else unit(N[u]); col = np.tile([1., wear, tint, 1], (len(P2), 1))
        s.add(mat, P2, N2, U2, F2, W=W2, col=col)
        if thick: s.add(inner or mat, P2 - N2 * thick, -N2, U2, F2[:, ::-1], W=W2, col=col * [.55, 1, 1, 1])
        if seg is not None and len(seg) and thick:
            for c, loop in s.chains_of(seg):
                c = m[np.array(c)]; c = np.r_[c, c[:1]] if loop else c; p = P2[c]; T = unit(np.gradient(p, axis=0)); O = np.cross(T, N2[c]); q = np.concatenate([p, p - N2[c] * thick]); n = len(c); i = np.arange(n - 1); f = np.concatenate([np.stack([i, i + n, i + 1], 1), np.stack([i + 1, i + n, i + n + 1], 1)])
                L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] * 2; e = np.cross(P2[f[:, 0] % 1] * 0 + 0, [0, 0, 1]); s.add(mat, q, np.concatenate([O, O]), np.concatenate([np.stack([L, L * 0], 1), np.stack([L, L * 0 + .02], 1)]), f, W=np.concatenate([W2[c], W2[c]]), col=np.tile([.9, 1, tint, 1], (2 * n, 1))); s.add(mat, q, np.concatenate([O, O]), np.concatenate([np.stack([L, L * 0], 1), np.stack([L, L * 0 + .02], 1)]), f[:, ::-1], W=np.concatenate([W2[c], W2[c]]), col=np.tile([.9, 1, tint, 1], (2 * n, 1)))
                if rim:
                    q = np.arange(0, n - (1 if loop else 0), 2 if n > 24 else 1); q = np.r_[q, q[:1]] if loop else np.r_[q, n - 1] if q[-1] != n - 1 else q; s.tube(p[q] - N2[c][q] * thick * .4, rim[1], rim[0], W=W2[c][q], sides=5, closed=loop, wear=.8)
    def shell(s, mat, f, off, relax=0, thick=.006, rim=None, fold=0.0, ff=9.0, stretch=(1, 1, .35), scale=2.4, inner=None, wear=0.0, tint=0.0, warp=None, seed=0.0, drape=0.0, bridge=True):
        """Clothing: the body itself, grown outwards by `off`, wrinkled, and cut where f says so."""
        f = np.minimum(f, 1.); keep = np.any(f[s.F] > 0, 1); F, UV = s.F[keep], s.UV[keep]; P = s.P
        if relax: P = np.where((f > -.3)[:, None], smooth(P, F, relax), P); 
        N = vnormals(P, F); off = np.broadcast_to(off, len(P)); 
        if relax and bridge: off = off + np.maximum(0, ((s.P - P) * N).sum(1)) # never sink into the flesh it covers
        if fold: off = off + fold * (np.abs(noise(P * stretch, ff, seed)) * 1.6 + .5 * noise(P * stretch, ff * 2.3, seed + 4) - .4)
        P = P + N * off[:, None]
        if drape: # heavy cloth hangs from the widest point instead of clinging
            m = (s.torso > .5) & (s.isleg < .5); zs = np.linspace(s.P[m][:, 2].min(), s.P[m][:, 2].max(), 28); hx, y0, y1 = [], [], []
            for z in zs: b = m & (np.abs(s.P[:, 2] - z) < .03); hx.append(np.abs(P[b][:, 0]).max() if b.any() else hx[-1]); y0.append(P[b][:, 1].min() if b.any() else y0[-1]); y1.append(P[b][:, 1].max() if b.any() else y1[-1])
            g = lambda v: np.interp(P[:, 2], zs, np.convolve(np.pad(v, 3, mode='edge'), np.ones(7) / 7, 'valid')); HX, Y0, Y1 = g(hx), g(y0), g(y1); yc, hy = (Y0 + Y1) / 2, (Y1 - Y0) / 2; r = np.sqrt((P[:, 0] / HX) ** 2 + ((P[:, 1] - yc) / hy) ** 2); k_ = drape * s.torso * sm(.35, .6, r) * sm(s.jp('Neck')[2] + .02, s.jp('Neck')[2] - .12, P[:, 2]); t = 1 + (1 / np.maximum(r, .3) - 1) * np.where(r < 1, k_, 0); P = np.stack([P[:, 0] * t, yc + (P[:, 1] - yc) * t, P[:, 2]], 1)
        if warp is not None: P = warp(P)
        # corners with different texture coordinates become separate vertices only now
        key = np.concatenate([F.reshape(-1, 1), np.round(UV.reshape(-1, 2) * 4096).astype(int)], 1); u, inv = np.unique(key, axis=0, return_inverse=True); o = u[:, 0]; NN = vnormals(P, F)
        (P2, W2, U2, N2), F2, seg = s.cut(P[o], inv.reshape(-1, 3), f[o], [s.W[o], u[:, 1:] / 4096 * scale, NN[o]])
        s.emit(mat, P2, F2, W2, U2, thick, rim, seg, wear, N2, inner, tint); return P
    def near(s, P): # weights of the closest body point, for things that sit on it
        out = np.empty((len(P), s.W.shape[1]))
        for i in range(0, len(P), 400): out[i:i + 400] = s.W[np.argmin(((np.asarray(P)[i:i + 400, None] - s.P[None]) ** 2).sum(-1), 1)]
        return out
    def full(s, W): return np.pad(W, ((0, 0), (0, len(s.names) - W.shape[1]))) if W.shape[1] < len(s.names) else W
    def tube(s, P, r, mat, joint=None, W=None, sides=8, closed=False, wear=.3, flat=1.0, scale=2.0, up=(0, 0, 1.), twist=0.0, ridge=0.0, col=None):
        P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), n); T = unit(np.gradient(P, axis=0)) if not closed else unit(np.roll(P, -1, 0) - np.roll(P, 1, 0) + 1e-9)
        if closed: T[0] = T[-1] = unit(P[1] - P[-2])
        u = np.array(up, float); u = np.array([1., 0, 0]) if abs(T[0] @ u) > .95 else u; U = unit(np.cross(T[0], u)); V, NN, UV = [], [], []; L = 0
        for i in range(n):
            U = unit(U - T[i] * (U @ T[i])); Q = np.cross(T[i], U); L += np.linalg.norm(P[i] - P[i - 1]) if i else 0
            a = np.arange(sides + 1) / sides * 2 * math.pi + twist * L; rr = r[i] * (1 + ridge * np.cos(a * 5)); d = np.cos(a)[:, None] * U + np.sin(a)[:, None] * Q; V.append(P[i] + (np.cos(a) * rr)[:, None] * U + (np.sin(a) * rr * flat)[:, None] * Q); NN.append(np.cos(a)[:, None] * U * flat + np.sin(a)[:, None] * Q); UV.append(np.stack([np.arange(sides + 1) / sides * 6.28 * r.max() * scale, np.full(sides + 1, L * scale)], 1))
        V, NN, UV = map(np.concatenate, (V, NN, UV)); a = (np.arange(n - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel(); b = a + sides + 1; F = np.concatenate([np.stack([a, a + 1, b], 1), np.stack([a + 1, b + 1, b], 1)])
        c = np.tile([1., wear, 0, 1], (len(V), 1)) if col is None else np.repeat(col, sides + 1, 0)
        if joint is not None: s.add(mat, V, NN, UV, F, joint=joint, col=c)
        else: s.add(mat, V, NN, UV, F, W=np.repeat(s.full(W if W is not None else s.near(P)), sides + 1, 0), col=c)
    def lathe(s, prof, mat, joint, at=(0, 0, 0), rot=None, sides=20, scale=2.0, wear=.3, W=None, squash=(1, 1), flute=0.0, nf=8, col=None): # a profile of (radius, height) spun about its own Z
        pr = np.array(prof, float); pr = pr[::-1] if (np.diff(pr[:, 1]) * (pr[1:, 0] + pr[:-1, 0])).sum() < 0 else pr; a = np.arange(sides + 1) / sides * 2 * math.pi; M = np.eye(3) if rot is None else rot; n = len(pr); T = np.gradient(pr, axis=0); fl = 1 + flute * np.cos(a * nf)
        V = np.stack([pr[:, :1] * np.cos(a) * fl * squash[0], pr[:, :1] * np.sin(a) * fl * squash[1], np.repeat(pr[:, 1:], sides + 1, 1)], -1); N = np.stack([T[:, 1:] * np.cos(a), T[:, 1:] * np.sin(a), np.repeat(-T[:, :1], sides + 1, 1)], -1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
        UV = np.stack(np.broadcast_arrays(a[None] * max(.02, pr[:, 0].max()) * scale, L[:, None] * scale), -1); i = (np.arange(n - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel(); b = i + sides + 1; F = np.concatenate([np.stack([i, i + 1, b], 1), np.stack([i + 1, b + 1, b], 1)])
        V = V.reshape(-1, 3) @ M.T + np.array(at); c = np.tile([1., wear, 0, 1] if col is None else col, (len(V), 1))
        s.add(mat, V, N.reshape(-1, 3) @ M.T, UV.reshape(-1, 2), F, joint=joint, W=None if W is None else s.full(np.repeat(W, len(V), 0)), col=c)
    def grid(s, mat, fn, nu, nv, joint=None, W=None, thick=.006, rim=None, cut=None, scale=2.0, wear=.2, inner=None, closed=False, tint=0.0):
        """A sheet from a formula fn(u, v) -> position. W(u, v) gives weights, cut(u, v, p) trims the edges."""
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); P = np.asarray(fn(u.ravel(), v.ravel()), float); q = P.reshape(nv, nu, 3)
        su = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[nv // 2], axis=0), axis=1))]; sv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, nu // 2], axis=0), axis=1))]; UV = np.stack(np.meshgrid(su, sv), -1).reshape(-1, 2) * scale
        i = (np.arange(nv - 1)[:, None] * nu + np.arange(nu - 1)).ravel(); F = np.concatenate([np.stack([i, i + nu, i + 1], 1), np.stack([i + 1, i + nu, i + nu + 1], 1)])
        w = np.eye(len(s.names))[[s.j(joint)] * len(P)] if joint is not None else s.full(W(u.ravel(), v.ravel()) if callable(W) else s.near(P))
        e = lambda x: np.minimum(x, 1 - x); f = np.full(len(P), 1.) if cut is None else cut(u.ravel(), v.ravel(), P)
        N = vnormals(P, F)
        if closed: M = N.reshape(nv, nu, 3); m = unit(M[:, 0] + M[:, -1]); M[:, 0] = m; M[:, -1] = m; N = M.reshape(-1, 3)
        (P2, W2, U2, N2), F2, seg = s.cut(P, F, f, [w, UV, N]); s.emit(mat, P2, F2, W2, U2, thick, rim, seg, wear, N2, inner, tint)
        if rim and cut is None and not closed: idx = np.arange(nu * nv).reshape(nv, nu); b = np.r_[idx[0], idx[1:, -1], idx[-1, -2::-1], idx[-2::-1, 0]]; s.tube(P[b], rim[1], rim[0], W=w[b], sides=6, closed=True, wear=.8)
        elif rim and closed:
            for k in (0, nv - 1): b = np.arange(nu) + k * nu; s.tube(P[b], rim[1], rim[0], W=w[b], sides=6, closed=True, wear=.8)
    def put(s, mat, V, N, UV, F, M, at, joint, wear=.3): s.add(mat, np.asarray(V) @ np.asarray(M).T + at, np.asarray(N) @ np.linalg.inv(M), UV, F if np.linalg.det(M) > 0 else np.asarray(F)[:, ::-1], joint=joint, col=np.tile([1., wear, 0, 1], (len(V), 1)))
    def skin(s, body='skin', head='face', show=None, scale=1.0): # the body itself, only where it can be seen
        f = np.ones(len(s.P)) if show is None else show
        for m, on in ((body, ~s.H), (head, s.H)):
            k = on & np.any(f[s.F] > 0, 1); F, UV = s.F[k], s.UV[k]
            if not len(F): continue
            key = np.concatenate([F.reshape(-1, 1), np.round(UV.reshape(-1, 2) * 8192).astype(int)], 1); u, inv = np.unique(key, axis=0, return_inverse=True); s.add(m, s.P[u[:, 0]], s.N[u[:, 0]], u[:, 1:] / 8192, inv.reshape(-1, 3), W=s.W[u[:, 0]])
    def rope(s, tops, name, parent, seglen, n): # hanging chains of joints that cloth and hair follow. tops: start points; dirs down
        ids = []
        for k, (p, d) in enumerate(tops):
            row = []; pr = parent
            for i in range(n + 1): nm = f'{name}{k}_{i}'; row.append(s.joint(nm, pr, np.asarray(p) + (d(i / n) if callable(d) else np.asarray(d) * seglen * i))); pr = nm
            ids.append(row); s.chains.append([f'{name}{k}_0', f'{name}{k}_{n}', name])
        return ids
    # ---- occlusion baked into the vertices: creases and undersides go dark ----
    def bake(s, rays=20, dist=.35):
        import bpy; from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        V, F, k = [], [], 0
        for p in s.parts.values(): v = np.concatenate(p['v']); V.append(v); F.append(np.concatenate(p['f']) + k); k += len(v)
        V = np.concatenate(V); T = BVHTree.FromPolygons(V.tolist(), np.concatenate(F).tolist()); g = np.random.default_rng(1); D = unit(g.normal(size=(rays * 2, 3)))
        for p in s.parts.values():
            v, n = np.concatenate(p['v']), np.concatenate(p['n']); c = np.concatenate(p['c']); key = np.round(np.concatenate([v * 160, n * 3], 1)).astype(int); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); ao = np.zeros(len(fi))
            for q, i in enumerate(fi):
                a, m = v[i] + n[i] * .006, n[i]; h = 0; tot = 0
                for d in D[(D @ m) > .1][:rays]: tot += 1; r = T.ray_cast(a.tolist(), d.tolist(), dist); h += (1 - r[3] / dist) if r[0] is not None else 0
                ao[q] = 1 - h / max(1, tot)
            c[:, 0] *= np.clip(ao[inv.ravel()], 0, 1) ** 1.3; p['c'] = [c]
    def tris(s): return {m: sum(len(f) for f in p['f']) for m, p in s.parts.items()}
    # ---- moving ----
    def write(s, path, extra=None):
        buf = bytearray(); views, acc = [], []
        def put(a, typ, ct, target=None, mm=False, norm=False):
            while len(buf) % 4: buf.append(0)
            v = dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes); views.append(dict(v, target=target) if target else v); buf.extend(a.tobytes()); d = dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=typ)
            if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
            if norm: d['normalized'] = True
            acc.append(d); return len(acc) - 1
        J = len(s.names); GR = [C @ r for r in s.JR]; GP = [C @ p for p in s.JP]; f32 = np.float32; ib = np.zeros((J, 4, 4), f32)
        for i in range(J): ib[i, :3, :3] = GR[i].T; ib[i, :3, 3] = -GR[i].T @ GP[i]; ib[i, 3, 3] = 1
        nodes = []
        for i in range(J):
            p = s.par[i]; r = GR[i] if p < 0 else GR[p].T @ GR[i]; t = GP[i] if p < 0 else GR[p].T @ (GP[i] - GP[p]); nodes.append(dict(name=s.names[i].replace(' ', '_'), rotation=quat(r).tolist(), translation=t.tolist()))
        for i in range(J): c = [k for k in range(J) if s.par[k] == i]; nodes[i].update(dict(children=c) if c else {})
        pr = []; mats = list(s.parts)
        for m, p in s.parts.items():
            v, n, u, f, jj, w, c, uq = (np.concatenate(p[k]) for k in 'vnufjwcq')
            pr.append(dict(attributes=dict(POSITION=put((v @ C.T).astype(f32), 'VEC3', 5126, 34962, True), NORMAL=put((unit(n) @ C.T).astype(f32), 'VEC3', 5126, 34962), TEXCOORD_0=put(u.astype(f32), 'VEC2', 5126, 34962), COLOR_0=put((np.clip(c, 0, 1) * 255).astype(np.uint8), 'VEC4', 5121, 34962, False, True), JOINTS_0=put(jj.astype(np.uint8), 'VEC4', 5121, 34962), WEIGHTS_0=put(w.astype(f32), 'VEC4', 5126, 34962), **(dict(TEXCOORD_1=put(uq.astype(f32), 'VEC2', 5126, 34962)) if uq.any() else {})), indices=put(f.astype(np.uint32).reshape(-1, 1), 'SCALAR', 5125, 34963), material=mats.index(m)))
        roots = [i for i in range(J) if s.par[i] < 0]; nodes.append(dict(name='body', mesh=0, skin=0)); an = []
        for name, (T, RR, X) in s.anims.items(): # T times, RR[frame][joint] world rotations, X root positions
            ti = put(np.array(T, f32).reshape(-1, 1), 'SCALAR', 5126, None, True); sa, ch = [], []
            for i in range(J):
                if RR.get(s.names[i]) is None: continue
                q = [];
                for k in range(len(T)): r = RR[s.names[i]][k]; p = s.par[i]; r = C @ r if p < 0 else (RR[s.names[p]][k]).T @ r; x = quat(r); x = -x if q and x @ q[-1] < 0 else x; q.append(x)
                sa.append(dict(input=ti, output=put(np.array(q, f32), 'VEC4', 5126))); ch.append(dict(sampler=len(sa) - 1, target=dict(node=i, path='rotation')))
            sa.append(dict(input=ti, output=put((np.array(X) @ C.T).astype(f32), 'VEC3', 5126))); ch.append(dict(sampler=len(sa) - 1, target=dict(node=roots[0], path='translation'))); an.append(dict(name=name, samplers=sa, channels=ch))
        while len(buf) % 4: buf.append(0)
        d = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=roots + [len(nodes) - 1])], nodes=nodes, meshes=[dict(name='body', primitives=pr)], skins=[dict(joints=list(range(J)), inverseBindMatrices=put(ib.transpose(0, 2, 1), 'MAT4', 5126))], materials=[dict(name=m) for m in mats], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])
        if an: d['animations'] = an
        while len(buf) % 4: buf.append(0)
        d['buffers'][0]['byteLength'] = len(buf); j = json.dumps(d).encode(); j += b' ' * (-len(j) % 4)
        if getattr(s, 'sheets', None): open(os.path.join(os.path.dirname(path), '../cloth_%s.json' % os.path.basename(path)[:-4]), 'w').write(json.dumps(s.sheets, indent=1) + '\n')
        open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(buf)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(buf), 0x004E4942) + buf)
def quat(m):
    t = np.trace(m)
    if t > 0: s = math.sqrt(t + 1) * 2; q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, .25 * s]
    else:
        i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2; q = [0, 0, 0, 0]; q[i] = .25 * s; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s
    return unit(np.array(q, float))
