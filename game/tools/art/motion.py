# Motion: captured idles and runs, with weapons carried properly, and fighting poses authored as body targets and solved to fit.
import math, numpy as np
from skin import unit, rotv, sm
FING = ['Finger0', 'Finger01', 'Finger02'] + [f'Finger{i}{j}' for i in '1234' for j in ('', '1', '2')]
class Mover:
    def __init__(s, sk, grip='both'):
        s.s = sk; s.n = [n for n in sk.names if n in sk.names[:52]]; s.par = {n: (sk.names[sk.par[i]] if sk.par[i] >= 0 else None) for i, n in enumerate(sk.names[:52])}; s.R0 = {n: sk.JR[i] for i, n in enumerate(sk.names[:52])}; s.P0 = {n: sk.JP[i] for i, n in enumerate(sk.names[:52])}
        s.off = {n: (s.R0[p].T @ (s.P0[n] - s.P0[p]) if p else None) for n, p in s.par.items()}; s.H = {}
        for d in 'LR': s.H[d] = s.frame(s.P0[f'{d} Finger2'] - s.P0[f'{d} Hand'], s.P0[f'{d} Finger1'] - s.P0[f'{d} Finger4']) # along the hand, across the grip
    @staticmethod
    def frame(a, b): a = unit(a); b = unit(b - a * (a @ b)); return np.stack([a, b, np.cross(a, b)], 1)
    def solve(s, RR, X): # world positions from world rotations
        P = {}
        for n in s.n: p = s.par[n]; P[n] = np.array(X, float) if p is None else P[p] + RR[p] @ s.off[n]
        return P
    def under(s, RR, top, M): # turn a joint and everything under it
        for n in s.n:
            q = n
            while q and q != top: q = s.par[q]
            if q: RR[n] = M @ RR[n]
    def limb(s, RR, X, a, b, c, goal, pole, pole0): # two-bone reach
        P = s.solve(RR, X); A = P[a]; l1 = np.linalg.norm(s.P0[b] - s.P0[a]); l2 = np.linalg.norm(s.P0[c] - s.P0[b]); d = goal - A; L = np.clip(np.linalg.norm(d), abs(l1 - l2) + .02, (l1 + l2) * .995); d = unit(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); pl = unit(pole - d * (d @ pole)); K = A + d * x + pl * h; E = A + d * L
        for (n, p, q, r0) in ((a, A, K, s.P0[b] - s.P0[a]), (b, K, E, s.P0[c] - s.P0[b])): RR[n] = s.frame(q - p, pl) @ s.frame(r0, pole0).T @ s.R0[n]
        return E
    def hand(s, RR, d, along, across, curl, w=1.0):
        h = f'{d} Hand'; b = unit(np.asarray(across, float)); a = unit(along - b * (along @ b)); M = np.stack([a, b, np.cross(a, b)], 1) @ s.H[d].T; RR[h] = M @ s.R0[h]; s.fingers(RR, d, curl)
    def fingers(s, RR, d, curl):
        h = f'{d} Hand'; M = RR[h] @ s.R0[h].T; ax = s.H[d][:, 1]; sg = 1 if d == 'L' else -1
        # curl towards the palm: the side the thumb folds to
        palm = np.cross(s.H[d][:, 0], s.H[d][:, 1]); th = s.P0[f'{d} Finger02'] - s.P0[h]; palm = palm if palm @ th > 0 else -palm; ax = np.cross(s.H[d][:, 0], palm)
        for f in FING:
            n = f'{d} {f}'
            if n not in s.R0: continue
            t = f[6]; k = len(f) - 6
            a = (.35 * k * curl if t == '0' else [0, 1.05, 2.25, 2.95][k] * curl) ; RR[n] = M @ rotv(ax if t != '0' else ax * .4 + s.H[d][:, 0] * .9 * (1 if (np.cross(s.H[d][:, 0], th) @ palm) > 0 else -1), a) @ s.R0[n]
    def pose(s, q):
        """q: hip (offset), yaw, lean, side, twist (chest), head (yaw, pitch), hands R/L (position from chest, along, grip axis, curl), feet R/L."""
        RR = {n: r.copy() for n, r in s.R0.items()}; X = s.P0['Pelvis'] + q['hip']; H = rotv([0, 0, 1], q['yaw']) @ rotv([1, 0, 0], q['lean'] * .35) @ rotv([0, 1, 0], q['side'] * .4); s.under(RR, 'Pelvis', H)
        for b in ('Spine', 'Spine1', 'Spine2'): s.under(RR, b, H @ rotv([0, 0, 1], q['twist'] / 3) @ rotv([1, 0, 0], q['lean'] * .3) @ rotv([0, 1, 0], q['side'] * .3) @ H.T)
        s.under(RR, 'Neck', rotv([0, 0, 1], (q['look'] - q['yaw'] - q['twist']) * .8) @ rotv(H[:, 0], q['nod'] - q['lean'] * .9)); return s.reach(RR, X, q)
    def reach(s, RR, X, q, feet=True):
        up = np.array([0, 0, 1.]); fw = np.array([0, -1., 0]); S = RR['Spine2'] @ s.R0['Spine2'].T
        for d in 'RL':
            k = 'h' + d; sg = -1 if d == 'R' else 1
            if q.get(k) is not None:
                P = s.solve(RR, X); chest = P['Spine2']; g = np.array(q[k]); goal = (chest + S @ (g * [1, 1, 1])) if not q.get('abs') else X + g
                sh = P[f'{d} UpperArm'] - P[f'{d} Clavicle']; want = goal - P[f'{d} Clavicle']; ax = np.cross(unit(sh), unit(want)); an = math.asin(min(1, np.linalg.norm(ax))) * .22; s.under(RR, f'{d} Clavicle', rotv(ax, an) if np.linalg.norm(ax) > 1e-4 else np.eye(3))
                pole = S @ np.array(q.get('e' + d, (sg * .7, .5, -.8)), float); a, b, c = f'{d} UpperArm', f'{d} Forearm', f'{d} Hand'; mid = s.P0[b] - (s.P0[a] + s.P0[c]) / 2; s.limb(RR, X, a, b, c, goal, unit(pole), unit(mid))
                P = s.solve(RR, X); fore = unit(P[c] - P[b]); gr = q.get('g' + d); gr = S @ np.array(gr, float) if gr is not None else (RR[b] @ s.R0[b].T @ s.H[d][:, 1]); al = unit(fore * .75 + S @ np.array(q.get('a' + d, (0, 0, 0)), float)); s.hand(RR, d, al, gr, q.get('c' + d, .9))
            else: s.fingers(RR, d, q.get('c' + d, .9))
            if feet and q.get('f' + d) is not None:
                f = np.array(q['f' + d], float); a, b, c = f'{d} Thigh', f'{d} Calf', f'{d} Foot'; ay = f[3] if len(f) > 3 else 0; tip = f[4] if len(f) > 4 else 0; goal = np.array([sg * .13 + f[0], f[1], s.P0[c][2] + f[2]]); kn = rotv(up, ay) @ (fw + np.array([sg * .22, 0, 0])); s.limb(RR, X, a, b, c, goal, kn, unit(s.P0[b] - (s.P0[a] + s.P0[c]) / 2 + fw * .3)); M = rotv(up, ay) @ rotv([1, 0, 0], tip); RR[c] = M @ s.R0[c]; RR[f'{d} Toe0'] = M @ s.R0[f'{d} Toe0']
        return RR, X
    BASE = dict(hip=np.zeros(3), yaw=0., lean=0., side=0., twist=0., look=0., nod=0.)
    def anim(s, name, keys, fps=30, loop=False): # keys: [(time, {changes})]; each key inherits the last. Eased between.
        K = []; cur = dict(s.BASE, fR=(0, 0, 0, 0, 0), fL=(0, 0, 0, 0, 0))
        for t, c in keys: cur = dict(cur, **{k: (tuple(v) + (0,) * (5 - len(v)) if k in ('fR', 'fL') else v) for k, v in c.items()}); K.append((t, cur))
        T = np.arange(0, K[-1][0] + 1e-6, 1 / fps); out = []
        for t in T:
            i = max(0, min(len(K) - 2, sum(t >= k[0] - 1e-9 for k in K) - 1)); a, b = K[i], K[i + 1]; u = np.clip((t - a[0]) / (b[0] - a[0]), 0, 1); e = b[1].get('ease', 's'); u = {'s': u * u * (3 - 2 * u), 'in': u * u, 'out': 1 - (1 - u) ** 2.5, 'l': u}[e]; q = {}
            for k in b[1]:
                x, y = a[1].get(k), b[1][k]
                q[k] = y if x is None or y is None or isinstance(y, (str, bool)) else np.asarray(x, float) * (1 - u) + np.asarray(y, float) * u
            for k in ('yaw', 'lean', 'side', 'twist', 'look', 'nod'): q[k] = float(q[k])
            out.append(s.pose(q))
        s.keep(name, T, out)
    def keep(s, name, T, out): s.s.anims[name] = (T, {n: np.array([o[0][n] for o in out]) for n in s.n}, [o[1] for o in out])
    def mocap(s, name, file, over=None, lean=0.0, drop=0.0, n=None): # over(phase) -> arm targets
        z = np.load(file); RQ, X = z['R'], z['X'].copy(); fps = float(z['fps']); m = len(RQ)
        if 'run' in name: RQ, X = RQ[:-1], X[:-1]; m -= 1
        t = np.arange(m) / m; full = np.load(file)['X']
        for k in (0, 1): X[:, k] -= full[0, k] + (full[-1, k] - full[0, k]) * np.arange(m) / (len(full) - 1); X[:, k] -= X[:, k].mean()
        X[:, 2] += s.P0['Pelvis'][2] - (X[:, 2].mean() if 'idle' in name else X[:, 2].mean() + .045); names = s.n; out = []
        for i in range(m):
            RR = {k: RQ[i][names.index(k)].copy() for k in s.n}
            if lean: s.under(RR, 'Spine', rotv([1, 0, 0], lean)); s.under(RR, 'Neck', rotv([1, 0, 0], -lean * .8))
            q = over(i / m) if over else {}; out.append(s.reach(RR, X[i] + [0, 0, -drop], q, feet=False))
        out.append(out[0]); s.keep(name, np.arange(m + 1) / fps, out)
