
def _tall(u, al, t, sd): return (1 - abs(u) ** 8) * (.98 + .16 * np.sin(al * 1.5 + t * 5 + sd) + .08 * np.sin(al * 3.7 - t * 8))
def fx_mesh(name): return FXM[name][0]
def crest(rr, sd, t, grow=1.):
    p = fx_mesh('g_crest'); u = p['U'][:, 0] * 2 - 1; v = p['U'][:, 1]; a = u * .55; st = lambda e0, e1, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - e0) / (e1 - e0), 0, 1)); up = st(0, .62, v); lip = np.maximum(0, (v - .62) / .38); tall = _tall(u, a * rr, t, sd); r = np.maximum(0, rr - 1.15 * (1 - np.minimum(1, v / .62)) + .62 * np.sin(lip * 1.9)); h = tall * (up * 1.15 - .72 * lip * lip)
    P = np.stack([np.sin(a) * r, (h + .04) * grow, np.cos(a) * r], 1).astype('f4'); return dict(p, P=P)
def vapor(k, come, t, sd):
    p = fx_mesh('w_figure'); o = 1 - k if come else k; y = p['U'][:, 1]; an = p['U'][:, 0] * 6.28318; r0 = .44 + (.17 - .44) * y ** 1.6 + .1 * np.sin(y * 3.14159); wide = (1 + o * 1.1 * (1 - y)) if come else 1 + o * (.15 + 1.3 * y); a = -(o * (1.6 + 1.4 * y) + sd); q = wide * (1 + .10 * np.sin(y * 11 - t * 16 + an * 2)); x, z = np.cos(an) * r0 * q, np.sin(an) * r0 * q; c, s = np.cos(a), np.sin(a)
    return dict(p, P=np.stack([x * c - z * s, y * 2.75 * ((1 - .75 * o * o) if come else 1 + .35 * o) + (0 if come else o * 1.3), x * s + z * c], 1).astype('f4'))
def strip(rows): # rows of (tip, root, k) as the sword leaves them
    P, U, I = [], [], []
    for i, (a, b, k) in enumerate(rows):
        for y in (0, .25, .5, .75, 1): P.append([a[j] + (b[j] - a[j]) * y for j in range(3)]); U.append([k, y])
        if i:
            for q in range(4): v = i * 5 + q; I += [v - 5, v, v - 4, v - 4, v, v + 1]
    n = len(P); return dict(P=np.array(P, 'f4'), N=np.tile([0, 1, 0], (n, 1)).astype('f4'), U=np.array(U, 'f4'), C=np.ones((n, 4), 'f4'), I=np.array(I, 'u4'))
