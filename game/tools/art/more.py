# The Lampwright, the Sea Channeler, the Fossilist, and what lives in the water.
import math, numpy as np
from skin import *
from motion import Mover
PI = math.pi; V3 = lambda *a: np.array(a, float)
def register(B, G):
    globals().update({x: v for x, v in G.items() if x not in ('R',) and not x.startswith('__')}); import skin; globals()['R'] = skin.R; B.update(lamp=lamp, sea=sea, fossil=fossil, levi=levi, angler=angler, trap=trap)
def spiral(k, mat, c, M, r0, turns, joint, tube=.42, grow=2.3, W=1.0, ribs=9, seg=26): # an ammonite: a coiled, ribbed shell
    n = int(turns * seg); t = np.linspace(0, turns, n); g = grow ** (t - turns); a = t * 2 * PI; P = np.stack([np.cos(a) * r0 * g * (1 - tube * .5), np.sin(a) * r0 * g * (1 - tube * .5), a * 0], 1); rr = r0 * g * tube * .62 * (1 + .085 * np.cos(a * ribs)); rr[-1] *= .8
    k.tube(P @ M.T + c, rr, mat, joint=joint, sides=14, wear=.4, flat=.9 * W, up=M @ V3(0, 0, 1)); k.tube((P[-3:] @ M.T + c), rr[-1] * V3(.9, .7, .01), 'black', joint=joint, sides=10)
def lantern(k, at, M, joint, s=1.0, glow='lampglow', frame='brass'):
    f = lambda pr: [(r * s, z * s) for r, z in pr]
    k.lathe(f([(0, -.085), (.045, -.085), (.052, -.075), (.052, -.062), (.04, -.055)]), frame, joint, at, M, 14, wear=.6); k.lathe(f([(.044, .055), (.055, .062), (.05, .075), (.03, .098), (.012, .108), (.012, .125), (0, .128)]), frame, joint, at, M, 14, wear=.6)
    k.lathe(f([(0, -.055), (.02, -.05), (.03, -.01), (.024, .03), (.008, .05), (0, .052)]), glow, joint, at, M, 12)
    for i in range(6): a = i / 6 * 2 * PI; k.tube(np.array([[.047 * math.cos(a), .047 * math.sin(a), -.065], [.052 * math.cos(a), .052 * math.sin(a), 0], [.047 * math.cos(a), .047 * math.sin(a), .065]]) * s @ M.T + at, .0042 * s, frame, joint=joint, sides=5, wear=.8)
    a = np.linspace(0, 2 * PI, 17)[:-1]; k.tube(np.stack([np.cos(a) * .024, a * 0, .148 + np.sin(a) * .024], 1) * s @ M.T + at, .004 * s, frame, joint=joint, sides=5, closed=True, wear=.7)
def hair(k, mat, sel, n, L, c, chains=None, r=.009, gather=(0, .1, -1)): # locks laid over the skull that fall down the back
    pts, nor = k.P[sel], k.N[sel]
    for i in R.integers(0, len(pts), n):
        p, m = pts[i], nor[i]; d = unit(V3(m[0] * .5, .8, -.2 + m[2] * .3) + R.normal(0, .12, 3)); d = unit(d - m * (d @ m)); l = L * R.uniform(.75, 1.2); Q = [p + m * .01]; ph = R.random() * 6
        for q in range(1, 7): # laid along the skull, then falling, never through it or the shoulders
            d = unit(d * .45 + V3((p - c)[0] * 1.2, .1 if q < 3 else .02, -1) * .55 + R.normal(0, .05, 3)); x = Q[-1] + d * l / 6 + V3(.008 * math.sin(ph + q * 1.7), 0, 0); v = x - c; e = np.linalg.norm(v / [.094, .118, .13]); x = c + v * max(1, 1.04 / max(e, .3)) if e < 1.04 else x
            if x[2] < k.nk[2] + .02: x[1] = max(x[1], k.nk[1] + .06 + .35 * (k.nk[2] + .02 - x[2]) if x[2] > k.nk[2] - .12 else k.nk[1] + .11)
            Q.append(x)
        Q = np.array(Q)
        g = R.uniform(.6, 1); W = np.zeros((7, len(k.names))); 
        if chains is not None:
            x = np.argmin([abs(k.JP[row[0]][0] - Q[-1][0]) for row in chains]); row = chains[x]; z = (k.JP[row[0]][2] - Q[:, 2]) / (k.JP[row[0]][2] - k.JP[row[-1]][2]) * (len(row) - 1)
            for q in range(7): (W[q].__setitem__(k.j('Head'), 1) if z[q] < 0 else W[q].__setitem__(row[min(len(row) - 2, int(z[q]))], 1))
        else: W[:, k.j('Head')] = 1
        k.tube(Q, r * np.array([.7, 1, 1, .95, .8, .5, .05]) * R.uniform(.7, 1.2), mat, W=W, sides=5, wear=0, flat=.45, col=np.stack([g * np.linspace(.6, 1, 7), np.zeros(7), np.zeros(7), np.ones(7)], 1))

