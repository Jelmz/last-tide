"""beasts.py <levi|trap|dummy> view out.png [yaw zoom height] -- what else moves or stands on the island: the Leviathan, Hydrokineticist's storm lamp and the straw man of the practice room."""
import sys; sys.path.insert(0, '.'); import body; from wear import *; import wear
MODELS = '/home/user/last-tide/game/art/models/'
def levi(b):
    for p in b.parts: p['mat'] = dict(flesh='hide', bone_dark='spine', eye='glow_sea', weed='fin', bone='bone', gum='gum')[p['mat']]
    h = b.J[b.id['head']]; W = lambda o, m: b.add(o, m, joint='head')
    for sg in (-1, 1): # horns, and long feelers at the jaw
        for k, (y, z, L, w, up) in enumerate(((-.42, 3.98, 1.15, .085, .75), (-.36, 3.80, .70, .055, .30))):
            p = V(sg * .20, y, z); d = unit(V(sg * .45, 1, up)); q = [p + d * L * t + V(sg * .10 * math.sin(t * 3), .05 * t, L * .34 * t * t) for t in np.linspace(0, 1, 9)]; bm = bmesh.new(); tube(bm, q, [w * (1 - t) ** .8 * (1 + .10 * math.cos(i * math.pi)) + .002 for i, t in enumerate(np.linspace(0, 1, 9))], 10); W(obj(bm), 'bone'); bm = bmesh.new(); lathe(bm, [(w * 1.25, -.02), (w * 1.3, .03), (w * 1.05, .06)], at=tuple(p + d * .02), sides=12); W(obj(bm), 'gold')
        for k in range(2): p = V(sg * .30, -1.35 + k * .22, 3.52); q = [p + V(sg * (.10 + .45 * t), -.15 * t + .25 * t * t, -.55 * t * t - .1 * math.sin(t * 5)) for t in np.linspace(0, 1, 10)]; bm = bmesh.new(); tube(bm, q, [.022 * (1 - t) + .004 for t in np.linspace(0, 1, 10)], 7); W(obj(bm), 'fin')
