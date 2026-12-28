# Sets the photographed models on drawn backdrops: a slanted sunburst in each skill's own colour. python icons.py SHOTS_DIR
import sys, os, math, numpy as np; from PIL import Image, ImageFilter
D = sys.argv[1]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../art/icons'); h = lambda c: np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)
C = dict(tele='2f6fe0', whirl='d8405a', vault='e08a3a', slice='a8284a', lamp='2a90b0', puddle='6a48d0', spout='1f8fa8', storm='2f62b8', levi='1c6a78', geyser='2fa0c0', bomb='3a58c8', tusk='8a48c8', wave='b06a4a', ammo='b8883a', app='3a2f86', card_mill='c8455c', card_lamp='5a48c0', card_sea='1f9088', card_fossil='7a4ac0')
for n, c in C.items():
    if not os.path.exists(f'{D}/{n}.png'): continue
    im = Image.open(f'{D}/{n}.png').convert('RGBA'); q = (im.width - im.height) // 2; im = im.crop((q, 0, q + im.height, im.height)); S = im.width; y, x = np.mgrid[0:S, 0:S] / S * 2 - 1; a = np.arctan2(y + .25, x - .15); r = np.hypot(y + .25, x - .15); b = h(c)
    k = np.where((a / (2 * math.pi) * 14) % 1 < .5, 1.0, .72) * np.where(r < .55, 1.32, 1) * np.where(x + y > .95, .6, 1); o = np.clip(k[..., None] * b + np.where(r < .3, 26, 0)[..., None], 0, 255); bg = Image.fromarray(o.astype(np.uint8)).convert('RGBA')
    al = im.split()[3].point(lambda v: 255 if v > 60 else 0); w = 11 if n not in ('spout', 'storm', 'geyser') else 5; ed = al.filter(ImageFilter.MaxFilter(w)); bg.paste((20, 12, 38, 255), (0, 0), ed); bg.alpha_composite(im); s = 256 if n == 'app' else 160; bg.convert('RGB').resize((s, s), 1).save(f'{O}/{n}.png')