# ==== the Lampwright: hooded coat, glass-eyed mask, and lanterns hung all over ====
def lamp():
    k = base('m'); k.inflate(np.where(k.ishead > .3, 0, -.006 * k.isarm)); k.params(); M, p = wield(k, 'R'); ML, pl = wield(k, 'L'); pv = k.Pv[2]
    trousers(k, 'linen_dark', .012); boots(k, 'leather', .18, straps=3); gloves(k, 'leather', 1.7); shirt(k, 'leather', 1.9, off=.022, fold=.011, relax=8, drape=.8, collar=.03, slack=.014, thick=.008, rim=('hide', .005)); skirt(k, 'leather', pv + .1, .2, .19, .15, .15, cut=ragged(.09, 9, 2, [(.5, .1, .12), (0, .03, .45)]), amp=.02, folds=8, segs=4, cols=12, thick=.009, scale=1.8)
    skirt(k, 'team_cloth', pv + .09, .27, .178, .14, .12, name='lining', cols=8, segs=3, cut=ragged(.14, 9, 6), amp=.015, tint=1); belt(k, pv + .1, .07, .036); belt(k, pv + .03, .04, .05, 'hide', 'brass', -.35)
    # bandolier with corked bottles
    n = unit(V3(.75, 0, 1)); g = V3(0, 0, k.nk[2] - .26); f = np.minimum(.026 - np.abs((k.P - g) @ n), .42 - k.isarm - k.isneck); k.shell('hide', np.where((k.z < pv + .1) | (k.isleg > .1), -1, f), .044, relax=12, thick=.01, rim=('brass', .003), wear=.4)
    for i in range(6):
        x = -.13 + i * .048; s = np.argmin(np.abs(k.P[:, 0] - x) + np.abs(k.P[:, 2] - (g[2] - x * .75)) + (k.P[:, 1] > 0) * 9); q = k.P[s] + V3(0, -.062, -.012); k.lathe([(0, -.035), (.014, -.035), (.016, -.025), (.016, .012), (.007, .024), (.007, .036), (0, .036)], 'lampglow' if i % 2 else 'brass', 'Spine2' if q[2] > k.jp('Spine2')[2] else 'Spine1', at=q, rot=rotv([0, 1, 0], .6), sides=10, wear=.6)
    mantle(k, 'leather', .13, .045, drop=.55, rag=.035, fold=.016, rim=('hide', .004)); mantle(k, 'team_cloth', .03, .062, drop=.2, rag=.05, fold=.018, seed=4, tint=1)
    hood(k, 'leather', .036, tip=.1, depth=.075, face=.004)
    # a leather mask over nose and mouth, round lit lenses above
    c = k.hd + V3(0, -.012, .1); q = k.P - c; fm = (k.ishead > .4) & (q[:, 1] < .06); mk = lambda f: np.where(fm, f, -1); Pm = k.shell('hide', mk(np.minimum(.1 - q[:, 2], .15 + q[:, 2])), .016, relax=150, bridge=False, thick=.006, wear=.35); k.shell('iron', mk(np.minimum(.012 - np.abs(q[:, 2] - .058), 1)), .025, relax=150, bridge=False, thick=.006, rim=('brass', .0025), wear=.6)
    y = Pm[fm & (np.abs(np.abs(q[:, 0]) - .034) < .012) & (np.abs(q[:, 2] - .012) < .014)][:, 1].min() - .012; y2 = Pm[fm & (np.abs(q[:, 0]) < .02) & (np.abs(q[:, 2] + .058) < .014)][:, 1].min() - .012; F = rotv([1, 0, 0], PI / 2)
    for sg in (-1, 1): e = V3(sg * .034, y + .012, c[2] + .012); F2 = rotv([0, 0, 1], sg * .22) @ F; k.lathe([(0, .016), (.021, .012), (.026, .002)], 'eye', 'Head', at=e, rot=F2, sides=18); k.lathe([(.025, .022), (.033, .019), (.036, 0), (.034, -.03)], 'brass', 'Head', at=e, rot=F2, sides=18, wear=.7)
    F3 = rotv([1, 0, 0], PI / 2 + .35); k.lathe([(0, .062), (.022, .06), (.03, .05), (.031, .02), (.036, .018), (.038, -.01)], 'brass', 'Head', at=V3(0, y2 + .012, c[2] - .058), rot=F3, sides=18, wear=.6)
    for i in range(6): k.lathe([(0, .065), (.004, .064), (.004, .058)], 'black', 'Head', at=V3(0, y2 + .012, c[2] - .058) + F3 @ V3(.013 * math.cos(i * PI / 3), .013 * math.sin(i * PI / 3), 0), rot=F3, sides=6)
    # the hook staff in one hand, a lantern in the other
    z = np.linspace(-.75, 1.0, 26); X = lambda P: p + np.asarray(P, float) @ M.T; k.tube(X(np.stack([.008 * np.sin(z * 9), .008 * np.cos(z * 7), z], 1)), .016, 'wood', joint='weapon', sides=9, ridge=.06, wear=.5); a = np.linspace(-.1, 3.7, 22); k.tube(X(np.stack([.13 - .13 * np.cos(a), a * 0, 1.0 + .16 * np.sin(a)], 1)), np.linspace(.016, .008, 22), 'iron', joint='weapon', sides=8, wear=.7); k.lathe([(.017, -.1), (.024, -.06), (.024, .03), (.017, .05)], 'brass', 'weapon', at=X([[0, 0, .95]])[0], rot=M, sides=12, wear=.6)
    tip = X([[.13 - .13 * math.cos(3.1), 0, 1.0 + .16 * math.sin(3.1) - .03]])[0]; dn = M @ V3(0, 0, -1); w = k.joint('swing_0', 'weapon', tip, M); k.joint('swing_1', 'swing_0', tip + dn * .2, M); k.chains.append('swing'); chain(k, [tip, tip + dn * .09], 'iron', .022, .003, 'swing_0'); lantern(k, tip + dn * .21, M, 'swing_0', 1.15)
    for i, (x, yy, zz, s) in enumerate(((-.19, -.09, pv - .08, .72), (.2, -.06, pv - .05, .72), (.14, .15, pv - .06, .6))): t = V3(x, yy, zz + .13); k.joint(f'hang{i}_0', 'Pelvis', t); k.joint(f'hang{i}_1', f'hang{i}_0', t - V3(0, 0, .16)); k.chains.append(f'hang{i}'); lantern(k, V3(x, yy, zz), np.eye(3), f'hang{i}_0', s, 'lampglow' if i else 'warmglow')
    # a pack of glass and tools
    b = V3(0, .2, k.nk[2] - .3); k.lathe([(0, -.17), (.1, -.17), (.125, -.15), (.13, .08), (.115, .14), (.05, .17), (0, .175)], 'hide', 'Spine2', at=b, rot=np.eye(3), sides=20, squash=(1, .68), wear=.4, flute=.02, nf=5); 
    for zz in (-.09, .05): k.lathe([(.132, -.015), (.138, 0), (.132, .015)], 'leather', 'Spine2', at=b + V3(0, 0, zz), sides=20, squash=(1, .69), wear=.6)
    k.tube([b + V3(-.17, 0, .19), b + V3(.17, 0, .19)], .035, 'hessian', joint='Spine2', sides=10); [lantern(k, b + V3(sx * .15, .02, -.02), np.eye(3), 'Spine2', .7) for sx in (-1, 1)]
    m = Mover(k); st = dict(fR=(-.08, .16, 0, -.4), fL=(.06, -.16, 0, .15), hip=(0, 0, -.07)); R1 = dict(hR=(-.27, -.26, -.3), gR=(-.1, -.12, 1), cR=1.); L1 = dict(hL=(.27, -.1, -.42), gL=(0, -1, .1), cL=.5); rest = dict(R1, **L1)
    m.mocap('idle', f'{CA}/m_idle_neutral_01.npz', lambda ph: rest, lean=.12, drop=.02); m.mocap('run', f'{CA}/m_run_neutral_01.npz', lambda ph: dict(hR=(-.3, -.14 + .05 * math.sin(ph * 2 * PI), -.34), gR=(-.15, -.55, .8), cR=1.), lean=.18)
    m.anim('cast', [(0, dict(st, **rest)), (.1, dict(hL=(.2, .02, .08), lean=-.08, twist=-.25, cL=.7, ease='out')), (.18, dict(hL=(.06, -.42, -.42), gL=(1, 0, .2), aL=(0, 0, -1), lean=.55, twist=.3, hip=(0, -.08, -.26), cL=0., nod=.15, ease='in')), (.4, dict(st, **rest, lean=.08, twist=0., nod=0., aL=(0, 0, 0)))])
    m.anim('cast2', [(0, dict(st, **rest)), (.1, dict(hL=(.32, .12, -.1), twist=.5, lean=-.05, ease='out')), (.18, dict(hL=(-.02, -.5, -.14), gL=(0, 0, 1), twist=-.45, lean=.3, hip=(0, -.08, -.15), cL=0., ease='in')), (.4, dict(st, **rest, lean=.08, twist=0.))])
    common(m, st, rest, 'm'); return k

