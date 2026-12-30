# The same fight as in the target picture: four fighters caught mid-move. Runs inside pack.py.
import re as _re
_src = open('../blender/heroes.py').read(); WEAR = eval(_re.search(r'WEAR = (\{.*?\})\nGLOW', _src, _re.S).group(1)); HGLOW = {'glow': ('8ff6ff', 5), 'glow_sea': ('7dffe0', 4), 'glow_flood': ('c78bff', 5)}
CREW = {'2f86ff': '10225e', 'ff4632': '5a0a26'}; TEAMS = ('2f86ff', 'ff4632')
MEN = []
def hero(cls, clip, frame, sx, sy, yaw, crew, at=None):
    rt, up_ = np.array([.7071, -.7071]), np.array([-.7071, -.7071]); p = np.array([FX, FZ]) + rt * sx + up_ * (sy / .766) if at is None else np.array(at); q = np.load('pose_%s_%s_%s.npz' % (cls, clip, frame)); MEN.append((p, float(crew == TEAMS[1]))); inst = [yaw16(p[0], .05, p[1], yaw, 1.36, .5)]
    for i, n in enumerate(q['names']):
        n = str(n); f = q['I'][q['M'] == i]
        if not len(f): continue
        f = f.reshape(-1); key_ = np.round(np.concatenate([q['P'][f] * 4096, q['N'][f] * 64, q['U'][f] * 2048], 1)).astype('i4'); _, u, inv = np.unique(np.ascontiguousarray(key_).view(np.dtype((np.void, 32))).ravel(), return_index=True, return_inverse=True); u = f[u]; m = dict(P=q['P'][u], N=q['N'][u], U=q['U'][u], C=q['C'][u], I=inv.reshape(-1).astype('u4')); key = 'h_%s_%s_%s_%d' % (cls, clip, frame, i)
        if n == 'hero_glow': c, k = HGLOW[{'lamp': 'glow', 'sea': 'glow_sea', 'fossil': 'glow_flood', 'mill': 'glow'}[cls]]; draw(key, m, inst, 7, pars=[(0, 0, 0, 0), lin(c) + [k], [1, 1, 1, 0]])
        elif n.startswith('hero_'): draw(key, m, inst, 11, 'sheet_%s.jpg' % cls, [(0, 0, 0, 0), lin(crew) + [0], (0, 0, 0, 0)], two=True)
        elif n in HGLOW: c, k = HGLOW[n]; draw(key, m, inst, 7, pars=[(0, 0, 0, 0), lin(c) + [k], [1, 1, 1, 0]])
        else:
            a, b = (crew, CREW[crew]) if n == 'team' else WEAR['skin_' + cls] if n in ('skin', 'face') else WEAR.get(n, WEAR['leather']); kind = 3 if n == 'face' else 2 if n.startswith('hair') else 1 if n in ('gold', 'iron', 'steel') else 0; draw(key, m, inst, 9, '../../last-tide/game/art/faces/%s.png' % cls if 0 else 'face_%s.png' % cls, [(float(crew == TEAMS[1]), 0, 0, 0), lin(a) + [kind], lin(b) + [0]], two=True)
        draw(key + 'k', dict(m, P=q['P'][u] + q['H'][u] * (.017 / 1.36), I=m['I'].reshape(-1, 3)[:, ::-1].reshape(-1)), inst, 8, shadow=False)
    return p
face = lambda a, b: math.atan2(b[0] - a[0], b[1] - a[1])
def spot(sx, sy): return np.array([FX, FZ]) + np.array([.7071, -.7071]) * sx + np.array([-.7071, -.7071]) * (sy / .766)
P_ = dict(whirl=spot(.2, -3.0), flood=spot(-9.4, -1.4), sea=spot(-3.4, 4.3), lamp=spot(10.2, -2.2), hit=spot(4.1, 1.6), spout=spot(8.6, 3.7), wave=spot(-5.0, -2.2)); B_, C_ = TEAMS; FL = float(A.get('flip', 0))
for cls, clip, fr, a, b, d, crew in (('mill', 'whirl', 4, 'whirl', 'flood', 0, C_), ('fossil', 'cast', 7, 'flood', 'whirl', .3, B_), ('sea', 'cast', 7, 'sea', 'spout', -.4, B_), ('lamp', 'cast2', 7, 'lamp', 'hit', .5, C_), ('mill', 'hit', 3, 'hit', 'lamp', 0, B_)): hero(cls, clip, fr, 0, 0, face(P_[a], P_[b]) + d + FL, crew, P_[a])
if 'friend' in A: hero('mill', 'whirl', 4, 0, 0, 2., B_, spot(*map(float, A['friend'].split(','))))
lights += [[*P_['whirl'], 1.6, 21, 'ff4a5c', 9], [*P_['wave'], 1.2, 13, '3aa8ff', 9], [*P_['spout'], 1.2, 17, '2ee8d0', 9], [*P_['hit'], 1.6, 20, '5ad8ff', 9], [*P_['lamp'], 2.3, 12, '5ad8ff', 8]]
exec(open('shapes_fx.py').read()); FXM = glb('shapes/fx.glb'); fxs = []
def spell(key, m, inst, kind, foe, seed=0., a=0., b=0., c=0., sea=0.):
    draw(key, m, [inst], 99, shadow=False); draws[-1]['hide'] = True; fxs.append(dict(draw=len(draws) - 1, kind=kind, pars=[[foe, seed, a, b], [c, sea, 0, 0]]))
def shape(name, at, kind, foe, *q, yaw=0., s=1., up=0., tip=False):
    i = yaw16(at[0], up, at[1], yaw, s); spell('fx_' + name, fx_mesh(name), i, kind, foe, *q)