def trap(b):
    b.drop(where=lambda v: v[:, 2] > -9); j = 'root'; r = random.Random(2); put = lambda bm, m: b.add(obj(bm), m, joint=j)
    for i in range(4): # claws that bite the ground
        a = i / 4 * math.tau + .78; c, s = math.cos(a), math.sin(a); bm = bmesh.new(); tube(bm, [(c * .10, s * .10, .40), (c * .26, s * .26, .50), (c * .40, s * .40, .34), (c * .47, s * .47, .02)], [.045, .040, .030, .006], 8); put(bm, 'iron'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=.048); bmesh.ops.translate(bm, verts=bm.verts, vec=(c * .265, s * .265, .50)); put(bm, 'gold')
    bm = bmesh.new(); lathe(bm, [(.0, .20), (.03, .22), (.06, .28), (.15, .34), (.22, .38), (.235, .42), (.215, .46), (.17, .47)], sides=8); lathe(bm, [(.17, 1.02), (.25, 1.03), (.285, 1.06), (.27, 1.10), (.19, 1.15), (.12, 1.23), (.085, 1.32), (.055, 1.35), (.06, 1.39), (.03, 1.42), (.0, 1.43)], sides=8); put(bm, 'iron')
    bm = bmesh.new(); lathe(bm, [(.292, 1.045), (.302, 1.06), (.292, 1.078)], sides=24); lathe(bm, [(.232, .400), (.246, .418), (.232, .436)], sides=24); tube(bm, [(math.cos(t) * .085, 0, 1.505 + math.sin(t) * .085) for t in np.linspace(0, math.tau, 21)], .017, 8); put(bm, 'gold')
    for i in range(8): a = (i + .5) / 8 * math.tau; bm = bmesh.new(); tube(bm, [(math.cos(a) * .185, math.sin(a) * .185, .45), (math.cos(a) * .215, math.sin(a) * .215, .75), (math.cos(a) * .190, math.sin(a) * .190, 1.04)], .015, 6); put(bm, 'iron')
    for i in range(4): a = i / 4 * math.tau; bm = bmesh.new(); tube(bm, [(math.cos(a) * .27, math.sin(a) * .27, 1.07), (math.cos(a) * .35, math.sin(a) * .35, 1.11), (math.cos(a) * .37, math.sin(a) * .37, 1.20)], [.022, .015, .002], 7); put(bm, 'gold')
    bm = bmesh.new(); lathe(bm, [(.0, .48), (.07, .50), (.135, .60), (.155, .74), (.135, .88), (.08, .98), (.0, 1.01)], sides=18); put(bm, 'glow')
    for sg in (-1, 1): # the crew's colours, knotted under the hood
        for k in range(3):
            a = -1.57 + sg * (.35 + k * .55); p = V(math.cos(a) * .25, math.sin(a) * .25, 1.02); v = []; f = []; n = 7
            for i in range(n): t = i / (n - 1); w = .055 * (1 - .25 * t); o = V(math.cos(a), math.sin(a), 0); x = V(-math.sin(a), math.cos(a), 0); q = p + o * (.05 * math.sin(t * 3) + .06 * t) + V(0, 0, -.24 * t); v += [q - x * w, q + x * w]
            for i in range(n - 1): f += [(2 * i, 2 * i + 1, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 2)]
            raw(b, np.array(v), np.array(f), 'team', np.array([[i % 2, i // 2 / n] for i in range(2 * n)]), .5, j)
def dummy(b):
    b.drop(where=lambda v: v[:, 2] > -9); j = 'root'; r = np.random.default_rng(5); put = lambda bm, m: b.add(obj(bm), m, joint=j); lathe_ = lambda prof, m, sides=14, at=(0, 0, 0): (lambda bm: (lathe(bm, prof, at=at, sides=sides), put(bm, m)))(bmesh.new())
    bm = bmesh.new(); tube(bm, [(0, 0, .02), (.008, 0, .6), (-.006, 0, 1.2), (0, 0, 1.95)], .058, 9); tube(bm, [(-.72, .03, 1.34), (-.3, .025, 1.36), (.3, .025, 1.345), (.72, .03, 1.37)], .043, 9); put(bm, 'wood')
    for i in range(4): a = i / 4 * math.tau + .78; bm = bmesh.new(); tube(bm, [(0, 0, .42), (math.cos(a) * .26, math.sin(a) * .26, .16), (math.cos(a) * .40, math.sin(a) * .40, .0)], [.035, .032, .036], 7); put(bm, 'wood')
    lathe_([(.0, .62), (.13, .64), (.20, .72), (.225, .90), (.20, 1.06), (.215, 1.22), (.245, 1.36), (.20, 1.48), (.10, 1.54), (.0, 1.55)], 'sail', 20); lathe_([(.0, 1.56), (.10, 1.58), (.165, 1.66), (.180, 1.78), (.160, 1.90), (.09, 1.98), (.0, 2.0)], 'sail', 18) # a sack for a body, a sack for a head
    for sg in (-1, 1): bm = bmesh.new(); tube(bm, [(sg * .16, .02, 1.40), (sg * .34, .02, 1.38), (sg * .52, .025, 1.36), (sg * .60, .025, 1.365)], [.115, .100, .088, .060], 12); put(bm, 'sail')
    def tuft(p, d, n, L, sp): # straw bursting out
        for i in range(n): q = unit(np.asarray(d) + r.normal(0, sp, 3)); k = L * r.uniform(.6, 1.2); s = np.asarray(p) + r.normal(0, .028, 3); bm = bmesh.new(); tube(bm, [s, s + q * k * .5, s + q * k + V(0, 0, -k * .28)], [.010, .008, .002], 4); b.add(obj(bm), 'straw', joint=j); b.parts[-1]['tone'][:] = r.random()
    [tuft((sg * .62, .025, 1.365), (sg, 0, 0), 34, .20, .32) for sg in (-1, 1)]; [tuft((math.cos(a) * .11, math.sin(a) * .11, .66), (math.cos(a) * .55, math.sin(a) * .55, -1), 9, .22, .25) for a in np.linspace(0, math.tau, 8)[:-1]]; [tuft((math.cos(a) * .10, math.sin(a) * .10, 1.555), (math.cos(a), math.sin(a), -.35), 6, .12, .25) for a in np.linspace(0, math.tau, 9)[:-1]]
    for z, q in ((.70, .205), (1.10, .212), (1.555, .100)): bm = bmesh.new(); [tube(bm, [(math.cos(a) * q, math.sin(a) * q, z + k * .026 + .006 * math.sin(a * 2)) for a in np.linspace(0, math.tau, 29)], .014, 6) for k in (0, 1)]; put(bm, 'leather')
    lathe_([(.215, 1.84), (.225, 1.85), (.225, 1.875), (.195, 1.90), (.180, 1.99), (.120, 2.07), (.04, 2.10), (.0, 2.135)], 'iron', 16); bm = bmesh.new(); tube(bm, [(math.cos(a) * .222, math.sin(a) * .222, 1.862) for a in np.linspace(0, math.tau, 29)], .013, 6); put(bm, 'gold')
    for fc in (-1, 1): # the mark to aim at, front and back
        for q, m, d in ((.215, 'team', .245), (.150, 'cream', .262), (.085, 'team', .278), (.034, 'gold', .294)): bm = bmesh.new(); lathe(bm, [(.0, .012), (q * .93, .010), (q, .0), (q, -.03)], sides=26); [setattr(v, 'co', Vector((v.co.x, fc * (d + v.co.z), 1.16 + v.co.y))) for v in bm.verts]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); put(bm, m)
        for sg in (-1, 1): # stitched eyes
            for k in (-1, 1): p = V(sg * .068, fc * .176, 1.775); bm = bmesh.new(); tube(bm, [p + V(-.026, 0, -.026 * k), p + V(.026, 0, .026 * k)], .0085, 5); put(bm, 'black')
        bm = bmesh.new(); tube(bm, [(x, fc * (.176 - 1.6 * x * x), 1.685 + 2.2 * x * x) for x in np.linspace(-.075, .075, 9)], .007, 5); put(bm, 'black')
wear.MAKE.update(levi=levi, trap=trap, dummy=dummy)
def dressed(cls): body.SRC = MODELS; b = Body('trap' if cls == 'dummy' else cls); b.cls = cls; wear.MAKE[cls](b); return b
wear.dressed = dressed
if __name__ == '__main__':
    A = sys.argv[1:] + [None] * 8; wipe(); b = dressed(A[0]); o = b.mesh(cloth.mats(A[0], 'view', '2f86ff')); o.rotation_euler = (0, 0, float(A[3] or .4)); bpy.context.view_layer.update(); ink(o, .009); print('tris', b.tris()); camera((0, 0, float(A[5] or 1)), (0, -1, .25), float(A[4] or 2.4), 640, 640, os.path.abspath(A[2]), 8)