# ==== the Sea Channeler: a drowned priestess in scale and wet robes, crowned with coral ====
def branch(k, mat, p, d, r, L, joint, lvl=0, spread=.6): # coral, grown
    n = 5; P = [p]; D = unit(np.array(d, float))
    for i in range(n): D = unit(D + R.normal(0, .16, 3) + V3(0, 0, .1)); P.append(P[-1] + D * L / n)
    k.tube(P, np.linspace(r, r * (.62 if lvl < 2 else .4), n + 1), mat, joint=joint, sides=7, wear=.35, ridge=.08); k.lathe([(r * .62, 0), (r * .5, r * .5), (0, r * .75)], mat, joint, at=P[-1], sides=6, wear=.9)
    if lvl < 2:
        for i in range(2 if lvl else 3): j = R.integers(2, n + 1); s = unit(np.cross(D, R.normal(size=3))); branch(k, mat, P[j], unit(D * (1 - spread * .4) + s * spread), r * .72, L * .62, joint, lvl + 1, spread)
def robe_f(k, z): k.inflate(np.where(k.ishead > .3, 0, 0.)); 
def sea():
    k = base('f'); M, p = wield(k, 'R'); pv = k.Pv[2]; boots(k, 'leather', .3, straps=1, cuff=False); trousers(k, 'linen_dark', .01, 1.5); k.skin(show=np.where((k.ishead > .1) | (k.isneck > .3) | (k.z > k.nk[2] - .05) & (k.isarm < .1), 1, np.where((k.isarm > .3) & (k.ta > 1.7), 1, -1)))
    shirt(k, 'scale', .55, off=.013, fold=.0, relax=5, collar=-.015, thick=.007, rim=('shell', .006), scale=3.6); shirt_sleeves(k, 'robe', .45, 1.78, .02, .05); bracer(k, 'shell', 'coral', t0=1.3, t1=1.8, off=.02)
    # a breastplate of overlapping shells
    for sg in (-1, 1): k.shell('shell', np.minimum(np.minimum(k.P[:, 0] * sg + .01, .15 - k.P[:, 0] * sg), np.minimum((-k.N[:, 1] - .0) * .1, np.minimum(k.z - k.nk[2] + .3 - .35 * np.abs(k.P[:, 0] * sg - .07), k.nk[2] - .07 - .3 * np.abs(k.P[:, 0]) - k.z))), .03, relax=16, drape=.85, thick=.009, rim=('coral', .006), wear=.4)
    for i in range(3): k.shell('shell', np.minimum(.03 - np.abs(k.z - k.nk[2] + .33 + i * .05 - .3 * np.abs(k.P[:, 0])), (-k.N[:, 1] - .12) * .1), .026 - .002 * i, relax=10, thick=.007, rim=('coral', .004), wear=.4)
    belt(k, pv + .08, .05, .03, 'weed', None); c0 = k.P[(np.abs(k.z - pv - .08) < .02) & (np.abs(k.P[:, 0]) < .03)][:, 1].min() - .045; spiral(k, 'shell', V3(0, c0, pv + .08), rotv([1, 0, 0], PI / 2), .055, 2.4, 'Pelvis')
    skirt(k, 'robe', pv + .1, .03, .165, .135, .2, cut=ragged(.13, 11, 2, [(.44, .05, .35), (.56, .05, .35)]), amp=.03, folds=9, segs=5, cols=12, rim=None, scale=1.6); skirt(k, 'scale', pv + .1, .5, .178, .148, .07, name='tasset', cols=8, segs=2, cut=lambda u, v, p: np.minimum(.055 - np.abs((u * 8 + .5) % 1 - .5) * (.02 + .1 * v), 1), amp=.004, rim=('shell', .004), thick=.007, scale=3.4)
    skirt(k, 'team_cloth', pv + .085, .16, .185, .16, .1, name='sash', cols=3, segs=4, arc=(.45, .55), cut=ragged(.12, 4, 3), amp=.012, folds=14, tint=1)
    skirt(k, 'weed', k.nk[2] - .02, .12, .19, .11, .16, name='cape', cols=7, segs=5, arc=(-.27, .27), parent='Spine2', cut=ragged(.22, 8, 5), amp=.03, folds=8, c=(0, k.nk[1] - .02), back=.12, scale=1.6, rim=None)
    for d, sg in (('L', 1), ('R', -1)): # great ribbed shells on the shoulders
        q = k.jp(f'{d} UpperArm'); 
        for i in range(3):
            rr = .125 - .02 * i; B = rotv([0, 1, 0], sg * (.35 + .33 * i)); o = q + V3(sg * .02 * i, 0, .025 - .035 * i)
            f = lambda u, v, B=B, o=o, rr=rr: np.stack([(np.sin(v * 1.75 + .02) * np.cos((u - .5) * 3.0)) * rr * sg * (1 + .06 * np.cos(u * 14 * PI) * v), np.sin((u - .5) * 3.0) * np.sin(v * 1.75 + .02) * rr * 1.12 * (1 + .06 * np.cos(u * 14 * PI) * v), np.cos(v * 1.75) * rr * .85], -1) @ B.T + o
            k.grid('shell', f, 57, 12, joint=None, W=lambda u, v: _mix(k, f'{d} Clavicle', f'{d} UpperArm', .5 if i == 0 else 1, len(u)), thick=.008, rim=('coral', .0045), wear=.35)
        for i in range(3): branch(k, 'coral', q + V3(sg * (.0 + .03 * i), .03 - .04 * i, .11), V3(sg * .5, .3 - .3 * i, 1), .011, .09, f'{d} UpperArm', 1)
    c = k.hd + V3(0, 0, .1); q = k.P - c; ids = k.rope([(k.nk + V3(x, .075 + .02 * (1 - abs(x) * 9), -.0), V3(x * .6, .2, -1)) for x in (-.09, -.045, 0, .045, .09)], 'hair', 'Head', .11, 4)
    scalp = (k.ishead > .4) & ((q[:, 2] > .045 - .0 * q[:, 1]) | ((q[:, 1] > .005) & (q[:, 2] > -.06))) & ~((q[:, 1] < -.06) & (q[:, 2] < .07)); k.shell('hair_pale', np.where(scalp, .02, -.02), .006, relax=6, thick=.004, scale=3); hair(k, 'hair_pale', scalp & (q[:, 1] > -.035), 420, .5, c, ids, .009, (0, .55, -1))
    cr = c + V3(0, -.004, .068); a = np.linspace(0, 2 * PI, 33)[:-1]; k.tube(cr + np.stack([np.cos(a) * .094, np.sin(a) * .116, .012 * np.cos(a * 2)], 1), .011, 'coral', joint='Head', sides=8, closed=True, ridge=.1, twist=30, wear=.5)
    for i in range(11): b = -PI / 2 + (i - 5) * .42; h = 1 - abs(i - 5) / 8; branch(k, 'coral', cr + V3(math.cos(b) * .094, math.sin(b) * .114, 0), V3(math.cos(b) * .5, math.sin(b) * .35, 1), .0105 * h + .002, .16 * h, 'Head', 1, .75)
    y = k.P[(k.ishead > .4) & (np.abs(q[:, 0]) < .02) & (np.abs(q[:, 2] - .06) < .02)][:, 1].min(); k.lathe([(0, .012), (.012, .008), (.016, 0), (.012, -.01)], 'lampglow', 'Head', at=V3(0, y - .012, cr[2] + .002), rot=rotv([1, 0, 0], PI / 2), sides=12)
    # trident: a whale-bone shaft wound with weed, three coral-crusted tines round a caught light
    X = lambda P: p + np.asarray(P, float) @ M.T; z = np.linspace(-.85, .95, 30); k.tube(X(np.stack([.012 * np.sin(z * 5), z * 0, z], 1)), .0165, 'bone_dark', joint='weapon', sides=9, ridge=.07, twist=3, wear=.6); t = np.linspace(0, 1, 60); k.tube(X(np.stack([.02 * np.cos(t * 40), .02 * np.sin(t * 40), -.2 + t * .9], 1)), .005, 'weed', joint='weapon', sides=4)
    for s in (-1, 0, 1): t = np.linspace(0, 1, 14); k.tube(X(np.stack([s * .13 * np.sin(np.minimum(1, t * 1.7) * PI / 2) * (1 - .25 * t ** 3), t * 0, .93 + (.42 if s else .52) * t], 1)), .015 * (1 - t ** 3) + .002 + .006 * np.exp(-((t - .8) / .08) ** 2), 'iron_bright', joint='weapon', sides=8, flat=.7, wear=.9)
    k.lathe([(0, -.03), (.02, -.018), (.026, 0), (.02, .018), (0, .03)], 'lampglow', 'weapon', at=X([[0, 0, .99]])[0], rot=M, sides=14)
    for i in range(7): b = i / 7 * 2 * PI; branch(k, 'coral', X([[.018 * math.cos(b), .018 * math.sin(b), .86 + .02 * (i % 3)]])[0], M @ V3(math.cos(b), math.sin(b), .8), .008, .08, 'weapon', 1)
    m = Mover(k); st = dict(fR=(-.05, .13, 0, -.35), fL=(.04, -.14, 0, .1), hip=(0, 0, -.05)); rest = dict(hR=(-.27, -.24, -.24), gR=(-.06, -.08, 1), cR=1., hL=(.24, -.2, -.3), gL=(.2, -.9, .3), cL=.25)
    m.mocap('idle', f'{CA}/f_idle_neutral_01.npz', lambda ph: rest, drop=.01); m.mocap('run', f'{CA}/f_run_neutral_01.npz', lambda ph: dict(hR=(-.27, -.1 + .05 * math.sin(ph * 2 * PI), -.3), gR=(-.15, -.6, .75), cR=1.), lean=.16)
    m.anim('cast', [(0, dict(st, **rest)), (.1, dict(hR=(-.24, .02, .14), gR=(-.1, .35, 1), hL=(.2, -.05, .05), lean=-.14, twist=-.3, ease='out')), (.18, dict(hR=(-.1, -.48, .02), gR=(.05, -1, .25), hL=(.3, .1, -.1), lean=.25, twist=.35, hip=(0, -.07, -.14), ease='in')), (.4, dict(st, **rest, lean=0., twist=0.))])
    m.anim('cast2', [(0, dict(st, **rest)), (.12, dict(hR=(-.3, -.15, -.02), hL=(.32, -.15, -.1), lean=.2, nod=.2, hip=(0, 0, -.16), ease='out')), (.2, dict(hR=(-.32, -.08, .36), gR=(-.1, 0, 1), hL=(.34, -.08, .38), gL=(0, -1, 0), cL=0., lean=-.2, nod=-.3, hip=(0, 0, .02), ease='in')), (.4, dict(st, **rest, lean=0., nod=0.))])
    common(m, st, rest, 'f'); return k
