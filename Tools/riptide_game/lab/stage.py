# The same fight as in the target picture: four fighters caught mid-move. Runs inside pack.py.
import re as _re
_src = open('../blender/heroes.py').read(); WEAR = eval(_re.search(r'WEAR = (\{.*?\})\nGLOW', _src, _re.S).group(1)); HGLOW = {'glow': ('ffb060', 5), 'glow_sea': ('ff8ad0', 4), 'glow_flood': ('7cd4ff', 5)}
CREW = {'2f86ff': '10225e', 'ff4632': '5a0a26'}; TEAMS = ('2f86ff', 'ff4632')
MEN = []
def hero(cls, clip, frame, sx, sy, yaw, crew, at=None):
    rt, up_ = np.array([.7071, -.7071]), np.array([-.7071, -.7071]); p = np.array([FX, FZ]) + rt * sx + up_ * (sy / .766) if at is None else np.array(at); q = np.load('pose_%s_%s_%s.npz' % (cls, clip, frame)); MEN.append((p, float(crew == TEAMS[1]))); inst = [yaw16(p[0], .05, p[1], yaw, 1.36, .5)]
    for i, n in enumerate(q['names']):
        n = str(n); f = q['I'][q['M'] == i]
        if not len(f): continue
        f = f.reshape(-1); key_ = np.round(np.concatenate([q['P'][f] * 4096, q['N'][f] * 64, q['U'][f] * 2048], 1)).astype('i4'); _, u, inv = np.unique(np.ascontiguousarray(key_).view(np.dtype((np.void, 32))).ravel(), return_index=True, return_inverse=True); u = f[u]; m = dict(P=q['P'][u], N=q['N'][u], U=q['U'][u], C=q['C'][u], I=inv.reshape(-1).astype('u4')); key = 'h_%s_%s_%s_%d' % (cls, clip, frame, i)
        if n == 'hero_glow': c, k = HGLOW[{'lamp': 'glow', 'sea': 'glow_sea', 'fossil': 'glow_flood', 'mill': 'glow'}[cls]]; draw(key, m, inst, 7, pars=[(0, 0, 0, 0), lin(c) + [k], [1, 1, 1, 0]])
        elif n == 'hero_head': draw(key, m, inst, 12, 'sheet_%s_head.png' % cls, [(0, 0, 0, 0), lin(crew) + [0], (0, 0, 0, 0)], two=True)
        elif n.startswith('hero_') and os.path.exists('../blender/game/quad_%s.jpg' % cls) or n.startswith('hero_') and os.path.exists('quad_%s.png' % cls): draw(key, m, inst, 13, 'quad_%s.png' % cls, [(0, 0, 0, 0), lin(crew) + [0], (0, 0, 0, 0)], two=True)
        elif n.startswith('hero_'): draw(key, m, inst, 11, 'sheet_%s.jpg' % cls, [(0, 0, 0, 0), lin(crew) + [0], (0, 0, 0, 0)], two=True)
        elif n in HGLOW: c, k = HGLOW[n]; draw(key, m, inst, 7, pars=[(0, 0, 0, 0), lin(c) + [k], [1, 1, 1, 0]])
        else:
            a, b = (crew, CREW[crew]) if n == 'team' else WEAR['skin_' + cls] if n in ('skin', 'face') else WEAR.get(n, WEAR['leather']); kind = 3 if n == 'face' else 2 if n.startswith('hair') else 1 if n in ('gold', 'iron', 'steel') else 0; draw(key, m, inst, 9, '../../last-tide/game/art/faces/%s.png' % cls if 0 else 'face_%s.png' % cls, [(float(crew == TEAMS[1]), 0, 0, 0), lin(a) + [kind], lin(b) + [0]], two=True)
        inkf = (q['C'][u][:, 0][m['I'].reshape(-1, 3)] > .5).all(1); draw(key + 'k', dict(m, P=q['P'][u] + q['H'][u] * q['C'][u][:, :1] * (float(A.get('ink', .017)) / 1.36), I=m['I'].reshape(-1, 3)[inkf][:, ::-1].reshape(-1)), inst, 8, shadow=False)
    return p
exec(open('shapes_fx.py').read()); FXM = glb('shapes/fx.glb'); fxs = []
def spell(key, m, inst, kind, foe, seed=0., a=0., b=0., c=0., sea=0.):
    draw(key, m, [inst], 99, shadow=False); draws[-1]['hide'] = True; fxs.append(dict(draw=len(draws) - 1, kind=kind, pars=[[foe, seed, a, b], [c, sea, 0, 0]]))
def shape(name, at, kind, foe, *q, yaw=0., s=1., up=0., tip=False):
    i = yaw16(at[0], up, at[1], yaw, s); spell('fx_' + name, fx_mesh(name), i, kind, foe, *q)
STAND = np.array([-75.39, -45.71])
if A.get('who', 'mill') != 'none': who, clip, fr = (A.get('who', 'mill') + ',idle,10').split(',')[:3]; hero(who, clip, fr, 0, 0, float(A.get('yaw', 0)), TEAMS[int(A.get('foe', 0))], np.array(list(map(float, A['at'].split(',')))))

if 'more' in A: # others beside the first: who:metres to the right:metres back:turn
    f_w = (TO - EYE)[[0, 2]]; f_w = f_w / np.hypot(*f_w); r_t = np.array([-f_w[1], f_w[0]]); base_ = np.array(list(map(float, A['at'].split(','))))
    for q in A['more'].split(';'): c_, r_, b_, y_ = q.split(':'); hero(c_, 'idle', 10, 0, 0, float(A.get('yaw', 0)) + float(y_), TEAMS[0], base_ + r_t * float(r_) + f_w * float(b_))
if 'sun' not in A or A.get('disc', '1') != '0': # the low sun behind them, a sheet standing far out at sea
    TINT = dict(mill='c8324a', lamp='2f7ae0', sea='17a09a', fossil='8a4a6e')[A.get('who', 'mill').split(',')[0]]
    ax, ay, dist, size = map(float, A.get('dusk', '-.13,.10,260,88').split(',')); fw = TO - EYE; fw /= np.linalg.norm(fw); rt = np.cross(fw, [0, 1, 0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); tn = math.tan(math.radians(15)); c = EYE + (fw + rt * ax * tn * 16 / 9 + up * ay * tn) * dist
    P = np.array([c - rt * size + up * size, c + rt * size + up * size, c + rt * size - up * size, c - rt * size - up * size], 'f4'); N = np.repeat([-fw], 4, 0).astype('f4'); U = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], 'f4')
    draw('dusk', dict(P=P, N=N, U=U, C=np.ones((4, 4), 'f4'), I=np.array([0, 1, 2, 0, 2, 3], 'u4')), [yaw16(0, 0, 0, 0)], 99, two=True, shadow=False); draws[-1]['hide'] = True; fxs.append(dict(draw=len(draws) - 1, kind=11, pars=[lin(TINT) + [1.], [0, 0, 0, 0]]))
