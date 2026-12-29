"""The painted pieces of the main menu: the name of the game, dry and drowned, and the brush strokes its choices lie on.
python3 menu_art.py   writes Import/night/menu/*.png. logo.png is the name above water, logo_wet.png the same name under it: the menu draws the second up to a line that moves."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from scipy.ndimage import gaussian_filter, distance_transform_edt
R = os.path.dirname(os.path.abspath(__file__)) + '/../../'; OUT = R + 'Import/night/menu/'; os.makedirs(OUT, exist_ok=True)
hx = lambda c: np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], 'f4') / 255; ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
brush = np.asarray(Image.open(R + 'Import/night/brush.png').convert('RGB'), 'f4') / 255
def tile(ch, w, h, sx=1., sy=1., ox=0, oy=0): y, x = np.mgrid[0:h, 0:w]; return brush[((y * sy + oy).astype(int)) % 1024, ((x * sx + ox).astype(int)) % 1024, ch]
def ramp(t, *stops): # t 0..1, stops (at, colour)
    o = np.zeros(t.shape + (3,), 'f4'); o[:] = hx(stops[0][1])
    for (a, c), (b, d) in zip(stops, stops[1:]): o = o + (hx(d) - hx(c)) * np.clip((t - a) / (b - a), 0, 1)[..., None]
    return o
def save(n, rgb, a, size): i = Image.fromarray((np.clip(np.dstack([rgb, a]), 0, 1) * 255 + .5).astype('u1'), 'RGBA'); p = np.asarray(i, 'f4') / 255; pm = Image.fromarray((np.dstack([p[..., :3] * p[..., 3:], p[..., 3]]) * 255 + .5).astype('u1'), 'RGBA').resize(size, Image.LANCZOS); q = np.asarray(pm, 'f4') / 255; rgb2 = np.where(q[..., 3:] > .004, q[..., :3] / np.maximum(q[..., 3:], .004), .02); Image.fromarray((np.clip(np.dstack([rgb2, q[..., 3]]), 0, 1) * 255 + .5).astype('u1'), 'RGBA').save(OUT + n + '.png'); print(n, size)

# ---- The name of the game
W, H = 1960, 1480; F = ImageFont.truetype(R + 'Import/fonts/grenze-gotisch-latin-700-normal.ttf', 780); m = Image.new('L', (W, H)); d = ImageDraw.Draw(m); d.text((90, 610), 'Last', 255, F, 'ls'); d.text((330, 1230), 'Tide', 255, F, 'ls'); M = np.asarray(m, 'f4') / 255
out_ = distance_transform_edt(M < .5); in_ = distance_transform_edt(M >= .5); y, x = np.mgrid[0:H, 0:W]; aa = lambda e: np.clip(e + .5, 0, 1)
gy, gx = np.gradient(gaussian_filter(np.minimum(in_, 26), 3)); lit = np.clip((gx * .62 + gy * .78) * 1.6, -1, 1) # a chamfer all round, lit from the upper left
streak = tile(0, W, H, .5, .6) - .5; fine = tile(2, W, H, 1.3, .6, 90) - .5; line = np.where(y < 640, 0, 1); t = np.where(line == 0, (y - 130) / 520., (y - 750) / 520.)
def name(kind):
    if kind == 'dry':
        c = ramp(np.clip(t + fine * .14, 0, 1), (0, 'fff4e0'), (.35, 'f8dcb0'), (.68, 'eda860'), (1, 'c4552e')); c = c * (1 + streak[..., None] * .20 + (ss(.60, .72, tile(0, W, H, .45, 1.1, 77, 410)) * .10 - .05)[..., None]); edge = ramp(np.clip(t + streak * .3, 0, 1), (0, 'ffe2a0'), (.5, 'd6a050'), (1, '8a4e22'))
    else:
        c = ramp(np.clip(t * 1.5 - .55 + streak * .25, 0, 1), (0, '2fb0b8'), (.35, '1a7090'), (1, '0c2c50')); s = ss(.70, .76, tile(0, W, H, .8, 1.5, 300, 40)); c = c + (hx('8ff0e6') - c) * (s * .55)[..., None]; edge = ramp(np.clip(t + streak * .3, 0, 1), (0, '6fd8d0'), (.5, '2f8a98'), (1, '134a68'))
    b = ss(19, 13, in_ + (streak + fine) * 16)[..., None]; c = c + (np.where(lit[..., None] > 0, (hx('ffffff') if kind == 'dry' else hx('b8fff4')) - c, (hx('7a3420') if kind == 'dry' else hx('05182e')) - c)) * (np.abs(lit)[..., None] * b * np.where(lit[..., None] > 0, .60, .55))
    ink = hx('05060d'); g = ss(-1.5, 1.5, in_ - 5)[..., None]; c = ink + (c - ink) * np.where(in_[..., None] > 0, g, 0) # a thin dark line, a gold one, and ink round it all
    ring = aa(15 - out_) * (M < .5); c = c * (1 - ring[..., None]) + (edge * (1 + lit[..., None] * 0) * (1 - ss(9, 15, out_)[..., None] * .45)) * ring[..., None]; back = aa(34 + 5 * (streak + fine) - out_); a = np.maximum(M, back); c = c * np.maximum(M, ring)[..., None] + ink * (1 - np.maximum(M, ring))[..., None]
    sh = gaussian_filter(np.roll(np.roll(back, 22, 0), 10, 1), 16) * .55; f = a + sh * (1 - a); c = c * (a / np.maximum(f, 1e-4))[..., None] + hx('02030a') * (1 - a / np.maximum(f, 1e-4))[..., None]; return c, f
for k, n in (('dry', 'logo'), ('wet', 'logo_wet')): c, a = name(k); save(n, c, a, (980, 740))
foam = aa(9 - out_) * 1.; save('logo_foam', np.ones((H, W, 3), 'f4') * hx('effff8'), foam, (980, 740))

# ---- Brush strokes, white, to be tinted: one loaded with paint, one half dry. They come in from the left and run out to the right
def stroke(n, w, h, seed, dry, tail):
    y, x = np.mgrid[0:h, 0:w]; u, v = x / w, y / h; s = tile(0, w, h, .34, 1.7 * 256 / h, seed * 97, seed * 31); f = tile(0, w, h, .22, 4.2 * 256 / h, seed * 53 + 200, seed * 71); q = tile(1, w, h, .5, .3, seed * 211)
    wob = lambda k: (tile(0, w, 1, .45, 1, k * 77, k * 130)[0] - .5)[None, :]
    top, foot = .13 + wob(seed + 1) * .13, .87 + wob(seed + 2) * .13; body = np.minimum(ss(0, .055, v - top), ss(0, .055, foot - v)); run = 1 - ss(1 - tail, 1., u + (s - .5) * .24 + (f - .5) * .12 + .10 * np.abs(v - .45)); lead = ss(0, .012, u + (f - .5) * .012)
    env = body * lead * run; a = ss(.30, .52, env + (s * .55 + f * .45 - .5) * (dry + (1 - run) * .7)); hair = ss(.80, .86, f) * ss(.05, .3, u) * dry * .5; a = a * (1 - hair)
    tone = .80 + .24 * s + .12 * (f - .5) - .30 * ss(.55, .95, v) + .10 * ss(.40, .12, v); save(n, np.repeat(np.clip(tone, 0, 1)[..., None], 3, 2), a, (w // 2, h // 2))
stroke('stroke', 2048, 384, 3, .55, .30); stroke('swash', 2048, 256, 8, .9, .42)
# ---- A rule that starts as paint and thins away
w, h = 2048, 48; y, x = np.mgrid[0:h, 0:w]; u = x / w; s = tile(0, w, h, .3, 3, 11, 500); th = (.30 * (1 - ss(.0, 1., u)) + .05) * ss(0, .01, u); a = ss(.0, .12, th - np.abs(y / h - .5 - (s - .5) * .10)) * (1 - ss(.72, 1., u + (s - .5) * .15)); save('rule', np.repeat((.82 + .25 * s)[..., None], 3, 2), a, (1024, 24))