def shirt_sleeves(k, mat, t0, t1, off, slack): m = k.isarm > .3; k.shell(mat, np.where(m, np.minimum(k.ta - t0, t1 - k.ta) * .27, -1), off + slack * sm(1.0, 1.9, k.ta), relax=5, thick=.006, fold=.01, ff=12, scale=2)

# ==== the Fossilist: robes, a borrowed ribcage, and a horned skull for a face ====
def fossil():
    k = base('f'); M, p = wield(k, 'R'); pv = k.Pv[2]; nk = k.nk; boots(k, 'leather', .2, straps=2); trousers(k, 'linen_dark', .01); k.skin(show=np.where((k.ishead > .1) | (k.isneck > .3), 1, np.where((k.isarm > .3) & (k.ta > 1.6), 1, -1)))
    shirt(k, 'robe', .2, off=.018, fold=.014, relax=12, drape=1.0, collar=.04, thick=.007); shirt_sleeves(k, 'robe', .02, 1.72, .022, .075); wraps(k, 'hessian', 1.68, 2.2, .005, 6, w=.27)
    skirt(k, 'robe', pv + .12, .02, .17, .14, .17, cut=ragged(.1, 13, 7, [(.5, .035, .5)]), amp=.028, folds=10, segs=5, cols=12, scale=1.6); skirt(k, 'hessian', pv + .1, .24, .182, .15, .12, name='over', cols=10, segs=3, cut=ragged(.22, 12, 9, [(.5, .16, .1)]), amp=.018, folds=7); skirt(k, 'team_cloth', pv + .09, .1, .19, .165, .1, name='sash', cols=3, segs=4, arc=(.455, .545), cut=ragged(.14, 4, 8), amp=.01, folds=14, tint=1)
    belt(k, pv + .1, .055, .034, 'leather', None)
    # ribs clasped round the chest, and a spine down the back
    for i in range(6):
        zz = nk[2] - .13 - i * .052; band = np.abs(k.z - zz + .02) < .022; w = (k.isarm < .3) & band; hx = np.abs(k.P[w][:, 0]).max() * .92 + .028; yf = k.P[w][:, 1].min() - .04; yb = k.P[w][:, 1].max() + .035
        for sg in (-1, 1): a = np.linspace(-1.42 + .05 * i, 1.5, 18); P = np.stack([sg * np.cos(a) * hx, (yf + yb) / 2 + np.sin(a) * (yb - yf) / 2, zz - .035 * np.cos(a) + .03 * np.sin(a)], 1); j = 'Spine2' if i < 3 else 'Spine1'; k.tube(P, .0105 * np.interp(a, [-1.4, -1.1, .5, 1.5], [.55, 1.1, 1, .9]), 'bone', joint=j, sides=7, flat=.7, wear=.35)
        k.lathe([(0, .012), (.02, .012), (.024, 0), (.02, -.012), (0, -.012)], 'bone', 'Spine2' if i < 3 else 'Spine1', at=V3(0, yb + .008, zz + .02), sides=9, wear=.4); k.tube([V3(0, yb, zz + .02), V3(0, yb + .05, zz + .012), V3(0, yb + .085, zz - .01)], V3(.012, .008, .001), 'bone', joint='Spine2' if i < 3 else 'Spine1', sides=6, wear=.4)
    yf = k.P[(np.abs(k.z - nk[2] + .2) < .03) & (k.isarm < .2)][:, 1].min() - .042; k.tube([V3(0, yf + .02, nk[2] - .1), V3(0, yf, nk[2] - .18), V3(0, yf, nk[2] - .28), V3(0, yf + .01, nk[2] - .34)], V3(.017, .014, .012, .004), 'bone', joint='Spine2', sides=8, flat=.6, wear=.4)
    skirt(k, 'robe', nk[2] - .0, .1, .2, .12, .2, name='cape', cols=8, segs=5, arc=(-.29, .29), parent='Spine2', cut=ragged(.16, 9, 11), amp=.035, folds=9, c=(0, nk[1] - .01), back=.1, scale=1.5); mantle(k, 'robe', .1, .05, drop=.5, rag=.05, fold=.016); s = (k.z > nk[2] - .1) & (k.isneck < .5) & (k.ishead < .1) & (k.ta < .25) & (k.N[:, 2] > -.2) & ~((k.P[:, 1] < nk[1] - .05) & (np.abs(k.P[:, 0]) < .08)); fur(k, 'fur', (k.P[s] + k.N[s] * .055, k.N[s]), n=700, L=.07, r=.009)
    for d, sg in (('L', 1), ('R', -1)): # shoulder: an ammonite and long spines
        q = k.jp(f'{d} UpperArm'); spiral(k, 'bone', q + V3(sg * .045, -.0, .075), rotv([0, 1, 0], sg * .75) @ rotv([0, 0, 1], .6), .1, 2.9, f'{d} UpperArm')
        for i in range(4): b = rotv([0, 1, 0], sg * (.25 + .28 * i)) @ rotv([1, 0, 0], -.35); t = np.linspace(0, 1, 8); k.tube(q + V3(sg * .02, .05, .05) + (b @ np.stack([sg * .05 * t ** 2, t * 0 + .02 * i, .24 * t * (1 - .13 * i)], 0)).T, .012 * (1 - t) + .0008, 'bone', joint=f'{d} UpperArm', sides=6, wear=.3)
    hood(k, 'robe', .026, tip=.06, depth=.03, face=.006)
    # a horned beast's skull worn low over the brow
    c = k.hd + V3(0, -.012, .115); 
    beast_skull(k, c + V3(0, -.055, .052))
    # staff: a femur-knuckled shaft carrying a great ammonite, lit from its mouth
    X = lambda P: p + np.asarray(P, float) @ M.T; z = np.linspace(-.85, .9, 40); k.tube(X(np.stack([.014 * np.sin(z * 4), .01 * np.sin(z * 7), z], 1)), .0165 * (1 + .28 * np.exp(-((((z + .85) % .35) - .02) / .025) ** 2)), 'bone', joint='weapon', sides=10, ridge=.06, wear=.4); spiral(k, 'bone_dark', X([[0, 0, 1.06]])[0], M @ rotv([1, 0, 0], PI / 2) @ rotv([0, 0, 1], 2.4), .185, 3.1, 'weapon', ribs=11)
    k.lathe([(0, -.03), (.026, -.018), (.034, 0), (.026, .018), (0, .03)], 'lampglow', 'weapon', at=X([[0, 0, 1.06]])[0], rot=M, sides=14)
    for i in range(5): b = -.9 + i * .45; t = np.linspace(0, 1, 8); k.tube(X(np.stack([np.sin(b) * (.15 + .16 * t), t * 0, 1.06 + np.cos(b) * (.15 + .16 * t)], 1)), .012 * (1 - t) + .001, 'bone', joint='weapon', sides=6, wear=.4)
    for i in range(3): rag(k, k.rope([(X([[.0, .02 * (i - 1), .84]])[0], M @ V3(.2 * (i - 1), .1, -1))], f'rag{i}', 'weapon', .085, 3)[0], 'team_cloth' if i == 1 else 'hessian', .05, 1 if i == 1 else 0)
    # what she has dug up, on cords at the belt
    for i, x in enumerate((-.17, -.12, .15)): t = V3(x, -.11 + abs(x) * .3, pv + .06); k.joint(f'hang{i}_0', 'Pelvis', t); k.joint(f'hang{i}_1', f'hang{i}_0', t - V3(0, 0, .15)); k.chains.append(f'hang{i}'); k.tube([t, t - V3(0, 0, .08)], .003, 'hide', joint=f'hang{i}_0', sides=4); spiral(k, 'bone', t - V3(0, 0, .11), rotv([1, 0, 0], PI / 2), .034, 2.2, f'hang{i}_0', seg=16)
    m = Mover(k); st = dict(fR=(-.05, .14, 0, -.35), fL=(.04, -.13, 0, .1), hip=(0, 0, -.06), lean=.1); rest = dict(hR=(-.26, -.26, -.24), gR=(-.05, -.1, 1), cR=1., hL=(.22, -.24, -.26), gL=(.3, -.9, .2), cL=.35)
    m.mocap('idle', f'{CA}/f_idle_neutral_01.npz', lambda ph: rest, lean=.12, drop=.01); m.mocap('run', f'{CA}/f_run_neutral_01.npz', lambda ph: dict(hR=(-.27, -.1 + .05 * math.sin(ph * 2 * PI), -.3), gR=(-.15, -.6, .75), cR=1.), lean=.2)
    m.anim('cast', [(0, dict(st, **rest)), (.09, dict(hL=(.2, .12, .12), twist=.45, lean=-.12, cL=.9, ease='out')), (.17, dict(hL=(.05, -.52, .02), gL=(0, 0, 1), twist=-.4, lean=.32, hip=(0, -.09, -.15), cL=0., ease='in')), (.36, dict(st, **rest, twist=0.))])
    m.anim('cast2', [(0, dict(st, **rest)), (.1, dict(hR=(-.2, -.2, .28), gR=(0, .1, 1), hL=(.2, -.15, .22), lean=-.15, ease='out')), (.17, dict(hR=(-.24, -.4, -.3), gR=(0, -.25, 1), hL=(.36, -.3, -.05), gL=(0, -.3, 1), cL=0., lean=.4, hip=(0, -.04, -.22), ease='in')), (.36, dict(st, **rest))])
    common(m, st, rest, 'f'); return k
