# The Lampwright, the Sea Channeler, the Floodmancer, and what lives in the water.
import math, numpy as np
from skin import *
from motion import Mover
PI = math.pi; V3 = lambda *a: np.array(a, float)
def register(B, G):
    globals().update({x: v for x, v in G.items() if x not in ('R',) and not x.startswith('__')}); import skin; globals()['R'] = skin.R; B.update(lamp=lamp, sea=sea, fossil=fossil, levi=levi, trap=trap)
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

# ==== the Floodmancer: a drowned bishop in a rotted cope, veiled in mail, with a halo of his parish's ribs ====
def fossil():
    k = base('m'); k.inflate(np.where(k.ishead > .3, 0, -.007 * k.isarm - .004)); k.params(); M, p = wield(k, 'R'); pv = k.Pv[2]; nk = k.nk; X = lambda P: p + np.asarray(P, float) @ M.T
    boots(k, 'leather', .2, straps=1); trousers(k, 'linen_dark', .01); k.skin(show=np.where((k.ishead > .1) | (k.isneck > .3), 1, np.where((k.isarm > .3) & (k.ta > 1.6), 1, -1)))
    shirt(k, 'robe', .2, off=.02, fold=.014, relax=12, drape=1.0, collar=.05, thick=.007); shirt_sleeves(k, 'robe', .02, 1.8, .02, .15); wraps(k, 'hessian', 1.6, 2.2, .005, 7, w=.27)
    skirt(k, 'robe', pv + .12, .015, .175, .145, .2, cut=ragged(.09, 15, 3), amp=.034, folds=11, segs=4, cols=10, scale=1.6); skirt(k, 'hessian', pv + .1, .2, .186, .156, .15, name='over', cols=8, segs=3, cut=ragged(.2, 12, 4, [(.5, .1, .05)]), amp=.02, folds=8)
    belt(k, pv + .1, .06, .036, 'hide', 'brass')
    # a stole in the crew's colour, both ends down the front
    for q, a in enumerate((.452, .548)): skirt(k, 'team_cloth', pv + .13, .2, .194, .17, .12, name='sash%d' % q, cols=2, segs=3, arc=(a - .021, a + .021), cut=ragged(.05, 3, 8 + q), amp=.006, folds=6, tint=1, rim=('brass', .004))
    # the cope: heavy, wet, trailing, edged in tarnished brass and closed at the breast
    skirt(k, 'weed', nk[2] + .0, .04, .215, .13, .3, name='cape', cols=8, segs=5, arc=(-.33, .33), parent='Spine2', cut=ragged(.1, 11, 12), amp=.04, folds=10, c=(0, nk[1] - .0), back=.14, scale=1.4, rim=('brass', .006), thick=.01)
    mantle(k, 'weed', .1, .055, drop=.62, rag=.02, fold=.012, rim=('brass', .007)); mantle(k, 'team_cloth', .0, .07, drop=.16, rag=.03, fold=.012, seed=6, tint=1)
    y = k.P[(np.abs(k.z - nk[2] + .1) < .03) & (np.abs(k.P[:, 0]) < .03)][:, 1].min() - .085; F = rotv([1, 0, 0], PI / 2); k.lathe([(0, .02), (.02, .018), (.026, .008), (.045, .012), (.052, .004), (.05, -.012)], 'brass', 'Spine2', at=V3(0, y, nk[2] - .1), rot=F, sides=20, wear=.7, flute=.05, nf=8); k.lathe([(0, .034), (.014, .028), (.019, .016)], 'lampglow', 'Spine2', at=V3(0, y, nk[2] - .1), rot=F, sides=12)
    # ribs risen out of the back like a saint's halo
    b = V3(0, k.P[(np.abs(k.z - nk[2] + .12) < .03) & (k.isarm < .2)][:, 1].max() + .06, nk[2] - .12)
    for i in range(9): a = (i - 4) * .36; t = np.linspace(0, 1, 16); L = .62 - .045 * abs(i - 4); d = V3(math.sin(a), 0, math.cos(a)); k.tube(b + np.outer(.05 + t * L, d) + np.outer(np.sin(t * PI) * .1 - .1 * t ** 2, [0, 1, 0]), .017 * (1 - t) ** .6 * (1 + .4 * np.exp(-(t / .06) ** 2)) + .0015, 'bone', joint='Spine2', sides=8, flat=.65, wear=.4)
    k.lathe([(0, .04), (.05, .035), (.07, .01), (.06, -.03), (0, -.04)], 'bone_dark', 'Spine2', at=b, rot=F, sides=14, wear=.5)
    # a veil of mail over the face, two lights behind it
    c = k.hd + V3(0, -.012, .1); q = k.P - c; fm = (k.ishead > .4) & (q[:, 1] < .05); Pm = k.shell('mail', np.where(fm, np.minimum(.1 - q[:, 2], .17 + q[:, 2]), -1), .02, relax=140, bridge=False, thick=.006, scale=6, wear=.3, rim=('brass', .003))
    yv = Pm[fm & (np.abs(np.abs(q[:, 0]) - .034) < .012) & (np.abs(q[:, 2] - .012) < .014)][:, 1].min()
    for sg in (-1, 1): k.lathe([(0, .012), (.011, .009), (.016, 0)], 'eye', 'Head', at=V3(sg * .034, yv - .002, c[2] + .014), rot=rotv([0, 0, 1], sg * .2) @ F, sides=12, squash=(1, .7))
    for i in range(5): rag(k, k.rope([(c + V3((i - 2) * .028, -.105 + .012 * abs(i - 2), -.1), V3((i - 2) * .1, -.25, -1))], f'beard{i}', 'Head', .075, 3)[0], 'weed', .034, 0)
    # the mitre: two stiff leaves split at the sides, barnacled, listing a little
    o = c + V3(0, .006, .062); T = rotv([0, 1, 0], .07) @ rotv([1, 0, 0], -.1)
    def mitre(u, v, g=0.0): a = u * 2 * PI; pk = np.abs(np.sin(a)) ** 2.2; h = v * (.075 + .3 * pk); w = 1 + .3 * np.sin(np.minimum(1, v * 1.3) * PI * .5) - .22 * v ** 3; return o + np.stack([np.cos(a) * (.094 + g) * w, np.sin(a) * (.116 + g) * (1 - .4 * v ** 1.7), h], -1) @ T.T
    k.grid('robe', mitre, 64, 24, joint='Head', thick=.012, rim=('brass', .0065), wear=.3, closed=True, scale=2)
    for sg in (.25, .75): k.grid('team_cloth', lambda u, v, sg=sg: mitre(sg + (u - .5) * .055 * (1 - .3 * v), .06 + v * .84, .009), 6, 20, joint='Head', thick=.005, rim=('brass', .0035), tint=1)
    a = np.linspace(0, 1, 49)[:-1]; k.tube(mitre(a, a * 0 + .05, .006), .011, 'brass', joint='Head', sides=8, closed=True, ridge=.12, twist=40, wear=.7)
    for i in range(26): u, v = R.random(), R.uniform(.02, .5) ** 1.3; q0 = mitre(np.array([u]), np.array([v]), .008)[0]; n = unit((q0 - o) * [1, 1, .2]); r = R.uniform(.006, .015); Z = np.linalg.qr(np.stack([n, R.normal(size=3), R.normal(size=3)], 1))[0][:, [1, 2, 0]]; Z = Z if Z[:, 2] @ n > 0 else -Z; k.lathe([(r, 0), (r * .85, r * .6), (r * .45, r), (r * .3, r * .5)], 'shell' if i % 3 else 'bone', 'Head', at=q0, rot=Z, sides=8, wear=.4)
    # crozier: a spine for a shaft, an anchor below the crook, a drowned light in its curl
    z = np.linspace(-.85, .9, 70); k.tube(X(np.stack([.01 * np.sin(z * 4), z * 0, z], 1)), .0155 * (1 + .32 * np.maximum(0, np.sin((z + .85) * 44)) ** 3), 'bone', joint='weapon', sides=10, ridge=.05, wear=.45)
    t = np.linspace(0, 1, 60); a = -.25 + t * 8.2; r = .17 * (1 - t) ** .8 + .035; k.tube(X(np.stack([.155 - np.cos(a) * r - .0, t * 0, 1.1 + np.sin(a) * r], 1)), .021 * (1 - .55 * t) * (1 + .22 * np.maximum(0, np.sin(t * 130)) ** 3), 'bone_dark', joint='weapon', sides=9, wear=.5); k.lathe([(0, -.036), (.03, -.02), (.038, 0), (.03, .02), (0, .036)], 'lampglow', 'weapon', at=X([[.155, 0, 1.1]])[0], rot=M, sides=14)
    for sg in (-1, 1): t = np.linspace(0, 1, 16); k.tube(X(np.stack([sg * .19 * np.sin(t * 1.9), t * 0, .84 - .02 + .15 * (1 - np.cos(t * 1.9)) * .9], 1)), .017 * (1 - .4 * t), 'rust', joint='weapon', sides=8, flat=.7, wear=.6); e = X([[sg * .18, 0, .99]])[0]; k.lathe([(.035, -.02), (.026, .015), (0, .06)], 'rust', 'weapon', at=e, rot=M @ rotv([0, 1, 0], sg * -.25), sides=6, squash=(1, .45), wear=.8)
    k.lathe([(.017, -.05), (.03, -.03), (.034, 0), (.03, .03), (.017, .05)], 'brass', 'weapon', at=X([[0, 0, .82]])[0], rot=M, sides=12, wear=.7)
    for i in range(2): rag(k, k.rope([(X([[.0, .03 * (i * 2 - 1), .8]])[0], M @ V3(.2 * (i * 2 - 1), .1, -1))], f'rag{i}', 'weapon', .085, 4)[0], 'team_cloth' if i else 'weed', .05, i)
    # hand bells on chains at the belt: one for each family
    for i, (x, yy) in enumerate(((-.19, -.07), (-.13, -.13), (.17, -.1))):
        t = V3(x, yy, pv + .06); k.joint(f'hang{i}_0', 'Pelvis', t); k.joint(f'hang{i}_1', f'hang{i}_0', t - V3(0, 0, .17)); k.chains.append(f'hang{i}'); chain(k, [t, t - V3(0, 0, .1)], 'iron', .02, .003, f'hang{i}_0'); k.lathe([(0, .036), (.012, .034), (.02, .02), (.024, -.01), (.036, -.036), (.031, -.036), (.02, -.01), (0, .01)], 'brass', f'hang{i}_0', at=t - V3(0, 0, .135), sides=14, wear=.7)
    m = Mover(k); st = dict(fR=(-.04, .1, 0, -.3), fL=(.03, -.12, 0, .1), hip=(0, 0, -.03)); rest = dict(hR=(-.4, -.17, -.2), gR=(-.2, -.02, 1), cR=1., hL=(.13, -.33, -.12), gL=(.1, -.2, 1), cL=.2)
    m.mocap('idle', f'{CA}/m_idle_breathe_01.npz', lambda ph: dict(rest, hL=(.13, -.33, -.12 + .015 * math.sin(ph * 2 * PI))), lean=.05, drop=.0); m.mocap('run', f'{CA}/m_run_neutral_01.npz', lambda ph: dict(hR=(-.32, -.2 + .04 * math.sin(ph * 2 * PI), -.18), gR=(-.05, -.45, .9), cR=1., hL=(.27, -.05 - .06 * math.sin(ph * 2 * PI), -.3), gL=(.1, -1, .2)), lean=.26)
    # the lance: the crozier swept up, then the whole body thrown behind the pointing hand. The wave and the shell: both arms lift the water and bring it down.
    m.anim('cast', [(0, dict(st, **rest)), (.13, dict(hR=(-.26, .16, .3), gR=(-.2, -.75, .6), hL=(.16, -.42, .16), gL=(0, 0, 1), twist=-.5, lean=-.2, nod=-.1, hip=(0, .07, -.06), cL=.1, ease='out')), (.21, dict(hR=(-.05, -.5, .1), gR=(.02, -1, .05), hL=(.34, .12, -.1), twist=.5, lean=.36, hip=(0, -.12, -.17), nod=.1, ease='in')), (.3, dict(hR=(-.08, -.46, .06), lean=.3)), (.48, dict(st, **rest, twist=0., lean=.05, nod=0.))])
    m.anim('cast2', [(0, dict(st, **rest)), (.14, dict(hR=(-.36, -.2, .36), gR=(-.12, .05, 1), hL=(.36, -.22, .4), gL=(0, -1, 0), cL=0., lean=-.26, nod=-.35, hip=(0, .03, .03), ease='out')), (.22, dict(hR=(-.2, -.46, -.26), gR=(0, -.2, 1), hL=(.24, -.5, -.22), gL=(0, -.2, 1), lean=.46, nod=.25, hip=(0, -.05, -.24), ease='in')), (.31, dict(lean=.4)), (.48, dict(st, **rest, lean=.05, nod=0.))])
    common(m, st, rest, 'm'); return k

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