def floor(at, w, kind, foe, *q, up=.10): shape('g_flat', at, kind, foe, *q, s=w, up=up)
def haze():
    To = np.array([.4545, .766, .4545]); To /= np.linalg.norm(To); X = np.cross([0, 1, 0], To); X /= np.linalg.norm(X); Y = np.cross(To, X)
    for i, (p, foe) in enumerate(MEN):
        c = np.array([p[0], 1.2, p[1]]) - To * .35; q = [c + X * a * 1.35 + Y * b * 1.6 for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1))]
        spell('haze%d' % i, dict(P=np.array(q, 'f4'), N=np.tile(To, (4, 1)).astype('f4'), U=np.array([[0, 0], [1, 0], [0, 1], [1, 1]], 'f4'), C=np.ones((4, 4), 'f4'), I=np.array([0, 1, 2, 2, 1, 3], 'u4')), yaw16(0, 0, 0, 0), 10, foe)
haze()
if A.get('fx', '1') == '1':
    w = P_['whirl']; tau = math.tau
    def spun(w, foe, a0):
        for k, (r0, r1, a1, a2, z, tx) in enumerate(((.9, 3.55, -2.4, 0, 1.30, .10),)): spell('slash%d_%d' % (k, foe), strip([((w[0] + math.cos(a) * r1, z + tx * math.sin(a) * r1, w[1] + math.sin(a) * r1), (w[0] + math.cos(a) * r0, z + tx * math.sin(a) * r0, w[1] + math.sin(a) * r0), i / 60) for i in range(61) for a in [a0 + a1 + (a2 - a1) * i / 60]]), yaw16(0, 0, 0, 0), 7, foe, k * .37)
        floor(w, 7.4, 9, foe, .3, up=.12); shape('w_mill', w, 0, foe, .3, 3, 1.2, .55, up=.06); shape('w_mill2', w, 0, foe, 2.3, 4, 1.2, .40, up=.06, yaw=1.)
    spun(w, 1., float(A.get('blade', -.2)))
    if 'friend' in A: spun(spot(*map(float, A['friend'].split(','))), 0., float(A.get('blade', -.2)))
    a = math.atan2(*(P_['whirl'] - P_['wave'])[::-1]); rr, wf = map(float, A.get('wave', '4.6,0').split(',')); o = P_['wave'] - np.array([math.cos(a), math.sin(a)]) * (rr - 1.2); spell('crest', crest(rr, 2., T), yaw16(o[0], 0, o[1], math.pi / 2 - a, 1.), 2, wf, 2., rr)
    shape('w_in', P_['spout'], 0, 0., 1.3, 4, 5, .95, 1.); shape('w_out', P_['spout'], 0, 0., 3.1, 2.6, 5, .62, 1.)
    lan = np.array([P_['lamp'][0], 2.5, P_['lamp'][1]]); hit = np.array([P_['hit'][0], 1.5, P_['hit'][1]]); lan[[0, 2]] += (hit - lan)[[0, 2]] / np.linalg.norm(hit - lan) * 1.; rs = np.random.default_rng(5); segs = []
    def run(a, b, w, forks):
        L = np.linalg.norm(b - a); n = max(3, int(L / .5)); d = (b - a) / L; sd = np.cross(d, [0, 1, 0]); sd /= np.linalg.norm(sd); prev = a
        for i in range(1, n + 1):
            p = a + (b - a) * i / n + (sd * rs.normal() * .24 + np.array([0, rs.normal() * .16 , 0]) if i < n else 0); segs.append((prev, p, w * (1 - .5 * i / n)))
            if forks and rs.random() < forks: run(p, p + d * rs.uniform(.6, 1.6) + sd * rs.uniform(-1.3, 1.3) + np.array([0, rs.uniform(-.7, .3), 0]), w * .5, 0)
            prev = p
    run(lan, hit, .15, .45); run(lan, hit + [.2, -.6, .2], .08, .3); run(lan, hit + [-.2, .6, 0], .07, .2)
    Q = [[], [], []]; eye_ = np.array([FX, 0, FZ]) + np.array([.4545, .766, .4545]) * 37
    for p, q, w_ in segs: X = (q - p) * .56; m_ = (p + q) / 2; s_ = np.cross(X, eye_ - m_); s_ = s_ / np.linalg.norm(s_) * w_; v = len(Q[0]); Q[0] += [m_ - X - s_, m_ + X - s_, m_ - X + s_, m_ + X + s_]; Q[1] += [[0, 0], [1, 0], [0, 1], [1, 1]]; Q[2] += [v, v + 1, v + 2, v + 2, v + 1, v + 3]
    spell('bolt', dict(P=np.array(Q[0], 'f4'), N=np.tile([0, 1, 0], (len(Q[0]), 1)).astype('f4'), U=np.array(Q[1], 'f4'), C=np.ones((len(Q[0]), 4), 'f4'), I=np.array(Q[2], 'u4')), yaw16(0, 0, 0, 0), 8, 1., 0., .1)
    jet = spot(-7.2, 3.0); shape('b_jet', jet, 1, 0., .5, 5, 2.6, .34, yaw=1.1, up=1.35, s=1.3); floor(spot(6.2, -5.2), 6, 6, 1., .2, .5); floor(spot(-10.5, 3.6), 5.5, 5, 0., .7, .8)
    spell('melt', vapor(.45, 0, T, 1.), yaw16(*[spot(-1.5, 1.2)[0], .05, spot(-1.5, 1.2)[1]], 0), 3, 0., 1., .45, 0.)