def beast_skull(k, c):
    # built from slices along the snout: brow, orbits, long nose, teeth
    n = 30; t = np.linspace(0, 1, n); w = np.interp(t, [0, .12, .3, .42, .6, .85, 1], [.05, .088, .092, .064, .05, .044, .022]); h = np.interp(t, [0, .12, .3, .5, .85, 1], [.03, .066, .068, .05, .032, .012]); y = np.interp(t, [0, 1], [.13, -.155]); z = np.interp(t, [0, .15, .4, 1], [-.0, .03, .012, -.085])
    def f(u, v): a = (u - .5) * 3.5; i = v; W = np.interp(i, t, w); H_ = np.interp(i, t, h); orb = np.exp(-((i - .37) / .075) ** 2 - ((np.abs(a) - 1.08) / .34) ** 2); nas = np.exp(-((i - .95) / .06) ** 2 - ((np.abs(a) - .3) / .22) ** 2); br = np.exp(-((i - .28) / .05) ** 2 - ((np.abs(a) - .95) / .4) ** 2); r = 1 - .42 * orb - .4 * nas + .16 * br - .05 * np.exp(-(a / .12) ** 2) * (i > .4) + .025 * noise(np.stack([a * 3, i * 12, i * 0], -1), 1, 3); return c + np.stack([np.sin(a) * W * r, np.interp(i, t, y), np.interp(i, t, z) + np.cos(a) * H_ * r], -1)
    k.grid('bone', f, 54, 46, joint='Head', thick=.008, rim=('bone', .004), wear=.3, scale=1.6)
    for sg in (-1, 1):
        a = np.linspace(0, 1, 18); P = c + np.stack([sg * (.075 + .2 * np.sin(a * 2.0)), .06 + .05 * a - .16 * a ** 2, .05 + .04 * a + .2 * a ** 2.2], 1); k.tube(P, .03 * (1 - a) ** .8 + .0012, 'bone_dark', joint='Head', sides=12, wear=.35, ridge=.05, twist=4); e = f(np.array([.5 + sg * .305]), np.array([.37]))[0]; k.lathe([(0, .008), (.009, .005), (.012, -.004), (0, -.01)], 'eye', 'Head', at=e - V3(sg * .003, -.004, 0), rot=rotv([1, 0, 0], PI / 2), sides=10)
        for i in range(6): q = f(np.array([.5 + sg * .47]), np.array([.55 + i * .07]))[0]; k.lathe([(.007, 0), (.006, -.012), (.0015, -.03), (0, -.032)], 'bone', 'Head', at=q, sides=6, wear=.3)

