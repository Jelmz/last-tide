# Blood splats, smoke, sparks, and torn pieces. python fxart.py CACHE ART_DIR
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageFilter
CA, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT + '/fx', exist_ok=True); R = np.random.default_rng(4)
from skin import *; import more
def nz(n, f, s, oct=4): y, x = np.mgrid[0:n, 0:n] / n; p = np.stack([x * f, y * f, x * 0 + s], -1); return sum(noise(p, 2 ** o, o * 3.1) * .5 ** o for o in range(oct))
N = 512; y, x = np.mgrid[0:N, 0:N] / N * 2 - 1
for i in range(5): # each splat: a core, flung fingers, satellites
    f = np.zeros((N, N)); a0 = np.arctan2(y, x); r = np.hypot(x, y); k = 14 + i * 3; arms = sum(R.uniform(.05, .3) * np.exp(-((a0 - R.uniform(-3.14, 3.14) + 3.14) % 6.283 - 3.14) ** 2 / R.uniform(.002, .02)) for _ in range(k)); f = (.36 + .1 * nz(N, 2, i * 7) + arms) - r
    for _ in range(90): a, d, s = R.uniform(0, 6.28), R.uniform(.3, .93) , R.uniform(.004, .05) ** 1.0; s *= 1.2 - d; c, q = math.cos(a), math.sin(a); u = (x - c * d) * c + (y - q * d) * q; v = -(x - c * d) * q + (y - q * d) * c; f = np.maximum(f, (s - np.hypot(u * .45, v)) * 1.5)
    f *= 1; m = np.clip(f * 28, 0, 1) * np.clip((1 - r) * 12, 0, 1); th = np.clip(f * 5, 0, 1); c = np.stack([.1 - .07 * th, .006 + 0 * th, .005 + 0 * th], -1); Image.fromarray((np.dstack([c ** (1 / 2.2) * [1, .55, .5], m * .96]) * 255).astype(np.uint8)).save(f'{OUT}/fx/blood_{i}.png')
g = np.gradient(nz(256, 5, 2)); n = np.dstack([.5 - g[1] * .9, .5 + g[0] * .9, np.ones((256, 256))]); Image.fromarray((np.clip(n, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/fx/blood_n.png'); Image.fromarray(np.full((8, 8, 3), (255, 165, 0), np.uint8)).save(f'{OUT}/fx/blood_orm.png')
y, x = np.mgrid[0:256, 0:256] / 128 - 1; r = np.hypot(x, y); s = np.clip(1 - r - .3 + .55 * nz(256, 3, 1), 0, 1) * np.clip((1 - r) * 3, 0, 1); Image.fromarray(np.dstack([np.full((256, 256, 3), 255, np.uint8), (np.clip(s * 1.3, 0, 1) * 255).astype(np.uint8)])).save(f'{OUT}/fx/smoke.png')
d = np.clip(1 - r, 0, 1) ** 2.2; Image.fromarray(np.dstack([np.full((256, 256, 3), 255, np.uint8), (d * 255).astype(np.uint8)])).resize((64, 64)).save(f'{OUT}/fx/dot.png')
k = more.Bare() if hasattr(more, 'Bare') else None
from glb import Mesh, write
def bag(fn): b = more.Bare(); fn(b); m = Mesh(); [m.add(mat, *(np.concatenate(p[q]) for q in 'vnu'), np.concatenate(p['f']), np.concatenate(p['c'])) for mat, p in b.parts.items()]; return m
def lump(b, r, seed): 
    f = lambda u, v: (lambda a, c, d: d * (r * (1 + .5 * noise(d * 2.2, 1, seed) + .2 * noise(d * 6, 1, seed + 2)))[:, None] * [1.2, .8, .6])(u, v, np.stack([np.cos(u * 2 * math.pi) * np.sin(v * math.pi), np.sin(u * 2 * math.pi) * np.sin(v * math.pi), np.cos(v * math.pi)], -1)) if False else None
    u = lambda a, v: np.stack([np.cos(a) * np.sin(v), np.sin(a) * np.sin(v), np.cos(v)], -1)
    def g(p, q): d = u(p * 2 * math.pi, .001 + q * (math.pi - .002)); return d * (r * (1 + .5 * noise(d, 2.2, seed) + .2 * noise(d, 6, seed + 2)))[:, None] * np.array([1.2, .8, .6])
    b.grid('gore', g, 18, 11, joint='root', thick=0, closed=True, scale=4)
def bit(i):
    def f(b):
        lump(b, .1 + .03 * (i % 3), i * 3.3)
        if i % 3 == 0: t = np.linspace(0, 1, 9); b.tube(np.stack([t * .34 - .05, .03 * np.sin(t * 3), t * .04], 1), .022 * (1 + 1.1 * np.exp(-((t - 1) / .1) ** 2)), 'bone', joint='root', sides=8)
        if i % 3 == 1: t = np.linspace(0, 1, 26); b.tube(np.stack([.12 * np.sin(t * 9), .1 * np.cos(t * 7) - .1, t * .1], 1), .026 * (1 + .2 * np.cos(t * 40)), 'gore', joint='root', sides=8)
        if i % 3 == 2: [b.tube(np.stack([.05 * j - .06 + t * 0, .16 * np.sin(t * 2.4), .14 * np.cos(t * 2.4)], 1), .011, 'bone', joint='root', sides=6) for j in range(3) for t in [np.linspace(0, 1, 10)]]
    return f
write(f'{OUT}/models/gore.glb', {f'bit_{i}': bag(bit(i)) for i in range(6)})
def spear(b): # the Floodmancer's lance and shells
    t = np.linspace(0, 1, 24); b.tube(np.stack([t * 0, -(t * 2.3 - 1.0), .05 * np.sin(t * 3)], 1), .1 * np.interp(t, [0, .1, .5, 1], [.4, 1, .75, .015]), 'bone', joint='root', sides=12, ridge=.12, twist=5, scale=1.5); [b.tube(np.array([[0, .8 - i * .28, 0], [math.cos(i * 2.4) * .12, .95 - i * .28, math.sin(i * 2.4) * .12], [math.cos(i * 2.4) * .2, 1.2 - i * .28, math.sin(i * 2.4) * .2]]), np.array([.035, .025, .002]), 'bone', joint='root', sides=6) for i in range(5)]
def shell_(b): more.R = np.random.default_rng(2); more.spiral(b, 'bone', np.zeros(3), rotv([0, 1, 0], math.pi / 2), .62, 3.2, 'root', tube=.46, ribs=13, seg=30)
def shard(i): return lambda b: b.tube(np.stack([np.linspace(0, .1, 6), np.linspace(.12, -.1, 6), np.linspace(-.1, .75 + .2 * i, 6)], 1), .075 * np.array([1, .95, .8, .6, .32, .01]), 'bone', joint='root', sides=5, ridge=.2, twist=3, scale=2)
import chars; more.register({}, vars(chars))
write(f'{OUT}/models/shots.glb', {'tusk': bag(spear), 'ammo': bag(shell_), 'shard_0': bag(shard(0)), 'shard_1': bag(shard(1))})
