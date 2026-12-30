# You, in the middle of everything the other crew can throw at one spot: does the water still let you see who is there? Runs inside pack.py: crowd=sea part=1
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
B_, C_ = TEAMS; W_ = A['crowd'].split(':'); me = spot(0, 0); foe_ = spot(1.5, .5)
hero(W_[0], 'idle', 10, 0, 0, .6, B_, me); hero('mill', 'whirl', 4, 0, 0, 1., C_, foe_); lights += [[*me, 1.6, 21, 'ff4a5c', 9]]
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
pt = float(A.get('part', 1)); o4 = [[float(me[0]), float(me[1]), .05, pt], [float(foe_[0]), float(foe_[1]), .05, pt]]
floor(foe_, 7.4, 9, 1., .3, up=.12); shape('w_mill', foe_, 0, 1., .3, 3, 1.2, .55, up=.06); shape('w_mill2', foe_, 0, 1., 2.3, 4, 1.2, .40, up=.06, yaw=1.)
w = foe_; a0 = -.2; spell('slash', strip([((w[0] + math.cos(a) * 3.55, 1.3 + .1 * math.sin(a) * 3.55, w[1] + math.sin(a) * 3.55), (w[0] + math.cos(a) * .9, 1.3 + .1 * math.sin(a) * .9, w[1] + math.sin(a) * .9), i / 60) for i in range(61) for a in [a0 - 2.4 + 2.4 * i / 60]]), yaw16(0, 0, 0, 0), 7, 1., 0.)
for q, sd in ((spot(-.9, -1.2), 1.3), (spot(.4, -.9), 4.4)): shape('w_in', q, 0, 1., sd, 4, 5, .95, 1.); shape('w_out', q, 0, 1., sd + 2, 2.6, 5, .62, 1.)
for q in fxs: q['pars'] += o4