# ==== creatures ====
class Bare(Skin):
    def __init__(s): s.names, s.par, s.JR, s.JP = ['root'], [-1], [np.eye(3)], [np.zeros(3)]; s.parts, s.anims, s.chains = {}, {}, []; s.W = np.ones((1, 1)); s.P = np.zeros((1, 3))
def swim(k, spine, name, T, fn, extra=None): # fn(time, i) -> rotation of that joint
    ts = np.arange(0, T + 1e-6, 1 / 24); RR = {n: [] for n in k.names}; X = []
    for t in ts:
        W = {}
        for i, n in enumerate(k.names): p = k.par[i]; W[n] = (W[k.names[p]] if p >= 0 else np.eye(3)) @ fn(t / T, n)
        [RR[n].append(W[n]) for n in k.names]; X.append(np.zeros(3) if extra is None else extra(t / T))
    k.anims[name] = (ts, {n: np.array(v) for n, v in RR.items()}, X)
def levi():
    """A drowned eel-god: rears out of the ground on its own coils, crocodile jaws, a mane of spines. About 4.6 tall."""
    k = Bare(); n = 11; s = np.linspace(0, 1, n); path = np.stack([.5 * np.sin(s * 5.2) * (1 - s) ** .7, 1.35 * (1 - s) ** 1.6 * np.cos(s * 3) - .35 * s, .0 + 3.5 * s ** 1.25], 1); ids = ['root']
    for i in range(1, n): k.joint(f'b{i}', ids[-1], path[i]); ids.append(f'b{i}')
    t = np.linspace(0, 1, 90); P = np.stack([np.interp(t, s, path[:, i]) for i in range(3)], 1)
    for _ in range(12): P[1:-1] = (P[:-2] + P[2:]) / 2 * .5 + P[1:-1] * .5
    r = np.interp(t, [0, .15, .45, .75, .92, 1], [.62, .66, .56, .42, .33, .3]); W = np.zeros((90, len(k.names))); x = t * (n - 1); i = np.minimum(x.astype(int), n - 2); W[np.arange(90), i] = 1 - (x - i); W[np.arange(90), i + 1] = x - i
    T_ = unit(np.gradient(P, axis=0)); V, UV, NN = [], [], []; sd = 40
    for q in range(90): # a ridged, scarred hide: belly plates in front
        U = unit(np.cross(T_[q], [0, -1, .001])); F_ = np.cross(U, T_[q]); a = np.arange(sd + 1) / sd * 2 * PI; belly = np.clip(np.sin(a), 0, 1) ** 2; rr = r[q] * (1 + .05 * noise(np.stack([np.cos(a) * 3, np.sin(a) * 3, a * 0 + t[q] * 22], -1), 1, 2) - .075 * belly * (np.abs(((t[q] * 34) % 1) - .5) * 2) ** 3 + .1 * np.exp(-((np.abs(a - 1.5 * PI)) / .25) ** 2)); V.append(P[q] + np.outer(np.cos(a) * rr, U) + np.outer(np.sin(a) * rr * 1.08, F_)); UV.append(np.stack([a / PI, np.full(sd + 1, t[q] * 5)], 1))
    V, UV = np.concatenate(V), np.concatenate(UV); a = (np.arange(89)[:, None] * (sd + 1) + np.arange(sd)).ravel(); b = a + sd + 1; F = np.concatenate([np.stack([a, b, a + 1], 1), np.stack([a + 1, b, b + 1], 1)]); N = vnormals(V, F); 
    if ((V - np.repeat(P, sd + 1, 0)) * N).sum() < 0: F = F[:, ::-1]; N = -N
    k.add('flesh', V, N, UV, F, W=np.repeat(W, sd + 1, 0), col=np.tile([1, .1, 0, 1], (len(V), 1)))
    for q in range(3, 88, 2): # dorsal spines with ragged fin between
        U = unit(np.cross(T_[q], [0, -1, .001])); B = -np.cross(U, T_[q]); L = .5 * math.sin(t[q] * PI) ** .6 + .12
        for sg in (-.28, .28) if q % 4 == 3 else (0,): d = unit(B + U * sg * 2 - T_[q] * .5); o = P[q] + B * r[q] * .95 + U * sg * r[q]; u = np.linspace(0, 1, 6); k.tube(o + np.outer(u, d) * L - np.outer(u ** 2, T_[q]) * L * .5, .035 * (1 - u) + .002, 'bone_dark', W=np.repeat(W[q:q + 1], 6, 0), sides=6, wear=.5)
    H = path[-1] + V3(0, -.02, .1); k.joint('head', ids[-1], H); k.joint('jaw', 'head', H + V3(0, -.05, -.12))
    def snout(up): # half a jaw, from the skull forward
        def f(u, v): a = (u - .5) * PI * 1.06; y = .32 - v * 1.65; w = np.interp(v, [0, .2, .4, .75, .93, 1], [.32, .44, .37, .23, .22, .08]); h = np.interp(v, [0, .18, .4, .75, .93, 1], [.32, .42, .28, .15, .16, .05]) * (1 if up else .62); orb = np.exp(-((v - .3) / .06) ** 2 - ((np.abs(a) - .85) / .25) ** 2) if up else 0; br = np.exp(-((v - .24) / .06) ** 2 - ((np.abs(a) - .8) / .35) ** 2) if up else 0; rr = 1 - .3 * orb + .28 * br + .05 * noise(np.stack([a * 3, v * 14, v * 0], -1), 1, 5); return H + np.stack([np.sin(a) * w * rr, y, (np.cos(a) * h * rr + .02) * (1 if up else -1) - (0 if up else .06)], -1)
        return f
    for up in (True, False):
        f = snout(up); j = 'head' if up else 'jaw'; g = f if up else (lambda u, v, f=f: f(1 - u, v)); k.grid('flesh', g, 44, 40, joint=j, thick=.03, wear=.15, inner='gum', scale=.8, rim=('gum', .022))
        for sg in (-1, 1):
            for i in range(15): v = .24 + i * .05; q = f(np.array([.5 + sg * .485]), np.array([v]))[0]; L = (.13 + .11 * abs(math.sin(i * 2.1))) * (1 if i < 13 else .7); d = -1 if up else 1; k.lathe([(.028, 0), (.024, L * .35 * d), (.012, L * .75 * d), (0, L * d)] if up else [(.028, 0), (.024, L * .35), (.012, L * .75), (0, L)], 'bone', j, at=q, rot=rotv([1, 0, 0], .12 * d), sides=7, wear=.3)
    k.grid('gum', lambda u, v: H + np.stack([(u - .5) * .3 * (1 - v * .4), .1 - v * 1.1, -.07 + .06 * np.sin(v * 3) - .1 * np.abs(u - .5)], -1), 10, 14, joint='jaw', thick=.03, scale=1)
    f = snout(True)
    for sg in (-1, 1): e = f(np.array([.5 + sg * .27]), np.array([.3]))[0]; k.lathe([(0, .045), (.035, .03), (.045, 0), (0, -.02)], 'eye', 'head', at=e, rot=rotv([0, 1, 0], sg * .9), sides=12)
    for i in range(26): # mane
        a = (i / 25 - .5) * 4.2; d = unit(V3(math.sin(a), .75, math.cos(a))); u = np.linspace(0, 1, 8); L = R.uniform(.5, .95); o = H + V3(math.sin(a) * .3, .28, math.cos(a) * .3); k.tube(o + np.outer(u, d) * L + np.outer(u ** 2, V3(0, .1, -.3)) * L, .042 * (1 - u) + .003, 'bone_dark' if i % 2 else 'flesh', joint='head', sides=7, wear=.4)
    for i in range(8): # weed and torn chain hanging from the jaw
        o = f(np.array([.1 + .1 * i]), np.array([.16 + .05 * (i % 3)]))[0]; u = np.linspace(0, 1, 7); k.tube(o + np.stack([u * 0, .05 * np.sin(u * 6 + i), -u * R.uniform(.4, .8)], 1), .018 * (1 - u * .8), 'weed', joint='jaw', sides=5, flat=.4)
    wob = lambda ph, n: rotv([0, 0, 1], .1 * math.sin(ph * 2 * PI + int(n[1:]) * .7)) @ rotv([1, 0, 0], .05 * math.sin(ph * 2 * PI + int(n[1:]) * .5)) if n[0] == 'b' else np.eye(3)
    swim(k, ids, 'idle', 2.0, lambda ph, n: rotv([1, 0, 0], .16 + .08 * math.sin(ph * 2 * PI)) if n == 'jaw' else rotv([1, 0, 0], .1 * math.sin(ph * 2 * PI + 1)) if n == 'head' else wob(ph, n))
    st = lambda ph: math.sin(min(1, ph * 1.6) * PI) if ph < .625 else 0
    swim(k, ids, 'bite', .6, lambda ph, n: rotv([1, 0, 0], .16 + .75 * math.sin(min(1, ph * 2) * PI)) if n == 'jaw' else rotv([1, 0, 0], .35 * st(ph)) if n == 'head' else rotv([1, 0, 0], (.17 if int(n[1:]) > 4 else .03) * st(ph)) if n[0] == 'b' else np.eye(3)); return k
