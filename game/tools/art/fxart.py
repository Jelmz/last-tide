# Flat, hard-edged pictures for particles and stains. Colour comes from the game; these are shapes.
import os, sys, math, numpy as np; from PIL import Image, ImageDraw
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../art/fx'); r = np.random.default_rng(4); Q = 4
def save(n, a, s): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), 'RGBA').resize((s, s), 1).save(f'{OUT}/{n}.png')
def grid(s): y, x = np.mgrid[0:s * Q, 0:s * Q].astype(float); return (x / (s * Q) * 2 - 1), (y / (s * Q) * 2 - 1)
def flat(m, c): o = np.zeros(m.shape + (4,)); o[..., :3] = c; o[..., 3] = m; return o
x, y = grid(64); d = np.hypot(x, y); o = flat(d < .9, 1); o[..., :3] *= np.where((x + .28) ** 2 + (y + .30) ** 2 < .42, 1, .62)[..., None]; save('dot', o, 64) # a bead: lit side, shaded side
a = np.abs(x) ** .55 + np.abs(y) ** .55; save('star', flat(a < .92, 1), 64)
x, y = grid(128); m = np.zeros_like(x, bool); lit = m.copy() # a puff: overlapping balls, light from above
for cx, cy, R in ((-.35, .18, .42), (.33, .2, .45), (0, -.2, .52), (-.1, .3, .4), (.45, -.12, .3), (-.48, -.12, .28)): m |= (x - cx) ** 2 + (y - cy) ** 2 < R * R; lit |= (x - cx + .08) ** 2 + (y - cy + .13) ** 2 < (R * .84) ** 2
o = flat(m, .60); o[lit & m, :3] = 1; save('smoke', o, 128)
for i in range(5): # splashes: a lobed pool, flung drops, long tongues, one flat glint
    x, y = grid(256); an = np.arctan2(y, x); d = np.hypot(x, y); L = .34 + sum(r.uniform(.01, .055) * np.sin(an * k + r.uniform(0, 6.28)) for k in range(2, 9)); m = d < L
    for _ in range(int(r.integers(7, 12))):
        t = r.uniform(0, 6.28); l = r.uniform(.45, .88); w = r.uniform(.018, .05); u = x * math.cos(t) + y * math.sin(t); v = -x * math.sin(t) + y * math.cos(t); m |= (u > 0) & (u < l) & (np.abs(v) < w * (1 - u / l * .75)); m |= (u - l) ** 2 + v * v < (w * r.uniform(1, 1.7)) ** 2
    for _ in range(16): t = r.uniform(0, 6.28); l = r.uniform(.5, .95); q = r.uniform(.01, .032); m |= (x - math.cos(t) * l) ** 2 + (y - math.sin(t) * l) ** 2 < q * q
    o = flat(m, (.50, .012, .055)); o[d < L * .62, :3] = (.30, .0, .035); g = ((x + .10) ** 2 / .022 + (y + .15) ** 2 / .0022 < 1); o[g & m, :3] = (.93, .30, .34); save(f'blood_{i}', o, 256)