def angler():
    """A deep-water angler the size of a dog: mostly mouth."""
    k = Bare(); k.joint('head', 'root', (0, 0, .5)); k.joint('jaw', 'head', (0, .02, .4)); k.joint('t1', 'root', (0, .22, .5)); k.joint('t2', 't1', (0, .42, .52)); k.joint('l0', 'head', (0, -.02, .74)); k.joint('l1', 'l0', (0, -.16, .93)); k.joint('l2', 'l1', (0, -.36, .9))
    def body(u, v): a = (u - .5) * 2 * PI; w = np.interp(v, [0, .1, .3, .6, .85, 1], [.18, .22, .235, .15, .06, .03]); h = np.interp(v, [0, .1, .3, .6, .85, 1], [.15, .21, .24, .16, .075, .05]); rr = 1 + .07 * noise(np.stack([np.cos(a) * 4, np.sin(a) * 4, v * 9], -1), 1, 1); return np.stack([np.sin(a) * w * rr, -.12 + v * .66, .5 + np.cos(a) * h * rr], -1)
    def W(u, v): w = np.zeros((len(u), len(k.names))); w[:, k.j('head')] = sm(.4, .1, v); w[:, k.j('t2')] = sm(.65, .85, v); w[:, k.j('t1')] = np.clip(1 - w.sum(1), 0, 1); return w
    k.grid('flesh', body, 40, 30, W=W, thick=0, closed=True, scale=2)
    for up in (1, -1):
        g = lambda u, v, up=up: (lambda a: np.stack([np.sin(a) * (.185 + .06 * v), -.08 - np.cos(a) * (.05 + .19 * v), .5 + up * (.14 - .115 * v) + (0 if up > 0 else -.03)], -1))((u - .5) * PI * 1.1 * (up)); j = 'head' if up > 0 else 'jaw'; k.grid('flesh', g, 30, 9, joint=j, thick=.012, inner='gum', rim=('gum', .012), scale=2)
        for i in range(13): q = g(np.array([(i + .5) / 13]), np.array([1.]))[0]; L = .07 + .07 * abs(math.sin(i * 2.3)); k.lathe([(.009, 0), (.007, -up * L * .5), (0, -up * L)], 'bone', j, at=q, sides=5, wear=.2)
    for sg in (-1, 1): k.lathe([(0, .02), (.02, .015), (.028, 0), (0, -.01)], 'eye', 'head', at=V3(sg * .165, -.13, .63), rot=rotv([0, 1, 0], sg * 1.1), sides=10); k.grid('weed', lambda u, v, sg=sg: np.stack([sg * (.19 + .2 * v), .02 + .16 * (u - .3) * (1 + v) + .1 * v, .42 - .1 * v + .015 * np.cos(u * 25)], -1), 14, 7, joint='head', thick=.004)
    k.grid('weed', lambda u, v: np.stack([.012 * np.cos(u * 30), .5 + .24 * v, .54 + (u - .5) * (.1 + .4 * v)], -1), 18, 7, joint='t2', thick=.004, cut=lambda u, v, p: 1.02 - v - .25 * np.abs(np.sin(u * 14))); k.grid('weed', lambda u, v: np.stack([u * 0, -.02 + .4 * u + .1 * v, .7 - .16 * u + .15 * v * np.sin(u * 3)], -1), 20, 6, joint='t1', thick=.004)
    k.tube([V3(0, -.02, .72), V3(0, -.07, .87), V3(0, -.16, .94), V3(0, -.27, .95), V3(0, -.36, .9)], .011, 'flesh', W=np.eye(len(k.names))[[k.j('l0'), k.j('l0'), k.j('l1'), k.j('l1'), k.j('l1')]], sides=6); k.lathe([(0, -.05), (.03, -.03), (.042, 0), (.03, .03), (0, .045)], 'lampglow', 'l1', at=V3(0, -.37, .88), sides=12)
    f = lambda ph, n: {'jaw': rotv([1, 0, 0], .22 + .16 * math.sin(ph * 4 * PI)), 't1': rotv([0, 0, 1], .3 * math.sin(ph * 4 * PI)), 't2': rotv([0, 0, 1], .5 * math.sin(ph * 4 * PI - .9)), 'l0': rotv([1, 0, 0], .15 * math.sin(ph * 2 * PI)), 'head': rotv([0, 0, 1], -.12 * math.sin(ph * 4 * PI))}.get(n, np.eye(3)); swim(k, None, 'idle', 1.2, f, lambda ph: V3(0, 0, .06 * math.sin(ph * 2 * PI))); swim(k, None, 'bite', .4, lambda ph, n: rotv([1, 0, 0], .2 + .9 * math.sin(min(1, ph * 1.6) * PI) * (ph < .625)) if n == 'jaw' else f(ph, n)); return k
def trap():
    """A storm lamp: an iron-caged glass on three claws, wide as a barrel, with lightning caught in it."""
    k = Bare(); k.joint('top', 'root', (0, 0, .9)); I = np.eye(3)
    for i in range(3): a = i / 3 * 2 * PI; d = V3(math.cos(a), math.sin(a), 0); k.tube([d * .12 + V3(0, 0, .34), d * .32 + V3(0, 0, .4), d * .42 + V3(0, 0, .2), d * .52], V3(.035, .034, .026, .006), 'iron', joint='root', sides=8, wear=.7)
    k.lathe([(0, .26), (.14, .27), (.25, .32), (.27, .36), (.25, .4), (.19, .42)], 'iron', 'root', sides=24, wear=.6); k.lathe([(.0, .42), (.1, .44), (.17, .56), (.185, .72), (.15, .9), (.08, .99), (0, 1.0)], 'lampglow', 'root', sides=20)
    for i in range(8): a = i / 8 * 2 * PI; c, s = math.cos(a), math.sin(a); k.tube(np.array([[c * r, s * r, z] for r, z in ((.2, .4), (.235, .55), (.24, .75), (.2, .92), (.15, 1.02))]), .014, 'brass', joint='root', sides=6, wear=.8)
    for z, r in ((.58, .238), (.8, .236)): k.lathe([(r - .008, z - .02), (r + .012, z), (r - .008, z + .02)], 'iron', 'root', sides=24, wear=.7)
    k.lathe([(.13, 1.0), (.21, 1.03), (.2, 1.07), (.12, 1.15), (.05, 1.2), (.045, 1.27), (.075, 1.3), (.04, 1.36), (0, 1.42)], 'iron', 'root', sides=20, wear=.7, flute=.03, nf=8)
    for i in range(3): a = i / 3 * 2 * PI + 1; k.tube([V3(math.cos(a) * .05, math.sin(a) * .05, 1.2), V3(math.cos(a) * .15, math.sin(a) * .15, 1.3), V3(math.cos(a) * .13, math.sin(a) * .13, 1.42)], V3(.012, .01, .002), 'brass', joint='root', sides=6, wear=.8)
    swim(k, None, 'idle', 1.0, lambda ph, n: I); return k
